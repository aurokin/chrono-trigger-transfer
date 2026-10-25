"""DS raw save adapter for Chrono Trigger."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal, cast

from saveconv.core.errors import SaveconvError
from saveconv.games.chrono_trigger.adapters.identity import has_japanese_script, name_warning
from saveconv.games.chrono_trigger.adapters.snes import CHARACTER_NAMES
from saveconv.games.chrono_trigger.checkpoint_state import build_cathedral_checkpoint_state
from saveconv.games.chrono_trigger.ds_names import NAME_FIELD_LENGTH, decode_name
from saveconv.games.chrono_trigger.household_state import build_household_state
from saveconv.games.chrono_trigger.inventory_layout import (
    ACCESSORIES_MAX as ACCESSORIES_MAX,
)
from saveconv.games.chrono_trigger.inventory_layout import (
    ACCESSORIES_OFFSET as ACCESSORIES_OFFSET,
)
from saveconv.games.chrono_trigger.inventory_layout import (
    ARMORS_MAX as ARMORS_MAX,
)
from saveconv.games.chrono_trigger.inventory_layout import (
    ARMORS_OFFSET as ARMORS_OFFSET,
)
from saveconv.games.chrono_trigger.inventory_layout import (
    CONSUMABLES_MAX as CONSUMABLES_MAX,
)
from saveconv.games.chrono_trigger.inventory_layout import (
    CONSUMABLES_OFFSET as CONSUMABLES_OFFSET,
)
from saveconv.games.chrono_trigger.inventory_layout import (
    HELMETS_MAX as HELMETS_MAX,
)
from saveconv.games.chrono_trigger.inventory_layout import (
    HELMETS_OFFSET as HELMETS_OFFSET,
)
from saveconv.games.chrono_trigger.inventory_layout import (
    INVENTORY_ENTRY_SIZE as INVENTORY_ENTRY_SIZE,
)
from saveconv.games.chrono_trigger.inventory_layout import (
    INVENTORY_LAYOUT as INVENTORY_LAYOUT,
)
from saveconv.games.chrono_trigger.inventory_layout import (
    KEY_ITEMS_MAX as KEY_ITEMS_MAX,
)
from saveconv.games.chrono_trigger.inventory_layout import (
    KEY_ITEMS_OFFSET as KEY_ITEMS_OFFSET,
)
from saveconv.games.chrono_trigger.inventory_layout import (
    WEAPONS_MAX as WEAPONS_MAX,
)
from saveconv.games.chrono_trigger.inventory_layout import (
    WEAPONS_OFFSET as WEAPONS_OFFSET,
)
from saveconv.games.chrono_trigger.inventory_state import inspect_inventory
from saveconv.games.chrono_trigger.ir import (
    CanonicalDict,
    CharacterCanonical,
    CharactersCanonicalDict,
    ChronoTriggerIr,
    FormatSpecificDict,
    MetaDict,
    NamesCharactersDict,
    NativeDict,
    OpaqueDict,
    PositionDict,
    ProgressCanonicalDict,
)
from saveconv.games.chrono_trigger.silver_points_state import build_silver_points_state
from saveconv.games.chrono_trigger.verified_party import (
    PARTY_EMPTY_SENTINEL as PARTY_EMPTY_SENTINEL,
)
from saveconv.games.chrono_trigger.verified_party import (
    PARTY_ID_TO_NAME,
    PARTY_INACTIVE_IDS,
)

HEADER_SIZE: Final[int] = 0x28
FILE_HEADER_MARKER_OFFSET: Final[int] = 0x04
FILE_HEADER_MARKER_TEXT: Final[str] = "フォーマット済みファイルデータ"
FILE_HEADER_MARKER_BYTES: Final[bytes] = FILE_HEADER_MARKER_TEXT.encode("shift_jis")
SLOT_BASE: Final[int] = 0x28
SLOT_SIZE: Final[int] = 0x2800
SLOT_COUNT: Final[int] = 3
SETTINGS_RECORD_OFFSET: Final[int] = SLOT_BASE + SLOT_COUNT * SLOT_SIZE
SETTINGS_RECORD_SIZE: Final[int] = 0x7D8
MIN_FILE_SIZE: Final[int] = SETTINGS_RECORD_OFFSET + SETTINGS_RECORD_SIZE
SLOT_MARKER_OFFSET: Final[int] = 0x04
SLOT_MARKER_BYTES: Final[bytes] = "クロノトリガーセーブデータダミー".encode("shift_jis")
# Formatted, never-written adventure slots use this marker despite holding nonzero bytes.
UNUSED_SLOT_MARKER_BYTES: Final[bytes] = "フォーマット済みファイルデータ\uff01".encode("shift_jis")
RECORD_LENGTH_OFFSET: Final[int] = 0x24
CHECKSUM_OFFSET: Final[int] = 0x0000
CHECKSUM_SIZE: Final[int] = 4
SILVER_POINTS_OFFSET: Final[int] = 0x027A
CAT_FOOD_OFFSET: Final[int] = 0x0287
STATUS_BLOCK_OFFSET: Final[int] = 0x045C
STATUS_BLOCK_SIZE: Final[int] = 96

# Shared tech IDs and masks: data/character_runtime_static_evidence.json.
TECH_COUNTS_OFFSET: Final[int] = 0x0C68
TECH_SINGLE_MASKS_OFFSET: Final[int] = 0x0C6F
TECH_DUAL_MASKS_OFFSET: Final[int] = 0x0C76
TECH_TRIPLE_MASKS_OFFSET: Final[int] = 0x0C85
MAGIC_ACCESS_OFFSET: Final[int] = 0x0408
CHAR_TOTAL_TP_OFFSET: Final[int] = 0x20
CHAR_NEXT_TECH_TP_OFFSET: Final[int] = 0x3C
# 0x80, plus 0x10 once all eight single techs are learned; the same byte as SNES +0x02.
CHAR_TECH_FLAGS_OFFSET: Final[int] = 0x06
# Extras (Dojo) tech-list registry and joined-member mask: data/ds_only_state_findings.json.
TECH_REGISTRY_OFFSET: Final[int] = 0x20BB
TECH_REGISTRY_SIZE: Final[int] = 15
JOINED_MASK_OFFSET: Final[int] = 0x0D41

NAME_OFFSET: Final[int] = 0x0C98
NAME_STRIDE: Final[int] = 16
NAME_TEXT_LENGTH: Final[int] = NAME_FIELD_LENGTH
EPOCH_NAME_OFFSET: Final[int] = 0x0D08
PARTY_OFFSET: Final[int] = 0x0D38
PARTY_SIZE: Final[int] = 3
MONEY_OFFSET: Final[int] = 0x0D44
SAVE_COUNT_OFFSET: Final[int] = 0x0D48
# The game stops counting saves at 99: a save at 99 writes 99 again, and late public native
# saves hold exactly 99 (data/campaign_smoke_results.json, public DS corpus).
SAVE_COUNT_MAX: Final[int] = 99
TIMER_OFFSET: Final[int] = 0x0D4C
TIMER_MIRROR_OFFSET: Final[int] = 0x21E8
MAP_ID_OFFSET: Final[int] = 0x0428
POSITION_WORD_OFFSET: Final[int] = 0x042A
ERA_INDICATOR_OFFSET: Final[int] = 0x204A

# DS character status block field offsets (relative to each 96-byte character block)
CHAR_ID_OFFSET: Final[int] = 0x00
CHAR_HP_OFFSET: Final[int] = 0x0A
CHAR_MAX_HP_OFFSET: Final[int] = 0x08
CHAR_MP_OFFSET: Final[int] = 0x0E
CHAR_MAX_MP_OFFSET: Final[int] = 0x0C
CHAR_LEVEL_OFFSET: Final[int] = 0x19
CHAR_BASE_MAX_HP_OFFSET: Final[int] = 0x10
CHAR_BASE_POWER_OFFSET: Final[int] = 0x12
CHAR_BASE_STAMINA_OFFSET: Final[int] = 0x13
CHAR_BASE_SPEED_OFFSET: Final[int] = 0x14
CHAR_BASE_MAGIC_OFFSET: Final[int] = 0x15
CHAR_BASE_HIT_OFFSET: Final[int] = 0x16
CHAR_BASE_EVADE_OFFSET: Final[int] = 0x17
CHAR_BASE_MAGDEF_OFFSET: Final[int] = 0x18
CHAR_EXP_OFFSET: Final[int] = 0x1C
CHAR_NEXT_LEVEL_EXP_OFFSET: Final[int] = 0x3A
CHAR_WEAPON_OFFSET: Final[int] = 0x32
CHAR_ARMOR_OFFSET: Final[int] = 0x34
CHAR_HELMET_OFFSET: Final[int] = 0x36
CHAR_ACCESSORY_OFFSET: Final[int] = 0x38
CHAR_CURRENT_POWER_OFFSET: Final[int] = 0x44
CHAR_CURRENT_STAMINA_OFFSET: Final[int] = 0x45
CHAR_CURRENT_SPEED_OFFSET: Final[int] = 0x46
CHAR_CURRENT_MAGIC_OFFSET: Final[int] = 0x47
CHAR_CURRENT_HIT_OFFSET: Final[int] = 0x48
CHAR_CURRENT_EVADE_OFFSET: Final[int] = 0x49
CHAR_CURRENT_MAGDEF_OFFSET: Final[int] = 0x4A
CHAR_CURRENT_ATTACK_OFFSET: Final[int] = 0x4B
CHAR_CURRENT_DEFENSE_OFFSET: Final[int] = 0x4C



class DsAdapterError(SaveconvError):
    """Raised when DS save parsing or validation fails."""


@dataclass(frozen=True, slots=True)
class DsSlot:
    """One extracted DS save slot."""

    index: int
    offset: int
    data: bytes


@dataclass(frozen=True, slots=True)
class DsChecksumStatus:
    """Checksum validation results for all visible DS slots."""

    expected: tuple[int, ...]
    actual: tuple[int, ...]

    def is_valid(self) -> bool:
        """Return whether all slot checksum entries match."""

        return self.expected == self.actual


@dataclass(frozen=True, slots=True)
class DecodedParty:
    """Decoded party names plus raw IDs that remain unknown."""

    active: tuple[str, ...]
    raw_ids: tuple[int, int, int]
    unknown_ids: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class DsSaveFile:
    """Parsed DS file-level view."""

    raw_bytes: bytes
    slots: tuple[DsSlot, ...]
    header_marker: str
    checksum_status: DsChecksumStatus


class DsSaveAdapter:
    """Parser/validator for raw Chrono Trigger DS save files."""

    format_id = "ds-raw"

    def parse(self, raw_bytes: bytes) -> DsSaveFile:
        """Parse a raw DS save file with three visible adventure slots."""

        validate_file_size(raw_bytes)
        header_marker = validate_header_marker(raw_bytes)
        slots = extract_slots(raw_bytes)
        checksum_status = validate_ds_checksums(raw_bytes, slots=slots)
        return DsSaveFile(
            raw_bytes=raw_bytes,
            slots=slots,
            header_marker=header_marker,
            checksum_status=checksum_status,
        )

    def extract_ir(self, save_file: DsSaveFile, slot_index: int) -> ChronoTriggerIr:
        """Decode one DS slot into the direction-neutral Chrono Trigger IR."""

        validate_slot_index(slot_index)
        slot = save_file.slots[slot_index]
        names = decode_slot_names(slot.data)
        epoch_name = decode_ds_name(
            slot.data[EPOCH_NAME_OFFSET : EPOCH_NAME_OFFSET + NAME_TEXT_LENGTH]
        )
        party = decode_party(slot.data)
        status_blocks = decode_character_status_blocks(slot.data)
        checksum_valid = (
            save_file.checksum_status.expected[slot_index]
            == save_file.checksum_status.actual[slot_index]
        )
        warnings: list[str] = []
        if names_have_replacement_characters(names) or text_has_replacement_characters(epoch_name):
            warnings.append("unsupported DS Shift_JIS bytes rendered as replacement text")
        warnings.extend(name_identity_warnings((*names, epoch_name)))
        if party.unknown_ids:
            warnings.append(
                "unknown DS party IDs preserved in native.source.format_specific.unknown_party_ids"
            )
        name_confidence = (
            "provisional"
            if names_have_replacement_characters(names)
            or text_has_replacement_characters(epoch_name)
            else "confirmed"
        )
        party_confidence = "confirmed" if not party.unknown_ids else "provisional"
        name_characters: NamesCharactersDict = {
            "Crono": names[0],
            "Marle": names[1],
            "Lucca": names[2],
            "Robo": names[3],
            "Frog": names[4],
            "Ayla": names[5],
            "Magus": names[6],
        }
        canonical_characters: CharactersCanonicalDict = {
            "Crono": status_blocks["Crono"].to_dict(),
            "Marle": status_blocks["Marle"].to_dict(),
            "Lucca": status_blocks["Lucca"].to_dict(),
            "Robo": status_blocks["Robo"].to_dict(),
            "Frog": status_blocks["Frog"].to_dict(),
            "Ayla": status_blocks["Ayla"].to_dict(),
            "Magus": status_blocks["Magus"].to_dict(),
        }
        map_id = read_u16le(slot.data, MAP_ID_OFFSET) if checksum_valid else None
        position = decode_position(slot.data) if checksum_valid else None
        timer: dict[str, object] | None = (
            {"seconds": read_u32le(slot.data, TIMER_OFFSET)} if checksum_valid else None
        )
        inventory_items: list[object] = cast(
            list[object],
            decode_inventory_entries(slot.data) if checksum_valid else [],
        )
        progress: ProgressCanonicalDict = {
            "timer": timer,
            "world": {"map_id": map_id} if map_id is not None else None,
            "position": position,
            "story_state": None,
        }
        format_specific: FormatSpecificDict = {
            "header_marker": save_file.header_marker,
            "slot_offset": slot.offset,
            "party_ids": list(party.raw_ids),
            "unknown_party_ids": list(party.unknown_ids),
            "character_status_blocks": build_status_block_report(slot.data),
            "progress_candidates": build_progress_candidate_report(slot.data),
            "cathedral_checkpoint": build_cathedral_checkpoint_state(slot.data, self.format_id),
            "silver_points_checkpoint": build_silver_points_state(slot.data, self.format_id),
            "household_state": build_household_state(slot.data, self.format_id),
            "inventory_validation": inspect_inventory(slot.data, self.format_id),
            "tech_registry": list(
                slot.data[TECH_REGISTRY_OFFSET : TECH_REGISTRY_OFFSET + TECH_REGISTRY_SIZE]
            ),
            "joined_mask": slot.data[JOINED_MASK_OFFSET],
        }
        meta: MetaDict = {
            "game": "chrono-trigger",
            "source": {
                "format": self.format_id,
                "slot": slot_index,
                "region": None,
            },
            "parser_version": "v1",
            "checksum_valid": checksum_valid,
            "warnings": warnings,
        }
        canonical: CanonicalDict = {
            "names": {
                "characters": name_characters,
                "epoch": epoch_name,
            },
            "resources": {
                "gold": read_u32le(slot.data, MONEY_OFFSET),
                "save_count": read_u32le(slot.data, SAVE_COUNT_OFFSET),
                "silver_points": slot.data[SILVER_POINTS_OFFSET],
                "cat_food": slot.data[CAT_FOOD_OFFSET],
            },
            "party": {
                "active": list(party.active),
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
                "mapping_ready": checksum_valid,
            },
            "progress": progress,
        }
        native: NativeDict = {
            "source": {
                "format_specific": format_specific,
                "offsets": {
                    "silver_points": [slot.offset + SILVER_POINTS_OFFSET],
                    "cat_food": [slot.offset + CAT_FOOD_OFFSET],
                    "character_status_blocks": [
                        slot.offset + STATUS_BLOCK_OFFSET + index * STATUS_BLOCK_SIZE
                        for index in range(len(CHARACTER_NAMES))
                    ],
                    "character_names": [
                        slot.offset + NAME_OFFSET + index * NAME_STRIDE
                        for index in range(len(CHARACTER_NAMES))
                    ],
                    "epoch_name": [slot.offset + EPOCH_NAME_OFFSET],
                    "party": [
                        slot.offset + PARTY_OFFSET,
                        slot.offset + PARTY_OFFSET + 1,
                        slot.offset + PARTY_OFFSET + 2,
                    ],
                    "gold": list(range(slot.offset + MONEY_OFFSET, slot.offset + MONEY_OFFSET + 4)),
                    "save_count": list(
                        range(slot.offset + SAVE_COUNT_OFFSET, slot.offset + SAVE_COUNT_OFFSET + 4)
                    ),
                    "timer": list(
                        range(slot.offset + TIMER_OFFSET, slot.offset + TIMER_OFFSET + 4)
                    ),
                    "timer_mirror": list(
                        range(
                            slot.offset + TIMER_MIRROR_OFFSET,
                            slot.offset + TIMER_MIRROR_OFFSET + 4,
                        )
                    ),
                    "world": [slot.offset + MAP_ID_OFFSET, slot.offset + MAP_ID_OFFSET + 1],
                    "position": [
                        slot.offset + POSITION_WORD_OFFSET,
                        slot.offset + POSITION_WORD_OFFSET + 1,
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

        # Fields only a valid slot checksum confirms.
        checked = "confirmed" if checksum_valid else "unknown"
        return ChronoTriggerIr(
            meta=meta,
            canonical=canonical,
            native=native,
            confidence={
                "canonical.names": name_confidence,
                "canonical.resources.gold": "confirmed",
                "canonical.resources.save_count": "confirmed",
                "canonical.resources.silver_points": "confirmed",
                "canonical.resources.cat_food": "confirmed",
                "canonical.party.active": party_confidence,
                "canonical.characters": "provisional",
                "canonical.characters.level": "confirmed",
                "canonical.characters.current_hp": "confirmed",
                "canonical.characters.max_hp": "confirmed",
                "canonical.characters.base_max_hp": "confirmed",
                "canonical.characters.current_mp": "confirmed",
                "canonical.characters.max_mp": "confirmed",
                "canonical.characters.exp": "confirmed",
                "canonical.characters.next_level_exp": "confirmed",
                "canonical.characters.total_tp": checked,
                "canonical.characters.next_tech_tp": checked,
                "canonical.characters.tech_flags": checked,
                "canonical.techs": checked,
                "canonical.characters.stats": "confirmed",
                "canonical.characters.equipment": "confirmed",
                "canonical.inventory": "unknown",
                "canonical.progress.timer": checked,
                "canonical.progress.world": checked,
                "canonical.progress.position": checked,
                "canonical.progress.story_state": "unknown",
            },
            opaque=opaque,
        )


def validate_file_size(raw_bytes: bytes) -> None:
    """Require the adventure slots and the complete file-level settings record."""

    if len(raw_bytes) < MIN_FILE_SIZE:
        raise DsAdapterError(
            f"invalid DS save size: expected at least 0x{MIN_FILE_SIZE:X}, got 0x{len(raw_bytes):X}"
        )



def validate_slot_record(
    slot_bytes: bytes, *, role: Literal["source", "destination"], slot_index: int
) -> None:
    """Match the native ARM9 adventure reader's type and declared-length checks."""

    label = f"selected DS {role} slot {slot_index + 1}"
    marker = slot_bytes[SLOT_MARKER_OFFSET:RECORD_LENGTH_OFFSET]
    if not any(slot_bytes) or marker == UNUSED_SLOT_MARKER_BYTES:
        raise DsAdapterError(
            f"{label} is empty/unused; choose a populated slot, or create a save "
            "in that slot in the game first"
        )
    if marker != SLOT_MARKER_BYTES:
        raise DsAdapterError(f"{label} has an invalid native record type marker")
    length = read_u32le(slot_bytes, RECORD_LENGTH_OFFSET)
    if length != SLOT_SIZE:
        raise DsAdapterError(
            f"{label} has an invalid declared record length: 0x{length:X}; "
            f"expected 0x{SLOT_SIZE:X}"
        )


def validate_header_marker(raw_bytes: bytes) -> str:
    """Return the expected header marker or raise if it does not match."""

    validate_file_size(raw_bytes)
    actual = raw_bytes[
        FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)
    ]
    if actual != FILE_HEADER_MARKER_BYTES:
        raise DsAdapterError("invalid DS header marker")
    return FILE_HEADER_MARKER_TEXT


def ds_abs(slot_index: int, local_offset: int) -> int:
    """Convert one slot-local address to its absolute file offset."""

    validate_slot_index(slot_index)
    if not 0 <= local_offset < SLOT_SIZE:
        raise DsAdapterError(f"local offset out of range: 0x{local_offset:X}")
    return SLOT_BASE + slot_index * SLOT_SIZE + local_offset


def extract_slots(raw_bytes: bytes) -> tuple[DsSlot, ...]:
    """Extract the three visible DS save slots."""

    validate_file_size(raw_bytes)
    return tuple(
        DsSlot(
            index=slot_index,
            offset=ds_abs(slot_index, 0),
            data=raw_bytes[ds_abs(slot_index, 0) : ds_abs(slot_index, 0) + SLOT_SIZE],
        )
        for slot_index in range(SLOT_COUNT)
    )


def read_bytes(data: bytes, offset: int, length: int) -> bytes:
    """Read a fixed-width byte slice or raise when it is out of bounds."""

    if offset < 0 or length < 0 or offset + length > len(data):
        raise DsAdapterError(
            f"read out of bounds: offset=0x{offset:X}, length=0x{length:X}, size=0x{len(data):X}"
        )
    return data[offset : offset + length]


def read_u32le(data: bytes, offset: int) -> int:
    """Read an unsigned 32-bit little-endian value."""

    return int.from_bytes(read_bytes(data, offset, 4), "little")


def read_u16le(data: bytes, offset: int) -> int:
    """Read an unsigned 16-bit little-endian value."""

    return int.from_bytes(read_bytes(data, offset, 2), "little")


def compute_slot_checksum(slot_bytes: bytes) -> int:
    """Compute the DS slot checksum from local offset 0x0004 onward."""

    if len(slot_bytes) != SLOT_SIZE:
        raise DsAdapterError(f"invalid DS slot checksum input length: 0x{len(slot_bytes):X}")
    return sum(slot_bytes[CHECKSUM_OFFSET + CHECKSUM_SIZE :])


def validate_ds_checksums(
    raw_bytes: bytes, *, slots: tuple[DsSlot, ...] | None = None
) -> DsChecksumStatus:
    """Validate the visible DS slot checksums stored in the file."""

    validate_file_size(raw_bytes)
    extracted_slots = slots if slots is not None else extract_slots(raw_bytes)
    expected = tuple(read_u32le(slot.data, CHECKSUM_OFFSET) for slot in extracted_slots)
    actual = tuple(compute_slot_checksum(slot.data) for slot in extracted_slots)
    return DsChecksumStatus(expected=expected, actual=actual)


def write_ds_slot_checksum(raw_bytes: bytes, slot_index: int) -> bytes:
    """Return a copy of ``raw_bytes`` with one visible slot checksum rewritten."""

    validate_file_size(raw_bytes)
    validate_slot_index(slot_index)
    out = bytearray(raw_bytes)
    slot_offset = ds_abs(slot_index, 0)
    slot_bytes = raw_bytes[slot_offset : slot_offset + SLOT_SIZE]
    checksum = compute_slot_checksum(slot_bytes)
    out[slot_offset + CHECKSUM_OFFSET : slot_offset + CHECKSUM_SIZE] = checksum.to_bytes(
        4, "little"
    )
    return bytes(out)


def decode_ds_text(text_bytes: bytes) -> str:
    """Decode one fixed-width Shift_JIS text field conservatively."""

    raw_text = text_bytes.split(b"\x00", 1)[0]
    return raw_text.decode("shift_jis", errors="replace")


def decode_ds_name(name_bytes: bytes) -> str:
    """Treat a nonempty ASCII blank spelling as the canonical empty name."""

    return decode_name(name_bytes)


def decode_slot_names(slot_bytes: bytes) -> tuple[str, ...]:
    """Decode the seven playable-character name fields from a DS slot."""

    return tuple(
        decode_ds_name(
            slot_bytes[
                NAME_OFFSET + index * NAME_STRIDE : NAME_OFFSET
                + index * NAME_STRIDE
                + NAME_TEXT_LENGTH
            ]
        )
        for index in range(len(CHARACTER_NAMES))
    )


def text_has_replacement_characters(text: str) -> bool:
    """Return whether Shift_JIS decoding inserted replacement characters."""

    return "\ufffd" in text


def names_have_replacement_characters(names: tuple[str, ...]) -> bool:
    """Return whether any decoded DS name contains replacement characters."""

    return any(text_has_replacement_characters(name) for name in names)


def name_identity_warnings(names: tuple[str, ...]) -> list[str]:
    """Keep encoding anomalies distinct from Japanese text that decodes correctly."""

    warnings: list[str] = []
    for description, predicate in (
        ("invalid Shift_JIS", text_has_replacement_characters),
        ("Japanese-script characters outside the validated USA name set", has_japanese_script),
    ):
        affected = ", ".join(
            label for label, name in zip((*CHARACTER_NAMES, "Epoch"), names, strict=True)
            if predicate(name)
        )
        if affected:
            warnings.append(name_warning(f"DS names contain {description} ({affected})"))
    return warnings


def decode_party(slot_bytes: bytes) -> DecodedParty:
    """Decode the active party ordering from a DS slot."""

    raw_ids = tuple(slot_bytes[PARTY_OFFSET : PARTY_OFFSET + PARTY_SIZE])
    active: list[str] = []
    unknown_ids: list[int] = []
    for value in raw_ids:
        if value in PARTY_INACTIVE_IDS:
            continue
        name = PARTY_ID_TO_NAME.get(value)
        if name is None:
            unknown_ids.append(value)
            continue
        active.append(name)
    return DecodedParty(
        active=tuple(active),
        raw_ids=(raw_ids[0], raw_ids[1], raw_ids[2]),
        unknown_ids=tuple(unknown_ids),
    )


def decode_character_status_blocks(slot_bytes: bytes) -> dict[str, CharacterCanonical]:
    """Decode the confirmed read-only subset of the seven DS status blocks."""

    characters: dict[str, CharacterCanonical] = {}
    for index, name in enumerate(CHARACTER_NAMES):
        start = STATUS_BLOCK_OFFSET + index * STATUS_BLOCK_SIZE
        block = slot_bytes[start : start + STATUS_BLOCK_SIZE]
        characters[name] = CharacterCanonical(
            level=block[CHAR_LEVEL_OFFSET],
            exp=read_u32le(block, CHAR_EXP_OFFSET),
            next_level_exp=read_u16le(block, CHAR_NEXT_LEVEL_EXP_OFFSET),
            total_tp=read_u32le(block, CHAR_TOTAL_TP_OFFSET),
            next_tech_tp=read_u16le(block, CHAR_NEXT_TECH_TP_OFFSET),
            tech_flags=block[CHAR_TECH_FLAGS_OFFSET],
            current_mp=read_u16le(block, CHAR_MP_OFFSET),
            max_mp=read_u16le(block, CHAR_MAX_MP_OFFSET),
            current_hp=read_u16le(block, CHAR_HP_OFFSET),
            max_hp=read_u16le(block, CHAR_MAX_HP_OFFSET),
            base_max_hp=read_u16le(block, CHAR_BASE_MAX_HP_OFFSET),
            stats={
                "baseline_power": block[0x3E],
                "baseline_stamina": block[0x3F],
                "baseline_hit": block[0x40],
                "baseline_evade": block[0x41],
                "baseline_magic": block[0x42],
                "baseline_magdef": block[0x43],
                "base_power": block[CHAR_BASE_POWER_OFFSET],
                "base_stamina": block[CHAR_BASE_STAMINA_OFFSET],
                "base_speed": block[CHAR_BASE_SPEED_OFFSET],
                "base_magic": block[CHAR_BASE_MAGIC_OFFSET],
                "base_hit": block[CHAR_BASE_HIT_OFFSET],
                "base_evade": block[CHAR_BASE_EVADE_OFFSET],
                "base_magdef": block[CHAR_BASE_MAGDEF_OFFSET],
                "current_power": block[CHAR_CURRENT_POWER_OFFSET],
                "current_stamina": block[CHAR_CURRENT_STAMINA_OFFSET],
                "current_speed": block[CHAR_CURRENT_SPEED_OFFSET],
                "current_magic": block[CHAR_CURRENT_MAGIC_OFFSET],
                "current_hit": block[CHAR_CURRENT_HIT_OFFSET],
                "current_evade": block[CHAR_CURRENT_EVADE_OFFSET],
                "current_magdef": block[CHAR_CURRENT_MAGDEF_OFFSET],
                "current_attack": block[CHAR_CURRENT_ATTACK_OFFSET],
                "current_defense": block[CHAR_CURRENT_DEFENSE_OFFSET],
            },
            equipment={
                "weapon": read_u16le(block, CHAR_WEAPON_OFFSET),
                "armor": read_u16le(block, CHAR_ARMOR_OFFSET),
                "helmet": read_u16le(block, CHAR_HELMET_OFFSET),
                "accessory": read_u16le(block, CHAR_ACCESSORY_OFFSET),
            },
        )
    return characters


def build_status_block_report(slot_bytes: bytes) -> list[dict[str, object]]:
    """Return per-character status-block details for inspection workflows.

    Values use the same confirmed mappings as canonical character fields.
    """

    characters = decode_character_status_blocks(slot_bytes)
    reports: list[dict[str, object]] = []
    for index, name in enumerate(CHARACTER_NAMES):
        start = STATUS_BLOCK_OFFSET + index * STATUS_BLOCK_SIZE
        block = slot_bytes[start : start + STATUS_BLOCK_SIZE]
        character = characters[name]
        reports.append(
            {
                "name": name,
                "block_index": index,
                "local_offset": start,
                "char_id": block[CHAR_ID_OFFSET],
                "current_hp": character.current_hp,
                "max_hp": character.max_hp,
                "level": character.level,
                "current_mp": character.current_mp,
                "max_mp": character.max_mp,
                "base_max_hp": character.base_max_hp,
                "exp": character.exp,
                "next_level_exp": character.next_level_exp,
                "stats": character.stats,
                "equipment": character.equipment,
            }
        )
    return reports


def build_progress_candidate_report(slot_bytes: bytes) -> dict[str, object]:
    """Return read-only DS progress details for inspection workflows."""

    return {
        "timer_mirror_seconds": read_u32le(slot_bytes, TIMER_MIRROR_OFFSET),
        "map_id_candidate": read_u16le(slot_bytes, MAP_ID_OFFSET),
        "position_candidate": build_position_candidate(slot_bytes),
        # Independent byte consumers; 0x204B is not the high byte of this candidate.
        "era_indicator_candidate": slot_bytes[ERA_INDICATOR_OFFSET],
    }


def decode_inventory_entries(slot_bytes: bytes) -> list[dict[str, object]]:
    """Decode non-empty DS inventory entries across all category arrays."""

    entries: list[dict[str, object]] = []
    for category, base_offset, capacity in INVENTORY_LAYOUT:
        for entry_index in range(capacity):
            entry_offset = base_offset + entry_index * INVENTORY_ENTRY_SIZE
            ds_id = read_u16le(slot_bytes, entry_offset)
            count = slot_bytes[entry_offset + 2]
            if ds_id == 0 or count == 0:
                continue
            entries.append(
                {
                    "category": category,
                    "ds_id": ds_id,
                    "count": count,
                }
            )
    return entries


def decode_position(slot_bytes: bytes) -> PositionDict:
    """Decode the confirmed packed DS X/Y position word."""

    position_word = read_u16le(slot_bytes, POSITION_WORD_OFFSET)
    return {
        "x": position_word & 0xFF,
        "y": (position_word >> 8) & 0xFF,
    }


def build_position_candidate(slot_bytes: bytes) -> dict[str, int]:
    """Return the packed-position report used by DS inspection workflows."""

    position = decode_position(slot_bytes)
    return {
        "word": read_u16le(slot_bytes, POSITION_WORD_OFFSET),
        "x": position["x"],
        "y": position["y"],
    }


def validate_slot_index(slot_index: int) -> None:
    """Reject slot indexes outside the visible DS slot range."""

    if not 0 <= slot_index < SLOT_COUNT:
        raise DsAdapterError(f"slot index out of range: {slot_index}")
