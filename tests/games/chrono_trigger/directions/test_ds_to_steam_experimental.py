"""Early continuation and refusal contracts, using generated public records."""

from dataclasses import replace

import pytest

from games.chrono_trigger.adapters.test_steam import ADAPTER, WRITER, generated_payload, plan
from games.chrono_trigger.synthetic import ds_slot
from saveconv.core.plans.conversion_plan import PatchWrite
from saveconv.games.chrono_trigger.adapters import ds
from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.directions.ds_to_steam_experimental import convert_ds_to_steam
from saveconv.games.chrono_trigger.ds_names import encode_name
from saveconv.games.chrono_trigger.planners.steam_early import plan_ds_to_steam
from saveconv.games.chrono_trigger.steam_story import STORY_PROFILE


def source_slot() -> bytearray:
    slot = ds_slot()
    slot[0x228] = 0x15
    slot[0xD54:0xD56] = bytes(2)
    slot[0x327] = 0x10
    slot[0x428:0x42D] = b"\xf1\x01\x19\x23\x02"
    slot[0xD38:0xD41] = bytes((0, 2, 4, 1, 0x80, 0x80, 0x80, 0x80, 0x80))
    slot[0xD41] = 0xE8
    slot[0x204A] = 5
    slot[0x2052:0x2056] = b"\xc8\x00\x18\x01"
    slot[0xD44:0xD48] = (419).to_bytes(4, "little")
    slot[0xD4C:0xD50] = (3457).to_bytes(4, "little")
    slot[0x2138] = 2
    slot[0x2166] = 1
    slot[0x6FC:0x700] = b"\x01\x00\x01\x00"
    slot[0xB08:0xB0C] = b"\x01\x40\x12\x00"
    slot[0xBB4:0xBB8] = b"\x07\x50\x01\x00"
    for i, name in enumerate((*CHARACTER_NAMES, "Epoch")):
        offset = 0xC98 + i * 16
        slot[offset : offset + 16] = encode_name(name).ljust(16, b"\0")
    for i in range(7):
        start = 0x45C + i * 96
        slot[start] = i
        slot[start + 8 : start + 12] = b"\x46\x00\x46\x00"
        slot[start + 12 : start + 16] = b"\x08\x00\x08\x00"
        slot[start + 16 : start + 18] = b"\x46\x00"
        slot[start + 0x34 : start + 0x3A] = b"\x00\x10\x00\x20\x00\x30"
    return slot


def source(slot: bytes | bytearray | None = None) -> bytes:
    raw = bytearray(ds.MIN_FILE_SIZE)
    raw[4 : 4 + len(ds.FILE_HEADER_MARKER_BYTES)] = ds.FILE_HEADER_MARKER_BYTES
    raw[ds.SLOT_BASE : ds.SLOT_BASE + ds.SLOT_SIZE] = source_slot() if slot is None else slot
    return ds.write_ds_slot_checksum(bytes(raw), 0)


def template(epoch: str = "Epoch") -> bytes:
    raw = bytearray(generated_payload(epoch))
    delta = ADAPTER.parse(bytes(raw)).delta
    raw[0x201:0x401] = bytes(512)
    raw[0x201] = 8
    raw[0xB1D + delta] = raw[0xB21 + delta] = 0
    raw[0x1E0C + delta : 0x1E36 + delta] = bytes(0x2A)
    raw[0x1E66 + delta : 0x1EB6 + delta] = bytes(80)
    return bytes(raw)


def test_transfers_story_bag_stats_and_preserves_every_unowned_byte() -> None:
    before = template()
    conversion, after = convert_ds_to_steam(source(), before, target_slot=20)
    assert conversion.meta.target_slot == 20
    assert after[0x201] == 0x15 and after[0x300] == 0x10
    assert after[0x401:0x406] == b"\xf1\x01\x19\x23\x02"
    assert after[0x9A1:0x9A4] == b"\x01\x40\x12"
    assert after[0xA22:0xA25] == b"\x07\x50\x01"
    assert after[0x1E75] == 2 and after[0x1EA3] == 1
    ir = ADAPTER.extract_ir(ADAPTER.parse(after))
    assert ir.canonical["party"]["active"] == ["Crono", "Lucca", "Frog"]
    assert ir.canonical["resources"]["gold"] == 419
    assert ir.canonical["characters"]["Crono"].get("current_hp") == 70
    owned = {
        i for write in conversion.writes for i in range(write.offset, write.offset + write.length)
    }
    assert all(a == b for i, (a, b) in enumerate(zip(before, after, strict=True)) if i not in owned)
    assert after[0xB1D] == before[0xB1D] == 0
    assert after[0xB21] == before[0xB21] == 0


def test_save_point_field_keeps_field_loader_and_script_latch() -> None:
    slot = source_slot()
    slot[0x428:0x42A] = b"\x18\x00"
    slot[0x3F7] = 0x80
    slot[0x204A] = 3
    slot[0x2050] = 2
    slot[0x2129] = 0x80
    target = bytearray(template())
    target[1:0x201] = slot[0x28:0x228]
    _, after = convert_ds_to_steam(source(slot), bytes(target))
    assert after[0x1E0C] == 3 and after[0x1E12] == 2 and after[0x1E66] == 0x80


@pytest.mark.parametrize(
    "offset,value,message",
    [
        (0x228, 0x22, "early first-cycle"),
        (0x3F7, 0x10, "cycle marker"),
        (0x423, 0x45, "cycle marker"),
        (0x204C, 2, "Vehicle"),
        (0x2064, 0x80, "Vehicle"),
        (0x475, 100, "level"),
        (0x490, 0x31, "equipment"),
        (0x4A0, 1, "Incoherent"),
        (0x466, 71, "HP/MP"),
        (0x6FE, 100, "inventory"),
        (0x6FF, 1, "inventory"),
        (0xBB7, 1, "flags"),
    ],
)
def test_refuses_unowned_or_incoherent_source(offset: int, value: int, message: str) -> None:
    slot = source_slot()
    slot[offset] = value
    with pytest.raises(ValueError, match=message):
        convert_ds_to_steam(source(slot), template())


def test_refuses_field_off_savepoint_and_invalid_checksum_or_indices() -> None:
    slot = source_slot()
    slot[0x428:0x42A] = b"\x18\x00"
    with pytest.raises(ValueError, match="save kind"):
        convert_ds_to_steam(source(slot), template())
    damaged = bytearray(source())
    damaged[ds.SLOT_BASE + 0xD44] ^= 1
    with pytest.raises(ValueError, match="checksum"):
        convert_ds_to_steam(bytes(damaged), template())
    for source_index, target_index in ((-1, 0), (3, 0), (0, -1), (0, 21)):
        with pytest.raises(ValueError, match="slot index"):
            convert_ds_to_steam(source(), template(), source_index, target_index)


@pytest.mark.parametrize("name", ["", "あ"])
def test_refuses_unproved_name_encodings(name: str) -> None:
    slot = source_slot()
    slot[0xC98:0xCA8] = encode_name(name).ljust(16, b"\0")
    with pytest.raises(ValueError, match="ASCII names"):
        convert_ds_to_steam(source(slot), template())


@pytest.mark.parametrize("name", ["Cr\non", "Cr\ton", "Cr\x7fon", "Renamed"])
def test_forward_names_use_the_same_printable_six_character_domain_as_reverse(name: str) -> None:
    slot = source_slot()
    slot[0xD08:0xD18] = encode_name(name).ljust(16, b"\0")
    with pytest.raises(ValueError, match="printable ASCII names of at most six"):
        convert_ds_to_steam(source(slot), template(name))


def test_refuses_changed_individual_name_lengths_and_resource_overflow() -> None:
    with pytest.raises(ValueError, match="byte length"):
        convert_ds_to_steam(source(), template("Renamed"))
    slot = source_slot()
    slot[0xD4C:0xD50] = (0x1000000).to_bytes(4, "little")
    with pytest.raises(ValueError, match="in-range"):
        convert_ds_to_steam(source(slot), template())


def test_forward_refuses_an_active_arena_steam_template() -> None:
    target = bytearray(template())
    target[0x401:0x403] = (0x29B).to_bytes(2, "little")
    with pytest.raises(ValueError, match="Steam Arena location is not owned"):
        convert_ds_to_steam(source(), bytes(target))


def test_story_writer_requires_its_separate_marker_and_ownership() -> None:
    write = PatchWrite("slot", "native.events.0", 0x201, 1, "u8le", "test", 8)
    with pytest.raises(ValueError, match="outside enumerated"):
        WRITER.apply_plan(template(), plan(write))
    conversion = plan_ds_to_steam(ds.DsSaveAdapter().parse(source()), ADAPTER.parse(template()))
    with pytest.raises(ValueError, match="early-story ownership"):
        WRITER.apply_plan(
            template(), replace(conversion, owned_field_groups=conversion.owned_field_groups[:1])
        )
    assert conversion.meta.target_profile == STORY_PROFILE


@pytest.mark.parametrize(
    "offset,value,message",
    [
        (0xD39, 0, "party"),
        (0xD38, 0x7F, "party"),
        (0xD41, 0, "party"),
        (0xC68, 1, "Tech counts"),
        (0x205E, 2, "Vehicle"),
        (0x3F7, 0x80, "locals differ"),
    ],
)
def test_refuses_uncoupled_party_techs_and_unowned_field_state(
    offset: int,
    value: int,
    message: str,
) -> None:
    slot = source_slot()
    slot[offset] = value
    if offset == 0x3F7:
        slot[0x428:0x42A] = b"\x18\x00"
    with pytest.raises(ValueError, match=message):
        convert_ds_to_steam(source(slot), template())
