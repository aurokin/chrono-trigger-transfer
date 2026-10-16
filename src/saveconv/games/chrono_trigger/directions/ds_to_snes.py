"""DS-to-SNES reverse planning, reporting, and minimal write orchestration."""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import pairwise

from saveconv.core.errors import PlanResolutionError, SaveconvError
from saveconv.core.plans.conversion_plan import AppliedDecision, ConversionPlan, SidecarCapture
from saveconv.core.plans.report import ConversionReport, build_conversion_report
from saveconv.core.plans.resolve import resolve_conversion_plan
from saveconv.core.policies.capability_profiles import CapabilityProfile, default_profiles
from saveconv.core.policies.decisions import DecisionOverride
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.core.sidecars.document import SidecarExport, SidecarStory, UnreadableSidecarStory
from saveconv.games.chrono_trigger.adapters.ds import (
    DsSaveAdapter,
    DsSaveFile,
)
from saveconv.games.chrono_trigger.adapters.ds import extract_slots as extract_ds_slots
from saveconv.games.chrono_trigger.adapters.ds import (
    validate_slot_index as validate_ds_slot_index,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    SnesSaveAdapter,
    is_empty_slot,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    validate_slot_index as validate_snes_slot_index,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.ds_to_snes import (
    build_ds_to_snes_plan,
)
from saveconv.games.chrono_trigger.planners.medal_return import (
    annotate_report as annotate_medal_report,
)
from saveconv.games.chrono_trigger.planners.sidecar_restore import apply_sidecar_restoration
from saveconv.games.chrono_trigger.planners.story_crossing import (
    report_location_owned,
    report_save_points,
    report_stage,
)
from saveconv.games.chrono_trigger.planners.story_history import apply_story_history
from saveconv.games.chrono_trigger.planners.summit_return import annotate_report
from saveconv.games.chrono_trigger.sidecar_lineage import lineage_markers
from saveconv.games.chrono_trigger.story_report import (
    STORY_PLANNERS,
    build_story_export,
    build_story_report,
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

    selected_profile_id = "chrono_trigger.snes.default" if profile_id is None else profile_id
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
    if (
        save_file.checksum_status.expected[source_slot]
        != save_file.checksum_status.actual[source_slot]
    ):
        raise DsToSnesDirectionError("selected DS source slot checksum is invalid")
    return adapter.extract_ir(save_file, source_slot)


def build_changed_ranges(before: bytes, after: bytes) -> tuple[dict[str, int], ...]:
    """Return contiguous changed byte ranges between two byte strings."""

    changed_offsets = [
        index
        for index in range(max(len(before), len(after)))
        if (before[index] if index < len(before) else None)
        != (after[index] if index < len(after) else None)
    ]
    if not changed_offsets:
        return ()
    ranges: list[dict[str, int]] = []
    start = changed_offsets[0]
    end = start + 1
    for previous, current in pairwise(changed_offsets):
        if current == previous + 1:
            end = current + 1
            continue
        ranges.append({"start": start, "end": end})
        start = current
        end = current + 1
    ranges.append({"start": start, "end": end})
    return tuple(ranges)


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


class DsToSnesDirection:
    """Build reverse plans, reports, and the minimal SNES write surface."""

    direction_id = DsToSnesDirectionSpec.direction_id
    source_format = DsToSnesDirectionSpec.source_format
    target_format = DsToSnesDirectionSpec.target_format
    default_target_profile = DsToSnesDirectionSpec.default_target_profile

    def __init__(self) -> None:
        self._ds_adapter = DsSaveAdapter()
        self._snes_adapter = SnesSaveAdapter()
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
    ) -> ConversionPlan:
        """Build the reverse plan from parsed DS source IR."""

        if not isinstance(source, ChronoTriggerIr):
            raise TypeError("DS-to-SNES direction expects ChronoTriggerIr source")
        return build_ds_to_snes_plan(
            source=source,
            source_slot=source_slot,
            target=target,
            target_slot=target_slot,
            profile=profile,
            policy=policy,
        )

    def build_plan_from_bytes(
        self,
        *,
        source_bytes: bytes,
        source_slot: int,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
    ) -> ConversionPlan:
        """Parse DS bytes and return the unresolved reverse plan."""

        source_ir = _load_source_ir(self._ds_adapter, source_bytes, source_slot)
        return self.build_plan(
            source=source_ir,
            source_slot=source_slot,
            target=None,
            target_slot=1,
            profile=profile,
            policy=policy,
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
        supplied_decisions: tuple[AppliedDecision, ...] = (),
        cli_overrides: tuple[DecisionOverride, ...] = (),
    ) -> DsToSnesExecution:
        """Resolve one reverse dry-run plan and build its report."""

        plan = self.build_plan_from_bytes(
            source_bytes=source_bytes,
            source_slot=source_slot,
            profile=profile,
            policy=policy,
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
        sidecar_entries: tuple[SidecarCapture, ...] = (),
        sidecar_story: SidecarStory | UnreadableSidecarStory | None = None,
        sidecar_export: SidecarExport | None = None,
    ) -> DsToSnesExecution:
        """Run DS->SNES planning, resolution, and optional patch execution.

        ``sidecar_entries`` must come from a sidecar already bound to this
        return trip; each entry is restored only into an existing planned write.
        ``sidecar_story`` from the same sidecar feeds the ``story`` report section
        and, for story_history profiles only, the story-history delta planner
        (with the stage-2b and 2d crossings for story_crossing profiles).
        Separate summit and Hero Medal returns additionally require ``sidecar_export``
        from that document; its direction and both slot identities are checked by the planner.
        """

        validate_snes_slot_index(target_slot)
        source_ir = _load_source_ir(self._ds_adapter, source_bytes, source_slot)
        self._writer.validate_template(target_bytes, target_slot=target_slot)
        target_file = self._snes_adapter.parse(target_bytes)
        if is_empty_slot(target_file.slots[target_slot].data):
            raise DsToSnesDirectionError("selected SNES target template slot is empty")
        target_ir = self._snes_adapter.extract_ir(target_file, target_slot)
        source_slot_bytes = extract_ds_slots(source_bytes)[source_slot].data
        plan = self.build_plan(
            source=source_ir,
            source_slot=source_slot,
            target=target_ir,
            target_slot=target_slot,
            profile=profile,
            policy=policy,
        )
        plan = apply_story_history(
            plan,
            source_slot=source_slot_bytes,
            source_format="ds-raw",
            source_ir=source_ir,
            template_slot=target_file.slots[target_slot].data,
            template_format="snes-raw",
            target=target_ir,
            baseline=sidecar_story,
            profile=profile,
            sidecar_export=sidecar_export,
        )
        if sidecar_entries:
            plan = apply_sidecar_restoration(plan, source=source_ir, entries=sidecar_entries)
        resolved = resolve_conversion_plan(
            plan,
            policy=policy,
            supplied_decisions=supplied_decisions,
            cli_overrides=cli_overrides,
        )
        template_slot_bytes = target_file.slots[target_slot].data
        story = build_story_report(
            source_slot=source_slot_bytes,
            source_format="ds-raw",
            template_slot=template_slot_bytes,
            template_format="snes-raw",
            baseline=sidecar_story,
            stage=report_stage(
                profile,
                source_slot=source_slot_bytes,
                source_format="ds-raw",
                template_slot=template_slot_bytes,
                template_format="snes-raw",
                baseline=sidecar_story,
            ),
            writes=tuple(write for write in resolved.writes if write.planner in STORY_PLANNERS),
            save_points=report_save_points(
                profile,
                source_slot=source_slot_bytes,
                source_format="ds-raw",
                template_slot=template_slot_bytes,
                template_format="snes-raw",
            ),
            location_owned=report_location_owned(
                profile,
                source_slot=source_slot_bytes,
                source_format="ds-raw",
                baseline=sidecar_story,
            ),
        )
        story = annotate_report(story, resolved)
        story = annotate_medal_report(story, resolved)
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
