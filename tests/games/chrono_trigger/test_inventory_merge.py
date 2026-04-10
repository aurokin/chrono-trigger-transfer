from __future__ import annotations

from saveconv.games.chrono_trigger.inventory_merge import (
    DsInventoryEntry,
    merge_inventory_category,
    normalize_snes_inventory,
)


def test_normalize_snes_inventory_crosswalks_items_and_subtracts_equipped_copies() -> None:
    normalized = normalize_snes_inventory(
        native_items=[
            {"snes_id": 0x01, "count": 3},
            {"snes_id": 0xBD, "count": 2},
        ],
        characters={
            "Crono": {"equipment": {"weapon": 0x01, "armor": None, "helmet": 0, "accessory": 0}},
            "Marle": {"equipment": {"weapon": 0x01, "armor": None, "helmet": 0, "accessory": 0}},
        },
    )

    assert normalized.counts_by_category["weapon"] == {0x0001: 1}
    assert normalized.counts_by_category["consumable"] == {0x4001: 2}
    assert normalized.issues == ()


def test_normalize_snes_inventory_reports_dummy_and_underflow_cases() -> None:
    normalized = normalize_snes_inventory(
        native_items=[
            {"snes_id": 0x1B, "count": 1},
            {"snes_id": 0x01, "count": 1},
        ],
        characters={
            "Crono": {"equipment": {"weapon": 0x01, "armor": None, "helmet": 0, "accessory": 0}},
            "Marle": {"equipment": {"weapon": 0x01, "armor": None, "helmet": 0, "accessory": 0}},
        },
    )

    assert normalized.counts_by_category["weapon"] == {}
    assert [issue.kind for issue in normalized.issues] == [
        "dummy_source_id",
        "equipped_count_underflow",
    ]


def test_normalize_snes_inventory_ignores_invalid_and_zeroish_source_entries() -> None:
    normalized = normalize_snes_inventory(
        native_items=[
            "not-a-dict",
            {"snes_id": "bad", "count": 2},
            {"snes_id": 0x01, "count": "bad"},
            {"snes_id": 0x01, "count": 0},
        ],
        characters={},
    )

    assert normalized.counts_by_category["weapon"] == {}
    assert normalized.issues == ()


def test_normalize_snes_inventory_ignores_invalid_character_and_dummy_equipment() -> None:
    normalized = normalize_snes_inventory(
        native_items=[{"snes_id": 0xBD, "count": 1}],
        characters={
            "Crono": "not-a-dict",
            "Marle": {"equipment": "not-a-dict"},
            "Lucca": {"equipment": {"weapon": 0x1B, "armor": None, "helmet": 0, "accessory": 0}},
        },
    )

    assert normalized.counts_by_category["consumable"] == {0x4001: 1}
    assert normalized.issues == ()


def test_merge_inventory_category_preserves_target_only_and_target_overlap_entries() -> None:
    merged = merge_inventory_category(
        category="consumable",
        source_counts={0x4001: 4, 0x4002: 1},
        target_entries=[
            DsInventoryEntry(ds_id=0x4001, count=2),
            DsInventoryEntry(ds_id=0x4019, count=7),
            DsInventoryEntry(ds_id=0x4003, count=9),
        ],
        capacity=10,
    )

    assert merged.entries == (
        DsInventoryEntry(ds_id=0x4001, count=4),
        DsInventoryEntry(ds_id=0x4019, count=7),
        DsInventoryEntry(ds_id=0x4003, count=9),
        DsInventoryEntry(ds_id=0x4002, count=1),
    )
    assert [issue.kind for issue in merged.issues] == [
        "target_only_preserved",
        "target_overlap_preserved",
    ]


def test_merge_inventory_category_reports_capacity_overflow_for_new_source_items() -> None:
    merged = merge_inventory_category(
        category="weapon",
        source_counts={0x0001: 1, 0x0002: 1, 0x0003: 1},
        target_entries=[
            DsInventoryEntry(ds_id=0x005A, count=1),
            DsInventoryEntry(ds_id=0x0001, count=9),
        ],
        capacity=3,
    )

    assert merged.entries == (
        DsInventoryEntry(ds_id=0x005A, count=1),
        DsInventoryEntry(ds_id=0x0001, count=1),
        DsInventoryEntry(ds_id=0x0002, count=1),
    )
    assert [issue.kind for issue in merged.issues] == [
        "target_only_preserved",
        "capacity_overflow",
    ]


def test_merge_inventory_category_preserves_duplicate_shared_target_ids() -> None:
    merged = merge_inventory_category(
        category="consumable",
        source_counts={0x4001: 4, 0x4002: 1},
        target_entries=[
            DsInventoryEntry(ds_id=0x4001, count=2),
            DsInventoryEntry(ds_id=0x4001, count=3),
            DsInventoryEntry(ds_id=0x4003, count=9),
        ],
        capacity=10,
    )

    assert merged.entries == (
        DsInventoryEntry(ds_id=0x4001, count=2),
        DsInventoryEntry(ds_id=0x4001, count=3),
        DsInventoryEntry(ds_id=0x4003, count=9),
        DsInventoryEntry(ds_id=0x4002, count=1),
    )
    assert [issue.kind for issue in merged.issues] == [
        "duplicate_target_shared_id",
        "target_overlap_preserved",
    ]
