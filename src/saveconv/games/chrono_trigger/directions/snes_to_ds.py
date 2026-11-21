"""SNES-to-DS orchestration for Chrono Trigger."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Literal, cast

from saveconv.core.byte_diff import build_changed_ranges
from saveconv.core.errors import SaveconvError
from saveconv.core.plans.conversion_plan import ConversionPlan, SidecarCapture
from saveconv.core.plans.report import (
    ConversionReport,
    TargetTemplateCompatibilityBand,
    TemplateBandValidationPayload,
    build_conversion_report,
)
from saveconv.core.plans.resolve import resolve_conversion_plan
from saveconv.core.policies.capability_profiles import CapabilityProfile, default_profiles
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.core.sidecars.document import SidecarStory, UnreadableSidecarStory
from saveconv.games.chrono_trigger.adapters.ds import DsSaveAdapter, DsSaveFile
from saveconv.games.chrono_trigger.adapters.ds_dsv import (
    DsDsvAdapter,
    DsDsvFile,
    classify_dsv_candidate,
)
from saveconv.games.chrono_trigger.adapters.snes import SnesSaveAdapter, SnesSaveFile, is_empty_slot
from saveconv.games.chrono_trigger.adapters.snes import extract_slots as extract_snes_slots
from saveconv.games.chrono_trigger.adapters.snes import (
    validate_slot_index as validate_snes_slot_index,
)
from saveconv.games.chrono_trigger.ds_runtime_crosswalk import (
    build_ds_runtime_crosswalk_report_from_bytes,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners import ds_completion, ds_history
from saveconv.games.chrono_trigger.planners.campaign_story import (
    CAMPAIGN_GROUP,
    apply_campaign_story,
)
from saveconv.games.chrono_trigger.planners.confiscation_stash import FLAG_EVENT
from saveconv.games.chrono_trigger.planners.displaced_gear import keep_displaced_gear
from saveconv.games.chrono_trigger.planners.ds_bag import without_template_exclusives
from saveconv.games.chrono_trigger.planners.loss_reporting import (
    inherited_history,
    inherited_items,
    named_losses,
)
from saveconv.games.chrono_trigger.planners.profiled import build_profiled_plan
from saveconv.games.chrono_trigger.planners.sidecar_restore import apply_sidecar_restoration
from saveconv.games.chrono_trigger.planners.title_unlock import apply_title_unlock
from saveconv.games.chrono_trigger.sidecar_lineage import (
    captured_new_game_plus,
    cycle_evidence,
    lineage_markers,
    slot_new_game_plus,
)
from saveconv.games.chrono_trigger.sidecar_validation import validate_sidecar_entries
from saveconv.games.chrono_trigger.snes_japanese import SnesVersion
from saveconv.games.chrono_trigger.story_report import (
    STORY_PLANNERS,
    build_story_export,
    build_story_report,
    story_stage,
)
from saveconv.games.chrono_trigger.template_compatibility import (
    ProgressionBand,
    TemplateCompatibility,
    infer_progression_band,
    score_template_compatibility,
)
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter

OutputWrapperMode = Literal["match_input", "raw", "dsv"]
InputWrapperHint = Literal["ds-raw", "ds-dsv"] | None
_TARGET_OUTPUT_BAND_IDS = frozenset(
    {"early_present", "late_open_hub", "final_approach", "present_secondary", "unknown"}
)


class SnesToDsDirectionError(SaveconvError):
    """Raised when SNES-to-DS orchestration fails before or during patching."""


@dataclass(frozen=True, slots=True)
class SnesToDsDirectionSpec:
    """Metadata for the shipping SNES-to-DS direction."""

    direction_id: str = "chrono_trigger.snes_to_ds"
    source_format: str = "snes-raw"
    target_format: str = "ds-raw"
    default_target_profile: str = "chrono_trigger.ds.campaign"


@dataclass(frozen=True, slots=True)
class LoadedDsTemplate:
    """Normalized DS template state for planning and writing."""

    raw_bytes: bytes
    input_format: Literal["ds-raw", "ds-dsv"]
    raw_save: DsSaveFile
    target_ir: ChronoTriggerIr
    previous_wrapper: DsDsvFile | None = None


@dataclass(frozen=True, slots=True)
class SnesToDsExecution:
    """Result of one SNES-to-DS orchestration run."""

    plan: ConversionPlan
    report: ConversionReport
    output_bytes: bytes | None
    output_format: Literal["ds-raw", "ds-dsv"]
    # Lineage markers of the written target slot; empty on dry runs.
    export_lineage: dict[str, int] = field(default_factory=dict[str, int])
    # Story ancestor/origin records for the next sidecar; ``None`` on dry runs.
    export_story: SidecarStory | None = None


def get_default_target_profile() -> CapabilityProfile:
    """Return the shipping default profile for SNES-to-DS conversion."""

    return get_target_profile()


def available_target_profiles() -> tuple[CapabilityProfile, ...]:
    """Return built-in target profiles compatible with SNES-to-DS conversion."""

    spec = SnesToDsDirectionSpec()
    return tuple(
        profile
        for profile in default_profiles()
        if profile.game == "chrono-trigger" and profile.target_format == spec.target_format
    )


def get_target_profile(
    profile_id: str | None = None,
    *,
    default_profile_id: str | None = None,
) -> CapabilityProfile:
    """Return one compatible target profile by id, or one caller-selected default."""

    selected_profile_id = (
        (
            SnesToDsDirectionSpec().default_target_profile
            if default_profile_id is None
            else default_profile_id
        )
        if profile_id is None
        else profile_id
    )
    for profile in available_target_profiles():
        if profile.profile_id == selected_profile_id:
            return profile
    if profile_id is None:
        raise SnesToDsDirectionError(f"unknown default target profile: {selected_profile_id}")
    raise SnesToDsDirectionError(f"unknown target profile: {selected_profile_id}")


def _load_source_ir(
    adapter: SnesSaveAdapter,
    source_bytes: bytes,
    source_slot: int,
) -> ChronoTriggerIr:
    validate_snes_slot_index(source_slot)
    save_file: SnesSaveFile = adapter.parse(source_bytes)
    if is_empty_slot(save_file.slots[source_slot].data):
        raise SnesToDsDirectionError(
            f"selected SNES source slot {source_slot + 1} is empty/unused; "
            "choose a populated slot, or create a save in that slot in the game first"
        )
    if (
        save_file.checksum_status.expected[source_slot]
        != save_file.checksum_status.actual[source_slot]
    ):
        raise SnesToDsDirectionError("selected SNES source slot checksum is invalid")
    return adapter.extract_ir(save_file, source_slot)


def _load_ds_template(
    ds_adapter: DsSaveAdapter,
    dsv_adapter: DsDsvAdapter,
    target_bytes: bytes,
    target_slot: int,
    *,
    input_wrapper_hint: InputWrapperHint = None,
) -> LoadedDsTemplate:
    candidate_kind = classify_dsv_candidate(target_bytes)
    if candidate_kind == "valid_dsv":
        try:
            previous_wrapper = dsv_adapter.parse(target_bytes)
        except SaveconvError as exc:  # pragma: no cover - classifier already parsed successfully
            raise SnesToDsDirectionError("malformed DeSmuME .dsv template") from exc
        raw_bytes = previous_wrapper.raw_bytes
        input_format = "ds-dsv"
        raw_save = ds_adapter.parse(raw_bytes)
    else:
        if input_wrapper_hint == "ds-dsv":
            raise SnesToDsDirectionError("malformed DeSmuME .dsv template")
        if candidate_kind == "ambiguous_dsv_candidate" and input_wrapper_hint is None:
            raise SnesToDsDirectionError(
                "ambiguous DS template: rerun with --template-raw or --template-dsv"
            )
        previous_wrapper = None
        raw_bytes = target_bytes
        input_format = "ds-raw"
        raw_save = ds_adapter.parse(raw_bytes)
    DsSlotWriter().validate_template(raw_bytes, target_slot=target_slot)
    target_ir = ds_adapter.extract_ir(raw_save, target_slot)
    return LoadedDsTemplate(
        raw_bytes=raw_bytes,
        input_format=input_format,
        raw_save=raw_save,
        target_ir=target_ir,
        previous_wrapper=previous_wrapper,
    )


def _resolve_output_format(
    template: LoadedDsTemplate,
    output_wrapper: OutputWrapperMode,
) -> Literal["ds-raw", "ds-dsv"]:
    if output_wrapper == "raw":
        return "ds-raw"
    if output_wrapper == "dsv":
        return "ds-dsv"
    return template.input_format


def _build_byte_diff_summary(
    before_bytes: bytes,
    after_bytes: bytes,
    *,
    comparison_space: Literal["raw", "wrapped", "artifact"],
    input_format: Literal["ds-raw", "ds-dsv"],
    output_format: Literal["ds-raw", "ds-dsv"],
) -> dict[str, object]:
    ranges = build_changed_ranges(before_bytes, after_bytes)
    return {
        "comparison_space": comparison_space,
        "input_format": input_format,
        "output_format": output_format,
        "before_size": len(before_bytes),
        "after_size": len(after_bytes),
        "changed_byte_count": sum(item["end"] - item["start"] for item in ranges),
        "changed_ranges": list(ranges),
    }


def _target_progression_band_payload(band: ProgressionBand) -> TargetTemplateCompatibilityBand:
    if band.band_id in _TARGET_OUTPUT_BAND_IDS:
        return cast(TargetTemplateCompatibilityBand, band.to_dict())
    position = (
        None
        if band.position is None
        else {
            "x": band.position["x"],
            "y": band.position["y"],
        }
    )
    payload: dict[str, object] = {
        "band_id": "unknown",
        "label": "Unknown",
        "confidence": "unknown",
        "map_id": band.map_id,
        "position": position,
        "reasons": [
            *band.reasons,
            "band is not supported as a DS target/output progression band",
        ],
    }
    return cast(TargetTemplateCompatibilityBand, payload)


def _with_return_trip(
    plan: ConversionPlan,
    source_ir: ChronoTriggerIr,
    target_ir: ChronoTriggerIr,
    template_slot: bytes | None,
    profile: CapabilityProfile,
    sidecar_entries: tuple[SidecarCapture, ...],
    sidecar_story: SidecarStory | UnreadableSidecarStory | None,
    new_cycle: bool,
    source_new_game_plus: bool,
) -> ConversionPlan:
    """Restore scalars before history so Arena timestamps use the final output clock.

    Move displaced DS-only gear last, after captured loadouts have returned. ``new_cycle``
    says the source began New Game+ after the export (``sidecar_restore``). A New Game+
    source then adds the completed game's Extras over whatever was restored.
    """

    bound_return = bool(sidecar_entries) or isinstance(sidecar_story, SidecarStory)
    if bound_return:
        plan = replace(plan, writes=without_template_exclusives(
            plan.writes, template_slot if "campaign_story" in plan.owned_field_groups else None
        ))
    history = tuple(entry for entry in sidecar_entries if ds_history.is_history(entry))
    restore_history = bool(history) and profile.can_write(ds_history.HISTORY_GROUP)
    completed = source_new_game_plus and profile.can_write(ds_history.HISTORY_GROUP)
    if restore_history:
        if template_slot is None:
            raise SnesToDsDirectionError(
                "DS history restoration requires native template slot bytes"
            )
        sidecar_entries = tuple(e for e in sidecar_entries if not ds_history.is_history(e))
    if sidecar_entries:
        plan = apply_sidecar_restoration(
            plan, source=source_ir, entries=sidecar_entries,
            key_template=template_slot,
            exported_stash_flags=_exported_stash_flags(sidecar_story),
            new_cycle=new_cycle,
        )
    if restore_history:
        plan = ds_history.merge(
            plan, cast(bytes, template_slot), history, captured_new_game_plus(sidecar_story),
            new_cycle=new_cycle,
        )
    if completed and template_slot is not None:
        clears = ds_completion.proven_clears(history, captured_new_game_plus(sidecar_story))
        plan = ds_completion.apply_completion(plan, template_slot, clears)
    if not bound_return:
        plan = inherited_items(keep_displaced_gear(plan, target_ir), target_ir)
        if template_slot is not None:
            plan = inherited_history(plan, template_slot)
    return named_losses(plan)


def _exported_stash_flags(story: SidecarStory | UnreadableSidecarStory | None) -> int | None:
    """Event 0x0BA (Blackbird stash state) of the bound sidecar's source record, if any."""

    if not isinstance(story, SidecarStory):
        return None
    events = story.origin.get("events", b"")
    return events[FLAG_EVENT] if len(events) > FLAG_EVENT else None


def _template_fit(
    plan: ConversionPlan, source_ir: ChronoTriggerIr, template: LoadedDsTemplate
) -> TemplateCompatibility | None:
    """The template's story fit, unless the campaign wrote the source's story over it."""

    if CAMPAIGN_GROUP in plan.owned_field_groups:
        return None
    return score_template_compatibility(source=source_ir, target=template.target_ir)


def _build_template_band_validation(
    *,
    source: ChronoTriggerIr,
    selected_template_band: ProgressionBand,
    output: ChronoTriggerIr,
) -> TemplateBandValidationPayload:
    """Compare inferred progression bands; this does not test emulator playability."""

    output_band = infer_progression_band(output)
    source_output_compatibility = score_template_compatibility(
        source=source,
        target=output,
    )
    reasons: list[str] = []
    if selected_template_band.band_id == "unknown":
        classification: Literal["matches_template", "shifted", "unknown"] = "unknown"
        reasons.append(
            "selected template progression band is unknown, so agreement with the output "
            "band cannot be confirmed"
        )
    elif output_band.band_id == "unknown":
        classification = "unknown"
        reasons.append("output progression band is unknown after write")
    elif output_band.band_id == selected_template_band.band_id:
        classification = "matches_template"
        reasons.append("output progression band remains aligned with the selected template band")
    else:
        classification = "shifted"
        reasons.append("output progression band no longer matches the selected template band")
    if source_output_compatibility.classification != "compatible":
        reasons.append(
            "post-write source/output compatibility remains "
            f"{source_output_compatibility.classification}"
        )
    return {
        "classification": classification,
        "source_output_classification": source_output_compatibility.classification,
        "selected_template_band": _target_progression_band_payload(selected_template_band),
        "output_band": _target_progression_band_payload(output_band),
        "reasons": reasons,
    }


class SnesToDsDirection:
    """Build and execute the shipping SNES-to-DS conversion path."""

    direction_id = SnesToDsDirectionSpec.direction_id
    source_format = SnesToDsDirectionSpec.source_format
    target_format = SnesToDsDirectionSpec.target_format
    default_target_profile = SnesToDsDirectionSpec.default_target_profile

    def __init__(
        self,
        *,
        snes_version: SnesVersion = "usa",
        ds_version: Literal["usa", "europe", "japan"] = "usa",
    ) -> None:
        self._ds_version = ds_version
        self._snes_adapter = SnesSaveAdapter(version=snes_version)
        self._ds_adapter = DsSaveAdapter()
        self._dsv_adapter = DsDsvAdapter()
        self._writer = DsSlotWriter()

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
        sidecar_story: SidecarStory | UnreadableSidecarStory | None = None,
        sidecar_lineage: Mapping[str, int] | None = None,
    ) -> ConversionPlan:
        """Build a field-planner-driven plan from parsed source and target IR."""

        if not isinstance(source, ChronoTriggerIr):
            raise TypeError("SNES-to-DS direction expects ChronoTriggerIr source")
        if not isinstance(target, ChronoTriggerIr):
            raise TypeError("SNES-to-DS direction expects ChronoTriggerIr target")
        if self._ds_version == "japan":
            target = replace(
                target, meta={**target.meta, "source": {**target.meta["source"], "region": "Japan"}}
            )
        validate_sidecar_entries(sidecar_entries, "ds-raw")
        plan = build_profiled_plan(
            source=source,
            source_slot=source_slot,
            target=target,
            target_slot=target_slot,
            profile=profile,
            policy=policy,
        )

        source_new_game_plus = source_slot_bytes is not None and slot_new_game_plus(
            source_slot_bytes, "snes-raw"
        )
        # The file's recorded markers show a later cycle when it was written in New Game+.
        new_cycle = cycle_evidence(
            sidecar_story, source_new_game_plus, sidecar_lineage, lineage_markers(source),
            source_format="snes-raw",
        ).started_since_export
        if profile.can_write(CAMPAIGN_GROUP):
            if source_slot_bytes is None or template_slot_bytes is None:
                raise SnesToDsDirectionError(
                    "campaign planning requires native source and template slot bytes; "
                    "use build_plan_from_bytes or supply both slot buffers"
                )
            plan = apply_campaign_story(
                plan,
                source_slot=source_slot_bytes,
                source_format="snes-raw",
                source_ir=source,
                template_slot=template_slot_bytes,
                template_format="ds-raw",
                target=target,
                profile=profile,
                ds_cycle_marker=ds_history.captured_marker(sidecar_entries),
                ds_new_cycle=new_cycle
                or (source_new_game_plus and captured_new_game_plus(sidecar_story) is False),
            )
        return _with_return_trip(
            plan, source, target, template_slot_bytes, profile, sidecar_entries, sidecar_story,
            new_cycle, source_new_game_plus,
        )

    def build_plan_from_bytes(
        self,
        *,
        source_bytes: bytes,
        source_slot: int,
        target_bytes: bytes,
        target_slot: int,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
        input_wrapper_hint: InputWrapperHint = None,
        sidecar_entries: tuple[SidecarCapture, ...] = (),
        sidecar_story: SidecarStory | UnreadableSidecarStory | None = None,
        sidecar_lineage: Mapping[str, int] | None = None,
    ) -> ConversionPlan:
        """Parse source/template bytes and return the unresolved conversion plan."""

        source_ir = _load_source_ir(self._snes_adapter, source_bytes, source_slot)
        template = _load_ds_template(
            self._ds_adapter,
            self._dsv_adapter,
            target_bytes,
            target_slot,
            input_wrapper_hint=input_wrapper_hint,
        )
        return self.build_plan(
            source=source_ir,
            source_slot=source_slot,
            target=template.target_ir,
            target_slot=target_slot,
            profile=profile,
            policy=policy,
            source_slot_bytes=extract_snes_slots(source_bytes)[source_slot].data,
            template_slot_bytes=template.raw_save.slots[target_slot].data,
            sidecar_entries=sidecar_entries,
            sidecar_story=sidecar_story,
            sidecar_lineage=sidecar_lineage,
        )

    def source_lineage(self, source_bytes: bytes, source_slot: int) -> dict[str, int]:
        """Return lineage markers of the SNES source slot for sidecar binding."""

        return lineage_markers(_load_source_ir(self._snes_adapter, source_bytes, source_slot))

    def source_new_game_plus(self, source_bytes: bytes, source_slot: int) -> bool:
        """Whether the SNES source slot is in a New Game+ cycle, for sidecar binding."""

        return slot_new_game_plus(extract_snes_slots(source_bytes)[source_slot].data, "snes-raw")


    def execute_conversion(
        self,
        *,
        source_bytes: bytes,
        source_slot: int,
        target_bytes: bytes,
        target_slot: int,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
        output_wrapper: OutputWrapperMode = "match_input",
        dry_run: bool = False,
        unlock_new_game_plus: bool = False,
        input_wrapper_hint: InputWrapperHint = None,
        sidecar_entries: tuple[SidecarCapture, ...] = (),
        sidecar_story: SidecarStory | UnreadableSidecarStory | None = None,
        sidecar_lineage: Mapping[str, int] | None = None,
    ) -> SnesToDsExecution:
        """Run SNES-to-DS planning, resolution, and optional patch execution.

        ``sidecar_entries`` must come from a sidecar already bound to this
        return trip; each entry is restored only into an existing planned write.
        ``sidecar_story`` from the same sidecar feeds the ``story`` report section and the
        New Game+ cycle checks; campaign profiles carry the source's story without an ancestor.
        """

        source_ir = _load_source_ir(self._snes_adapter, source_bytes, source_slot)
        template = _load_ds_template(
            self._ds_adapter,
            self._dsv_adapter,
            target_bytes,
            target_slot,
            input_wrapper_hint=input_wrapper_hint,
        )
        source_slot_bytes = extract_snes_slots(source_bytes)[source_slot].data
        template_slot_bytes = template.raw_save.slots[target_slot].data
        plan = self.build_plan(
            source=source_ir,
            source_slot=source_slot,
            target=template.target_ir,
            target_slot=target_slot,
            profile=profile,
            policy=policy,
            source_slot_bytes=source_slot_bytes,
            template_slot_bytes=template_slot_bytes,
            sidecar_entries=sidecar_entries,
            sidecar_story=sidecar_story,
            sidecar_lineage=sidecar_lineage,
        )
        plan = apply_title_unlock(
            plan, source=source_bytes, source_slot=source_slot_bytes,
            target=template.raw_bytes,
            source_format="snes-raw", enabled=unlock_new_game_plus,
        )
        resolved = resolve_conversion_plan(
            plan,
            policy=policy,


        )
        story = build_story_report(
            source_slot=source_slot_bytes,
            source_format="snes-raw",
            template_slot=template_slot_bytes,
            template_format="ds-raw",
            baseline=sidecar_story,
            stage=story_stage(profile),
            writes=tuple(write for write in resolved.writes if write.planner in STORY_PLANNERS),
        )
        template_compatibility = _template_fit(resolved, source_ir, template)
        output_format = _resolve_output_format(template, output_wrapper)
        report_meta = replace(resolved.meta, target_format=output_format)
        if dry_run:
            return SnesToDsExecution(
                plan=resolved,
                report=build_conversion_report(
                    resolved,
                    meta=report_meta,
                    template_compatibility=template_compatibility,
                    story=story,
                ),
                output_bytes=None,
                output_format=output_format,
            )
        output_raw = self._writer.apply_plan(template.raw_bytes, resolved)
        if output_format == "ds-dsv":
            if template.input_format == "ds-dsv" and output_raw == template.raw_bytes:
                output_bytes = target_bytes
            else:
                output_bytes = self._dsv_adapter.wrap(
                    output_raw,
                    previous=template.previous_wrapper,
                )
            comparison_before = target_bytes
            comparison_after = output_bytes
            comparison_space: Literal["raw", "wrapped", "artifact"] = (
                "wrapped" if template.input_format == "ds-dsv" else "artifact"
            )
        else:
            output_bytes = output_raw
            if template.input_format == "ds-dsv":
                comparison_before = target_bytes
                comparison_after = output_raw
                comparison_space = "artifact"
            else:
                comparison_before = template.raw_bytes
                comparison_after = output_raw
                comparison_space = "raw"
        output_save = self._ds_adapter.parse(output_raw)
        output_ir = self._ds_adapter.extract_ir(output_save, target_slot)
        template_band_validation = (
            None
            if template_compatibility is None
            else _build_template_band_validation(
                source=source_ir,
                selected_template_band=template_compatibility.target_band,
                output=output_ir,
            )
        )
        runtime_crosswalk_validation = build_ds_runtime_crosswalk_report_from_bytes(
            output_raw,
            slot_index=target_slot,
            save_path="generated-output",
        )
        report = build_conversion_report(
            resolved,
            meta=report_meta,
            byte_diff_summary=_build_byte_diff_summary(
                comparison_before,
                comparison_after,
                comparison_space=comparison_space,
                input_format=template.input_format,
                output_format=output_format,
            ),
            template_compatibility=template_compatibility,
            template_band_validation=template_band_validation,
            runtime_crosswalk_validation=runtime_crosswalk_validation,
            story=story,
        )
        return SnesToDsExecution(
            plan=resolved,
            report=report,
            output_bytes=output_bytes,
            output_format=output_format,
            export_lineage=lineage_markers(output_ir),
            export_story=build_story_export(
                source_slot=source_slot_bytes,
                source_format="snes-raw",
                output_slot=output_save.slots[target_slot].data,
                output_format="ds-raw",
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
        """Run the protocol-level SNES-to-DS execution path on raw target bytes."""

        if source_slot is None or target_slot is None:
            raise SnesToDsDirectionError(
                "SNES-to-DS execution requires explicit source and target slots"
            )
        execution = self.execute_conversion(
            source_bytes=source_bytes,
            source_slot=source_slot,
            target_bytes=target_bytes,
            target_slot=target_slot,
            profile=profile,
            policy=policy,
            output_wrapper="raw",
            input_wrapper_hint="ds-raw",
        )
        assert execution.output_bytes is not None
        return execution.output_bytes, execution.report
