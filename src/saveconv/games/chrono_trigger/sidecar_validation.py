"""Validate untrusted game-specific sidecar payloads before any restoration planner runs."""

from __future__ import annotations

import re

from saveconv.core.plans.conversion_plan import SidecarCapture
from saveconv.core.sidecars.document import SidecarError, validate_sidecar_text
from saveconv.games.chrono_trigger.adapters.ds import NAME_TEXT_LENGTH
from saveconv.games.chrono_trigger.adapters.snes import (
    CHARACTER_NAMES,
    SnesAdapterError,
    encode_snes_name,
)
from saveconv.games.chrono_trigger.crosswalk import (
    EMPTY_EQUIPMENT,
    ds_slot_equipment_to_snes,
    snes_slot_equipment_to_ds,
    snes_to_ds_item,
)
from saveconv.games.chrono_trigger.ds_names import encode_name
from saveconv.games.chrono_trigger.inventory_state import ds_exclusive
from saveconv.games.chrono_trigger.planners import ds_history
from saveconv.games.chrono_trigger.planners.ds_bag import DS_CATEGORIES
from saveconv.games.chrono_trigger.planners.snes_bag import ORDER_FIELD, ORDER_FIELDS

_SCALARS = frozenset(
    ("canonical.resources.gold", "canonical.resources.save_count", "canonical.progress.timer")
)
_NAMES = frozenset(
    ("canonical.names.epoch", *(f"canonical.names.characters.{n}" for n in CHARACTER_NAMES))
)


def _integer(value: object, minimum: int, maximum: int, label: str) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise SidecarError(f"{label} must be an integer in {minimum}..{maximum}")
    return value


def _gear(value: object, slot: str, platform: str, label: str) -> None:
    item = _integer(value, 0, 0xFFFF, label)
    if platform == "ds":
        valid = ds_slot_equipment_to_snes(slot, item) is not None or ds_exclusive(item, slot)
    else:
        valid = snes_slot_equipment_to_ds(slot, item) is not None
    if not valid:
        raise SidecarError(f"{label} is outside the native {platform.upper()} {slot} range")


def _history(entry: SidecarCapture) -> None:
    label = f"sidecar {entry.field}"
    if entry.exported_value != "":
        raise SidecarError(f"{label}.exported_value must be an empty string")
    if entry.field == f"{ds_history.FIELD_PREFIX}arena_clock":
        _integer(entry.original_value, 0, 0xFFFFFFFF, f"{label}.original_value")
        return
    size = ds_history.capture_sizes().get(entry.field)
    if size is None:
        raise SidecarError(f"{label} is not a declared history region")
    value = entry.original_value
    try:
        if (not isinstance(value, str) or len(value) != size * 2
                or len(bytes.fromhex(value)) != size):
            raise ValueError
    except ValueError as exc:
        raise SidecarError(f"{label}.original_value must be exactly {size} bytes of hex") from exc


def _name(value: str, platform: str, label: str) -> None:
    """Require a name to survive the original platform's native text encoding."""

    try:
        if platform == "snes":
            try:
                encode_snes_name(value)
            except SnesAdapterError:
                encode_snes_name(value, version="japan")
        elif "\x00" in value or len(encode_name(value)) > NAME_TEXT_LENGTH:
            raise ValueError("embedded terminator or name exceeds native byte capacity")
    except (SnesAdapterError, ValueError) as exc:
        raise SidecarError(
            f"{label} name is not representable on {platform.upper()}: {exc}"
        ) from exc


def _entry(entry: SidecarCapture, platform: str) -> None:
    label = f"sidecar {entry.field}"
    if entry.field in ORDER_FIELDS:
        _bag_order(entry, platform)
    elif entry.field in _SCALARS:
        for key, value in (("original_value", entry.original_value),
                           ("exported_value", entry.exported_value)):
            _integer(value, 0, 0xFFFFFFFF, f"{label}.{key}")
    elif entry.field in _NAMES:
        if not isinstance(entry.original_value, str) or not isinstance(entry.exported_value, str):
            raise SidecarError(f"{label} name values must be strings")
        _name(entry.original_value, platform, label)
        _name(entry.exported_value, "snes" if platform == "ds" else "ds", label)
    elif match := re.fullmatch(r"canonical\.inventory\.ds_only\[0x([0-9a-fA-F]+)\]", entry.field):
        item = int(match[1], 16)
        category = item >> 12
        if category >= len(DS_CATEGORIES) or not ds_exclusive(item, DS_CATEGORIES[category]):
            raise SidecarError(f"{label} item ID is outside the native DS-only ranges")
        _integer(entry.original_value, 1, 99, f"{label}.original_value")
        _integer(entry.exported_value, 0, 0, f"{label}.exported_value")
    elif entry.field.startswith(ds_history.FIELD_PREFIX):
        _history(entry)
    else:
        _equipment_entry(entry)


def _bag_order(entry: SidecarCapture, platform: str) -> None:
    label = f"sidecar {entry.field}"
    if platform != "snes":
        raise SidecarError(f"{label} requires SNES-origin capture values")
    value = entry.original_value
    if not isinstance(value, str) or re.fullmatch(r"(?:[0-9a-f]{2}){0,256}", value) is None:
        raise SidecarError(f"{label} must be at most 256 item IDs in lower-case hex")
    ids = bytes.fromhex(value)
    if len(set(ids)) != len(ids):
        raise SidecarError(f"{label} must not repeat an item ID")
    for item_id in ids:
        item = snes_to_ds_item(item_id)
        if item is None or (entry.field == ORDER_FIELD and item.category == "key_item"):
            raise SidecarError(f"{label} contains an unsupported SNES item ID")
    if entry.exported_value != "":
        raise SidecarError(f"{label}.exported_value must be an empty string")


def _equipment_entry(entry: SidecarCapture) -> None:
    character = re.fullmatch(r"canonical\.characters\.([^.]+)\.equipment\.([^.]+)", entry.field)
    stash = re.fullmatch(r"canonical\.progress\.blackbird_stash\[([0-2])\]\.([^.]+)", entry.field)
    if character is not None and character[1] in CHARACTER_NAMES:
        slot = character[2]
    elif stash is not None:
        slot = stash[2]
    else:
        raise SidecarError(f"sidecar field {entry.field!r} has no declared restoration type")
    if slot not in EMPTY_EQUIPMENT:
        raise SidecarError(f"sidecar {entry.field} has an unknown equipment slot")
    _gear(entry.original_value, slot, "ds", f"sidecar {entry.field}.original_value")
    _gear(entry.exported_value, slot, "snes", f"sidecar {entry.field}.exported_value")


def validate_sidecar_entries(entries: tuple[SidecarCapture, ...], original_format: str) -> None:
    """Reject a malformed payload atomically, including entries this profile cannot restore.

    CLI discovery handles these errors like an unreadable sidecar: optional discovery warns
    and ignores it, while required or explicitly selected input refuses. Direct API callers
    receive the same clean SidecarError.
    """

    platform = original_format.split("-", 1)[0]
    for entry in entries:
        for value in (entry.field, entry.reason, entry.original_value, entry.exported_value):
            if isinstance(value, str):
                validate_sidecar_text(value, "entry text")
        if platform != "ds" and entry.field not in _SCALARS | _NAMES | ORDER_FIELDS:
            raise SidecarError(f"sidecar {entry.field} requires DS-origin capture values")
        _entry(entry, platform)
