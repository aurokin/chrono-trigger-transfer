"""Shared planner helpers for Chrono Trigger field groups."""

from __future__ import annotations

from saveconv.core.plans.conversion_plan import (
    BlockedFieldGroup,
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PlanMeta,
    PreservedTargetFeature,
)


def planner_meta(
    *,
    source_format: str,
    target_format: str,
    target_profile: str,
    source_slot: int | None,
    target_slot: int | None,
) -> PlanMeta:
    """Build stable plan meta for Chrono Trigger planners."""

    return PlanMeta(
        game="chrono-trigger",
        source_format=source_format,
        target_format=target_format,
        target_profile=target_profile,
        source_slot=source_slot,
        target_slot=target_slot,
    )


def blocked_plan(meta: PlanMeta, *, field_group: str, reason: str) -> ConversionPlan:
    """Return a blocked planner result."""

    return ConversionPlan(
        meta=meta,
        blocked_field_groups=(BlockedFieldGroup(group=field_group, reason=reason),),
        issues=(
            PlanIssue(
                field_group=field_group,
                classification="blocked",
                severity="warning",
                message=reason,
            ),
        ),
        warnings=(reason,),
    )


def preserve_target_plan(
    meta: PlanMeta,
    *,
    field_group: str,
    field: str,
    reason: str,
) -> ConversionPlan:
    """Return a preserve-target planner result."""

    return ConversionPlan(
        meta=meta,
        issues=(
            PlanIssue(
                field_group=field_group,
                classification="preserve_target",
                severity="info",
                message=reason,
                field=field,
                default_action="preserve_target",
            ),
        ),
        preserved_target_features=(
            PreservedTargetFeature(field=field, class_="preserve_target", reason=reason),
        ),
    )


def exact_write_plan(
    meta: PlanMeta,
    *,
    field_group: str,
    writes: tuple[PatchWrite, ...],
) -> ConversionPlan:
    """Return a plan that owns one field group with explicit writes."""

    return ConversionPlan(
        meta=meta,
        owned_field_groups=(field_group,),
        writes=writes,
    )
