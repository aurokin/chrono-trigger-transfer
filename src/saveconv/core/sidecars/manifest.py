"""Report-level sidecar recommendation derived from a conversion plan."""

from __future__ import annotations

from saveconv.core.plans.conversion_plan import ConversionPlan

DEFAULT_SIDECAR_FILENAME_SUFFIX = ".saveconv.sidecar.json"


def derive_sidecar_recommendation(plan: ConversionPlan) -> dict[str, object] | None:
    """Describe the restoration sidecar this plan's captures call for, if any.

    The recommendation mirrors the sidecar document: it exists only when the plan
    captured restorable values, whose ``entries`` a real write stores. Whether a
    sidecar was actually written is reported separately (``sidecar_written``).
    """

    if plan.sidecar is not None:
        return {
            "recommended": plan.sidecar.recommended,
            "filename_suffix": plan.sidecar.filename_suffix,
            "payload_keys": list(plan.sidecar.payload_keys),
        }
    if not plan.sidecar_captures:
        return None
    return {
        "recommended": True,
        "filename_suffix": DEFAULT_SIDECAR_FILENAME_SUFFIX,
        "payload_keys": ["entries"],
    }
