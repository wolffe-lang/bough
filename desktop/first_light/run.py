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
EXPECTED = [
    "BOUGH first-light panel=1",
    "BOUGH first-light room=1024x737 content=678x447",
    "BOUGH first-light keyboard=ordinary",
]


def read(path):
    if path.is_file():
        return path.read_text(encoding="utf-8").splitlines()
    return []


def wait_for_panel(server, log):
    until = time.monotonic() + 25
    while time.monotonic() < until:
        if EXPECTED[0] in read(log):
            return
        if server.poll() is not None:
            raise ValueError(f"Horizon exited before showing the bar: {server.returncode}")
        time.sleep(0.05)
    raise ValueError("no visible bar")


def wait_for_trace(path):
    until = time.monotonic() + 8
    while time.monotonic() < until:
        lines = read(path)
        if lines and lines[-1].endswith(" end 0 0"):
            return lines
        time.sleep(0.05)
    raise ValueError("Bough did not finish its trace")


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
    env = dict(os.environ, HOME=str(home), SHELL="/bin/sh", LC_ALL="C", CANOPY_FIRST_LIGHT_TRACE=str(trace))
    env.pop("HORIZON_FD", None)
    env.pop("HORIZON_SOCKET", None)
    cmd = [str(args.server.resolve()), "--screen", "1024x769", "--scenario", str(HERE / "scenario.txt"),
           "--shell", canopy, str(link), "--", sys.executable, "-I", "-B", str(HERE / "gate.py"),
           str(gate), str(args.ordinary.resolve())]
    with stdout.open("x", encoding="utf-8") as o, stderr.open("x", encoding="utf-8") as e:
        server = subprocess.Popen(cmd, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=o, stderr=e)
        failed = True
        try:
            wait_for_panel(server, stdout)
            gate.touch(exist_ok=False)
            if server.wait(timeout=30) != 0:
                raise ValueError(f"Horizon scenario exited {server.returncode}")
            seen = [line for line in read(stdout) if line.startswith("BOUGH first-light ")]
            if seen != EXPECTED:
                raise ValueError("Horizon did not report the three first-light checks in order")
            spec = importlib.util.spec_from_file_location("bough_trace", HERE / "trace.py")
            reader = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(reader)
            reader.first_light(wait_for_trace(trace))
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
    args = parser.parse_args()
    try:
        with tempfile.TemporaryDirectory(prefix="b-", dir=args.scratch.resolve()) as work:
            run(args, Path(work))
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        print(f"first-light: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
