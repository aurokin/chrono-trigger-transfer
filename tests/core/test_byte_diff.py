"""Changed ranges cover differences, including inserted or removed trailing bytes."""

import pytest

from saveconv.core.byte_diff import build_changed_ranges


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        (b"", b"", ()),
        (b"abc", b"abc", ()),
        (b"abc", b"xyz", ({"start": 0, "end": 3},)),
        (b"abcde", b"xbyze", ({"start": 0, "end": 1}, {"start": 2, "end": 4})),
        (b"a", b"abc", ({"start": 1, "end": 3},)),
        (b"abc", b"a", ({"start": 1, "end": 3},)),
        (b"ab", b"xyz", ({"start": 0, "end": 3},)),
    ],
)
def test_changed_ranges(
    before: bytes, after: bytes, expected: tuple[dict[str, int], ...]
) -> None:
    assert build_changed_ranges(before, after) == expected
