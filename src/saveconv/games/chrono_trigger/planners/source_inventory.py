"""Source-exact shared ordinary inventory; template story keys remain owned locally."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Final, cast

from saveconv.core.plans.conversion_plan import (
    BlockedFieldGroup,
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PlanLoss,
    PreservedTargetFeature,
    SidecarCapture,
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.crosswalk import ds_to_snes_shared_item, snes_to_ds_item
from saveconv.games.chrono_trigger.inventory_layout import INVENTORY_LAYOUT
from saveconv.games.chrono_trigger.inventory_state import InventoryItem, InventoryState
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.common import planner_meta
from saveconv.games.chrono_trigger.planners.snes_bag import capture_order

# The campaign planner matches this reason when replacing template-owned story keys.
KEY_LOSS_REASON: Final[str] = "key items follow preserved template story state"


class SourceInventoryPlanner:
    """Refuse uncertain bags before replacing all shared ordinary quantities."""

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
            raise TypeError("source inventory planner expects ChronoTriggerIr source")
        meta = planner_meta(
            source_format=source.meta["source"]["format"],
            target_format=profile.target_format,
            target_profile=profile.profile_id,
            source_slot=source_slot,
            target_slot=target_slot,
        )
        source_state, source_errors = _validated_state(source, "source")
        target_state, target_errors = _validated_state(target, "template")
        errors = source_errors + target_errors
        expected_source = "snes-raw" if profile.target_format == "ds-raw" else "ds-raw"
        if (
            not profile.can_write("inventory")
            or profile.inventory_policy != "source_shared"
            or profile.target_format not in ("snes-raw", "ds-raw")
            or source.meta["source"]["format"] != expected_source
            or (
                isinstance(target, ChronoTriggerIr)
                and target.meta["source"]["format"] != profile.target_format
            )
        ):
            errors.append("source-exact inventory requires the matching cross-platform profile")
        counts = {item["item_id"]: item["count"] for item in source_state["ordinary"]}
        if profile.target_format == "ds-raw" and not errors:
            errors.extend(_ds_overflow(counts, _ds_only(target_state)))
        if errors:
            return ConversionPlan(
                meta=meta,
                blocked_field_groups=(
                    BlockedFieldGroup(group="inventory", reason="; ".join(errors)),
                ),
                issues=tuple(
                    PlanIssue(
                        field_group="inventory",
                        field="canonical.inventory",
                        classification="blocked",
                        severity="error",
                        message=error,
                        default_action="blocked",
                    )
                    for error in errors
                ),
            )
        key_indices = {item["index"] for item in target_state["keys"]}
        writes = (
            _ds_writes(counts, _ds_only(target_state))
            if profile.target_format == "ds-raw"
            else snes_bag_writes(counts.items(), key_indices)
        )
        dropped = _ds_only(source_state) if expected_source == "ds-raw" else []
        return ConversionPlan(
            meta=meta,
            owned_field_groups=("inventory",),
            writes=writes,
            losses=(
                *_key_losses(source_state, target_state, expected_source),
                *(_ds_only_loss(item) for item in dropped),
            ),
            sidecar_captures=(
                *(_ds_only_capture(item) for item in dropped), *capture_order(source),
            ),
            preserved_target_features=(
                PreservedTargetFeature(
                    field="canonical.inventory.key_item",
                    class_="preserve_target",
                    reason="key items remain byte-identical to template story state",
                ),
            ),
            assumptions=(),
        )


_DS_CATEGORY_BY_PREFIX = ("weapon", "armor", "helmet", "accessory", "consumable", "key_item")

# DS-only items cannot exist on SNES. Going to SNES they are left out, reported and kept in
# the restoration sidecar; a DS destination keeps its own DS-only items, as it keeps its
# DS-only event bits.
DS_ONLY_FIELD = "canonical.inventory.ds_only"
DS_ONLY_REASON = "DS-only item has no SNES equivalent; kept in the restoration sidecar"


def _ds_only(state: InventoryState) -> list[InventoryItem]:
    return list(state.get("ds_only", []))


def ds_only_field(item_id: int) -> str:
    return f"{DS_ONLY_FIELD}[0x{item_id:04X}]"


def _ds_only_loss(item: InventoryItem) -> PlanLoss:
    return PlanLoss(
        field=ds_only_field(item["item_id"]),
        class_="lossy",
        reason=DS_ONLY_REASON,
        source_value=item["count"],
        written_value=0,
        severity="warning",
    )


def _ds_only_capture(item: InventoryItem) -> SidecarCapture:
    return SidecarCapture(ds_only_field(item["item_id"]), item["count"], 0, DS_ONLY_REASON)


def _validated_state(ir: object, role: str) -> tuple[InventoryState, list[str]]:
    empty: InventoryState = {"errors": [], "ordinary": [], "keys": [], "ds_only": []}
    if not isinstance(ir, ChronoTriggerIr) or ir.meta["checksum_valid"] is not True:
        return empty, [f"{role} inventory requires a checksum-valid decoded save"]
    value = ir.native["source"]["format_specific"].get("inventory_validation")
    if not isinstance(value, dict):
        return empty, [f"{role} inventory requires raw adapter validation evidence"]
    state = cast(InventoryState, value)
    return state, [f"{role}: {error}" for error in state["errors"]]


def _ds_overflow(counts: dict[int, int], kept: list[InventoryItem]) -> list[str]:
    """Categories whose source items plus the template's DS-only items do not fit."""

    entries = _ds_entries(counts, kept)
    return [
        f"DS {category} list cannot hold {len(entries.get(category, []))} items (capacity "
        f"{capacity}) with the template's DS-only items"
        for category, _, capacity in INVENTORY_LAYOUT
        if len(entries.get(category, [])) > capacity
    ]


def _ds_entries(
    counts: dict[int, int], kept: list[InventoryItem]
) -> dict[str, list[tuple[int, int]]]:
    by_category: dict[str, list[tuple[int, int]]] = {}
    # Source bag order (the player's arrangement): SNES bag index, or DS category then index,
    # so a return trip restores the original order.
    for item_id, count in counts.items():
        mapped = snes_to_ds_item(item_id)
        assert mapped is not None  # Raw validation admits only shared ordinary IDs.
        by_category.setdefault(mapped.category, []).append((mapped.ds_id, count))
    for item in kept:
        category = _DS_CATEGORY_BY_PREFIX[item["item_id"] >> 12]
        if category != "key_item":
            by_category.setdefault(category, []).append((item["item_id"], item["count"]))
    return by_category


def _ds_writes(counts: dict[int, int], kept: list[InventoryItem]) -> tuple[PatchWrite, ...]:
    """Every DS ordinary entry: the source's shared items, then the template's own DS-only
    items of each category (``_ds_overflow`` has checked they fit)."""

    by_category = _ds_entries(counts, kept)
    writes: list[PatchWrite] = []
    for category, base, capacity in INVENTORY_LAYOUT:
        if category == "key_item":
            continue
        entries = iter(by_category.get(category, []))
        for index in range(capacity):
            item_id, count = next(entries, (0, 0))
            field = f"canonical.inventory.{category}[{index}]"
            writes.extend(
                (
                    PatchWrite(
                        "slot", f"{field}.ds_id", base + index * 4, 2, "u16le", "inventory", item_id
                    ),
                    PatchWrite(
                        "slot", f"{field}.count", base + index * 4 + 2, 1, "u8", "inventory", count
                    ),
                )
            )
    return tuple(writes)


def snes_bag_writes(
    entries: Iterable[tuple[int, int]], key_indices: set[int]
) -> tuple[PatchWrite, ...]:
    """All 256 SNES bag entries filled in ``entries`` order, skipping ``key_indices``."""

    remaining = iter(entries)
    writes: list[PatchWrite] = []
    for index in range(256):
        if index in key_indices:
            continue
        item_id, count = next(remaining, (0, 0))
        field = f"canonical.inventory.native_items[{index}]"
        writes.extend(
            (
                PatchWrite("slot", f"{field}.snes_id", index, 1, "u8", "inventory", item_id),
                PatchWrite("slot", f"{field}.count", 0x100 + index, 1, "u8", "inventory", count),
            )
        )
    return tuple(writes)


def _key_losses(
    source: InventoryState,
    target: InventoryState,
    source_format: str,
) -> tuple[PlanLoss, ...]:
    target_counts = {item["item_id"]: item["count"] for item in target["keys"]}
    losses: list[PlanLoss] = []
    for item in source["keys"]:
        mapped = (
            snes_to_ds_item(item["item_id"])
            if source_format == "snes-raw"
            else ds_to_snes_shared_item(item["item_id"])
        )
        assert mapped is not None  # Unsupported IDs fail raw validation.
        count = target_counts.get(mapped.ds_id, 0)
        if count != item["count"]:
            losses.append(
                PlanLoss(
                    field=f"canonical.inventory.key_item[0x{item['item_id']:X}]",
                    class_="lossy",
                    reason=KEY_LOSS_REASON,
                    source_value=item["count"],
                    written_value=count,
                    severity="warning",
                )
            )
    return tuple(losses)
