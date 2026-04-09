"""Typed report model emitted by directions and CLI commands."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from saveconv.core.plans.conversion_plan import (
    AppliedDecision,
    BlockedFieldGroup,
    ConversionPlan,
    DecisionRequest,
    PlanAssumption,
    PlanIssue,
    PlanLoss,
    PlanMeta,
    PreservedTargetFeature,
    PreserveRegion,
)
from saveconv.core.types import ReportStatus


@dataclass(frozen=True, slots=True)
class ConversionReport:
    """Structured report describing a conversion attempt."""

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
    sidecar_written: bool | None = None
    byte_diff_summary: dict[str, object] | None = None

    def to_dict(self) -> dict[str, object]:
        """Serialize to a schema-shaped dictionary."""

        return {
            "status": self.status,
            "meta": asdict(self.meta),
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
            "sidecar_written": self.sidecar_written,
            "byte_diff_summary": self.byte_diff_summary,
        }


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


def build_conversion_report(
    plan: ConversionPlan,
    *,
    meta: PlanMeta | None = None,
    status: ReportStatus | None = None,
    sidecar_written: bool | None = None,
    byte_diff_summary: dict[str, object] | None = None,
) -> ConversionReport:
    """Build a conversion report directly from one resolved conversion plan."""

    return ConversionReport(
        status=derive_report_status(plan) if status is None else status,
        meta=plan.meta if meta is None else meta,
        mapped_fields=plan.mapped_fields(),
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
        sidecar_written=sidecar_written,
        byte_diff_summary=byte_diff_summary,
    )
