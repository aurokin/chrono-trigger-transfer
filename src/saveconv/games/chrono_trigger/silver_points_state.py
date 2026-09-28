"""Separate, bounded guard evidence for ordinary-world Silver Point exchange."""

from __future__ import annotations

from typing import TypedDict

from saveconv.games.chrono_trigger.checkpoint_state import (
    CATHEDRAL_CHECKPOINT_LAYOUTS,
    build_cathedral_checkpoint_state,
)


class SilverPointsState(TypedDict):
    fingerprint_sha256: str
    story_counter: int
    map_id: int
    household: list[int]
    fair_history: list[int]


def build_silver_points_state(slot_bytes: bytes, format_id: str) -> SilverPointsState:
    """Remove only the balance beyond the established checkpoint normalization.

    Keep this fingerprint separate: existing checkpoint and cat/candy profiles
    must continue binding Silver Points. DS saved scene locals and both formats'
    household bytes remain bound; a matching hash is not permission to write.
    """

    checkpoint = build_cathedral_checkpoint_state(slot_bytes, format_id)
    event_base = CATHEDRAL_CHECKPOINT_LAYOUTS[format_id].story
    normalized = bytearray(slot_bytes)
    normalized[event_base + 0x52] = 0
    fingerprint = build_cathedral_checkpoint_state(bytes(normalized), format_id)
    return {
        "fingerprint_sha256": fingerprint["fingerprint_sha256"],
        "story_counter": checkpoint["story_counter"],
        "map_id": checkpoint["map_id"],
        "household": [slot_bytes[event_base + offset] for offset in (0x53, 0x5D, 0x5E, 0x5F)],
        "fair_history": list(slot_bytes[event_base + 0x54 : event_base + 0x56]),
    }
