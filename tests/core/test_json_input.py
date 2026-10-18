from __future__ import annotations

from pathlib import Path

import pytest

from saveconv.core.json_input import JsonInputError, read_json


def test_read_json_accepts_a_utf8_byte_order_mark(tmp_path: Path) -> None:
    path = tmp_path / "notepad.json"
    path.write_bytes(b'\xef\xbb\xbf{"game": "chrono-trigger"}')

    assert read_json(path) == {"game": "chrono-trigger"}


@pytest.mark.parametrize(
    ("payload", "reason"),
    [
        (b'{"game": ', "Expecting value"),
        (b'{"game": "\xff"}', "not UTF-8 text"),
        (b"[" * 100_000, "nesting is too deep"),
    ],
    ids=["syntax", "latin1", "deep"],
)
def test_read_json_reports_unreadable_content_as_one_error_type(
    tmp_path: Path, payload: bytes, reason: str
) -> None:
    path = tmp_path / "input.json"
    path.write_bytes(payload)

    with pytest.raises(JsonInputError, match=reason):
        read_json(path)
