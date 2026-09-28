"""Opt-in cat/candy history between exact reviewed post-Marle save families."""

from __future__ import annotations

from dataclasses import replace
from typing import Final, cast

from saveconv.core.plans.conversion_plan import (
    BlockedFieldGroup,
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PreservedTargetFeature,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.player_state_guard import (
    coupled_state_guard_failure,
    inventory_guard_failure,
)

# Full event54/55 values are bound by the existing conservative fingerprint.
# No additional bytes are masked. Keys, household state, trial/replay phases,
# location history and unknown metadata must match these reviewed references.
# Each platform includes native history and its game-written swapped variant.
CAT_CANDY_REFERENCES: Final[dict[str, dict[str, tuple[int, int]]]] = {
    "snes-raw": {
        "bbdf08f6aca42dcceab07fb65421773d482824b5021d5aaa7177ac39e041c423": (0x0D, 0x84),
        "d2d9bfe04d82298c0d7397b5c1142a1f0d7a211d7789145ecdc0059b562c556b": (0x0E, 0xB4),
    },
    "ds-raw": {
        "28519462b253a687925ee47057d15d2b01d773de303104a3038bcfff1dc9d3c8": (0x0E, 0xB4),
        "4678d44b4e9220614f2eea9aa0bc86a193f952905c4e793800833fee91986f56": (0x0D, 0x84),
    },
}
_STORY = "canonical.progress.story_state"


def _reference(ir: object, format_id: str) -> tuple[int, int] | None:
    if not isinstance(ir, ChronoTriggerIr):
        return None
    if ir.meta["source"]["format"] != format_id or ir.meta["checksum_valid"] is not True:
        return None
    state = ir.native["source"]["format_specific"].get("cathedral_checkpoint")
    if not isinstance(state, dict):
        return None
    fingerprint = cast(dict[str, object], state).get("fingerprint_sha256")
    if not isinstance(fingerprint, str):
        return None
    return CAT_CANDY_REFERENCES.get(format_id, {}).get(fingerprint)


def apply_cat_candy_history(
    plan: ConversionPlan,
    *,
    source: ChronoTriggerIr,
    target: object,
    profile: CapabilityProfile,
) -> ConversionPlan:
    """Transfer the two coupled masks only when both whole-slot guards match."""

    if not profile.can_write("fair_history"):
        return plan
    target_format = plan.meta.target_format
    source_format = "snes-raw" if target_format == "ds-raw" else "ds-raw"
    source_values = _reference(source, source_format)
    target_values = _reference(target, target_format)
    reason = _guard_failure(plan, target, profile, source_values, target_values)
    if reason is not None:
        return replace(
            plan,
            blocked_field_groups=(
                *plan.blocked_field_groups,
                BlockedFieldGroup(group="fair_history", reason=reason),
            ),
            issues=(
                *plan.issues,
                PlanIssue(
                    field_group="fair_history", classification="blocked", severity="error",
                    field=_STORY, message=reason, default_action="blocked",
                ),
            ),
        )
    assert source_values is not None and target_values is not None
    event_base = 0x228 if target_format == "ds-raw" else 0x603
    writes = tuple(
        PatchWrite(
            space="slot", field=f"{_STORY}.{name}", offset=event_base + offset,
            length=1, encoding="u8", planner="fair_history",
            value_preview=(target_value & (0xFF ^ mask)) | (source_value & mask),
        )
        for name, offset, mask, source_value, target_value in (
            ("cat_history", 0x54, 0x03, source_values[0], target_values[0]),
            ("candy_history", 0x55, 0x30, source_values[1], target_values[1]),
        )
    )
    return replace(
        plan,
        owned_field_groups=(*plan.owned_field_groups, "fair_history"),
        writes=(*plan.writes, *writes),
        issues=tuple(issue for issue in plan.issues if issue.field != _STORY),
        preserved_target_features=(
            *(feature for feature in plan.preserved_target_features if feature.field != _STORY),
            PreservedTargetFeature(
                field=f"{_STORY}.other_flags", class_="preserve_target",
                reason="Story is preserved except cat history (event54&03) and candy history "
                "(event55&30); household, trial phases and other fair choices stay target-owned",
            ),
        ),
        warnings=(
            *plan.warnings,
            "Experimental cat/candy history: exact reviewed post-Marle families only. "
            "This does not transfer progression, other fair choices or general treasure history.",
        ),
    )


def _guard_failure(
    plan: ConversionPlan,
    target: object,
    profile: CapabilityProfile,
    source_values: tuple[int, int] | None,
    target_values: tuple[int, int] | None,
) -> str | None:
    if profile.checkpoint_policy != "none" or profile.can_write("checkpoint"):
        return "Cat/candy history cannot be combined with checkpoint advancement"
    if source_values is None or target_values is None:
        return "Source and template must match reviewed post-Marle cat/candy families"
    if plan.blocked_field_groups or any(issue.severity == "error" for issue in plan.issues):
        return "Cat/candy history requires a successful ordinary player-state plan"
    if plan.losses or not any(write.field == "canonical.progress.timer" for write in plan.writes):
        return "Cat/candy history requires loss-free player transfer, including play time"
    assert isinstance(target, ChronoTriggerIr)
    return inventory_guard_failure(plan, target, profile) or coupled_state_guard_failure(plan)
