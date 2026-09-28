"""Transfer only the fair currency at reviewed ordinary-world checkpoints."""

from __future__ import annotations

from dataclasses import replace
from typing import Final, cast

from saveconv.core.plans.conversion_plan import (
    BlockedFieldGroup,
    ConversionPlan,
    PatchWrite,
    PlanIssue,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.player_state_guard import (
    coupled_state_guard_failure,
    inventory_guard_failure,
)
from saveconv.games.chrono_trigger.silver_points_state import SilverPointsState

# Populated only by reviewed native/game-written world-save references. This
# separate fingerprint removes event52; existing history guards are unchanged.
# Provenance and exact retained state: data/silver_points_transport_model.json.
SILVER_POINTS_REFERENCES: Final[dict[str, frozenset[str]]] = {
    "snes-raw": frozenset(
        {
            "caca7dd480f037c6afed5de204956e1bfa6ca45f18e2f8fa614e281673ea4566",
            "b28228067147ae048c0beadf4de87e6f27917795fdd64fdc8bf7bf7c8fa197bb",
        }
    ),
    "ds-raw": frozenset(
        {
            "2323175762650509a044074efb826050a77036572e4c1c555d84486dae1625c9",
            "841bfb9e419a637656798ac4386b86578b08276b3a4ea769984027985a17dde6",
            "3b2c220caff2cdbf60c34cf59e2c4e2ba2bb20e34651e7de9e7b18b300295376",
        }
    ),
}
_FIELD = "canonical.resources.silver_points"


def _reference(ir: object, format_id: str) -> SilverPointsState | None:
    if not isinstance(ir, ChronoTriggerIr):
        return None
    if ir.meta["source"]["format"] != format_id or ir.meta["checksum_valid"] is not True:
        return None
    raw = ir.native["source"]["format_specific"].get("silver_points_checkpoint")
    if not isinstance(raw, dict):
        return None
    fingerprint = cast(dict[str, object], raw).get("fingerprint_sha256")
    if not isinstance(fingerprint, str) or fingerprint not in SILVER_POINTS_REFERENCES.get(
        format_id, ()
    ):
        return None
    state = cast(SilverPointsState, raw)
    if state.get("story_counter") != 0x08 or state.get("map_id") != 0x1F0:
        return None
    return state


def apply_silver_points(
    plan: ConversionPlan,
    *,
    source: ChronoTriggerIr,
    target: object,
    profile: CapabilityProfile,
) -> ConversionPlan:
    """Require a complete player transfer before replacing the fair balance."""

    if not profile.can_write("silver_points"):
        return plan
    reason = _guard_failure(plan, source, target, profile)
    if reason is not None:
        return replace(
            plan,
            blocked_field_groups=(
                *plan.blocked_field_groups,
                BlockedFieldGroup(group="silver_points", reason=reason),
            ),
            issues=(
                *plan.issues,
                PlanIssue(
                    field_group="silver_points",
                    field=_FIELD,
                    classification="blocked",
                    severity="error",
                    message=reason,
                    default_action="blocked",
                ),
            ),
        )
    assert isinstance(target, ChronoTriggerIr)
    source_state = cast(
        SilverPointsState, source.native["source"]["format_specific"]["silver_points_checkpoint"]
    )
    target_state = cast(
        SilverPointsState, target.native["source"]["format_specific"]["silver_points_checkpoint"]
    )
    return replace(
        plan,
        owned_field_groups=(*plan.owned_field_groups, "silver_points"),
        writes=(
            *plan.writes,
            PatchWrite(
                space="slot",
                field=_FIELD,
                offset=0x27A if plan.meta.target_format == "ds-raw" else 0x655,
                length=1,
                encoding="u8",
                planner="silver_points",
                value_preview=source.canonical["resources"]["silver_points"],
            ),
        ),
        issues=tuple(issue for issue in plan.issues if issue.field != _FIELD),
        preserved_target_features=tuple(
            feature for feature in plan.preserved_target_features if feature.field != _FIELD
        ),
        warnings=(
            *plan.warnings,
            "Experimental Silver Points transfer: reviewed early fair world-save families only. "
            "Cat Food, prizes, household state and other fair history remain target-owned.",
            "Fair history bytes 54/55 remain from the template: "
            f"source {bytes(source_state['fair_history']).hex(' ')}, "
            f"template {bytes(target_state['fair_history']).hex(' ')}. "
            "This profile does not carry the source's trial choices.",
        ),
    )


def _guard_failure(
    plan: ConversionPlan,
    source: ChronoTriggerIr,
    target: object,
    profile: CapabilityProfile,
) -> str | None:
    if profile.checkpoint_policy != "none" or any(
        profile.can_write(group) for group in ("checkpoint", "fair_history")
    ):
        return "Silver Points cannot be combined with checkpoint or cat/candy history writes"
    target_format = plan.meta.target_format
    source_format = "snes-raw" if target_format == "ds-raw" else "ds-raw"
    source_state = _reference(source, source_format)
    target_state = _reference(target, target_format)
    if source_state is None or target_state is None:
        return "Source and template must match reviewed early fair world-save families"
    assert isinstance(target, ChronoTriggerIr)
    for ir in (source, target):
        points = ir.canonical["resources"]["silver_points"]
        if type(points) is not int or not 0 <= points <= 200:
            return "Source and template Silver Points must be integers from 0 through 200"
    if source_state["household"] != target_state["household"]:
        return "Silver Points transfer requires matching cat count, prize flags and Cat Food"
    return _player_transfer_failure(plan, target, profile)


def _player_transfer_failure(
    plan: ConversionPlan,
    target: ChronoTriggerIr,
    profile: CapabilityProfile,
) -> str | None:
    if plan.blocked_field_groups or any(issue.severity == "error" for issue in plan.issues):
        return "Silver Points requires a successful ordinary player-state plan"
    if plan.losses or not any(write.field == "canonical.progress.timer" for write in plan.writes):
        return "Silver Points requires loss-free player transfer, including play time"
    return inventory_guard_failure(plan, target, profile) or coupled_state_guard_failure(plan)
