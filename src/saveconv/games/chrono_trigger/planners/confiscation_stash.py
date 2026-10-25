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

from dataclasses import dataclass, field
from typing import Final

from saveconv.games.chrono_trigger.crosswalk import (
    EMPTY_EQUIPMENT,
    ds_slot_equipment_to_snes,
    snes_slot_equipment_to_ds,
)
from saveconv.games.chrono_trigger.inventory_state import ds_exclusive
from saveconv.games.chrono_trigger.story_state import StoryFormat, StoryRecord

STASH_EVENTS: Final[range] = range(0x0BB, 0x0C7)
DS_STASH_BLOCK: Final[int] = 0x216D
_FLAGS: Final[tuple[int, int]] = (0x0BA, 0x81)  # bit 0 while live, bit 7 after the restore
FLAG_EVENT: Final[int] = _FLAGS[0]
_PARTY_SLOTS: Final[int] = 3
# SNES byte order of one party slot's stash entry.
_SNES_ORDER: Final[tuple[str, ...]] = ("helmet", "armor", "weapon", "accessory")


def stash_field(party: int, part: str) -> str:
    return f"canonical.progress.blackbird_stash[{party}].{part}"


def ds_offsets(party: int, events_base: int) -> dict[str, int]:
    """Slot offsets of one party slot's DS stash pieces (u16 each)."""

    base = events_base + STASH_EVENTS.start + 4 * party
    block = DS_STASH_BLOCK + 4 * party
    return {"helmet": base, "armor": base + 2, "weapon": block, "accessory": block + 2}


@dataclass(frozen=True)
class Translation:
    """The stash in the target encoding: event bytes by index and, on DS output, DS-only
    script-block bytes by slot offset. ``pieces`` holds every DS stash piece by (party slot,
    part) on DS output; ``dropped`` the DS-only pieces SNES output leaves empty."""

    events: dict[int, int] = field(default_factory=dict[int, int])
    block: dict[int, int] = field(default_factory=dict[int, int])
    pieces: dict[tuple[int, str], int] = field(default_factory=dict[tuple[int, str], int])
    dropped: dict[tuple[int, str], int] = field(default_factory=dict[tuple[int, str], int])


def live(flags: int) -> bool:
    """Whether event 0x0BA ``flags`` say the gear is confiscated and not yet given back."""

    return bool(flags & 0x01) and not flags & 0x80


def returned(flags: int) -> bool:
    """Whether event 0x0BA ``flags`` say the restore already gave the gear back."""

    return bool(flags & 0x80) and not flags & 0x01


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
) -> Translation | str:
    """The stash in the target encoding, or why an item cannot be carried. A DS-only piece
    becomes the SNES empty placeholder and is listed in ``dropped``."""

    result = Translation()
    for party in range(_PARTY_SLOTS):
        base = STASH_EVENTS.start + 4 * party
        if _empty_entry(source, source_slot, party):
            # Nothing was stashed for this party slot: zeros on both platforms.
            result.events.update(dict.fromkeys(range(base, base + 4), 0))
            if target_format == "ds-raw":
                result.pieces.update({(party, part): 0 for part in _SNES_ORDER})
                start = DS_STASH_BLOCK + 4 * party
                result.block.update(dict.fromkeys(range(start, start + 4), 0))
            continue
        failure = (
            _to_ds(source, party, result)
            if target_format == "ds-raw"
            else _to_snes(source, source_slot, party, result)
        )
        if failure is not None:
            return failure
    return result


def _to_ds(source: StoryRecord, party: int, result: Translation) -> str | None:
    base = STASH_EVENTS.start + 4 * party
    snes = dict(zip(_SNES_ORDER, source.events[base : base + 4], strict=True))
    ds = {part: snes_slot_equipment_to_ds(part, item) for part, item in snes.items()}
    missing = [part for part, item in ds.items() if item is None]
    if missing:
        return f"stashed {', '.join(missing)} of party slot {party} has no DS equivalent"
    for offset, part, target in (
        (base, "helmet", result.events),
        (base + 2, "armor", result.events),
        (DS_STASH_BLOCK + 4 * party, "weapon", result.block),
        (DS_STASH_BLOCK + 4 * party + 2, "accessory", result.block),
    ):
        value = ds[part]
        assert value is not None
        target.update({offset: value & 0xFF, offset + 1: value >> 8})
        result.pieces[(party, part)] = value
    return None


def _to_snes(
    source: StoryRecord, source_slot: bytes, party: int, result: Translation
) -> str | None:
    base = STASH_EVENTS.start + 4 * party
    ds_values = {
        "helmet": _u16(source.events, base),
        "armor": _u16(source.events, base + 2),
        "weapon": _u16(source_slot, DS_STASH_BLOCK + 4 * party),
        "accessory": _u16(source_slot, DS_STASH_BLOCK + 4 * party + 2),
    }
    snes: dict[str, int | None] = {}
    for part, item in ds_values.items():
        if ds_exclusive(item, part):
            result.dropped[(party, part)] = item
            snes[part] = EMPTY_EQUIPMENT[part][0]
        else:
            snes[part] = ds_slot_equipment_to_snes(part, item)
    missing = [part for part, item in snes.items() if item is None]
    if missing:
        return f"stashed {', '.join(missing)} of party slot {party} has no SNES equivalent"
    for position, part in enumerate(_SNES_ORDER):
        value = snes[part]
        assert value is not None
        result.events[base + position] = value
    return None
