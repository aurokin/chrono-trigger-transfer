"""Readable descriptions of platform-only state, after all planner guards have run."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from functools import cache
from importlib.resources import files
from typing import cast

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PlanLoss,
    PreservedTargetFeature,
    SidecarCapture,
)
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


# Native fair-pre slots (USA/EU/JP) initialize these bits before any discovery.
# The independent JP naming control also records one additional music bit.
_FRESH_BITS = {
    0x209C: 1, 0x209E: 32, 0x20A1: 16, 0x20A3: 128, 0x20A5: 8,
    0x20A6: 4, 0x20A7: 8, 0x20B2: 13, 0x20B3: 8,
    0x20CA: 2, 0x20D8: 1, 0x20DE: 4, 0x20E3: 2, 0x20AE: 1, 0x21DB: 2,
}
_RECORD_LABELS = {
    "minimap": "explored maps", "area_registry": "area list", "music_history": "music list",
    "tech_registry": "technique list", "item_registry": "item list", "bestiary": "bestiary",
    "extras_unlocks": "Extras unlocks", "extras_endings": "endings log",
    "ds_only_events": "DS event records", "clear_count": "clear count",
}


def _history_groups(source: bytes) -> tuple[tuple[str, str, dict[str, int]], ...]:
    """Player summaries with capture sizes retained as technical report detail."""
    masks = ds_history.capture_masks()
    changed = {
        name: len(region) for name, region in masks.items()
        if any(source[offset] & mask & ~_FRESH_BITS.get(offset, 0)
               for offset, mask in region.items())
    }
    groups: list[tuple[str, str, dict[str, int]]] = []
    records = {name: changed[name] for name in _RECORD_LABELS if name in changed}
    if records:
        groups.append(("records", "DS records: " + ", ".join(
            _RECORD_LABELS[name] for name in records
        ), records))
    if source[0x217C] or any(source[0x21E0:0x21E8]):
        details = ["monster present"] if source[0x217C] else ["training state"]
        if int.from_bytes(source[0x21E4:0x21E8], "little") > int.from_bytes(
            source[0xD4C:0xD50], "little"
        ):
            details.append("training in progress")
        groups.append(("arena", "Arena: " + ", ".join(details), {"arena": len(masks["arena"])}))
    if "ds_areas" in changed:
        groups.append(("ds_areas", "Lost Sanctum / Dimensional Vortex progress",
                       {"ds_areas": changed["ds_areas"]}))
    return tuple(groups)


def history_loss(plan: ConversionPlan, source: bytes) -> ConversionPlan:
    """Report progress beyond native initialization, retaining full region captures."""
    losses = tuple(PlanLoss(
        f"{ds_history.FIELD_PREFIX}{name}", "lossy",
        f"{label} unavailable on SNES; keep the restoration file for the return to DS",
        source_value={"regions": regions},
        capture_fields=tuple(f"{ds_history.FIELD_PREFIX}{region}" for region in regions),
    ) for name, label, regions in _history_groups(source))
    captures = ds_history.capture(source)
    # Zero is lineage evidence too: returning onto a cleared template must not inherit it.
    if not any(entry.field == f"{ds_history.FIELD_PREFIX}clear_count" for entry in captures):
        captures += (SidecarCapture(f"{ds_history.FIELD_PREFIX}clear_count", "0000", "",
                                   ds_history.REASON),)
    return replace(plan, losses=(*plan.losses, *losses),
                   sidecar_captures=(*plan.sidecar_captures, *captures))


def inherited_history(plan: ConversionPlan, template: bytes) -> ConversionPlan:
    """Say which destination features supply state when no DS lineage is bound."""
    groups = _history_groups(template)
    if not groups:
        return plan
    note = PreservedTargetFeature(
        "canonical.ds_history", "preserve_target",
        "The output inherits from the destination save: " + "; ".join(
            label for _, label, _ in groups
        ),
        target_value_preview={name: regions for name, _, regions in groups},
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
