"""Inventory planner for Chrono Trigger."""

from __future__ import annotations

from collections import Counter
from typing import cast

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PlanLoss,
    PreservedTargetFeature,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.adapters.ds import INVENTORY_ENTRY_SIZE, INVENTORY_LAYOUT
from saveconv.games.chrono_trigger.inventory_merge import (
    CATEGORIES,
    Category,
    DsInventoryEntry,
    InventoryMergeIssue,
    merge_inventory_category,
    normalize_snes_inventory,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.common import blocked_plan, planner_meta
from saveconv.games.chrono_trigger.planners.snes_bag import capture_order

_ORDINARY_INVENTORY_LAYOUT = tuple(entry for entry in INVENTORY_LAYOUT if entry[0] != "key_item")


class InventoryPlanner:
    """Plan template-aware DS inventory writes when source and target are decodable."""

    field_group = "inventory"
    _SOURCE_BLOCKED_REASON = "source inventory mapping is not ready"
    _TARGET_BLOCKED_REASON = "safe inventory merge requires decoded target template inventory"
    _MALFORMED_TARGET_REASON = "target DS inventory decode is malformed; preserving target"

    def build_plan(
        self,
        *,
        source: object,
        source_slot: int | None,
        target: object,
        target_slot: int | None,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
    ):
        del policy
        source_ir = source
        if not isinstance(source_ir, ChronoTriggerIr):
            raise TypeError("inventory planner expects ChronoTriggerIr source")
        meta = planner_meta(
            source_format=source_ir.meta["source"]["format"],
            target_format=profile.target_format,
            target_profile=profile.profile_id,
            source_slot=source_slot,
            target_slot=target_slot,
        )
        if not profile.can_write(self.field_group):
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="target profile does not allow inventory writes",
            )
        source_inventory = source_ir.canonical["inventory"]
        if not source_inventory.get("mapping_ready"):
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason=self._SOURCE_BLOCKED_REASON,
            )
        if not isinstance(target, ChronoTriggerIr):
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason=self._TARGET_BLOCKED_REASON,
            )
        target_inventory = target.canonical["inventory"]
        if not target_inventory.get("mapping_ready"):
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason=self._TARGET_BLOCKED_REASON,
            )

        normalized = normalize_snes_inventory(
            source_inventory.get("native_items", []),
        )
        target_entries = _group_target_entries(target_inventory.get("native_items", []))
        if target_entries is None:
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason=self._MALFORMED_TARGET_REASON,
            )

        issues: list[PlanIssue] = []
        losses: list[PlanLoss] = []
        preserved: list[PreservedTargetFeature] = []
        writes: list[PatchWrite] = []

        for merge_issue in normalized.issues:
            _append_merge_issue(merge_issue, issues=issues, losses=losses, preserved=preserved)

        _preserve_key_items(
            source_counts=normalized.counts_by_category.get("key_item", {}),
            target_entries=target_entries["key_item"],
            losses=losses,
            preserved=preserved,
        )
        for category, base_offset, capacity in _ORDINARY_INVENTORY_LAYOUT:
            result = merge_inventory_category(
                category=category,
                source_counts=normalized.counts_by_category.get(category, {}),
                target_entries=target_entries[category],
                capacity=capacity,
            )
            for merge_issue in result.issues:
                _append_merge_issue(
                    merge_issue,
                    issues=issues,
                    losses=losses,
                    preserved=preserved,
                )
            _append_inventory_writes(
                category=category,
                base_offset=base_offset,
                capacity=capacity,
                entries=result.entries,
                writes=writes,
                issues=issues,
                losses=losses,
            )

        return ConversionPlan(
            meta=meta,
            owned_field_groups=(self.field_group,),
            writes=tuple(writes),
            sidecar_captures=capture_order(source_ir),
            issues=tuple(issues),
            losses=tuple(losses),
            preserved_target_features=tuple(preserved),
        )


def _preserve_key_items(
    *,
    source_counts: dict[int, int],
    target_entries: list[DsInventoryEntry],
    losses: list[PlanLoss],
    preserved: list[PreservedTargetFeature],
) -> None:
    reason = "key items follow preserved DS template story state"
    preserved.append(
        PreservedTargetFeature(
            field="canonical.inventory.key_item",
            class_="preserve_target",
            reason=reason,
        )
    )
    target_counts: Counter[int] = Counter()
    for entry in target_entries:
        target_counts[entry.ds_id] += entry.count
    for ds_id, count in source_counts.items():
        target_count = target_counts[ds_id]
        if count != target_count:
            losses.append(
                PlanLoss(
                    field=f"canonical.inventory.key_item[0x{ds_id:04X}]",
                    class_="lossy",
                    reason=reason,
                    source_value={"ds_id": ds_id, "count": count},
                    written_value=target_count,
                    severity="warning",
                )
            )


def _group_target_entries(
    native_items: list[object],
) -> dict[Category, list[DsInventoryEntry]] | None:
    """Group normalized DS template inventory entries by category."""

    grouped: dict[Category, list[DsInventoryEntry]] = {category: [] for category in CATEGORIES}
    for raw_item in native_items:
        if not isinstance(raw_item, dict):
            return None
        item = cast(dict[str, object], raw_item)
        category = item.get("category")
        ds_id = item.get("ds_id")
        count = item.get("count")
        if (
            not isinstance(category, str)
            or category not in grouped
            or not isinstance(ds_id, int)
            or not isinstance(count, int)
        ):
            return None
        if ds_id <= 0 or count <= 0:
            return None
        grouped[category].append(DsInventoryEntry(ds_id=ds_id, count=count))
    return grouped


def _append_inventory_writes(
    *,
    category: Category,
    base_offset: int,
    capacity: int,
    entries: tuple[DsInventoryEntry, ...],
    writes: list[PatchWrite],
    issues: list[PlanIssue],
    losses: list[PlanLoss],
) -> None:
    """Emit explicit DS inventory writes for one category array."""

    for entry_index in range(capacity):
        if entry_index < len(entries):
            entry = entries[entry_index]
            ds_id = entry.ds_id
            count = entry.count
            if count > 99:
                issues.append(
                    PlanIssue(
                        field_group="inventory",
                        field=f"canonical.inventory.{category}[0x{ds_id:04X}]",
                        classification="lossy",
                        severity="warning",
                        message=(
                            f"clamped {category} item 0x{ds_id:04X} count from {count} "
                            "to DS maximum 99"
                        ),
                    )
                )
                losses.append(
                    PlanLoss(
                        field=f"canonical.inventory.{category}[0x{ds_id:04X}]",
                        class_="lossy",
                        reason=f"clamped {category} item 0x{ds_id:04X} count to DS maximum 99",
                        source_value=count,
                        written_value=99,
                    )
                )
                count = 99
        else:
            ds_id = 0
            count = 0

        entry_offset = base_offset + entry_index * INVENTORY_ENTRY_SIZE
        field_base = f"canonical.inventory.{category}[{entry_index}]"
        writes.append(
            PatchWrite(
                space="slot",
                field=f"{field_base}.ds_id",
                offset=entry_offset,
                length=2,
                encoding="u16le",
                planner="inventory",
                value_preview=ds_id,
            )
        )
        writes.append(
            PatchWrite(
                space="slot",
                field=f"{field_base}.count",
                offset=entry_offset + 2,
                length=1,
                encoding="u8",
                planner="inventory",
                value_preview=count,
            )
        )


def _issue_field(issue: InventoryMergeIssue) -> str:
    """Build a stable field path for one inventory merge issue."""

    if issue.category is not None and issue.ds_id is not None:
        return f"canonical.inventory.{issue.category}[0x{issue.ds_id:04X}]"
    return "canonical.inventory.native_items"


def _append_merge_issue(
    issue: InventoryMergeIssue,
    *,
    issues: list[PlanIssue],
    losses: list[PlanLoss],
    preserved: list[PreservedTargetFeature],
) -> None:
    """Translate one normalized merge issue into plan-model artifacts."""

    field = _issue_field(issue)
    if issue.kind in {
        "duplicate_target_shared_id",
        "target_only_preserved",
        "target_overlap_preserved",
    }:
        issues.append(
            PlanIssue(
                field_group="inventory",
                field=field,
                classification="preserve_target",
                severity="warning" if issue.kind == "duplicate_target_shared_id" else "info",
                message=issue.message,
                default_action="preserve_target",
            )
        )
        preserved.append(
            PreservedTargetFeature(
                field=field,
                class_="preserve_target",
                reason=issue.message,
            )
        )
        return

    issues.append(
        PlanIssue(
            field_group="inventory",
            field=field,
            classification="lossy",
            severity="warning",
            message=issue.message,
        )
    )
    losses.append(
        PlanLoss(
            field=field,
            class_="lossy",
            reason=issue.message,
            source_value={
                "category": issue.category,
                "ds_id": issue.ds_id,
                "snes_id": issue.snes_id,
            },
        )
    )
