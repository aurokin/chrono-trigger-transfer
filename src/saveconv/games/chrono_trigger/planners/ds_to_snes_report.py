"""Reverse dry-run planner bundle for DS-to-SNES reporting."""

from __future__ import annotations

from typing import cast

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanAssumption,
    PlanIssue,
    PlanLoss,
    PlanMeta,
)
from saveconv.core.plans.merge import merge_plans
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.adapters.snes import (
    CHARACTER_NAMES,
    GOLD_OFFSET,
    NAME_AREA_OFFSET,
    NAME_ENTRY_SIZE,
    PARTY_OFFSET,
    SAVE_COUNT_OFFSET,
    TIME_OFFSET,
    TIME_SIZE,
    TIMER_MAX_SECONDS,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.common import (
    blocked_plan,
    exact_write_plan,
    planner_meta,
)
from saveconv.games.chrono_trigger.verified_party import (
    PARTY_EMPTY_SENTINEL,
    PARTY_NAME_TO_ID,
)

_SNES_GOLD_MAX = 0xFFFFFF
_SNES_SAVE_COUNT_MAX = 0xFF


class ReverseNamesPlanner:
    """Plan reverse dry-run writes for the SNES name block."""

    field_group = "names"

    def build_plan(
        self,
        *,
        source: object,
        source_slot: int | None,
        target: object,
        target_slot: int | None,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
    ) -> ConversionPlan:
        del target, policy
        if not isinstance(source, ChronoTriggerIr):
            raise TypeError("reverse names planner expects ChronoTriggerIr source")
        meta = planner_meta(
            source_format=source.meta["source"]["format"],
            target_format=profile.target_format,
            target_profile=profile.profile_id,
            source_slot=source_slot,
            target_slot=target_slot,
        )
        if not profile.can_write(self.field_group):
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="target profile does not allow names writes",
            )
        if source.confidence.get("canonical.names") != "confirmed":
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="source names are not confirmed for reverse SNES planning",
            )
        names = source.canonical["names"]
        character_names = names["characters"]
        if names["epoch"] is None or any(character_names[name] is None for name in CHARACTER_NAMES):
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="source names are incomplete for reverse SNES planning",
            )
        writes = [
            PatchWrite(
                space="slot",
                field=f"canonical.names.characters.{name}",
                offset=NAME_AREA_OFFSET + index * NAME_ENTRY_SIZE,
                length=NAME_ENTRY_SIZE,
                encoding="snes_text",
                planner=self.field_group,
                value_preview=cast(str, character_names[name]),
            )
            for index, name in enumerate(CHARACTER_NAMES)
        ]
        writes.append(
            PatchWrite(
                space="slot",
                field="canonical.names.epoch",
                offset=NAME_AREA_OFFSET + len(CHARACTER_NAMES) * NAME_ENTRY_SIZE,
                length=NAME_ENTRY_SIZE,
                encoding="snes_text",
                planner=self.field_group,
                value_preview=names["epoch"],
            )
        )
        return exact_write_plan(meta, field_group=self.field_group, writes=tuple(writes))


class ReverseResourcesPlanner:
    """Plan reverse dry-run writes for SNES gold/save count plus mismatch reporting."""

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
    ) -> ConversionPlan:
        del target, policy
        if not isinstance(source, ChronoTriggerIr):
            raise TypeError("reverse resources planner expects ChronoTriggerIr source")
        meta = planner_meta(
            source_format=source.meta["source"]["format"],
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
        resources = source.canonical["resources"]
        writes: list[PatchWrite] = []
        issues: list[PlanIssue] = []
        losses: list[PlanLoss] = []

        gold = resources["gold"]
        if gold is not None:
            written_gold = min(gold, _SNES_GOLD_MAX)
            writes.append(
                PatchWrite(
                    space="slot",
                    field="canonical.resources.gold",
                    offset=GOLD_OFFSET,
                    length=3,
                    encoding="u24le",
                    planner=self.field_group,
                    value_preview=written_gold,
                )
            )
            if gold != written_gold:
                losses.append(
                    PlanLoss(
                        field="canonical.resources.gold",
                        class_="lossy",
                        reason="SNES gold is 24-bit and clamps large DS values",
                        source_value=gold,
                        written_value=written_gold,
                        severity="warning",
                    )
                )

        save_count = resources["save_count"]
        if save_count is not None:
            written_save_count = min(save_count, _SNES_SAVE_COUNT_MAX)
            writes.append(
                PatchWrite(
                    space="slot",
                    field="canonical.resources.save_count",
                    offset=SAVE_COUNT_OFFSET,
                    length=1,
                    encoding="u8",
                    planner=self.field_group,
                    value_preview=written_save_count,
                )
            )
            if save_count != written_save_count:
                losses.append(
                    PlanLoss(
                        field="canonical.resources.save_count",
                        class_="lossy",
                        reason="SNES save count is one byte and clamps large DS values",
                        source_value=save_count,
                        written_value=written_save_count,
                        severity="warning",
                    )
                )

        if resources["silver_points"] is not None:
            issues.append(
                PlanIssue(
                    field_group=self.field_group,
                    field="canonical.resources.silver_points",
                    classification="blocked",
                    severity="warning",
                    message="silver points SNES mapping is not confirmed for reverse planning",
                    default_action="blocked",
                )
            )
        if resources["cat_food"] is not None:
            issues.append(
                PlanIssue(
                    field_group=self.field_group,
                    field="canonical.resources.cat_food",
                    classification="lossy",
                    severity="warning",
                    message="cat food is DS-only and will be dropped by reverse SNES output",
                    default_action="sidecar_when_available",
                    sidecar_key="resources.cat_food",
                )
            )
            losses.append(
                PlanLoss(
                    field="canonical.resources.cat_food",
                    class_="lossy",
                    reason="cat food is DS-only and has no SNES equivalent",
                    source_value=resources["cat_food"],
                    written_value=None,
                    severity="warning",
                )
            )

        if not writes and not issues and not losses:
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="source resources are absent for reverse SNES planning",
            )

        return ConversionPlan(
            meta=meta,
            owned_field_groups=((self.field_group,) if writes else ()),
            writes=tuple(writes),
            issues=tuple(issues),
            losses=tuple(losses),
        )


class ReversePartyPlanner:
    """Plan reverse dry-run writes for the SNES active party bytes."""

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
    ) -> ConversionPlan:
        del target, policy
        if not isinstance(source, ChronoTriggerIr):
            raise TypeError("reverse party planner expects ChronoTriggerIr source")
        meta = planner_meta(
            source_format=source.meta["source"]["format"],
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
        if source.confidence.get("canonical.party.active") != "confirmed":
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="source party ordering is not confirmed for reverse SNES planning",
            )
        active_party = source.canonical["party"]["active"]
        if len(active_party) > 3:
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="source party contains more than three active members",
            )
        try:
            encoded_party = tuple(PARTY_NAME_TO_ID[name] for name in active_party)
        except KeyError:
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="source party contains an unmapped roster name",
            )
        padded_party = encoded_party + (PARTY_EMPTY_SENTINEL,) * (3 - len(encoded_party))
        writes = tuple(
            PatchWrite(
                space="slot",
                field=f"canonical.party.active[{index}]",
                offset=PARTY_OFFSET + index,
                length=1,
                encoding="u8",
                planner=self.field_group,
                value_preview=value,
            )
            for index, value in enumerate(padded_party)
        )
        return exact_write_plan(meta, field_group=self.field_group, writes=writes)


class ReverseProgressPlanner:
    """Plan reverse dry-run writes for the SNES play-time field only."""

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
    ) -> ConversionPlan:
        del target, policy
        if not isinstance(source, ChronoTriggerIr):
            raise TypeError("reverse progress planner expects ChronoTriggerIr source")
        meta = planner_meta(
            source_format=source.meta["source"]["format"],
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
        if source.confidence.get("canonical.progress.timer") != "confirmed":
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="source timer is not confirmed for reverse SNES planning",
            )

        progress = source.canonical["progress"]
        timer = progress.get("timer")
        timer_seconds = timer.get("seconds") if timer is not None else None
        if not isinstance(timer_seconds, int):
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="source timer is absent for reverse SNES planning",
            )

        written_seconds = min(timer_seconds, TIMER_MAX_SECONDS)
        writes = (
            PatchWrite(
                space="slot",
                field="canonical.progress.timer",
                offset=TIME_OFFSET,
                length=TIME_SIZE,
                encoding="snes_timer",
                planner=self.field_group,
                value_preview=written_seconds,
            ),
        )
        assumptions = (
            PlanAssumption(
                field="canonical.progress.timer",
                class_="derived",
                reason=(
                    "DS timer stores whole seconds; SNES frame counter and overflow flag "
                    "are written as zero in reverse mode"
                ),
                source_value=timer,
                chosen_value=written_seconds,
            ),
        )
        losses: tuple[PlanLoss, ...] = ()
        if timer_seconds != written_seconds:
            losses = (
                PlanLoss(
                    field="canonical.progress.timer",
                    class_="lossy",
                    reason="SNES timer stores at most 99:59:59",
                    source_value=timer_seconds,
                    written_value=written_seconds,
                    severity="warning",
                ),
            )
        issues: list[PlanIssue] = []
        if progress.get("world") is not None:
            issues.append(
                PlanIssue(
                    field_group=self.field_group,
                    field="canonical.progress.world",
                    classification="blocked",
                    severity="warning",
                    message=(
                        "reverse SNES planning does not own map/world writes; keep "
                        "world/map bytes from the chosen SNES template until CT-012 "
                        "evidence is strong enough"
                    ),
                    default_action="blocked",
                )
            )
        if progress.get("position") is not None:
            issues.append(
                PlanIssue(
                    field_group=self.field_group,
                    field="canonical.progress.position",
                    classification="blocked",
                    severity="warning",
                    message=(
                        "reverse SNES planning does not own position writes; keep "
                        "spawn/location bytes from the chosen SNES template"
                    ),
                    default_action="blocked",
                )
            )
        if progress.get("story_state") is not None:
            issues.append(
                PlanIssue(
                    field_group=self.field_group,
                    field="canonical.progress.story_state",
                    classification="blocked",
                    severity="warning",
                    message=(
                        "reverse SNES planning does not own story-state writes; keep "
                        "story/event bytes from the chosen SNES template"
                    ),
                    default_action="blocked",
                    sidecar_key="progress.story_state",
                )
            )
        return ConversionPlan(
            meta=meta,
            owned_field_groups=(self.field_group,),
            writes=writes,
            assumptions=assumptions,
            losses=losses,
            issues=tuple(issues),
        )


def _reverse_boundary_plan(meta: PlanMeta) -> ConversionPlan:
    return ConversionPlan(
        meta=meta,
        issues=(
            PlanIssue(
                field_group="characters",
                field="canonical.characters",
                classification="blocked",
                severity="warning",
                message=(
                    "reverse SNES planning does not yet own character state writes; "
                    "the current reverse surface stops at names, resources, party, "
                    "and play time"
                ),
                default_action="blocked",
            ),
            PlanIssue(
                field_group="inventory",
                field="canonical.inventory.canonical_items",
                classification="blocked",
                severity="warning",
                message="reverse SNES planning does not yet own shared inventory writes",
                default_action="blocked",
            ),
            PlanIssue(
                field_group="inventory",
                field="canonical.inventory.native_items",
                classification="lossy",
                severity="warning",
                message=(
                    "DS-only inventory/content stays out of SNES output until reverse "
                    "sidecar support exists"
                ),
                default_action="sidecar_when_available",
                sidecar_key="inventory.native_items",
            ),
        ),
        warnings=(
            "reverse SNES output preserves non-owned character and inventory bytes from "
            "the chosen SNES template",
        ),
    )


def build_ds_to_snes_report_plan(
    *,
    source: ChronoTriggerIr,
    source_slot: int | None,
    profile: CapabilityProfile,
    policy: ConversionPolicy,
    target_slot: int | None = 1,
) -> ConversionPlan:
    """Build the reverse dry-run plan for the current minimal DS->SNES surface."""

    planners = (
        ReverseNamesPlanner(),
        ReverseResourcesPlanner(),
        ReversePartyPlanner(),
        ReverseProgressPlanner(),
    )
    plans = tuple(
        planner.build_plan(
            source=source,
            source_slot=source_slot,
            target=None,
            target_slot=target_slot,
            profile=profile,
            policy=policy,
        )
        for planner in planners
    )
    meta = plans[0].meta
    unsupported = (
        blocked_plan(
            meta,
            field_group="characters",
            reason="reverse dry-run does not yet own SNES character writes",
        ),
        blocked_plan(
            meta,
            field_group="inventory",
            reason="reverse dry-run does not yet own SNES inventory writes",
        ),
        ConversionPlan(
            meta=meta,
            warnings=(
                "current DS->SNES owned surface is limited to names, resources, "
                "party, and play time",
            ),
        ),
        _reverse_boundary_plan(meta),
    )
    return merge_plans(meta, *plans, *unsupported)
