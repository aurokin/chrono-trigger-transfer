"""Recognize only the tested Cathedral recruitment save family."""

from __future__ import annotations

from hashlib import sha256
from typing import Final, NamedTuple, TypedDict

from saveconv.games.chrono_trigger.inventory_state import inspect_inventory, mask_ordinary_inventory


class CathedralCheckpointState(TypedDict):
    """Serializable guard evidence; a matching fingerprint does not authorize writes."""

    fingerprint_sha256: str
    story_counter: int
    map_id: int
    x: int
    y: int
    roster: list[int]
    joined_mask: int
    queen_chamber_chest_open: bool
    queen_tower_chest_open: bool
    guardia_forest_power_tab_collected: bool
    hall_encounters_suppressed: bool


class _Layout(NamedTuple):
    size: int
    story: int
    map_id: int
    roster: int
    joined: int
    character_base: int
    character_stride: int
    character_ranges: tuple[tuple[int, int], ...]
    variable_ranges: tuple[tuple[int, int], ...]
    masked_ranges: tuple[tuple[int, int, int], ...]


# Each range is [start, end). Partial masks name only bits removed from the hash.
# Opaque bytes, ordered key inventory, roster, story and location remain bound.
# SNES 0x5AD is saved menu/battle RNG: data/inventory_transport_evidence.json.
CATHEDRAL_CHECKPOINT_LAYOUTS: Final[dict[str, _Layout]] = {
    "snes-raw": _Layout(
        0xA00,
        0x603,
        0x5F3,
        0x580,
        0x5AF,
        0x200,
        0x50,
        ((0x03, 0x19), (0x27, 0x31), (0x32, 0x41)),
        ((0x430, 0x43E), (0x59C, 0x59D), (0x5AD, 0x5AE), (0x5B0, 0x5EA), (0x7F1, 0x7F2)),
        ((0x43E, 0x44D, 0xE0), (0x44D, 0x45C, 0x80), (0x7E3, 0x7E4, 0x7F)),
    ),
    "ds-raw": _Layout(
        0x2800,
        0x228,
        0x428,
        0xD38,
        0xD41,
        0x45C,
        0x60,
        ((0x08, 0x1A), (0x1C, 0x24), (0x32, 0x4D)),
        (
            (0, 4),
            (0x416, 0x417),
            (0xC68, 0xC76),
            *((0xC98 + i * 0x10, 0xCA2 + i * 0x10) for i in range(8)),
            (0xD44, 0xD50),
            (0x21E8, 0x21EC),
        ),
        ((0xC76, 0xC85, 0xE0), (0xC85, 0xC94, 0x80), (0x408, 0x409, 0x7F)),
    ),
}

# Mirrored with mask provenance in data/cathedral_checkpoint_model.json.
# Keep runtime constants importable when the package is installed without repository data.
CATHEDRAL_CHECKPOINT_FINGERPRINTS: Final[dict[str, dict[str, str]]] = {
    "snes-raw": {
        "pre": "6b7a78b825b6f65cf2f31c085d48b0ef05125a3ec3db88749c79cba9e90fe33a",
        "post": "f2ed2973d2fdce0aa2d669b60718d45de0dd455fbd89a016b3f1ecfa0321f9c6",
        "post_organ": "37eed2cde5ae6bfa2ed0dc6fda3308177133eab0e8574a615771700b034f612b",
        "post_organ_return": "f1128a72d54aba51ee84c909342ef759d7cdb5cf3c740d1d6e740d59f30f0af1",
        "post_rescue": "538a7e8e720a77ac772e4fbbfc40787f5852dcaa24237bb73a21016b3575ed4c",
    },
    "ds-raw": {
        "pre": "2c5efc97dc8da1a60b8b05f1cc90e06ac611b9b821d727091aaf13bfd18eb9cb",
        "post_organ": "f8caf6bd291165818abe9cee48a229f60271a5e914ea7cb6707128a7bd039f1a",
        "post_rescue": "c4d16b58dbb27a87c4056732af33aa8f401cc92ee9d6841215835d71e1201d8a",
        "post_rescue_return": "45fa688688aa477d11d7a3f51c28afa9c3e133a3c65d0e66c3017803f1263995",
        "post_organ_treasure_return": (
            "d23579184606dc76c13372709a15785564f4f0a836a117d22bc500f37ebcb5e3"
        ),
    },
}


def build_cathedral_checkpoint_state(
    slot_bytes: bytes,
    format_id: str,
) -> CathedralCheckpointState:
    """Hash a complete selected slot after removing only documented variable fields.

    This deliberately retains unrelated save-history differences. Unsupported formats
    and truncated or oversized slots cannot produce checkpoint guard evidence.
    """

    if format_id not in CATHEDRAL_CHECKPOINT_LAYOUTS:
        raise ValueError(f"unsupported Cathedral checkpoint format: {format_id}")
    layout = CATHEDRAL_CHECKPOINT_LAYOUTS[format_id]
    if len(slot_bytes) != layout.size:
        raise ValueError(f"expected {layout.size} bytes for {format_id}, got {len(slot_bytes)}")
    masked = bytearray(slot_bytes)
    mask_ordinary_inventory(masked, format_id, inspect_inventory(slot_bytes, format_id))
    for start, end in layout.variable_ranges:
        masked[start:end] = bytes(end - start)
    for index in range(7):
        base = layout.character_base + index * layout.character_stride
        for start, end in layout.character_ranges:
            masked[base + start : base + end] = bytes(end - start)
    for start, end, mask in layout.masked_ranges:
        for offset in range(start, end):
            masked[offset] &= 0xFF ^ mask
    return {
        "fingerprint_sha256": sha256(masked).hexdigest(),
        "story_counter": slot_bytes[layout.story],
        "map_id": int.from_bytes(slot_bytes[layout.map_id : layout.map_id + 2], "little"),
        "x": slot_bytes[layout.map_id + 2],
        "y": slot_bytes[layout.map_id + 3],
        "roster": list(slot_bytes[layout.roster : layout.roster + 9]),
        "joined_mask": slot_bytes[layout.joined],
        "queen_chamber_chest_open": bool(slot_bytes[layout.story + 4] & 0x40),
        "queen_tower_chest_open": bool(slot_bytes[layout.story + 0x1E] & 8),
        "guardia_forest_power_tab_collected": bool(slot_bytes[layout.story + 0x1D3] & 8),
        "hall_encounters_suppressed": bool(slot_bytes[layout.story + 0xF3] & 8),
    }
