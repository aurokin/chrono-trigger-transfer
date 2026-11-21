"""DS regions reset at New Game+ start, shared by campaign and sidecar planning.

ARM9 0x02029C28 clears the minimap and script block, initializes the area registry
and calls the Arena initializer (0x0204C6F4). Both M13 native New Game+ saves match
these values byte for byte. See docs/implementation/ds-history-validation.md.
"""

from typing import Final

from saveconv.games.chrono_trigger.story_state import EVENTS_OFFSET

CYCLE_EVENT: Final[tuple[int, int]] = (0x1FB, 0x45)
HISTORY_REGIONS: Final[dict[str, tuple[int, int]]] = {
    "minimap": (0xD8A, 0x12C0),
    "area_registry": (0x209C, 0x10),
}
# Progress ownership excludes the Arena play-time mirror and unrelated script bits.
PROGRESS_REGIONS: Final[dict[str, dict[int, int]]] = {
    "arena": {
        **dict.fromkeys(range(0x2134, 0x2137), 0xFF),
        0x2137: 0x0C,
        **dict.fromkeys(range(0x217C, 0x21E8), 0xFF),
        **dict.fromkeys(range(0x21EC, 0x21F0), 0xFF),
    },
    "ds_areas": {0x2133: 0xFF, **dict.fromkeys(range(0x2139, 0x215B), 0xFF), 0x2167: 0xFF},
}
CLEARED_PER_CYCLE: Final[frozenset[str]] = frozenset({*HISTORY_REGIONS, *PROGRESS_REGIONS})
# DS-only items the New Game+ start takes out of the bag: ARM9 0x02029F38 removes every entry
# whose item record (tables 0x02060110 consumables, 0x02060214 keys) has flag 0x10 in byte 0.
# DS-only gear has no such flag; worn gear goes to the bag first (0x02029DF8). Native c3-ds
# lost exactly 0x401C, 0x401D, 0x401F, 0x4020 and 0x501D
# (data/m43_ngplus_return_validation.json).
REMOVED_AT_START: Final[frozenset[int]] = frozenset(
    (*range(0x401C, 0x4021), *range(0x5019, 0x5025))
)


def start_values(current: bytes) -> dict[int, int]:
    """Reset owned cycle regions, preserving unowned bits. The Arena init sets +0x5F=2;
    the area init sets bits 0,21,44,63,75,82,91 from ROM table 0x0205511C."""

    values = {
        offset: 0
        for start, length in HISTORY_REGIONS.values()
        for offset in range(start, start + length)
    }
    for masks in PROGRESS_REGIONS.values():
        values.update({offset: current[offset] & ~mask & 0xFF for offset, mask in masks.items()})
    for bit in (0, 21, 44, 63, 75, 82, 91):
        values[0x209C + bit // 8] |= 1 << (bit % 8)
    values[0x21DB] = 0x02
    values[EVENTS_OFFSET["ds-raw"] + CYCLE_EVENT[0]] = CYCLE_EVENT[1]
    return values
