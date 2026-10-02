"""Require complete player state when a bounded history capability is applied."""

from __future__ import annotations

from typing import Final, cast

from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.inventory_layout import INVENTORY_LAYOUT
from saveconv.games.chrono_trigger.inventory_state import InventoryState
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr

# The guarded fields of each character record; history transport requires a write for each.
CHARACTER_FIELDS: Final[tuple[str, ...]] = (
    "level",
    "exp",
    "next_level_exp",
    "current_hp",
    "max_hp",
    "base_max_hp",
    "current_mp",
    "max_mp",
    "total_tp",
    "next_tech_tp",
    "equipment.weapon",
    "equipment.armor",
    "equipment.helmet",
    "equipment.accessory",
    "stats.baseline_power",
    "stats.baseline_stamina",
    "stats.baseline_hit",
    "stats.baseline_evade",
    "stats.baseline_magic",
    "stats.baseline_magdef",
    "stats.base_power",
    "stats.base_stamina",
    "stats.base_speed",
    "stats.base_magic",
    "stats.base_hit",
    "stats.base_evade",
    "stats.base_magdef",
    "stats.current_power",
    "stats.current_stamina",
    "stats.current_speed",
    "stats.current_magic",
    "stats.current_hit",
    "stats.current_evade",
    "stats.current_magdef",
    "stats.current_attack",
    "stats.current_defense",
)
_RESOURCE_FIELDS = ("canonical.resources.gold", "canonical.resources.save_count")
_COUPLED_PREFIXES = (
    "canonical.names",
    "canonical.characters",
    "canonical.techs",
    *_RESOURCE_FIELDS,
)


def player_transfer_failure(
    plan: ConversionPlan,
    target: ChronoTriggerIr,
    profile: CapabilityProfile,
    capability: str,
) -> str | None:
    """Require a successful, loss-free ordinary player plan before ``capability`` applies."""

    if plan.blocked_field_groups or any(issue.severity == "error" for issue in plan.issues):
        return f"{capability} requires a successful ordinary player-state plan"
    if plan.losses or not any(write.field == "canonical.progress.timer" for write in plan.writes):
        return f"{capability} requires loss-free player transfer, including play time"
    return inventory_guard_failure(plan, target, profile) or coupled_state_guard_failure(plan)


def coupled_state_guard_failure(plan: ConversionPlan) -> str | None:
    fields = {write.field for write in plan.writes}
    if not _required_coupled_fields().issubset(fields):
        return (
            "History transport requires complete character, equipment, name, tech, "
            "gold and save-count writes"
        )
    if any(loss.field.startswith(_COUPLED_PREFIXES) for loss in plan.losses) or any(
        feature.field.startswith(_COUPLED_PREFIXES) for feature in plan.preserved_target_features
    ):
        return (
            "History transport requires character, name, tech, gold and save-count state "
            "without preservation or loss"
        )
    return None


def _required_coupled_fields() -> set[str]:
    fields = {
        f"canonical.characters.{name}.{field}"
        for name in CHARACTER_NAMES
        for field in CHARACTER_FIELDS
    }
    fields.update(f"canonical.names.characters.{name}" for name in CHARACTER_NAMES)
    fields.update(("canonical.names.epoch", "canonical.techs.magic_access_mask"))
    fields.update(_RESOURCE_FIELDS)
    fields.update(
        f"canonical.techs.{group}[{index}]"
        for group, count in (
            ("counts", 7),
            ("single_masks", 7),
            ("dual_masks", 15),
            ("triple_masks", 15),
        )
        for index in range(count)
    )
    return fields


def inventory_guard_failure(
    plan: ConversionPlan,
    target: ChronoTriggerIr,
    profile: CapabilityProfile,
) -> str | None:
    if profile.inventory_policy != "source_shared" or "inventory" not in plan.owned_field_groups:
        return "History transport requires source-exact ordinary inventory transfer"
    if any(block.group == "inventory" for block in plan.blocked_field_groups):
        return "History transport inventory validation failed"
    inventory_fields = {write.field for write in plan.writes if write.planner == "inventory"}
    required = _required_inventory_fields(target, profile.target_format)
    if not required.issubset(inventory_fields):
        return "History transport requires complete ordinary inventory writes"
    for item in (*plan.losses, *plan.preserved_target_features):
        if item.field.startswith("canonical.inventory") and not item.field.startswith(
            "canonical.inventory.key_item"
        ):
            return "History transport cannot preserve or lose ordinary source inventory"
    return None


def _required_inventory_fields(target: ChronoTriggerIr, target_format: str) -> set[str]:
    if target_format == "ds-raw":
        required = {
            f"canonical.inventory.{category}[{index}].{field}"
            for category, _, capacity in INVENTORY_LAYOUT
            if category != "key_item"
            for index in range(capacity)
            for field in ("ds_id", "count")
        }
    else:
        state = cast(
            InventoryState, target.native["source"]["format_specific"]["inventory_validation"]
        )
        keys = {item["index"] for item in state["keys"]}
        required = {
            f"canonical.inventory.native_items[{index}].{field}"
            for index in range(256)
            if index not in keys
            for field in ("snes_id", "count")
        }
    return required
