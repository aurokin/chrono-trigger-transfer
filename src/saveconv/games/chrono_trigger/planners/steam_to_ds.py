"""Internal reverse transport, subject to the same gates as the forward experiment."""

from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite, PlanMeta
from saveconv.games.chrono_trigger import steam_field
from saveconv.games.chrono_trigger.adapters.steam import SteamPayload
from saveconv.games.chrono_trigger.steam_cycle import CYCLE_OWNERSHIP, ending_count, ending_write
from saveconv.games.chrono_trigger.steam_ds_layout import ds_fields
from saveconv.games.chrono_trigger.steam_layout import FORMAT_ID
from saveconv.games.chrono_trigger.steam_masks import merge_mask
from saveconv.games.chrono_trigger.steam_story import story_fields
from saveconv.games.chrono_trigger.steam_tables import ARENA_ITEMS

PROFILE = "chrono_trigger.ds.steam_experimental"
OWNERSHIP = "steam_to_ds_experimental"


def plan_steam_to_ds(
    source: SteamPayload,
    source_slot: int = 0,
    target_slot: int = 0,
    *,
    template: bytes,
) -> ConversionPlan:
    """Propose enumerated counterparts; the direction validates the encoded representation."""
    if not 0 <= source_slot < 21 or not 0 <= target_slot < 3:
        raise ValueError("Invalid Steam or DS slot index")
    if any(
        not 1 <= len(name) <= 6 or not name.isascii() or not name.isprintable()
        for name in source.names[:8]
    ):
        raise ValueError("Only nonempty printable ASCII Steam names of at most six characters")
    values = _source_values(source)
    if any(
        value in ARENA_ITEMS
        for path, value in values.items()
        if path.startswith("native.inventory.") and path.endswith(".item_id")
    ):
        raise ValueError("Steam Arena-exclusive inventory is not owned")
    normalized = steam_field.normalized_values(
        source.data, FORMAT_ID, "ds-raw", source.roster_offset
    )
    values.update(normalized)
    local_indices = tuple(
        int(path.rpartition(".")[2]) for path in normalized if path.startswith("native.locals.")
    )
    # Byte-exact original glyph widths/padding are kept by an exact-return sidecar.
    writes = tuple(
        PatchWrite(
            "slot",
            field.path,
            field.offset,
            field.length,
            field.encoding,
            OWNERSHIP,
            merge_mask(int(values[field.path]), template[field.offset], field.mask)
            if field.length == 1
            else values[field.path],
        )
        for field in ds_fields() + steam_field.local_fields("ds-raw", local_indices)
    )
    return ConversionPlan(
        PlanMeta("chrono-trigger", FORMAT_ID, "ds-raw", PROFILE, source_slot, target_slot),
        owned_field_groups=(OWNERSHIP, CYCLE_OWNERSHIP, steam_field.OWNERSHIP),
        writes=(
            *writes,
            ending_write(ending_count(source.data, FORMAT_ID, source.roster_offset), "ds-raw"),
        ),
        warnings=(
            "Experimental Steam/DS correspondence; bounded story, cycle and vehicle admission",
            "DS histories, save lineage, opaque flags and unknown locals remain template-owned",
        ),
    )


def _source_values(source: SteamPayload) -> dict[str, int | str]:
    return {
        field.path: source.data[field.offset : field.offset + field.length].decode("utf-8")
        if field.encoding == "utf8"
        else int.from_bytes(source.data[field.offset : field.offset + field.length], "little")
        for field in source.fields + story_fields(source.delta)
    }
