"""Inventory planner for Chrono Trigger."""

from __future__ import annotations

from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.common import blocked_plan, planner_meta


class InventoryPlanner:
    """Keep DS inventory writes blocked until template-aware merge exists."""

    field_group = "inventory"

    def build_plan(
        self,
        *,
        source: object,
        source_slot: int | None,
        target: object,
        target_slot: int | None,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
    ):
        del target, policy
        source_ir = source
        if not isinstance(source_ir, ChronoTriggerIr):
            raise TypeError("inventory planner expects ChronoTriggerIr source")
        meta = planner_meta(
            source_format=source_ir.meta["source"]["format"],
            target_format=profile.target_format,
            target_profile=profile.profile_id,
            source_slot=source_slot,
            target_slot=target_slot,
        )
        if not profile.can_write(self.field_group):
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="target profile does not allow inventory writes",
            )
        return blocked_plan(
            meta,
            field_group=self.field_group,
            reason=(
                "inventory crosswalk is integrated, but safe template-aware DS inventory merge "
                "is not implemented"
            ),
        )
