"""Sidecar-manifest helpers derived from conversion plans and reports."""

from __future__ import annotations

from dataclasses import asdict

from saveconv.core.plans.conversion_plan import ConversionPlan, PlanIssue, SidecarPlan

DEFAULT_SIDECAR_FILENAME_SUFFIX = ".saveconv.sidecar.json"


def _sidecar_issue(issue: PlanIssue) -> bool:
    return issue.default_action == "sidecar_when_available" or issue.sidecar_key is not None


def derive_sidecar_recommendation(plan: ConversionPlan) -> dict[str, object] | None:
    """Return the recommended sidecar metadata for one plan, if any."""

    if plan.sidecar is not None:
        return {
            "recommended": plan.sidecar.recommended,
            "filename_suffix": plan.sidecar.filename_suffix,
            "payload_keys": list(plan.sidecar.payload_keys),
        }

    payload_keys: list[str] = []
    if plan.losses:
        payload_keys.append("losses")
    if any(_sidecar_issue(issue) for issue in plan.issues):
        payload_keys.append("issues")
    if plan.applied_decisions:
        payload_keys.append("applied_decisions")
    if not payload_keys:
        return None
    inferred = SidecarPlan(
        recommended=True,
        filename_suffix=DEFAULT_SIDECAR_FILENAME_SUFFIX,
        payload_keys=tuple(payload_keys),
    )
    return {
        "recommended": inferred.recommended,
        "filename_suffix": inferred.filename_suffix,
        "payload_keys": list(inferred.payload_keys),
    }


def build_sidecar_manifest(plan: ConversionPlan) -> dict[str, object]:
    """Serialize one sidecar payload candidate from a resolved conversion plan."""

    sidecar_issues = [asdict(item) for item in plan.issues if _sidecar_issue(item)]
    return {
        "game": plan.meta.game,
        "source_format": plan.meta.source_format,
        "target_format": plan.meta.target_format,
        "source_slot": plan.meta.source_slot,
        "target_slot": plan.meta.target_slot,
        "sidecar_recommendation": derive_sidecar_recommendation(plan),
        "losses": [item.to_dict() for item in plan.losses],
        "issues": sidecar_issues,
        "applied_decisions": [asdict(item) for item in plan.applied_decisions],
        "preserved_target_features": [
            item.to_dict() for item in plan.preserved_target_features
        ],
    }
