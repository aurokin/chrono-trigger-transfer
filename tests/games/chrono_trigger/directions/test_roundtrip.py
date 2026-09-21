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
        source[start:start + 6] = bytes((0xA0 + index, 0xFF, 0, 0, 0, 0))
    source[0x580:0x583] = bytes.fromhex("80 02 00")
    source[0x59C] = 37
    source[0x5E0:0x5E3] = (54321).to_bytes(3, "little")
    source[0x5E3:0x5EA] = bytes.fromhex("00 05 04 00 03 00 00")
    source_bytes = write_snes_checksums(bytes(source))

    ds_template = bytearray(MIN_FILE_SIZE)
    ds_template[4:4 + len(FILE_HEADER_MARKER_BYTES)] = FILE_HEADER_MARKER_BYTES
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

    # Distinct opaque bytes make accidental reverse character/inventory/story writes visible.
    return_template = write_snes_checksums(bytes([0xA5]) * 0x2000)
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

    allowed = set(range(0x1FF0 + return_slot * 2, 0x1FF2 + return_slot * 2))
    for start, length in ((0x580, 3), (0x59C, 1), (0x5B0, 48), (0x5E0, 3), (0x5E3, 7)):
        allowed.update(range(return_slot * 0xA00 + start, return_slot * 0xA00 + start + length))
    assert all(
        before == after
        for offset, (before, after) in enumerate(
            zip(return_template, reverse.output_bytes, strict=True)
        )
        if offset not in allowed
    )
    assert {group.group for group in reverse.plan.blocked_field_groups} == {
        "characters", "inventory",
    }
