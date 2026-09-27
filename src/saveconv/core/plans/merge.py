"""Helpers for combining field-planner outputs into one conversion plan."""

from __future__ import annotations

from itertools import chain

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
    return ConversionPlan(
        meta=meta,
        owned_field_groups=tuple(
            dict.fromkeys(chain.from_iterable(plan.owned_field_groups for plan in plans))
        ),
        writes=tuple(chain.from_iterable(plan.writes for plan in plans)),
        preserve_regions=tuple(chain.from_iterable(plan.preserve_regions for plan in plans)),
        blocked_field_groups=tuple(
            chain.from_iterable(plan.blocked_field_groups for plan in plans)
        ),
        warnings=tuple(chain.from_iterable(plan.warnings for plan in plans)),
        issues=tuple(chain.from_iterable(plan.issues for plan in plans)),
        assumptions=tuple(chain.from_iterable(plan.assumptions for plan in plans)),
        losses=tuple(chain.from_iterable(plan.losses for plan in plans)),
        decision_requests=tuple(chain.from_iterable(plan.decision_requests for plan in plans)),
        applied_decisions=tuple(chain.from_iterable(plan.applied_decisions for plan in plans)),
        preserved_target_features=tuple(
            chain.from_iterable(plan.preserved_target_features for plan in plans)
        ),
        sidecar=_merge_sidecar(plans),
    )
