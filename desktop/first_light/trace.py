"""Read recorded waits and commits without manufacturing observations."""

import re


MINUTE_MS = 60_000
MINUTES = 10
COUNTERS = {"protocol", "other", "external", "timer"}
LAUNCH = {"launch-request", "launch-started"}
POINTER = {"pointer-enter", "pointer-motion", "pointer-press", "pointer-release", "pointer-leave", "pointer-gone"}
COMMITS = {"commit": "other_commits", "clock-commit": "clock_commits", "list-commit": "other_commits"}


def first_light(lines, *, owner_reaped=False):
    header = re.fullmatch(r"BOUGH_TRACE 1 ([1-9][0-9]*)", lines[0]) if lines else None
    if not header:
        raise ValueError("invalid Canopy trace header")
    records = []
    wall_before = mono_before = -1
    saw_picture = ended = False
    for line in lines[1:]:
        if ended:
            raise ValueError("data follows the Canopy trace end")
        fields = line.split()
        if len(fields) != 5:
            raise ValueError("malformed trace observation")
        wall, mono, w, h = map(int, fields[:2] + fields[3:])
        kind = fields[2]
        if min(wall, mono) < 0 or wall < wall_before or mono < mono_before:
            raise ValueError("the trace clock went backwards")
        wall_before, mono_before = wall, mono
        if kind == "keyboard":
            raise ValueError("a keyboard event went to the passive bar")
        if kind == "commit":
            if w <= 0 or h <= 0:
                raise ValueError("invalid committed picture")
            if not saw_picture and (w, h) != (1024, 32):
                raise ValueError("the first Bough picture was not 1024x32")
            saw_picture = True
        elif kind in {"clock-commit", "list-commit"} and saw_picture and 0 < w < 1024 and 0 < h < 32:
            pass
        elif kind in POINTER and all(-(1 << 31) <= v < (1 << 31) for v in (w, h)):
            pass
        elif kind in COUNTERS | LAUNCH and w == h == 0:
            pass
        elif kind == "end" and w == h == 0:
            ended = True
        else:
            raise ValueError(f"unknown or invalid trace observation: {kind}")
        records.append((wall, kind))
    if not saw_picture or not (ended or owner_reaped):
        raise ValueError("the trace lacks a picture or an orderly end")
    return int(header[1]), records


def launch_gestures(lines):
    """Return press, motions, release and count of sends for each primary gesture."""
    seen = []
    pressed, previous = None, None
    moves = []
    for line in lines[1:]:
        _, _, kind, x, y = line.split()
        if kind in POINTER:
            point = int(x), int(y)
            if kind == "pointer-press":
                if pressed is not None:
                    raise ValueError("gesture trace has a press before its previous release")
                pressed, moves = point, []
            elif kind == "pointer-motion" and pressed is not None:
                moves.append(point)
            elif kind == "pointer-release":
                if pressed is None:
                    raise ValueError("gesture trace has a release without a press")
                seen.append((pressed, tuple(moves), point, 0))
                pressed = None
        elif kind == "launch-request":
            if previous != "pointer-release":
                raise ValueError("launch request did not follow a release")
            press, path, release, count = seen[-1]
            seen[-1] = (press, path, release, count + 1)
        previous = kind
    if pressed is not None:
        raise ValueError("gesture trace ended before release")
    return seen


def observation(lines, pid, begin, *, owner_reaped=False):
    found, records = first_light(lines, owner_reaped=owner_reaped)
    if found != pid:
        raise ValueError("trace header does not name the sampled Canopy")
    if begin <= 0 or begin % MINUTE_MS:
        raise ValueError("the measured interval does not start on a minute boundary")
    if not any(kind == "commit" and wall < begin for wall, kind in records) or records[-1][0] < begin + MINUTES * MINUTE_MS:
        raise ValueError("trace does not cover the complete quiet interval")
    counters = [dict(minute=i, timer=0, other=0, protocol=0, external=0,
                     clock_commits=0, other_commits=0) for i in range(MINUTES)]
    for wall, kind in records:
        minute = (wall - begin) // MINUTE_MS
        if 0 <= minute < MINUTES and kind not in POINTER | LAUNCH | {"end"}:
            key = COMMITS.get(kind, kind)
            counters[minute][key] += 1
    return counters
