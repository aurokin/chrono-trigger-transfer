from __future__ import annotations

from typing import Any, cast

import pytest

from saveconv.games.chrono_trigger.adapters.ds import (
    CAT_FOOD_OFFSET,
    CHAR_ACCESSORY_OFFSET,
    CHAR_ARMOR_OFFSET,
    CHAR_BASE_EVADE_OFFSET,
    CHAR_BASE_HIT_OFFSET,
    CHAR_BASE_MAGIC_OFFSET,
    CHAR_BASE_MAX_HP_OFFSET,
    CHAR_BASE_POWER_OFFSET,
    CHAR_BASE_SPEED_OFFSET,
    CHAR_BASE_STAMINA_OFFSET,
    CHAR_CURRENT_EVADE_OFFSET,
    CHAR_CURRENT_HIT_OFFSET,
    CHAR_CURRENT_MAGIC_OFFSET,
    CHAR_CURRENT_POWER_OFFSET,
    CHAR_CURRENT_SPEED_OFFSET,
    CHAR_CURRENT_STAMINA_OFFSET,
    CHAR_EXP_OFFSET,
    CHAR_HELMET_OFFSET,
    CHAR_HP_OFFSET,
    CHAR_LEVEL_OFFSET,
    CHAR_MAX_HP_OFFSET,
    CHAR_MAX_MP_OFFSET,
    CHAR_MP_OFFSET,
    CHAR_WEAPON_OFFSET,
    CHECKSUM_OFFSET,
    EPOCH_NAME_OFFSET,
    ERA_INDICATOR_OFFSET,
    FILE_HEADER_MARKER_BYTES,
    FILE_HEADER_MARKER_OFFSET,
    HEADER_SIZE,
    INVENTORY_ENTRY_SIZE,
    INVENTORY_LAYOUT,
    MAP_ID_OFFSET,
    MIN_FILE_SIZE,
    MONEY_OFFSET,
    NAME_OFFSET,
    NAME_STRIDE,
    NAME_TEXT_LENGTH,
    PARTY_EMPTY_SENTINEL,
    PARTY_ID_TO_NAME,
    PARTY_OFFSET,
    POSITION_WORD_OFFSET,
    SAVE_COUNT_OFFSET,
    SILVER_POINTS_OFFSET,
    SLOT_BASE,
    SLOT_SIZE,
    STATUS_BLOCK_OFFSET,
    STATUS_BLOCK_SIZE,
    TIMER_MIRROR_OFFSET,
    TIMER_OFFSET,
    DsAdapterError,
    DsSaveAdapter,
    build_position_candidate,
    build_progress_candidate_report,
    build_status_block_report,
    compute_slot_checksum,
    decode_character_status_blocks,
    decode_ds_name,
    decode_ds_text,
    decode_party,
    decode_position,
    decode_slot_names,
    ds_abs,
    extract_slots,
    names_have_replacement_characters,
    read_u32le,
    text_has_replacement_characters,
    validate_ds_checksums,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIrDict


def _encode_ds_text(text: str | None = None, *, raw: bytes | None = None) -> bytes:
    payload = raw if raw is not None else (text or "").encode("shift_jis")
    if len(payload) > NAME_TEXT_LENGTH:
        raise AssertionError("test fixture text exceeds DS text length")
    return payload + b"\x00" * (NAME_TEXT_LENGTH - len(payload))


def _make_slot(
    *,
    silver_points: int = 0,
    cat_food: int = 0,
    epoch_name: bytes | None = None,
    party: tuple[int, int, int] = (0, 1, 2),
    money: int = 0,
    save_count: int = 0,
    names: tuple[bytes, ...] | None = None,
    inventory_entries: dict[str, list[tuple[int, int]]] | None = None,
) -> bytes:
    slot = bytearray(SLOT_SIZE)
    slot[SILVER_POINTS_OFFSET] = silver_points
    slot[CAT_FOOD_OFFSET] = cat_food
    slot[EPOCH_NAME_OFFSET : EPOCH_NAME_OFFSET + NAME_TEXT_LENGTH] = epoch_name or _encode_ds_text(
        "Epoch"
    )
    slot[PARTY_OFFSET : PARTY_OFFSET + 3] = bytes(party)
    slot[MONEY_OFFSET : MONEY_OFFSET + 4] = money.to_bytes(4, "little")
    slot[SAVE_COUNT_OFFSET : SAVE_COUNT_OFFSET + 4] = save_count.to_bytes(4, "little")
    slot[TIMER_OFFSET : TIMER_OFFSET + 4] = (21600).to_bytes(4, "little")
    slot[TIMER_MIRROR_OFFSET : TIMER_MIRROR_OFFSET + 4] = (21600).to_bytes(4, "little")
    slot[MAP_ID_OFFSET : MAP_ID_OFFSET + 2] = (464).to_bytes(2, "little")
    slot[POSITION_WORD_OFFSET : POSITION_WORD_OFFSET + 2] = bytes((24, 22))
    slot[ERA_INDICATOR_OFFSET : ERA_INDICATOR_OFFSET + 2] = (2).to_bytes(2, "little")
    entries_by_category = inventory_entries or {}
    for category, base_offset, capacity in INVENTORY_LAYOUT:
        category_entries = entries_by_category.get(category, [])[:capacity]
        for entry_index, (ds_id, count) in enumerate(category_entries):
            entry_offset = base_offset + entry_index * INVENTORY_ENTRY_SIZE
            slot[entry_offset : entry_offset + 2] = ds_id.to_bytes(2, "little")
            slot[entry_offset + 2 : entry_offset + 4] = count.to_bytes(2, "little")
    default_names = names or tuple(
        _encode_ds_text(name)
        for name in ("Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus")
    )
    for index, name_bytes in enumerate(default_names):
        start = NAME_OFFSET + index * NAME_STRIDE
        slot[start : start + NAME_TEXT_LENGTH] = name_bytes
    for index in range(7):
        block_base = STATUS_BLOCK_OFFSET + index * STATUS_BLOCK_SIZE
        slot[block_base] = index
        slot[block_base + CHAR_HP_OFFSET : block_base + CHAR_HP_OFFSET + 2] = (
            100 + index
        ).to_bytes(2, "little")
        slot[block_base + CHAR_MAX_HP_OFFSET : block_base + CHAR_MAX_HP_OFFSET + 2] = (
            150 + index
        ).to_bytes(2, "little")
        slot[block_base + CHAR_LEVEL_OFFSET] = 10 + index
        slot[block_base + CHAR_MP_OFFSET : block_base + CHAR_MP_OFFSET + 2] = (20 + index).to_bytes(
            2, "little"
        )
        slot[block_base + CHAR_MAX_MP_OFFSET : block_base + CHAR_MAX_MP_OFFSET + 2] = (
            30 + index
        ).to_bytes(2, "little")
        slot[block_base + CHAR_BASE_MAX_HP_OFFSET : block_base + CHAR_BASE_MAX_HP_OFFSET + 2] = (
            150 + index
        ).to_bytes(2, "little")
        slot[block_base + CHAR_BASE_POWER_OFFSET] = 20 + index
        slot[block_base + CHAR_BASE_STAMINA_OFFSET] = 21 + index
        slot[block_base + CHAR_BASE_SPEED_OFFSET] = 22 + index
        slot[block_base + CHAR_BASE_MAGIC_OFFSET] = 23 + index
        slot[block_base + CHAR_BASE_HIT_OFFSET] = 24 + index
        slot[block_base + CHAR_BASE_EVADE_OFFSET] = 25 + index
        slot[block_base + CHAR_EXP_OFFSET : block_base + CHAR_EXP_OFFSET + 4] = (
            1000 + index
        ).to_bytes(4, "little")
        slot[block_base + CHAR_WEAPON_OFFSET : block_base + CHAR_WEAPON_OFFSET + 2] = (
            0x100 + index
        ).to_bytes(2, "little")
        slot[block_base + CHAR_ARMOR_OFFSET : block_base + CHAR_ARMOR_OFFSET + 2] = (
            0x200 + index
        ).to_bytes(2, "little")
        slot[block_base + CHAR_HELMET_OFFSET : block_base + CHAR_HELMET_OFFSET + 2] = (
            0x300 + index
        ).to_bytes(2, "little")
        slot[block_base + CHAR_ACCESSORY_OFFSET : block_base + CHAR_ACCESSORY_OFFSET + 2] = (
            0x400 + index
        ).to_bytes(2, "little")
        slot[block_base + CHAR_CURRENT_POWER_OFFSET] = 30 + index
        slot[block_base + CHAR_CURRENT_STAMINA_OFFSET] = 31 + index
        slot[block_base + CHAR_CURRENT_SPEED_OFFSET] = 32 + index
        slot[block_base + CHAR_CURRENT_MAGIC_OFFSET] = 33 + index
        slot[block_base + CHAR_CURRENT_HIT_OFFSET] = 34 + index
        slot[block_base + CHAR_CURRENT_EVADE_OFFSET] = 35 + index
    return bytes(slot)


def _make_raw_file(*, tail_bytes: bytes = b"") -> bytes:
    raw = bytearray(MIN_FILE_SIZE + len(tail_bytes))
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    slots = (
        _make_slot(
            silver_points=7,
            cat_food=3,
            money=12345,
            save_count=17,
            party=(0, 1, 2),
        ),
        _make_slot(
            silver_points=9,
            cat_food=4,
            money=54321,
            save_count=23,
            party=(PARTY_EMPTY_SENTINEL, PARTY_EMPTY_SENTINEL, PARTY_EMPTY_SENTINEL),
        ),
        _make_slot(
            silver_points=1,
            cat_food=2,
            money=111,
            save_count=5,
            party=(2, 3, 4),
        ),
    )
    for index, slot in enumerate(slots):
        start = ds_abs(index, 0)
        raw[start : start + SLOT_SIZE] = slot
    if tail_bytes:
        raw[-len(tail_bytes) :] = tail_bytes
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    return out


def _extract_ir(slot_index: int = 0) -> ChronoTriggerIrDict:
    adapter = DsSaveAdapter()
    save_file = adapter.parse(_make_raw_file())
    return adapter.extract_ir(save_file, slot_index).to_dict()


def test_parse_rejects_invalid_file_size() -> None:
    adapter = DsSaveAdapter()

    try:
        adapter.parse(b"\x00" * HEADER_SIZE)
    except DsAdapterError as exc:
        assert "invalid DS save size" in str(exc)
    else:
        raise AssertionError("expected DsAdapterError")


def test_parse_rejects_invalid_header_marker() -> None:
    adapter = DsSaveAdapter()

    try:
        adapter.parse(b"\x00" * MIN_FILE_SIZE)
    except DsAdapterError as exc:
        assert "invalid DS header marker" in str(exc)
    else:
        raise AssertionError("expected DsAdapterError")


def test_parse_allows_unknown_tail_bytes() -> None:
    parsed = DsSaveAdapter().parse(_make_raw_file(tail_bytes=b"\xaa\xbb\xcc"))

    assert len(parsed.raw_bytes) == MIN_FILE_SIZE + 3


def test_extract_slots_returns_three_fixed_size_slots() -> None:
    raw = _make_raw_file()

    slots = extract_slots(raw)

    assert len(slots) == 3
    assert [slot.offset for slot in slots] == [
        SLOT_BASE,
        SLOT_BASE + SLOT_SIZE,
        SLOT_BASE + SLOT_SIZE * 2,
    ]
    assert all(len(slot.data) == SLOT_SIZE for slot in slots)


def test_ds_abs_resolves_slot_local_offsets() -> None:
    assert ds_abs(0, 0) == SLOT_BASE
    assert ds_abs(2, MONEY_OFFSET) == SLOT_BASE + SLOT_SIZE * 2 + MONEY_OFFSET


def test_validate_checksums_matches_written_entries() -> None:
    raw = _make_raw_file()

    status = validate_ds_checksums(raw)

    assert status.is_valid()
    assert status.expected[0] == int.from_bytes(
        raw[SLOT_BASE + CHECKSUM_OFFSET : SLOT_BASE + CHECKSUM_OFFSET + 4], "little"
    )


def test_parse_preserves_mixed_slot_checksum_statuses() -> None:
    raw = bytearray(_make_raw_file())
    raw[ds_abs(1, CHECKSUM_OFFSET) : ds_abs(1, CHECKSUM_OFFSET) + 4] = b"\x00" * 4
    raw[ds_abs(2, CHECKSUM_OFFSET) : ds_abs(2, CHECKSUM_OFFSET) + 4] = b"\xff" * 4

    parsed = DsSaveAdapter().parse(bytes(raw))

    assert parsed.checksum_status.expected[0] == parsed.checksum_status.actual[0]
    assert parsed.checksum_status.expected[1] != parsed.checksum_status.actual[1]
    assert parsed.checksum_status.expected[2] != parsed.checksum_status.actual[2]


def test_write_ds_slot_checksum_repairs_corrupted_entry() -> None:
    raw = bytearray(_make_raw_file())
    slot_start = ds_abs(1, 0)
    raw[slot_start : slot_start + 4] = b"\x00" * 4

    repaired = write_ds_slot_checksum(bytes(raw), 1)

    assert validate_ds_checksums(repaired).is_valid()


def test_checksum_algorithm_matches_slot_sum() -> None:
    checksum = compute_slot_checksum(_make_slot(money=0x01020304, save_count=0x05060708))

    assert isinstance(checksum, int)
    assert checksum == sum(_make_slot(money=0x01020304, save_count=0x05060708)[4:])


def test_checksum_algorithm_rejects_wrong_length_input() -> None:
    try:
        compute_slot_checksum(b"\x00" * 4)
    except DsAdapterError as exc:
        assert "checksum input length" in str(exc)
    else:
        raise AssertionError("expected DsAdapterError")


def test_text_decoder_handles_shift_jis_and_replacement_bytes() -> None:
    assert decode_ds_text(_encode_ds_text("Crono")) == "Crono"
    assert decode_ds_text(_encode_ds_text(raw=b"\xff")) == "�"
    assert text_has_replacement_characters("�")
    assert not text_has_replacement_characters("Crono")


def test_decode_slot_names_returns_seven_entries() -> None:
    names = decode_slot_names(_make_slot())

    assert len(names) == 7
    assert names[0] == "Crono"
    assert names[6] == "Magus"


@pytest.mark.parametrize("text", ["", " ", "     ", "  ca", "ca  ", " A B "])
def test_name_decoder_normalizes_only_entirely_ascii_blank_names(text: str) -> None:
    encoded = _encode_ds_text(text)
    assert decode_ds_text(encoded) == text
    assert decode_ds_name(encoded) == (text if text.strip(" ") else "")


def test_names_have_replacement_characters_detects_replacement_text() -> None:
    assert names_have_replacement_characters(("Crono", "�", "Epoch"))
    assert not names_have_replacement_characters(("Crono", "Marle", "Epoch"))


def test_party_decoder_handles_empty_sentinel() -> None:
    slot = bytearray(_make_slot())
    slot[PARTY_OFFSET : PARTY_OFFSET + 3] = bytes(
        (PARTY_EMPTY_SENTINEL, PARTY_EMPTY_SENTINEL, PARTY_EMPTY_SENTINEL)
    )

    party = decode_party(bytes(slot))

    assert party.active == ()
    assert party.raw_ids == (PARTY_EMPTY_SENTINEL, PARTY_EMPTY_SENTINEL, PARTY_EMPTY_SENTINEL)
    assert party.unknown_ids == ()


def test_party_decoder_keeps_active_positions_after_inactive_identity() -> None:
    slot = bytearray(_make_slot())
    slot[PARTY_OFFSET : PARTY_OFFSET + 3] = bytes((PARTY_EMPTY_SENTINEL, 2, 4))

    party = decode_party(bytes(slot))

    assert party.raw_ids == (PARTY_EMPTY_SENTINEL, 2, 4)
    assert party.active == ("Lucca", "Frog")
    assert party.unknown_ids == ()


def test_party_decoder_preserves_unknown_ids() -> None:
    slot = bytearray(_make_slot())
    slot[PARTY_OFFSET : PARTY_OFFSET + 3] = b"\x00\x63\x02"

    party = decode_party(bytes(slot))

    assert party.raw_ids == (0, 99, 2)
    assert party.active == tuple(
        PARTY_ID_TO_NAME[value]
        for value in party.raw_ids
        if value != PARTY_EMPTY_SENTINEL and value in PARTY_ID_TO_NAME
    )
    assert party.unknown_ids == (99,)


def test_party_decoder_maps_full_verified_roster_order() -> None:
    slot = bytearray(_make_slot())
    slot[PARTY_OFFSET : PARTY_OFFSET + 3] = b"\x03\x05\x06"

    party = decode_party(bytes(slot))

    assert party.raw_ids == (3, 5, 6)
    assert party.active == ("Robo", "Ayla", "Magus")
    assert party.unknown_ids == ()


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
    assert slot_one_format["slot_offset"] == SLOT_BASE + SLOT_SIZE
    assert slot_two_format["slot_offset"] == SLOT_BASE + SLOT_SIZE * 2


def test_adapter_extracts_core_ir_fields() -> None:
    ir = _extract_ir()
    meta = cast(dict[str, Any], ir["meta"])
    source = cast(dict[str, Any], meta["source"])
    canonical = cast(dict[str, Any], ir["canonical"])
    names = cast(dict[str, Any], canonical["names"])
    name_characters = cast(dict[str, Any], names["characters"])
    resources = cast(dict[str, Any], canonical["resources"])
    party = cast(dict[str, Any], canonical["party"])
    characters = cast(dict[str, Any], canonical["characters"])
    progress = cast(dict[str, Any], canonical["progress"])
    crono = cast(dict[str, Any], characters["Crono"])

    assert meta["game"] == "chrono-trigger"
    assert source["format"] == "ds-raw"
    assert source["slot"] == 0
    assert meta["checksum_valid"] is True
    assert meta["warnings"] == []
    assert name_characters["Crono"] == "Crono"
    assert names["epoch"] == "Epoch"
    assert resources == {
        "gold": 12345,
        "save_count": 17,
        "silver_points": 7,
        "cat_food": 3,
    }
    assert party["active"] == [PARTY_ID_TO_NAME[value] for value in (0, 1, 2)]
    assert progress == {
        "timer": {"seconds": 21600},
        "world": {"map_id": 464},
        "position": {"x": 24, "y": 22},
        "story_state": None,
    }
    assert canonical["inventory"] == {
        "native_items": [],
        "canonical_items": [],
        "mapping_ready": True,
    }
    assert crono == {
        "total_tp": 0,
        "next_tech_tp": 0,
        "tech_flags": 0,
        "level": 10,
        "exp": 1000,
        "next_level_exp": 0,
        "current_hp": 100,
        "max_hp": 150,
        "base_max_hp": 150,
        "current_mp": 20,
        "max_mp": 30,
        "stats": {
            "baseline_power": 0,
            "baseline_stamina": 0,
            "baseline_hit": 0,
            "baseline_evade": 0,
            "baseline_magic": 0,
            "baseline_magdef": 0,
            "base_power": 20,
            "base_stamina": 21,
            "base_speed": 22,
            "base_magic": 23,
            "base_hit": 24,
            "base_evade": 25,
            "base_magdef": 0,
            "current_power": 30,
            "current_stamina": 31,
            "current_speed": 32,
            "current_magic": 33,
            "current_hit": 34,
            "current_evade": 35,
            "current_magdef": 0,
            "current_attack": 0,
            "current_defense": 0,
        },
        "equipment": {
            "weapon": 0x100,
            "armor": 0x200,
            "helmet": 0x300,
            "accessory": 0x400,
        },
    }


def test_adapter_assigns_core_field_confidence() -> None:
    ir = _extract_ir()
    confidence = cast(dict[str, Any], ir["confidence"])

    assert confidence["canonical.names"] == "confirmed"
    assert confidence["canonical.party.active"] == "confirmed"
    assert confidence["canonical.characters"] == "provisional"
    assert confidence["canonical.characters.level"] == "confirmed"
    assert confidence["canonical.characters.current_hp"] == "confirmed"
    assert confidence["canonical.characters.max_hp"] == "confirmed"
    assert confidence["canonical.characters.current_mp"] == "confirmed"
    assert confidence["canonical.characters.max_mp"] == "confirmed"
    assert confidence["canonical.characters.exp"] == "confirmed"
    assert confidence["canonical.characters.stats"] == "confirmed"
    assert confidence["canonical.characters.equipment"] == "confirmed"
    assert confidence["canonical.progress.timer"] == "confirmed"
    assert confidence["canonical.progress.world"] == "confirmed"
    assert confidence["canonical.progress.position"] == "confirmed"
    assert confidence["canonical.progress.story_state"] == "unknown"


def test_adapter_extracts_ds_inventory_entries_on_checksum_valid_slot() -> None:
    adapter = DsSaveAdapter()
    raw = bytearray(_make_raw_file())
    slot_with_items = _make_slot(
        silver_points=7,
        cat_food=3,
        money=12345,
        save_count=17,
        party=(0, 1, 2),
        inventory_entries={
            "weapon": [(0x0001, 1)],
            "consumable": [(0x4001, 5), (0x4090, 1)],
            "key_item": [(0x5002, 1)],
        },
    )
    raw[ds_abs(0, 0) : ds_abs(0, 0) + SLOT_SIZE] = slot_with_items
    rebuilt = bytes(raw)
    for slot_index in range(3):
        rebuilt = write_ds_slot_checksum(rebuilt, slot_index)

    ir = adapter.extract_ir(adapter.parse(rebuilt), 0).to_dict()
    inventory = cast(dict[str, Any], cast(dict[str, Any], ir["canonical"])["inventory"])

    assert inventory["mapping_ready"] is True
    assert inventory["canonical_items"] == []
    assert inventory["native_items"] == [
        {"category": "weapon", "ds_id": 0x0001, "count": 1},
        {"category": "consumable", "ds_id": 0x4001, "count": 5},
        {"category": "consumable", "ds_id": 0x4090, "count": 1},
        {"category": "key_item", "ds_id": 0x5002, "count": 1},
    ]


def test_adapter_suppresses_inventory_mapping_on_invalid_slot() -> None:
    adapter = DsSaveAdapter()
    raw = bytearray(_make_raw_file())
    raw[ds_abs(0, CHECKSUM_OFFSET) : ds_abs(0, CHECKSUM_OFFSET) + 4] = b"\x00" * 4

    ir = adapter.extract_ir(adapter.parse(bytes(raw)), 0).to_dict()
    inventory = cast(dict[str, Any], cast(dict[str, Any], ir["canonical"])["inventory"])

    assert inventory == {
        "native_items": [],
        "canonical_items": [],
        "mapping_ready": False,
    }


def test_adapter_emits_confirmed_empty_party_from_sentinel_only() -> None:
    ir = _extract_ir(1)
    meta = cast(dict[str, Any], ir["meta"])
    party = cast(dict[str, Any], cast(dict[str, Any], ir["canonical"])["party"])
    confidence = cast(dict[str, Any], ir["confidence"])

    assert meta["warnings"] == []
    assert party["active"] == []
    assert confidence["canonical.party.active"] == "confirmed"


def test_adapter_exposes_native_offsets_and_checksums() -> None:
    ir = _extract_ir()
    native = cast(dict[str, Any], ir["native"])
    native_source = cast(dict[str, Any], native["source"])
    format_specific = cast(dict[str, Any], native_source["format_specific"])
    raw_checksum = cast(dict[str, Any], native_source["raw_checksum"])
    offsets = cast(dict[str, Any], native_source["offsets"])

    assert format_specific["header_marker"] == "フォーマット済みファイルデータ"
    assert format_specific["party_ids"] == [0, 1, 2]
    assert format_specific["unknown_party_ids"] == []
    assert format_specific["character_status_blocks"][0] == {
        "name": "Crono",
        "block_index": 0,
        "local_offset": STATUS_BLOCK_OFFSET,
        "char_id": 0,
        "current_hp": 100,
        "max_hp": 150,
        "base_max_hp": 150,
        "current_mp": 20,
        "max_mp": 30,
        "level": 10,
        "stats": {
            "baseline_power": 0,
            "baseline_stamina": 0,
            "baseline_hit": 0,
            "baseline_evade": 0,
            "baseline_magic": 0,
            "baseline_magdef": 0,
            "base_power": 20,
            "base_stamina": 21,
            "base_speed": 22,
            "base_magic": 23,
            "base_hit": 24,
            "base_evade": 25,
            "base_magdef": 0,
            "current_power": 30,
            "current_stamina": 31,
            "current_speed": 32,
            "current_magic": 33,
            "current_hit": 34,
            "current_evade": 35,
            "current_magdef": 0,
            "current_attack": 0,
            "current_defense": 0,
        },
        "equipment": {
            "weapon": 0x100,
            "armor": 0x200,
            "helmet": 0x300,
            "accessory": 0x400,
        },
        "exp": 1000,
        "next_level_exp": 0,
    }
    assert offsets["character_names"] == [
        SLOT_BASE + NAME_OFFSET + index * NAME_STRIDE for index in range(7)
    ]
    assert offsets["epoch_name"] == [SLOT_BASE + EPOCH_NAME_OFFSET]
    assert offsets["timer"] == list(range(SLOT_BASE + TIMER_OFFSET, SLOT_BASE + TIMER_OFFSET + 4))
    assert offsets["timer_mirror"] == list(
        range(SLOT_BASE + TIMER_MIRROR_OFFSET, SLOT_BASE + TIMER_MIRROR_OFFSET + 4)
    )
    assert offsets["world"] == [SLOT_BASE + MAP_ID_OFFSET, SLOT_BASE + MAP_ID_OFFSET + 1]
    assert offsets["position"] == [
        SLOT_BASE + POSITION_WORD_OFFSET,
        SLOT_BASE + POSITION_WORD_OFFSET + 1,
    ]
    assert format_specific["progress_candidates"] == {
        "timer_mirror_seconds": 21600,
        "map_id_candidate": 464,
        "position_candidate": {"word": 5656, "x": 24, "y": 22},
        "era_indicator_candidate": 2,
    }
    assert raw_checksum["expected"] == raw_checksum["actual"]


def test_decode_character_status_blocks_returns_known_field_values() -> None:
    characters = decode_character_status_blocks(_make_slot())

    assert characters["Crono"].to_dict() == {
        "total_tp": 0,
        "next_tech_tp": 0,
        "tech_flags": 0,
        "level": 10,
        "exp": 1000,
        "next_level_exp": 0,
        "current_hp": 100,
        "max_hp": 150,
        "base_max_hp": 150,
        "current_mp": 20,
        "max_mp": 30,
        "stats": {
            "baseline_power": 0,
            "baseline_stamina": 0,
            "baseline_hit": 0,
            "baseline_evade": 0,
            "baseline_magic": 0,
            "baseline_magdef": 0,
            "base_power": 20,
            "base_stamina": 21,
            "base_speed": 22,
            "base_magic": 23,
            "base_hit": 24,
            "base_evade": 25,
            "base_magdef": 0,
            "current_power": 30,
            "current_stamina": 31,
            "current_speed": 32,
            "current_magic": 33,
            "current_hit": 34,
            "current_evade": 35,
            "current_magdef": 0,
            "current_attack": 0,
            "current_defense": 0,
        },
        "equipment": {
            "weapon": 0x100,
            "armor": 0x200,
            "helmet": 0x300,
            "accessory": 0x400,
        },
    }


def test_build_status_block_report_exposes_confirmed_experience() -> None:
    report = build_status_block_report(_make_slot())

    assert report[0]["name"] == "Crono"
    assert report[0]["exp"] == 1000
    assert report[0]["next_level_exp"] == 0


def test_build_progress_candidate_report_exposes_confirmed_timer_and_candidates() -> None:
    report = build_progress_candidate_report(_make_slot())

    assert report == {
        "timer_mirror_seconds": 21600,
        "map_id_candidate": 464,
        "position_candidate": {"word": 5656, "x": 24, "y": 22},
        "era_indicator_candidate": 2,
    }


def test_decode_position_returns_confirmed_xy_pair() -> None:
    assert decode_position(_make_slot()) == {"x": 24, "y": 22}


def test_build_position_candidate_includes_raw_word_and_xy() -> None:
    assert build_position_candidate(_make_slot()) == {"word": 5656, "x": 24, "y": 22}


def test_adapter_preserves_unknown_party_ids_in_native_data() -> None:
    raw = bytearray(_make_raw_file())
    slot_start = ds_abs(0, 0)
    raw[slot_start + PARTY_OFFSET : slot_start + PARTY_OFFSET + 3] = b"\x00\x63\x02"
    raw = bytearray(write_ds_slot_checksum(bytes(raw), 0))

    ir = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(bytes(raw)), 0).to_dict()
    meta = cast(dict[str, Any], ir["meta"])
    canonical = cast(dict[str, Any], ir["canonical"])
    party = cast(dict[str, Any], canonical["party"])
    native = cast(dict[str, Any], ir["native"])
    format_specific = cast(
        dict[str, Any], cast(dict[str, Any], native["source"])["format_specific"]
    )
    confidence = cast(dict[str, Any], ir["confidence"])

    assert format_specific["party_ids"] == [0, 99, 2]
    assert party["active"] == [
        PARTY_ID_TO_NAME[value]
        for value in format_specific["party_ids"]
        if value in PARTY_ID_TO_NAME
    ]
    assert format_specific["unknown_party_ids"] == [99]
    assert confidence["canonical.party.active"] == "provisional"
    assert meta["warnings"] == [
        "unknown DS party IDs preserved in native.source.format_specific.unknown_party_ids"
    ]


def test_adapter_downgrades_name_confidence_for_replacement_decodes() -> None:
    raw = bytearray(_make_raw_file())
    slot_start = ds_abs(0, 0)
    raw[slot_start + NAME_OFFSET : slot_start + NAME_OFFSET + NAME_TEXT_LENGTH] = _encode_ds_text(
        raw=b"\xff"
    )
    raw = bytearray(write_ds_slot_checksum(bytes(raw), 0))

    ir = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(bytes(raw)), 0).to_dict()
    meta = cast(dict[str, Any], ir["meta"])
    canonical = cast(dict[str, Any], ir["canonical"])
    names = cast(dict[str, Any], canonical["names"])
    name_characters = cast(dict[str, Any], names["characters"])
    confidence = cast(dict[str, Any], ir["confidence"])

    assert name_characters["Crono"] == "�"
    assert confidence["canonical.names"] == "provisional"
    assert meta["warnings"][0] == "unsupported DS Shift_JIS bytes rendered as replacement text"
    assert "DS names contain invalid Shift_JIS (Crono)" in meta["warnings"][1]


def test_extract_ir_rejects_out_of_range_slot_index() -> None:
    adapter = DsSaveAdapter()
    save_file = adapter.parse(_make_raw_file())

    for slot_index in (-1, 3):
        try:
            adapter.extract_ir(save_file, slot_index)
        except DsAdapterError as exc:
            assert "slot index out of range" in str(exc)
        else:
            raise AssertionError("expected DsAdapterError")


def test_extract_ir_suppresses_promoted_progress_fields_for_invalid_slot() -> None:
    raw = bytearray(_make_raw_file())
    slot_start = ds_abs(0, 0)
    raw[slot_start + MAP_ID_OFFSET : slot_start + MAP_ID_OFFSET + 2] = (999).to_bytes(2, "little")
    raw[slot_start + POSITION_WORD_OFFSET : slot_start + POSITION_WORD_OFFSET + 2] = bytes((88, 77))
    raw[slot_start + CHECKSUM_OFFSET : slot_start + CHECKSUM_OFFSET + 4] = b"\x00\x00\x00\x00"

    ir = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(bytes(raw)), 0).to_dict()
    progress = cast(dict[str, Any], cast(dict[str, Any], ir["canonical"])["progress"])
    confidence = cast(dict[str, Any], ir["confidence"])
    native = cast(dict[str, Any], ir["native"])
    format_specific = cast(
        dict[str, Any], cast(dict[str, Any], native["source"])["format_specific"]
    )

    assert progress == {
        "timer": None,
        "world": None,
        "position": None,
        "story_state": None,
    }
    assert confidence["canonical.progress.timer"] == "unknown"
    assert confidence["canonical.progress.world"] == "unknown"
    assert confidence["canonical.progress.position"] == "unknown"
    assert format_specific["progress_candidates"] == {
        "timer_mirror_seconds": 21600,
        "map_id_candidate": 999,
        "position_candidate": {"word": 19800, "x": 88, "y": 77},
        "era_indicator_candidate": 2,
    }


def test_era_candidate_excludes_independent_neighbor_byte() -> None:
    slot = bytearray(_make_slot())
    slot[ERA_INDICATOR_OFFSET : ERA_INDICATOR_OFFSET + 2] = bytes((5, 0xA7))

    assert build_progress_candidate_report(bytes(slot))["era_indicator_candidate"] == 5


def test_read_helpers_reject_out_of_bounds_offsets() -> None:
    data = b"\x01\x02\x03"

    for reader in (lambda: read_u32le(data, 0), lambda: ds_abs(0, SLOT_SIZE)):
        try:
            reader()
        except DsAdapterError as exc:
            assert "out of range" in str(exc) or "read out of bounds" in str(exc)
        else:
            raise AssertionError("expected DsAdapterError")


def test_status_block_matches_emulator_character_menu() -> None:
    slot = bytearray(SLOT_SIZE)
    # Literal bytes from the early US save, checked against its equipment menu.
    block = bytearray(0x60)
    block[0x08:0x1A] = bytes.fromhex("53 00 53 00 0A 00 0A 00 53 00 06 09 0C 05 08 08 03 02")
    block[0x1A] = 0xAA  # Adjacent data must not be included in the one-byte level.
    block[0x1C:0x20] = bytes.fromhex("2A 00 00 00")
    block[0x44:0x4C] = bytes.fromhex("06 09 0D 05 08 08 03 09")
    slot[0x45C:0x4BC] = block

    character = decode_character_status_blocks(bytes(slot))["Crono"]

    assert character.level == 2
    assert character.current_hp == 83
    assert character.max_hp == 83
    assert character.current_mp == 10
    assert character.max_mp == 10
    assert character.stats == {
        "baseline_power": 0,
        "baseline_stamina": 0,
        "baseline_hit": 0,
        "baseline_evade": 0,
        "baseline_magic": 0,
        "baseline_magdef": 0,
        "base_power": 6,
        "base_stamina": 9,
        "base_speed": 12,
        "base_magic": 5,
        "base_hit": 8,
        "base_evade": 8,
        "base_magdef": 3,
        "current_power": 6,
        "current_stamina": 9,
        "current_speed": 13,
        "current_magic": 5,
        "current_hit": 8,
        "current_evade": 8,
        "current_magdef": 3,
        "current_attack": 9,
        "current_defense": 0,
    }


def test_status_block_matches_unequal_ayla_menu_values() -> None:
    slot = bytearray(SLOT_SIZE)
    # Ayla in the loaded 22851 slot 2: menu HP 250/999 and MP 72/99.
    block_start = 0x45C + 5 * 0x60
    slot[block_start + 0x08 : block_start + 0x10] = bytes.fromhex("E7 03 FA 00 63 00 48 00")
    slot[block_start + 0x16 : block_start + 0x1A] = bytes.fromhex("3B 43 63 46")
    slot[block_start + 0x48 : block_start + 0x4C] = bytes.fromhex("3B 43 63 FF")

    character = decode_character_status_blocks(bytes(slot))["Ayla"]

    assert character.current_hp == 250
    assert character.max_hp == 999
    assert character.current_mp == 72
    assert character.max_mp == 99
    assert character.level == 70
    assert character.stats is not None
    assert character.stats["base_hit"] == 59
    assert character.stats["base_evade"] == 67
    assert character.stats["current_hit"] == 59
    assert character.stats["current_evade"] == 67


def test_status_block_reads_distinct_combat_caches_and_experience_fields() -> None:
    slot = bytearray(SLOT_SIZE)
    block = 0x45C
    slot[block + 0x18] = 7
    slot[block + 0x1C : block + 0x20] = bytes.fromhex("56 34 12 00")
    slot[block + 0x3A : block + 0x3D] = bytes.fromhex("32 01 AA")
    slot[block + 0x3E : block + 0x44] = bytes((11, 22, 33, 44, 55, 66))
    slot[block + 0x49 : block + 0x4E] = bytes.fromhex("43 1F 63 58 AA")

    character = decode_character_status_blocks(bytes(slot))["Crono"]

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


def test_status_block_reads_current_base_and_effective_hp_separately() -> None:
    slot = bytearray(SLOT_SIZE)
    slot[0x464:0x468] = bytes.fromhex("96 00 64 00")
    slot[0x46C:0x46E] = bytes.fromhex("78 00")

    character = decode_character_status_blocks(bytes(slot))["Crono"]

    assert character.current_hp == 100
    assert character.base_max_hp == 120
    assert character.max_hp == 150
