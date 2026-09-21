from __future__ import annotations

import pytest

from saveconv.core.policies.capability_profiles import CHRONO_TRIGGER_DS_DEFAULT
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters.ds import (
    FILE_HEADER_MARKER_BYTES,
    MIN_FILE_SIZE,
    DsSaveAdapter,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.adapters.snes import SnesSaveAdapter, write_snes_checksums
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import SnesToDsDirection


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
