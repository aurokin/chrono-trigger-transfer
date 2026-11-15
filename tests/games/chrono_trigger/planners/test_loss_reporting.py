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
    assert history_loss(_plan(), bytes(raw)) == _plan()
    assert inherited_history(_plan(), bytes(raw)) == _plan()
    raw[0x217C] = 1
    raw[0x2139] = 1
    raw[0x20F9] = 1
    loss = history_loss(_plan(), bytes(raw))
    assert len(loss.losses) == 4
    assert any("Arena monster" in item.reason for item in loss.losses)
    counts = {item.field.removeprefix("canonical.ds_history."): item.source_value
              for item in loss.losses}
    assert counts["arena"] == {"region": "arena", "bytes": 116}
    assert counts["ds_areas"] == {"region": "ds_areas", "bytes": 36}
    assert {entry.field for entry in loss.sidecar_captures} >= {item.field for item in loss.losses}
    note = inherited_history(_plan(), bytes(raw)).preserved_target_features[0]
    assert note.target_value_preview == {
        "bestiary": 48, "arena": 116, "ds_areas": 36, "ds_only_events": 13,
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
