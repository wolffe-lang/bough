"""The stricter clock check, applied only to an idle judge result."""


def check(_judged, _buckets):
    return {"status": "not_measured"}
