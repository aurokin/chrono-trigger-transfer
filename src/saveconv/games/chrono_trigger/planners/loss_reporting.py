"""Readable descriptions of platform-only state, after all planner guards have run."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from functools import cache
from importlib.resources import files
from typing import cast

from saveconv.core.plans.conversion_plan import ConversionPlan, PlanLoss, PreservedTargetFeature
from saveconv.games.chrono_trigger.inventory_state import InventoryState, ds_exclusive
from saveconv.games.chrono_trigger.ir import CharacterCanonicalDict, ChronoTriggerIr
from saveconv.games.chrono_trigger.planners import ds_history


@cache
def _item_names() -> dict[str, str]:
    return cast(dict[str, str], json.loads(
        files("saveconv.data").joinpath("item_names.json").read_text(encoding="utf-8")
    ))


def named_losses(plan: ConversionPlan) -> ConversionPlan:
    """Attach the established DS/Steam item name alongside the native hexadecimal ID."""
    losses: list[PlanLoss] = []
    for loss in plan.losses:
        match = (re.search(r"\[0x([0-9A-Fa-f]+)\]", loss.field)
                 if loss.field.startswith("canonical.inventory.") else None)
        item = int(match[1], 16) if match else None
        gear = ".equipment." in loss.field or ".blackbird_stash[" in loss.field
        if gear and isinstance(loss.source_value, int):
            item = loss.source_value
        name = _item_names().get(f"0x{item:04X}") if item is not None else None
        losses.append(replace(loss, reason=f"{name} (0x{item:04X}): {loss.reason}")
                      if name is not None else loss)
    return replace(plan, losses=tuple(losses))


def _region_label(field: str) -> str:
    name = field.removeprefix(ds_history.FIELD_PREFIX)
    return {"arena": "Arena monster and training",
            "ds_areas": "Lost Sanctum/Vortex progress"}.get(name, name.replace("_", " "))


def history_loss(plan: ConversionPlan, source: bytes) -> ConversionPlan:
    """Leaving DS history is a loss on this hop even when a sidecar can restore it."""
    entries = ds_history.capture(source)
    regions = [entry for entry in entries if isinstance(entry.original_value, str)]
    if not regions:
        return plan
    losses = tuple(PlanLoss(
        entry.field, "lossy",
        f"{_region_label(entry.field)} unavailable on SNES; "
        "keep the restoration file for the return to DS",
        source_value={"region": entry.field.removeprefix(ds_history.FIELD_PREFIX),
                      "bytes": len(str(entry.original_value)) // 2},
    ) for entry in regions)
    return replace(plan, losses=(*plan.losses, *losses),
                   sidecar_captures=(*plan.sidecar_captures, *entries))


def inherited_history(plan: ConversionPlan, template: bytes) -> ConversionPlan:
    """Describe inherited target history by region and byte count, without a byte dump."""
    regions = {entry.field.removeprefix(ds_history.FIELD_PREFIX):
               len(str(entry.original_value)) // 2 for entry in ds_history.capture(template)
               if isinstance(entry.original_value, str)}
    if not regions:
        return plan
    note = PreservedTargetFeature(
        "canonical.ds_history", "preserve_target",
        "No bound DS return history: inherited template Arena monster/training, "
        "Lost Sanctum/Vortex progress, discovery, bestiary and Extras where present",
        target_value_preview=regions,
    )
    return replace(plan, preserved_target_features=(*plan.preserved_target_features, note))


def inherited_items(plan: ConversionPlan, template: ChronoTriggerIr) -> ConversionPlan:
    """Count the template-exclusive item set supplied when no return lineage is bound."""
    state = cast(
        InventoryState, template.native["source"]["format_specific"]["inventory_validation"]
    )
    bag = state["ds_only"]
    worn = 0
    for value in template.canonical["characters"].values():
        character = cast(CharacterCanonicalDict, value)
        for slot, item in character.get("equipment", {}).items():
            worn += int(ds_exclusive(item or 0, slot))
    if not bag and not worn:
        return plan
    note = PreservedTargetFeature(
        "canonical.inventory.ds_only", "preserve_target",
        "No bound DS return sidecar: template-exclusive bag items stay; equipped "
        "pieces displaced by source loadouts move to the bag "
        "(capacity losses are listed separately)",
        target_value_preview={"bag_item_types": len(bag),
                              "bag_pieces": sum(item["count"] for item in bag),
                              "equipped_pieces": worn},
    )
    return replace(plan, preserved_target_features=(*plan.preserved_target_features, note))
