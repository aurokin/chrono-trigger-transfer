"""Sidecar-manifest helpers derived from conversion plans and reports."""

from __future__ import annotations

from dataclasses import asdict

from saveconv.core.plans.conversion_plan import ConversionPlan


def build_sidecar_manifest(plan: ConversionPlan) -> dict[str, object]:
    """Serialize one sidecar payload candidate from a resolved conversion plan."""

    return {
        "game": plan.meta.game,
        "source_format": plan.meta.source_format,
        "target_format": plan.meta.target_format,
        "source_slot": plan.meta.source_slot,
        "target_slot": plan.meta.target_slot,
        "losses": [item.to_dict() for item in plan.losses],
        "applied_decisions": [asdict(item) for item in plan.applied_decisions],
        "preserved_target_features": [
            item.to_dict() for item in plan.preserved_target_features
        ],
    }
