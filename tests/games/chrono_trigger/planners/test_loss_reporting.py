from __future__ import annotations

from saveconv.core.plans.conversion_plan import ConversionPlan, PlanLoss, PlanMeta
from saveconv.games.chrono_trigger.planners.loss_reporting import (
    history_loss,
    inherited_history,
    named_losses,
)


def _plan() -> ConversionPlan:
    return ConversionPlan(PlanMeta("chrono-trigger", "ds-raw", "snes-raw", "test"))


def test_history_is_reported_as_loss_and_inherited_target_summary() -> None:
    raw = bytearray(0x2800)
    assert history_loss(_plan(), bytes(raw)).losses == ()
    assert inherited_history(_plan(), bytes(raw)) == _plan()
    raw[0x217C] = 1
    raw[0x2139] = 1
    raw[0x20F9] = 1
    loss = history_loss(_plan(), bytes(raw))
    assert len(loss.losses) == 3
    assert any("monster present" in item.reason for item in loss.losses)
    counts = {item.field.removeprefix("canonical.ds_history."): item.source_value
              for item in loss.losses}
    assert counts["arena"] == {"regions": {"arena": 116}}
    assert counts["ds_areas"] == {"regions": {"ds_areas": 36}}
    captures = {entry.field for entry in loss.sidecar_captures}
    assert all(set(item.capture_fields) <= captures for item in loss.losses)
    note = inherited_history(_plan(), bytes(raw)).preserved_target_features[0]
    assert note.target_value_preview == {
        "records": {"bestiary": 48}, "arena": {"arena": 116}, "ds_areas": {"ds_areas": 36},
    }



def test_item_losses_include_names_and_native_ids() -> None:
    from dataclasses import replace

    plan = replace(_plan(), losses=(
        PlanLoss("canonical.inventory.ds_only[0x4015]", "lossy", "left out", 2),
        PlanLoss("canonical.characters.Crono.equipment.weapon", "lossy", "unequipped", 0x005A),
        PlanLoss("canonical.progress.timer", "lossy", "clamped", 400000),
        PlanLoss("canonical.progress.blackbird_stash[0].weapon", "lossy", "left out", 0x005A),
    ))
    losses = named_losses(plan).losses
    assert "(0x4015)" in losses[0].reason and "ds_only" not in losses[0].reason
    assert "Icewyrm (0x005A)" in losses[1].reason
    assert losses[2] == plan.losses[2]
    assert "Icewyrm (0x005A)" in losses[3].reason


def test_initialized_ds_state_does_not_claim_lost_progress() -> None:
    raw = bytearray(0x2800)
    # Nonzero region initializers from the native fair-pre corpus slot.
    for offset, value in {
        0x209C: 1, 0x209E: 32, 0x20A1: 16, 0x20A3: 128, 0x20A5: 8,
        0x20A6: 4, 0x20A7: 8, 0x20B2: 13, 0x20CA: 2, 0x20D8: 1,
        0x20DE: 4, 0x20E3: 2, 0x20AE: 1, 0x21DB: 2,
    }.items():
        raw[offset] = value
    assert history_loss(_plan(), bytes(raw)).losses == ()
    assert inherited_history(_plan(), bytes(raw)) == _plan()
    raw[0x20F9] = 1
    raw[0x20BB] = 1
    plan = history_loss(_plan(), bytes(raw))
    assert len(plan.losses) == 1
    assert plan.losses[0].capture_fields == (
        "canonical.ds_history.tech_registry", "canonical.ds_history.bestiary",
    )
    assert "Arena" not in inherited_history(_plan(), bytes(raw)).preserved_target_features[0].reason


def test_training_and_clear_count_are_reported_and_clear_count_returns_exactly() -> None:
    from saveconv.games.chrono_trigger.planners import ds_history

    raw = bytearray(0x2800)
    raw[0x217C] = 1
    raw[0x21E4] = 1
    raw[0xD54] = 3
    plan = history_loss(_plan(), bytes(raw))
    assert any("training in progress" in loss.reason for loss in plan.losses)
    assert plan.losses[0].source_value == {"regions": {"clear_count": 2}}
    # A different destination's count must be replaced, not OR-merged (3 | 4 == 7).
    template = bytearray(0x2800)
    template[0xD54] = 4
    restored = ds_history.merge(_plan(), bytes(template), plan.sidecar_captures)
    assert next(w.value_preview for w in restored.writes if w.offset == 0xD54) == 3
    zero = history_loss(_plan(), bytes(0x2800))
    restored = ds_history.merge(_plan(), bytes(template), zero.sidecar_captures)
    assert next(w.value_preview for w in restored.writes if w.offset == 0xD54) == 0
