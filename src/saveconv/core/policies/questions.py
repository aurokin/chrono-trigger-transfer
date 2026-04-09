"""Interactive question-bundle helpers derived from plan decision requests."""

from __future__ import annotations

from saveconv.core.plans.conversion_plan import DecisionRequest


def build_question_bundle(requests: tuple[DecisionRequest, ...]) -> list[dict[str, object]]:
    """Serialize unresolved decision requests into a stable prompt bundle."""

    return [
        {
            "decision_id": request.decision_id,
            "field": request.field,
            "field_group": request.field_group,
            "reason": request.reason,
            "options": list(request.options),
            "fallback_behavior": request.fallback_behavior,
        }
        for request in requests
    ]
