"""Bounded DS -> Steam entry point used by the experimental CLI, without file I/O."""

from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.games.chrono_trigger.adapters.ds import DsSaveAdapter
from saveconv.games.chrono_trigger.adapters.steam import SteamPayloadAdapter
from saveconv.games.chrono_trigger.planners.steam_early import plan_ds_to_steam
from saveconv.games.chrono_trigger.writers.steam_payload_writer import SteamPayloadWriter


def convert_ds_to_steam(
    source: bytes,
    template_payload: bytes,
    source_slot: int = 0,
    target_slot: int = 0,
) -> tuple[ConversionPlan, bytes]:
    """Return the reviewable plan and one patched logical slot, without file I/O."""
    ds = DsSaveAdapter().parse(source)
    steam = SteamPayloadAdapter().parse(template_payload)
    plan = plan_ds_to_steam(ds, steam, source_slot, target_slot)
    return plan, SteamPayloadWriter().apply_plan(template_payload, plan)
