"""What a New Game+ SNES source proves in the DS Extras (FIX-NGPLUS-2)."""

from __future__ import annotations

import pytest

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanMeta,
    SidecarCapture,
)
from saveconv.games.chrono_trigger.planners import ds_completion, ds_history

_SLOT_SIZE = 0x2800
_EVENTS = 0x228


def _plan(*writes: PatchWrite) -> ConversionPlan:
    return ConversionPlan(PlanMeta("chrono-trigger", "snes-raw", "ds-raw", "test", 0, 0),
                          writes=writes)


def _captures(count: int, marker: int | None) -> tuple[SidecarCapture, ...]:
    """A bound DS capture with clear count ``count`` and event 0x1FB ``marker``."""

    slot = bytearray(_SLOT_SIZE)
    slot[0xD54:0xD56] = count.to_bytes(2, "little")
    slot[0x20F9] = 1  # some bestiary bit, so the event region (0x1FB) is captured too
    if marker is not None:
        slot[_EVENTS + 0x1FB] = marker
    captures = ds_history.capture(bytes(slot))
    if marker is None:
        captures = tuple(c for c in captures if not c.field.endswith("ds_only_events"))
    return captures


@pytest.mark.parametrize(
    ("count", "marker", "captured_latch", "clears"),
    [
        (0, 0x00, False, 1),  # first cycle, nothing cleared yet: one completion since
        (2, 0x00, False, 3),  # (count from an earlier history) still one more since export
        (1, 0x4F, False, 1),  # completion data: New Game+ may start from that completion
        (13, 0x45, True, 13),  # exported inside New Game+: a later cycle cannot be told
        (0, None, False, 1),  # no captured marker: no proof beyond the latch
        (99, 0x00, False, 99),  # the game's cap
    ],
    ids=["first", "earlier", "cleared", "in-cycle", "no-marker", "cap"],
)
def test_proven_clears_follow_the_captured_cycle(
    count: int, marker: int | None, captured_latch: bool, clears: int
) -> None:
    assert ds_completion.proven_clears(_captures(count, marker), captured_latch) == clears


def test_no_capture_proves_one_completion() -> None:
    assert ds_completion.proven_clears((), None) == 1


def test_completion_ors_every_ending_bits_and_main_path_into_plan_and_template() -> None:
    template = bytearray(_SLOT_SIZE)
    template[0x20AC] = 0x08  # Robo's movie, already watched
    template[0x20AE] = 0xC1  # Magus's entry and the untraced bit 7: the destination's
    template[0x20F6] = 0x10  # an ending seen on DS
    planned = PatchWrite("slot", "canonical.party.ds_join_extra", 0x20AC, 1, "u8", "c", 0x18)

    plan = ds_completion.apply_completion(_plan(planned), bytes(template), 1)

    values = {write.offset: write.value_preview for write in plan.writes}
    assert values[0x20AC] == 0xF8  # into the planned write; ending movies 1/2 not invented
    assert values[0x20AD] == 0x03
    assert values[0x20AE] == 0xFF
    assert (values[0x20AF], values[0x20B0]) == (0x80, 0x7F)
    assert [values[o] for o in range(0x20B2, 0x20BB)] == [0xFF] * 9
    assert (values[0xD54], values[0xD55]) == (1, 0)
    # Endings log and the second-completion bits are never derived from one completion.
    assert not {0x20B1, 0x20F6, 0x20F7, 0x20F8} & values.keys()
    (assumption,) = plan.assumptions
    assert assumption.reason.startswith(ds_completion.REASON_PREFIX)
    assert assumption.chosen_value == 1


def test_two_proven_completions_add_the_repeat_bits_and_never_lower_the_count() -> None:
    template = bytearray(_SLOT_SIZE)
    template[0xD54] = 13  # a destination cleared more often keeps its count
    two = ds_completion.apply_completion(_plan(), bytes(template), 2)
    values = {write.offset: write.value_preview for write in two.writes}

    assert (values[0x20B0], values[0x20B1]) == (0xFF, 0x7F)
    assert not {0xD54, 0xD55} & values.keys()
    assert two.assumptions[0].chosen_value == 13


def test_completion_writes_nothing_a_finished_destination_already_holds() -> None:
    template = bytearray(_SLOT_SIZE)
    for offset, value in {0x20AC: 0xFA, 0x20AD: 0x03, 0x20AE: 0x7F, 0x20AF: 0x80,
                          0x20B0: 0x7F, 0xD54: 1}.items():
        template[offset] = value
    template[0x20B2:0x20BB] = b"\xff" * 9

    assert ds_completion.apply_completion(_plan(), bytes(template), 1).writes == ()


def test_completion_registers_the_transported_techs_of_the_main_path_members() -> None:
    # New Game+ restarted the joined mask, so the registry pass saw only Crono (0x80).
    singles = [0xFF, 0xC0, 0, 0x80, 0, 0, 0xE0]  # Crono, Marle, Robo and Magus hold techs
    writes = tuple(
        PatchWrite("slot", f"canonical.techs.single[{i}]", 0x0C6F + i, 1, "u8", "techs", mask)
        for i, mask in enumerate(singles)
    )
    template = bytearray(_SLOT_SIZE)
    template[0x20BB + 6] = 0x01  # a Magus tech the destination had registered

    plan = ds_completion.apply_completion(_plan(*writes), bytes(template), 1)

    values = {write.offset: write.value_preview for write in plan.writes}
    assert (values[0x20BB], values[0x20BC], values[0x20BE]) == (0xFF, 0x03, 0x01)
    # Magus's join is optional: his transported techs are not registered, the destination's stay.
    assert 0x20BB + 6 not in values


def test_completion_leaves_the_tech_list_alone_when_techs_are_not_transported() -> None:
    template = bytearray(_SLOT_SIZE)
    template[0x0C6F] = 0xFF  # the destination's own Crono

    plan = ds_completion.apply_completion(_plan(), bytes(template), 1)

    assert not {write.offset for write in plan.writes} & set(range(0x20BB, 0x20CA))
