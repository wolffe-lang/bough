"""The stricter clock check, applied only to an idle judge result."""


def check(judged, buckets):
    """Keep the idle judge's verdict and require one minute wake and paint when on."""
    if judged.get("status") != "pass":
        return dict(judged)
    if len(buckets) != 10 or any(row.get("minute") != i for i, row in enumerate(buckets)):
        return {**judged, "status": "not_measured", "reason": "expected ten validated clock-on minutes"}
    missed = [i for i, row in enumerate(buckets)
              if (row.get("timer"), row.get("other"), row.get("clock_commits")) != (1, 0, 1)]
    return {**judged, "status": "fail" if missed else "pass", "minutes": missed}
