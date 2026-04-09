"""Helpers for combining field-planner outputs into one conversion plan."""

from __future__ import annotations

from saveconv.core.plans.conversion_plan import ConversionPlan, PlanMeta, SidecarPlan


def _merge_sidecar(plans: tuple[ConversionPlan, ...]) -> SidecarPlan | None:
    sidecars = tuple(plan.sidecar for plan in plans if plan.sidecar is not None)
    if not sidecars:
        return None
    if all(sidecar == sidecars[0] for sidecar in sidecars[1:]):
        return sidecars[0]
    raise ValueError("cannot merge plans with conflicting sidecar metadata")


def merge_plans(meta: PlanMeta, *plans: ConversionPlan) -> ConversionPlan:
    """Merge planner outputs that share the same plan meta."""

    for plan in plans:
        if plan.meta != meta:
            raise ValueError("cannot merge plans with different meta")
    owned_field_groups: list[str] = []
    for plan in plans:
        for group in plan.owned_field_groups:
            if group not in owned_field_groups:
                owned_field_groups.append(group)
    return ConversionPlan(
        meta=meta,
        owned_field_groups=tuple(owned_field_groups),
        writes=tuple(write for plan in plans for write in plan.writes),
        preserve_regions=tuple(region for plan in plans for region in plan.preserve_regions),
        blocked_field_groups=tuple(
            blocked for plan in plans for blocked in plan.blocked_field_groups
        ),
        warnings=tuple(warning for plan in plans for warning in plan.warnings),
        issues=tuple(issue for plan in plans for issue in plan.issues),
        assumptions=tuple(assumption for plan in plans for assumption in plan.assumptions),
        losses=tuple(loss for plan in plans for loss in plan.losses),
        decision_requests=tuple(
            decision_request for plan in plans for decision_request in plan.decision_requests
        ),
        applied_decisions=tuple(
            applied_decision for plan in plans for applied_decision in plan.applied_decisions
        ),
        preserved_target_features=tuple(
            feature for plan in plans for feature in plan.preserved_target_features
        ),
        sidecar=_merge_sidecar(plans),
    )
