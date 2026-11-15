"""Policy-aware resolution helpers for conversion plans."""

from __future__ import annotations

from dataclasses import replace

from saveconv.core.errors import PlanResolutionError
from saveconv.core.plans.conversion_plan import (
    AppliedDecision,
    AppliedDecisionSource,
    ConversionPlan,
    DecisionRequest,
)
from saveconv.core.policies.decisions import DecisionOverride
from saveconv.core.policies.mismatch_policy import (
    AmbiguousBehavior,
    ConversionPolicy,
    LossyBehavior,
    SidecarMode,
)


def _valid_resolutions(request: DecisionRequest) -> tuple[object, ...]:
    option_ids: list[object] = []
    if not request.options:
        raise PlanResolutionError(
            f"invalid decision options for {request.decision_id}: must not be empty"
        )
    for option in request.options:
        if "id" not in option:
            raise PlanResolutionError(
                f"invalid decision options for {request.decision_id}: missing id"
            )
        option_ids.append(option["id"])
    return tuple(option_ids)


def _validated_resolution(request: DecisionRequest, resolution: object) -> object:
    valid = _valid_resolutions(request)
    if valid and not any(resolution == value for value in valid):
        raise PlanResolutionError(
            f"invalid resolution for {request.decision_id}: {resolution!r}"
        )
    return resolution


def _applied_from_request(
    request: DecisionRequest,
    *,
    resolution: object,
    source: AppliedDecisionSource,
) -> AppliedDecision:
    return AppliedDecision(
        decision_id=request.decision_id,
        field=request.field,
        resolution=_validated_resolution(request, resolution),
        source=source,
    )


def _match_cli_override(
    request: DecisionRequest,
    cli_overrides: tuple[DecisionOverride, ...],
) -> AppliedDecision | None:
    for override in reversed(cli_overrides):
        if override.key == request.decision_id:
            return _applied_from_request(
                request,
                resolution=override.resolution,
                source=override.source,
            )
    for override in reversed(cli_overrides):
        if override.key == request.field:
            return _applied_from_request(
                request,
                resolution=override.resolution,
                source=override.source,
            )
    return None


def _match_supplied_decision(
    request: DecisionRequest,
    supplied_decisions: tuple[AppliedDecision, ...],
) -> AppliedDecision | None:
    for decision in reversed(supplied_decisions):
        if decision.decision_id == request.decision_id:
            return _applied_from_request(
                request,
                resolution=decision.resolution,
                source=decision.source,
            )
    for decision in reversed(supplied_decisions):
        if decision.field == request.field:
            return _applied_from_request(
                request,
                resolution=decision.resolution,
                source=decision.source,
            )
    return None


def _match_policy_override(
    request: DecisionRequest,
    policy: ConversionPolicy,
) -> AppliedDecision | None:
    overrides = tuple(policy.decision_overrides.items())
    for key, resolution in reversed(overrides):
        if key == request.decision_id:
            return _applied_from_request(
                request,
                resolution=resolution,
                source="policy_default",
            )
    for key, resolution in reversed(overrides):
        if key == request.field:
            return _applied_from_request(
                request,
                resolution=resolution,
                source="policy_default",
            )
    return None


def _match_override(
    request: DecisionRequest,
    *,
    cli_overrides: tuple[DecisionOverride, ...],
    supplied_decisions: tuple[AppliedDecision, ...],
    policy: ConversionPolicy,
) -> AppliedDecision | None:
    return (
        _match_cli_override(request, cli_overrides)
        or _match_supplied_decision(request, supplied_decisions)
        or _match_policy_override(request, policy)
    )


def resolve_conversion_plan(
    plan: ConversionPlan,
    *,
    policy: ConversionPolicy,
    supplied_decisions: tuple[AppliedDecision, ...] = (),
    cli_overrides: tuple[DecisionOverride, ...] = (),
) -> ConversionPlan:
    """Resolve policy-controlled plan outcomes before any writer mutates bytes."""

    if plan.losses and policy.on_lossy is LossyBehavior.FAIL:
        raise PlanResolutionError("lossy conversion rejected by active policy")
    if policy.sidecar is SidecarMode.REQUIRED:
        captured = {capture.field for capture in plan.sidecar_captures}
        uncaptured = [field for loss in plan.losses
                      for field in (loss.capture_fields or (loss.field,))
                      if field not in captured]
        if uncaptured:
            raise PlanResolutionError(
                "lossy conversion requires sidecar support for: " + ", ".join(uncaptured)
            )

    unresolved: list[DecisionRequest] = []
    applied = list(plan.applied_decisions)
    warnings = list(plan.warnings)
    for request in plan.decision_requests:
        _valid_resolutions(request)
        matched = _match_override(
            request,
            cli_overrides=cli_overrides,
            supplied_decisions=supplied_decisions,
            policy=policy,
        )
        if matched is not None:
            applied.append(matched)
            continue
        if (
            policy.on_ambiguous is AmbiguousBehavior.DEFAULT
            and request.fallback_behavior is not None
        ):
            applied.append(
                _applied_from_request(
                    request,
                    resolution=request.fallback_behavior,
                    source="policy_default",
                )
            )
            continue
        unresolved.append(request)

    if unresolved:
        if not policy.interactive:
            unresolved_ids = ", ".join(request.decision_id for request in unresolved)
            raise PlanResolutionError(
                f"unresolved decision requests rejected by active policy: {unresolved_ids}"
            )
        unresolved_warning = (
            f"{len(unresolved)} unresolved decision request(s) remain after policy resolution"
        )
        if unresolved_warning not in warnings:
            warnings.append(unresolved_warning)

    return replace(
        plan,
        decision_requests=tuple(unresolved),
        applied_decisions=tuple(applied),
        warnings=tuple(warnings),
    )
