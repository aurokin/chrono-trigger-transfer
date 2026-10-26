"""Names planner for Chrono Trigger."""

from __future__ import annotations

from dataclasses import replace
from typing import cast

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PlanLoss,
    PreservedTargetFeature,
    SidecarCapture,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.adapters.ds import EPOCH_NAME_OFFSET, NAME_OFFSET, NAME_STRIDE
from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.ds_names import NAME_FIELD_LENGTH, encode_name
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.common import (
    blocked_plan,
    planner_meta,
    preserve_target_plan,
)


class NamesPlanner:
    """Plan confirmed name-field writes."""

    field_group = "names"

    def build_plan(
        self,
        *,
        source: object,
        source_slot: int | None,
        target: object,
        target_slot: int | None,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
    ):
        del policy
        if not isinstance(source, ChronoTriggerIr):
            raise TypeError("names planner expects ChronoTriggerIr source")
        source_ir = source
        meta = planner_meta(
            source_format=source_ir.meta["source"]["format"],
            target_format=profile.target_format,
            target_profile=profile.profile_id,
            source_slot=source_slot,
            target_slot=target_slot,
        )
        if not profile.can_write(self.field_group):
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="target profile does not allow names writes",
            )
        names = source_ir.canonical["names"]
        character_names = cast(dict[str, str | None], names["characters"])
        if source_ir.confidence.get("canonical.names") != "confirmed":
            return preserve_target_plan(
                meta,
                field_group=self.field_group,
                field="canonical.names",
                reason="source names are not confirmed; preserve target/template values",
            )
        if names["epoch"] is None or any(character_names[name] is None for name in CHARACTER_NAMES):
            return preserve_target_plan(
                meta,
                field_group=self.field_group,
                field="canonical.names",
                reason="source names are incomplete; preserve target/template values",
            )
        writes = [
            PatchWrite(
                space="slot",
                field=f"canonical.names.characters.{name}",
                offset=NAME_OFFSET + index * NAME_STRIDE,
                length=NAME_FIELD_LENGTH,
                encoding="ds_name",
                planner=self.field_group,
                value_preview=character_names[name],
            )
            for index, name in enumerate(CHARACTER_NAMES)
        ]
        writes.append(
            PatchWrite(
                space="slot",
                field="canonical.names.epoch",
                offset=EPOCH_NAME_OFFSET,
                length=NAME_FIELD_LENGTH,
                encoding="ds_name",
                planner=self.field_group,
                value_preview=names["epoch"],
            )
        )
        accepted: list[PatchWrite] = []
        losses: list[PlanLoss] = []
        issues: list[PlanIssue] = []
        preserved: list[PreservedTargetFeature] = []
        captures: list[SidecarCapture] = []
        for write in writes:
            problem = _target_name_problem(source_ir, target, cast(str, write.value_preview))
            if problem is None:
                accepted.append(write)
                continue
            target_name = _target_name(target, write.field)
            accepted.extend(_retained_ds_writes(source_ir, target, write, target_name))
            reason = f"name cannot be represented in DS: {problem}; preserving target name"
            losses.append(
                PlanLoss(
                    field=write.field,
                    class_="lossy",
                    reason=reason,
                    source_value=write.value_preview,
                    written_value=target_name,
                )
            )
            if target_name is not None:
                captures.append(
                    SidecarCapture(write.field, cast(str, write.value_preview), target_name, reason)
                )
            issues.append(
                PlanIssue(
                    field_group=self.field_group,
                    field=write.field,
                    classification="lossy",
                    severity="warning",
                    message=reason,
                    default_action="preserve_target",
                )
            )
            preserved.append(
                PreservedTargetFeature(
                    field=write.field,
                    class_="preserve_target",
                    reason=reason,
                )
            )
        return ConversionPlan(
            meta=meta,
            owned_field_groups=((self.field_group,) if accepted else ()),
            writes=tuple(accepted),
            losses=tuple(losses),
            issues=tuple(issues),
            preserved_target_features=tuple(preserved),
            sidecar_captures=tuple(captures),
        )


def _ds_name_problem(name: str) -> str | None:
    try:
        encoded = encode_name(name)
    except UnicodeEncodeError:
        return "unsupported Shift_JIS character"
    # Keep the SNES-to-DS representability policy unchanged. Longer native DS
    # originals return through sidecar restoration into the full 16-byte write.
    if len(encoded) > 10:
        return f"encoded name exceeds 10 bytes ({len(encoded)})"
    return None


def _target_name(target: object, field: str) -> str | None:
    if not isinstance(target, ChronoTriggerIr):
        return None
    names = target.canonical["names"]
    if field == "canonical.names.epoch":
        return names["epoch"]
    return cast(dict[str, str | None], names["characters"])[field.rsplit(".", 1)[1]]


def _target_name_problem(source: ChronoTriggerIr, target: object, name: str) -> str | None:
    if (
        source.meta["source"]["region"] == "Japan"
        and not name.isascii()
        and isinstance(target, ChronoTriggerIr)
        and target.meta["source"]["region"] != "Japan"
    ):
        return "Japanese SFC name retained for an exact return; DS destination is not Japan"
    return _ds_name_problem(name)


def _retained_ds_writes(
    source: ChronoTriggerIr, target: object, write: PatchWrite, name: str | None
) -> tuple[PatchWrite, ...]:
    # A bound DS original needs an owned name write even when JP->USA keeps a fallback.
    if source.meta["source"]["region"] != "Japan" or name is None:
        return ()
    assert isinstance(target, ChronoTriggerIr)
    if target.confidence.get("canonical.names") != "confirmed":
        return ()
    return (replace(write, value_preview=name),)
