"""Opt-in fair household transfer: cat count, prizes, clones and Cat Food together.

Guards follow data/household_consumer_static_evidence.json. Gameplay acceptance
of converted households is pending; every failed guard rejects the conversion.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final, cast

from saveconv.core.plans.conversion_plan import (
    BlockedFieldGroup,
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PreservedTargetFeature,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.household_state import HOUSEHOLD_EVENTS, HouseholdState
from saveconv.games.chrono_trigger.inventory_state import InventoryState
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.player_state_guard import (
    coupled_state_guard_failure,
    inventory_guard_failure,
)

_STORY = "canonical.progress.story_state"
# Written in HOUSEHOLD_EVENTS order: 53, 5D, 5E, 5F.
_FIELDS: Final[tuple[str, ...]] = (
    f"{_STORY}.household_cat_count",
    f"{_STORY}.household_prizes",
    f"{_STORY}.household_clones",
    "canonical.resources.cat_food",
)
_CLONE_KEYS: Final[dict[str, int]] = {"snes-raw": 0xE2, "ds-raw": 0x5013}
# Leene Square and the other fair maps whose scenes cache or update the household.
_FAIR_MAPS: Final[frozenset[int]] = frozenset({0x05, 0x1B2, 0x1B7})
_WON_CAT = 0x80


def apply_household(
    plan: ConversionPlan,
    *,
    source: ChronoTriggerIr,
    target: object,
    profile: CapabilityProfile,
) -> ConversionPlan:
    """Write all four household bytes from the source, or block the whole plan."""

    if not profile.can_write("household"):
        return plan
    reason = _guard_failure(plan, source, target, profile)
    if reason is not None:
        return replace(
            plan,
            blocked_field_groups=(
                *plan.blocked_field_groups,
                BlockedFieldGroup(group="household", reason=reason),
            ),
            issues=(
                *plan.issues,
                PlanIssue(
                    field_group="household",
                    field=f"{_STORY}.household",
                    classification="blocked",
                    severity="error",
                    message=reason,
                    default_action="blocked",
                ),
            ),
        )
    assert isinstance(target, ChronoTriggerIr)
    source_values = _state(source)["household"]
    target_values = _state(target)["household"]
    event_base = 0x228 if plan.meta.target_format == "ds-raw" else 0x603
    owned = {*_FIELDS, _STORY}
    return replace(
        plan,
        owned_field_groups=(*plan.owned_field_groups, "household"),
        writes=(
            *plan.writes,
            *(
                PatchWrite(
                    space="slot",
                    field=field,
                    offset=event_base + event,
                    length=1,
                    encoding="u8",
                    planner="household",
                    value_preview=value,
                )
                for field, event, value in zip(
                    _FIELDS, HOUSEHOLD_EVENTS, source_values, strict=True
                )
            ),
        ),
        issues=tuple(issue for issue in plan.issues if issue.field not in owned),
        preserved_target_features=(
            *(f for f in plan.preserved_target_features if f.field not in owned),
            PreservedTargetFeature(
                field=f"{_STORY}.other_flags",
                class_="preserve_target",
                reason="Story is preserved except household events 53/5D/5E and Cat Food 5F; "
                "Silver Points, trial choices, keys and location stay target-owned",
            ),
        ),
        warnings=(
            *plan.warnings,
            "Experimental household transfer (gameplay acceptance pending): events 53/5D/5E/5F "
            f"become {bytes(source_values).hex(' ')} (template {bytes(target_values).hex(' ')}). "
            "Later fair entries may update cats and food randomly.",
        ),
    )


def _state(ir: ChronoTriggerIr) -> HouseholdState:
    return cast(HouseholdState, ir.native["source"]["format_specific"]["household_state"])


def _valid(ir: object, format_id: str) -> ChronoTriggerIr | None:
    if not isinstance(ir, ChronoTriggerIr) or ir.meta["source"]["format"] != format_id:
        return None
    if ir.meta["checksum_valid"] is not True:
        return None
    return ir if "household_state" in ir.native["source"]["format_specific"] else None


def _guard_failure(
    plan: ConversionPlan,
    source: ChronoTriggerIr,
    target: object,
    profile: CapabilityProfile,
) -> str | None:
    if profile.checkpoint_policy != "none" or any(
        profile.can_write(group) for group in ("checkpoint", "fair_history", "silver_points")
    ):
        return "Household transfer cannot be combined with checkpoint, cat/candy or Silver Points"
    target_format = plan.meta.target_format
    source_format = "snes-raw" if target_format == "ds-raw" else "ds-raw"
    valid_source = _valid(source, source_format)
    valid_target = _valid(target, target_format)
    if valid_source is None or valid_target is None:
        return "Household transfer requires checksum-valid source and template slots"
    return (
        _value_failure(_state(valid_source)["household"])
        or _clone_route_failure(valid_source, valid_target)
        or _target_failure(_state(valid_source)["household"], _state(valid_target))
        or _player_transfer_failure(plan, valid_target, profile)
    )


def _value_failure(household: list[int]) -> str | None:
    count, prizes, clones, food = household
    if count > 16:
        return f"Source cat count {count} exceeds 16"
    if food > 200:
        return f"Source Cat Food {food} exceeds 200"
    if clones & 0x80:
        return f"Source clone flags 0x{clones:02X} set the never-used bit 0x80"
    if count and not prizes & _WON_CAT:
        return f"Source has {count} extra cats without the won-cat flag (5D&80)"
    return None


def _clone_route_failure(source: ChronoTriggerIr, target: ChronoTriggerIr) -> str | None:
    for role, ir in (("Source", source), ("Template", target)):
        story_7c, story_14f = _state(ir)["clone_route"]
        if story_7c & 0x01 or story_14f & 0x01:
            return f"{role} has Clone revival-route flags (7C={story_7c:02X}, 14F={story_14f:02X})"
        fmt = ir.meta["source"]["format"]
        inventory = cast(
            InventoryState, ir.native["source"]["format_specific"]["inventory_validation"]
        )
        if any(key["item_id"] == _CLONE_KEYS[fmt] for key in inventory["keys"]):
            return f"{role} holds the Clone key item"
    return None


def _target_failure(household: list[int], target: HouseholdState) -> str | None:
    if target["map_id"] in _FAIR_MAPS:
        return f"Template is saved in fair map 0x{target['map_id']:X}; save outside the fair"
    joined = target["joined_mask"]
    _, prizes, clones, _ = household
    for label, flags in (("prize", prizes), ("clone", clones)):
        missing = [
            name
            for index, name in enumerate(CHARACTER_NAMES)
            if flags & (1 << index) and not joined & (0x80 >> index)
        ]
        if missing:
            return f"Source {label} flags belong to characters the template has not recruited: " + (
                ", ".join(missing)
            )
    if prizes & _WON_CAT and sum(joined & (0x80 >> i) != 0 for i in range(7)) < 2:
        return "The won cat (5D&80) requires at least two joined characters in the template"
    return None


def _player_transfer_failure(
    plan: ConversionPlan,
    target: ChronoTriggerIr,
    profile: CapabilityProfile,
) -> str | None:
    if plan.blocked_field_groups or any(issue.severity == "error" for issue in plan.issues):
        return "Household transfer requires a successful ordinary player-state plan"
    if plan.losses or not any(write.field == "canonical.progress.timer" for write in plan.writes):
        return "Household transfer requires loss-free player transfer, including play time"
    return inventory_guard_failure(plan, target, profile) or coupled_state_guard_failure(plan)
