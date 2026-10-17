"""Read-only inspection helpers for raw Chrono Trigger SNES saves."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, cast

from saveconv.games.chrono_trigger.adapters.snes import SnesSaveAdapter
from saveconv.games.chrono_trigger.slot_summary import inventory_summary, story_summary


def default_snapshot_path(path: Path) -> Path:
    """Return the default sibling JSON snapshot path for one raw SNES save."""

    return path.with_suffix(".inspect.json")


def build_snes_raw_inspection_report(path: Path) -> dict[str, object]:
    """Return a JSON-serializable summary for one raw SNES save file."""

    raw_bytes = path.read_bytes()
    adapter = SnesSaveAdapter()
    save_file = adapter.parse(raw_bytes)
    slots: list[dict[str, object]] = []
    occupied_slots: list[int] = []
    empty_slots: list[int] = []
    valid_checksum_slots: list[int] = []
    invalid_checksum_slots: list[int] = []
    for slot_index in range(len(save_file.slots)):
        ir = adapter.extract_ir(save_file, slot_index).to_dict()
        meta = cast(dict[str, Any], ir["meta"])
        canonical = cast(dict[str, Any], ir["canonical"])
        names = cast(dict[str, Any], canonical["names"])
        resources = cast(dict[str, Any], canonical["resources"])
        party = cast(dict[str, Any], canonical["party"])
        progress = cast(dict[str, Any], canonical["progress"])
        native = cast(dict[str, Any], ir["native"])
        native_source = cast(dict[str, Any], native["source"])
        format_specific = cast(dict[str, Any], native_source["format_specific"])
        slot_number = slot_index + 1
        if bool(meta["checksum_valid"]):
            valid_checksum_slots.append(slot_number)
        else:
            invalid_checksum_slots.append(slot_number)
        if bool(format_specific["is_empty_slot"]):
            empty_slots.append(slot_number)
        else:
            occupied_slots.append(slot_number)
        data = save_file.slots[slot_index].data
        live = bool(meta["checksum_valid"]) and not format_specific["is_empty_slot"]
        slots.append(
            {
                "slot_index": slot_index,
                "slot_number": slot_number,
                "offset": save_file.slots[slot_index].offset,
                "checksum_valid": meta["checksum_valid"],
                "warnings": meta["warnings"],
                "is_empty_slot": format_specific["is_empty_slot"],
                "resources": resources,
                "party_active": party["active"],
                "party_ids": format_specific["party_ids"],
                "unknown_party_ids": format_specific["unknown_party_ids"],
                "epoch_name": names["epoch"],
                "character_names": names["characters"],
                "progress": {
                    "position": progress["position"],
                    "timer": format_specific["timer_bytes"],
                    "world_raw": format_specific["world_raw"],
                },
                "story": story_summary(data, "snes-raw") if live else None,
                "inventory": inventory_summary(data, "snes-raw") if live else None,
            }
        )
    return {
        "path": str(path),
        "file_size": len(raw_bytes),
        "sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "last_save_marker": save_file.last_save_marker,
        "checksum_expected": list(save_file.checksum_status.expected),
        "checksum_actual": list(save_file.checksum_status.actual),
        "occupied_slots": occupied_slots,
        "empty_slots": empty_slots,
        "valid_checksum_slots": valid_checksum_slots,
        "invalid_checksum_slots": invalid_checksum_slots,
        "slots": slots,
    }


def write_snes_raw_inspection_snapshot(
    input_path: Path, *, output_path: Path | None = None
) -> Path:
    """Write an inspection report next to a raw SNES save and return the output path."""

    destination = output_path if output_path is not None else default_snapshot_path(input_path)
    report = build_snes_raw_inspection_report(input_path)
    destination.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return destination
