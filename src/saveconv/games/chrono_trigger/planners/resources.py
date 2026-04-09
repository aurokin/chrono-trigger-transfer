"""Resources planner for Chrono Trigger."""

from __future__ import annotations

from saveconv.core.plans.conversion_plan import PatchWrite
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.adapters.ds import MONEY_OFFSET, SAVE_COUNT_OFFSET
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.common import (
    blocked_plan,
    exact_write_plan,
    planner_meta,
    preserve_target_plan,
)


class ResourcesPlanner:
    """Plan confirmed resource-field writes."""

    field_group = "resources"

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
        if not isinstance(source, ChronoTriggerIr):
            raise TypeError("resources planner expects ChronoTriggerIr source")
        source_ir = source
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
                reason="target profile does not allow resources writes",
            )
        resources = source_ir.canonical["resources"]
        writes: list[PatchWrite] = []
        if resources["gold"] is not None:
            writes.append(
                PatchWrite(
                    space="slot",
                    field="canonical.resources.gold",
                    offset=MONEY_OFFSET,
                    length=4,
                    encoding="u32le",
                    planner=self.field_group,
                    value_preview=resources["gold"],
                )
            )
        if resources["save_count"] is not None:
            writes.append(
                PatchWrite(
                    space="slot",
                    field="canonical.resources.save_count",
                    offset=SAVE_COUNT_OFFSET,
                    length=4,
                    encoding="u32le",
                    planner=self.field_group,
                    value_preview=resources["save_count"],
                )
            )
        if writes:
            return exact_write_plan(meta, field_group=self.field_group, writes=tuple(writes))
        return preserve_target_plan(
            meta,
            field_group=self.field_group,
            field="canonical.resources",
            reason="source resources are absent; preserve target/template values",
        )
