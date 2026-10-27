"""Internal Steam -> DS entry point, absent from CLI/browser/profile registries."""

from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.games.chrono_trigger.adapters.ds import DsSaveAdapter
from saveconv.games.chrono_trigger.adapters.steam import SteamPayloadAdapter
from saveconv.games.chrono_trigger.planners.steam_early import plan_ds_to_steam
from saveconv.games.chrono_trigger.planners.steam_to_ds import plan_steam_to_ds
from saveconv.games.chrono_trigger.steam_cycle import require_first_cycle
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter


def convert_steam_to_ds(
    source_payload: bytes,
    template: bytes,
    source_slot: int = 0,
    target_slot: int = 0,
) -> tuple[ConversionPlan, bytes]:
    """Return an explicit plan and one patched DS file, without container or file I/O."""
    source = SteamPayloadAdapter().parse(source_payload)
    plan = plan_steam_to_ds(source, source_slot, target_slot)
    target = DsSaveAdapter().parse(template).slots[target_slot].data
    require_first_cycle(target, "ds-raw")
    output = DsSlotWriter().apply_plan(template, plan)
    # The forward gate checks Steam events/vehicles and the encoded DS gear,
    # inventory, names, roster, techs and save kind before any output is returned.
    plan_ds_to_steam(DsSaveAdapter().parse(output), source, target_slot, source_slot)
    return plan, output
