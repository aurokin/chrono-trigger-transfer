"""Limit active-party writes to changes that preserve template roster membership."""

from __future__ import annotations

from typing import Final, cast

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PlanLoss,
    PlanMeta,
    PreservedTargetFeature,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.verified_party import PARTY_ID_TO_NAME, PARTY_INACTIVE_IDS

# The reasons ``guard_party_reordering`` preserves the target party for; the story crossing
# matches the membership reason exactly when it strips the loss of Robo's join.
UNCONFIRMED_TARGET_REASON: Final[str] = (
    "decoded, confirmed target party is required for safe active-party reordering"
)
MEMBERSHIP_REASON: Final[str] = (
    "active party membership differs or contains duplicates; preserve target "
    "because reserve roster and joined flags are not owned"
)
UNKNOWN_POSITIONS_REASON: Final[str] = (
    "confirmed native target party positions are required to preserve inactive IDs"
)


def _native_party_ids(raw: object) -> list[int] | None:
    if not isinstance(raw, list):
        return None
    values = cast(list[object], raw)
    if len(values) != 3:
        return None
    ids: list[int] = []
    for value in values:
        if type(value) is not int or value not in PARTY_ID_TO_NAME.keys() | PARTY_INACTIVE_IDS:
            return None
        ids.append(value)
    return ids


def target_active_party_indices(target: ChronoTriggerIr) -> tuple[int, ...] | None:
    """Retain native inactive identities and holes; sparse parties need raw positions."""

    active = target.canonical["party"]["active"]
    raw = target.native["source"]["format_specific"].get("party_ids")
    if raw is None:
        return (0, 1, 2) if len(active) == 3 else None
    ids = _native_party_ids(raw)
    if ids is None:
        return None
    indices = tuple(index for index, value in enumerate(ids) if value in PARTY_ID_TO_NAME)
    if [PARTY_ID_TO_NAME[ids[index]] for index in indices] != active:
        return None
    return indices


def active_party_writes(
    target: object, encoded_party: tuple[int, ...], *, offset: int, planner: str
) -> tuple[PatchWrite, ...]:
    """Place an already guarded reorder into the template's active positions."""

    assert isinstance(target, ChronoTriggerIr)
    indices = target_active_party_indices(target)
    assert indices is not None
    return tuple(
        PatchWrite(
            space="slot",
            field=f"canonical.party.active[{index}]",
            offset=offset + index,
            length=1,
            encoding="u8",
            planner=planner,
            value_preview=value,
        )
        for index, value in zip(indices, encoded_party, strict=True)
    )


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
        reason = UNCONFIRMED_TARGET_REASON
    else:
        target_party = target.canonical["party"]["active"]
        if (
            len(set(source_party)) != len(source_party)
            or len(set(target_party)) != len(target_party)
            or set(source_party) != set(target_party)
        ):
            reason = MEMBERSHIP_REASON
        elif target_active_party_indices(target) is None:
            reason = UNKNOWN_POSITIONS_REASON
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
