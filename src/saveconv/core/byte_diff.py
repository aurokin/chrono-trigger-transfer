"""Byte-range comparisons shared by conversion reports."""

from __future__ import annotations

from itertools import pairwise


def build_changed_ranges(before: bytes, after: bytes) -> tuple[dict[str, int], ...]:
    """Return contiguous changed byte ranges between two byte strings."""

    changed_offsets = [
        index
        for index in range(max(len(before), len(after)))
        if (before[index] if index < len(before) else None)
        != (after[index] if index < len(after) else None)
    ]
    if not changed_offsets:
        return ()
    ranges: list[dict[str, int]] = []
    start = changed_offsets[0]
    end = start + 1
    for previous, current in pairwise(changed_offsets):
        if current == previous + 1:
            end = current + 1
            continue
        ranges.append({"start": start, "end": end})
        start = current
        end = current + 1
    ranges.append({"start": start, "end": end})
    return tuple(ranges)
