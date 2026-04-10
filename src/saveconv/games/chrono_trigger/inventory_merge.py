"""Template-aware inventory merge helpers for Chrono Trigger.

These helpers deliberately stop at normalized merge semantics. They do not write
raw DS bytes and do not by themselves widen the shipping inventory write surface.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Final, Literal, cast

from saveconv.games.chrono_trigger.crosswalk import (
    Category,
    categorize_snes_id,
    ds_to_snes_shared_item,
    snes_equipment_to_ds,
    snes_to_ds_item,
)

InventoryIssueKind = Literal[
    "unmapped_source_id",
    "dummy_source_id",
    "duplicate_target_shared_id",
    "target_only_preserved",
    "target_overlap_preserved",
    "capacity_overflow",
    "equipped_count_underflow",
]

CATEGORIES: Final[tuple[Category, ...]] = (
    "weapon",
    "armor",
    "helmet",
    "accessory",
    "consumable",
    "key_item",
)

EQUIPMENT_SLOT_TO_CATEGORY: Final[dict[str, Category]] = {
    "weapon": "weapon",
    "armor": "armor",
    "helmet": "helmet",
    "accessory": "accessory",
}


@dataclass(frozen=True, slots=True)
class DsInventoryEntry:
    """One DS inventory entry in normalized form."""

    ds_id: int
    count: int


@dataclass(frozen=True, slots=True)
class InventoryMergeIssue:
    """One merge issue emitted by normalization or category merge."""

    kind: InventoryIssueKind
    message: str
    category: Category | None = None
    ds_id: int | None = None
    snes_id: int | None = None


@dataclass(frozen=True, slots=True)
class NormalizedInventory:
    """Normalized SNES-side unequipped inventory counts grouped by category."""

    counts_by_category: dict[Category, dict[int, int]]
    issues: tuple[InventoryMergeIssue, ...]


@dataclass(frozen=True, slots=True)
class CategoryMergeResult:
    """Merged DS category entries plus issue trail."""

    entries: tuple[DsInventoryEntry, ...]
    issues: tuple[InventoryMergeIssue, ...]


def normalize_snes_inventory(
    native_items: list[object],
    characters: dict[str, object],
) -> NormalizedInventory:
    """Normalize SNES inventory into DS category-prefixed count maps.

    Inventory counts are converted to DS IDs and then reduced by equipped copies
    already carried in the source character equipment blocks.
    """

    counts: dict[Category, Counter[int]] = {category: Counter() for category in CATEGORIES}
    issues: list[InventoryMergeIssue] = []

    _accumulate_source_items(native_items, counts=counts, issues=issues)
    _subtract_equipped_items(characters, counts=counts, issues=issues)

    normalized_counts: dict[Category, dict[int, int]] = {
        category: {
            ds_id: count
            for ds_id, count in sorted(counter.items())
            if count > 0
        }
        for category, counter in counts.items()
    }
    return NormalizedInventory(
        counts_by_category=normalized_counts,
        issues=tuple(issues),
    )


def _accumulate_source_items(
    native_items: list[object],
    *,
    counts: dict[Category, Counter[int]],
    issues: list[InventoryMergeIssue],
) -> None:
    """Crosswalk SNES native items into per-category DS ID counts."""

    for raw_item in native_items:
        if not isinstance(raw_item, dict):
            continue
        raw_item_dict = cast(dict[str, object], raw_item)
        snes_id = raw_item_dict.get("snes_id")
        count = raw_item_dict.get("count")
        if not isinstance(snes_id, int) or not isinstance(count, int):
            continue
        if snes_id == 0 or count <= 0:
            continue
        result = snes_to_ds_item(snes_id)
        if result is None:
            category = categorize_snes_id(snes_id)
            kind: InventoryIssueKind = (
                "dummy_source_id" if category == "weapon" else "unmapped_source_id"
            )
            issues.append(
                InventoryMergeIssue(
                    kind=kind,
                    category=category,
                    snes_id=snes_id,
                    message=f"source SNES item 0x{snes_id:02X} has no supported DS merge target",
                )
            )
            continue
        counts[result.category][result.ds_id] += count


def _subtract_equipped_items(
    characters: dict[str, object],
    *,
    counts: dict[Category, Counter[int]],
    issues: list[InventoryMergeIssue],
) -> None:
    """Subtract equipped source items from normalized inventory counts."""

    for character in characters.values():
        if not isinstance(character, dict):
            continue
        character_dict = cast(dict[str, object], character)
        equipment = character_dict.get("equipment")
        if not isinstance(equipment, dict):
            continue
        _subtract_character_equipment(
            cast(dict[str, object], equipment),
            counts=counts,
            issues=issues,
        )


def _subtract_character_equipment(
    equipment: dict[str, object],
    *,
    counts: dict[Category, Counter[int]],
    issues: list[InventoryMergeIssue],
) -> None:
    """Subtract one character's equipped copies from source inventory counts."""

    for slot_name, category in EQUIPMENT_SLOT_TO_CATEGORY.items():
        snes_id = equipment.get(slot_name)
        if not isinstance(snes_id, int) or snes_id == 0:
            continue
        ds_id = snes_equipment_to_ds(snes_id)
        if ds_id is None:
            continue
        current = counts[category].get(ds_id, 0)
        if current <= 0:
            issues.append(
                InventoryMergeIssue(
                    kind="equipped_count_underflow",
                    category=category,
                    ds_id=ds_id,
                    snes_id=snes_id,
                    message=(
                        f"equipped source item 0x{snes_id:02X} exceeds normalized "
                        f"{category} inventory count"
                    ),
                )
            )
            counts[category][ds_id] = 0
            continue
        counts[category][ds_id] = current - 1


def merge_inventory_category(
    *,
    category: Category,
    source_counts: dict[int, int],
    target_entries: list[DsInventoryEntry],
    capacity: int,
) -> CategoryMergeResult:
    """Merge one DS category using the conservative template-aware policy."""

    issues: list[InventoryMergeIssue] = []
    merged_entries: list[DsInventoryEntry] = []
    seen_source_ids: set[int] = set()
    duplicate_shared_ids = _find_duplicate_shared_target_ids(target_entries)
    reported_duplicate_ids: set[int] = set()

    for entry in target_entries:
        shared = ds_to_snes_shared_item(entry.ds_id)
        if shared is None:
            issues.append(
                InventoryMergeIssue(
                    kind="target_only_preserved",
                    category=category,
                    ds_id=entry.ds_id,
                    message=f"preserved target-only {category} item 0x{entry.ds_id:04X}",
                )
            )
            merged_entries.append(entry)
            continue

        if entry.ds_id in duplicate_shared_ids:
            if entry.ds_id not in reported_duplicate_ids:
                issues.append(
                    InventoryMergeIssue(
                        kind="duplicate_target_shared_id",
                        category=category,
                        ds_id=entry.ds_id,
                        snes_id=shared.ds_id,
                        message=(
                            f"preserved duplicated target {category} item 0x{entry.ds_id:04X} "
                            "because duplicate shared IDs make merge ordering ambiguous"
                        ),
                    )
                )
                reported_duplicate_ids.add(entry.ds_id)
            seen_source_ids.add(entry.ds_id)
            merged_entries.append(entry)
            continue

        if entry.ds_id in source_counts:
            merged_entries.append(
                DsInventoryEntry(ds_id=entry.ds_id, count=source_counts[entry.ds_id])
            )
            seen_source_ids.add(entry.ds_id)
            continue

        issues.append(
            InventoryMergeIssue(
                kind="target_overlap_preserved",
                category=category,
                ds_id=entry.ds_id,
                snes_id=shared.ds_id,
                message=(
                    f"preserved target {category} item 0x{entry.ds_id:04X} "
                    "because destructive deletion is not yet safe"
                ),
            )
        )
        merged_entries.append(entry)

    new_entries = [
        DsInventoryEntry(ds_id=ds_id, count=count)
        for ds_id, count in sorted(source_counts.items())
        if ds_id not in seen_source_ids
    ]

    remaining_capacity = max(0, capacity - len(merged_entries))
    merged_entries.extend(new_entries[:remaining_capacity])

    for dropped in new_entries[remaining_capacity:]:
        issues.append(
            InventoryMergeIssue(
                kind="capacity_overflow",
                category=category,
                ds_id=dropped.ds_id,
                message=(
                    f"dropped source-derived {category} item 0x{dropped.ds_id:04X} "
                    "because the target category array is full"
                ),
            )
        )

    return CategoryMergeResult(entries=tuple(merged_entries), issues=tuple(issues))


def _find_duplicate_shared_target_ids(target_entries: list[DsInventoryEntry]) -> set[int]:
    """Return shared DS IDs that appear more than once in one target category array."""

    counts: Counter[int] = Counter()
    for entry in target_entries:
        if ds_to_snes_shared_item(entry.ds_id) is None:
            continue
        counts[entry.ds_id] += 1
    return {ds_id for ds_id, count in counts.items() if count > 1}
