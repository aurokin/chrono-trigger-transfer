from __future__ import annotations

from saveconv.core.plans.conversion_plan import PatchWrite
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.planners.vehicles import GROUP_FIELD, vehicle_writes

# A late SNES block: walking, Epoch with wings parked on 2300 A.D. (0x1F2) at (0x170,
# 0x2F8), the unused third record empty, Dactyls present at (0x188, 0x2C8).
_LATE = bytes.fromhex("00 00 70 01 f8 02 a0 00 00 00 00 00 88 01 c8 02 80 f2 01")
# Every native pre-Epoch SNES save holds this block.
_EARLY_SNES = bytes.fromhex("00 00 a0 00 a0 01 00 00 00 00 00 00 00 00 00 00 00 00 00")


def _snes(block: bytes) -> bytes:
    slot = bytearray(snes.SLOT_SIZE)
    slot[0x803:0x816] = block
    return bytes(slot)


def _ds(**at: bytes) -> bytes:
    slot = bytearray(ds.SLOT_SIZE)
    slot[0x2060:0x2064] = bytes.fromhex("70 02 a0 01")  # the DS pre-Epoch default
    for offset, data in at.items():
        start = int(offset[1:], 16)
        slot[start : start + len(data)] = data
    return bytes(slot)


def _applied(template: bytes, writes: list[PatchWrite]) -> bytes:
    out = bytearray(template)
    for write in writes:
        assert isinstance(write.value_preview, int)
        out[write.offset : write.offset + write.length] = write.value_preview.to_bytes(
            write.length, "little"
        )
    return bytes(out)


def test_a_snes_epoch_moves_into_the_ds_layout_with_its_padding() -> None:
    template = _ds()
    out = _applied(template, vehicle_writes(_snes(_LATE), "snes-raw", template, "ds-raw", "g"))

    assert out[0x204C:0x204E] == bytes(2)
    assert out[0x2060:0x2074] == bytes.fromhex(
        "70 01 f8 02 a0 00 00 00 00 00 00 00 88 01 c8 02 80 00 f2 01"
    )
    assert out[0x205E] == 0


def test_a_riding_state_sets_the_ds_vehicle_selector() -> None:
    block = bytes((2, 2)) + _LATE[2:]
    template = _ds()
    out = _applied(template, vehicle_writes(_snes(block), "snes-raw", template, "ds-raw", "g"))

    assert (out[0x204C], out[0x204D], out[0x205E]) == (2, 2, 2)


def test_an_absent_epoch_clears_the_flags_and_keeps_the_unused_position() -> None:
    # A late DS template, early SNES source: the Epoch must disappear, and its position,
    # which the game reads only while the Epoch exists, stays the template's.
    template = _ds(x2060=_LATE[2:7], x206C=_LATE[12:17], x2072=_LATE[17:19])
    writes = vehicle_writes(_snes(_EARLY_SNES), "snes-raw", template, "ds-raw", "g")
    out = _applied(template, writes)

    assert {write.field.removeprefix(f"{GROUP_FIELD}.") for write in writes} == {
        "epoch.flags",
        "dactyl.flags",
    }
    assert (out[0x2064], out[0x2070]) == (0, 0)
    assert out[0x2060:0x2064] == _LATE[2:6]


def test_a_ds_epoch_moves_into_the_snes_block() -> None:
    source = _ds(
        x204C=bytes((2, 2)),
        x205E=bytes((2,)),
        x2060=_LATE[2:7],
        x206C=_LATE[12:17],
        x2072=_LATE[17:19],
    )
    template = _snes(_EARLY_SNES)
    out = _applied(template, vehicle_writes(source, "ds-raw", template, "snes-raw", "g"))

    assert out[0x803:0x816] == bytes((2, 2)) + _LATE[2:]
