"""Bounded DS -> Steam planner with reviewed DS/Steam item identity.

The gate admits sampled fields, qualified worlds, C3 and cycle tuples while retaining
independent vehicle, locals, item and exclusive-content checks.
The experimental Steam CLI uses this planner; the browser does not. The historical
module name stays stable for callers of its admission functions and counter sets.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Mapping
from typing import cast

from saveconv.core.plans.conversion_plan import ConversionPlan, PatchWrite, PlanLoss, PlanMeta
from saveconv.games.chrono_trigger import steam_field
from saveconv.games.chrono_trigger.adapters.ds import (
    DsSaveAdapter,
    DsSaveFile,
    validate_slot_record,
)
from saveconv.games.chrono_trigger.adapters.steam import SteamPayload
from saveconv.games.chrono_trigger.equipment_stats import derive
from saveconv.games.chrono_trigger.inventory_layout import INVENTORY_LAYOUT
from saveconv.games.chrono_trigger.ir import CharacterCanonicalDict
from saveconv.games.chrono_trigger.planners.campaign_story import save_kind_problems
from saveconv.games.chrono_trigger.steam_cycle import (
    CYCLE_OWNERSHIP,
    ending_count,
    ending_write,
    require_supported_cycle,
)
from saveconv.games.chrono_trigger.steam_ds_layout import LOCATION_OFFSETS, TECH_ARRAYS
from saveconv.games.chrono_trigger.steam_layout import (
    FORMAT_ID,
    NORMAL_ROSTER_OFFSET,
    OWNERSHIP,
    SteamField,
)
from saveconv.games.chrono_trigger.steam_masks import merge_mask, require_port_state
from saveconv.games.chrono_trigger.steam_story import (
    LOAD_FIELDS,
    STORY_OWNERSHIP,
    STORY_PROFILE,
    story_fields,
)
from saveconv.games.chrono_trigger.steam_tables import ARENA_ITEMS, require_item
from saveconv.games.chrono_trigger.steam_vehicles import (
    VEHICLE_FIELDS,
    observations,
    require_supported,
)
from saveconv.games.chrono_trigger.story_state import WORLD_MAP_IDS, extract_story_record

# M39A's native pairs and PRISON2's script comparison establish these additional
# checkpoints. Intermediate counters are still unsampled; do not fill the gaps.
SUPPORTED_COUNTERS = frozenset(range(3, 0x22)) | {
    0x27,
    0x2D,
    0x2E,
    0x33,
    0x34,
    0x37,
    0x3C,
    0x4C,
    0x4D,
    0x4E,
    0x5D,
    0x6C,
}
# World saves do not restore a field-local bank. The complete available world
# corpus and the Tata, Ioka, Zeal Palace and Gaspar consumers qualify this boundary;
# field saves still need the sampled counters above and matching/proven locals.
# See data/steam_world.json for the range decisions and native evidence.
WORLD_COUNTERS = frozenset((*range(0x5D, 0xC3), *range(0xC4, 0xCF), *range(0xD0, 0xD7)))


def _require_story_scope(data: bytes, format_id: str, roster: int = 0) -> None:
    """Admit qualified worlds independently of bounded field/title checkpoints."""
    events, location = (0x228, 0x428) if format_id == "ds-raw" else (0x201, 0x401)
    counter = data[events]
    map_id = int.from_bytes(data[location : location + 2], "little")
    world = (
        counter in WORLD_COUNTERS and map_id in WORLD_MAP_IDS and not data[events + 0x1CF] & 0x80
    )
    blackbird = counter == 0xCF and map_id == 0x173 and bool(data[events + 0x1CF] & 0x80)
    if blackbird:
        steam_field.require_blackbird_idle(
            data, format_id, roster - NORMAL_ROSTER_OFFSET if format_id == FORMAT_ID else 0
        )
    c3 = counter == 0xC3 and map_id == 0x194
    completed = (
        counter == 0xD6
        and map_id == 0x1DA
        and not data[events + 0x1CF] & 0x10
        and data[events + 0x1FB] & 0x45 == 0x45
        and ending_count(data, format_id, roster) > 0
    )
    if counter not in SUPPORTED_COUNTERS and not (world or blackbird or c3 or completed):
        raise ValueError("Steam experiment requires early first-cycle or sampled campaign state")


def require_admitted_state(slot: bytes, template: SteamPayload) -> None:
    """Check story, cycle and vehicle boundaries on the original inputs both ways.

    Reverse conversion must check its DS template before shared writes replace
    its story. Encoded-output validation alone cannot enforce that boundary.
    """
    record = extract_story_record(slot, "ds-raw")
    for platform, map_id in (
        ("DS", record.locations[0].map_id),
        ("Steam", int.from_bytes(template.data[0x401:0x403], "little")),
    ):
        if map_id == 0x29B:
            raise ValueError(f"{platform} Arena location is not owned")
    problems = save_kind_problems(record)
    if problems:
        raise ValueError("Unsupported DS save kind: " + "; ".join(problems))
    require_supported_cycle(slot, "ds-raw")
    require_supported_cycle(template.data, FORMAT_ID, template.delta)
    _require_story_scope(slot, "ds-raw")
    _require_story_scope(template.data, FORMAT_ID, template.roster_offset)
    ds_vehicles = {
        name: int.from_bytes(slot[offset : offset + size], "little")
        for name, (offset, _, size) in VEHICLE_FIELDS.items()
    }
    require_supported(ds_vehicles, record.locations[0].map_id)
    require_supported(
        observations(template.data, template.delta),
        int.from_bytes(template.data[0x401:0x403], "little"),
    )
    require_port_state(slot, template.data, template.delta)


def _coupled_gate(slot: bytes, template: SteamPayload) -> None:
    roster = slot[0xD38:0xD41]
    active = [value for value in roster[:3] if value < 7]
    if (
        any(value not in (*range(7), *range(0x80, 0x87)) for value in roster)
        or len(set(active)) != len(active)
        or any(not slot[0xD41] & (0x80 >> value) for value in active)
    ):
        raise ValueError("Unknown, duplicate or unjoined party member")
    if any(
        count != mask.bit_count()
        for count, mask in zip(slot[0xC68:0xC6F], slot[0xC6F:0xC76], strict=True)
    ):
        raise ValueError("Tech counts and learned masks disagree")
    start = 0x1E66 + template.delta
    if any(template.data[start + 11 : start + 14]) or template.data[start + 14] & 0x7F:
        raise ValueError("Steam Arena/unknown script state is not owned")
    if slot[0x228] == 0xCF and set(active) != set(slot[0x2EF:0x2F2]):
        raise ValueError("Blackbird active party differs from its confiscation owners")
    _require_stash(slot)
    steam_field.require_matching_locals(slot, template.data, template.delta)


def _require_stash(slot: bytes) -> None:
    if not slot[0x2137] & 0x80:
        return
    for member in range(3):
        for part, offset in (
            ("helmet", 0x228 + 0xBB),
            ("armor", 0x228 + 0xBD),
            ("weapon", 0x2129 + 0x44),
            ("accessory", 0x2129 + 0x46),
        ):
            start = offset + member * 4
            require_item(int.from_bytes(slot[start : start + 2], "little"), part, equipment=True)


def _character_values(name: str, character: CharacterCanonicalDict) -> dict[str, int]:
    values = {key: value for key, value in character.items() if isinstance(value, int)}
    for group in ("stats", "equipment"):
        values.update(
            (f"{group}.{key}", value)
            for key, value in character.get(group, {}).items()
            if value is not None
        )
    for part in ("weapon", "armor", "helmet", "accessory"):
        require_item(values[f"equipment.{part}"], part, equipment=True)
    if not 1 <= values["level"] <= 99:
        raise ValueError("Character level outside native bounds")
    if (
        any(
            not 0 <= values[f"stats.base_{stat}"] <= cap
            for stat, cap in (
                ("power", 99),
                ("stamina", 99),
                ("speed", 16),
                ("magic", 99),
                ("hit", 99),
                ("evade", 99),
                ("magdef", 99),
            )
        )
        or not 1 <= values["base_max_hp"] <= 999
    ):
        raise ValueError("Character base stats outside the established native domain")
    derived = derive(name, values, "ds")
    if any(values[key] != value for key, value in derived.items()):
        raise ValueError("Incoherent DS gear/base/effective stats; refusing stale values")
    if not (
        0 <= values["current_hp"] <= values["max_hp"] <= 999
        and 0 <= values["current_mp"] <= values["max_mp"] <= 99
    ):
        raise ValueError("Character HP/MP outside native bounds")
    values.update(derived)
    return {f"canonical.characters.{name}.{key}": value for key, value in values.items()}


def _inventory_values(slot: bytes) -> dict[str, int]:
    values: dict[str, int] = {}
    for category, offset, count in INVENTORY_LAYOUT:
        seen: set[int] = set()
        for i in range(count):
            start = offset + i * 4
            item = int.from_bytes(slot[start : start + 2], "little")
            quantity = slot[start + 2]
            if item or quantity:
                if category != "consumable" or item not in ARENA_ITEMS:
                    require_item(item, category)
                if not 1 <= quantity <= 99 or item in seen:
                    raise ValueError("Ambiguous or exclusive inventory is not owned")
                seen.add(item)
            if slot[start + 3]:
                raise ValueError("DS inventory flags have no established Steam home")
            if item in ARENA_ITEMS:
                item, quantity = 0, 0
            prefix = f"native.inventory.{category}.{i}"
            values[prefix + ".item_id"] = item
            values[prefix + ".quantity"] = quantity
    return values


def _arena_losses(slot: bytes) -> tuple[PlanLoss, ...]:
    """Removed Arena consumables travel only in the captured DS sidecar."""
    return tuple(
        PlanLoss(
            f"native.inventory.arena.{item:04X}",
            "lossy",
            "Arena consumable omitted from Steam; retain the bound DS return sidecar",
            slot[start + 2],
            0,
        )
        for start in range(0xB08, 0xBB4, 4)
        if (item := int.from_bytes(slot[start : start + 2], "little")) in ARENA_ITEMS
    )


def _name_values(source: DsSaveFile, source_slot: int) -> dict[str, str]:
    names = DsSaveAdapter().extract_ir(source, source_slot).canonical["names"]
    values: dict[str, str | None] = {
        f"canonical.names.characters.{name}": text
        for name, text in cast(Mapping[str, str | None], names["characters"]).items()
    }
    values.update(
        {
            "canonical.names.epoch": names["epoch"],
            "native.repeated_names.Crono": names["characters"]["Crono"],
            "native.repeated_names.Marle": names["characters"]["Marle"],
        }
    )
    normalized = {key: unicodedata.normalize("NFKC", text or "") for key, text in values.items()}
    if any(
        not 1 <= len(text) <= 6 or not text.isascii() or not text.isprintable()
        for text in normalized.values()
    ):
        raise ValueError(
            "Only nonempty printable ASCII names of at most six characters "
            "after DS width normalization are owned"
        )
    return normalized


def _story_values(slot: bytes, fields: tuple[SteamField, ...], template: bytes) -> dict[str, int]:
    values = {f"native.events.{i}": slot[0x228 + i] for i in range(512)}
    values.update({f"native.extended_script.{i}": slot[0x2129 + i] for i in range(80)})
    values.update(
        {
            f"native.load_state.{name}": int.from_bytes(slot[offset : offset + size], "little")
            for name, (offset, _, size) in LOAD_FIELDS.items()
        }
    )
    # The old aliases own these three event bytes, avoiding overlapping writes.
    values.update(
        {
            "canonical.resources.silver_points": slot[0x27A],
            "canonical.resources.cat_food": slot[0x287],
            "canonical.techs.magic_access_mask": slot[0x408],
        }
    )
    values.update({f"native.roster.{i}": slot[0xD38 + i] for i in range(9)})
    values["native.joined_mask"] = slot[0xD41]
    for i, source in enumerate(LOCATION_OFFSETS):
        for key, offset, size in (("map_id", 0, 2), ("x", 2, 1), ("y", 3, 1), ("facing", 4, 1)):
            values[f"native.locations.{i}.{key}"] = int.from_bytes(
                slot[source + offset : source + offset + size], "little"
            )
    return {
        field.path: merge_mask(values[field.path], template[field.offset], field.mask)
        if field.length == 1
        else values[field.path]
        for field in fields
        if field.path in values
    }


def _writes(fields: tuple[SteamField, ...], values: dict[str, int | str]) -> tuple[PatchWrite, ...]:
    return tuple(
        PatchWrite(
            "slot",
            field.path,
            field.offset,
            field.length,
            field.encoding,
            STORY_OWNERSHIP,
            values[field.path],
        )
        for field in fields
        if field.path in values
    )


def plan_ds_to_steam(
    source: DsSaveFile,
    template: SteamPayload,
    source_slot: int = 0,
    target_slot: int = 0,
) -> ConversionPlan:
    """Plan one logical-slot replacement; caller handles executable-derived framing."""
    if not 0 <= source_slot < 3 or not 0 <= target_slot < 21:
        raise ValueError("Invalid DS or Steam slot index")
    slot = source.slots[source_slot].data
    validate_slot_record(slot, role="source", slot_index=source_slot)
    if source.checksum_status.expected[source_slot] != source.checksum_status.actual[source_slot]:
        raise ValueError("Invalid selected DS source checksum")
    require_admitted_state(slot, template)
    _coupled_gate(slot, template)
    ir = DsSaveAdapter().extract_ir(source, source_slot)
    normalized = steam_field.normalized_values(slot, "ds-raw", FORMAT_ID, 0xD38)
    local_indices = tuple(
        int(path.rpartition(".")[2]) for path in normalized if path.startswith("native.locals.")
    )
    fields = (
        template.fields
        + story_fields(template.delta)
        + steam_field.local_fields(FORMAT_ID, local_indices)
    )
    values: dict[str, int | str] = {}
    characters = cast(Mapping[str, CharacterCanonicalDict], ir.canonical["characters"])
    for name, character in characters.items():
        values.update(_character_values(name, character))
    values.update(_inventory_values(slot))
    values.update(_name_values(source, source_slot))
    values.update(_story_values(slot, fields, template.data))
    values.update(normalized)
    endings = ending_count(slot, "ds-raw")
    for key, offset, size in (
        ("canonical.resources.gold", 0xD44, 4),
        ("canonical.progress.timer.seconds", 0xD4C, 4),
    ):
        values[key] = int.from_bytes(slot[offset : offset + size], "little")
    for key, (offset, count) in TECH_ARRAYS.items():
        values.update({f"canonical.techs.{key}.{i}": slot[offset + i] for i in range(count)})
    return ConversionPlan(
        PlanMeta("chrono-trigger", "ds-raw", FORMAT_ID, STORY_PROFILE, source_slot, target_slot),
        owned_field_groups=(OWNERSHIP, STORY_OWNERSHIP, CYCLE_OWNERSHIP, steam_field.OWNERSHIP),
        writes=(*_writes(fields, values), ending_write(endings, FORMAT_ID, template.roster_offset)),
        losses=_arena_losses(slot),
        warnings=(
            "Experimental DS/Steam: sampled fields, qualified worlds, C3, bounded CF cell, "
            "NG+ and saved Arena training; all independent admission guards still apply",
            "Completed D6 field admission qualifies title NG+ startup; world D6 is separate",
            "DS glyph width normalized to ASCII; individual UTF-8 byte lengths must match",
            "Save lineage, histories, unknown locals and clear-save generation stay template-owned",
        ),
    )
