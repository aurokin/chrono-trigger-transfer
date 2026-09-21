"""Limit active-party writes to changes that preserve template roster membership."""

from __future__ import annotations

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PlanIssue,
    PlanLoss,
    PlanMeta,
    PreservedTargetFeature,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr


def guard_party_reordering(
    source: ChronoTriggerIr,
    target: object,
    meta: PlanMeta,
) -> ConversionPlan | None:
    """Preserve membership until reserve slots and joined flags have write ownership."""

    source_party = source.canonical["party"]["active"]
    target_party = None
    reason = None
    if (
        not isinstance(target, ChronoTriggerIr)
        or target.meta["source"]["format"] != meta.target_format
        or target.confidence.get("canonical.party.active") != "confirmed"
    ):
        reason = "decoded, confirmed target party is required for safe active-party reordering"
    else:
        target_party = target.canonical["party"]["active"]
        if (
            len(set(source_party)) != len(source_party)
            or len(set(target_party)) != len(target_party)
            or set(source_party) != set(target_party)
        ):
            reason = (
                "active party membership differs or contains duplicates; preserve target "
                "because reserve roster and joined flags are not owned"
            )
    if reason is None:
        return None
    return ConversionPlan(
        meta=meta,
        losses=(
            PlanLoss(
                field="canonical.party.active",
                class_="lossy",
                reason=reason,
                source_value=list(source_party),
                written_value=list(target_party) if target_party is not None else None,
            ),
        ),
        issues=(
            PlanIssue(
                field_group="party",
                field="canonical.party.active",
                classification="preserve_target",
                severity="warning",
                message=reason,
                default_action="preserve_target",
            ),
        ),
        preserved_target_features=(
            PreservedTargetFeature(
                field="canonical.party.active",
                class_="preserve_target",
                reason=reason,
            ),
        ),
    )
