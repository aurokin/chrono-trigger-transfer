"""Inventory planner for Chrono Trigger."""

from __future__ import annotations

from typing import cast

from saveconv.core.plans.conversion_plan import (
    BlockedFieldGroup,
    ConversionPlan,
    PlanIssue,
    PlanLoss,
    PreservedTargetFeature,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.adapters.ds import INVENTORY_LAYOUT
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


class InventoryPlanner:
    """Keep DS inventory writes blocked until template-aware merge exists."""

    field_group = "inventory"
    _BLOCKED_REASON = (
        "inventory crosswalk is integrated, but safe template-aware DS inventory merge "
        "is not implemented"
    )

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
            return blocked_plan(meta, field_group=self.field_group, reason=self._BLOCKED_REASON)
        if not isinstance(target, ChronoTriggerIr):
            return blocked_plan(meta, field_group=self.field_group, reason=self._BLOCKED_REASON)
        target_inventory = target.canonical["inventory"]
        if not target_inventory.get("mapping_ready"):
            return blocked_plan(meta, field_group=self.field_group, reason=self._BLOCKED_REASON)

        normalized = normalize_snes_inventory(
            source_inventory.get("native_items", []),
            cast(dict[str, object], source_ir.canonical.get("characters", {})),
        )
        target_entries = _group_target_entries(target_inventory.get("native_items", []))

        issues = [
            PlanIssue(
                field_group=self.field_group,
                classification="blocked",
                severity="warning",
                message=self._BLOCKED_REASON,
            )
        ]
        losses: list[PlanLoss] = []
        preserved: list[PreservedTargetFeature] = []

        for merge_issue in normalized.issues:
            _append_merge_issue(merge_issue, issues=issues, losses=losses, preserved=preserved)

        capacity_by_category = {category: capacity for category, _, capacity in INVENTORY_LAYOUT}
        for category in CATEGORIES:
            result = merge_inventory_category(
                category=category,
                source_counts=normalized.counts_by_category.get(category, {}),
                target_entries=target_entries[category],
                capacity=capacity_by_category[category],
            )
            for merge_issue in result.issues:
                _append_merge_issue(
                    merge_issue,
                    issues=issues,
                    losses=losses,
                    preserved=preserved,
                )

        return ConversionPlan(
            meta=meta,
            blocked_field_groups=(
                BlockedFieldGroup(group=self.field_group, reason=self._BLOCKED_REASON),
            ),
            warnings=(self._BLOCKED_REASON,),
            issues=tuple(issues),
            losses=tuple(losses),
            preserved_target_features=tuple(preserved),
        )


def _group_target_entries(native_items: list[object]) -> dict[Category, list[DsInventoryEntry]]:
    """Group normalized DS template inventory entries by category."""

    grouped: dict[Category, list[DsInventoryEntry]] = {category: [] for category in CATEGORIES}
    for raw_item in native_items:
        if not isinstance(raw_item, dict):
            continue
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
            continue
        if ds_id <= 0 or count <= 0:
            continue
        grouped[category].append(DsInventoryEntry(ds_id=ds_id, count=count))
    return grouped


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
