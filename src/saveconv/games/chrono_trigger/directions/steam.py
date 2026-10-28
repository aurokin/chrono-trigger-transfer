"""CLI orchestration over the bounded DS/Steam planners and restoration policy."""

from dataclasses import dataclass, replace

from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.core.sidecars.document import SidecarDocument
from saveconv.games.chrono_trigger.adapters import ds
from saveconv.games.chrono_trigger.directions.ds_to_steam_experimental import convert_ds_to_steam
from saveconv.games.chrono_trigger.directions.steam_to_ds_experimental import convert_steam_to_ds
from saveconv.games.chrono_trigger.planners.steam_to_ds import PROFILE as DS_PROFILE
from saveconv.games.chrono_trigger.steam_played_return import (
    capture_played_return,
    restore_played_return,
)
from saveconv.games.chrono_trigger.steam_sidecar import capture_exact_return, restore_exact_return
from saveconv.games.chrono_trigger.steam_story import STORY_PROFILE


@dataclass(frozen=True, slots=True)
class SteamExecution:
    plan: ConversionPlan
    output: bytes
    sidecar: SidecarDocument | None


def execute(
    source: bytes,
    template: bytes,
    *,
    to_steam: bool,
    ds_slot: int,
    steam_slot: int,
    sidecar: SidecarDocument | None = None,
    capture: bool = True,
) -> SteamExecution:
    """Convert logical Steam/raw DS bytes; only the selected DS record is replaced.

    Experimental functions remain the authority for admission. Restoration uses
    their existing snapshot/played-value contracts rather than the SNES policy.
    """
    if not 0 <= ds_slot < 3 or not 0 <= steam_slot < 20:
        raise ValueError("DS slot must be 0..2 and Steam manual slot 0..19")
    ds_raw = source if to_steam else template
    ds_record = ds.DsSaveAdapter().parse(ds_raw).slots[ds_slot].data
    original = ds_record if to_steam else source
    target = template if to_steam else ds_record
    source_slot, target_slot = (ds_slot, steam_slot) if to_steam else (steam_slot, ds_slot)
    exact_return = False
    if sidecar is not None:
        restore = restore_exact_return if len(sidecar.entries) == 1 else restore_played_return
        plan, output_record = restore(
            sidecar, original, target, source_slot=source_slot, target_slot=target_slot
        )
        exact_return = plan.meta.target_profile == "steam_exact_return_experimental"
        # Exact recovery uses its own profile; the next export still binds to the
        # ordinary direction identity used by the existing restoration contract.
        plan = replace(
            plan, meta=replace(plan.meta, target_profile=STORY_PROFILE if to_steam else DS_PROFILE)
        )
        if to_steam:
            output = output_record
        else:
            patched = bytearray(template)
            start = ds.ds_abs(ds_slot, 0)
            patched[start : start + ds.SLOT_SIZE] = output_record
            output = bytes(patched)
    elif to_steam:
        plan, output = convert_ds_to_steam(source, template, ds_slot, steam_slot)
        output_record = output
    else:
        plan, output = convert_steam_to_ds(source, template, steam_slot, ds_slot)
        output_record = ds.DsSaveAdapter().parse(output).slots[ds_slot].data
    capture_return = capture_exact_return if exact_return else capture_played_return
    captured = capture_return(plan, original, output_record) if capture else None
    if exact_return and capture:
        plan = replace(
            plan,
            warnings=(
                *plan.warnings,
                "Exact recovery sidecar supports an unchanged next export only; "
                "it cannot authorize restoration after further play",
            ),
        )
    return SteamExecution(plan, output, captured)
