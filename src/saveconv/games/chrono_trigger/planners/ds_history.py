"""DS-only history and progress that a SNES leg cannot hold, put back on the return (M8).

The DS records history the SNES version has no room for: minimap discovery, the
visited-area, music-request, tech-list, item and bestiary registries and the unlock and
endings bits behind the Extras screens, and the event bits of DS-only content
(``DS_ONLY_EVENT_BITS``). Play only adds
bits to them, so a return trip merges by OR. DS -> SNES captures the source's bytes in the
restoration sidecar; SNES -> DS ORs the captured bits into what the template and the plan
already hold and never clears a bit. Every key is a fixed ROM-table index, so the SNES leg
cannot change what a captured bit means. A static scan of the DS ROM found only bit-setting
writers in play; the minimap and area registry are cleared when a New Game+ cycle starts.

DS-only progress that rises and falls (the Arena of the Ages monster and its script bytes,
and the DS-only areas' flags and counters in the script block) is restored exactly instead,
also within one cycle only: a New Game+ start resets the Arena and clears the block. Arena
training times count play-time seconds, so they move by the play time spent on SNES.
Evidence: docs/implementation/ds-history-validation.md.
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
from saveconv.core.sidecars.document import SidecarError
from saveconv.games.chrono_trigger.adapters.ds import TIMER_OFFSET
from saveconv.games.chrono_trigger.planners.campaign_story import DS_ONLY_EVENT_BITS
from saveconv.games.chrono_trigger.planners.ds_cycle import (
    CLEARED_PER_CYCLE as _CLEARED_PER_CYCLE,
)
from saveconv.games.chrono_trigger.planners.ds_cycle import CYCLE_EVENT as _CYCLE_EVENT
from saveconv.games.chrono_trigger.planners.ds_cycle import HISTORY_REGIONS
from saveconv.games.chrono_trigger.planners.ds_cycle import PROGRESS_REGIONS as _PROGRESS
from saveconv.games.chrono_trigger.story_state import EVENTS_OFFSET

HISTORY_GROUP: Final[str] = "ds_history"
FIELD_PREFIX: Final[str] = "canonical.ds_history."
REASON: Final[str] = "DS-only history the SNES save cannot hold; merged back on a return to DS"
# Slot offset and length of each history bitset (data/ds_only_state_findings.json).
_REGIONS: Final[dict[str, tuple[int, int]]] = {
    **HISTORY_REGIONS,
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
# The source's play time, which the Arena training start and end (u32 seconds) count from.
_ARENA_CLOCK: Final[str] = "arena_clock"
_ARENA_TRAINING: Final[tuple[int, ...]] = (0x21E0, 0x21E4)


def _masks() -> dict[str, dict[int, int]]:
    """Every history byte by slot offset, with the bits that belong to the history."""

    regions = {
        name: dict.fromkeys(range(start, start + length), 0xFF)
        for name, (start, length) in _REGIONS.items()
    }
    events = EVENTS_OFFSET["ds-raw"]
    return regions | _PROGRESS | {
        _EVENTS: {events + index: mask for index, mask in sorted(DS_ONLY_EVENT_BITS.items())}
    }



def capture_sizes() -> dict[str, int]:
    """Exact byte lengths of serialized history/progress captures, excluding the clock."""

    return {f"{FIELD_PREFIX}{name}": len(masks) for name, masks in _masks().items()}

def _u32(data: bytes | bytearray, offset: int) -> int:
    return int.from_bytes(data[offset : offset + 4], "little")


def capture(source_slot: bytes) -> tuple[SidecarCapture, ...]:
    """The source's history bytes, one capture per region that holds any bit."""

    captures: list[SidecarCapture] = []
    for name, masks in _masks().items():
        held = bytes(source_slot[offset] & mask for offset, mask in masks.items())
        # A region the source never used captures nothing, so a DS destination keeps its own,
        # as it keeps its own DS-only items.
        if any(held):
            captures.append(SidecarCapture(f"{FIELD_PREFIX}{name}", held.hex(), "", REASON))
    if any(c.field == f"{FIELD_PREFIX}arena" for c in captures):
        clock = _u32(source_slot, TIMER_OFFSET)
        captures.append(SidecarCapture(f"{FIELD_PREFIX}{_ARENA_CLOCK}", clock, "", REASON))
    return tuple(captures)


def merge(
    plan: ConversionPlan, template_slot: bytes, entries: tuple[SidecarCapture, ...]
) -> ConversionPlan:
    """Put each bound capture into the output, OR-merging history and replacing progress:
    into the plan's own u8 write of a byte where there is one, otherwise as a new write."""

    masks = _masks()
    writes = list(plan.writes)
    by_offset = {write.offset: i for i, write in enumerate(writes) if write.length == 1}
    restorations: list[SidecarRestoration] = []
    # Campaign cycle initialization runs first. Captured events must not change this
    # decision: ORing them before checking would admit history from another cycle.
    cycle_index = by_offset.get(_cycle_offset())
    cycle = (
        writes[cycle_index].value_preview
        if cycle_index is not None
        else template_slot[_cycle_offset()]
    )
    assert isinstance(cycle, int)
    same_cycle = _cycle(entries, masks) == cycle & _CYCLE_EVENT[1]
    clock = _arena_shift(plan, template_slot, entries)
    for entry in entries:
        name = entry.field.removeprefix(FIELD_PREFIX)
        if name == _ARENA_CLOCK:
            continue
        if name in _CLEARED_PER_CYCLE and not same_cycle:
            restorations.append(
                _restoration(entry, 0, "captured in another New Game+ cycle, which clears it")
            )
            continue
        captured = bytearray.fromhex(str(entry.original_value))
        if name == "arena":
            _shift_training(captured, list(masks[name]), clock)
        added = 0
        for (offset, mask), bits in zip(masks[name].items(), captured, strict=True):
            index = by_offset.get(offset)
            current = writes[index].value_preview if index is not None else template_slot[offset]
            assert isinstance(current, int)
            if name in _PROGRESS:
                merged = (current & ~mask & 0xFF) | (bits & mask)
            else:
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


def _arena_shift(
    plan: ConversionPlan, template_slot: bytes, entries: tuple[SidecarCapture, ...]
) -> int:
    """Play time gained since the capture: the output's timer minus the captured one."""

    captured = next(
        (e.original_value for e in entries if e.field == f"{FIELD_PREFIX}{_ARENA_CLOCK}"), None
    )
    if not isinstance(captured, int):
        return 0
    written = next((w.value_preview for w in plan.writes if w.offset == TIMER_OFFSET), None)
    output = written if isinstance(written, int) else _u32(template_slot, TIMER_OFFSET)
    return output - captured


def _shift_training(captured: bytearray, offsets: list[int], shift: int) -> None:
    """Move a set Arena training start and end by ``shift`` play-time seconds."""

    for offset in _ARENA_TRAINING:
        at = offsets.index(offset)
        value = _u32(captured, at)
        if value:
            shifted = max(0, value + shift)
            if shifted > 0xFFFFFFFF:
                raise SidecarError(
                    "Arena training timestamp exceeds the native u32 range after SNES play time"
                )
            captured[at : at + 4] = shifted.to_bytes(4, "little")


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
        reason = f"put back {added} byte(s) of DS-only history or progress"
    else:
        reason = "the destination already holds every captured byte"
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
        *_PROGRESS,
        _EVENTS,
        _ARENA_CLOCK,
    )
