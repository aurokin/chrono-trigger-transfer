"""Validate DS save bytes against the observed runtime RAM crosswalk."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, cast

from saveconv.core.errors import SaveconvError
from saveconv.games.chrono_trigger.adapters.ds import (
    SLOT_COUNT,
    ds_abs,
    extract_slots,
    read_bytes,
    validate_file_size,
    validate_slot_index,
)

EXACT_STATUSES: frozenset[str] = frozenset(
    {
        "exact",
        "prefix_exact_then_runtime_divergence",
    }
)


class DsRuntimeCrosswalkError(SaveconvError):
    """Raised when DS runtime crosswalk validation cannot be completed."""


@dataclass(frozen=True, slots=True)
class RuntimeCrosswalkRegion:
    """One save-to-runtime RAM mapping entry."""

    name: str
    slot_local_offset: int
    flat_ram_offset: int
    ds_bus_address: int
    width: int
    status: str
    source_group: Literal["confirmed_runtime_mappings", "non_exact_runtime_regions"]
    encoding: str | None = None


def _repo_data_path(filename: str) -> Path:
    return Path(__file__).resolve().parents[4] / "data" / filename


def _parse_hex_int(value: object, *, field_name: str) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return int(value, 16) if value.startswith("0x") else int(value, 10)
    raise DsRuntimeCrosswalkError(f"invalid integer field {field_name}: {value!r}")


def _load_crosswalk_payload() -> dict[str, Any]:
    data_path = _repo_data_path("ds_runtime_ram_crosswalk.json")
    return cast(dict[str, Any], json.loads(data_path.read_text(encoding="utf-8")))


def load_runtime_crosswalk_regions() -> tuple[RuntimeCrosswalkRegion, ...]:
    """Load the curated DS save-to-runtime RAM mappings."""

    payload = _load_crosswalk_payload()
    regions: list[RuntimeCrosswalkRegion] = []
    for group_name in ("confirmed_runtime_mappings", "non_exact_runtime_regions"):
        raw_entries = payload.get(group_name, [])
        if not isinstance(raw_entries, list):
            raise DsRuntimeCrosswalkError(f"invalid crosswalk group: {group_name}")
        entries = cast(list[dict[str, object]], raw_entries)
        for raw_entry in entries:
            width_field = (
                "observed_width"
                if group_name == "confirmed_runtime_mappings"
                else "tested_width"
            )
            regions.append(
                RuntimeCrosswalkRegion(
                    name=str(raw_entry["name"]),
                    slot_local_offset=_parse_hex_int(
                        raw_entry["slot_local_offset"], field_name="slot_local_offset"
                    ),
                    flat_ram_offset=_parse_hex_int(
                        raw_entry["flat_ram_offset"], field_name="flat_ram_offset"
                    ),
                    ds_bus_address=_parse_hex_int(
                        raw_entry["ds_bus_address"], field_name="ds_bus_address"
                    ),
                    width=_parse_hex_int(raw_entry[width_field], field_name=width_field),
                    status=str(raw_entry["status"]),
                    source_group=group_name,
                    encoding=(
                        str(raw_entry["encoding"])
                        if raw_entry.get("encoding") is not None
                        else None
                    ),
                )
            )
    return tuple(regions)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _first_mismatch(expected: bytes, actual: bytes) -> dict[str, object] | None:
    for index, expected_byte in enumerate(expected):
        actual_byte = actual[index]
        if expected_byte != actual_byte:
            return {
                "relative_offset": f"0x{index:x}",
                "expected": f"0x{expected_byte:02x}",
                "actual": f"0x{actual_byte:02x}",
            }
    return None


def read_runtime_ram_dump(path: Path) -> bytes:
    """Read either a binary RAM dump or a whitespace-separated byte-hex dump."""

    raw = path.read_bytes()
    stripped = raw.strip()
    if not stripped:
        raise DsRuntimeCrosswalkError("RAM dump is empty")
    try:
        text = stripped.decode("ascii")
    except UnicodeDecodeError:
        return raw
    tokens = text.split()
    if all(
        1 <= len(token) <= 2
        and all(char in "0123456789abcdefABCDEF" for char in token)
        for token in tokens
    ):
        return bytes(int(token, 16) for token in tokens)
    return raw


def _region_report(
    region: RuntimeCrosswalkRegion,
    *,
    slot_data: bytes,
    ram_dump: bytes | None,
) -> dict[str, object]:
    expected = read_bytes(slot_data, region.slot_local_offset, region.width)
    report: dict[str, object] = {
        "name": region.name,
        "status": region.status,
        "slot_local_offset": f"0x{region.slot_local_offset:04x}",
        "flat_ram_offset": f"0x{region.flat_ram_offset:05x}",
        "ds_bus_address": f"0x{region.ds_bus_address:08x}",
        "width": f"0x{region.width:x}",
        "expected_sha256": _sha256(expected),
    }
    if region.encoding is not None:
        report["encoding"] = region.encoding
    if ram_dump is None:
        return report
    if region.flat_ram_offset + region.width > len(ram_dump):
        raise DsRuntimeCrosswalkError(
            "RAM dump too short for "
            f"{region.name}: need 0x{region.flat_ram_offset + region.width:X} bytes, "
            f"got 0x{len(ram_dump):X}"
        )
    actual = ram_dump[region.flat_ram_offset : region.flat_ram_offset + region.width]
    first_mismatch = _first_mismatch(expected, actual)
    report.update(
        {
            "actual_sha256": _sha256(actual),
            "matches": first_mismatch is None,
        }
    )
    if first_mismatch is not None:
        report["first_mismatch"] = first_mismatch
    return report


def build_ds_runtime_crosswalk_report(
    save_path: Path,
    *,
    slot_index: int,
    ram_dump_path: Path | None = None,
) -> dict[str, Any]:
    """Build a save-to-runtime crosswalk prediction or validation report."""

    validate_slot_index(slot_index)
    raw_save = save_path.read_bytes()
    ram_dump = read_runtime_ram_dump(ram_dump_path) if ram_dump_path is not None else None
    return build_ds_runtime_crosswalk_report_from_bytes(
        raw_save,
        slot_index=slot_index,
        save_path=str(save_path),
        ram_dump=ram_dump,
        ram_dump_path=str(ram_dump_path) if ram_dump_path is not None else None,
    )


def build_ds_runtime_crosswalk_report_from_bytes(
    raw_save: bytes,
    *,
    slot_index: int,
    save_path: str | None = None,
    ram_dump: bytes | None = None,
    ram_dump_path: str | None = None,
) -> dict[str, Any]:
    """Build a save-to-runtime crosswalk report from in-memory DS save bytes."""

    validate_slot_index(slot_index)
    validate_file_size(raw_save)
    slot = extract_slots(raw_save)[slot_index]
    regions = load_runtime_crosswalk_regions()
    exact_regions = [
        region
        for region in regions
        if region.source_group == "confirmed_runtime_mappings"
        and region.status in EXACT_STATUSES
    ]
    non_exact_regions = [
        region
        for region in regions
        if region.source_group == "non_exact_runtime_regions"
        or region.status not in EXACT_STATUSES
    ]
    exact_reports = [
        _region_report(region, slot_data=slot.data, ram_dump=ram_dump)
        for region in exact_regions
    ]
    non_exact_reports = [
        _region_report(region, slot_data=slot.data, ram_dump=ram_dump)
        for region in non_exact_regions
    ]
    failures = [
        report
        for report in exact_reports
        if report.get("matches") is False
    ]
    mode = "validate" if ram_dump is not None else "predict"
    summary_status = "predicted"
    if ram_dump is not None:
        summary_status = "passed" if not failures else "failed"
    payload = _load_crosswalk_payload()
    bridge = cast(dict[str, object], payload.get("linear_bridge", {}))
    return {
        "schema_version": 1,
        "mode": mode,
        "status": summary_status,
        "save_path": save_path,
        "save_sha256": _sha256(raw_save),
        "ram_dump_path": ram_dump_path,
        "ram_dump_sha256": _sha256(ram_dump) if ram_dump is not None else None,
        "slot_index": slot_index,
        "slot_number": slot_index + 1,
        "slot_base_absolute": f"0x{ds_abs(slot_index, 0):04x}",
        "linear_bridge": bridge,
        "summary": {
            "checked_exact_regions": len(exact_reports),
            "passed": len(exact_reports) - len(failures) if ram_dump is not None else None,
            "failed": len(failures) if ram_dump is not None else None,
            "research_only_regions": len(non_exact_reports),
            "slot_count": SLOT_COUNT,
        },
        "regions": exact_reports,
        "research_only_regions": non_exact_reports,
    }
