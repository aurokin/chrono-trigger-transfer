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
)
from saveconv.core.policies.capability_profiles import CapabilityProfile
from saveconv.core.policies.mismatch_policy import ConversionPolicy
from saveconv.games.chrono_trigger.crosswalk import ds_to_snes_shared_item, snes_to_ds_item
from saveconv.games.chrono_trigger.inventory_layout import INVENTORY_LAYOUT
from saveconv.games.chrono_trigger.inventory_state import InventoryState
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.common import planner_meta

# Reason of every key-item loss; the story-crossing planner matches it exactly.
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
        counts = {item["item_id"]: item["count"] for item in source_state["ordinary"]}
        key_indices = {item["index"] for item in target_state["keys"]}
        writes = (
            _ds_writes(counts)
            if profile.target_format == "ds-raw"
            else snes_bag_writes(sorted(counts.items()), key_indices)
        )
        return ConversionPlan(
            meta=meta,
            owned_field_groups=("inventory",),
            writes=writes,
            losses=_key_losses(source_state, target_state, expected_source),
            preserved_target_features=(
                PreservedTargetFeature(
                    field="canonical.inventory.key_item",
                    class_="preserve_target",
                    reason="key items remain byte-identical to template story state",
                ),
            ),
            assumptions=(),
        )


def _validated_state(ir: object, role: str) -> tuple[InventoryState, list[str]]:
    empty: InventoryState = {"errors": [], "ordinary": [], "keys": []}
    if not isinstance(ir, ChronoTriggerIr) or ir.meta["checksum_valid"] is not True:
        return empty, [f"{role} inventory requires a checksum-valid decoded save"]
    value = ir.native["source"]["format_specific"].get("inventory_validation")
    if not isinstance(value, dict):
        return empty, [f"{role} inventory requires raw adapter validation evidence"]
    state = cast(InventoryState, value)
    return state, [f"{role}: {error}" for error in state["errors"]]


def _ds_writes(counts: dict[int, int]) -> tuple[PatchWrite, ...]:
    by_category: dict[str, list[tuple[int, int]]] = {}
    for item_id, count in sorted(counts.items()):
        mapped = snes_to_ds_item(item_id)
        assert mapped is not None  # Raw validation admits only shared ordinary IDs.
        by_category.setdefault(mapped.category, []).append((mapped.ds_id, count))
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
