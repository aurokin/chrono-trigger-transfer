"""Native record headers and valid initial levels for synthetic test saves."""

from saveconv.games.chrono_trigger.adapters import ds, snes


def ds_slot() -> bytearray:
    slot = bytearray(ds.SLOT_SIZE)
    slot[ds.SLOT_MARKER_OFFSET : ds.RECORD_LENGTH_OFFSET] = ds.SLOT_MARKER_BYTES
    slot[ds.RECORD_LENGTH_OFFSET : ds.RECORD_LENGTH_OFFSET + 4] = ds.SLOT_SIZE.to_bytes(4, "little")
    for index in range(7):
        slot[ds.STATUS_BLOCK_OFFSET + index * ds.STATUS_BLOCK_SIZE + ds.CHAR_LEVEL_OFFSET] = 1
    return slot


def snes_slot() -> bytearray:
    slot = bytearray(snes.SLOT_SIZE)
    for index in range(7):
        slot[snes.CHARACTER_BLOCK_OFFSET + index * snes.CHARACTER_BLOCK_SIZE + 0x12] = 1
    return slot


def initialize_save(raw: bytearray, fmt: str) -> None:
    """Initialize synthetic slots before the fixture supplies its actual field values."""

    for index in range(3):
        if fmt == "ds-raw":
            start = ds.ds_abs(index, 0)
            slot = ds_slot()
            raw[start + 4 : start + 0x28] = slot[4:0x28]
            for character in range(7):
                raw[start + ds.STATUS_BLOCK_OFFSET + character * ds.STATUS_BLOCK_SIZE + 0x19] = 1
        else:
            start = index * snes.SLOT_SIZE
            for character in range(7):
                offset = start + snes.CHARACTER_BLOCK_OFFSET + character * snes.CHARACTER_BLOCK_SIZE
                raw[offset + 0x12] = 1
