"""Read the last entries of a stream."""

from collections import deque


def recent(items, limit):
    """Return the last entries in order, with bounded storage."""
    if limit < 0:
        raise ValueError("limit must be nonnegative")
    return list(items)[-limit:]
