"""Require complete player state when a bounded history capability is applied."""

from __future__ import annotations

from typing import Final, cast

from saveconv.core.plans.conversion_plan import ConversionPlan, error_summary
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
    *,
    allow_captured_names: bool = False,
) -> str | None:
    """Require complete player state; campaigns may retain exactly captured DS names."""

    if plan.blocked_field_groups or any(issue.severity == "error" for issue in plan.issues):
        cause = error_summary(plan) or plan.blocked_field_groups[0].reason
        return f"{cause}; {capability} requires a successful ordinary player-state plan"
    preserved_names: frozenset[str] = (
        _captured_name_fallbacks(plan) if allow_captured_names else frozenset()
    )
    if any(loss.field not in preserved_names for loss in plan.losses) or not any(
        write.field == "canonical.progress.timer" for write in plan.writes
    ):
        cause = next((loss.reason for loss in plan.losses if loss.field not in preserved_names),
                     "source play time is unreadable or absent")
        return f"{cause}; {capability} requires loss-free player transfer, including play time"
    return inventory_guard_failure(plan, target, profile) or coupled_state_guard_failure(
        plan, preserved_names=preserved_names
    )


def coupled_state_guard_failure(
    plan: ConversionPlan, *, preserved_names: frozenset[str] = frozenset()
) -> str | None:
    fields = {write.field for write in plan.writes}
    if not (_required_coupled_fields() - preserved_names).issubset(fields):
        cause = _missing_write_cause(plan, _required_coupled_fields() - preserved_names - fields)
        return (
            f"{cause}; History transport requires complete character, equipment, name, tech, "
            "gold and save-count writes"
        )
    if any(loss.field.startswith(_COUPLED_PREFIXES) and loss.field not in preserved_names
           for loss in plan.losses) or any(
        feature.field.startswith(_COUPLED_PREFIXES) and feature.field not in preserved_names
        for feature in plan.preserved_target_features
    ):
        return (
            "History transport requires character, name, tech, gold and save-count state "
            "without preservation or loss"
        )
    return None


def _missing_write_cause(plan: ConversionPlan, fields: set[str]) -> str:
    missing = min(fields)
    for feature in plan.preserved_target_features:
        if missing.startswith(feature.field):
            return feature.reason
    return f"missing write for {missing}"


def _captured_name_fallbacks(plan: ConversionPlan) -> frozenset[str]:
    """Only a reported per-name fallback with its exact return value may relax the guard."""
    names = {f"canonical.names.characters.{name}" for name in CHARACTER_NAMES}
    names.add("canonical.names.epoch")
    preserved = {feature.field for feature in plan.preserved_target_features}
    captures = {capture.field: capture for capture in plan.sidecar_captures}
    return frozenset(
        loss.field for loss in plan.losses
        if loss.field in names & preserved and (capture := captures.get(loss.field)) is not None
        and isinstance(capture.original_value, str) and isinstance(capture.exported_value, str)
        and capture.original_value == loss.source_value
        and capture.exported_value == loss.written_value
    )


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
