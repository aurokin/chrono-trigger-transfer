"""Recognize only the tested Cathedral Cathedral recruitment save family."""

from __future__ import annotations

from hashlib import sha256
from typing import Final, NamedTuple, TypedDict


class CathedralCheckpointState(TypedDict):
    """Serializable guard evidence; a matching fingerprint does not authorize writes."""

    fingerprint_sha256: str
    story_counter: int
    map_id: int
    x: int
    y: int
    roster: list[int]
    joined_mask: int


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
# Opaque bytes, inventory, roster, story and location remain signature-bound.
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
        ((0x430, 0x43E), (0x59C, 0x59D), (0x5B0, 0x5EA), (0x7F1, 0x7F2)),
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
        "pre": "73ff27c1963bfd842d8401ca4a7e16ebe561c376e6486db2197b67bed535f5fa",
        "post": "96054b5e6daea7c95888549b322d3bcc684e24e8ca716cee7927f52a0590fa50",
        "post_organ": "2c29b5dad758879dbad98094b11f02b82a9aebebb6a394f37145552680960ab7",
    },
    "ds-raw": {
        "pre": "492f484d46f27c4544d71975e37d81a50fd6bac38baaec2d03cb1114da169e7f",
        "post": "95905ae68d7c4cc3a9234e5807d76ca328d5e69010d7437a31a79f0d8fb28ccf",
        "post_organ": "e97de19120e07b892a1af505117f5fc28c0d5808b795ec1b7fe34eb8d62b493c",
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
    }
