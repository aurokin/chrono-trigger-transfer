from __future__ import annotations

from saveconv.games.chrono_trigger.crosswalk import (
    DS_ACCESSORY_PREFIX,
    DS_ARMOR_PREFIX,
    DS_CONSUMABLE_PREFIX,
    DS_HELMET_PREFIX,
    DS_KEY_ITEM_PREFIX,
    DS_WEAPON_PREFIX,
    CrosswalkResult,
    categorize_snes_id,
    snes_equipment_to_ds,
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
    assert snes_to_ds_item(0xD5) == CrosswalkResult(
        DS_KEY_ITEM_PREFIX | 0x0001,
        "key_item",
    )


def test_snes_equipment_to_ds_delegates_to_item_crosswalk() -> None:
    assert snes_equipment_to_ds(0) is None
    assert snes_equipment_to_ds(0x1B) is None
    assert snes_equipment_to_ds(0x01) == DS_WEAPON_PREFIX | 0x01
