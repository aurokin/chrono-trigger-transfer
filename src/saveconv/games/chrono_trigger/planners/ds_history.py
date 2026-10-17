"""DS-only history that a SNES leg cannot hold, merged back on the return (M8).

The DS records history the SNES version has no room for: minimap discovery, the
visited-area, music-request, tech-list, item and bestiary registries and the unlock and
endings bits behind the Extras screens, and the event bits of DS-only content
(``DS_ONLY_EVENT_BITS``). Play only adds
bits to them, so a return trip merges by OR. DS -> SNES captures the source's bytes in the
restoration sidecar; SNES -> DS ORs the captured bits into what the template and the plan
already hold and never clears a bit. Every key is a fixed ROM-table index, so the SNES leg
cannot change what a captured bit means. A static scan of the DS ROM found only bit-setting
writers in play; the minimap and area registry are cleared when a New Game+ cycle starts.
Evidence: docs/research/ds-only-state.md and data/ds_only_state_findings.json.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    SidecarCapture,
    SidecarRestoration,
)
from saveconv.games.chrono_trigger.planners.campaign_story import DS_ONLY_EVENT_BITS
from saveconv.games.chrono_trigger.story_state import EVENTS_OFFSET

HISTORY_GROUP: Final[str] = "ds_history"
FIELD_PREFIX: Final[str] = "canonical.ds_history."
REASON: Final[str] = "DS-only history the SNES save cannot hold; merged back on a return to DS"
# Slot offset and length of each history bitset (data/ds_only_state_findings.json).
_REGIONS: Final[dict[str, tuple[int, int]]] = {
    "minimap": (0xD8A, 0x12C0),
    "area_registry": (0x209C, 0x10),
    "music_history": (0x20B2, 0x9),
    "tech_registry": (0x20BB, 0xF),
    "item_registry": (0x20CA, 0x2C),
    "bestiary": (0x20F9, 0x30),
    # Extras state set only by bit setters: movies watched and unlocks (0x20AC..0x20B1, which
    # includes the join bytes the campaign derives), endings seen and an Extras mask.
    "extras_unlocks": (0x20AC, 0x6),
    "extras_endings": (0x20F6, 0x3),
}
_EVENTS: Final[str] = "ds_only_events"
# The game clears the minimap and the area registry when a New Game+ cycle starts (ARM9
# 0x02029C28, and the full init the ending runs); the other bitsets carry over. Event 0x1FB
# takes 0x45 at that start and at the ending, so a captured region merges only into a
# template of the same cycle.
_CLEARED_PER_CYCLE: Final[frozenset[str]] = frozenset({"minimap", "area_registry"})
_CYCLE_EVENT: Final[tuple[int, int]] = (0x1FB, 0x45)


def _masks() -> dict[str, dict[int, int]]:
    """Every history byte by slot offset, with the bits that belong to the history."""

    regions = {
        name: dict.fromkeys(range(start, start + length), 0xFF)
        for name, (start, length) in _REGIONS.items()
    }
    events = EVENTS_OFFSET["ds-raw"]
    return regions | {
        _EVENTS: {events + index: mask for index, mask in sorted(DS_ONLY_EVENT_BITS.items())}
    }


def capture(source_slot: bytes) -> tuple[SidecarCapture, ...]:
    """The source's history bytes, one capture per region that holds any bit."""

    captures: list[SidecarCapture] = []
    for name, masks in _masks().items():
        held = bytes(source_slot[offset] & mask for offset, mask in masks.items())
        if any(held):
            captures.append(SidecarCapture(f"{FIELD_PREFIX}{name}", held.hex(), "", REASON))
    return tuple(captures)


def merge(
    plan: ConversionPlan, template_slot: bytes, entries: tuple[SidecarCapture, ...]
) -> ConversionPlan:
    """OR each bound history capture into the output: into the plan's own u8 write of a
    byte where there is one, otherwise as a new write where the template lacks a bit."""

    masks = _masks()
    writes = list(plan.writes)
    by_offset = {write.offset: i for i, write in enumerate(writes) if write.length == 1}
    restorations: list[SidecarRestoration] = []
    same_cycle = _cycle(entries, masks) == template_slot[_cycle_offset()] & _CYCLE_EVENT[1]
    for entry in entries:
        name = entry.field.removeprefix(FIELD_PREFIX)
        if name in _CLEARED_PER_CYCLE and not same_cycle:
            restorations.append(
                _restoration(entry, 0, "captured in another New Game+ cycle, which clears it")
            )
            continue
        captured = bytes.fromhex(str(entry.original_value))
        added = 0
        for (offset, mask), bits in zip(masks[name].items(), captured, strict=True):
            index = by_offset.get(offset)
            current = writes[index].value_preview if index is not None else template_slot[offset]
            assert isinstance(current, int)
            merged = current | (bits & mask)
            if merged == current:
                continue
            added += 1
            if index is not None:
                writes[index] = replace(writes[index], value_preview=merged)
            else:
                field = f"{entry.field}[0x{offset:X}]"
                writes.append(PatchWrite("slot", field, offset, 1, "u8", HISTORY_GROUP, merged))
        restorations.append(_restoration(entry, added, None))
    return replace(
        plan,
        writes=tuple(writes),
        sidecar_restorations=plan.sidecar_restorations + tuple(restorations),
    )


def _cycle_offset() -> int:
    return EVENTS_OFFSET["ds-raw"] + _CYCLE_EVENT[0]


def _cycle(entries: tuple[SidecarCapture, ...], masks: dict[str, dict[int, int]]) -> int:
    """The captured save's cycle bits of event 0x1FB (0 when no DS-only event was set)."""

    for entry in entries:
        if entry.field == f"{FIELD_PREFIX}{_EVENTS}":
            values = bytes.fromhex(str(entry.original_value))
            captured = dict(zip(masks[_EVENTS], values, strict=True))
            return captured[_cycle_offset()] & _CYCLE_EVENT[1]
    return 0


def _restoration(entry: SidecarCapture, added: int, skipped: str | None) -> SidecarRestoration:
    if skipped is not None:
        reason = skipped
    elif added:
        reason = f"merged {added} history byte(s) by OR"
    else:
        reason = "the destination already holds every captured history bit"
    return SidecarRestoration(
        field=entry.field,
        status="restored" if added else "not_written",
        original_value=entry.original_value,
        exported_value=entry.exported_value,
        returning_value=None,
        reason=reason,
    )


def is_history(entry: SidecarCapture) -> bool:
    return entry.field.startswith(FIELD_PREFIX) and entry.field.removeprefix(FIELD_PREFIX) in (
        *_REGIONS,
        _EVENTS,
    )
