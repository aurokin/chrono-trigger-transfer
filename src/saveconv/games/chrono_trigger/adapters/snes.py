"""SNES raw save adapter for Chrono Trigger."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, cast

from saveconv.core.errors import SaveconvError
from saveconv.games.chrono_trigger.adapters.identity import name_warning
from saveconv.games.chrono_trigger.checkpoint_state import build_cathedral_checkpoint_state
from saveconv.games.chrono_trigger.household_state import build_household_state
from saveconv.games.chrono_trigger.inventory_state import inspect_inventory
from saveconv.games.chrono_trigger.ir import (
    CanonicalDict,
    CharacterCanonical,
    CharactersCanonicalDict,
    ChronoTriggerIr,
    FormatSpecificDict,
    MetaDict,
    NamesCanonicalDict,
    NamesCharactersDict,
    NativeDict,
    OpaqueDict,
    PositionDict,
)
from saveconv.games.chrono_trigger.silver_points_state import build_silver_points_state
from saveconv.games.chrono_trigger.snes_japanese import DECODE, ENCODE, SnesVersion
from saveconv.games.chrono_trigger.verified_party import PARTY_INACTIVE_IDS

FILE_SIZE: Final[int] = 0x2000
SLOT_SIZE: Final[int] = 0x0A00
SLOT_COUNT: Final[int] = 3
LAST_SAVE_OFFSET: Final[int] = 0x1FE0
CHECKSUM_BASE: Final[int] = 0x1FF0
NAME_AREA_OFFSET: Final[int] = 0x5B0
NAME_ENTRY_SIZE: Final[int] = 6
PARTY_OFFSET: Final[int] = 0x580
PARTY_EMPTY_SENTINEL: Final[int] = 0x80
SAVE_COUNT_OFFSET: Final[int] = 0x59C
GOLD_OFFSET: Final[int] = 0x5E0
SILVER_POINTS_OFFSET: Final[int] = 0x655
CAT_FOOD_OFFSET: Final[int] = 0x662
TIME_OFFSET: Final[int] = 0x5E3
TIME_SIZE: Final[int] = 7
TIMER_MAX_SECONDS: Final[int] = 99 * 3600 + 59 * 60 + 59
WORLD_OFFSET: Final[int] = 0x5F3
PLAYER_XY_OFFSET: Final[int] = 0x5F5
CHARACTER_BLOCK_OFFSET: Final[int] = 0x200
CHARACTER_BLOCK_SIZE: Final[int] = 0x50

# Shared tech IDs and masks: data/character_runtime_static_evidence.json.
TECH_COUNTS_OFFSET: Final[int] = 0x0430
TECH_SINGLE_MASKS_OFFSET: Final[int] = 0x0437
TECH_DUAL_MASKS_OFFSET: Final[int] = 0x043E
TECH_TRIPLE_MASKS_OFFSET: Final[int] = 0x044D
MAGIC_ACCESS_OFFSET: Final[int] = 0x07E3
CHAR_TOTAL_TP_OFFSET: Final[int] = 0x16
CHAR_NEXT_TECH_TP_OFFSET: Final[int] = 0x2D
# 0x80, plus 0x10 once all eight single techs are learned (TP awards stop); = DS +0x06.
CHAR_TECH_FLAGS_OFFSET: Final[int] = 0x02

ITEM_TYPE_OFFSET: Final[int] = 0x000
ITEM_COUNT_OFFSET: Final[int] = 0x100
INVENTORY_SIZE: Final[int] = 256

CHARACTER_NAMES: Final[tuple[str, ...]] = (
    "Crono",
    "Marle",
    "Lucca",
    "Robo",
    "Frog",
    "Ayla",
    "Magus",
)

PARTY_ID_TO_NAME: Final[dict[int, str]] = {
    0: "Crono",
    1: "Marle",
    2: "Lucca",
    3: "Robo",
    4: "Frog",
    5: "Ayla",
    6: "Magus",
}

NAME_ENCODE_TABLE: Final[dict[str, int]] = {
    **{chr(ord("A") + index): 0xA0 + index for index in range(26)},
    **{chr(ord("a") + index): 0xBA + index for index in range(26)},
    **{chr(ord("0") + index): 0xD4 + index for index in range(10)},
    "!": 0xDE,
    "?": 0xDF,
    "`": 0xE1,
    "'": 0xE2,
    ":": 0xE3,
    "&": 0xE4,
    "/": 0xE0,
    "(": 0xE5,
    ")": 0xE6,
    "=": 0xEA,
    "-": 0xEB,
    "+": 0xEC,
    "%": 0xED,
    "#": 0xF3,
    ".": 0xE8,
    ",": 0xE9,
    " ": 0xEF,
}

NAME_DECODE_TABLE: Final[dict[int, str]] = {
    **{0xA0 + index: chr(ord("A") + index) for index in range(26)},
    **{0xBA + index: chr(ord("a") + index) for index in range(26)},
    **{0xD4 + index: chr(ord("0") + index) for index in range(10)},
    0xDE: "!",
    0xDF: "?",
    0xE1: "`",
    0xE2: "'",
    0xE3: ":",
    0xE4: "&",
    0xE0: "/",
    0xE5: "(",
    0xE6: ")",
    0xEA: "=",
    0xEB: "-",
    0xEC: "+",
    0xED: "%",
    0xF3: "#",
    0xE7: "'",
    0xE8: ".",
    0xE9: ",",
    0xEF: " ",
    0xFF: " ",
    0xF1: "...",
    0x13: "Crono",
    0x14: "Marle",
    0x15: "Lucca",
    0x16: "Robo",
    0x17: "Frog",
    0x18: "Ayla",
    0x19: "Magus",
    0x1E: "Nadia",
    0x20: "Epoch",
}


class SnesAdapterError(SaveconvError):
    """Raised when SNES save parsing or validation fails."""


@dataclass(frozen=True, slots=True)
class SnesSlot:
    """One extracted SNES save slot."""

    index: int
    offset: int
    data: bytes


@dataclass(frozen=True, slots=True)
class SnesChecksumStatus:
    """Checksum validation results for all SNES slots."""

    expected: tuple[int, ...]
    actual: tuple[int, ...]

    def is_valid(self) -> bool:
        """Return whether all checksum entries match."""

        return self.expected == self.actual


@dataclass(frozen=True, slots=True)
class SnesSaveFile:
    """Parsed SNES file-level view."""

    raw_bytes: bytes
    slots: tuple[SnesSlot, ...]
    last_save_marker: int
    checksum_status: SnesChecksumStatus


@dataclass(frozen=True, slots=True)
class DecodedParty:
    """Active party names plus any raw IDs that remain unknown."""

    active: tuple[str, ...]
    raw_ids: tuple[int, int, int]
    unknown_ids: tuple[int, ...]


class SnesSaveAdapter:
    """Parser/validator for raw Chrono Trigger SNES save files."""

    format_id = "snes-raw"

    def __init__(self, *, version: SnesVersion = "usa") -> None:
        self.version: SnesVersion = version

    def _region(self) -> str | None:
        return "Japan" if self.version == "japan" else None

    def parse(self, raw_bytes: bytes) -> SnesSaveFile:
        """Parse a raw 0x2000-byte SNES SRAM file."""

        validate_file_size(raw_bytes)
        slots = extract_slots(raw_bytes)
        checksum_status = validate_snes_checksums(raw_bytes, slots=slots)
        last_save_marker = parse_last_save_marker(raw_bytes)
        return SnesSaveFile(
            raw_bytes=raw_bytes,
            slots=slots,
            last_save_marker=last_save_marker,
            checksum_status=checksum_status,
        )

    def extract_ir(self, save_file: SnesSaveFile, slot_index: int) -> ChronoTriggerIr:
        """Decode one SNES slot into the direction-neutral Chrono Trigger IR."""

        validate_slot_index(slot_index)
        slot = save_file.slots[slot_index]
        empty_slot = is_empty_slot(slot.data)
        names = decode_slot_names(slot.data, version=self.version)
        party = decode_party(slot.data)
        characters = (
            decode_empty_character_stats() if empty_slot else decode_character_stats(slot.data)
        )
        checksum_valid = (
            save_file.checksum_status.expected[slot_index]
            == save_file.checksum_status.actual[slot_index]
        )
        timer_bytes = list(slot.data[TIME_OFFSET : TIME_OFFSET + TIME_SIZE])
        timer_seconds = None if empty_slot else decode_timer_seconds(slot.data)
        inventory_items = [] if empty_slot else cast(list[object], decode_inventory(slot.data))
        world_raw = read_u16le(slot.data, WORLD_OFFSET)
        map_id = None if empty_slot else read_u16le(slot.data, WORLD_OFFSET)
        warnings: list[str] = []
        if party.unknown_ids:
            warnings.append(
                "unknown SNES party member IDs preserved in "
                "native.source.format_specific.unknown_party_ids"
            )
        if empty_slot:
            warnings.append("empty SNES slot decoded conservatively")
        elif names_have_unknown_bytes(names):
            warnings.append("unsupported SNES name bytes rendered as placeholder text")
            affected = ", ".join(
                label
                for label, name in zip((*CHARACTER_NAMES, "Epoch"), names, strict=True)
                if "<0x" in name
            )
            warnings.append(
                name_warning(
                    f"SNES names contain bytes outside the {self.version.upper()} "
                    f"name table ({affected})"
                )
            )
        save_count = slot.data[SAVE_COUNT_OFFSET]
        gold = read_u24le(slot.data, GOLD_OFFSET)
        position = None if empty_slot else build_position(slot.data)
        active_party = [] if empty_slot else list(party.active)
        canonical_characters: CharactersCanonicalDict = {
            "Crono": characters["Crono"].to_dict(),
            "Marle": characters["Marle"].to_dict(),
            "Lucca": characters["Lucca"].to_dict(),
            "Robo": characters["Robo"].to_dict(),
            "Frog": characters["Frog"].to_dict(),
            "Ayla": characters["Ayla"].to_dict(),
            "Magus": characters["Magus"].to_dict(),
        }
        format_specific: FormatSpecificDict = {
            "slot_offset": slot.offset,
            "options_bytes": list(slot.data[0x590 : 0x590 + 12]),
            "last_save_marker": save_file.last_save_marker,
            "is_empty_slot": empty_slot,
            "party_ids": list(party.raw_ids),
            "unknown_party_ids": list(party.unknown_ids),
            "timer_bytes": timer_bytes,
            "world_raw": world_raw,
            "cathedral_checkpoint": build_cathedral_checkpoint_state(slot.data, self.format_id),
            "silver_points_checkpoint": build_silver_points_state(slot.data, self.format_id),
            "household_state": build_household_state(slot.data, self.format_id),
            "inventory_validation": inspect_inventory(slot.data, self.format_id),
        }
        meta: MetaDict = {
            "game": "chrono-trigger",
            "source": {
                "format": self.format_id,
                "slot": slot_index,
                "region": self._region(),
            },
            "parser_version": "v1",
            "checksum_valid": checksum_valid,
            "warnings": warnings,
        }
        canonical: CanonicalDict = {
            "names": _canonical_names(names, empty_slot),
            "resources": {
                "gold": None if empty_slot else gold,
                # Native save count wraps at 0xFF; preserve the raw byte value.
                "save_count": None if empty_slot else save_count,
                "silver_points": None if empty_slot else slot.data[SILVER_POINTS_OFFSET],
                "cat_food": None if empty_slot else slot.data[CAT_FOOD_OFFSET],
            },
            "party": {
                "active": active_party,
            },
            "characters": canonical_characters,
            "techs": {
                "counts": list(slot.data[TECH_COUNTS_OFFSET : TECH_COUNTS_OFFSET + 7]),
                "single_masks": list(
                    slot.data[TECH_SINGLE_MASKS_OFFSET : TECH_SINGLE_MASKS_OFFSET + 7]
                ),
                "dual_masks": list(slot.data[TECH_DUAL_MASKS_OFFSET : TECH_DUAL_MASKS_OFFSET + 15]),
                "triple_masks": list(
                    slot.data[TECH_TRIPLE_MASKS_OFFSET : TECH_TRIPLE_MASKS_OFFSET + 15]
                ),
                "magic_access_mask": slot.data[MAGIC_ACCESS_OFFSET],
            },
            "inventory": {
                "native_items": inventory_items,
                "canonical_items": [],
                "mapping_ready": not empty_slot,
            },
            "progress": {
                "timer": {"seconds": timer_seconds} if timer_seconds is not None else None,
                "world": {"map_id": map_id} if map_id is not None else None,
                "position": position,
                "story_state": None,
            },
        }
        if empty_slot:
            del canonical["techs"]
        native: NativeDict = {
            "source": {
                "format_specific": format_specific,
                "offsets": {
                    "party": [
                        slot.offset + PARTY_OFFSET,
                        slot.offset + PARTY_OFFSET + 1,
                        slot.offset + PARTY_OFFSET + 2,
                    ],
                    "save_count": [slot.offset + SAVE_COUNT_OFFSET],
                    "silver_points": [slot.offset + SILVER_POINTS_OFFSET],
                    "cat_food": [slot.offset + CAT_FOOD_OFFSET],
                    "gold": list(range(slot.offset + GOLD_OFFSET, slot.offset + GOLD_OFFSET + 3)),
                    "timer": list(
                        range(slot.offset + TIME_OFFSET, slot.offset + TIME_OFFSET + TIME_SIZE)
                    ),
                    "world": [slot.offset + WORLD_OFFSET, slot.offset + WORLD_OFFSET + 1],
                    "position": [
                        slot.offset + PLAYER_XY_OFFSET,
                        slot.offset + PLAYER_XY_OFFSET + 1,
                    ],
                    "names": [
                        slot.offset + NAME_AREA_OFFSET + index * NAME_ENTRY_SIZE
                        for index in range(8)
                    ],
                },
                "raw_checksum": {
                    "expected": save_file.checksum_status.expected[slot_index],
                    "actual": save_file.checksum_status.actual[slot_index],
                },
            },
            "target_templates": {},
        }
        opaque: OpaqueDict = {
            "notes": [],
            "unknown_regions": [],
        }

        return ChronoTriggerIr(
            meta=meta,
            canonical=canonical,
            native=native,
            confidence=_slot_confidence(empty_slot, names, party),
            opaque=opaque,
        )


def _canonical_names(names: tuple[str, ...], empty_slot: bool) -> NamesCanonicalDict:
    name_characters: NamesCharactersDict = {
        "Crono": None if empty_slot else names[0],
        "Marle": None if empty_slot else names[1],
        "Lucca": None if empty_slot else names[2],
        "Robo": None if empty_slot else names[3],
        "Frog": None if empty_slot else names[4],
        "Ayla": None if empty_slot else names[5],
        "Magus": None if empty_slot else names[6],
    }
    return {"characters": name_characters, "epoch": None if empty_slot else names[7]}


def _slot_confidence(
    empty_slot: bool, names: tuple[str, ...], party: DecodedParty
) -> dict[str, str]:
    names_confidence = (
        "unknown"
        if empty_slot
        else ("provisional" if names_have_unknown_bytes(names) else "confirmed")
    )
    resource_confidence = "unknown" if empty_slot else "confirmed"
    party_confidence = (
        "unknown" if empty_slot else ("confirmed" if not party.unknown_ids else "provisional")
    )
    character_confidence = "unknown" if empty_slot else "provisional"
    character_field_confidence = "unknown" if empty_slot else "confirmed"
    progress_position_confidence = "unknown" if empty_slot else "confirmed"
    return {
        "canonical.names": names_confidence,
        "canonical.resources.gold": resource_confidence,
        "canonical.resources.save_count": resource_confidence,
        "canonical.resources.silver_points": resource_confidence,
        "canonical.resources.cat_food": resource_confidence,
        "canonical.party.active": party_confidence,
        "canonical.characters": character_confidence,
        "canonical.characters.level": character_field_confidence,
        "canonical.characters.exp": character_field_confidence,
        "canonical.characters.next_level_exp": character_field_confidence,
        "canonical.characters.total_tp": character_field_confidence,
        "canonical.characters.next_tech_tp": character_field_confidence,
        "canonical.characters.tech_flags": character_field_confidence,
        "canonical.techs": character_field_confidence,
        "canonical.characters.current_hp": character_field_confidence,
        "canonical.characters.max_hp": character_field_confidence,
        "canonical.characters.base_max_hp": character_field_confidence,
        "canonical.characters.current_mp": character_field_confidence,
        "canonical.characters.max_mp": character_field_confidence,
        "canonical.characters.stats": character_field_confidence,
        "canonical.characters.equipment": character_field_confidence,
        "canonical.inventory": "unknown" if empty_slot else "confirmed",
        "canonical.progress.timer": "unknown" if empty_slot else "derived",
        "canonical.progress.world": "unknown" if empty_slot else "provisional",
        "canonical.progress.position": progress_position_confidence,
        "canonical.progress.story_state": "unknown",
    }


def validate_file_size(raw_bytes: bytes) -> None:
    """Validate the fixed SNES SRAM file size."""

    if len(raw_bytes) != FILE_SIZE:
        raise SnesAdapterError(
            f"invalid SNES save size: expected 0x{FILE_SIZE:04X}, got 0x{len(raw_bytes):04X}"
        )


def extract_slots(raw_bytes: bytes) -> tuple[SnesSlot, ...]:
    """Extract the three fixed-size SNES save slots."""

    validate_file_size(raw_bytes)
    return tuple(
        SnesSlot(
            index=slot_index,
            offset=slot_index * SLOT_SIZE,
            data=raw_bytes[slot_index * SLOT_SIZE : (slot_index + 1) * SLOT_SIZE],
        )
        for slot_index in range(SLOT_COUNT)
    )


def parse_last_save_marker(raw_bytes: bytes) -> int:
    """Return the raw last-save marker byte without semantic interpretation."""

    return raw_bytes[LAST_SAVE_OFFSET]


def read_u16le(data: bytes, offset: int) -> int:
    """Read an unsigned 16-bit little-endian value."""

    return int.from_bytes(read_bytes(data, offset, 2), "little")


def read_u24le(data: bytes, offset: int) -> int:
    """Read an unsigned 24-bit little-endian value."""

    return int.from_bytes(read_bytes(data, offset, 3), "little")


def read_bytes(data: bytes, offset: int, length: int) -> bytes:
    """Read a fixed-width byte slice or raise when it is out of bounds."""

    if offset < 0 or length < 0 or offset + length > len(data):
        raise SnesAdapterError(
            f"read out of bounds: offset=0x{offset:X}, length=0x{length:X}, size=0x{len(data):X}"
        )
    return data[offset : offset + length]


def compute_slot_checksum(slot_bytes: bytes) -> int:
    """Compute the folded 16-bit checksum used by the SNES save file."""

    if len(slot_bytes) % 2 != 0:
        raise SnesAdapterError(f"invalid SNES slot checksum input length: 0x{len(slot_bytes):X}")

    checksum = 0
    for pos in range(len(slot_bytes) - 2, -1, -2):
        word = slot_bytes[pos] | (slot_bytes[pos + 1] << 8)
        # The documented/editor-compatible fold happens before the next add.
        if checksum > 0xFFFF:
            checksum -= 0xFFFF
        checksum += word
    return checksum & 0xFFFF


def validate_snes_checksums(
    raw_bytes: bytes, *, slots: tuple[SnesSlot, ...] | None = None
) -> SnesChecksumStatus:
    """Validate the three slot checksums stored in the file."""

    validate_file_size(raw_bytes)
    extracted_slots = slots if slots is not None else extract_slots(raw_bytes)
    expected = tuple(
        read_u16le(raw_bytes, CHECKSUM_BASE + slot_index * 2) for slot_index in range(SLOT_COUNT)
    )
    actual = tuple(compute_slot_checksum(slot.data) for slot in extracted_slots)
    return SnesChecksumStatus(expected=expected, actual=actual)


def write_snes_checksums(raw_bytes: bytes) -> bytes:
    """Return a copy of ``raw_bytes`` with all three checksum entries rewritten."""

    validate_file_size(raw_bytes)
    out = bytearray(raw_bytes)
    for slot in extract_slots(raw_bytes):
        checksum = compute_slot_checksum(slot.data)
        offset = CHECKSUM_BASE + slot.index * 2
        out[offset : offset + 2] = checksum.to_bytes(2, "little")
    return bytes(out)


def write_snes_slot_checksum(raw_bytes: bytes, slot_index: int) -> bytes:
    """Return a copy of ``raw_bytes`` with one slot checksum rewritten."""

    validate_file_size(raw_bytes)
    validate_slot_index(slot_index)
    out = bytearray(raw_bytes)
    slot = extract_slots(raw_bytes)[slot_index]
    checksum = compute_slot_checksum(slot.data)
    offset = CHECKSUM_BASE + slot_index * 2
    out[offset : offset + 2] = checksum.to_bytes(2, "little")
    return bytes(out)


def decode_snes_name(name_bytes: bytes, *, version: SnesVersion = "usa") -> str:
    """Decode the five glyph positions in a six-byte SNES name field."""

    decoded: list[str] = []
    for value in name_bytes[: NAME_ENTRY_SIZE - 1]:
        if value == 0x00:
            break
        table = DECODE if version == "japan" else NAME_DECODE_TABLE
        decoded.append(table.get(value, f"<0x{value:02X}>"))
    return "".join(decoded).rstrip(" ")


def encode_snes_name(
    text: str, *, length: int = NAME_ENTRY_SIZE, version: SnesVersion = "usa"
) -> bytes:
    """Encode one Unicode name into the supported SNES save-name byte set."""

    if length < 2:
        raise SnesAdapterError(f"invalid SNES name field length: {length}")
    encoded: list[int] = []
    index = 0
    while index < len(text):
        if version == "usa" and text.startswith("...", index):
            encoded.append(0xF1)
            index += 3
            continue
        value = (ENCODE if version == "japan" else NAME_ENCODE_TABLE).get(text[index])
        if value is None:
            raise SnesAdapterError(f"unsupported SNES name character: {text[index]!r}")
        encoded.append(value)
        index += 1
    capacity = min(NAME_ENTRY_SIZE - 1, length - 1)
    if len(encoded) > capacity:
        raise SnesAdapterError(f"SNES name exceeds glyph capacity: {len(encoded)} > {capacity}")
    # A zero byte count underflows dialogue expansion. FF is a blank glyph in
    # both renderers; use five nonzero blanks for canonical empty. JP entry trims
    # all-FF candidates, but native JP cross-loads retain USA blank name fields.
    if not encoded:
        encoded = [0xFF] * capacity
    return bytes(encoded) + b"\x00" * (length - len(encoded))


def decode_slot_names(slot_bytes: bytes, *, version: SnesVersion = "usa") -> tuple[str, ...]:
    """Decode all eight name entries from a slot."""

    return tuple(
        decode_snes_name(
            slot_bytes[
                NAME_AREA_OFFSET + index * NAME_ENTRY_SIZE : NAME_AREA_OFFSET
                + (index + 1) * NAME_ENTRY_SIZE
            ],
            version=version,
        )
        for index in range(8)
    )


def names_have_unknown_bytes(names: tuple[str, ...]) -> bool:
    """Return whether any decoded name still contains placeholder escapes."""

    return any("<0x" in name for name in names)


def decode_party(slot_bytes: bytes) -> DecodedParty:
    """Decode the active party ordering from the slot."""

    party: list[str] = []
    raw_ids = tuple(slot_bytes[PARTY_OFFSET : PARTY_OFFSET + 3])
    unknown_ids: list[int] = []
    for value in raw_ids:
        if value in PARTY_INACTIVE_IDS:
            continue
        name = PARTY_ID_TO_NAME.get(value)
        if name is not None:
            party.append(name)
            continue
        unknown_ids.append(value)
    return DecodedParty(
        active=tuple(party),
        raw_ids=(raw_ids[0], raw_ids[1], raw_ids[2]),
        unknown_ids=tuple(unknown_ids),
    )


def validate_slot_index(slot_index: int) -> None:
    """Reject slot indexes outside the fixed SNES slot range."""

    if not 0 <= slot_index < SLOT_COUNT:
        raise SnesAdapterError(f"slot index out of range: {slot_index}")


def is_empty_slot(slot_bytes: bytes) -> bool:
    """Return whether a slot is fully zeroed and should be treated as empty."""

    return all(value == 0x00 for value in slot_bytes)


def build_position(slot_bytes: bytes) -> PositionDict:
    """Decode the confirmed raw player X/Y bytes."""

    return {
        "x": slot_bytes[PLAYER_XY_OFFSET],
        "y": slot_bytes[PLAYER_XY_OFFSET + 1],
    }


def decode_empty_character_stats() -> dict[str, CharacterCanonical]:
    """Return empty canonical character entries for an unused slot."""

    return {name: CharacterCanonical() for name in CHARACTER_NAMES}


def decode_character_stats(slot_bytes: bytes) -> dict[str, CharacterCanonical]:
    """Decode the confirmed subset of the seven playable character blocks."""

    characters: dict[str, CharacterCanonical] = {}
    for index, name in enumerate(CHARACTER_NAMES):
        start = CHARACTER_BLOCK_OFFSET + index * CHARACTER_BLOCK_SIZE
        block = slot_bytes[start : start + CHARACTER_BLOCK_SIZE]
        characters[name] = CharacterCanonical(
            level=block[0x12],
            exp=read_u24le(block, 0x13),
            next_level_exp=read_u16le(block, 0x2B),
            total_tp=read_u24le(block, CHAR_TOTAL_TP_OFFSET),
            next_tech_tp=read_u16le(block, CHAR_NEXT_TECH_TP_OFFSET),
            tech_flags=block[CHAR_TECH_FLAGS_OFFSET],
            current_hp=read_u16le(block, 0x03),
            base_max_hp=read_u16le(block, 0x05),
            max_hp=read_u16le(block, 0x3F),
            current_mp=read_u16le(block, 0x07),
            max_mp=read_u16le(block, 0x09),
            stats={
                "baseline_power": block[0x2F],
                "baseline_stamina": block[0x30],
                "baseline_hit": block[0x32],
                "baseline_evade": block[0x33],
                "baseline_magic": block[0x34],
                "baseline_magdef": block[0x35],
                "base_power": block[0x0B],
                "base_stamina": block[0x0C],
                "base_speed": block[0x0D],
                "base_magic": block[0x0E],
                "base_hit": block[0x0F],
                "base_evade": block[0x10],
                "base_magdef": block[0x11],
                "current_power": block[0x36],
                "current_stamina": block[0x37],
                "current_speed": block[0x38],
                "current_magic": block[0x39],
                "current_hit": block[0x3A],
                "current_evade": block[0x3B],
                "current_magdef": block[0x3C],
                "current_attack": block[0x3D],
                "current_defense": block[0x3E],
            },
            equipment={
                "weapon": block[0x29],
                "helmet": block[0x27],
                "armor": block[0x28],
                "accessory": block[0x2A],
            },
        )
    return characters


def decode_inventory(
    slot_bytes: bytes,
) -> list[dict[str, int]]:
    """Decode the SNES flat inventory into a list of (snes_id, count) entries."""

    items: list[dict[str, int]] = []
    for i in range(INVENTORY_SIZE):
        snes_id = slot_bytes[ITEM_TYPE_OFFSET + i]
        count = slot_bytes[ITEM_COUNT_OFFSET + i]
        if snes_id == 0 or count == 0:
            continue
        items.append({"snes_id": snes_id, "count": count})
    return items


def decode_timer_seconds(slot_bytes: bytes) -> int | None:
    """Decode frames, seconds, minute/hour digits, and the overflow flag.

    The game displays 99:59 once the flag is set; elapsed time beyond that
    is unrecoverable, so the canonical value saturates at 99:59:59.
    """

    timer = slot_bytes[TIME_OFFSET : TIME_OFFSET + TIME_SIZE]
    if len(timer) < TIME_SIZE:
        return None
    if timer[6]:
        return TIMER_MAX_SECONDS
    seconds = timer[1]
    minutes = timer[2] + 10 * timer[3]
    hours = timer[4] + 10 * timer[5]
    return hours * 3600 + minutes * 60 + seconds


def encode_timer_seconds(total_seconds: int) -> bytes:
    """Encode whole seconds, resetting the frame counter and overflow flag."""

    if not 0 <= total_seconds <= TIMER_MAX_SECONDS:
        raise SnesAdapterError(f"SNES timer seconds are out of range: {total_seconds}")
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return bytes((0, seconds, minutes % 10, minutes // 10, hours % 10, hours // 10, 0))
