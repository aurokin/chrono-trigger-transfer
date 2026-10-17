"""Resources planner for Chrono Trigger."""

from __future__ import annotations

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PlanLoss,
    PreservedTargetFeature,
    SidecarCapture,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.adapters.ds import (
    MONEY_OFFSET,
    SAVE_COUNT_MAX,
    SAVE_COUNT_OFFSET,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.common import (
    blocked_plan,
    planner_meta,
    preserve_target_plan,
)

_SAVE_COUNT_REASON = "DS save count stops at 99 and clamps larger SNES values"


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
        issues: list[PlanIssue] = []
        losses: list[PlanLoss] = []
        captures: list[SidecarCapture] = []
        preserved_target_features: list[PreservedTargetFeature] = []
        for field_name in ("silver_points", "cat_food"):
            if resources[field_name] is None:
                continue
            field_path = f"canonical.resources.{field_name}"
            reason = (
                f"{field_name.replace('_', ' ')} is mapped in both formats, but its "
                "coupled fair or household state is not write-owned; preserve target/template value"
            )
            issues.append(
                PlanIssue(
                    field_group=self.field_group,
                    field=field_path,
                    classification="preserve_target",
                    severity="info",
                    message=reason,
                    default_action="preserve_target",
                )
            )
            preserved_target_features.append(
                PreservedTargetFeature(
                    field=field_path,
                    class_="preserve_target",
                    reason=reason,
                )
            )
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
        save_count = resources["save_count"]
        if save_count is not None:
            written_save_count = min(save_count, SAVE_COUNT_MAX)
            writes.append(
                PatchWrite(
                    space="slot",
                    field="canonical.resources.save_count",
                    offset=SAVE_COUNT_OFFSET,
                    length=4,
                    encoding="u32le",
                    planner=self.field_group,
                    value_preview=written_save_count,
                )
            )
            if save_count != written_save_count:
                losses.append(
                    PlanLoss(
                        field="canonical.resources.save_count",
                        class_="lossy",
                        reason=_SAVE_COUNT_REASON,
                        source_value=save_count,
                        written_value=written_save_count,
                        severity="warning",
                    )
                )
                captures.append(
                    SidecarCapture(
                        "canonical.resources.save_count",
                        save_count,
                        written_save_count,
                        _SAVE_COUNT_REASON,
                    )
                )
        if writes:
            return ConversionPlan(
                meta=meta,
                owned_field_groups=(self.field_group,),
                writes=tuple(writes),
                issues=tuple(issues),
                losses=tuple(losses),
                preserved_target_features=tuple(preserved_target_features),
                sidecar_captures=tuple(captures),
            )
        base_plan = preserve_target_plan(
            meta,
            field_group=self.field_group,
            field="canonical.resources",
            reason="source gold and save count are absent; preserve target/template values",
        )
        return ConversionPlan(
            meta=base_plan.meta,
            issues=base_plan.issues + tuple(issues),
            preserved_target_features=(
                base_plan.preserved_target_features + tuple(preserved_target_features)
            ),
        )
