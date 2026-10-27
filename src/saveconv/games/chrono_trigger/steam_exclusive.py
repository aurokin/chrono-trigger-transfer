"""Bound sidecar policies for fields with no portable slot counterpart."""

from saveconv.core.sidecars.document import SidecarError
from saveconv.games.chrono_trigger.planners.ds_cycle import PROGRESS_REGIONS
from saveconv.games.chrono_trigger.steam_masks import merge_mask


def ds_exclusive_values(original: bytes, output: bytes) -> dict[int, int]:
    """Restore captured Arena state, freezing training over the Steam leg."""
    masks = PROGRESS_REGIONS["arena"]
    values = {
        offset: merge_mask(original[offset], output[offset], mask) for offset, mask in masks.items()
    }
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
