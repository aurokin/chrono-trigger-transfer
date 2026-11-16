"""Enforce loss/restoration requirements before writers mutate bytes."""

from saveconv.core.errors import PlanResolutionError
from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.core.policies.mismatch_policy import ConversionPolicy, LossyBehavior, SidecarMode


def resolve_conversion_plan(plan: ConversionPlan, *, policy: ConversionPolicy) -> ConversionPlan:
    """Reject forbidden losses or losses lacking every required restoration capture."""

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

    return plan
