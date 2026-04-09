"""Characters planner for Chrono Trigger."""

from __future__ import annotations

from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.common import blocked_plan, planner_meta


class CharactersPlanner:
    """Keep character stat/equipment writes blocked until DS status fields are verified."""

    field_group = "characters"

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
        del target, profile, policy
        source_ir = source
        if not isinstance(source_ir, ChronoTriggerIr):
            raise TypeError("characters planner expects ChronoTriggerIr source")
        meta = planner_meta(
            source_format=source_ir.meta["source"]["format"],
            target_format="ds-raw",
            target_profile="chrono_trigger.ds.safe_v1",
            source_slot=source_slot,
            target_slot=target_slot,
        )
        return blocked_plan(
            meta,
            field_group=self.field_group,
            reason="character mapping remains blocked pending CT-011 verified DS status fields",
        )
