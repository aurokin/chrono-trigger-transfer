"""DS-to-SNES reverse planning, reporting, and minimal write orchestration."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from saveconv.core.byte_diff import build_changed_ranges
from saveconv.core.errors import PlanResolutionError, SaveconvError
from saveconv.core.plans.conversion_plan import (
    AppliedDecision,
    BlockedFieldGroup,
    ConversionPlan,
    PlanIssue,
    SidecarCapture,
)
from saveconv.core.plans.report import ConversionReport, build_conversion_report
from saveconv.core.plans.resolve import resolve_conversion_plan
from saveconv.core.policies.capability_profiles import CapabilityProfile, default_profiles
from saveconv.core.policies.decisions import DecisionOverride
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.core.sidecars.document import SidecarStory, UnreadableSidecarStory
from saveconv.games.chrono_trigger.adapters.ds import (
    DsSaveAdapter,
    DsSaveFile,
    validate_slot_record,
)
from saveconv.games.chrono_trigger.adapters.ds import extract_slots as extract_ds_slots
from saveconv.games.chrono_trigger.adapters.ds import (
    validate_slot_index as validate_ds_slot_index,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    SnesSaveAdapter,
    decode_slot_names,
    names_have_unknown_bytes,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    validate_slot_index as validate_snes_slot_index,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners import ds_history
from saveconv.games.chrono_trigger.planners.campaign_story import (
    CAMPAIGN_GROUP,
    apply_campaign_story,
)
from saveconv.games.chrono_trigger.planners.ds_to_snes import (
    build_ds_to_snes_plan,
)
from saveconv.games.chrono_trigger.planners.sidecar_restore import apply_sidecar_restoration
from saveconv.games.chrono_trigger.planners.title_unlock import apply_title_unlock
from saveconv.games.chrono_trigger.sidecar_lineage import lineage_markers
from saveconv.games.chrono_trigger.sidecar_validation import validate_sidecar_entries
from saveconv.games.chrono_trigger.snes_japanese import SnesVersion
from saveconv.games.chrono_trigger.story_report import (
    STORY_PLANNERS,
    build_story_export,
    build_story_report,
    story_stage,
)
from saveconv.games.chrono_trigger.writers.snes_slot_writer import SnesSlotWriter


@dataclass(frozen=True, slots=True)
class DsToSnesDirectionSpec:
    """Metadata for the reverse DS-to-SNES direction."""

    direction_id: str = "chrono_trigger.ds_to_snes"
    source_format: str = "ds-raw"
    target_format: str = "snes-raw"
    default_target_profile: str = "chrono_trigger.snes.report_v1"


class DsToSnesDirectionError(SaveconvError):
    """Raised when DS-to-SNES planning or writing fails."""


@dataclass(frozen=True, slots=True)
class DsToSnesExecution:
    """Result of one DS-to-SNES reverse execution or dry-run."""

    plan: ConversionPlan
    report: ConversionReport
    output_bytes: bytes | None = None
    # Lineage markers of the written target slot; empty on dry runs.
    export_lineage: dict[str, int] = field(default_factory=dict[str, int])
    # Story ancestor/origin records for the next sidecar; ``None`` on dry runs.
    export_story: SidecarStory | None = None


def get_default_target_profile() -> CapabilityProfile:
    """Return the default reverse dry-run SNES profile."""

    return get_target_profile()


def available_target_profiles() -> tuple[CapabilityProfile, ...]:
    """Return built-in SNES target profiles for DS-to-SNES work."""

    spec = DsToSnesDirectionSpec()
    return tuple(
        profile
        for profile in default_profiles()
        if profile.game == "chrono-trigger" and profile.target_format == spec.target_format
    )


def get_target_profile(profile_id: str | None = None) -> CapabilityProfile:
    """Return one reverse-report SNES target profile by id."""

    selected_profile_id = (
        DsToSnesDirectionSpec().default_target_profile if profile_id is None else profile_id
    )
    for profile in available_target_profiles():
        if profile.profile_id == selected_profile_id:
            return profile
    if profile_id is None:
        raise DsToSnesDirectionError(f"unknown default target profile: {selected_profile_id}")
    raise DsToSnesDirectionError(f"unknown target profile: {selected_profile_id}")


def get_write_target_profile(profile_id: str | None = None) -> CapabilityProfile:
    """Return one reverse-write SNES target profile by id."""

    selected_profile_id = "chrono_trigger.snes.campaign" if profile_id is None else profile_id
    for profile in available_target_profiles():
        if profile.profile_id == selected_profile_id:
            return profile
    if profile_id is None:
        raise DsToSnesDirectionError(f"unknown default target profile: {selected_profile_id}")
    raise DsToSnesDirectionError(f"unknown target profile: {selected_profile_id}")


def _load_source_ir(
    adapter: DsSaveAdapter,
    source_bytes: bytes,
    source_slot: int,
) -> ChronoTriggerIr:
    validate_ds_slot_index(source_slot)
    save_file: DsSaveFile = adapter.parse(source_bytes)
    validate_slot_record(
        save_file.slots[source_slot].data, role="source", slot_index=source_slot
    )
    if (
        save_file.checksum_status.expected[source_slot]
        != save_file.checksum_status.actual[source_slot]
    ):
        raise DsToSnesDirectionError("selected DS source slot checksum is invalid")
    return adapter.extract_ir(save_file, source_slot)


def _build_byte_diff_summary(before_bytes: bytes, after_bytes: bytes) -> dict[str, object]:
    ranges = build_changed_ranges(before_bytes, after_bytes)
    return {
        "comparison_space": "raw",
        "input_format": "snes-raw",
        "output_format": "snes-raw",
        "before_size": len(before_bytes),
        "after_size": len(after_bytes),
        "changed_byte_count": sum(item["end"] - item["start"] for item in ranges),
        "changed_ranges": list(ranges),
    }


def _guard_destination_names(
    plan: ConversionPlan, slot: bytes, version: SnesVersion
) -> ConversionPlan:
    """A wrong codec can write valid bytes that render as unrelated glyphs in game."""

    if not names_have_unknown_bytes(decode_slot_names(slot, version=version)):
        return plan
    alternate: SnesVersion = "japan" if version == "usa" else "usa"
    if names_have_unknown_bytes(decode_slot_names(slot, version=alternate)):
        action = "Check --snes-version usa or --snes-version japan and save again in the game."
    else:
        action = f"Choose --snes-version {alternate} for this destination and try again."
    reason = (
        f"The destination names cannot be read as SNES version {version}. "
        f"{action} Converting with the wrong version can garble names in the game."
    )
    return replace(
        plan,
        blocked_field_groups=(*plan.blocked_field_groups, BlockedFieldGroup("names", reason)),
        issues=(*plan.issues, PlanIssue(
            field_group="names", field="canonical.names", classification="blocked",
            severity="error", message=reason, default_action="blocked",
        )),
    )


class DsToSnesDirection:
    """Build reverse plans, reports, and the minimal SNES write surface."""

    direction_id = DsToSnesDirectionSpec.direction_id
    source_format = DsToSnesDirectionSpec.source_format
    target_format = DsToSnesDirectionSpec.target_format
    default_target_profile = DsToSnesDirectionSpec.default_target_profile

    def __init__(self, *, snes_version: SnesVersion = "usa") -> None:
        self._ds_adapter = DsSaveAdapter()
        self._snes_adapter = SnesSaveAdapter(version=snes_version)
        self._writer = SnesSlotWriter()

    def build_plan(
        self,
        *,
        source: object,
        source_slot: int | None,
        target: object,
        target_slot: int | None,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
        source_slot_bytes: bytes | None = None,
        template_slot_bytes: bytes | None = None,
        sidecar_entries: tuple[SidecarCapture, ...] = (),
    ) -> ConversionPlan:
        """Build the reverse plan from parsed DS source IR."""

        if not isinstance(source, ChronoTriggerIr):
            raise TypeError("DS-to-SNES direction expects ChronoTriggerIr source")
        validate_sidecar_entries(sidecar_entries, "snes-raw")
        plan = build_ds_to_snes_plan(
            source=source,
            source_slot=source_slot,
            target=target,
            target_slot=target_slot,
            profile=profile,
            policy=policy,
        )

        if profile.can_write(CAMPAIGN_GROUP):
            if (source_slot_bytes is None or template_slot_bytes is None
                    or not isinstance(target, ChronoTriggerIr)):
                raise DsToSnesDirectionError(
                    "campaign planning requires native source and template slot bytes; "
                    "use build_plan_from_bytes with target_bytes or supply both slot buffers"
                )
            plan = apply_campaign_story(
                plan, source_slot=source_slot_bytes, source_format="ds-raw", source_ir=source,
                template_slot=template_slot_bytes, template_format="snes-raw", target=target,
                profile=profile,
            )
        if sidecar_entries:
            plan = apply_sidecar_restoration(plan, source=source, entries=sidecar_entries)
        if template_slot_bytes is not None:
            plan = _guard_destination_names(plan, template_slot_bytes, self._snes_adapter.version)
        if source_slot_bytes is not None:
            plan = replace(
                plan, sidecar_captures=plan.sidecar_captures + ds_history.capture(source_slot_bytes)
            )
        return plan

    def _load_template(
        self, target_bytes: bytes, target_slot: int
    ) -> tuple[ChronoTriggerIr, bytes]:
        self._writer.validate_template(target_bytes, target_slot=target_slot)
        target_file = self._snes_adapter.parse(target_bytes)
        slot = target_file.slots[target_slot].data
        return self._snes_adapter.extract_ir(target_file, target_slot), slot

    def build_plan_from_bytes(
        self,
        *,
        source_bytes: bytes,
        source_slot: int,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
        target_bytes: bytes | None = None,
        target_slot: int = 1,
        sidecar_entries: tuple[SidecarCapture, ...] = (),
    ) -> ConversionPlan:
        """Parse DS bytes and return the unresolved reverse plan."""

        source_ir = _load_source_ir(self._ds_adapter, source_bytes, source_slot)
        if target_bytes is None:
            target_ir, template_slot_bytes = None, None
        else:
            target_ir, template_slot_bytes = self._load_template(target_bytes, target_slot)
        return self.build_plan(
            source=source_ir,
            source_slot=source_slot,
            target=target_ir,
            target_slot=target_slot,
            profile=profile,
            policy=policy,
            source_slot_bytes=extract_ds_slots(source_bytes)[source_slot].data,
            template_slot_bytes=template_slot_bytes,
            sidecar_entries=sidecar_entries,
        )

    def source_lineage(self, source_bytes: bytes, source_slot: int) -> dict[str, int]:
        """Return lineage markers of the DS source slot for sidecar binding."""

        return lineage_markers(_load_source_ir(self._ds_adapter, source_bytes, source_slot))

    def build_report_from_bytes(
        self,
        *,
        source_bytes: bytes,
        source_slot: int,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
        target_bytes: bytes | None = None,
        target_slot: int = 1,
        sidecar_entries: tuple[SidecarCapture, ...] = (),
        supplied_decisions: tuple[AppliedDecision, ...] = (),
        cli_overrides: tuple[DecisionOverride, ...] = (),
    ) -> DsToSnesExecution:
        """Resolve one reverse dry-run plan and build its report."""

        plan = self.build_plan_from_bytes(
            source_bytes=source_bytes,
            source_slot=source_slot,
            profile=profile,
            policy=policy,
            target_bytes=target_bytes,
            target_slot=target_slot,
            sidecar_entries=sidecar_entries,
        )
        resolved = resolve_conversion_plan(
            plan,
            policy=policy,
            supplied_decisions=supplied_decisions,
            cli_overrides=cli_overrides,
        )
        return DsToSnesExecution(
            plan=resolved,
            report=build_conversion_report(resolved),
        )

    def execute_conversion(
        self,
        *,
        source_bytes: bytes,
        source_slot: int,
        target_bytes: bytes,
        target_slot: int,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
        supplied_decisions: tuple[AppliedDecision, ...] = (),
        cli_overrides: tuple[DecisionOverride, ...] = (),
        dry_run: bool = False,
        unlock_new_game_plus: bool = False,
        sidecar_entries: tuple[SidecarCapture, ...] = (),
        sidecar_story: SidecarStory | UnreadableSidecarStory | None = None,
    ) -> DsToSnesExecution:
        """Run DS->SNES planning, resolution, and optional patch execution.

        ``sidecar_entries`` must come from a sidecar already bound to this
        return trip; each entry is restored only into an existing planned write.
        ``sidecar_story`` from the same sidecar feeds the ``story`` report section only;
        campaign profiles carry the source's story without an ancestor.
        """

        validate_snes_slot_index(target_slot)
        source_ir = _load_source_ir(self._ds_adapter, source_bytes, source_slot)
        target_ir, template_slot_bytes = self._load_template(target_bytes, target_slot)
        source_slot_bytes = extract_ds_slots(source_bytes)[source_slot].data
        plan = self.build_plan(
            source=source_ir,
            source_slot=source_slot,
            target=target_ir,
            target_slot=target_slot,
            profile=profile,
            policy=policy,
            source_slot_bytes=source_slot_bytes,
            template_slot_bytes=template_slot_bytes,
            sidecar_entries=sidecar_entries,
        )
        plan = apply_title_unlock(
            plan, source=source_bytes, source_slot=source_slot_bytes,
            target=target_bytes,
            source_format="ds-raw", enabled=unlock_new_game_plus,
        )
        resolved = resolve_conversion_plan(
            plan,
            policy=policy,
            supplied_decisions=supplied_decisions,
            cli_overrides=cli_overrides,
        )
        story = build_story_report(
            source_slot=source_slot_bytes,
            source_format="ds-raw",
            template_slot=template_slot_bytes,
            template_format="snes-raw",
            baseline=sidecar_story,
            stage=story_stage(profile),
            writes=tuple(write for write in resolved.writes if write.planner in STORY_PLANNERS),
        )
        if dry_run:
            return DsToSnesExecution(
                plan=resolved,
                report=build_conversion_report(resolved, story=story),
            )
        if resolved.decision_requests:
            unresolved_ids = ", ".join(item.decision_id for item in resolved.decision_requests)
            raise PlanResolutionError(
                f"cannot execute unresolved conversion plan: {unresolved_ids}"
            )
        output_bytes = self._writer.apply_plan(target_bytes, resolved)
        report = build_conversion_report(
            resolved,
            byte_diff_summary=_build_byte_diff_summary(target_bytes, output_bytes),
            story=story,
        )
        output_file = self._snes_adapter.parse(output_bytes)
        output_ir = self._snes_adapter.extract_ir(output_file, target_slot)
        return DsToSnesExecution(
            plan=resolved,
            report=report,
            output_bytes=output_bytes,
            export_lineage=lineage_markers(output_ir),
            export_story=build_story_export(
                source_slot=source_slot_bytes,
                source_format="ds-raw",
                output_slot=output_file.slots[target_slot].data,
                output_format="snes-raw",
                profile_id=profile.profile_id,
            ),
        )

    def execute(
        self,
        *,
        source_bytes: bytes,
        source_slot: int | None,
        target_bytes: bytes,
        target_slot: int | None,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
    ) -> tuple[bytes, ConversionReport]:
        """Run the protocol-level DS-to-SNES execution path on raw target bytes."""

        if source_slot is None or target_slot is None:
            raise DsToSnesDirectionError(
                "DS-to-SNES execution requires explicit source and target slots"
            )
        execution = self.execute_conversion(
            source_bytes=source_bytes,
            source_slot=source_slot,
            target_bytes=target_bytes,
            target_slot=target_slot,
            profile=profile,
            policy=policy,
        )
        assert execution.output_bytes is not None
        return execution.output_bytes, execution.report
