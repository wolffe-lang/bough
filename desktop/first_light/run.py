"""Check the visible bar, reserved room, and ordinary-window input."""

import argparse
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time


HERE = Path(__file__).resolve().parent
owned_spec = importlib.util.spec_from_file_location("owned_shutdown", HERE / "owned_shutdown.py")
owned_shutdown = importlib.util.module_from_spec(owned_spec)
owned_spec.loader.exec_module(owned_shutdown)
EXPECTED = [
    "BOUGH first-light panel=1",
    "BOUGH first-light room=1024x737 content=678x447",
    "BOUGH first-light keyboard=ordinary",
]


def read(path):
    if path.is_file():
        return path.read_text(encoding="utf-8").splitlines()
    return []


def wait_for_stage(server, log, stage):
    until = time.monotonic() + 25
    while time.monotonic() < until:
        if stage in read(log):
            return
        if server.poll() is not None:
            raise ValueError(f"Horizon exited before {stage}: {server.returncode}")
        time.sleep(0.05)
    raise ValueError(f"timed out waiting for {stage}")


def diagnostics(*paths):
    for path in paths:
        if path.is_file():
            with path.open("rb") as source:
                size = source.seek(0, os.SEEK_END)
                source.seek(max(0, size - 8192))
                for line in source.read(8192).decode("utf-8", errors="replace").splitlines():
                    print(f"diagnostic {path.name}: {line}", file=sys.stderr)


def finish(server):
    if server.poll() is None:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=5)


def run(args, work):
    link = work / "display"
    if len(os.fsencode(link / "display-1")) >= 104 or len(os.fsencode(link / "mem" / ("x" * 32))) > 108:
        raise ValueError("the scratch path is too long for the display socket or pool")
    canopy = str(args.canopy.resolve())
    if any(c.isspace() for c in canopy):
        raise ValueError("the shell executable path cannot have whitespace")
    home = work / "home"
    home.mkdir()
    gate = work / "open-fixture"
    trace = work / "bough.events"
    stdout = work / "horizon.stdout"
    stderr = work / "horizon.stderr"
    env = dict(os.environ, HOME=str(home), SHELL="/bin/sh", LC_ALL="C", CANOPY_FIRST_LIGHT_TRACE=str(trace),
               CANOPY_CLOCK=args.idle if args.idle else "on")
    env.pop("HORIZON_FD", None)
    env.pop("HORIZON_SOCKET", None)
    scenario = HERE / "scenario.txt"
    if args.idle:
        long_run = work / "clock.scenario"
        long_run.write_text(scenario.read_text(encoding="utf-8") + "pause 700000\nwait shell 1\n", encoding="utf-8")
        scenario = long_run
    cmd = [str(args.server.resolve()), "--screen", "1024x769", "--scenario", str(scenario),
           "--shell", canopy, str(link), "--", sys.executable, "-I", "-B", str(HERE / "gate.py"),
           str(gate), str(args.ordinary.resolve())]
    with stdout.open("x", encoding="utf-8") as o, stderr.open("x", encoding="utf-8") as e:
        server = subprocess.Popen(cmd, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=o, stderr=e)
        failed = True
        try:
            wait_for_stage(server, stdout, EXPECTED[0])
            identity = owned_shutdown.capture(trace)
            gate.touch(exist_ok=False)
            capture = None
            if args.idle:
                wait_for_stage(server, stdout, EXPECTED[-1])
                idle_spec = importlib.util.spec_from_file_location("bough_idle", HERE / "idle.py")
                sampler = importlib.util.module_from_spec(idle_spec)
                idle_spec.loader.exec_module(sampler)
                capture = sampler.gather(server, trace)
                if (capture[1], capture[2]) != identity:
                    raise ValueError("Canopy was replaced before the quiet interval")
            if server.wait(timeout=130 if args.idle else 30) != 0:
                raise ValueError(f"Horizon scenario exited {server.returncode}")
            seen = [line for line in read(stdout) if line.startswith("BOUGH first-light ")]
            if seen != EXPECTED:
                raise ValueError("Horizon did not report the three first-light checks in order")
            spec = importlib.util.spec_from_file_location("bough_trace", HERE / "trace.py")
            reader = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(reader)
            lines, owner_reaped = owned_shutdown.finish(trace, identity)
            reader.first_light(lines, owner_reaped=owner_reaped)
            if owner_reaped:
                print("PASS first-light.owned-panel-exited")
            if args.idle:
                args.report.mkdir(parents=True, exist_ok=False)
                for path in (stdout, stderr, trace):
                    (args.report / path.name).write_bytes(path.read_bytes())
                sampler.judge(capture, lines, args.judge, args.idle == "on", args.report, owner_reaped=owner_reaped)
            failed = False
        finally:
            try:
                finish(server)
            finally:
                if failed:
                    diagnostics(stdout, stderr, trace)
    for name in ("mapping", "work-area", "keyboard"):
        print(f"PASS first-light.{name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("server", "canopy", "ordinary", "scratch"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--idle", choices=("on", "off"))
    parser.add_argument("--judge", type=Path, help="pinned Horizon idle judge")
    parser.add_argument("--report", type=Path, help="fresh output directory for an idle comparison")
    args = parser.parse_args()
    if args.idle and (args.judge is None or args.report is None):
        parser.error("--idle also needs --judge and --report")
    try:
        with tempfile.TemporaryDirectory(prefix="b-", dir=args.scratch.resolve()) as work:
            run(args, Path(work))
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        print(f"first-light: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
