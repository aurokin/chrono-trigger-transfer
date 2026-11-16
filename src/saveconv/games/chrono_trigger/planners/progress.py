"""Progress planner for Chrono Trigger."""

from __future__ import annotations

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanAssumption,
    PlanIssue,
    PlanLoss,
    PreservedTargetFeature,
    SidecarCapture,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.adapters.ds import (
    TIMER_MAX_SECONDS,
    TIMER_MIRROR_OFFSET,
    TIMER_OFFSET,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.common import blocked_plan, planner_meta

DS_CLOCK_REASON = "DS play clock stops at 99:59:00; restoration file retains excess seconds"


class ProgressPlanner:
    """Plan confirmed progress writes while preserving unresolved world state."""

    field_group = "progress"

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
            raise TypeError("progress planner expects ChronoTriggerIr source")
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
                reason="target profile does not allow progress writes",
            )

        progress = source_ir.canonical["progress"]
        writes: list[PatchWrite] = []
        assumptions: list[PlanAssumption] = []
        preserved: list[PreservedTargetFeature] = []
        issues: list[PlanIssue] = []

        losses: tuple[PlanLoss, ...] = ()
        captures: tuple[SidecarCapture, ...] = ()

        # Timer -> u32 LE seconds at two offsets
        timer = progress.get("timer")
        timer_seconds = timer.get("seconds") if timer is not None else None
        if isinstance(timer_seconds, int):
            seconds, losses, captures = _native_timer(timer_seconds)
            writes.append(PatchWrite(
                space="slot",
                field="canonical.progress.timer",
                offset=TIMER_OFFSET,
                length=4,
                encoding="u32le",
                planner=self.field_group,
                value_preview=seconds,
            ))
            writes.append(PatchWrite(
                space="slot",
                field="canonical.progress.timer_mirror",
                offset=TIMER_MIRROR_OFFSET,
                length=4,
                encoding="u32le",
                planner=self.field_group,
                value_preview=seconds,
            ))
            assumptions.append(PlanAssumption(
                field="canonical.progress.timer",
                class_="derived",
                reason="SNES timer converted to DS total seconds; sub-second precision lost",
                source_value=timer,
                chosen_value=seconds,
            ))
        else:
            preserved.append(PreservedTargetFeature(
                field="canonical.progress.timer",
                class_="preserve_target",
                reason="source timer is absent; preserving target template value",
            ))

        # World / era bits are not fully split yet; preserve target for now.
        world = progress.get("world")
        map_id_value = world.get("map_id") if world is not None else None
        if isinstance(map_id_value, int):
            preserved.append(PreservedTargetFeature(
                field="canonical.progress.world",
                class_="preserve_target",
                reason="world/map word still carries unresolved era semantics; preserving target",
            ))
            issues.append(PlanIssue(
                field_group=self.field_group,
                field="canonical.progress.world",
                classification="preserve_target",
                severity="info",
                message="world/map word still carries unresolved era semantics; preserving target",
                default_action="preserve_target",
            ))
        else:
            preserved.append(PreservedTargetFeature(
                field="canonical.progress.world",
                class_="preserve_target",
                reason="source world/map data is absent; preserving target template value",
            ))

        # Position, story state, and era are not yet mapped; preserve target
        if progress.get("position") is not None:
            preserved.append(PreservedTargetFeature(
                field="canonical.progress.position",
                class_="preserve_target",
                reason="position mapping not implemented; preserving target template value",
            ))
            issues.append(PlanIssue(
                field_group=self.field_group,
                field="canonical.progress.position",
                classification="preserve_target",
                severity="info",
                message="position mapping not implemented; preserving target template value",
                default_action="preserve_target",
            ))
        preserved.append(PreservedTargetFeature(
            field="canonical.progress.story_state",
            class_="preserve_target",
            reason="story state mapping not implemented; preserving target template value",
        ))
        issues.append(PlanIssue(
            field_group=self.field_group,
            field="canonical.progress.story_state",
            classification="preserve_target",
            severity="info",
            message="story state mapping not implemented; preserving target template value",
            default_action="preserve_target",
        ))

        if writes:
            return ConversionPlan(
                meta=meta,
                owned_field_groups=(self.field_group,),
                writes=tuple(writes),
                losses=tuple(losses),
                sidecar_captures=tuple(captures),
                assumptions=tuple(assumptions),
                preserved_target_features=tuple(preserved),
                issues=tuple(issues),
            )
        return ConversionPlan(
            meta=meta,
            preserved_target_features=tuple(preserved),
            issues=tuple(issues),
        )


def _native_timer(seconds: int) -> tuple[int, tuple[PlanLoss, ...], tuple[SidecarCapture, ...]]:
    written = min(seconds, TIMER_MAX_SECONDS)
    if seconds == written:
        return written, (), ()
    reason = DS_CLOCK_REASON
    return written, (PlanLoss(
        "canonical.progress.timer", "lossy", reason, seconds, written,
    ),), (SidecarCapture(
        "canonical.progress.timer", seconds, written, reason,
    ),)
