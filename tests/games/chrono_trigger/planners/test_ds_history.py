from __future__ import annotations

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanMeta,
    SidecarCapture,
)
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
    }


def test_merge_reports_history_the_destination_already_holds() -> None:
    source = _slot(o20FD=0x80)

    plan = ds_history.merge(_plan(), source, ds_history.capture(source))

    assert plan.writes == ()
    assert plan.sidecar_restorations[0].status == "not_written"


def test_only_known_history_fields_are_history() -> None:
    (entry,) = ds_history.capture(_slot(o20FD=0x80))

    assert ds_history.is_history(entry)
    assert not ds_history.is_history(SidecarCapture("canonical.ds_history.unknown", "00", "", "r"))
    assert not ds_history.is_history(SidecarCapture("canonical.resources.gold", 1, 0, "r"))


def test_minimap_and_areas_merge_only_within_one_new_game_plus_cycle() -> None:
    # Event 0x1FB takes 0x45 when a New Game+ cycle starts, which clears minimap and areas.
    first_cycle = _slot(o0D8A=0x01, o209C=0x01, o20FD=0x80)
    second_cycle = _slot(o423=0x45)

    across = ds_history.merge(_plan(), second_cycle, ds_history.capture(first_cycle))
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
