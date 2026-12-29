import importlib.util
from pathlib import Path
import unittest


spec = importlib.util.spec_from_file_location("trace", Path(__file__).with_name("trace.py"))
trace = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trace)


class TraceRows(unittest.TestCase):
    def rows(self):
        return [
            "BOUGH_TRACE 1 42",
            "50000 100000 commit 1024 32",
            "59999 110099 protocol 0 0",
            "60000 110100 protocol 0 0",
            "119999 111199 other 0 0",
            "120000 111200 protocol 0 0",
            "660000 119900 protocol 0 0",
            "660001 120000 end 0 0",
        ]

    def test_short_first_light_needs_no_idle_measurement(self):
        rows = ["BOUGH_TRACE 1 42", "50000 100000 commit 1024 32", "51000 101000 end 0 0"]
        self.assertEqual(trace.first_light(rows)[0], 42)
        with self.assertRaises(ValueError):
            trace.observation(rows, 42, 60000)
        with self.assertRaises(ValueError):
            trace.first_light(rows[:2] + ["50500 100500 keyboard 0 0"] + rows[2:])

    def test_owner_exit_does_not_excuse_a_short_trace(self):
        rows = self.rows()[:-1]
        with self.assertRaisesRegex(ValueError, "orderly end"):
            trace.first_light(rows)
        self.assertEqual(len(trace.observation(rows, 42, 60000, owner_reaped=True)), 10)
        with self.assertRaisesRegex(ValueError, "complete quiet interval"):
            trace.observation(rows[:-1], 42, 60000, owner_reaped=True)

    def test_a_list_commit_counts_as_nonclock_work(self):
        rows = self.rows()
        rows.insert(5, "119999 111199 list-commit 420 31")
        self.assertEqual(trace.observation(rows, 42, 60000)[0]["other_commits"], 1)

    def test_pointer_trace_keeps_fixed_coordinates_and_associates_sends_with_release(self):
        rows = self.rows()[:5] + [
            "119999 111199 pointer-press 32768 4096",
            "119999 111199 pointer-motion 47616 4096",
            "119999 111199 pointer-motion 33280 15360",
            "119999 111199 pointer-release 33280 15360",
            "119999 111199 pointer-press 32768 4096",
            "119999 111199 pointer-motion 33280 -256",
            "119999 111199 pointer-motion 32768 4096",
            "119999 111199 pointer-release 32768 4096",
            "119999 111199 launch-request 0 0",
        ] + self.rows()[5:]
        self.assertTrue(hasattr(trace, "launch_gestures"), "gesture association is not implemented")
        self.assertEqual(trace.launch_gestures(rows), [
            ((32768, 4096), ((47616, 4096), (33280, 15360)), (33280, 15360), 0),
            ((32768, 4096), ((33280, -256), (32768, 4096)), (32768, 4096), 1),
        ])
        self.assertEqual(trace.observation(rows, 42, 60000), trace.observation(self.rows(), 42, 60000))
        with self.assertRaisesRegex(ValueError, "did not follow a release"):
            trace.launch_gestures(rows[:7] + ["119999 111199 launch-request 0 0"] + rows[7:])

    def test_counts_real_wait_returns_in_half_open_minutes(self):
        out = trace.observation(self.rows(), 42, 60000)
        self.assertEqual(len(out), 10)
        self.assertEqual(out[0], dict(minute=0, timer=0, other=1, protocol=1, external=0,
                                       clock_commits=0, other_commits=0))
        self.assertEqual(out[1]["protocol"], 1)
        self.assertEqual(out[-1]["protocol"], 0)

    def test_rejects_short_or_restarted_trace_and_wrong_first_picture(self):
        a = self.rows()
        for changed in (a[:-2], a[:3] + a, [a[0]] + a[2:]):
            with self.assertRaises(ValueError):
                trace.observation(changed, 42, 60000)
        with self.assertRaises(ValueError):
            trace.observation(a, 43, 60000)

    def test_disqualifies_keyboard_delivery_to_bough_and_marks_noise(self):
        a = self.rows()
        noisy = a[:5] + ["119999 111199 external 0 0"] + a[5:]
        self.assertEqual(trace.observation(noisy, 42, 60000)[0]["external"], 1)
        for kind in ("keyboard", "invalid"):
            with self.assertRaises(ValueError):
                trace.observation(a[:5] + [f"119999 111199 {kind} 0 0"] + a[5:], 42, 60000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
