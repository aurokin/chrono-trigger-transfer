"""The tech unit re-planned from the source when the campaign story owns magic access.

The default tech plan keeps the target's techs when the source and target magic-access
flags (``0x1E0``) differ (docs/research/magic-access-default-risk.md). The campaign story
carries ``0x1E0`` with the rest of the event buffer, so the default's reason for preserving
no longer applies: ``story_magic_tech_plan`` re-emits the tech unit from the source with
only that check disabled (override O1 of docs/research/story-stage3-plan.md, which first
applied it to Spekkio's grant). The unit is never written in part.
"""

from __future__ import annotations

from dataclasses import replace

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PlanLoss,
    PreservedTargetFeature,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.tech_registry import apply_tech_registry
from saveconv.games.chrono_trigger.planners.techs import (
    TECH_PRESERVATION_REASONS,
    TechPreservedFeature,
    emit_tech_state,
)

_UNIT = "campaign story: "


def story_magic_tech_plan(
    plan: ConversionPlan, source_ir: ChronoTriggerIr, target: ChronoTriggerIr
) -> tuple[ConversionPlan, list[str]]:
    """The plan with the tech unit carried from the source when only magic access kept it,
    for transports whose story owns the magic-access flags; plus any rejections.

    The plan comes back unchanged when the tech plan preserved the target's techs for any
    other reason, or when the re-emit still preserves (the reasons then say why).
    """

    codes = [f.code for f in plan.preserved_target_features if isinstance(f, TechPreservedFeature)]
    if codes != ["magic_access"]:
        return plan, []
    writes, kept, warnings = _re_emitted_writes(plan, source_ir, target)
    if kept:
        return plan, [f"{_UNIT}the tech plan still keeps the target's techs: {r}" for r in kept]
    return apply_tech_registry(_with_writes(plan, writes, warnings), target=target), []


def _re_emitted_writes(
    plan: ConversionPlan, source_ir: ChronoTriggerIr, target: ChronoTriggerIr
) -> tuple[list[PatchWrite], list[str], list[PlanIssue]]:
    """The tech unit's writes with the magic-access check disabled, and why the re-emit still
    keeps the target's techs (empty when it writes the unit)."""

    writes: list[PatchWrite] = []
    issues: list[PlanIssue] = []
    losses: list[PlanLoss] = []
    preserved: list[PreservedTargetFeature] = []
    # The magic-access check runs after the loadout check, so the loadouts were safe.
    emit_tech_state(
        source=source_ir,
        target=target,
        target_format=plan.meta.target_format,
        loadouts_safe=True,
        writes=writes,
        issues=issues,
        losses=losses,
        preserved=preserved,
        magic_follows_story=True,
    )
    if losses or preserved:
        return writes, [issue.message for issue in issues] or ["the re-plan reported a loss"], []
    return writes, [], issues


def _with_writes(
    plan: ConversionPlan, writes: list[PatchWrite], warnings: list[PlanIssue]
) -> ConversionPlan:
    """The plan with the re-emitted unit and without the magic-access preservation."""

    reason = TECH_PRESERVATION_REASONS["magic_access"]
    return replace(
        plan,
        writes=(*plan.writes, *writes),
        losses=tuple(loss for loss in plan.losses if loss.reason != reason),
        issues=(*warnings, *tuple(
            issue
            for issue in plan.issues
            if (issue.field, issue.message) != ("canonical.techs", reason)
        )),
        preserved_target_features=tuple(
            f for f in plan.preserved_target_features if not isinstance(f, TechPreservedFeature)
        ),
    )
