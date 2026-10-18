"""The Epoch and the Dactyls: world-map vehicle state the campaign carries as story (M11).

Both games save the same WRAM block: SNES slot 0x803..0x815 is 7E:027E..027F and
7E:0290..02A0 (loader table FF:FA7B); the DS serializer (0x0202D22C) writes the same fields
into its slot with alignment padding. Coordinates are world-map pixels and locations are
the shared map ids, so values copy unchanged (docs/implementation/epoch-state-validation.md).

The block is story state. Keeping the template's block under a source's story loses or
misplaces the Epoch: nothing repairs the block on load, and only Keeper's Dome and the
Epoch's cockpit ever set its presence bit.
"""

from __future__ import annotations

from typing import Final, NamedTuple

from saveconv.core.plans.conversion_plan import PatchWrite
from saveconv.games.chrono_trigger.story_state import StoryFormat

GROUP_FIELD: Final[str] = "canonical.progress.vehicles"
_PRESENT: Final[int] = 0x80
# Vehicle states 2 (riding the Epoch) and 3 (riding a Dactyl) name the vehicle that the
# DS-only selector 7E:028F (DS 0x205E) holds; SNES never saves the selector.
_RIDING: Final[frozenset[int]] = frozenset((2, 3))
_DS_SELECTOR: Final[int] = 0x205E


class _Field(NamedTuple):
    name: str
    snes: int
    ds: int
    size: int
    # The flags byte whose presence bit makes this field meaningful; the game reads a
    # vehicle's position and location only while that bit is set, and every script that
    # sets it writes them first, so an absent vehicle's position stays the template's.
    needs: str | None = None


_FIELDS: Final[tuple[_Field, ...]] = (
    _Field("state", 0x803, 0x204C, 1),
    _Field("previous_state", 0x804, 0x204D, 1),
    _Field("epoch.x", 0x805, 0x2060, 2, "epoch.flags"),
    _Field("epoch.y", 0x807, 0x2062, 2, "epoch.flags"),
    _Field("epoch.flags", 0x809, 0x2064, 1),
    _Field("unused.x", 0x80A, 0x2066, 2),
    _Field("unused.y", 0x80C, 0x2068, 2),
    _Field("unused.flags", 0x80E, 0x206A, 1),
    _Field("dactyl.x", 0x80F, 0x206C, 2, "dactyl.flags"),
    _Field("dactyl.y", 0x811, 0x206E, 2, "dactyl.flags"),
    _Field("dactyl.flags", 0x813, 0x2070, 1),
    _Field("epoch.location", 0x814, 0x2072, 2, "epoch.flags"),
)
_FLAGS: Final[dict[str, _Field]] = {field.name: field for field in _FIELDS if field.size == 1}


def _offset(field: _Field, format_id: StoryFormat) -> int:
    return field.snes if format_id == "snes-raw" else field.ds


def _value(slot: bytes, field: _Field, format_id: StoryFormat) -> int:
    offset = _offset(field, format_id)
    return int.from_bytes(slot[offset : offset + field.size], "little")


def vehicle_writes(
    source_slot: bytes,
    source_format: StoryFormat,
    template_slot: bytes,
    template_format: StoryFormat,
    group: str,
) -> list[PatchWrite]:
    """Writes that give the output the source's vehicle block, field by field."""

    writes: list[PatchWrite] = []
    for field in _FIELDS:
        flags = _FLAGS.get(field.needs or "")
        if flags is not None and not _value(source_slot, flags, source_format) & _PRESENT:
            continue
        value = _value(source_slot, field, source_format)
        if value != _value(template_slot, field, template_format):
            offset = _offset(field, template_format)
            writes.append(_write(field.name, offset, field.size, value, group))
    # The campaign always crosses platforms, so a DS output's source is a SNES save.
    if template_format == "ds-raw":
        state = _value(source_slot, _FIELDS[0], source_format)
        selector = state if state in _RIDING else 0
        if selector != template_slot[_DS_SELECTOR]:
            writes.append(_write("selector", _DS_SELECTOR, 1, selector, group))
    return writes


def _write(name: str, offset: int, size: int, value: int, group: str) -> PatchWrite:
    encoding = "u8" if size == 1 else "u16le"
    return PatchWrite("slot", f"{GROUP_FIELD}.{name}", offset, size, encoding, group, value)
