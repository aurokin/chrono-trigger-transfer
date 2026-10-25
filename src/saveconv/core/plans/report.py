"""Typed report model emitted by directions and CLI commands."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import asdict, dataclass, replace
from importlib.resources import files
from typing import Literal, TypedDict, cast

from saveconv.core.plans.conversion_plan import (
    AppliedDecision,
    BlockedFieldGroup,
    ConversionPlan,
    DecisionRequest,
    PatchWrite,
    PlanAssumption,
    PlanIssue,
    PlanLoss,
    PlanMeta,
    PreservedTargetFeature,
    PreserveRegion,
    SidecarCapture,
    SidecarRestoration,
)
from saveconv.core.sidecars.manifest import derive_sidecar_recommendation
from saveconv.core.types import ReportStatus

TemplateBandId = Literal[
    "early_present",
    "prehistoric_arc",
    "ocean_palace_crisis",
    "late_open_hub",
    "late_endgame_open",
    "final_approach",
    "present_secondary",
    "unknown",
]
TargetTemplateBandId = Literal[
    "early_present",
    "late_open_hub",
    "final_approach",
    "present_secondary",
    "unknown",
]
TemplateBandConfidence = Literal["strong", "moderate", "weak", "unknown"]
TemplateClassification = Literal["compatible", "risky", "incompatible", "unknown"]
TemplateBandClassification = Literal["matches_template", "shifted", "unknown"]
TemplateSelectionRole = Literal["primary", "alternate", "supporting_only"]
TemplateSupportLevel = Literal["trusted", "supporting_only"]
TemplateSelectionPolicyAction = Literal["allow", "require_override", "block"]
TemplateSpawnSafetyLevel = Literal["trusted_anchor", "conditional_anchor", "supporting_only"]
TemplatePartyMatchLevel = Literal["exact", "near", "partial", "none", "unknown"]
ContinuationStatus = Literal["trusted", "risky", "blocked", "unknown"]
ResolutionStatus = Literal["resolved", "needs_decision"]
PreservationPostureKey = Literal[
    "source_absent",
    "unresolved_mapping",
    "archive_exhausted",
    "blocked_on_new_evidence",
]


def _load_safe_spawn_profiles() -> dict[str, dict[str, object]]:
    data_path = files("saveconv.data").joinpath("safe_spawn_model.json")
    payload = cast(dict[str, object], json.loads(data_path.read_text(encoding="utf-8")))
    profiles = payload.get("profiles", {})
    if not isinstance(profiles, dict):
        return {}
    return cast(dict[str, dict[str, object]], profiles)


_SAFE_SPAWN_PROFILES = _load_safe_spawn_profiles()


class TemplateCompatibilityPosition(TypedDict):
    x: int
    y: int


class TemplateCompatibilityBand(TypedDict):
    band_id: TemplateBandId
    label: str
    confidence: TemplateBandConfidence
    map_id: int | None
    position: TemplateCompatibilityPosition | None
    reasons: list[str]


class TargetTemplateCompatibilityBand(TypedDict):
    band_id: TargetTemplateBandId
    label: str
    confidence: TemplateBandConfidence
    map_id: int | None
    position: TemplateCompatibilityPosition | None
    reasons: list[str]


class TemplateCompatibilityPayload(TypedDict):
    classification: TemplateClassification
    score: int
    source_band: TemplateCompatibilityBand
    target_band: TargetTemplateCompatibilityBand
    reasons: list[str]


class TemplateSelectionPayload(TypedDict):
    template_id: str
    fixture_id: str
    family_id: str
    spawn_profile_id: str
    path: str
    slot_number: int
    active_party: list[str]
    selection_role: TemplateSelectionRole
    support_level: TemplateSupportLevel
    rank: int
    auto_selected: bool
    selection_policy: TemplateSelectionPolicyPayload
    party_match: TemplatePartyMatchPayload
    spawn_safety: TemplateSpawnSafetyPayload
    override_used: bool


class TemplateSelectionPolicyPayload(TypedDict):
    action: TemplateSelectionPolicyAction
    override_flag: str | None
    reasons: list[str]


class TemplateSpawnSafetyPayload(TypedDict):
    profile_id: str
    level: TemplateSpawnSafetyLevel
    label: str
    band_id: TargetTemplateBandId
    reasons: list[str]


class TemplatePartyMatchPayload(TypedDict):
    classification: TemplatePartyMatchLevel
    source_party: list[str]
    candidate_party: list[str]
    reason: str | None


class TemplateBandValidationPayload(TypedDict):
    """Static comparison of the selected template and output progression bands."""

    classification: TemplateBandClassification
    source_output_classification: TemplateClassification
    selected_template_band: TargetTemplateCompatibilityBand
    output_band: TargetTemplateCompatibilityBand
    reasons: list[str]


class OutcomeSummaryPayload(TypedDict):
    transferred: list[str]
    preserved: list[str]
    blocked: list[str]
    preservation_posture: PreservationPosturePayload
    resolution_status: ResolutionStatus
    continuation_status: ContinuationStatus


class PreservationPosturePayload(TypedDict):
    source_absent: list[str]
    unresolved_mapping: list[str]
    archive_exhausted: list[str]
    blocked_on_new_evidence: list[str]


class SidecarRecommendationPayload(TypedDict):
    recommended: bool
    filename_suffix: str | None
    payload_keys: list[str]


class SidecarInputPayload(TypedDict):
    """Which sidecar file a return trip considered, and whether it was bound."""

    path: str
    origin: Literal["explicit", "discovered"]
    status: Literal["applied", "ignored"]
    reason: str | None


@dataclass(frozen=True, slots=True)
class FileProvenance:
    """Identify a complete input or output artifact, including any wrapper."""

    path: str
    sha256: str


@dataclass(frozen=True, slots=True)
class ConversionReport:
    """Structured report describing a conversion attempt.

    `outcome_summary` is the primary operator-facing summary. The other
    field-level arrays remain available as machine-readable diagnostics.
    """

    status: ReportStatus
    meta: PlanMeta
    mapped_fields: tuple[str, ...]
    issues: tuple[PlanIssue, ...] = ()
    assumptions: tuple[PlanAssumption, ...] = ()
    losses: tuple[PlanLoss, ...] = ()
    unresolved_decision_requests: tuple[DecisionRequest, ...] = ()
    applied_decisions: tuple[AppliedDecision, ...] = ()
    preserved_target_features: tuple[PreservedTargetFeature, ...] = ()
    blocked_field_groups: tuple[BlockedFieldGroup, ...] = ()
    warnings: tuple[str, ...] = ()
    preserved_regions: tuple[str, ...] = ()
    sidecar_recommendation: SidecarRecommendationPayload | None = None
    sidecar_written: bool | None = None
    sidecar_captures: tuple[SidecarCapture, ...] = ()
    sidecar_restorations: tuple[SidecarRestoration, ...] = ()
    sidecar_input: SidecarInputPayload | None = None
    sidecar_output_path: str | None = None
    byte_diff_summary: dict[str, object] | None = None
    template_compatibility: TemplateCompatibilityPayload | None = None
    template_selection: TemplateSelectionPayload | None = None
    template_band_validation: TemplateBandValidationPayload | None = None
    runtime_crosswalk_validation: dict[str, object] | None = None
    outcome_summary: OutcomeSummaryPayload | None = None
    # Report-only story-transport checks (join, delta, admission); never plan writes.
    story: Mapping[str, object] | None = None
    source_file: FileProvenance | None = None
    template_file: FileProvenance | None = None
    output_file: FileProvenance | None = None
    file_writes: tuple[PatchWrite, ...] = ()

    def to_dict(self) -> dict[str, object]:
        """Serialize to a schema-shaped dictionary."""

        outcome_summary = self.outcome_summary
        if outcome_summary is None:
            outcome_summary = _build_outcome_summary(
                mapped_fields=self.mapped_fields,
                unresolved_decision_requests=self.unresolved_decision_requests,
                preserved_target_features=self.preserved_target_features,
                blocked_field_groups=self.blocked_field_groups,
                template_compatibility=self.template_compatibility,
                template_selection=self.template_selection,
                template_band_validation=self.template_band_validation,
            )
        meta = asdict(self.meta)
        for name, provenance in (
            ("source_file", self.source_file),
            ("template_file", self.template_file),
            ("output_file", self.output_file),
        ):
            if provenance is not None:
                meta[name] = asdict(provenance)
        return {
            **(
                {"file_writes": [asdict(item) for item in self.file_writes]}
                if self.file_writes
                else {}
            ),
            "status": self.status,
            "meta": meta,
            "outcome_summary": outcome_summary,
            "mapped_fields": list(self.mapped_fields),
            "issues": [asdict(item) for item in self.issues],
            "assumptions": [item.to_dict() for item in self.assumptions],
            "losses": [item.to_dict() for item in self.losses],
            "unresolved_decision_requests": [
                asdict(item) for item in self.unresolved_decision_requests
            ],
            "applied_decisions": [asdict(item) for item in self.applied_decisions],
            "preserved_target_features": [
                item.to_dict() for item in self.preserved_target_features
            ],
            "blocked_field_groups": [asdict(item) for item in self.blocked_field_groups],
            "warnings": list(self.warnings),
            "preserved_regions": list(self.preserved_regions),
            "sidecar_recommendation": self.sidecar_recommendation,
            "sidecar_written": self.sidecar_written,
            "sidecar": {
                "captures": [asdict(item) for item in self.sidecar_captures],
                "restorations": [asdict(item) for item in self.sidecar_restorations],
                "input": self.sidecar_input,
                "output_path": self.sidecar_output_path,
            },
            "byte_diff_summary": self.byte_diff_summary,
            "template_compatibility": self.template_compatibility,
            "template_selection": self.template_selection,
            "template_band_validation": self.template_band_validation,
            "runtime_crosswalk_validation": self.runtime_crosswalk_validation,
            "story": None if self.story is None else dict(self.story),
        }


def with_input_warnings(report: ConversionReport, warnings: tuple[str, ...]) -> ConversionReport:
    """Attach input diagnostics without changing a plan's writes or failure status."""

    if not warnings:
        return report
    return replace(
        report,
        warnings=tuple(dict.fromkeys((*report.warnings, *warnings))),
        status="warning" if report.status == "ok" else report.status,
    )


def _format_preserve_region(region: PreserveRegion) -> str:
    """Render one preserve-region range for structured reports."""

    return f"{region.space}:0x{region.start:04X}-0x{region.end:04X}"


def derive_report_status(plan: ConversionPlan) -> ReportStatus:
    """Derive a stable report status from one conversion plan."""

    if any(issue.severity == "error" for issue in plan.issues):
        return "error"
    if (
        plan.issues
        or plan.losses
        or plan.blocked_field_groups
        or plan.warnings
        or plan.decision_requests
        or plan.preserved_target_features
    ):
        return "warning"
    return "ok"


def _status_rank(status: ReportStatus) -> int:
    return {"ok": 0, "warning": 1, "error": 2}[status]


def _compatibility_status(
    template_compatibility: TemplateCompatibilityPayload | None,
) -> ReportStatus:
    if template_compatibility is None:
        return "ok"
    classification = template_compatibility.get("classification")
    return "ok" if classification == "compatible" else "warning"


def _template_band_status(
    template_band_validation: TemplateBandValidationPayload | None,
) -> ReportStatus:
    if template_band_validation is None:
        return "ok"
    classification = template_band_validation.get("classification")
    return "ok" if classification == "matches_template" else "warning"


def _field_group_from_field_path(field: str) -> str | None:
    remainder = field.removeprefix("canonical.") if field.startswith("canonical.") else field
    remainder = remainder.split(".", 1)[0]
    remainder = remainder.split("[", 1)[0]
    return remainder or None


def _sorted_group_list(groups: set[str]) -> list[str]:
    preferred_order = (
        "names",
        "resources",
        "party",
        "characters",
        "inventory",
        "progress",
    )
    ordered: list[str] = [group for group in preferred_order if group in groups]
    ordered.extend(sorted(group for group in groups if group not in preferred_order))
    return ordered


def _template_selection_override_required(
    template_selection: TemplateSelectionPayload | None,
) -> bool:
    return (
        template_selection is not None
        and template_selection["selection_policy"]["action"] == "require_override"
    )


def _template_selection_immediately_blocks(
    template_selection: TemplateSelectionPayload | None,
) -> bool:
    return (
        template_selection is not None
        and template_selection["selection_policy"]["action"] == "block"
    )


def _continuation_from_template_band(
    *,
    template_band_validation: TemplateBandValidationPayload,
    template_selection: TemplateSelectionPayload | None,
) -> ContinuationStatus:
    classification = template_band_validation["classification"]
    source_output = template_band_validation["source_output_classification"]
    if classification == "matches_template":
        if (
            source_output == "compatible"
            and template_selection is not None
            and template_selection["selection_policy"]["action"] == "allow"
        ):
            return "trusted"
        return "risky"
    if classification == "shifted":
        return "risky"
    return "unknown"


def _continuation_from_template_classification(
    template_classification: TemplateClassification | None,
) -> ContinuationStatus:
    if template_classification is None:
        return "unknown"
    if template_classification in {"compatible", "risky"}:
        return "risky"
    return "unknown"


def _derive_continuation_status(
    *,
    template_compatibility: TemplateCompatibilityPayload | None,
    template_selection: TemplateSelectionPayload | None,
    template_band_validation: TemplateBandValidationPayload | None,
) -> ContinuationStatus:
    template_classification = (
        None if template_compatibility is None else template_compatibility["classification"]
    )
    if _template_selection_immediately_blocks(template_selection):
        return "blocked"
    if template_classification == "incompatible":
        return "blocked"
    if _template_selection_override_required(template_selection):
        return "risky"
    if template_band_validation is not None:
        return _continuation_from_template_band(
            template_band_validation=template_band_validation,
            template_selection=template_selection,
        )
    return _continuation_from_template_classification(template_classification)


def _preservation_posture_key(
    feature: PreservedTargetFeature,
) -> PreservationPostureKey:
    field = feature.field
    reason = feature.reason.lower()
    if field.startswith("canonical.inventory.") and reason.startswith("preserved target-only "):
        return "source_absent"
    if "source " in reason and "absent" in reason:
        return "source_absent"
    if field == "canonical.characters.current_mp" or field.endswith(".exp"):
        return "archive_exhausted"
    if field in {
        "canonical.progress.world",
        "canonical.progress.story_state",
        "canonical.resources.silver_points",
        "canonical.resources.cat_food",
    }:
        return "blocked_on_new_evidence"
    return "unresolved_mapping"


def _build_preservation_posture(
    preserved_target_features: tuple[PreservedTargetFeature, ...],
) -> PreservationPosturePayload:
    posture: dict[PreservationPostureKey, set[str]] = {
        "source_absent": set(),
        "unresolved_mapping": set(),
        "archive_exhausted": set(),
        "blocked_on_new_evidence": set(),
    }
    for feature in preserved_target_features:
        posture[_preservation_posture_key(feature)].add(feature.field)
    return {
        "source_absent": sorted(posture["source_absent"]),
        "unresolved_mapping": sorted(posture["unresolved_mapping"]),
        "archive_exhausted": sorted(posture["archive_exhausted"]),
        "blocked_on_new_evidence": sorted(posture["blocked_on_new_evidence"]),
    }


def _build_outcome_summary(
    *,
    mapped_fields: tuple[str, ...],
    unresolved_decision_requests: tuple[DecisionRequest, ...],
    preserved_target_features: tuple[PreservedTargetFeature, ...],
    blocked_field_groups: tuple[BlockedFieldGroup, ...],
    template_compatibility: TemplateCompatibilityPayload | None,
    template_selection: TemplateSelectionPayload | None,
    template_band_validation: TemplateBandValidationPayload | None,
) -> OutcomeSummaryPayload:
    transferred_groups = {
        group
        for field in mapped_fields
        for group in (_field_group_from_field_path(field),)
        if group is not None
    }
    preserved_groups = {
        group
        for feature in preserved_target_features
        for group in (_field_group_from_field_path(feature.field),)
        if group is not None
    }
    blocked_groups = {item.group for item in blocked_field_groups}
    return {
        "transferred": _sorted_group_list(transferred_groups),
        "preserved": _sorted_group_list(preserved_groups),
        "blocked": _sorted_group_list(blocked_groups),
        "preservation_posture": _build_preservation_posture(preserved_target_features),
        "resolution_status": ("needs_decision" if unresolved_decision_requests else "resolved"),
        "continuation_status": _derive_continuation_status(
            template_compatibility=template_compatibility,
            template_selection=template_selection,
            template_band_validation=template_band_validation,
        ),
    }


def _is_progression_band_payload(
    payload: object,
    *,
    allowed_band_ids: set[str],
) -> bool:
    if not isinstance(payload, dict):
        return False
    mapping = cast(dict[str, object], payload)
    band_id: object = mapping.get("band_id")
    label: object = mapping.get("label")
    confidence: object = mapping.get("confidence")
    map_id: object = mapping.get("map_id")
    position: object = mapping.get("position")
    reasons: object = mapping.get("reasons")
    if band_id not in allowed_band_ids:
        return False
    if confidence not in {"strong", "moderate", "weak", "unknown"}:
        return False
    if not isinstance(label, str):
        return False
    if map_id is not None and type(map_id) is not int:
        return False
    if position is not None:
        if not isinstance(position, dict):
            return False
        position_mapping = cast(dict[str, object], position)
        x: object = position_mapping.get("x")
        y: object = position_mapping.get("y")
        if type(x) is not int or type(y) is not int:
            return False
    return isinstance(reasons, list) and not any(
        not isinstance(item, str) for item in cast(list[object], reasons)
    )


def _object_payload(value: object) -> dict[str, object] | None:
    """Accept report dictionaries or objects exposing their serialized payload."""

    if not isinstance(value, dict):
        to_dict = getattr(value, "to_dict", None)
        if not callable(to_dict):
            return None
        value = to_dict()
    return cast(dict[str, object], value) if isinstance(value, dict) else None


def _normalize_template_compatibility(
    template_compatibility: object | None,
) -> TemplateCompatibilityPayload | None:
    mapping = _object_payload(template_compatibility)
    if mapping is None:
        return None
    classification: object = mapping.get("classification")
    score: object = mapping.get("score")
    source_band: object = mapping.get("source_band")
    target_band: object = mapping.get("target_band")
    reasons: object = mapping.get("reasons")
    if classification not in {"compatible", "risky", "incompatible", "unknown"}:
        return None
    if type(score) is not int or score < 0 or score > 100:
        return None
    source_band_ids = {
        "early_present",
        "prehistoric_arc",
        "ocean_palace_crisis",
        "late_open_hub",
        "late_endgame_open",
        "final_approach",
        "present_secondary",
        "unknown",
    }
    target_band_ids = {
        "early_present",
        "late_open_hub",
        "final_approach",
        "present_secondary",
        "unknown",
    }
    valid_source_band = _is_progression_band_payload(
        source_band,
        allowed_band_ids=source_band_ids,
    )
    valid_target_band = _is_progression_band_payload(
        target_band,
        allowed_band_ids=target_band_ids,
    )
    if not valid_source_band or not valid_target_band:
        return None
    if not isinstance(reasons, list) or any(
        not isinstance(item, str) for item in cast(list[object], reasons)
    ):
        return None
    return cast(TemplateCompatibilityPayload, mapping)


def _valid_selection_policy(selection_policy: object) -> bool:
    valid_selection_policy = False
    if isinstance(selection_policy, dict):
        policy_mapping = cast(dict[str, object], selection_policy)
        action = policy_mapping.get("action")
        override_flag = policy_mapping.get("override_flag")
        reasons = policy_mapping.get("reasons")
        valid_selection_policy = (
            action in {"allow", "require_override", "block"}
            and (override_flag is None or isinstance(override_flag, str))
            and isinstance(reasons, list)
            and not any(not isinstance(item, str) for item in cast(list[object], reasons))
        )
    return valid_selection_policy


def _valid_party_match(party_match: object, active_party: object) -> bool:
    valid_party_match = False
    if isinstance(party_match, dict):
        party_match_mapping = cast(dict[str, object], party_match)
        classification = party_match_mapping.get("classification")
        source_party = party_match_mapping.get("source_party")
        candidate_party = party_match_mapping.get("candidate_party")
        reason = party_match_mapping.get("reason")
        valid_party_match = (
            classification in {"exact", "near", "partial", "none", "unknown"}
            and isinstance(source_party, list)
            and not any(not isinstance(item, str) for item in cast(list[object], source_party))
            and isinstance(candidate_party, list)
            and not any(not isinstance(item, str) for item in cast(list[object], candidate_party))
            and (reason is None or isinstance(reason, str))
            and candidate_party == active_party
        )
    return valid_party_match


def _valid_spawn_level(level: object, support_level: object, profile_level: object) -> bool:
    return (support_level != "supporting_only" or level == "supporting_only") and (
        level == profile_level
        or (
            support_level == "supporting_only"
            and level == "supporting_only"
            and profile_level in {"trusted_anchor", "conditional_anchor", "supporting_only"}
        )
    )


def _valid_spawn_safety(
    spawn_safety: object, spawn_profile_id: object, support_level: object
) -> bool:
    valid_spawn_safety = False
    spawn_profile_band_id: object = None
    spawn_profile_level: object = None
    if isinstance(spawn_safety, dict):
        spawn_mapping = cast(dict[str, object], spawn_safety)
        profile_id = spawn_mapping.get("profile_id")
        level = spawn_mapping.get("level")
        label = spawn_mapping.get("label")
        band_id = spawn_mapping.get("band_id")
        reasons = spawn_mapping.get("reasons")
        profile = _SAFE_SPAWN_PROFILES.get(profile_id) if isinstance(profile_id, str) else None
        if profile is not None:
            spawn_profile_band_id = profile.get("band_id")
            spawn_profile_level = profile.get("level")
        valid_spawn_safety = (
            isinstance(profile_id, str)
            and level in {"trusted_anchor", "conditional_anchor", "supporting_only"}
            and isinstance(label, str)
            and band_id
            in {
                "early_present",
                "late_open_hub",
                "final_approach",
                "present_secondary",
                "unknown",
            }
            and isinstance(reasons, list)
            and not any(not isinstance(item, str) for item in cast(list[object], reasons))
            and profile is not None
            and profile_id == spawn_profile_id
            and band_id == spawn_profile_band_id
            and _valid_spawn_level(level, support_level, spawn_profile_level)
        )
    return valid_spawn_safety


def _valid_selection_identity(mapping: dict[str, object]) -> bool:
    slot_number = mapping.get("slot_number")
    rank = mapping.get("rank")
    active_party = mapping.get("active_party")
    return (
        all(
            isinstance(mapping.get(key), str)
            for key in ("template_id", "fixture_id", "family_id", "spawn_profile_id", "path")
        )
        and type(slot_number) is int
        and slot_number >= 1
        and isinstance(active_party, list)
        and all(isinstance(item, str) for item in cast(list[object], active_party))
        and mapping.get("selection_role") in {"primary", "alternate", "supporting_only"}
        and mapping.get("support_level") in {"trusted", "supporting_only"}
        and type(rank) is int
        and rank >= 1
        and type(mapping.get("auto_selected")) is bool
        and type(mapping.get("override_used")) is bool
    )


def _normalize_template_selection(
    template_selection: object | None,
) -> TemplateSelectionPayload | None:
    mapping = _object_payload(template_selection)
    if mapping is None:
        return None
    valid_policy = _valid_selection_policy(mapping.get("selection_policy"))
    valid_party = _valid_party_match(mapping.get("party_match"), mapping.get("active_party"))
    valid_spawn = _valid_spawn_safety(
        mapping.get("spawn_safety"), mapping.get("spawn_profile_id"), mapping.get("support_level")
    )
    if (
        not _valid_selection_identity(mapping)
        or not valid_policy
        or not valid_party
        or not valid_spawn
    ):
        return None
    return cast(TemplateSelectionPayload, mapping)


def _normalize_template_band_validation(
    template_band_validation: object | None,
) -> TemplateBandValidationPayload | None:
    mapping = _object_payload(template_band_validation)
    if mapping is None:
        return None
    classification = mapping.get("classification")
    source_output_classification = mapping.get("source_output_classification")
    selected_template_band = mapping.get("selected_template_band")
    output_band = mapping.get("output_band")
    reasons = mapping.get("reasons")
    target_band_ids = {
        "early_present",
        "late_open_hub",
        "final_approach",
        "present_secondary",
        "unknown",
    }
    if classification not in {"matches_template", "shifted", "unknown"}:
        return None
    if source_output_classification not in {"compatible", "risky", "incompatible", "unknown"}:
        return None
    valid_selected_band = _is_progression_band_payload(
        selected_template_band,
        allowed_band_ids=target_band_ids,
    )
    valid_output_band = _is_progression_band_payload(
        output_band,
        allowed_band_ids=target_band_ids,
    )
    if not valid_selected_band or not valid_output_band:
        return None
    if not isinstance(reasons, list) or any(
        not isinstance(item, str) for item in cast(list[object], reasons)
    ):
        return None
    return cast(TemplateBandValidationPayload, mapping)


def build_conversion_report(
    plan: ConversionPlan,
    *,
    meta: PlanMeta | None = None,
    status: ReportStatus | None = None,
    sidecar_written: bool | None = None,
    byte_diff_summary: dict[str, object] | None = None,
    template_compatibility: object | None = None,
    template_selection: object | None = None,
    template_band_validation: object | None = None,
    runtime_crosswalk_validation: dict[str, object] | None = None,
    story: Mapping[str, object] | None = None,
) -> ConversionReport:
    """Build a conversion report directly from one resolved conversion plan."""

    derived_status = derive_report_status(plan) if status is None else status
    normalized_template_compatibility = _normalize_template_compatibility(template_compatibility)
    normalized_template_selection = _normalize_template_selection(template_selection)
    normalized_template_band_validation = _normalize_template_band_validation(
        template_band_validation
    )
    compatibility_status = _compatibility_status(normalized_template_compatibility)
    template_band_status = _template_band_status(normalized_template_band_validation)
    final_status = derived_status
    for candidate in (compatibility_status, template_band_status):
        if _status_rank(candidate) > _status_rank(final_status):
            final_status = candidate
    return ConversionReport(
        status=final_status,
        meta=plan.meta if meta is None else meta,
        mapped_fields=plan.mapped_fields(),
        file_writes=tuple(write for write in plan.writes if write.space == "file"),
        issues=plan.issues,
        assumptions=plan.assumptions,
        losses=plan.losses,
        unresolved_decision_requests=plan.decision_requests,
        applied_decisions=plan.applied_decisions,
        preserved_target_features=plan.preserved_target_features,
        blocked_field_groups=plan.blocked_field_groups,
        warnings=plan.warnings,
        preserved_regions=tuple(
            _format_preserve_region(region) for region in plan.preserve_regions
        ),
        sidecar_recommendation=cast(
            SidecarRecommendationPayload | None,
            derive_sidecar_recommendation(plan),
        ),
        sidecar_written=sidecar_written,
        sidecar_captures=plan.sidecar_captures,
        sidecar_restorations=plan.sidecar_restorations,
        byte_diff_summary=byte_diff_summary,
        template_compatibility=normalized_template_compatibility,
        template_selection=normalized_template_selection,
        template_band_validation=normalized_template_band_validation,
        runtime_crosswalk_validation=runtime_crosswalk_validation,
        story=story,
        outcome_summary=_build_outcome_summary(
            mapped_fields=plan.mapped_fields(),
            unresolved_decision_requests=plan.decision_requests,
            preserved_target_features=plan.preserved_target_features,
            blocked_field_groups=plan.blocked_field_groups,
            template_compatibility=normalized_template_compatibility,
            template_selection=normalized_template_selection,
            template_band_validation=normalized_template_band_validation,
        ),
    )
