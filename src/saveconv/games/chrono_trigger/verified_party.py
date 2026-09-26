"""Verified DS active-party mapping for Chrono Trigger."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Final, cast


def _load_verified_party_payload() -> dict[str, object]:
    data_path = Path(__file__).resolve().parents[4] / "data" / "verified_party_ids.json"
    return json.loads(data_path.read_text(encoding="utf-8"))


_VERIFIED_PARTY_PAYLOAD: Final[dict[str, object]] = _load_verified_party_payload()
_VERIFIED_PARTY_IDS_RAW = cast(
    dict[str, str | None],
    _VERIFIED_PARTY_PAYLOAD["verified_party_ids"],
)

PARTY_EMPTY_SENTINEL: Final[int] = cast(int, _VERIFIED_PARTY_PAYLOAD["empty_sentinel"])
PARTY_ID_TO_NAME: Final[dict[int, str]] = {
    int(key): value
    for key, value in _VERIFIED_PARTY_IDS_RAW.items()
    if value is not None and int(key) != PARTY_EMPTY_SENTINEL
}
PARTY_NAME_TO_ID: Final[dict[str, int]] = {
    value: key for key, value in PARTY_ID_TO_NAME.items()
}
# Native removal retains the character ID with bit 7 set; see the SNES roster
# and DS rescue-scene evidence. Values 0x87..0xFF remain unsupported.
PARTY_INACTIVE_IDS: Final[frozenset[int]] = frozenset(0x80 | value for value in PARTY_ID_TO_NAME)
