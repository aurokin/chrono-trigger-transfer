from __future__ import annotations

import pytest

from saveconv.games.chrono_trigger.crosswalk import (
    ACCESSORY_SHARED_COUNT,
    ARMOR_SHARED_COUNT,
    CONSUMABLE_SHARED_COUNT,
    DS_ACCESSORY_PREFIX,
    DS_ARMOR_PREFIX,
    DS_CONSUMABLE_PREFIX,
    DS_HELMET_PREFIX,
    DS_KEY_ITEM_PREFIX,
    DS_WEAPON_PREFIX,
    HELMET_SHARED_COUNT,
    KEY_ITEM_SHARED_COUNT,
    CrosswalkResult,
    categorize_snes_id,
    ds_slot_equipment_to_snes,
    ds_to_snes_shared_item,
    snes_equipment_to_ds,
    snes_slot_equipment_to_ds,
    snes_to_ds_item,
)


def test_categorize_snes_id_covers_all_known_ranges() -> None:
    assert categorize_snes_id(0x01) == "weapon"
    assert categorize_snes_id(0x5B) == "armor"
    assert categorize_snes_id(0x7C) == "helmet"
    assert categorize_snes_id(0x95) == "accessory"
    assert categorize_snes_id(0xBD) == "consumable"
    assert categorize_snes_id(0xD5) == "key_item"
    assert categorize_snes_id(0xFF) is None


def test_snes_to_ds_item_handles_empty_unknown_and_dummy_ids() -> None:
    assert snes_to_ds_item(0) is None
    assert snes_to_ds_item(0xFF) is None
    assert snes_to_ds_item(0x1B) is None


def test_snes_to_ds_item_maps_every_supported_category() -> None:
    assert snes_to_ds_item(0x01) == CrosswalkResult(DS_WEAPON_PREFIX | 0x01, "weapon")
    assert snes_to_ds_item(0x5B) == CrosswalkResult(DS_ARMOR_PREFIX | 0x0001, "armor")
    assert snes_to_ds_item(0x7C) == CrosswalkResult(DS_HELMET_PREFIX | 0x0001, "helmet")
    assert snes_to_ds_item(0x95) == CrosswalkResult(
        DS_ACCESSORY_PREFIX | 0x0001,
        "accessory",
    )
    assert snes_to_ds_item(0xBD) == CrosswalkResult(
        DS_CONSUMABLE_PREFIX | 0x0001,
        "consumable",
    )
    assert snes_to_ds_item(0xD0) == CrosswalkResult(
        DS_KEY_ITEM_PREFIX | 0x0001,
        "key_item",
    )


def test_snes_equipment_to_ds_delegates_to_item_crosswalk() -> None:
    assert snes_equipment_to_ds(0) is None
    assert snes_equipment_to_ds(0x1B) is None
    assert snes_equipment_to_ds(0x01) == DS_WEAPON_PREFIX | 0x01


def test_ds_to_snes_shared_item_maps_shared_ids_back_to_snes() -> None:
    assert ds_to_snes_shared_item(DS_WEAPON_PREFIX | 0x01) == CrosswalkResult(0x01, "weapon")
    assert ds_to_snes_shared_item(DS_ARMOR_PREFIX | 0x0001) == CrosswalkResult(0x5B, "armor")
    assert ds_to_snes_shared_item(DS_HELMET_PREFIX | 0x0001) == CrosswalkResult(0x7C, "helmet")
    assert ds_to_snes_shared_item(DS_ACCESSORY_PREFIX | 0x0001) == CrosswalkResult(
        0x95, "accessory"
    )
    assert ds_to_snes_shared_item(DS_CONSUMABLE_PREFIX | 0x0001) == CrosswalkResult(
        0xBD, "consumable"
    )
    assert ds_to_snes_shared_item(DS_KEY_ITEM_PREFIX | 0x0001) == CrosswalkResult(0xD0, "key_item")


def test_ds_to_snes_shared_item_rejects_ds_exclusive_dummy_and_unknown_ids() -> None:
    assert ds_to_snes_shared_item(0) is None
    assert ds_to_snes_shared_item(DS_WEAPON_PREFIX | 0x1B) is None
    assert ds_to_snes_shared_item(DS_ARMOR_PREFIX | (ARMOR_SHARED_COUNT + 1)) is None
    assert ds_to_snes_shared_item(DS_HELMET_PREFIX | (HELMET_SHARED_COUNT + 1)) is None
    assert ds_to_snes_shared_item(DS_ACCESSORY_PREFIX | (ACCESSORY_SHARED_COUNT + 1)) is None
    assert ds_to_snes_shared_item(DS_CONSUMABLE_PREFIX | (CONSUMABLE_SHARED_COUNT + 1)) is None
    assert ds_to_snes_shared_item(DS_KEY_ITEM_PREFIX | (KEY_ITEM_SHARED_COUNT + 1)) is None


@pytest.mark.parametrize("ds_id", [-1, 0x0102, 0x1101, 0x2101, 0x3101, 0x4101, 0x5101, 0x10001])
def test_ds_to_snes_shared_item_does_not_alias_malformed_ids(ds_id: int) -> None:
    assert ds_to_snes_shared_item(ds_id) is None


def test_rom_confirmed_barter_and_pendant_boundary() -> None:
    # DS ARM9 02040238 converts legacy IDs directly; both ROM name tables agree.
    assert snes_to_ds_item(0xCF) == CrosswalkResult(0x4013, "consumable")
    assert ds_to_snes_shared_item(0x4014) is None
    for snes_id in range(0xD0, 0xE8):
        ds_id = 0x5001 + snes_id - 0xD0
        assert snes_to_ds_item(snes_id) == CrosswalkResult(ds_id, "key_item")
        assert ds_to_snes_shared_item(ds_id) == CrosswalkResult(snes_id, "key_item")
    assert snes_to_ds_item(0xD6) == CrosswalkResult(0x5007, "key_item")


@pytest.mark.parametrize(
    ("slot", "snes_id", "ds_id"),
    [
        ("weapon", 0x00, 0x0000),
        ("armor", 0x5A, 0x1000),
        ("helmet", 0x7B, 0x2000),
        ("accessory", 0x94, 0x3000),
        ("armor", 0x5B, 0x1001),
        ("accessory", 0x95, 0x3001),
    ],
)
def test_slot_equipment_maps_empty_placeholders_and_items_both_ways(
    slot: str, snes_id: int, ds_id: int
) -> None:
    assert snes_slot_equipment_to_ds(slot, snes_id) == ds_id
    assert ds_slot_equipment_to_snes(slot, ds_id) == snes_id


def test_slot_equipment_refuses_another_category() -> None:
    assert snes_slot_equipment_to_ds("helmet", 0x5B) is None  # an armor ID
    assert ds_slot_equipment_to_snes("weapon", 0x1001) is None
