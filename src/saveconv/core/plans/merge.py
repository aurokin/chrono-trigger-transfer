"""Helpers for combining field-planner outputs into one conversion plan."""

from __future__ import annotations

from collections.abc import Callable
from itertools import chain

from saveconv.core.plans.conversion_plan import ConversionPlan, PlanMeta, SidecarPlan


def _merge_sidecar(plans: tuple[ConversionPlan, ...]) -> SidecarPlan | None:
    sidecars = tuple(plan.sidecar for plan in plans if plan.sidecar is not None)
    if not sidecars:
        return None
    if all(sidecar == sidecars[0] for sidecar in sidecars[1:]):
        return sidecars[0]
    raise ValueError("cannot merge plans with conflicting sidecar metadata")


def _concat[T](
    plans: tuple[ConversionPlan, ...], items: Callable[[ConversionPlan], tuple[T, ...]]
) -> tuple[T, ...]:
    return tuple(chain.from_iterable(items(plan) for plan in plans))


def merge_plans(meta: PlanMeta, *plans: ConversionPlan) -> ConversionPlan:
    """Merge planner outputs that share the same plan meta."""

    for plan in plans:
        if plan.meta != meta:
            raise ValueError("cannot merge plans with different meta")
    return ConversionPlan(
        meta=meta,
        owned_field_groups=tuple(dict.fromkeys(_concat(plans, lambda p: p.owned_field_groups))),
        writes=_concat(plans, lambda p: p.writes),
        preserve_regions=_concat(plans, lambda p: p.preserve_regions),
        blocked_field_groups=_concat(plans, lambda p: p.blocked_field_groups),
        warnings=_concat(plans, lambda p: p.warnings),
        issues=_concat(plans, lambda p: p.issues),
        assumptions=_concat(plans, lambda p: p.assumptions),
        losses=_concat(plans, lambda p: p.losses),
        decision_requests=_concat(plans, lambda p: p.decision_requests),
        applied_decisions=_concat(plans, lambda p: p.applied_decisions),
        preserved_target_features=_concat(plans, lambda p: p.preserved_target_features),
        sidecar=_merge_sidecar(plans),
        sidecar_captures=_concat(plans, lambda p: p.sidecar_captures),
        sidecar_restorations=_concat(plans, lambda p: p.sidecar_restorations),
    )
