"""Bound sidecar policies for fields with no portable slot counterpart."""

from dataclasses import replace

from saveconv.core.plans.conversion_plan import PatchWrite
from saveconv.core.sidecars.document import SidecarError
from saveconv.games.chrono_trigger.planners.ds_cycle import PROGRESS_REGIONS
from saveconv.games.chrono_trigger.steam_layout import INVENTORY
from saveconv.games.chrono_trigger.steam_masks import merge_mask
from saveconv.games.chrono_trigger.steam_tables import ARENA_ITEMS


def arena_inventory_values(original: bytes, output: bytes) -> dict[int, int]:
    """Restore captured consumables into free bag entries, retaining played items.

    Steam cannot acquire Arena items, so their captured counts stay frozen. A
    full bag refuses rather than overwriting an ordinary item gained during play.
    """
    return _arena_values(original, output, range(0xB08, 0xBB4, 4), 4)


def _arena_values(original: bytes, output: bytes, starts: range, stride: int) -> dict[int, int]:
    free = [start for start in starts if not any(output[start : start + stride])]
    values: dict[int, int] = {}
    for start in starts:
        item = int.from_bytes(original[start : start + 2], "little")
        if item not in ARENA_ITEMS:
            continue
        if not free:
            raise SidecarError("No free consumable entry for captured Arena item")
        target = start if start in free else free[0]
        free.remove(target)
        values.update(enumerate(original[start : start + stride], target))
    return values


def steam_arena_writes(
    writes: tuple[PatchWrite, ...], original: bytes, output: bytes
) -> tuple[PatchWrite, ...]:
    """Restore frozen Steam Arena counts using existing inventory field boundaries."""
    _, start, count = next(row for row in INVENTORY if row[0] == "consumable")
    values = _arena_values(original, output, range(start, start + 3 * count, 3), 3)
    restored = bytearray(output)
    for offset, value in values.items():
        restored[offset] = value
    return tuple(
        replace(
            write,
            value_preview=int.from_bytes(
                restored[write.offset : write.offset + write.length], "little"
            ),
        )
        if any(i in values for i in range(write.offset, write.offset + write.length))
        else write
        for write in writes
    )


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
