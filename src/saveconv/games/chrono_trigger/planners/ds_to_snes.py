"""Reverse planner bundle for DS-to-SNES conversion."""

from __future__ import annotations

from typing import cast

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanAssumption,
    PlanIssue,
    PlanLoss,
    PreservedTargetFeature,
    SidecarCapture,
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
    SnesAdapterError,
    encode_snes_name,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.cat_candy import apply_cat_candy_history
from saveconv.games.chrono_trigger.planners.checkpoint import apply_cathedral_checkpoint
from saveconv.games.chrono_trigger.planners.common import (
    blocked_plan,
    exact_write_plan,
    planner_meta,
)
from saveconv.games.chrono_trigger.planners.household import apply_household
from saveconv.games.chrono_trigger.planners.party_state import (
    active_party_writes,
    guard_party_reordering,
)
from saveconv.games.chrono_trigger.planners.reverse_characters import ReverseCharactersPlanner
from saveconv.games.chrono_trigger.planners.reverse_inventory import ReverseInventoryPlanner
from saveconv.games.chrono_trigger.planners.silver_points import apply_silver_points
from saveconv.games.chrono_trigger.planners.source_inventory import SourceInventoryPlanner
from saveconv.games.chrono_trigger.verified_party import PARTY_NAME_TO_ID

_SNES_GOLD_MAX = 0xFFFFFF
_SNES_SAVE_COUNT_MAX = 0xFF


class ReverseNamesPlanner:
    """Plan reverse writes for the SNES name block."""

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
        del policy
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
        japanese = _japanese_target(target)
        version = "japan" if japanese else "usa"
        names = source.canonical["names"]
        character_names = names["characters"]
        if names["epoch"] is None or any(character_names[name] is None for name in CHARACTER_NAMES):
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="source names are incomplete for reverse SNES planning",
            )
        fields = [
            (f"canonical.names.characters.{name}", cast(str, character_names[name]), index)
            for index, name in enumerate(CHARACTER_NAMES)
        ]
        fields.append(("canonical.names.epoch", names["epoch"], len(CHARACTER_NAMES)))
        writes: list[PatchWrite] = []
        losses: list[PlanLoss] = []
        issues: list[PlanIssue] = []
        preserved: list[PreservedTargetFeature] = []
        assumptions: list[PlanAssumption] = []
        captures: list[SidecarCapture] = []
        for field, original, index in fields:
            normalized = _normalize_full_width_name(original)
            try:
                encode_snes_name(normalized, version=version)
            except SnesAdapterError as exc:
                retained = _retained_name(target, index)
                action = (
                    f"keeping destination name {retained!r}; original DS name stored "
                    "in the restoration file"
                    if retained is not None
                    else "original DS name is not written"
                )
                reason = f"SNES names allow at most five supported glyphs; {exc}; {action}"
                losses.append(
                    PlanLoss(
                        field=field,
                        class_="lossy",
                        reason=reason,
                        source_value=original,
                        written_value=retained,
                    )
                )
                if retained is not None:
                    captures.append(SidecarCapture(field, original, retained, reason))
                issues.append(
                    PlanIssue(
                        field_group=self.field_group,
                        field=field,
                        classification="lossy",
                        severity="warning",
                        message=reason,
                        default_action="preserve_target",
                    )
                )
                preserved.append(
                    PreservedTargetFeature(
                        field=field,
                        class_="preserve_target",
                        reason=reason,
                    )
                )
                writes.extend(_retained_writes(field, index, retained, japanese))
                continue
            if normalized != original:
                reason = "full-width ASCII and ideographic spaces mapped to SNES-width text"
                assumptions.append(
                    PlanAssumption(
                        field=field,
                        class_="derived",
                        reason=reason,
                        source_value=original,
                        chosen_value=normalized,
                    )
                )
                captures.append(SidecarCapture(field, original, normalized, reason))
            writes.append(_name_write(field, index, normalized, japanese))
        return ConversionPlan(
            meta=meta,
            owned_field_groups=((self.field_group,) if writes else ()),
            writes=tuple(writes),
            losses=tuple(losses),
            issues=tuple(issues),
            preserved_target_features=tuple(preserved),
            assumptions=tuple(assumptions),
            sidecar_captures=tuple(captures),
        )


def _japanese_target(target: object) -> bool:
    return isinstance(target, ChronoTriggerIr) and target.meta["source"]["region"] == "Japan"


def _name_write(field: str, index: int, value: str, japanese: bool) -> PatchWrite:
    return PatchWrite(
        space="slot", field=field, offset=NAME_AREA_OFFSET + index * NAME_ENTRY_SIZE,
        length=NAME_ENTRY_SIZE, encoding="snes_jp_text" if japanese else "snes_text",
        planner="names", value_preview=value,
    )


def _retained_writes(
    field: str, index: int, retained: str | None, japanese: bool
) -> tuple[PatchWrite, ...]:
    # A JP fallback remains an owned name, so a bound original can return from Latin DS.
    if japanese and retained is not None:
        return (_name_write(field, index, retained, True),)
    return ()


def _retained_name(target: object, index: int) -> str | None:
    if not isinstance(target, ChronoTriggerIr):
        return None
    names = target.canonical["names"]
    value = (names["epoch"] if index == len(CHARACTER_NAMES)
             else cast(str | None, names["characters"][CHARACTER_NAMES[index]]))
    # Placeholder text is not a confirmed native spelling to write or bind in a sidecar.
    if _japanese_target(target) and value is not None and "<0x" in value:
        return None
    return value


def _normalize_full_width_name(text: str) -> str:
    """Narrow only the Unicode full-width ASCII range and ideographic space."""

    return "".join(
        chr(ord(char) - 0xFEE0)
        if 0xFF01 <= ord(char) <= 0xFF5E
        else " "
        if char == "\u3000"
        else char
        for char in text
    )


class ReverseResourcesPlanner:
    """Plan reverse writes for SNES gold/save count plus mismatch reporting."""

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
        captures: list[SidecarCapture] = []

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
                captures.append(
                    SidecarCapture(
                        "canonical.resources.gold",
                        gold,
                        written_gold,
                        "SNES gold is 24-bit and clamps large DS values",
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
                captures.append(
                    SidecarCapture(
                        "canonical.resources.save_count",
                        save_count,
                        written_save_count,
                        "SNES save count is one byte and clamps large DS values",
                    )
                )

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
            preserved_target_features=tuple(preserved_target_features),
            sidecar_captures=tuple(captures),
        )


class ReversePartyPlanner:
    """Plan reverse writes for the SNES active party bytes."""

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
        del policy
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
        preserved = guard_party_reordering(source, target, meta)
        if preserved is not None:
            return preserved
        writes = active_party_writes(
            target, encoded_party, offset=PARTY_OFFSET, planner=self.field_group
        )
        return exact_write_plan(meta, field_group=self.field_group, writes=writes)


class ReverseProgressPlanner:
    """Plan reverse writes for the SNES play-time field only."""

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
        captures: tuple[SidecarCapture, ...] = ()
        if timer_seconds != written_seconds:
            reason = "SNES timer stores at most 99:59:59"
            losses = (
                PlanLoss(
                    field="canonical.progress.timer",
                    class_="lossy",
                    reason=reason,
                    source_value=timer_seconds,
                    written_value=written_seconds,
                    severity="warning",
                ),
            )
            captures = (
                SidecarCapture("canonical.progress.timer", timer_seconds, written_seconds, reason),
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
            sidecar_captures=captures,
        )


def build_ds_to_snes_plan(
    *,
    source: ChronoTriggerIr,
    source_slot: int | None,
    profile: CapabilityProfile,
    policy: ConversionPolicy,
    target_slot: int | None = 1,
    target: object = None,
) -> ConversionPlan:
    """Build the reverse conversion plan for the current minimal DS->SNES surface."""

    planners = (
        ReverseNamesPlanner(),
        ReverseResourcesPlanner(),
        ReversePartyPlanner(),
        ReverseProgressPlanner(),
        ReverseCharactersPlanner(),
        (
            SourceInventoryPlanner()
            if profile.inventory_policy == "source_shared"
            else ReverseInventoryPlanner()
        ),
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
    meta = plans[0].meta
    plan = apply_cathedral_checkpoint(
        merge_plans(meta, *plans),
        source=source,
        target=target,
        profile=profile,
    )

    plan = apply_cat_candy_history(plan, source=source, target=target, profile=profile)
    plan = apply_silver_points(plan, source=source, target=target, profile=profile)
    return apply_household(plan, source=source, target=target, profile=profile)
