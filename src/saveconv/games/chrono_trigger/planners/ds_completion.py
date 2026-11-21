"""The DS Extras an SNES save in New Game+ proves: the game was finished at least once.

The DS ending (overlay 6 ``0x02122AC4``, called by both ending sequences) sets Extras bits
0x10..0x16 and, from the second completion on, 0x17..0x1E, then bit 0x0F (setter
``0x0202DC5C`` on slot ``0x20AE..0x20B1``). It fills the music list (``0x0202DD00``) and adds
one to the clear count (``0x0202C8FC``, capped at 99). None of this depends on the ending, and
no DS code clears it, so the New Game+ latch ``0x1CF&10`` proves it. Movies 3..9 and the
joins of Crono..Ayla lie on the main story path every finished game passed (the lead's rule).
A join registers the member's learned techs in the Dojo list and New Game+ restarts the
joined mask, so the transported single techs of those six are registered too.

Never written here: what depends on the ending (endings log ``0x20F6``, movies 10/11 in
``0x20AC``), Magus's optional join bit ``0x20AE&40``, and Extras viewer state. Every bit is
ORed into the planned or destination value and the clear count only rises. Evidence:
docs/implementation/m43-ngplus-return-validation.md.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanAssumption,
    SidecarCapture,
)
from saveconv.games.chrono_trigger.adapters import ds
from saveconv.games.chrono_trigger.planners import ds_history
from saveconv.games.chrono_trigger.planners.tech_registry import derive_tech_registry

FIELD: Final[str] = "canonical.ds_history.completion"
REASON_PREFIX: Final[str] = "DS completion rule:"
# Bits set by every completion whatever the ending, and those on the main story path.
_EVERY_COMPLETION: Final[dict[int, int]] = {
    0x20AF: 0x80,
    0x20B0: 0x7F,
    **dict.fromkeys(range(0x20B2, 0x20BB), 0xFF),
}
_MAIN_PATH: Final[dict[int, int]] = {0x20AC: 0xF8, 0x20AD: 0x03, 0x20AE: 0x3F}
# Crono..Ayla in joined-mask order (bit 0x80 is Crono); Magus's join is optional.
_MAIN_PATH_JOINED: Final[int] = 0xFC
# Extras bits 0x17..0x1E: set by each completion after the first.
_REPEAT_COMPLETION: Final[dict[int, int]] = {0x20B0: 0x80, 0x20B1: 0x7F}
_CLEAR_COUNT: Final[int] = 0xD54
_CLEAR_CAP: Final[int] = 99
# Event 0x1FB bits the completion-data save and the New Game+ start set (ov6 0x02123054).
_CLEARED_CYCLE: Final[int] = 0x45


def proven_clears(
    entries: tuple[SidecarCapture, ...], captured_new_game_plus: bool | None
) -> int:
    """How many completions the source's New Game+ latch and a bound capture prove.

    One at least. A capture of a first-cycle slot (latch clear) without the cleared-cycle
    bits ``1FB&45`` had no completion in its cycle, so the source's New Game+ needs one more
    than its count. A first-cycle capture with those bits is completion data, or play continued
    from it, and New Game+ may start from that very completion.
    """

    count = next(
        (
            int.from_bytes(bytes.fromhex(str(entry.original_value)), "little")
            for entry in entries
            if entry.field == f"{ds_history.FIELD_PREFIX}clear_count"
        ),
        None,
    )
    if count is None:
        return 1
    marker = ds_history.captured_marker(entries)
    uncleared_first_cycle = (
        captured_new_game_plus is False and marker is not None and not marker & _CLEARED_CYCLE
    )
    return min(_CLEAR_CAP, max(1, count + int(uncleared_first_cycle)))


def apply_completion(plan: ConversionPlan, template_slot: bytes, clears: int) -> ConversionPlan:
    """OR the proven bits into the plan's writes and raise the clear count to ``clears``."""

    writes = list(plan.writes)
    by_offset = {write.offset: i for i, write in enumerate(writes) if write.length == 1}

    def current(offset: int) -> int:
        index = by_offset.get(offset)
        value = writes[index].value_preview if index is not None else template_slot[offset]
        assert isinstance(value, int)
        return value

    def put(offset: int, value: int) -> None:
        index = by_offset.get(offset)
        if index is not None:
            writes[index] = replace(writes[index], value_preview=value)
        else:
            by_offset[offset] = len(writes)
            writes.append(
                PatchWrite("slot", f"{FIELD}[0x{offset:X}]", offset, 1, "u8",
                           ds_history.HISTORY_GROUP, value)
            )

    bits = _EVERY_COMPLETION | _MAIN_PATH
    if clears >= 2:
        for offset, mask in _REPEAT_COMPLETION.items():
            bits[offset] = bits.get(offset, 0) | mask
    if ds.TECH_SINGLE_MASKS_OFFSET in by_offset:
        # Only transported techs: a plan that keeps the destination's proves nothing here.
        singles = [current(ds.TECH_SINGLE_MASKS_OFFSET + member) for member in range(7)]
        registry = derive_tech_registry(singles, (), (), _MAIN_PATH_JOINED)
        bits.update({ds.TECH_REGISTRY_OFFSET + i: mask for i, mask in enumerate(registry) if mask})
    for offset, mask in sorted(bits.items()):
        if current(offset) & mask != mask:
            put(offset, current(offset) | mask)
    count = current(_CLEAR_COUNT) | current(_CLEAR_COUNT + 1) << 8
    if count < clears:
        put(_CLEAR_COUNT, clears & 0xFF)
        put(_CLEAR_COUNT + 1, clears >> 8)
    assumption = PlanAssumption(
        field=FIELD,
        class_="derived",
        reason=f"{REASON_PREFIX} the source holds the New Game+ latch 0x1CF&10, so the game "
        "was finished: Extras bits every ending sets, the full music list, the main-path "
        "movies and joins with those members' techniques, and a clear count of at least "
        f"{clears}. Endings seen, ending movies and Magus's entry stay the destination's.",
        chosen_value=max(count, clears),
    )
    return replace(plan, writes=tuple(writes), assumptions=(*plan.assumptions, assumption))
