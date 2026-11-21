"""DS-only history and progress restored after a SNES leg (M8).

History bitsets OR-merge with the template within one cycle. A bound capture's event
0x1FB supplies the source's own cycle evidence, a first-cycle 00 included; if its cycle
bits differ from the template's, captured cycle-reset regions replace the other cycle's
bytes and the marker is restored exactly. A first-cycle capture under an output that holds
the New Game+ latch (the cycle started on SNES after the capture), and captures without a
marker (sidecars before October 24, 2026), keep the conservative guard against the
planned destination cycle. The capture's own latch (the sidecar story's origin) decides
this when known: a first-cycle capture under a New Game+ output predates that cycle
whatever its marker (a clear-data save holds 45), so the cycle-reset regions and the
DS-only events, which the New Game+ start clears, are left out.

Arena and DS-area progress can rise and fall, so it is always restored exactly when
admitted by the cycle rule. Arena training times move by the play time spent on SNES.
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
from saveconv.games.chrono_trigger.sidecar_lineage import NEW_CYCLE_REASON
from saveconv.games.chrono_trigger.story_state import EVENTS_OFFSET

HISTORY_GROUP: Final[str] = "ds_history"
FIELD_PREFIX: Final[str] = "canonical.ds_history."
REASON: Final[str] = "DS-only history the SNES save cannot hold; merged back on a return to DS"
# Slot offset and length of each history bitset (data/ds_only_state_findings.json).
_REGIONS: Final[dict[str, tuple[int, int]]] = {
    **HISTORY_REGIONS,
    "clear_count": (0xD54, 2),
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
# Event 0x1CF bit 0x10, held in New Game+ cycles on both platforms (campaign_story).
_NEW_GAME_PLUS_LATCH: Final[tuple[int, int]] = (0x1CF, 0x10)


def capture_masks() -> dict[str, dict[int, int]]:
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

    return {f"{FIELD_PREFIX}{name}": len(masks) for name, masks in capture_masks().items()}

def _u32(data: bytes | bytearray, offset: int) -> int:
    return int.from_bytes(data[offset : offset + 4], "little")


def capture(source_slot: bytes) -> tuple[SidecarCapture, ...]:
    """The source's history bytes, one capture per region that holds any bit."""

    held = {
        name: bytes(source_slot[offset] & mask for offset, mask in masks.items())
        for name, masks in capture_masks().items()
    }
    # A region the source never used captures nothing, so a DS destination keeps its own,
    # as it keeps its own DS-only items. The event region holds the cycle marker 0x1FB,
    # which decides how the others merge on return; a first-cycle source's 00 is evidence
    # too, so it is captured whenever anything else is.
    used = {name for name, data in held.items() if any(data)}
    if used:
        used.add(_EVENTS)
    captures = [
        SidecarCapture(f"{FIELD_PREFIX}{name}", data.hex(), "", REASON)
        for name, data in held.items()
        if name in used
    ]
    if any(c.field == f"{FIELD_PREFIX}arena" for c in captures):
        clock = _u32(source_slot, TIMER_OFFSET)
        captures.append(SidecarCapture(f"{FIELD_PREFIX}{_ARENA_CLOCK}", clock, "", REASON))
    return tuple(captures)


def merge(
    plan: ConversionPlan,
    template_slot: bytes,
    entries: tuple[SidecarCapture, ...],
    captured_new_game_plus: bool | None = None,
    *,
    new_cycle: bool = False,
) -> ConversionPlan:
    """Put each bound capture into the output, OR-merging history and replacing progress:
    into the plan's own u8 write of a byte where there is one, otherwise as a new write.

    ``captured_new_game_plus`` is the capture's own latch 0x1CF&10, ``None`` if unknown.
    ``new_cycle`` says the binding found a cycle started after the capture, which the
    latches alone cannot show when the capture was itself taken in New Game+."""

    masks = capture_masks()
    writes = list(plan.writes)
    by_offset = {write.offset: i for i, write in enumerate(writes) if write.length == 1}
    restorations: list[SidecarRestoration] = []
    marker, same_cycle, started = _cycle(
        writes, by_offset, template_slot, entries, captured_new_game_plus, new_cycle
    )
    clock = _arena_shift(plan, template_slot, entries)
    for entry in entries:
        name = entry.field.removeprefix(FIELD_PREFIX)
        if name == _ARENA_CLOCK:
            continue
        if name in _CLEARED_PER_CYCLE and not same_cycle and marker is None:
            restorations.append(_restoration(entry, 0, f"{NEW_CYCLE_REASON}, which clears it"))
            continue
        if name == _EVENTS and started:
            restorations.append(_restoration(
                entry, 0, f"{NEW_CYCLE_REASON}, which clears the DS-only chest and ending events"
            ))
            continue
        captured = bytearray.fromhex(str(entry.original_value))
        if name == "arena":
            _shift_training(captured, list(masks[name]), clock)
        added = _merge_region(
            writes, by_offset, template_slot, entry, masks[name], captured,
            replace_region=(name in _PROGRESS or name == "clear_count"
                            or (name in _CLEARED_PER_CYCLE and not same_cycle)),
            own_marker=marker is not None,
        )
        restoration = _restoration(entry, added, None)
        if marker is not None and not same_cycle and name in _CLEARED_PER_CYCLE:
            restoration = replace(
                restoration,
                reason="adopted the captured New Game+ cycle; replaced this region with "
                "captured values instead of merging the other cycle's template bits",
            )
        restorations.append(restoration)
    return replace(
        plan,
        writes=tuple(writes),
        sidecar_restorations=plan.sidecar_restorations + tuple(restorations),
    )


def _cycle(
    writes: list[PatchWrite],
    by_offset: dict[int, int],
    template_slot: bytes,
    entries: tuple[SidecarCapture, ...],
    captured_new_game_plus: bool | None,
    new_cycle: bool,
) -> tuple[int | None, bool, bool]:
    """The adopted captured marker (None keeps the planned one), whether the captured
    history belongs to the output's cycle, and whether that cycle began after the capture."""

    marker = captured_marker(entries)
    template_cycle = template_slot[_cycle_offset()] & _CYCLE_EVENT[1]
    cycle_index = by_offset.get(_cycle_offset())
    planned_marker = (
        writes[cycle_index].value_preview
        if cycle_index is not None
        else template_slot[_cycle_offset()]
    )
    assert isinstance(planned_marker, int)
    # A first-cycle capture under an output that holds the New Game+ latch: the cycle
    # started on SNES after the capture, so the capture's marker is out of date. Without
    # the capture's own latch, only a marker without the cycle bits shows a first cycle.
    first_cycle_capture = (
        not captured_new_game_plus if captured_new_game_plus is not None
        else marker is not None and not marker & _CYCLE_EVENT[1]
    )
    started = new_cycle or (
        first_cycle_capture and _planned_new_game_plus(writes, by_offset, template_slot)
    )
    if started:
        marker = None
    # Older captures may omit the event region. Keep their conservative cycle guard.
    captured_cycle = (marker if marker is not None else 0) & _CYCLE_EVENT[1]
    destination_cycle = template_cycle if marker is not None else planned_marker & _CYCLE_EVENT[1]
    return marker, not started and captured_cycle == destination_cycle, started


def _merge_region(
    writes: list[PatchWrite],
    by_offset: dict[int, int],
    template: bytes,
    entry: SidecarCapture,
    masks: dict[int, int],
    captured: bytearray,
    *,
    replace_region: bool,
    own_marker: bool,
) -> int:
    """Merge one owned region into existing writes, counting changed bytes. The captured
    cycle marker replaces the planned one only when ``own_marker`` adopts it."""

    added = 0
    for (offset, mask), bits in zip(masks.items(), captured, strict=True):
        index = by_offset.get(offset)
        current = writes[index].value_preview if index is not None else template[offset]
        assert isinstance(current, int)
        replace_bits = replace_region or (own_marker and offset == _cycle_offset())
        merged = (current & ~mask & 0xFF if replace_bits else current) | (bits & mask)
        if merged == current:
            continue
        added += 1
        if index is not None:
            writes[index] = replace(writes[index], value_preview=merged)
        else:
            field = f"{entry.field}[0x{offset:X}]"
            writes.append(PatchWrite("slot", field, offset, 1, "u8", HISTORY_GROUP, merged))
    return added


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


def _planned_new_game_plus(
    writes: list[PatchWrite], by_offset: dict[int, int], template: bytes
) -> bool:
    """Whether the output holds the New Game+ latch 0x1CF&10 (see campaign_story)."""

    offset = EVENTS_OFFSET["ds-raw"] + _NEW_GAME_PLUS_LATCH[0]
    index = by_offset.get(offset)
    value = writes[index].value_preview if index is not None else template[offset]
    assert isinstance(value, int)
    return bool(value & _NEW_GAME_PLUS_LATCH[1])


def _cycle_offset() -> int:
    return EVENTS_OFFSET["ds-raw"] + _CYCLE_EVENT[0]


def captured_marker(entries: tuple[SidecarCapture, ...]) -> int | None:
    """The bound source's full event 0x1FB, or None for an older/absent event capture."""

    masks = capture_masks()

    for entry in entries:
        if entry.field == f"{FIELD_PREFIX}{_EVENTS}":
            values = bytes.fromhex(str(entry.original_value))
            captured = dict(zip(masks[_EVENTS], values, strict=True))
            return captured[_cycle_offset()]
    return None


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
