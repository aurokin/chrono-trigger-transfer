"""Planner bundle for Chrono Trigger field groups."""

from __future__ import annotations

from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.core.plans.merge import merge_plans
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.cat_candy import apply_cat_candy_history
from saveconv.games.chrono_trigger.planners.characters import CharactersPlanner
from saveconv.games.chrono_trigger.planners.checkpoint import apply_cathedral_checkpoint
from saveconv.games.chrono_trigger.planners.household import apply_household
from saveconv.games.chrono_trigger.planners.inventory import InventoryPlanner
from saveconv.games.chrono_trigger.planners.names import NamesPlanner
from saveconv.games.chrono_trigger.planners.options import apply_options
from saveconv.games.chrono_trigger.planners.party import PartyPlanner
from saveconv.games.chrono_trigger.planners.progress import ProgressPlanner
from saveconv.games.chrono_trigger.planners.resources import ResourcesPlanner
from saveconv.games.chrono_trigger.planners.silver_points import apply_silver_points
from saveconv.games.chrono_trigger.planners.source_inventory import SourceInventoryPlanner
from saveconv.games.chrono_trigger.planners.tech_registry import apply_tech_registry

DEFAULT_PLANNERS = (
    NamesPlanner(),
    ResourcesPlanner(),
    PartyPlanner(),
    CharactersPlanner(),
    InventoryPlanner(),
    ProgressPlanner(),
)


def build_profiled_plan(
    *,
    source: ChronoTriggerIr,
    source_slot: int | None,
    target: object,
    target_slot: int | None,
    profile: CapabilityProfile,
    policy: ConversionPolicy,
) -> ConversionPlan:
    """Run the default field-group planners and merge their outputs."""

    planners = tuple(
        SourceInventoryPlanner()
        if planner.field_group == "inventory" and profile.inventory_policy == "source_shared"
        else planner
        for planner in DEFAULT_PLANNERS
    )
    plans = tuple(
        planner.build_plan(
            source=source,
            source_slot=source_slot,
            target=target,
            target_slot=target_slot,
            profile=profile,
            policy=policy,
        )
        for planner in planners
    )
    plan = apply_cathedral_checkpoint(
        merge_plans(plans[0].meta, *plans), source=source, target=target, profile=profile,
    )

    plan = apply_options(plan, source=source, target=target, profile=profile)
    plan = apply_cat_candy_history(plan, source=source, target=target, profile=profile)
    plan = apply_silver_points(plan, source=source, target=target, profile=profile)
    plan = apply_household(plan, source=source, target=target, profile=profile)
    return apply_tech_registry(plan, target=target)
