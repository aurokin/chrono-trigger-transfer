from __future__ import annotations

import pytest

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanMeta,
    SidecarCapture,
)
from saveconv.core.sidecars.document import SidecarError
from saveconv.games.chrono_trigger.planners import ds_history

_SLOT_SIZE = 0x2800
_EVENTS = 0x228


def _slot(**bytes_at: int) -> bytes:
    data = bytearray(_SLOT_SIZE)
    for offset, value in bytes_at.items():
        data[int(offset.removeprefix("o"), 16)] = value
    return bytes(data)


def _plan(*writes: PatchWrite) -> ConversionPlan:
    meta = PlanMeta("chrono-trigger", "snes-raw", "ds-raw", "test", 0, 0)
    return ConversionPlan(meta, writes=writes)


def test_capture_keeps_each_region_holding_bits_and_only_ds_only_event_bits() -> None:
    # Bestiary byte 4 set; event 0x1FA holds DS-only bits 09 and shared bits F0.
    source = _slot(o20FD=0x80, o422=0xF9)

    captures = {c.field: c.original_value for c in ds_history.capture(source)}

    assert set(captures) == {"canonical.ds_history.bestiary", "canonical.ds_history.ds_only_events"}
    assert bytes.fromhex(str(captures["canonical.ds_history.bestiary"]))[4] == 0x80
    # Events 0x021..0x02B, then 0x1FA (masked to 09), then 0x1FB.
    assert bytes.fromhex(str(captures["canonical.ds_history.ds_only_events"]))[11] == 0x09


def test_merge_ors_captured_bits_into_template_bytes_and_planned_writes() -> None:
    source = _slot(o20FD=0x80, o20FE=0x01, o20BB=0x40)
    template = _slot(o20FD=0x01, o20FE=0x01)
    registry = PatchWrite("slot", "canonical.techs.ds_tech_registry[0]", 0x20BB, 1, "u8", "t", 0x01)

    plan = ds_history.merge(_plan(registry), template, ds_history.capture(source))

    values = {write.offset: write.value_preview for write in plan.writes}
    assert values[0x20FD] == 0x81  # template bit kept, captured bit added
    assert 0x20FE not in values  # the template already holds it
    assert values[0x20BB] == 0x41  # merged into the planned registry write
    assert {r.field: r.status for r in plan.sidecar_restorations} == {
        "canonical.ds_history.bestiary": "restored",
        "canonical.ds_history.tech_registry": "restored",
        "canonical.ds_history.ds_only_events": "not_written",
    }


def test_merge_reports_history_the_destination_already_holds() -> None:
    source = _slot(o20FD=0x80)

    plan = ds_history.merge(_plan(), source, ds_history.capture(source))

    assert plan.writes == ()
    assert plan.sidecar_restorations[0].status == "not_written"


def test_only_known_history_fields_are_history() -> None:
    entry, events = ds_history.capture(_slot(o20FD=0x80))

    assert ds_history.is_history(entry) and ds_history.is_history(events)
    assert not ds_history.is_history(SidecarCapture("canonical.ds_history.unknown", "00", "", "r"))
    assert not ds_history.is_history(SidecarCapture("canonical.resources.gold", 1, 0, "r"))


def _unmarked(captures: tuple[SidecarCapture, ...]) -> tuple[SidecarCapture, ...]:
    """Captures as sidecars before October 24 wrote them: no event region at marker 00."""

    return tuple(c for c in captures if not c.field.endswith("ds_only_events"))


def test_unmarked_minimap_and_areas_merge_only_within_one_new_game_plus_cycle() -> None:
    # Event 0x1FB takes 0x45 when a New Game+ cycle starts, which clears minimap and areas.
    first_cycle = _slot(o0D8A=0x01, o209C=0x01, o20FD=0x80)
    second_cycle = _slot(o423=0x45)

    across = ds_history.merge(_plan(), second_cycle, _unmarked(ds_history.capture(first_cycle)))
    within = ds_history.merge(
        _plan(), second_cycle, ds_history.capture(_slot(o0D8A=0x01, o423=0x45))
    )

    assert {w.offset for w in across.writes} == {0x20FD}
    statuses = {
        r.field.rpartition(".")[2]: (r.status, r.reason) for r in across.sidecar_restorations
    }
    assert statuses["minimap"][0] == statuses["area_registry"][0] == "not_written"
    assert "New Game+" in statuses["minimap"][1]
    assert 0x0D8A in {w.offset for w in within.writes}


def test_first_cycle_capture_returns_its_cycle_onto_a_new_game_plus_template() -> None:
    """A first-cycle source captures its 00 marker, so a return onto a New Game+ template
    adopts the first cycle and its own minimap, areas and Arena (hardening review P1)."""

    first_cycle = _slot(o0D8A=0x01, o209C=0x01, o217C=0x05)
    second_cycle = _slot(o423=0x45, o0D8A=0x80, o209C=0x80, o217C=0x09)

    plan = ds_history.merge(_plan(), second_cycle, ds_history.capture(first_cycle))

    values = {w.offset: w.value_preview for w in plan.writes}
    assert (values[0x423], values[0xD8A], values[0x209C], values[0x217C]) == (0, 1, 1, 5)


def test_new_game_plus_started_on_snes_outranks_a_first_cycle_capture() -> None:
    # The output holds the New Game+ latch 0x1CF&10: the cycle began after the capture.
    latch = PatchWrite("slot", "latch", _EVENTS + 0x1CF, 1, "u8", "campaign_story", 0x10)
    first_cycle = _slot(o0D8A=0x01, o217C=0x05)

    plan = ds_history.merge(_plan(latch), _slot(o423=0x45), ds_history.capture(first_cycle))

    assert {w.offset for w in plan.writes} == {_EVENTS + 0x1CF}
    assert {r.status for r in plan.sidecar_restorations} == {"not_written"}


def test_cycle_guard_reads_the_planned_marker_before_restoring_captured_events() -> None:
    source = _slot(o0D8A=0x80, o209C=0x02, o217C=0x05, o423=0x4F)
    marker = PatchWrite("slot", "cycle", 0x423, 1, "u8", "campaign_story", 0x45)
    minimap = PatchWrite("slot", "minimap", 0xD8A, 1, "u8", "campaign_story", 0)
    # The campaign plans a cycle start only for a source holding the New Game+ latch.
    latch = PatchWrite("slot", "latch", _EVENTS + 0x1CF, 1, "u8", "campaign_story", 0x10)

    restored = ds_history.merge(_plan(marker, minimap), _slot(), ds_history.capture(source))
    values = {w.offset: w.value_preview for w in restored.writes}
    assert (values[0x423], values[0xD8A], values[0x209C], values[0x217C]) == (0x4F, 0x80, 2, 5)

    # A first-cycle capture must not merge merely because the unpatched template matches.
    skipped = ds_history.merge(
        _plan(marker, latch), _slot(), ds_history.capture(_slot(o0D8A=0x80))
    )
    assert {w.offset for w in skipped.writes} == {0x423, _EVENTS + 0x1CF}
    assert skipped.sidecar_restorations[0].status == "not_written"


def _u32_at(offset: int, value: int) -> dict[str, int]:
    return {f"o{offset + i:X}": b for i, b in enumerate(value.to_bytes(4, "little"))}


def test_ds_only_progress_is_restored_exactly_with_the_arena_clock_moved() -> None:
    # Source: a monster training from play time 1000 to 1600 (timer 1200 at the export),
    # Arena rank 2 and an Arena once-flag; a Vortex stage counter of 3.
    source = _slot(
        o217C=0x05,
        o2136=0x02,
        o2137=0x04,
        o2151=0x03,
        **_u32_at(0x21E0, 1000),
        **_u32_at(0x21E4, 1600),
        **_u32_at(0xD4C, 1200),
    )
    # Template: another monster, a higher Vortex counter and the inside-Arena bit 0x02.
    template = _slot(o217C=0x09, o2151=0x07, o2137=0x02)
    timer = PatchWrite("slot", "canonical.progress.timer", 0xD4C, 4, "u32le", "t", 1500)

    plan = ds_history.merge(_plan(timer), template, ds_history.capture(source))

    values = {w.offset: w.value_preview for w in plan.writes if isinstance(w.value_preview, int)}
    assert (values[0x217C], values[0x2151], values[0x2136]) == (0x05, 0x03, 0x02)
    assert values[0x2137] == 0x06  # Arena bit restored, the template's scratch bit kept
    start = bytes(values.get(0x21E0 + i, 0) for i in range(4))
    end = bytes(values.get(0x21E4 + i, 0) for i in range(4))
    # 300 seconds were played on SNES, so training moves by 300.
    assert (int.from_bytes(start, "little"), int.from_bytes(end, "little")) == (1300, 1900)


def test_progress_from_another_cycle_and_a_missing_clock_are_handled() -> None:
    source = _slot(o217C=0x05, **_u32_at(0x21E0, 10))
    captures = tuple(c for c in ds_history.capture(source) if "clock" not in c.field)

    within = ds_history.merge(_plan(), _slot(), captures)
    across = ds_history.merge(_plan(), _slot(o423=0x45), _unmarked(ds_history.capture(source)))

    values = {w.offset: w.value_preview for w in within.writes}
    assert (values[0x217C], values[0x21E0]) == (0x05, 10)  # no clock: times unchanged
    assert [(r.field, r.status) for r in across.sidecar_restorations] == [
        ("canonical.ds_history.arena", "not_written")
    ]


def test_training_timestamp_overflow_refuses_cleanly() -> None:
    source = _slot(o217C=5, **_u32_at(0x21E0, 0xFFFFFFFF))
    timer = PatchWrite("slot", "canonical.progress.timer", 0xD4C, 4, "u32le", "t", 1)
    with pytest.raises(SidecarError, match="Arena training timestamp exceeds the native u32 range"):
        ds_history.merge(_plan(timer), _slot(), ds_history.capture(source))


@pytest.mark.parametrize(("captured", "template_marker"), [(0x4F, 0), (0x0A, 0x45), (0x45, 0x4F)])
def test_bound_marker_replaces_template_and_cross_cycle_history(
    captured: int, template_marker: int
) -> None:
    # Include another event so a zero-cycle marker is still explicitly captured.
    source = _slot(o249=1, o423=captured, o0D8A=0x01, o209C=0x02, o217C=3, o2133=2)
    template = _slot(o423=template_marker, o0D8A=0x80, o0D8B=0xFF, o209C=0x80)
    plan = ds_history.merge(_plan(), template, ds_history.capture(source))
    values = {w.offset: w.value_preview for w in plan.writes}
    same_cycle = captured & 0x45 == template_marker & 0x45

    assert values[0x423] == captured
    assert values[0xD8A] == (0x81 if same_cycle else 0x01)
    assert values[0x209C] == (0x82 if same_cycle else 0x02)
    assert (0xD8B not in values) if same_cycle else values[0xD8B] == 0
    assert values[0x217C] == 3 and values[0x2133] == 2
    cycle_restorations = [r for r in plan.sidecar_restorations if "adopted" in r.reason]
    assert bool(cycle_restorations) is not same_cycle
    assert all(r.status == "restored" for r in cycle_restorations)


def test_late_movie_history_merges_with_story_derived_bits() -> None:
    source, template = _slot(o20AD=0x80), _slot(o20AD=1)
    derived = PatchWrite(
        "slot", "canonical.party.ds_movie_history_high", 0x20AD, 1, "u8", "campaign_story", 3,
    )
    plan = ds_history.merge(_plan(derived), template, ds_history.capture(source))
    assert next(write.value_preview for write in plan.writes if write.offset == 0x20AD) == 0x83


@pytest.mark.parametrize(("captured_latch", "adopted"), [(False, False), (None, True)])
def test_a_clear_data_capture_predates_a_new_game_plus_started_on_snes(
    captured_latch: bool | None, adopted: bool
) -> None:
    """A clear-data save holds marker 4F without the latch (M13 case 2). The capture's own
    latch shows that the output's New Game+ cycle began later, so the regions and events the
    start clears stay out; only the marker cannot show that (legacy sidecars)."""

    latch = PatchWrite("slot", "latch", _EVENTS + 0x1CF, 1, "u8", "campaign_story", 0x10)
    marker = PatchWrite("slot", "cycle", _EVENTS + 0x1FB, 1, "u8", "campaign_story", 0x45)
    clear_data = _slot(o0D8A=0x01, o217C=0x05, o20FD=0x80, o249=0xFF, o423=0x4F)

    plan = ds_history.merge(
        _plan(latch, marker), _slot(o423=0x4F), ds_history.capture(clear_data), captured_latch
    )

    values = {w.offset: w.value_preview for w in plan.writes}
    assert values[0x20FD] == 0x80  # the bestiary survives New Game+
    assert values[_EVENTS + 0x1FB] == (0x4F if adopted else 0x45)
    assert (0xD8A in values, 0x217C in values, _EVENTS + 0x21 in values) == (adopted,) * 3
    if not adopted:
        reasons = {r.field.rpartition(".")[2]: r.reason for r in plan.sidecar_restorations}
        assert "chest and ending events" in reasons["ds_only_events"]
        assert reasons["arena"].startswith("captured in another New Game+ cycle")
