"""The Blackbird confiscation stash, which SNES and DS encode differently.

When Dalton confiscates the party's gear (script 0x10D at location 0x173 on both ROMs) the
game stashes each active party slot's gear in events 0x0BB..0x0C6 and sets 0x0BA bit 0; the
restore (script 0x113) clears bit 0 and sets bit 7. The stash bytes stay behind afterwards.
SNES stores one byte per piece: helmet, armor, weapon, accessory for party slots 0..2. DS
stores helmet and armor as u16 item IDs in the same events and weapon and accessory as u16
values in its DS-only script block at slot 0x216D + 4k (DS-only opcodes 78/74). Evidence:
the static traces under docs/implementation/campaign-differential-validation.md.
"""

from __future__ import annotations

from typing import Final

from saveconv.games.chrono_trigger.crosswalk import (
    ds_slot_equipment_to_snes,
    snes_slot_equipment_to_ds,
)
from saveconv.games.chrono_trigger.story_state import StoryFormat, StoryRecord

STASH_EVENTS: Final[range] = range(0x0BB, 0x0C7)
DS_STASH_BLOCK: Final[int] = 0x216D
_FLAGS: Final[tuple[int, int]] = (0x0BA, 0x81)  # bit 0 while live, bit 7 after the restore
_PARTY_SLOTS: Final[int] = 3
# SNES byte order of one party slot's stash entry.
_SNES_ORDER: Final[tuple[str, ...]] = ("helmet", "armor", "weapon", "accessory")


def written(record: StoryRecord) -> bool:
    """Whether the confiscation has stashed gear in this record's events."""

    index, mask = _FLAGS
    return bool(record.events[index] & mask)


def _u16(data: bytes, offset: int) -> int:
    return int.from_bytes(data[offset : offset + 2], "little")


def _empty_entry(source: StoryRecord, source_slot: bytes, party: int) -> bool:
    base = STASH_EVENTS.start + 4 * party
    values = list(source.events[base : base + 4])
    if source.format_id == "ds-raw":
        start = DS_STASH_BLOCK + 4 * party
        values.extend(source_slot[start : start + 4])
    return not any(values)


def translate(
    source: StoryRecord, source_slot: bytes, target_format: StoryFormat
) -> tuple[dict[int, int], dict[int, int]] | str:
    """The stash in the target encoding: event bytes by index and, on DS output, DS-only
    script-block bytes by slot offset; or why an item cannot be carried."""

    events: dict[int, int] = {}
    block: dict[int, int] = {}
    for party in range(_PARTY_SLOTS):
        base = STASH_EVENTS.start + 4 * party
        if _empty_entry(source, source_slot, party):
            # Nothing was stashed for this party slot: zeros on both platforms.
            events.update(dict.fromkeys(range(base, base + 4), 0))
            if target_format == "ds-raw":
                start = DS_STASH_BLOCK + 4 * party
                block.update(dict.fromkeys(range(start, start + 4), 0))
            continue
        if target_format == "ds-raw":
            snes = dict(zip(_SNES_ORDER, source.events[base : base + 4], strict=True))
            ds = {part: snes_slot_equipment_to_ds(part, item) for part, item in snes.items()}
            missing = [part for part, item in ds.items() if item is None]
            if missing:
                return f"stashed {', '.join(missing)} of party slot {party} has no DS equivalent"
            for offset, part, target in (
                (base, "helmet", events),
                (base + 2, "armor", events),
                (DS_STASH_BLOCK + 4 * party, "weapon", block),
                (DS_STASH_BLOCK + 4 * party + 2, "accessory", block),
            ):
                value = ds[part]
                assert value is not None
                target.update({offset: value & 0xFF, offset + 1: value >> 8})
        else:
            ds_values = {
                "helmet": _u16(source.events, base),
                "armor": _u16(source.events, base + 2),
                "weapon": _u16(source_slot, DS_STASH_BLOCK + 4 * party),
                "accessory": _u16(source_slot, DS_STASH_BLOCK + 4 * party + 2),
            }
            snes = {part: ds_slot_equipment_to_snes(part, item) for part, item in ds_values.items()}
            missing = [part for part, item in snes.items() if item is None]
            if missing:
                return (
                    f"stashed {', '.join(missing)} of party slot {party} has no SNES equivalent"
                )
            for position, part in enumerate(_SNES_ORDER):
                value = snes[part]
                assert value is not None
                events[base + position] = value
    return events, block
