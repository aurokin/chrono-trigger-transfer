"""Party planner for Chrono Trigger."""

from __future__ import annotations

from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.adapters.ds import PARTY_OFFSET
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.common import (
    blocked_plan,
    exact_write_plan,
    planner_meta,
    preserve_target_plan,
)
from saveconv.games.chrono_trigger.planners.party_state import (
    active_party_writes,
    guard_party_reordering,
)
from saveconv.games.chrono_trigger.verified_party import PARTY_NAME_TO_ID


class PartyPlanner:
    """Plan active-party writes once DS roster ordering is verified."""

    field_group = "party"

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
        source_ir = source
        if not isinstance(source_ir, ChronoTriggerIr):
            raise TypeError("party planner expects ChronoTriggerIr source")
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
                reason="target profile does not allow party writes",
            )
        if source_ir.confidence.get("canonical.party.active") != "confirmed":
            return preserve_target_plan(
                meta,
                field_group=self.field_group,
                field="canonical.party.active",
                reason="source party ordering is not confirmed; preserve target/template values",
            )
        active_party = source_ir.canonical["party"]["active"]
        if len(active_party) > 3:
            return preserve_target_plan(
                meta,
                field_group=self.field_group,
                field="canonical.party.active",
                reason=(
                    "source party contains more than three active members; "
                    "preserve target/template values"
                ),
            )
        try:
            encoded_party = tuple(PARTY_NAME_TO_ID[name] for name in active_party)
        except KeyError:
            return preserve_target_plan(
                meta,
                field_group=self.field_group,
                field="canonical.party.active",
                reason=(
                    "source party contains an unmapped roster name; preserve target/template values"
                ),
            )
        preserved = guard_party_reordering(source_ir, target, meta)
        if preserved is not None:
            return preserved
        writes = active_party_writes(
            target, encoded_party, offset=PARTY_OFFSET, planner=self.field_group
        )
        return exact_write_plan(meta, field_group=self.field_group, writes=writes)
