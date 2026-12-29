"""Externally sample the one Canopy process and judge a complete clock trace."""

import importlib.util
import json
from pathlib import Path
import platform
import re
import subprocess
import time


SAMPLES = 600
SECOND_NS = 1_000_000_000
HERE = Path(__file__).resolve().parent


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def pid_of(path):
    if not path.is_file():
        return None
    header, newline, _ = path.read_text(encoding="utf-8").partition("\n")
    if not newline:
        return None
    match = re.fullmatch(r"BOUGH_TRACE 1 ([1-9][0-9]*)", header)
    if not match:
        raise ValueError("malformed Canopy trace header")
    return int(match[1])


def resident(host, pid):
    if host == "linux":
        root = Path("/proc") / str(pid)
        ident = (root / "stat").read_text(encoding="ascii").rsplit(")", 1)[1].split()[19]
        status = (root / "status").read_text(encoding="ascii")
        checked = (root / "stat").read_text(encoding="ascii").rsplit(")", 1)[1].split()[19]
        match = re.search(r"^VmRSS:\s+([0-9]+) kB$", status, re.M)
        if ident != checked or not match:
            raise ValueError("Canopy RSS missing or its process identity changed")
        size = int(match[1])
    elif host == "darwin":
        got = subprocess.run(["/bin/ps", "-p", str(pid), "-o", "rss=", "-o", "lstart="],
                             capture_output=True, text=True, timeout=3, check=True)
        size, ident = got.stdout.strip().split(maxsplit=1)
        size = int(size)
    else:
        raise ValueError(f"no resident-memory reader for {host}")
    if size <= 0:
        raise ValueError("Canopy has no readable resident set")
    return size, ident


def gather(server, trace_path):
    end = time.monotonic() + 25
    while time.monotonic() < end:
        pid = pid_of(trace_path)
        if pid is not None:
            break
        if server.poll() is not None:
            raise ValueError("server exited before the first clock trace")
        time.sleep(0.05)
    else:
        raise ValueError("no Canopy trace header")
    host = platform.system().lower()
    wall = time.time_ns()
    mono = time.monotonic_ns()
    minute = 60 * SECOND_NS
    begin = ((wall + 30 * SECOND_NS + minute - 1) // minute) * minute
    _, ident = resident(host, pid)
    samples = []
    for second in range(SAMPLES):
        scheduled = begin + second * SECOND_NS + SECOND_NS // 2
        due = mono + scheduled - wall
        time.sleep(max(0, (due - time.monotonic_ns()) / SECOND_NS))
        if server.poll() is not None:
            raise ValueError("server exited during the idle interval")
        size, who = resident(host, pid)
        nw = time.time_ns()
        nm = time.monotonic_ns()
        if who != ident:
            raise ValueError("Canopy was replaced during the idle interval")
        if abs((nw - wall) - (nm - mono)) > 250_000_000 or abs(nw - scheduled) > 300_000_000:
            raise ValueError(f"resident sample {second} missed its second")
        samples.append([second, size])
    return host, pid, ident, begin // 1_000_000, samples


def judge(capture, lines, judge_path, clock, out, *, owner_reaped=False):
    host, pid, ident, begin, rss = capture
    reader = module("bough_trace", HERE / "trace.py")
    idle = module("horizon_idle_judge", judge_path)
    buckets = reader.observation(lines, pid, begin, owner_reaped=owner_reaped)
    result = idle.assess(clock, rss, buckets)
    if clock:
        extra = module("bough_clock_budget", HERE / "clock_budget.py")
        result = extra.check(result, buckets)
    source = {"host": host, "machine": platform.machine(), "pid": pid, "process_start": ident,
              "start_unix_ms": begin, "rss_source": "VmRSS" if host == "linux" else "ps RSS",
              "clock": clock, "rss": rss, "buckets": buckets, "owner_reaped": owner_reaped}
    out.mkdir(parents=True, exist_ok=True)
    for name, value in (("idle-input.json", source), ("idle-result.json", result)):
        with (out / name).open("x", encoding="utf-8") as file:
            json.dump(value, file, sort_keys=True)
            file.write("\n")
    if result["status"] == "not_measured" or (host == "linux" and result["status"] != "pass"):
        raise ValueError("the clock idle trace did not pass; see idle-result.json")
    mode = "on" if clock else "off"
    status = result["status"] if host == "linux" else "diagnostic"
    print(f"BOUGH idle os={host} clock={mode} samples=600 minutes=10 budget={status}")
