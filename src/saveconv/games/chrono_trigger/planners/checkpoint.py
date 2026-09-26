"""Opt-in transport of the fingerprint-bound Cathedral recruitment checkpoint."""

from __future__ import annotations

from dataclasses import replace
from typing import cast

from saveconv.core.plans.conversion_plan import (
    BlockedFieldGroup,
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PreservedTargetFeature,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.checkpoint_state import CATHEDRAL_CHECKPOINT_FINGERPRINTS
from saveconv.games.chrono_trigger.inventory_layout import INVENTORY_LAYOUT
from saveconv.games.chrono_trigger.inventory_state import InventoryState
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr

_CHARACTER_FIELDS = (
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
_REPLACED_FIELDS = (
    "canonical.party",
    "canonical.progress.position",
    "canonical.progress.story_state",
)


def apply_cathedral_checkpoint(
    plan: ConversionPlan,
    *,
    source: ChronoTriggerIr,
    target: object,
    profile: CapabilityProfile,
) -> ConversionPlan:
    """Add coupled checkpoint writes only after ordinary planners fully succeed.

    Failure is an error, not permission to write a partial ordinary conversion.
    Fingerprints bind all event, inventory, location, roster and opaque bytes to
    the inspected native pre/post fixtures; only documented player fields vary.
    """

    if not profile.can_write("checkpoint"):
        return plan
    reason = _guard_failure(source, target, plan, profile)
    if reason is not None:
        return replace(
            plan,
            blocked_field_groups=(
                *plan.blocked_field_groups,
                BlockedFieldGroup(
                    group="checkpoint",
                    reason=reason,
                ),
            ),
            issues=(
                *plan.issues,
                PlanIssue(
                    field_group="checkpoint",
                    classification="blocked",
                    severity="error",
                    field="canonical.progress.story_state",
                    message=reason,
                    default_action="blocked",
                ),
            ),
        )

    writes = _checkpoint_writes(
        plan.meta.target_format,
        organ_open=_matches_reference(source, source.meta["source"]["format"], "post_organ"),
    )
    return replace(
        plan,
        owned_field_groups=tuple(dict.fromkeys((*plan.owned_field_groups, "party", "checkpoint"))),
        writes=tuple(w for w in plan.writes if not w.field.startswith(_REPLACED_FIELDS)) + writes,
        losses=tuple(loss for loss in plan.losses if not loss.field.startswith(_REPLACED_FIELDS)),
        issues=tuple(
            issue for issue in plan.issues if not (issue.field or "").startswith(_REPLACED_FIELDS)
        ),
        preserved_target_features=(
            *(
                feature
                for feature in plan.preserved_target_features
                if not feature.field.startswith(_REPLACED_FIELDS)
            ),
            PreservedTargetFeature(
                field="canonical.progress.story_state.other_flags",
                class_="preserve_target",
                reason=(
                    "Only the tested recruitment counter and organ bit transfer; "
                    "other event bits are preserved"
                ),
            ),
        ),
        warnings=(
            *plan.warnings,
            "Experimental Cathedral checkpoint: only the recorded US save family is supported; "
            "this does not establish general story or location transport.",
        ),
    )


def _matches_reference(ir: ChronoTriggerIr, format_id: str, stage: str) -> bool:
    state = ir.native["source"]["format_specific"].get("cathedral_checkpoint")
    names = {
        "pre": ("pre",),
        "post": ("post",),
        "post_organ": (
            ("post_organ", "post_organ_return") if format_id == "snes-raw" else ("post_organ",)
        ),
    }[stage]
    return (
        ir.meta["source"]["format"] == format_id
        and ir.meta["checksum_valid"] is True
        and isinstance(state, dict)
        and cast(dict[str, object], state).get("fingerprint_sha256")
        in {
            value
            for name, value in CATHEDRAL_CHECKPOINT_FINGERPRINTS[format_id].items()
            if name in names
        }
    )


def _guard_failure(
    source: ChronoTriggerIr,
    target: object,
    plan: ConversionPlan,
    profile: CapabilityProfile,
) -> str | None:
    if profile.checkpoint_policy != "cathedral":
        return "Checkpoint ownership requires an explicit supported checkpoint policy"
    target_format = plan.meta.target_format
    if target_format not in ("snes-raw", "ds-raw"):
        return "Cathedral checkpoint requires a SNES or DS target"
    source_format = "snes-raw" if target_format == "ds-raw" else "ds-raw"
    if not any(
        _matches_reference(source, source_format, stage) for stage in ("post", "post_organ")
    ):
        return "Source does not match a recorded post-Frog Cathedral checkpoint family"
    if not isinstance(target, ChronoTriggerIr) or not _matches_reference(
        target, target_format, "pre"
    ):
        return "Template does not match the recorded pre-Frog checkpoint family"

    inventory_failure = _inventory_guard_failure(plan, target, profile)
    if inventory_failure is not None:
        return inventory_failure

    fields = {write.field for write in plan.writes}
    if not _required_coupled_fields().issubset(fields):
        return (
            "Checkpoint advancement requires complete character, equipment, name, tech, "
            "gold and save-count writes"
        )
    if any(loss.field.startswith(_COUPLED_PREFIXES) for loss in plan.losses) or any(
        feature.field.startswith(_COUPLED_PREFIXES) for feature in plan.preserved_target_features
    ):
        return (
            "Checkpoint requires character, name, tech, gold and save-count state "
            "without preservation or loss"
        )
    return None


def _required_coupled_fields() -> set[str]:
    fields = {
        f"canonical.characters.{name}.{field}"
        for name in CHARACTER_NAMES
        for field in _CHARACTER_FIELDS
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


def _checkpoint_writes(target_format: str, *, organ_open: bool) -> tuple[PatchWrite, ...]:
    story, roster, joined, xy = (
        (0x228, 0xD38, 0xD41, 0x42A) if target_format == "ds-raw" else (0x603, 0x580, 0x5AF, 0x5F5)
    )
    # The reference fingerprints bind these exact values, including joined bit0.
    values = [
        ("canonical.progress.story_state.counter", story, 0x15),
        (
            "canonical.progress.story_state.cathedral_organ_open",
            story + 0xFF,
            0x10 if organ_open else 0,
        ),
        ("canonical.party.joined_mask", joined, 0xE8),
        ("canonical.progress.position.x", xy, 25),
        ("canonical.progress.position.y", xy + 1, 35),
        *(
            (f"canonical.party.roster[{index}]", roster + index, value)
            for index, value in enumerate((0, 2, 4, 1, 0x80, 0x80, 0x80, 0x80, 0x80))
        ),
    ]
    return tuple(
        PatchWrite(
            space="slot",
            field=field,
            offset=offset,
            length=1,
            encoding="u8",
            planner="checkpoint",
            value_preview=value,
        )
        for field, offset, value in values
    )


def _inventory_guard_failure(
    plan: ConversionPlan,
    target: ChronoTriggerIr,
    profile: CapabilityProfile,
) -> str | None:
    if profile.inventory_policy != "source_shared" or "inventory" not in plan.owned_field_groups:
        return "Checkpoint requires source-exact ordinary inventory transfer"
    if any(block.group == "inventory" for block in plan.blocked_field_groups):
        return "Checkpoint inventory validation failed"
    inventory_fields = {write.field for write in plan.writes if write.planner == "inventory"}
    if profile.target_format == "ds-raw":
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
    if not required.issubset(inventory_fields):
        return "Checkpoint requires complete ordinary inventory writes"
    for item in (*plan.losses, *plan.preserved_target_features):
        if item.field.startswith("canonical.inventory") and not item.field.startswith(
            "canonical.inventory.key_item"
        ):
            return "Checkpoint cannot preserve or lose ordinary source inventory"
    return None
