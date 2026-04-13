"""Reverse dry-run planner bundle for DS-to-SNES reporting."""

from __future__ import annotations

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PlanLoss,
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
                value_preview=character_names[name],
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
                )
            )
        if resources["cat_food"] is not None:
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


def build_ds_to_snes_report_plan(
    *,
    source: ChronoTriggerIr,
    source_slot: int | None,
    profile: CapabilityProfile,
    policy: ConversionPolicy,
) -> ConversionPlan:
    """Build the reverse dry-run plan for the current minimal DS->SNES surface."""

    planners = (
        ReverseNamesPlanner(),
        ReverseResourcesPlanner(),
        ReversePartyPlanner(),
    )
    plans = tuple(
        planner.build_plan(
            source=source,
            source_slot=source_slot,
            target=None,
            target_slot=1,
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
        blocked_plan(
            meta,
            field_group="progress",
            reason="reverse dry-run does not yet own SNES progression writes",
        ),
        ConversionPlan(
            meta=meta,
            warnings=(
                "DS->SNES reporting is plan-only; no SNES bytes or checksums are emitted",
            ),
        ),
    )
    return merge_plans(meta, *plans, *unsupported)
