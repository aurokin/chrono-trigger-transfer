"""Keep DS-only gear that a SNES conversion would take off the DS template's characters.

A SNES source can never wear DS-only gear, so writing its loadouts over a DS template
replaces any DS-only item the template's characters wear. Like the template's own DS-only
bag items, that gear stays in the save: it moves into the DS bag. Run this after sidecar
restoration, so gear the sidecar re-equips is not also put in the bag.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final, cast

from saveconv.core.plans.conversion_plan import ConversionPlan, PlanLoss
from saveconv.games.chrono_trigger.inventory_state import ds_exclusive
from saveconv.games.chrono_trigger.ir import CharacterCanonicalDict, ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.ds_bag import place

DISPLACED_REASON: Final[str] = "DS-only gear the template wore has no free DS bag entry"
_PREFIX: Final[str] = "canonical.characters."


def keep_displaced_gear(plan: ConversionPlan, template: ChronoTriggerIr) -> ConversionPlan:
    """Move each DS-only item a planned equipment write replaces into the DS bag, or report
    it as a loss when the plan does not write that bag category or it is full."""

    writes = plan.writes
    losses: list[PlanLoss] = []
    for write in plan.writes:
        name, _, slot = write.field.removeprefix(_PREFIX).partition(".equipment.")
        if not write.field.startswith(_PREFIX) or not slot:
            continue
        character = cast(CharacterCanonicalDict, template.canonical["characters"].get(name, {}))
        worn = character.get("equipment", {}).get(slot)
        if worn is None or worn == write.value_preview or not ds_exclusive(worn, slot):
            continue
        writes, placement = place(writes, worn, 1, stack=True)
        if placement not in ("placed", "stacked"):
            losses.append(
                PlanLoss(
                    field=f"canonical.inventory.ds_only[0x{worn:04X}]",
                    class_="lossy",
                    reason=DISPLACED_REASON,
                    source_value=worn,
                )
            )
    return replace(plan, writes=writes, losses=plan.losses + tuple(losses))
