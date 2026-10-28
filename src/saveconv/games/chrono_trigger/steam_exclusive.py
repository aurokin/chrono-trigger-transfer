"""Bound sidecar policies for fields with no portable slot counterpart."""

from saveconv.core.sidecars.document import SidecarError
from saveconv.games.chrono_trigger.planners.ds_cycle import PROGRESS_REGIONS
from saveconv.games.chrono_trigger.steam_masks import merge_mask
from saveconv.games.chrono_trigger.steam_tables import ARENA_ITEMS


def arena_inventory_values(original: bytes, output: bytes) -> dict[int, int]:
    """Restore captured consumables into free bag entries, retaining played items.

    Steam cannot acquire Arena items, so their captured counts stay frozen. A
    full bag refuses rather than overwriting an ordinary item gained during play.
    """
    free = [start for start in range(0xB08, 0xBB4, 4) if not any(output[start : start + 4])]
    values: dict[int, int] = {}
    for start in range(0xB08, 0xBB4, 4):
        item = int.from_bytes(original[start : start + 2], "little")
        if item not in ARENA_ITEMS:
            continue
        if not free:
            raise SidecarError("No free consumable entry for captured Arena item")
        target = start if start in free else free[0]
        free.remove(target)
        values.update(enumerate(original[start : start + 4], target))
    return values


def ds_exclusive_values(original: bytes, output: bytes) -> dict[int, int]:
    """Restore captured Arena state, freezing training over the Steam leg."""
    masks = PROGRESS_REGIONS["arena"]
    values = {
        offset: merge_mask(original[offset], output[offset], mask) for offset, mask in masks.items()
    }
    values.update(arena_inventory_values(original, output))
    shift = int.from_bytes(output[0xD4C:0xD50], "little") - int.from_bytes(
        original[0xD4C:0xD50], "little"
    )
    for offset in (0x21E0, 0x21E4):
        timestamp = int.from_bytes(original[offset : offset + 4], "little")
        if not timestamp:
            continue
        shifted = timestamp + shift
        if not 0 <= shifted <= 0xFFFFFFFF:
            raise SidecarError("Arena training timestamp outside u32 after Steam clock shift")
        values.update(enumerate(shifted.to_bytes(4, "little"), offset))
    return values
