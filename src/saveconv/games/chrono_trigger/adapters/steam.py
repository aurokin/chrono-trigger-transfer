"""Read-only experimental Steam logical-payload adapter, independent of crypto.

The archive establishes structure and plausible values, not general integrity.
Native resource controls establish the low-24-bit gold and elapsed-seconds fields.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import cast

from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.ir import (
    CharacterCanonicalDict,
    CharactersCanonicalDict,
    ChronoTriggerIr,
    NamesCharactersDict,
    TechsCanonicalDict,
)
from saveconv.games.chrono_trigger.steam_layout import (
    CHARACTER_SCALARS,
    EQUIPMENT_FIELDS,
    EVIDENCE,
    FORMAT_ID,
    INVENTORY,
    NAMES_OFFSET,
    NORMAL_LENGTH,
    NORMAL_ROSTER_OFFSET,
    STAT_FIELDS,
    SteamField,
    numeric_fields,
)
from saveconv.games.chrono_trigger.steam_story import story_observations


@dataclass(frozen=True, slots=True)
class SteamPayload:
    """Original logical slot bytes and dynamically located field boundaries."""

    data: bytes
    names: tuple[str, ...]
    roster_offset: int
    fields: tuple[SteamField, ...]

    @property
    def delta(self) -> int:
        return self.roster_offset - NORMAL_ROSTER_OFFSET


def _names(data: bytes) -> tuple[tuple[str, ...], tuple[SteamField, ...], int]:
    names: list[str] = []
    fields: list[SteamField] = []
    offset = NAMES_OFFSET
    labels = (
        *(f"canonical.names.characters.{name}" for name in CHARACTER_NAMES),
        "canonical.names.epoch",
        "native.repeated_names.Crono",
        "native.repeated_names.Marle",
    )
    for label in labels:
        if offset >= len(data):
            raise ValueError("Truncated Steam name length")
        length = data[offset]
        # Serializer uses u8 byte lengths and strlen, not varints.
        if offset + 1 + length > len(data):
            raise ValueError("Unsupported or truncated Steam name length")
        text = data[offset + 1 : offset + 1 + length].decode("utf-8")
        if "\0" in text:
            raise ValueError("Steam names cannot contain embedded NUL")
        names.append(text)
        fields.append(SteamField(label, offset + 1, length, "utf8"))
        offset += 1 + length
    return tuple(names), tuple(fields), offset


def _character(data: bytes, index: int) -> CharacterCanonicalDict:
    start = 0x430 + index * 0x58
    result = cast(
        CharacterCanonicalDict,
        {
            name: int.from_bytes(data[start + offset : start + offset + size], "little")
            for name, (offset, size) in CHARACTER_SCALARS.items()
        },
    )
    result["stats"] = {name: data[start + offset] for name, offset in STAT_FIELDS.items()}
    result["equipment"] = {
        name: int.from_bytes(data[start + offset : start + offset + 2], "little")
        for name, offset in EQUIPMENT_FIELDS.items()
    }
    return result


def _inventory(data: bytes) -> list[object]:
    return [
        {
            "category": category,
            "index": i,
            "offset": start + i * 3,
            "item_id": int.from_bytes(data[start + i * 3 : start + i * 3 + 2], "little"),
            "quantity": data[start + i * 3 + 2],
        }
        for category, start, count in INVENTORY
        for i in range(count)
    ]


def _unknown_regions(payload: SteamPayload) -> list[object]:
    """Report the complement of decoded bytes, including name length prefixes."""
    known = bytearray(len(payload.data))
    for item in payload.fields:
        known[item.offset : item.offset + item.length] = bytes([1]) * item.length
    regions: list[object] = []
    start = 0
    while start < len(known):
        if known[start]:
            start += 1
            continue
        end = start + 1
        while end < len(known) and not known[end]:
            end += 1
        regions.append(
            {
                "space": "slot",
                "start": start,
                "end": end,
                "reason": "Unowned or semantically unknown Steam payload bytes",
            }
        )
        start = end
    return regions


class SteamPayloadAdapter:
    """Parse one already-decrypted logical slot; never reads files or cipher data."""

    format_id = FORMAT_ID

    def parse(self, data: bytes) -> SteamPayload:
        # This structural envelope is deliberately narrower than a generic Steam reader.
        if len(data) < NAMES_OFFSET + 10 or data[0] != 3:
            raise ValueError("Unsupported Steam slot payload envelope")
        names, name_fields, roster = _names(data)
        if len(data) != NORMAL_LENGTH + roster - NORMAL_ROSTER_OFFSET:
            raise ValueError("Steam payload length does not match dynamic name layout")
        if tuple(data[0x430 + i * 0x58] for i in range(7)) != tuple(range(7)):
            raise ValueError("Unsupported Steam character identity layout")
        return SteamPayload(data, names, roster, numeric_fields(roster) + name_fields)

    def extract_ir(self, payload: SteamPayload, slot_index: int = 0) -> ChronoTriggerIr:
        """Emit schema-shaped fields with confidence and preserved opaque state."""
        if not 0 <= slot_index < 21:
            raise ValueError("Experimental Steam slot index must be in 0..20")
        data = payload.data
        roster = data[payload.roster_offset : payload.roster_offset + 9]
        delta = payload.delta
        locations = [
            {
                "map_id": int.from_bytes(data[o : o + 2], "little"),
                "x": data[o + 2],
                "y": data[o + 3],
                "facing": data[o + 4],
            }
            for o in (0x401, 0x406, 0x40B)
        ]
        confidence = {item.path: item.confidence for item in payload.fields}
        confidence.update(
            {
                "canonical.names": "provisional",
                "canonical.party": "provisional",
                "canonical.characters": "provisional",
                "canonical.inventory": "provisional",
                "canonical.inventory.mapping_ready": "unknown",
                "canonical.techs": "provisional",
                "canonical.progress.world": "provisional",
                "canonical.progress.position": "provisional",
                "canonical.progress.story_state": "provisional",
                "canonical.progress.story_state.cathedral_organ_passage_open": "confirmed",
                "canonical.progress.timer": "confirmed",
                "canonical.resources.save_count": "unknown",
                "native.clear_save_generation_count": "confirmed",
                "native.ending_completion_count": "confirmed",
                "native.events": "provisional",
                "native.extended_script": "provisional",
            }
        )
        techs: TechsCanonicalDict = {
            "counts": list(data[0xAA9:0xAB0]),
            "single_masks": list(data[0xAB0:0xAB7]),
            "dual_masks": list(data[0xAB7:0xAC6]),
            "triple_masks": list(data[0xAC6:0xAD5]),
            "magic_access_mask": data[0x3E1],
        }
        return ChronoTriggerIr(
            meta={
                "game": "chrono-trigger",
                "source": {
                    "format": self.format_id,
                    "slot": slot_index,
                    "region": None,
                },
                "parser_version": "steam-integration-v1",
                "checksum_valid": None,
                "warnings": [
                    "Experimental fields; most native semantics and general integrity unverified",
                    "Completion counters are independent; Steam has no ordinary save count",
                ],
            },
            canonical={
                "names": {
                    "characters": cast(
                        NamesCharactersDict,
                        dict(zip(CHARACTER_NAMES, payload.names[:7], strict=True)),
                    ),
                    "epoch": payload.names[7],
                },
                "characters": cast(
                    CharactersCanonicalDict,
                    {name: _character(data, i) for i, name in enumerate(CHARACTER_NAMES)},
                ),
                "resources": {
                    "gold": int.from_bytes(
                        data[payload.roster_offset + 11 : payload.roster_offset + 14], "little"
                    ),
                    "save_count": None,
                    "silver_points": data[0x253],
                    "cat_food": data[0x260],
                },
                "party": {"active": [CHARACTER_NAMES[i] for i in roster[:3] if i < 7]},
                "inventory": {
                    "native_items": _inventory(data),
                    "canonical_items": [],
                    "mapping_ready": False,
                },
                "progress": {
                    "world": {"map_id": locations[0]["map_id"]},
                    "position": {"x": locations[0]["x"], "y": locations[0]["y"]},
                    "timer": {
                        "seconds": int.from_bytes(
                            data[payload.roster_offset + 15 : payload.roster_offset + 18], "little"
                        )
                    },
                    "story_state": story_observations(data, delta, payload.roster_offset),
                },
                "techs": techs,
            },
            native={
                "source": {
                    "format_specific": {
                        "field_evidence": [asdict(item) for item in payload.fields],
                        "evidence": EVIDENCE,
                        "roster_offset": payload.roster_offset,
                        "roster": list(roster),
                        "joined_mask": data[payload.roster_offset + 9],
                        "locations": locations,
                        "repeated_names": list(payload.names[8:]),
                        "events": list(data[0x201:0x401]),
                        "extended_script": list(data[0x1E66 + delta : 0x1EB6 + delta]),
                        "story_counter": data[0x201],
                        "clear_save_generation_count": data[payload.roster_offset + 14],
                        "ending_completion_count": data[payload.roster_offset + 18],
                        "save_mode_candidate": data[0x1E0C + delta],
                        "world_entrance_candidate": [
                            int.from_bytes(data[o + delta : o + delta + 2], "little")
                            for o in (0x1E13, 0x1E15)
                        ],
                        "tech_counts_match_masks": all(
                            count == mask.bit_count()
                            for count, mask in zip(
                                techs["counts"], techs["single_masks"], strict=True
                            )
                        ),
                        "unknown_party_ids": [
                            i for i in roster if not (i < 7 or 0x80 <= i <= 0x86)
                        ],
                    },
                    "offsets": {item.path: [item.offset] for item in payload.fields},
                    "raw_checksum": {},
                },
                "target_templates": {},
            },
            confidence=confidence,
            opaque={
                "notes": [
                    "Original payload is the preservation source; unknown bytes are not rebuilt",
                    "Event/extended windows are observations, not semantic write ownership",
                ],
                "unknown_regions": _unknown_regions(payload),
            },
        )
