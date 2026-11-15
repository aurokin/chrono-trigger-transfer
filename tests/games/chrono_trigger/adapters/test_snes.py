from __future__ import annotations

from typing import Any, cast

import pytest

from saveconv.games.chrono_trigger.adapters.snes import (
    CAT_FOOD_OFFSET,
    CHARACTER_BLOCK_OFFSET,
    CHARACTER_BLOCK_SIZE,
    CHECKSUM_BASE,
    FILE_SIZE,
    GOLD_OFFSET,
    NAME_AREA_OFFSET,
    NAME_ENTRY_SIZE,
    PARTY_OFFSET,
    SAVE_COUNT_OFFSET,
    SILVER_POINTS_OFFSET,
    SLOT_SIZE,
    TIME_OFFSET,
    WORLD_OFFSET,
    SnesAdapterError,
    SnesSaveAdapter,
    compute_slot_checksum,
    decode_character_stats,
    decode_inventory,
    decode_party,
    decode_slot_names,
    decode_snes_name,
    decode_timer_seconds,
    encode_snes_name,
    encode_timer_seconds,
    extract_slots,
    names_have_unknown_bytes,
    read_u16le,
    read_u24le,
    validate_snes_checksums,
    write_snes_checksums,
    write_snes_slot_checksum,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIrDict


def _set_character_fields(
    slot: bytearray,
    *,
    character_index: int,
    level: int = 0,
    exp: int = 0,
    current_hp: int = 0,
    max_hp: int = 0,
    current_mp: int = 0,
) -> None:
    start = CHARACTER_BLOCK_OFFSET + character_index * CHARACTER_BLOCK_SIZE
    slot[start + 0x12] = level
    slot[start + 0x13 : start + 0x16] = exp.to_bytes(3, "little")
    slot[start + 0x03 : start + 0x05] = current_hp.to_bytes(2, "little")
    slot[start + 0x05 : start + 0x07] = max_hp.to_bytes(2, "little")
    slot[start + 0x3F : start + 0x41] = max_hp.to_bytes(2, "little")
    slot[start + 0x07 : start + 0x09] = current_mp.to_bytes(2, "little")


def _make_slot(
    *,
    gold: int = 0,
    save_count: int = 0,
    party: tuple[int, int, int] = (0, 1, 2),
    names: tuple[bytes, ...] | None = None,
    timer_bytes: bytes = b"\x00" * 6,
    world_raw: int = 0,
    player_xy: tuple[int, int] = (0, 0),
    crono_level: int = 0,
    crono_exp: int = 0,
    crono_current_hp: int = 0,
    crono_max_hp: int = 0,
    crono_current_mp: int = 0,
    magus_level: int = 0,
    magus_exp: int = 0,
    magus_current_hp: int = 0,
    magus_max_hp: int = 0,
    magus_current_mp: int = 0,
) -> bytes:
    slot = bytearray(SLOT_SIZE)
    slot[PARTY_OFFSET : PARTY_OFFSET + 3] = bytes(party)
    slot[SAVE_COUNT_OFFSET] = save_count
    slot[GOLD_OFFSET : GOLD_OFFSET + 3] = gold.to_bytes(3, "little")
    slot[TIME_OFFSET : TIME_OFFSET + 6] = timer_bytes
    slot[WORLD_OFFSET : WORLD_OFFSET + 2] = world_raw.to_bytes(2, "little")
    slot[WORLD_OFFSET + 2 : WORLD_OFFSET + 4] = bytes(player_xy)
    _set_character_fields(
        slot,
        character_index=0,
        level=crono_level,
        exp=crono_exp,
        current_hp=crono_current_hp,
        max_hp=crono_max_hp,
        current_mp=crono_current_mp,
    )
    _set_character_fields(
        slot,
        character_index=6,
        level=magus_level,
        exp=magus_exp,
        current_hp=magus_current_hp,
        max_hp=magus_max_hp,
        current_mp=magus_current_mp,
    )

    default_names = names or (
        b"\x13\x00\x00\x00\x00\x00",
        b"\x14\x00\x00\x00\x00\x00",
        b"\x15\x00\x00\x00\x00\x00",
        b"\x16\x00\x00\x00\x00\x00",
        b"\x17\x00\x00\x00\x00\x00",
        b"\x18\x00\x00\x00\x00\x00",
        b"\x19\x00\x00\x00\x00\x00",
        b"\x20\x00\x00\x00\x00\x00",
    )
    for index, name_bytes in enumerate(default_names):
        start = NAME_AREA_OFFSET + index * NAME_ENTRY_SIZE
        slot[start : start + NAME_ENTRY_SIZE] = name_bytes

    return bytes(slot)


def _make_raw_file() -> bytes:
    raw = bytearray(FILE_SIZE)
    slot0 = _make_slot(
        gold=12345,
        save_count=7,
        party=(0, 1, 2),
        crono_level=12,
        crono_exp=34567,
        crono_current_hp=222,
        crono_max_hp=250,
        crono_current_mp=18,
        magus_level=44,
        magus_exp=456789,
        magus_current_hp=666,
        magus_max_hp=777,
        magus_current_mp=88,
        timer_bytes=b"\x01\x02\x03\x04\x05\x06",
        world_raw=0x1234,
        player_xy=(0x56, 0x78),
    )
    slot1 = _make_slot(gold=54321, save_count=9, party=(2, 3, 4), player_xy=(1, 2))
    slot2 = _make_slot(gold=111, save_count=2, party=(4, 5, 6), player_xy=(3, 4))
    raw[0:SLOT_SIZE] = slot0
    raw[SLOT_SIZE : SLOT_SIZE * 2] = slot1
    raw[SLOT_SIZE * 2 : SLOT_SIZE * 3] = slot2
    raw[0x1FE0] = 1
    return write_snes_checksums(bytes(raw))


def _extract_ir(slot_index: int = 0) -> ChronoTriggerIrDict:
    adapter = SnesSaveAdapter()
    save_file = adapter.parse(_make_raw_file())
    return adapter.extract_ir(save_file, slot_index).to_dict()


def test_parse_rejects_invalid_file_size() -> None:
    adapter = SnesSaveAdapter()

    try:
        adapter.parse(b"\x00" * 8)
    except SnesAdapterError as exc:
        assert "invalid SNES save size" in str(exc)
    else:
        raise AssertionError("expected SnesAdapterError")


def test_extract_slots_returns_three_fixed_size_slots() -> None:
    raw = _make_raw_file()

    slots = extract_slots(raw)

    assert len(slots) == 3
    assert [slot.offset for slot in slots] == [0, SLOT_SIZE, SLOT_SIZE * 2]
    assert all(len(slot.data) == SLOT_SIZE for slot in slots)


def test_validate_checksums_matches_written_entries() -> None:
    raw = _make_raw_file()

    status = validate_snes_checksums(raw)

    assert status.is_valid()
    assert status.expected[0] == int.from_bytes(raw[CHECKSUM_BASE : CHECKSUM_BASE + 2], "little")


def test_write_checksums_repairs_corrupted_entries() -> None:
    raw = bytearray(_make_raw_file())
    raw[CHECKSUM_BASE : CHECKSUM_BASE + 6] = b"\x00" * 6

    repaired = write_snes_checksums(bytes(raw))

    assert validate_snes_checksums(repaired).is_valid()


def test_checksum_algorithm_matches_slot_sum() -> None:
    slot = _make_slot(gold=0x010203, save_count=0x7F)

    checksum = compute_slot_checksum(slot)

    assert isinstance(checksum, int)
    assert 0 <= checksum <= 0xFFFF


def test_checksum_algorithm_handles_overflow_fold() -> None:
    checksum = compute_slot_checksum(b"\xff\xff" * (SLOT_SIZE // 2))

    assert checksum == 0xFFFE


def test_checksum_algorithm_rejects_odd_length_input() -> None:
    try:
        compute_slot_checksum(b"\x01")
    except SnesAdapterError as exc:
        assert "checksum input length" in str(exc)
    else:
        raise AssertionError("expected SnesAdapterError")


def test_name_decoder_handles_known_tokens_and_unknown_bytes() -> None:
    assert decode_snes_name(b"\x13\x00\x00\x00\x00\x00") == "Crono"
    assert decode_snes_name(b"\xa0\xba\xd4\xef\xde\x00") == "Aa0 !"
    assert decode_snes_name(b"\xfe\x00\x00\x00\x00\x00") == "<0xFE>"
    assert decode_snes_name(b"\xef\x00\x00\x00\x00\x00") == ""
    assert decode_snes_name(b"\xa0\xa1\xa2\xa3\xa4\xa5") == "ABCDE"


def test_decode_slot_names_returns_eight_entries() -> None:
    names = decode_slot_names(_make_slot())

    assert len(names) == 8
    assert names[0] == "Crono"
    assert names[7] == "Epoch"


def test_names_have_unknown_bytes_detects_placeholders() -> None:
    assert names_have_unknown_bytes(("Crono", "<0xFE>", "Epoch"))
    assert not names_have_unknown_bytes(("Crono", "Marle", "Epoch"))


def test_last_save_marker_is_exposed_as_raw_byte() -> None:
    raw = bytearray(_make_raw_file())
    raw[0x1FE0] = 0xFF

    parsed = SnesSaveAdapter().parse(bytes(raw))

    assert parsed.last_save_marker == 0xFF


def test_checksum_validation_reports_corruption() -> None:
    raw = bytearray(_make_raw_file())
    raw[CHECKSUM_BASE] ^= 0xFF

    status = validate_snes_checksums(bytes(raw))

    assert not status.is_valid()


def test_party_decoder_only_emits_known_roster_names() -> None:
    slot = bytearray(_make_slot())
    slot[PARTY_OFFSET : PARTY_OFFSET + 3] = b"\x00\x63\x02"

    party = decode_party(bytes(slot))

    assert party.active == ("Crono", "Lucca")
    assert party.raw_ids == (0, 99, 2)
    assert party.unknown_ids == (99,)


@pytest.mark.parametrize(
    "raw_party, expected_names, unknown_ids, confidence",
    [
        (b"\x00\x02\x80", ("Crono", "Lucca"), (), "confirmed"),
        (b"\x80\x05\x06", ("Ayla", "Magus"), (), "confirmed"),
        (b"\x00\x80\x02", ("Crono", "Lucca"), (), "confirmed"),
        (b"\x80\x80\x80", (), (), "confirmed"),
        (b"\x00\x81\x80", ("Crono",), (), "confirmed"),
        (b"\x00\x02\x84", ("Crono", "Lucca"), (), "confirmed"),
        (b"\x80\x05\x86", ("Ayla",), (), "confirmed"),
        (b"\x00\x84\x02", ("Crono", "Lucca"), (), "confirmed"),
        (b"\x00\x87\xff", ("Crono",), (0x87, 0xFF), "provisional"),
    ],
)
def test_party_empty_slots_preserve_roster_order_and_confidence(
    raw_party: bytes,
    expected_names: tuple[str, ...],
    unknown_ids: tuple[int, ...],
    confidence: str,
) -> None:
    slot = bytearray(_make_slot())
    slot[0x580:0x583] = raw_party

    party = decode_party(bytes(slot))
    raw = bytearray(FILE_SIZE)
    raw[:SLOT_SIZE] = slot
    adapter = SnesSaveAdapter()
    ir = adapter.extract_ir(adapter.parse(write_snes_checksums(bytes(raw))), 0)

    assert party.active == expected_names
    assert party.raw_ids == tuple(raw_party)
    assert party.unknown_ids == unknown_ids
    assert ir.canonical["party"]["active"] == list(expected_names)
    assert ir.confidence["canonical.party.active"] == confidence


def test_adapter_extracts_slot_one_and_two_with_expected_offsets() -> None:
    slot_one = _extract_ir(1)
    slot_two = _extract_ir(2)
    slot_one_resources = cast(
        dict[str, Any], cast(dict[str, Any], slot_one["canonical"])["resources"]
    )
    slot_two_resources = cast(
        dict[str, Any], cast(dict[str, Any], slot_two["canonical"])["resources"]
    )
    slot_one_native = cast(dict[str, Any], cast(dict[str, Any], slot_one["native"])["source"])
    slot_two_native = cast(dict[str, Any], cast(dict[str, Any], slot_two["native"])["source"])
    slot_one_format = cast(dict[str, Any], slot_one_native["format_specific"])
    slot_two_format = cast(dict[str, Any], slot_two_native["format_specific"])

    assert slot_one_resources["gold"] == 54321
    assert slot_two_resources["gold"] == 111
    assert slot_one_format["slot_offset"] == SLOT_SIZE
    assert slot_two_format["slot_offset"] == SLOT_SIZE * 2


def test_adapter_handles_empty_slot_without_inventing_values() -> None:
    raw = bytearray(FILE_SIZE)
    raw[0x1FE0] = 0
    save_file = SnesSaveAdapter().parse(write_snes_checksums(bytes(raw)))

    ir = SnesSaveAdapter().extract_ir(save_file, 0).to_dict()
    canonical = cast(dict[str, Any], ir["canonical"])
    names = cast(dict[str, Any], canonical["names"])
    name_characters = cast(dict[str, Any], names["characters"])
    resources = cast(dict[str, Any], canonical["resources"])
    party = cast(dict[str, Any], canonical["party"])
    characters = cast(dict[str, Any], canonical["characters"])

    assert name_characters["Crono"] is None
    assert names["epoch"] is None
    assert resources["gold"] is None
    assert resources["save_count"] is None
    assert resources["silver_points"] is None
    assert resources["cat_food"] is None
    assert party["active"] == []
    assert cast(dict[str, Any], characters["Crono"]) == {}
    confidence = cast(dict[str, Any], ir["confidence"])
    progress = cast(dict[str, Any], canonical["progress"])
    assert confidence["canonical.names"] == "unknown"
    assert confidence["canonical.resources.gold"] == "unknown"
    assert confidence["canonical.resources.save_count"] == "unknown"
    assert confidence["canonical.resources.silver_points"] == "unknown"
    assert confidence["canonical.resources.cat_food"] == "unknown"
    assert confidence["canonical.party.active"] == "unknown"
    assert confidence["canonical.characters"] == "unknown"
    assert progress["position"] is None
    format_specific = cast(
        dict[str, Any],
        cast(dict[str, Any], cast(dict[str, Any], ir["native"])["source"])["format_specific"],
    )
    assert format_specific["is_empty_slot"] is True
    assert cast(dict[str, Any], ir["meta"])["warnings"] == [
        "empty SNES slot decoded conservatively"
    ]


def test_adapter_extracts_core_ir_fields() -> None:
    ir = _extract_ir()
    meta = cast(dict[str, Any], ir["meta"])
    source = cast(dict[str, Any], meta["source"])
    canonical = cast(dict[str, Any], ir["canonical"])
    resources = cast(dict[str, Any], canonical["resources"])
    party = cast(dict[str, Any], canonical["party"])
    names = cast(dict[str, Any], canonical["names"])
    name_characters = cast(dict[str, Any], names["characters"])
    progress = cast(dict[str, Any], canonical["progress"])
    inventory = cast(dict[str, Any], canonical["inventory"])

    assert meta["game"] == "chrono-trigger"
    assert source["slot"] == 0
    assert meta["checksum_valid"] is True
    assert meta["warnings"] == []
    assert resources["gold"] == 12345
    assert resources["save_count"] == 7
    assert party["active"] == ["Crono", "Marle", "Lucca"]
    assert name_characters["Crono"] == "Crono"
    assert names["epoch"] == "Epoch"
    assert progress["timer"] == {"seconds": 65 * 3600 + 43 * 60 + 2}
    assert progress["world"] == {"map_id": 0x1234}
    assert progress["position"] == {"x": 0x56, "y": 0x78}
    assert inventory["native_items"] == []
    assert inventory["mapping_ready"] is True


def test_adapter_assigns_core_field_confidence() -> None:
    ir = _extract_ir()
    confidence = cast(dict[str, Any], ir["confidence"])

    assert confidence["canonical.characters"] == "provisional"
    assert confidence["canonical.characters.stats"] == "confirmed"
    assert confidence["canonical.characters.equipment"] == "confirmed"
    assert confidence["canonical.inventory"] == "confirmed"
    assert confidence["canonical.progress.timer"] == "derived"
    assert confidence["canonical.progress.world"] == "provisional"


def test_adapter_downgrades_name_confidence_for_placeholder_decodes() -> None:
    raw = bytearray(FILE_SIZE)
    raw[:SLOT_SIZE] = _make_slot(
        names=(
            b"\xfe\x00\x00\x00\x00\x00",
            b"\x14\x00\x00\x00\x00\x00",
            b"\x15\x00\x00\x00\x00\x00",
            b"\x16\x00\x00\x00\x00\x00",
            b"\x17\x00\x00\x00\x00\x00",
            b"\x18\x00\x00\x00\x00\x00",
            b"\x19\x00\x00\x00\x00\x00",
            b"\x20\x00\x00\x00\x00\x00",
        )
    )
    save_file = SnesSaveAdapter().parse(write_snes_checksums(bytes(raw)))

    ir = SnesSaveAdapter().extract_ir(save_file, 0).to_dict()
    meta = cast(dict[str, Any], ir["meta"])
    confidence = cast(dict[str, Any], ir["confidence"])
    names = cast(dict[str, Any], cast(dict[str, Any], ir["canonical"])["names"])
    name_characters = cast(dict[str, Any], names["characters"])

    assert name_characters["Crono"] == "<0xFE>"
    assert confidence["canonical.names"] == "provisional"
    assert meta["warnings"][0] == "unsupported SNES name bytes rendered as placeholder text"
    assert "SNES names contain bytes outside the USA name table (Crono)" in meta["warnings"][1]


def test_adapter_extracts_confirmed_character_stats() -> None:
    ir = _extract_ir()
    canonical = cast(dict[str, Any], ir["canonical"])
    canonical_characters = cast(dict[str, Any], canonical["characters"])
    crono = cast(dict[str, Any], canonical_characters["Crono"])
    magus = cast(dict[str, Any], canonical_characters["Magus"])
    confidence = cast(dict[str, Any], ir["confidence"])

    assert crono["level"] == 12
    assert crono["exp"] == 34567
    assert crono["current_hp"] == 222
    assert crono["max_hp"] == 250
    assert crono["current_mp"] == 18
    assert crono["stats"]["base_power"] == 0
    assert crono["equipment"]["weapon"] == 0
    assert magus["level"] == 44
    assert magus["exp"] == 456789
    assert magus["current_hp"] == 666
    assert magus["max_hp"] == 777
    assert magus["current_mp"] == 88
    assert confidence["canonical.characters.level"] == "confirmed"


@pytest.mark.parametrize("character_index, name", [(0, "Crono"), (6, "Magus")])
def test_character_equipment_decodes_native_slot_order(character_index: int, name: str) -> None:
    slot = bytearray(SLOT_SIZE)
    start = CHARACTER_BLOCK_OFFSET + character_index * CHARACTER_BLOCK_SIZE
    # SNES stores helmet, armor, weapon, accessory in this order.
    slot[start + 0x27 : start + 0x2B] = bytes.fromhex("7D 5C 02 95")

    character = decode_character_stats(bytes(slot))[name]

    assert character.equipment == {
        "weapon": 0x02,
        "helmet": 0x7D,
        "armor": 0x5C,
        "accessory": 0x95,
    }


def test_decode_inventory_returns_only_nonzero_entries() -> None:
    slot = bytearray(SLOT_SIZE)
    # item_type[5] = 0x10, item_count[5] = 3
    slot[0x005] = 0x10
    slot[0x105] = 3
    # item_type[6] = 0x11, item_count[6] = 0 -> skipped (zero count)
    slot[0x006] = 0x11
    slot[0x106] = 0

    assert decode_inventory(bytes(slot)) == [{"snes_id": 0x10, "count": 3}]


def test_decode_timer_seconds_returns_none_for_short_input() -> None:
    # decode_timer_seconds expects a full slot buffer; pass a buffer too short for TIME_OFFSET+6
    short = bytearray(TIME_OFFSET + 2)
    assert decode_timer_seconds(bytes(short)) is None


def test_encode_snes_name_supports_basic_glyphs_and_ellipsis() -> None:
    assert encode_snes_name("Crono") == b"\xa2\xcb\xc8\xc7\xc8\x00"
    assert encode_snes_name("...") == b"\xf1\x00\x00\x00\x00\x00"


def test_empty_name_uses_native_blanks_instead_of_zero_length_dialogue_input() -> None:
    encoded = encode_snes_name("")

    assert encoded == bytes.fromhex("FF FF FF FF FF 00")
    assert decode_snes_name(encoded) == ""


@pytest.mark.parametrize("name", ["ABCDEF", "A...BCDE"])
def test_name_encoder_rejects_a_sixth_glyph_ignored_by_dialogue(name: str) -> None:
    with pytest.raises(SnesAdapterError, match="glyph capacity"):
        encode_snes_name(name)


def test_name_encoder_reserves_terminator_in_shorter_fields() -> None:
    assert encode_snes_name("A", length=2) == bytes.fromhex("A0 00")
    with pytest.raises(SnesAdapterError, match="glyph capacity"):
        encode_snes_name("AB", length=2)
    with pytest.raises(SnesAdapterError, match="invalid SNES name field length"):
        encode_snes_name("", length=1)


def test_encode_snes_name_rejects_unsupported_or_long_values() -> None:
    with pytest.raises(SnesAdapterError, match="unsupported SNES name character"):
        encode_snes_name("☃")
    with pytest.raises(SnesAdapterError, match="SNES name exceeds glyph capacity"):
        encode_snes_name("TooLong7")
    with pytest.raises(SnesAdapterError, match="invalid SNES name field length"):
        encode_snes_name("Crono", length=0)


def test_encode_timer_seconds_and_write_single_slot_checksum() -> None:
    timer = encode_timer_seconds(3661)
    assert timer == bytes.fromhex("00 01 01 00 01 00 00")

    raw = bytearray(_make_raw_file())
    raw[CHECKSUM_BASE + 2 : CHECKSUM_BASE + 4] = b"\x00\x00"
    rewritten = write_snes_slot_checksum(bytes(raw), 1)
    status = validate_snes_checksums(rewritten)
    assert status.expected[1] == status.actual[1]
    assert rewritten[CHECKSUM_BASE : CHECKSUM_BASE + 2] == raw[CHECKSUM_BASE : CHECKSUM_BASE + 2]
    assert (
        rewritten[CHECKSUM_BASE + 4 : CHECKSUM_BASE + 6]
        == raw[CHECKSUM_BASE + 4 : CHECKSUM_BASE + 6]
    )


def test_encode_timer_seconds_rejects_out_of_range() -> None:
    with pytest.raises(SnesAdapterError, match="SNES timer seconds are out of range"):
        encode_timer_seconds(100 * 3600)


def test_adapter_exposes_native_timer_world_offsets_and_checksums() -> None:
    ir = _extract_ir()
    native = cast(dict[str, Any], ir["native"])
    native_source = cast(dict[str, Any], native["source"])
    format_specific = cast(dict[str, Any], native_source["format_specific"])
    raw_checksum = cast(dict[str, Any], native_source["raw_checksum"])
    offsets = cast(dict[str, Any], native_source["offsets"])

    assert format_specific["last_save_marker"] == 1
    assert format_specific["is_empty_slot"] is False
    assert format_specific["party_ids"] == [0, 1, 2]
    assert format_specific["unknown_party_ids"] == []
    assert format_specific["timer_bytes"] == [1, 2, 3, 4, 5, 6, 0]
    assert format_specific["world_raw"] == 0x1234
    assert offsets["timer"] == list(range(TIME_OFFSET, TIME_OFFSET + 7))
    assert offsets["world"] == [WORLD_OFFSET, WORLD_OFFSET + 1]
    assert raw_checksum["expected"] == raw_checksum["actual"]


def test_adapter_preserves_unknown_party_ids_in_native_data() -> None:
    raw = bytearray(_make_raw_file())
    raw[PARTY_OFFSET : PARTY_OFFSET + 3] = b"\x00\x63\x02"
    raw = bytearray(write_snes_checksums(bytes(raw)))

    ir = SnesSaveAdapter().extract_ir(SnesSaveAdapter().parse(bytes(raw)), 0).to_dict()
    meta = cast(dict[str, Any], ir["meta"])
    canonical = cast(dict[str, Any], ir["canonical"])
    party = cast(dict[str, Any], canonical["party"])
    native = cast(dict[str, Any], ir["native"])
    format_specific = cast(
        dict[str, Any], cast(dict[str, Any], native["source"])["format_specific"]
    )
    confidence = cast(dict[str, Any], ir["confidence"])

    assert party["active"] == ["Crono", "Lucca"]
    assert format_specific["party_ids"] == [0, 99, 2]
    assert format_specific["unknown_party_ids"] == [99]
    assert confidence["canonical.party.active"] == "provisional"
    assert meta["warnings"] == [
        "unknown SNES party member IDs preserved in native.source.format_specific.unknown_party_ids"
    ]


def test_extract_ir_rejects_out_of_range_slot_index() -> None:
    adapter = SnesSaveAdapter()
    save_file = adapter.parse(_make_raw_file())

    for slot_index in (-1, 3):
        try:
            adapter.extract_ir(save_file, slot_index)
        except SnesAdapterError as exc:
            assert "slot index out of range" in str(exc)
        else:
            raise AssertionError("expected SnesAdapterError")


def test_read_helpers_reject_out_of_bounds_offsets() -> None:
    data = b"\x01\x02"

    for reader in (lambda: read_u16le(data, 1), lambda: read_u24le(data, 0)):
        try:
            reader()
        except SnesAdapterError as exc:
            assert "read out of bounds" in str(exc)
        else:
            raise AssertionError("expected SnesAdapterError")


def test_gold_supports_full_u24_range() -> None:
    raw = bytearray(FILE_SIZE)
    raw[:SLOT_SIZE] = _make_slot(gold=0xFFFFFF)
    save_file = SnesSaveAdapter().parse(write_snes_checksums(bytes(raw)))

    ir = SnesSaveAdapter().extract_ir(save_file, 0).to_dict()
    resources = cast(dict[str, Any], cast(dict[str, Any], ir["canonical"])["resources"])

    assert resources["gold"] == 0xFFFFFF


def test_character_mp_decodes_current_and_maximum_separately() -> None:
    slot = bytearray(SLOT_SIZE)
    slot[0x207:0x20B] = bytes.fromhex("12 00 18 00")

    character = decode_character_stats(bytes(slot))["Crono"]

    assert character.current_mp == 18
    assert character.max_mp == 24
    assert character.to_dict().get("max_mp") == 24


@pytest.mark.parametrize(
    "raw_name, expected_name",
    [
        (bytes.fromhex("A5 CB C8 C0 FF 00"), "Frog"),
        (bytes.fromhex("A0 FF A1 00 00 00"), "A B"),
        (bytes.fromhex("FF A0 FF A1 FF 00"), " A B"),
        (bytes.fromhex("A0 00 FF A1 00 00"), "A"),
    ],
)
def test_name_decoder_recognizes_ff_as_space(raw_name: bytes, expected_name: str) -> None:
    assert decode_snes_name(raw_name) == expected_name
    raw = bytearray(_make_raw_file())
    raw[0x5B0:0x5B6] = raw_name
    adapter = SnesSaveAdapter()
    ir = adapter.extract_ir(adapter.parse(write_snes_checksums(bytes(raw))), 0)

    assert ir.canonical["names"]["characters"]["Crono"] == expected_name
    assert ir.confidence["canonical.names"] == "confirmed"


@pytest.mark.parametrize(
    "raw_timer, seconds",
    [
        ("00 38 04 03 02 01 00", 12 * 3600 + 34 * 60 + 56),
        ("2F 2D 01 01 01 00 00", 3600 + 11 * 60 + 45),
        ("26 27 04 04 00 00 00", 44 * 60 + 39),
        ("3B 3B 09 05 09 09 00", 99 * 3600 + 59 * 60 + 59),
        ("00 00 00 00 00 00 01", 99 * 3600 + 59 * 60 + 59),
    ],
)
def test_timer_decodes_native_digits_and_saturation(raw_timer: str, seconds: int) -> None:
    slot = bytearray(SLOT_SIZE)
    slot[0x5E3:0x5EA] = bytes.fromhex(raw_timer)

    assert decode_timer_seconds(bytes(slot)) == seconds


def test_timer_encoder_writes_decimal_digits_and_clears_overflow_flag() -> None:
    assert encode_timer_seconds(12 * 3600 + 34 * 60 + 56) == bytes.fromhex("00 38 04 03 02 01 00")
    assert encode_timer_seconds(99 * 3600 + 59 * 60 + 59) == bytes.fromhex("00 3B 09 05 09 09 00")


def test_character_reads_native_combat_caches_and_experience_fields() -> None:
    slot = bytearray(SLOT_SIZE)
    slot[0x211] = 7
    slot[0x213:0x217] = bytes.fromhex("56 34 12 AA")
    slot[0x22B:0x22E] = bytes.fromhex("32 01 AA")
    slot[0x22F:0x236] = bytes((11, 22, 0xAA, 33, 44, 55, 66))
    slot[0x23B:0x240] = bytes.fromhex("43 1F 63 58 AA")

    character = decode_character_stats(bytes(slot))["Crono"]

    assert character.exp == 0x123456
    assert character.next_level_exp == 0x132
    assert character.stats is not None
    assert character.stats["base_magdef"] == 7
    assert character.stats["current_evade"] == 67
    assert character.stats["current_magdef"] == 31
    assert character.stats["current_attack"] == 99
    assert character.stats["current_defense"] == 88
    baseline = {key: value for key, value in character.stats.items() if key.startswith("baseline_")}
    assert baseline == {
        "baseline_power": 11,
        "baseline_stamina": 22,
        "baseline_hit": 33,
        "baseline_evade": 44,
        "baseline_magic": 55,
        "baseline_magdef": 66,
    }


def test_character_reads_current_base_and_effective_hp_separately() -> None:
    slot = bytearray(SLOT_SIZE)
    slot[0x203:0x207] = bytes.fromhex("64 00 78 00")
    slot[0x23F:0x241] = bytes.fromhex("96 00")

    character = decode_character_stats(bytes(slot))["Crono"]

    assert character.current_hp == 100
    assert character.base_max_hp == 120
    assert character.max_hp == 150


def test_adapter_reads_confirmed_fair_resources_as_single_bytes() -> None:
    raw = bytearray(_make_raw_file())
    for offset, value in ((SILVER_POINTS_OFFSET, 15), (CAT_FOOD_OFFSET, 200)):
        raw[SLOT_SIZE + offset] = value
        raw[SLOT_SIZE + offset + 1] = 0xA5
    adapter = SnesSaveAdapter()
    ir = adapter.extract_ir(adapter.parse(write_snes_checksums(bytes(raw))), 1)

    assert ir.canonical["resources"]["silver_points"] == 15
    assert ir.canonical["resources"]["cat_food"] == 200
    for field, offset in (("silver_points", SILVER_POINTS_OFFSET), ("cat_food", CAT_FOOD_OFFSET)):
        assert ir.native["source"]["offsets"][field] == [SLOT_SIZE + offset]
        assert ir.confidence[f"canonical.resources.{field}"] == "confirmed"


@pytest.mark.parametrize(("code", "glyph"), [
    (0xE0, "/"), (0xE5, "("), (0xE6, ")"), (0xEA, "="),
    (0xEB, "-"), (0xEC, "+"), (0xED, "%"), (0xF3, "#"),
])
def test_native_keyboard_symbols_roundtrip(code: int, glyph: str) -> None:
    from saveconv.games.chrono_trigger.adapters.snes import decode_snes_name

    assert decode_snes_name(bytes((code, 0, 0, 0, 0, 0))) == glyph
    assert encode_snes_name(glyph)[0] == code
