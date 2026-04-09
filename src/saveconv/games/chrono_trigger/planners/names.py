"""Names planner for Chrono Trigger."""

from __future__ import annotations

from typing import cast

from saveconv.core.plans.conversion_plan import PatchWrite
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.adapters.ds import EPOCH_NAME_OFFSET, NAME_OFFSET, NAME_STRIDE
from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.common import (
    blocked_plan,
    exact_write_plan,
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
        del target, policy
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
                length=10,
                encoding="shift_jis",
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
                length=10,
                encoding="shift_jis",
                planner=self.field_group,
                value_preview=names["epoch"],
            )
        )
        return exact_write_plan(meta, field_group=self.field_group, writes=tuple(writes))
