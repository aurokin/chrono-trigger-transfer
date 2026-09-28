"""Opt-in transport of fingerprint-bound Cathedral checkpoints."""

from __future__ import annotations

from dataclasses import replace
from typing import Literal, cast

from saveconv.core.plans.conversion_plan import (
    BlockedFieldGroup,
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PreservedTargetFeature,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.games.chrono_trigger.checkpoint_state import (
    CATHEDRAL_CHECKPOINT_FINGERPRINTS,
    CathedralCheckpointState,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.player_state_guard import (
    coupled_state_guard_failure,
    inventory_guard_failure,
)

_REPLACED_FIELDS = (
    "canonical.party",
    "canonical.progress.position",
    "canonical.progress.story_state",
)
_Stage = Literal["pre", "post", "post_organ", "post_rescue"]


def apply_cathedral_checkpoint(
    plan: ConversionPlan,
    *,
    source: ChronoTriggerIr,
    target: object,
    profile: CapabilityProfile,
) -> ConversionPlan:
    """Add coupled checkpoint writes only after ordinary planners fully succeed.

    Failure is an error, not permission to write a partial ordinary conversion.
    Fingerprints bind all event, inventory, location, roster and opaque bytes to
    the inspected pre/post fixtures; only documented player fields vary.
    """

    if not profile.can_write("checkpoint"):
        return plan
    reason = _guard_failure(source, target, plan, profile)
    if reason is not None:
        return replace(
            plan,
            blocked_field_groups=(
                *plan.blocked_field_groups,
                BlockedFieldGroup(
                    group="checkpoint",
                    reason=reason,
                ),
            ),
            issues=(
                *plan.issues,
                PlanIssue(
                    field_group="checkpoint",
                    classification="blocked",
                    severity="error",
                    field="canonical.progress.story_state",
                    message=reason,
                    default_action="blocked",
                ),
            ),
        )

    stage = _source_stage(source, profile)
    state = cast(
        CathedralCheckpointState,
        source.native["source"]["format_specific"]["cathedral_checkpoint"],
    )
    writes = _checkpoint_writes(plan.meta.target_format, stage=stage, state=state)
    return replace(
        plan,
        owned_field_groups=tuple(dict.fromkeys((*plan.owned_field_groups, "party", "checkpoint"))),
        writes=tuple(w for w in plan.writes if not w.field.startswith(_REPLACED_FIELDS)) + writes,
        losses=tuple(loss for loss in plan.losses if not loss.field.startswith(_REPLACED_FIELDS)),
        issues=tuple(
            issue for issue in plan.issues if not (issue.field or "").startswith(_REPLACED_FIELDS)
        ),
        preserved_target_features=(
            *(
                feature
                for feature in plan.preserved_target_features
                if not feature.field.startswith(_REPLACED_FIELDS)
            ),
            PreservedTargetFeature(
                field="canonical.progress.story_state.other_flags",
                class_="preserve_target",
                reason=(
                    "Only the tested checkpoint counter and declared event bits transfer; "
                    "other event bits are preserved"
                ),
            ),
        ),
        warnings=(
            *plan.warnings,
            "Experimental Cathedral checkpoint: only the recorded US save family is supported; "
            "this does not establish general story or location transport.",
        ),
    )


def _source_stage(source: ChronoTriggerIr, profile: CapabilityProfile) -> _Stage:
    if profile.checkpoint_policy == "rescue":
        return "post_rescue"
    if _matches_reference(source, source.meta["source"]["format"], "post_organ"):
        return "post_organ"
    return "post"


def _matches_reference(ir: ChronoTriggerIr, format_id: str, stage: _Stage) -> bool:
    state = ir.native["source"]["format_specific"].get("cathedral_checkpoint")
    return (
        ir.meta["source"]["format"] == format_id
        and ir.meta["checksum_valid"] is True
        and isinstance(state, dict)
        and isinstance(cast(dict[str, object], state).get("queen_chamber_chest_open"), bool)
        and isinstance(cast(dict[str, object], state).get("queen_tower_chest_open"), bool)
        and isinstance(
            cast(dict[str, object], state).get("guardia_forest_power_tab_collected"), bool
        )
        and isinstance(cast(dict[str, object], state).get("hall_encounters_suppressed"), bool)
        and cast(dict[str, object], state).get("fingerprint_sha256")
        in _reference_fingerprints(format_id, stage)
    )


def _reference_fingerprints(format_id: str, stage: _Stage) -> set[str]:
    names = {
        "pre": ("pre",),
        "post": ("post",),
        "post_organ": (
            ("post_organ", "post_organ_return")
            if format_id == "snes-raw"
            else ("post_organ", "post_organ_treasure_return")
        ),
        "post_rescue": (
            ("post_rescue", "post_rescue_return") if format_id == "ds-raw" else ("post_rescue",)
        ),
    }[stage]
    return {
        value
        for name, value in CATHEDRAL_CHECKPOINT_FINGERPRINTS[format_id].items()
        if name in names
    }


def _guard_failure(
    source: ChronoTriggerIr,
    target: object,
    plan: ConversionPlan,
    profile: CapabilityProfile,
) -> str | None:
    if profile.checkpoint_policy not in ("cathedral", "rescue"):
        return "Checkpoint ownership requires an explicit supported checkpoint policy"
    target_format = plan.meta.target_format
    if target_format not in ("snes-raw", "ds-raw"):
        return "Cathedral checkpoint requires a SNES or DS target"
    source_format = "snes-raw" if target_format == "ds-raw" else "ds-raw"
    stages: tuple[_Stage, ...] = (
        ("post_rescue",) if profile.checkpoint_policy == "rescue" else ("post", "post_organ")
    )
    if not any(_matches_reference(source, source_format, stage) for stage in stages):
        return "Source does not match a recorded family for the selected checkpoint policy"
    if not isinstance(target, ChronoTriggerIr) or not _matches_reference(
        target, target_format, "pre"
    ):
        return "Template does not match the recorded pre-Frog checkpoint family"

    inventory_failure = inventory_guard_failure(plan, target, profile)
    if inventory_failure is not None:
        return inventory_failure

    return coupled_state_guard_failure(plan)


def _checkpoint_writes(
    target_format: str, *, stage: _Stage, state: CathedralCheckpointState
) -> tuple[PatchWrite, ...]:
    story, roster, joined, xy = (
        (0x228, 0xD38, 0xD41, 0x42A) if target_format == "ds-raw" else (0x603, 0x580, 0x5AF, 0x5F5)
    )
    rescue = stage == "post_rescue"
    # The reference fingerprints bind these exact target values. Rescue owns
    # A1&20, F3&08, FE&08 and FF&16; A1's preexisting 03 remains intact.
    values = [
        ("canonical.progress.story_state.counter", story, 0x1C if rescue else 0x15),
        # Both bound templates have 18/00 outside these two independently mapped
        # chest bits. Copy pickup state with the bag to avoid replaying treasure.
        (
            "canonical.progress.story_state.queen_chamber_chest",
            story + 4,
            0x18 | (0x40 if state["queen_chamber_chest_open"] else 0),
        ),
        (
            "canonical.progress.story_state.queen_tower_chest",
            story + 0x1E,
            8 if state["queen_tower_chest_open"] else 0,
        ),
        (
            "canonical.progress.story_state.cathedral_puzzle"
            if rescue
            else "canonical.progress.story_state.cathedral_organ_open",
            story + 0xFF,
            0x16 if rescue else 0x10 if stage == "post_organ" else 0,
        ),
        # The forest sparkle awards a permanent-stat consumable. Both templates
        # have no other bits set here; its availability travels with bag/stats.
        (
            "canonical.progress.story_state.guardia_forest_power_tab",
            story + 0x1D3,
            8 if state["guardia_forest_power_tab_collected"] else 0,
        ),
        ("canonical.party.joined_mask", joined, 0xE8),
        ("canonical.progress.position.x", xy, 35 if rescue else 25),
        ("canonical.progress.position.y", xy + 1, 26 if rescue else 35),
        *(
            (f"canonical.party.roster[{index}]", roster + index, value)
            for index, value in enumerate(
                (0, 2, 0x84, 0x84, 1, 0x80, 0x80, 0x80, 0x80)
                if rescue
                else (0, 2, 4, 1, 0x80, 0x80, 0x80, 0x80, 0x80)
            )
        ),
    ]
    if rescue:
        values.extend(
            (
                ("canonical.progress.story_state.frog_farewell", story + 0xA1, 0x23),
                (
                    "canonical.progress.story_state.hall_encounter_latch",
                    story + 0xF3,
                    8 if state["hall_encounters_suppressed"] else 0,
                ),
                ("canonical.progress.story_state.east_conveyor", story + 0xFE, 0x08),
            )
        )
    return tuple(
        PatchWrite(
            space="slot",
            field=field,
            offset=offset,
            length=1,
            encoding="u8",
            planner="checkpoint",
            value_preview=value,
        )
        for field, offset, value in values
    )
