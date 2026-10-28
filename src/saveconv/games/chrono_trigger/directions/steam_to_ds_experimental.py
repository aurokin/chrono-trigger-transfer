"""Internal Steam -> DS entry point, absent from CLI/browser/profile registries."""

from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.games.chrono_trigger.adapters.ds import DsSaveAdapter
from saveconv.games.chrono_trigger.adapters.steam import SteamPayloadAdapter
from saveconv.games.chrono_trigger.planners.steam_early import plan_ds_to_steam
from saveconv.games.chrono_trigger.planners.steam_to_ds import plan_steam_to_ds
from saveconv.games.chrono_trigger.steam_common import SteamCommon
from saveconv.games.chrono_trigger.steam_cycle import apply_ds_title, require_supported_cycle
from saveconv.games.chrono_trigger.steam_masks import require_port_state
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter


def convert_steam_to_ds(
    source_payload: bytes,
    template: bytes,
    source_slot: int = 0,
    target_slot: int = 0,
    *,
    source_common: SteamCommon | None = None,
) -> tuple[ConversionPlan, bytes]:
    """Return an explicit plan and one patched DS file, without container or file I/O."""
    if not 0 <= source_slot < 21 or not 0 <= target_slot < 3:
        raise ValueError("Invalid Steam or DS slot index")
    source = SteamPayloadAdapter().parse(source_payload)
    target = DsSaveAdapter().parse(template).slots[target_slot].data
    plan = plan_steam_to_ds(source, source_slot, target_slot, template=target)
    require_supported_cycle(source.data, SteamPayloadAdapter.format_id, source.delta)
    require_supported_cycle(target, "ds-raw")
    require_port_state(target, source.data, source.delta)
    plan = apply_ds_title(plan, source.data, template, common=source_common)
    output = DsSlotWriter().apply_plan(template, plan)
    # The forward gate checks Steam events/vehicles and the encoded DS gear,
    # inventory, names, roster, techs and save kind before any output is returned.
    plan_ds_to_steam(DsSaveAdapter().parse(output), source, target_slot, source_slot)
    return plan, output
