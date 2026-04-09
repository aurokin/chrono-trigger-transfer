"""Party planner for Chrono Trigger."""

from __future__ import annotations

from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.common import blocked_plan, planner_meta


class PartyPlanner:
    """Keep party writes blocked until CT-009 verification is complete."""

    field_group = "party"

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
            raise TypeError("party planner expects ChronoTriggerIr source")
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
                reason="target profile does not allow party writes",
            )
        return blocked_plan(
            meta,
            field_group=self.field_group,
            reason="party mapping remains blocked pending CT-009 controlled-fixture verification",
        )
