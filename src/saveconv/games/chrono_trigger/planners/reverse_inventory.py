"""Transfer shared bag items to SNES while retaining template story items."""

from __future__ import annotations

from collections import Counter
from typing import cast

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PlanLoss,
    PreservedTargetFeature,
    SidecarCapture,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.adapters.snes import (
    INVENTORY_SIZE,
    ITEM_COUNT_OFFSET,
    ITEM_TYPE_OFFSET,
)
from saveconv.games.chrono_trigger.crosswalk import (
    categorize_snes_id,
    ds_to_snes_shared_item,
    snes_to_ds_item,
)
from saveconv.games.chrono_trigger.inventory_merge import CATEGORIES
from saveconv.games.chrono_trigger.inventory_state import ds_exclusive
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.common import blocked_plan, planner_meta
from saveconv.games.chrono_trigger.planners.ds_bag import DS_CATEGORIES
from saveconv.games.chrono_trigger.planners.source_inventory import DS_ONLY_REASON, ds_only_field


class ReverseInventoryPlanner:
    """Replace shared ordinary bag items; preserve template keys and opaque IDs."""

    field_group = "inventory"

    def build_plan(
        self,
        *,
        source: object,
        source_slot: int | None,
        target: object,
        target_slot: int | None,
        profile: CapabilityProfile,
        policy: ConversionPolicy,
    ) -> ConversionPlan:
        del policy
        if not isinstance(source, ChronoTriggerIr):
            raise TypeError("reverse inventory planner expects ChronoTriggerIr source")
        meta = planner_meta(
            source_format=source.meta["source"]["format"],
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
        if not source.canonical["inventory"].get("mapping_ready"):
            return blocked_plan(
                meta, field_group=self.field_group, reason="source inventory mapping is not ready"
            )
        if not isinstance(target, ChronoTriggerIr) or not target.canonical["inventory"].get(
            "mapping_ready"
        ):
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="reverse inventory requires decoded SNES template inventory",
            )

        source_items = _read_items(source, "ds_id", 0xFFFF)
        target_items = _read_items(target, "snes_id", 0xFF)
        if source_items is None or target_items is None:
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="malformed inventory; preserving SNES template inventory",
            )

        entries, losses = _translate_items(source_items, target_items)
        captures = tuple(
            SidecarCapture(loss.field, cast(int, loss.source_value), 0, DS_ONLY_REASON)
            for loss in losses
            if loss.reason == DS_ONLY_REASON
        )
        if len(entries) > INVENTORY_SIZE:
            return blocked_plan(
                meta,
                field_group=self.field_group,
                reason="shared and preserved template items exceed SNES capacity",
            )

        return ConversionPlan(
            meta=meta,
            owned_field_groups=(self.field_group,),
            sidecar_captures=captures,
            writes=_inventory_writes(entries, planner=self.field_group),
            losses=tuple(losses),
            issues=tuple(
                PlanIssue(
                    field_group=self.field_group,
                    field=loss.field,
                    classification="lossy",
                    severity="warning",
                    message=loss.reason,
                )
                for loss in losses
            ),
            preserved_target_features=(
                PreservedTargetFeature(
                    field="canonical.inventory.key_items_and_unknown_ids",
                    class_="preserve_target",
                    reason=(
                        "key items follow template story state; unknown template IDs are preserved"
                    ),
                ),
            ),
        )


def _inventory_writes(entries: list[tuple[int, int]], *, planner: str) -> tuple[PatchWrite, ...]:
    """Replace both fixed-size arrays, clearing the unused tail of the bag."""

    writes: list[PatchWrite] = []
    for index in range(INVENTORY_SIZE):
        snes_id, count = entries[index] if index < len(entries) else (0, 0)
        for name, base, value in (
            ("snes_id", ITEM_TYPE_OFFSET, snes_id),
            ("count", ITEM_COUNT_OFFSET, count),
        ):
            writes.append(
                PatchWrite(
                    space="slot",
                    field=f"canonical.inventory.native_items[{index}].{name}",
                    offset=base + index,
                    length=1,
                    encoding="u8",
                    planner=planner,
                    value_preview=value,
                )
            )
    return tuple(writes)


def _read_items(
    ir: ChronoTriggerIr,
    id_field: str,
    maximum: int,
) -> list[tuple[int, int]] | None:
    """Reject malformed entries before planning a replacement of the bag arrays."""

    items: list[tuple[int, int]] = []
    for raw_item in ir.canonical["inventory"]["native_items"]:
        if not isinstance(raw_item, dict):
            return None
        item = cast(dict[str, object], raw_item)
        item_id, count = item.get(id_field), item.get("count")
        if (
            not isinstance(item_id, int)
            or not 0 < item_id <= maximum
            or not isinstance(count, int)
            or not 0 < count <= maximum
        ):
            return None
        if id_field == "ds_id":
            category = item.get("category")
            if (
                item_id & 0x0F00
                or category not in CATEGORIES
                or item_id >> 12 != CATEGORIES.index(cast(str, category))
            ):
                return None
        items.append((item_id, count))
    return items


def _unshared_loss(ds_id: int, count: int, template_keys: int | None) -> PlanLoss | None:
    """The loss for a source stack the shared bag does not take: a DS-only item (restorable
    on the way back, like the source-inventory profiles'), an item without a confirmed SNES
    equivalent, or a key count that differs from the template's (``template_keys``)."""

    if template_keys is None and ds_exclusive(ds_id, DS_CATEGORIES[ds_id >> 12]):
        return PlanLoss(ds_only_field(ds_id), "lossy", DS_ONLY_REASON, count, 0, "warning")
    if template_keys is None:
        reason = "DS item has no confirmed SNES equivalent; omitted from SNES inventory"
    elif template_keys != count:
        reason = "key items follow preserved SNES template story state"
    else:
        return None
    return PlanLoss(
        field=f"canonical.inventory.native_items[0x{ds_id:04X}]",
        class_="lossy",
        reason=reason,
        source_value={"ds_id": ds_id, "count": count},
        written_value=template_keys,
        severity="warning",
    )


def _translate_items(
    source_items: list[tuple[int, int]],
    target_items: list[tuple[int, int]],
) -> tuple[list[tuple[int, int]], list[PlanLoss]]:
    """Translate shared counts and report every unsupported or reduced source stack."""

    counts: Counter[int] = Counter()
    losses: list[PlanLoss] = []
    preserved_entries = [
        (snes_id, count)
        for snes_id, count in target_items
        if categorize_snes_id(snes_id) == "key_item" or snes_to_ds_item(snes_id) is None
    ]
    target_keys = Counter[int]()
    for snes_id, count in preserved_entries:
        target_keys[snes_id] += count

    for ds_id, count in source_items:
        shared = ds_to_snes_shared_item(ds_id)
        if shared is not None and shared.category != "key_item":
            counts[shared.ds_id] += count
            continue
        loss = _unshared_loss(ds_id, count, None if shared is None else target_keys[shared.ds_id])
        if loss is not None:
            losses.append(loss)

    entries: list[tuple[int, int]] = []
    for snes_id, count in sorted(counts.items()):
        if count > 99:
            losses.append(
                PlanLoss(
                    field=f"canonical.inventory.shared[0x{snes_id:02X}]",
                    class_="lossy",
                    reason="clamped shared item count to SNES maximum 99",
                    source_value=count,
                    written_value=99,
                    severity="warning",
                )
            )
        entries.append((snes_id, min(count, 99)))
    entries.extend(preserved_entries)
    return entries, losses
