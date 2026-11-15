"""Typed conversion-plan model used by planners and writers."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

from saveconv.core.types import GameId

Classification = Literal[
    "exact",
    "derived",
    "defaulted",
    "preserve_target",
    "lossy",
    "ambiguous",
    "blocked",
]
Severity = Literal["info", "warning", "error"]
AppliedDecisionSource = Literal["interactive", "policy_default", "decision_file", "cli_override"]
SidecarValue = str | int
SidecarRestorationStatus = Literal[
    "restored",
    "played_value_kept",
    "not_written",
    "unrepresentable",
    "unsupported_field",
]


@dataclass(frozen=True, slots=True)
class PlanMeta:
    """Describe the scope of a conversion plan."""

    game: GameId
    source_format: str
    target_format: str
    target_profile: str
    source_slot: int | None = None
    target_slot: int | None = None


@dataclass(frozen=True, slots=True)
class PatchWrite:
    """One explicit byte write owned by a planner.

    ``slot`` offsets are relative to the selected slot; ``file`` offsets are
    absolute and require the target writer's explicit whitelist and ownership.
    """

    space: str
    field: str
    offset: int
    length: int
    encoding: str
    planner: str
    value_preview: str | int | float | bool | None = None


@dataclass(frozen=True, slots=True)
class PreserveRegion:
    """Byte range that must remain unchanged."""

    space: str
    start: int
    end: int


@dataclass(frozen=True, slots=True)
class PlanIssue:
    """Problem, warning, or informational note attached to a field group."""

    field_group: str
    classification: Classification
    severity: Severity
    message: str
    field: str | None = None
    default_action: str | None = None
    sidecar_key: str | None = None


@dataclass(frozen=True, slots=True)
class PlanAssumption:
    """Documented non-lossy assumption taken during planning."""

    field: str
    class_: Literal["derived", "defaulted"]
    reason: str
    chosen_value: object = None
    source_value: object = None

    def to_dict(self) -> dict[str, object]:
        """Serialize using the schema's ``class`` field name."""

        payload = asdict(self)
        payload["class"] = payload.pop("class_")
        return payload


@dataclass(frozen=True, slots=True)
class PlanLoss:
    """Lossy transformation recorded for reporting and optional sidecar generation."""

    field: str
    class_: Literal["lossy"]
    reason: str
    source_value: object = None
    written_value: object = None
    # A loss drops or changes source state, so it warns unless its planner says otherwise.
    severity: str | None = "warning"
    # Grouped losses require every named capture, rather than one representative field.
    capture_fields: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        """Serialize using the schema's ``class`` field name."""

        payload = asdict(self)
        payload["class"] = payload.pop("class_")
        if self.capture_fields:
            payload["capture_fields"] = list(self.capture_fields)
        else:
            payload.pop("capture_fields")
        return payload


@dataclass(frozen=True, slots=True)
class DecisionRequest:
    """Ambiguous planner output that requires a human or policy decision."""

    decision_id: str
    field: str
    reason: str
    options: tuple[dict[str, object], ...]
    field_group: str | None = None
    fallback_behavior: str | None = None


@dataclass(frozen=True, slots=True)
class AppliedDecision:
    """A resolved decision attached to a conversion plan."""

    decision_id: str
    field: str
    resolution: object
    source: AppliedDecisionSource


@dataclass(frozen=True, slots=True)
class PreservedTargetFeature:
    """Target-only feature intentionally preserved instead of synthesized."""

    field: str
    class_: Literal["preserve_target"]
    reason: str
    target_value_preview: object = None

    def to_dict(self) -> dict[str, object]:
        """Serialize using the schema's ``class`` field name."""

        payload = asdict(self)
        payload["class"] = payload.pop("class_")
        return payload


@dataclass(frozen=True, slots=True)
class BlockedFieldGroup:
    """Field group intentionally not written because mapping is unsafe or incomplete."""

    group: str
    reason: str


@dataclass(frozen=True, slots=True)
class SidecarPlan:
    """Optional sidecar recommendation generated during planning."""

    recommended: bool
    filename_suffix: str | None = None
    payload_keys: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class SidecarCapture:
    """A source value the target cannot hold, paired with the value actually exported.

    The exported value is the binding: a later return trip may restore
    ``original_value`` only while the returning save still holds ``exported_value``.
    """

    field: str
    original_value: SidecarValue
    exported_value: SidecarValue
    reason: str


@dataclass(frozen=True, slots=True)
class SidecarRestoration:
    """Outcome of offering one sidecar entry to a return-trip plan."""

    field: str
    status: SidecarRestorationStatus
    original_value: SidecarValue
    exported_value: SidecarValue
    returning_value: object
    reason: str


@dataclass(frozen=True, slots=True)
class ConversionPlan:
    """Top-level conversion plan handed from planners to writers."""

    meta: PlanMeta
    owned_field_groups: tuple[str, ...] = ()
    writes: tuple[PatchWrite, ...] = ()
    preserve_regions: tuple[PreserveRegion, ...] = ()
    blocked_field_groups: tuple[BlockedFieldGroup, ...] = ()
    warnings: tuple[str, ...] = ()
    issues: tuple[PlanIssue, ...] = ()
    assumptions: tuple[PlanAssumption, ...] = ()
    losses: tuple[PlanLoss, ...] = ()
    decision_requests: tuple[DecisionRequest, ...] = ()
    applied_decisions: tuple[AppliedDecision, ...] = ()
    preserved_target_features: tuple[PreservedTargetFeature, ...] = ()
    sidecar: SidecarPlan | None = None
    sidecar_captures: tuple[SidecarCapture, ...] = ()
    sidecar_restorations: tuple[SidecarRestoration, ...] = ()

    def mapped_fields(self) -> tuple[str, ...]:
        """Return the distinct fields written by this plan in first-seen order."""

        seen: dict[str, None] = {}
        for write in self.writes:
            seen.setdefault(write.field, None)
        return tuple(seen)

    def to_dict(self) -> dict[str, object]:
        """Serialize to a schema-shaped dictionary."""

        return {
            "meta": asdict(self.meta),
            "owned_field_groups": list(self.owned_field_groups),
            "writes": [asdict(item) for item in self.writes],
            "preserve_regions": [asdict(item) for item in self.preserve_regions],
            "blocked_field_groups": [asdict(item) for item in self.blocked_field_groups],
            "warnings": list(self.warnings),
            "issues": [asdict(item) for item in self.issues],
            "assumptions": [item.to_dict() for item in self.assumptions],
            "losses": [item.to_dict() for item in self.losses],
            "decision_requests": [asdict(item) for item in self.decision_requests],
            "applied_decisions": [asdict(item) for item in self.applied_decisions],
            "preserved_target_features": [
                item.to_dict() for item in self.preserved_target_features
            ],
            "sidecar": None if self.sidecar is None else asdict(self.sidecar),
            "sidecar_captures": [asdict(item) for item in self.sidecar_captures],
            "sidecar_restorations": [asdict(item) for item in self.sidecar_restorations],
        }


def empty_plan(meta: PlanMeta) -> ConversionPlan:
    """Create an empty plan for dry-run orchestration or blocked planners."""

    return ConversionPlan(meta=meta)


def error_summary(plan: ConversionPlan, limit: int = 5) -> str | None:
    """The plan's error-level issues as one line, or None when there are none. Only the
    first ``limit`` are spelled out; the report lists them all."""

    errors = [
        f"{issue.field or issue.field_group}: {issue.message}"
        for issue in plan.issues
        if issue.severity == "error"
    ]
    if not errors:
        return None
    rest = len(errors) - limit
    return "; ".join(errors[:limit]) + (f"; and {rest} more (see the report)" if rest > 0 else "")
