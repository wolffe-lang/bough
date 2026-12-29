import importlib.util
from pathlib import Path
import unittest


spec = importlib.util.spec_from_file_location("clock_budget", Path(__file__).with_name("clock_budget.py"))
budget = importlib.util.module_from_spec(spec)
spec.loader.exec_module(budget)


def quiet():
    return [dict(minute=i, timer=1, other=0, protocol=0, external=0,
                 clock_commits=1, other_commits=0) for i in range(10)]


class ClockBudgetRows(unittest.TestCase):
    def test_one_timer_one_commit_and_separate_protocol_wakes(self):
        buckets = quiet()
        buckets[2]["protocol"] = 3
        self.assertEqual(budget.check({"status": "pass"}, buckets)["status"], "pass")

    def test_two_timer_wakes_in_one_minute_violate_the_stricter_limit(self):
        buckets = quiet()
        buckets[5]["timer"] = 2
        report = budget.check({"status": "pass"}, buckets)
        self.assertEqual(report["status"], "fail")
        self.assertEqual(report["minutes"], [5])

    def test_total_wakes_do_not_cover_a_missed_timer_or_a_self_wake(self):
        buckets = quiet()
        buckets[0]["timer"], buckets[0]["other"] = 0, 1
        buckets[3]["clock_commits"] = 0
        report = budget.check({"status": "pass"}, buckets)
        self.assertEqual(report["status"], "fail")
        self.assertEqual(report["minutes"], [0, 3])

    def test_clock_policy_cannot_upgrade_a_failed_or_missing_idle_verdict(self):
        for status in ("fail", "not_measured"):
            self.assertEqual(budget.check({"status": status}, quiet())["status"], status)


if __name__ == "__main__":
    unittest.main(verbosity=2)
