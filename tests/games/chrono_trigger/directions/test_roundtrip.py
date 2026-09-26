from __future__ import annotations

from dataclasses import replace
from typing import cast

import pytest

from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_DEFAULT,
    CHRONO_TRIGGER_DS_SOURCE_INVENTORY,
    CHRONO_TRIGGER_SNES_SOURCE_INVENTORY,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters.ds import (
    FILE_HEADER_MARKER_BYTES,
    MIN_FILE_SIZE,
    DsSaveAdapter,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.adapters.snes import SnesSaveAdapter, write_snes_checksums
from saveconv.games.chrono_trigger.crosswalk import ds_to_snes_shared_item, snes_to_ds_item
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import SnesToDsDirection
from saveconv.games.chrono_trigger.inventory_layout import INVENTORY_LAYOUT


@pytest.mark.parametrize("return_slot", [0, 1, 2])
def test_shared_fields_roundtrip_preserves_unowned_return_template_bytes(return_slot: int) -> None:
    source = bytearray(0x2000)
    for index in range(8):
        start = 0x5B0 + index * 6
        source[start : start + 6] = bytes((0xA0 + index, 0xFF, 0, 0, 0, 0))
    source[0x580:0x583] = bytes.fromhex("80 02 00")
    source[0x59C] = 37
    source[0x5E0:0x5E3] = (54321).to_bytes(3, "little")
    source[0x5E3:0x5EA] = bytes.fromhex("00 05 04 00 03 00 00")
    source[0x203:0x20B] = bytes.fromhex("64 00 78 00 0A 00 14 00")
    source[0x212] = 6
    source[0x213:0x216] = (440).to_bytes(3, "little")
    source[0x22D:0x22F] = (12).to_bytes(2, "little")
    source[0x43E] = 0xE0
    source[0x44D] = 0x80
    source[0x7E3] = 1
    source[0x216:0x219] = (152).to_bytes(3, "little")
    source[0x430] = 2
    source[0x437] = 0xC0
    source[0x227:0x22B] = bytes.fromhex("7D 5C 02 A0")
    source[0x22B:0x22D] = (180).to_bytes(2, "little")
    source[0x22F:0x236] = bytes.fromhex("05 08 00 08 08 05 02")
    source[0x23C:0x241] = bytes.fromhex("0A 17 22 96 00")
    source_bytes = write_snes_checksums(bytes(source))

    ds_template = bytearray(MIN_FILE_SIZE)
    ds_template[4 : 4 + len(FILE_HEADER_MARKER_BYTES)] = FILE_HEADER_MARKER_BYTES
    for slot in range(3):
        start = 0x28 + slot * 0x2800 + 0xD38
        ds_template[start : start + 3] = bytes((0, 2, 0x80))
    ds_bytes = bytes(ds_template)
    for slot in range(3):
        ds_bytes = write_ds_slot_checksum(ds_bytes, slot)
    forward = SnesToDsDirection().execute_conversion(
        source_bytes=source_bytes,
        source_slot=0,
        target_bytes=ds_bytes,
        target_slot=2,
        profile=CHRONO_TRIGGER_DS_DEFAULT,
        policy=compatible_policy(),
    )
    assert forward.output_bytes is not None
    ds_adapter = DsSaveAdapter()
    assert ds_adapter.parse(forward.output_bytes).checksum_status.is_valid()

    # Keep valid target tech counts; other opaque bytes expose unrelated mutations.
    template = bytearray([0xA5]) * 0x2000
    for slot in range(3):
        base = slot * 0xA00
        template[base + 0x430 : base + 0x43E] = bytes(14)
        template[base + 0x580 : base + 0x583] = bytes((0, 2, 0x80))
    return_template = write_snes_checksums(bytes(template))
    reverse = DsToSnesDirection().execute_conversion(
        source_bytes=forward.output_bytes,
        source_slot=2,
        target_bytes=return_template,
        target_slot=return_slot,
        profile=get_write_target_profile(),
        policy=compatible_policy(),
    )
    assert reverse.output_bytes is not None
    assert reverse.plan.meta.target_slot == return_slot
    adapter = SnesSaveAdapter()
    returned = adapter.parse(reverse.output_bytes)
    assert returned.checksum_status.is_valid()
    original = adapter.extract_ir(adapter.parse(source_bytes), 0).canonical
    result = adapter.extract_ir(returned, return_slot).canonical
    assert result["names"] == original["names"]
    assert result["party"] == original["party"]
    assert result["resources"]["gold"] == original["resources"]["gold"] == 54321
    assert result["resources"]["save_count"] == original["resources"]["save_count"] == 37
    assert result["progress"]["timer"] == original["progress"]["timer"] == {"seconds": 11045}

    assert result["characters"] == original["characters"]
    assert result["characters"]["Crono"].get("base_max_hp") == 120
    assert result["characters"]["Crono"].get("max_hp") == 150
    assert result["inventory"]["native_items"] == []
    base = return_slot * 0xA00
    assert reverse.output_bytes[base + 0x430] == 2
    assert reverse.output_bytes[base + 0x437] == 0xC0
    assert reverse.output_bytes[base + 0x43E] == 0xE5
    assert reverse.output_bytes[base + 0x44D] == 0xA5
    assert reverse.output_bytes[base + 0x7E3] == 0x81

    allowed = set(range(0x1FF0 + return_slot * 2, 0x1FF2 + return_slot * 2))
    for start, length in ((0, 0x200), (0x580, 3), (0x59C, 1), (0x5B0, 48), (0x5E0, 3), (0x5E3, 7)):
        allowed.update(range(return_slot * 0xA00 + start, return_slot * 0xA00 + start + length))
    allowed.update(range(base + 0x430, base + 0x45C))
    allowed.add(base + 0x7E3)
    character_ranges = ((3, 22), (0x27, 10), (0x32, 15))
    for index in range(7):
        for start, length in character_ranges:
            base = return_slot * 0xA00 + 0x200 + index * 0x50 + start
            allowed.update(range(base, base + length))
    assert all(
        before == after
        for offset, (before, after) in enumerate(
            zip(return_template, reverse.output_bytes, strict=True)
        )
        if offset not in allowed
    )
    assert not reverse.plan.blocked_field_groups


def _inventory_fixture(counts: dict[int, int], *, ds_format: bool) -> bytes:
    if not ds_format:
        raw = bytearray(0x2000)
        for index, (item_id, count) in enumerate(counts.items()):
            raw[index] = item_id
            raw[0x100 + index] = count
        raw[250], raw[0x100 + 250] = 0xD6, 1
        return write_snes_checksums(bytes(raw))

    raw = bytearray(MIN_FILE_SIZE)
    raw[4 : 4 + len(FILE_HEADER_MARKER_BYTES)] = FILE_HEADER_MARKER_BYTES
    for category, offset, capacity in INVENTORY_LAYOUT:
        items = [
            (mapped.ds_id, count)
            for item_id, count in counts.items()
            if (mapped := snes_to_ds_item(item_id)) is not None and mapped.category == category
        ]
        assert len(items) <= capacity
        for index, (item_id, count) in enumerate(items):
            base = 0x28 + offset + index * 4
            raw[base : base + 3] = item_id.to_bytes(2, "little") + bytes((count,))
    key = 0x28 + 0xBB4 + 5 * 4
    raw[key : key + 4] = bytes.fromhex("07 50 01 A5")
    result = bytes(raw)
    for slot in range(3):
        result = write_ds_slot_checksum(result, slot)
    return result


def _decoded_inventory_counts(raw: bytes, *, ds_format: bool) -> dict[int, int]:
    if ds_format:
        adapter = DsSaveAdapter()
        parsed = adapter.parse(raw)
        assert parsed.checksum_status.is_valid()
        ir = adapter.extract_ir(parsed, 0)
    else:
        adapter_snes = SnesSaveAdapter()
        parsed_snes = adapter_snes.parse(raw)
        assert parsed_snes.checksum_status.is_valid()
        ir = adapter_snes.extract_ir(parsed_snes, 0)
    counts: dict[int, int] = {}
    for item in ir.canonical["inventory"]["native_items"]:
        assert isinstance(item, dict)
        entry = cast(dict[str, object], item)
        item_id, count = entry["ds_id" if ds_format else "snes_id"], entry["count"]
        assert isinstance(item_id, int) and isinstance(count, int)
        mapped = ds_to_snes_shared_item(item_id) if ds_format else snes_to_ds_item(item_id)
        assert mapped is not None
        if mapped.category == "key_item":
            continue
        common_id = mapped.ds_id if ds_format else item_id
        assert common_id not in counts
        assert 1 <= count <= 99
        counts[common_id] = count
    return counts


@pytest.mark.parametrize("start_ds", [False, True])
def test_source_exact_inventory_survives_repeated_bidirectional_transfer(start_ds: bool) -> None:
    """Every shared ordinary quantity survives four hops against higher-count templates."""
    counts = {
        item_id: item_id % 99 + 1
        for item_id in range(1, 256)
        if (mapped := snes_to_ds_item(item_id)) is not None and mapped.category != "key_item"
    }
    template_counts = dict.fromkeys(counts, 99)
    templates = {
        ds_format: _inventory_fixture(template_counts, ds_format=ds_format)
        for ds_format in (False, True)
    }
    current = _inventory_fixture(counts, ds_format=start_ds)
    current_ds = start_ds
    # Every output becomes the next source; repeated transfers must not regain
    # the larger quantities retained by the original templates.
    for _ in range(4):
        target_ds = not current_ds
        profile = replace(
            CHRONO_TRIGGER_DS_SOURCE_INVENTORY
            if target_ds
            else CHRONO_TRIGGER_SNES_SOURCE_INVENTORY,
            write_enabled_field_groups=frozenset({"inventory"}),
        )
        direction = SnesToDsDirection() if target_ds else DsToSnesDirection()
        template = templates[target_ds]
        result = direction.execute_conversion(
            source_bytes=current,
            source_slot=0,
            target_bytes=template,
            target_slot=0,
            profile=profile,
            policy=compatible_policy(),
        )
        assert result.output_bytes is not None
        assert not any(issue.severity == "error" for issue in result.plan.issues)
        current = result.output_bytes
        assert _decoded_inventory_counts(current, ds_format=target_ds) == counts
        if target_ds:
            assert current[0x28 + 0xBB4 : 0x28 + 0xC68] == template[0x28 + 0xBB4 : 0x28 + 0xC68]
        else:
            assert current[250] == template[250] == 0xD6
            assert current[0x100 + 250] == template[0x100 + 250] == 1
        current_ds = target_ds
