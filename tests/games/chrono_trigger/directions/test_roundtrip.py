from __future__ import annotations

from dataclasses import replace
from typing import cast

import pytest

from games.chrono_trigger.synthetic import initialize_save
from saveconv.core.plans.conversion_plan import ConversionPlan
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_CAMPAIGN,
    CHRONO_TRIGGER_DS_DEFAULT,
    CHRONO_TRIGGER_SNES_CAMPAIGN,
    CHRONO_TRIGGER_SNES_DEFAULT,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters.ds import (
    FILE_HEADER_MARKER_BYTES,
    MIN_FILE_SIZE,
    DsSaveAdapter,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    SnesSaveAdapter,
    encode_snes_name,
    write_snes_checksums,
)
from saveconv.games.chrono_trigger.crosswalk import ds_to_snes_shared_item, snes_to_ds_item
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import SnesToDsDirection
from saveconv.games.chrono_trigger.inventory_layout import INVENTORY_LAYOUT
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr


@pytest.mark.parametrize("return_slot", [0, 1, 2])
def test_shared_fields_roundtrip_preserves_unowned_return_template_bytes(return_slot: int) -> None:
    source_bytes = _roundtrip_source()
    ds_bytes = _roundtrip_ds_template()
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
        template[base:base + 0x200] = bytes(0x200)
        template[base + 0x430 : base + 0x43E] = bytes(14)
        template[base + 0x580 : base + 0x583] = bytes((0, 2, 0x80))
        # Same magic grant as the source; the opaque high bit stays the template's.
        template[base + 0x7E3] = 0x81
    return_template = write_snes_checksums(bytes(template))
    reverse = DsToSnesDirection().execute_conversion(
        source_bytes=forward.output_bytes,
        source_slot=2,
        target_bytes=return_template,
        target_slot=return_slot,
        profile=get_write_target_profile("chrono_trigger.snes.default"),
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
    _assert_roundtrip_tech_bytes(reverse.output_bytes, return_slot)

    _assert_roundtrip_preserves_unowned_bytes(return_template, reverse.output_bytes, return_slot)
    assert not reverse.plan.blocked_field_groups


def _assert_roundtrip_tech_bytes(output: bytes, return_slot: int) -> None:
    base = return_slot * 0xA00
    assert output[base + 0x430] == 2
    assert output[base + 0x437] == 0xC0
    assert output[base + 0x43E] == 0xE5
    assert output[base + 0x44D] == 0xA5
    assert output[base + 0x7E3] == 0x81


def _roundtrip_source() -> bytes:
    source = bytearray(0x2000)
    initialize_save(source, "snes-raw")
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
    return write_snes_checksums(bytes(source))


def _roundtrip_ds_template() -> bytes:
    ds_template = bytearray(MIN_FILE_SIZE)
    initialize_save(ds_template, "ds-raw")
    ds_template[4 : 4 + len(FILE_HEADER_MARKER_BYTES)] = FILE_HEADER_MARKER_BYTES
    for slot in range(3):
        start = 0x28 + slot * 0x2800 + 0xD38
        ds_template[start : start + 3] = bytes((0, 2, 0x80))
        # Same magic access as the source (SNES 0x7E3), so the tech unit transfers.
        ds_template[0x28 + slot * 0x2800 + 0x408] = 1
    ds_bytes = bytes(ds_template)
    for slot in range(3):
        ds_bytes = write_ds_slot_checksum(ds_bytes, slot)
    return ds_bytes


def _assert_roundtrip_preserves_unowned_bytes(
    template: bytes, output: bytes, return_slot: int
) -> None:
    base = return_slot * 0xA00
    allowed = set(range(0x1FF0 + return_slot * 2, 0x1FF2 + return_slot * 2))
    for start, length in (
        (0, 0x200), (0x580, 3), (0x590, 2), (0x59C, 1), (0x5B0, 48), (0x5E0, 3), (0x5E3, 7),
    ):
        allowed.update(range(return_slot * 0xA00 + start, return_slot * 0xA00 + start + length))
    allowed.update(range(base + 0x430, base + 0x45C))
    allowed.add(base + 0x7E3)
    character_ranges = ((2, 1), (3, 22), (0x27, 10), (0x32, 15))
    for index in range(7):
        for start, length in character_ranges:
            base = return_slot * 0xA00 + 0x200 + index * 0x50 + start
            allowed.update(range(base, base + length))
    assert all(
        before == after
        for offset, (before, after) in enumerate(zip(template, output, strict=True))
        if offset not in allowed
    )


def _inventory_fixture(counts: dict[int, int], *, ds_format: bool) -> bytes:
    if not ds_format:
        raw = bytearray(0x2000)
        initialize_save(raw, "snes-raw")
        for index, (item_id, count) in enumerate(counts.items()):
            raw[index] = item_id
            raw[0x100 + index] = count
        raw[250], raw[0x100 + 250] = 0xD6, 1
        return write_snes_checksums(bytes(raw))

    raw = bytearray(MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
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
@pytest.mark.parametrize("keep_story", [False, True], ids=["campaign", "keep-story"])
def test_source_exact_inventory_survives_repeated_bidirectional_transfer(
    start_ds: bool, keep_story: bool
) -> None:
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
            (CHRONO_TRIGGER_DS_DEFAULT if target_ds else CHRONO_TRIGGER_SNES_DEFAULT)
            if keep_story else (
                CHRONO_TRIGGER_DS_CAMPAIGN if target_ds else CHRONO_TRIGGER_SNES_CAMPAIGN
            ),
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


def _field_fixture(
    *,
    ds_format: bool,
    name: str = "Hero",
    gold: int = 31,
    save_count: int = 7,
    seconds: int = 3723,
    frames: int = 0,
) -> bytes:
    raw = bytearray(_inventory_fixture({}, ds_format=ds_format))
    if ds_format:
        encoded = name.encode("shift_jis")
        assert len(encoded) <= 10
        for index in range(8):
            start = 0x28 + 0xC98 + index * 16
            raw[start : start + 10] = encoded.ljust(10, b"\0")
        raw[0x28 + 0xD44 : 0x28 + 0xD48] = gold.to_bytes(4, "little")
        raw[0x28 + 0xD48 : 0x28 + 0xD4C] = save_count.to_bytes(4, "little")
        for offset in (0xD4C, 0x21E8):
            raw[0x28 + offset : 0x28 + offset + 4] = seconds.to_bytes(4, "little")
        return write_ds_slot_checksum(bytes(raw), 0)
    for index in range(8):
        raw[0x5B0 + index * 6 : 0x5B6 + index * 6] = encode_snes_name(name)
    raw[0x5E0:0x5E3] = gold.to_bytes(3, "little")
    raw[0x59C] = save_count
    hours, remaining = divmod(seconds, 3600)
    minutes, seconds = divmod(remaining, 60)
    raw[0x5E3:0x5EA] = bytes(
        (frames, seconds, minutes % 10, minutes // 10, hours % 10, hours // 10, 0)
    )
    return write_snes_checksums(bytes(raw))


def _decoded_fields(raw: bytes, *, ds_format: bool) -> ChronoTriggerIr:
    if ds_format:
        adapter = DsSaveAdapter()
        parsed = adapter.parse(raw)
        assert parsed.checksum_status.is_valid()
        return adapter.extract_ir(parsed, 0)
    adapter_snes = SnesSaveAdapter()
    parsed_snes = adapter_snes.parse(raw)
    assert parsed_snes.checksum_status.is_valid()
    return adapter_snes.extract_ir(parsed_snes, 0)


def _convert_fields(
    source: bytes,
    template: bytes,
    *,
    target_ds: bool,
    enabled: frozenset[str] = frozenset({"names", "resources", "progress"}),
) -> tuple[bytes, ConversionPlan]:
    profile = replace(
        CHRONO_TRIGGER_DS_DEFAULT if target_ds else CHRONO_TRIGGER_SNES_DEFAULT,
        write_enabled_field_groups=enabled,
    )
    direction = SnesToDsDirection() if target_ds else DsToSnesDirection()
    result = direction.execute_conversion(
        source_bytes=source,
        source_slot=0,
        target_bytes=template,
        target_slot=0,
        profile=profile,
        policy=compatible_policy(),
    )
    assert result.output_bytes is not None
    assert not any(issue.severity == "error" for issue in result.plan.issues)
    return result.output_bytes, result.plan


def test_forward_legacy_unterminated_snes_name_does_not_expose_sixth_glyph() -> None:
    source = bytearray(_field_fixture(ds_format=False))
    source[0x5B0:0x5B6] = bytes(range(0xA0, 0xA6))
    forward, plan = _convert_fields(
        write_snes_checksums(bytes(source)),
        _field_fixture(ds_format=True, name="Keep"),
        target_ds=True,
    )
    names = _decoded_fields(forward, ds_format=True).canonical["names"]
    assert names["characters"]["Crono"] == "ABCDE"
    assert names["characters"]["Lucca"] == "Hero"
    assert not plan.losses


@pytest.mark.parametrize("name", ["ABCDE", "A...BCD", "............", ""])
def test_snes_names_roundtrip_by_encoded_capacity_with_explicit_template_fallback(
    name: str,
) -> None:
    source = _field_fixture(ds_format=False, name=name)
    forward, forward_plan = _convert_fields(
        source,
        _field_fixture(ds_format=True, name="Keep"),
        target_ds=True,
    )
    expected = "Keep" if name == "............" else name
    forward_names = _decoded_fields(forward, ds_format=True).canonical["names"]
    if name == "":
        assert forward[0x28 + 0xC98 : 0x28 + 0xCA2] == b"     " + bytes(5)
    assert set(forward_names["characters"].values()) == {expected}
    assert forward_names["epoch"] == expected
    if expected != name:
        assert len(forward_plan.losses) == 8
        assert all(
            loss.source_value == name and loss.written_value == "Keep"
            for loss in forward_plan.losses
        )
        assert not any(write.planner == "names" for write in forward_plan.writes)
    else:
        assert not forward_plan.losses
    returned, _ = _convert_fields(
        forward,
        _field_fixture(ds_format=False, name="Other"),
        target_ds=False,
    )
    assert _decoded_fields(returned, ds_format=False).canonical["names"] == forward_names
    if name == "":
        assert returned[0x5B0:0x5B6] == b"\xff" * 5 + b"\x00"


@pytest.mark.parametrize(
    "name,expected,lossy",
    [
        ("ABCDE", "ABCDE", False),
        ("ABCDEF", "Keep", True),
        ("", "", False),
        ("\uff21\u3000\uff22\uff01", "A B!", False),
        ("ABCDEFG", "Keep", True),
        ("フロッグ", "Keep", True),
    ],
)
def test_ds_names_roundtrip_reports_loss_and_normalization_without_truncation(
    name: str,
    expected: str,
    lossy: bool,
) -> None:
    source = _field_fixture(ds_format=True, name=name)
    reverse, plan = _convert_fields(
        source,
        _field_fixture(ds_format=False, name="Keep"),
        target_ds=False,
    )
    names = _decoded_fields(reverse, ds_format=False).canonical["names"]
    assert set(names["characters"].values()) == {expected}
    assert names["epoch"] == expected
    name_losses = [loss for loss in plan.losses if loss.field.startswith("canonical.names.")]
    if lossy:
        assert len(name_losses) == 8
        assert all(
            loss.source_value == name and loss.written_value == "Keep" for loss in name_losses
        )
    else:
        assert not name_losses
    if name == "\uff21\u3000\uff22\uff01":
        assert len(plan.assumptions) >= 8
        assert any(
            assumption.source_value == name and assumption.chosen_value == expected
            for assumption in plan.assumptions
        )
    returned, _ = _convert_fields(
        reverse,
        _field_fixture(ds_format=True, name="Other"),
        target_ds=True,
    )
    assert _decoded_fields(returned, ds_format=True).canonical["names"] == names


@pytest.mark.parametrize(
    "gold,save_count,seconds",
    [
        (0, 0, 0),
        (0xFFFFFF, 255, 359999),
        (0x1000000, 256, 360000),
        (0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF),
    ],
)
def test_ds_resource_and_timer_roundtrip_saturates_once_with_explicit_losses(
    gold: int,
    save_count: int,
    seconds: int,
) -> None:
    source = _field_fixture(ds_format=True, gold=gold, save_count=save_count, seconds=seconds)
    snes, plan = _convert_fields(source, _field_fixture(ds_format=False), target_ds=False)
    expected_gold, expected_count, expected_seconds = (
        min(gold, 0xFFFFFF),
        min(save_count, 255),
        min(seconds, 359999),
    )
    expected_losses = {
        field: (original, written)
        for field, original, written in (
            ("canonical.resources.gold", gold, expected_gold),
            ("canonical.resources.save_count", save_count, expected_count),
            ("canonical.progress.timer", seconds, expected_seconds),
        )
        if original != written
    }
    actual_losses = {loss.field: (loss.source_value, loss.written_value) for loss in plan.losses}
    for field, values in expected_losses.items():
        assert actual_losses[field] == values
    assert all(
        field not in actual_losses
        for field in (
            "canonical.resources.gold",
            "canonical.resources.save_count",
            "canonical.progress.timer",
        )
        if field not in expected_losses
    )
    returned, back = _convert_fields(snes, _field_fixture(ds_format=True), target_ds=True)
    # The DS count stops at 99; a SNES count above it clamps again, explicitly.
    returned_count = min(expected_count, 99)
    back_losses = {loss.field: (loss.source_value, loss.written_value) for loss in back.losses}
    if returned_count != expected_count:
        assert back_losses["canonical.resources.save_count"] == (expected_count, returned_count)
    for raw, ds_format, count in ((snes, False, expected_count), (returned, True, returned_count)):
        canonical = _decoded_fields(raw, ds_format=ds_format).canonical
        assert canonical["resources"]["gold"] == expected_gold
        assert canonical["resources"]["save_count"] == count
        assert canonical["progress"]["timer"] == {
            "seconds": min(expected_seconds, 359940) if ds_format else expected_seconds
        }
    assert int.from_bytes(returned[0x28 + 0xD4C : 0x28 + 0xD50], "little") == min(
        expected_seconds, 359940
    )
    assert returned[0x28 + 0xD4C : 0x28 + 0xD50] == returned[0x28 + 0x21E8 : 0x28 + 0x21EC]


@pytest.mark.parametrize("seconds,frames", [(0, 0), (59, 59), (3600, 1), (359999, 59)])
def test_snes_whole_seconds_and_resource_limits_survive_while_frames_are_explicitly_lost(
    seconds: int,
    frames: int,
) -> None:
    source = _field_fixture(
        ds_format=False, gold=0xFFFFFF, save_count=255, seconds=seconds, frames=frames
    )
    ds, forward = _convert_fields(source, _field_fixture(ds_format=True), target_ds=True)
    returned, reverse = _convert_fields(ds, _field_fixture(ds_format=False), target_ds=False)
    result = _decoded_fields(returned, ds_format=False).canonical
    assert result["resources"]["gold"] == 0xFFFFFF
    # The DS count stops at 99: the forward clamp is an explicit, sidecar-captured loss.
    assert result["resources"]["save_count"] == 99
    clamp = next(loss for loss in forward.losses if loss.field == "canonical.resources.save_count")
    assert (clamp.source_value, clamp.written_value) == (255, 99)
    assert any(c.field == "canonical.resources.save_count" for c in forward.sidecar_captures)
    assert result["progress"]["timer"] == {"seconds": min(seconds, 359940)}
    assert returned[0x5E3] == returned[0x5E9] == 0
    if seconds <= 359940:
        assert returned[0x5E4:0x5E9] == source[0x5E4:0x5E9]
    assert any("sub-second" in assumption.reason for assumption in forward.assumptions)
    assert any("frame counter" in assumption.reason for assumption in reverse.assumptions)


@pytest.mark.parametrize("target_ds", [False, True])
@pytest.mark.parametrize(
    "disabled", ["names", "resources", "progress", "characters", "inventory", "party"]
)
def test_disabled_field_group_preserves_template_bytes_while_other_groups_transfer(
    target_ds: bool,
    disabled: str,
) -> None:
    source = _disabled_group_fixture(ds_format=not target_ds, source=True)
    template = _disabled_group_fixture(ds_format=target_ds, source=False)
    output, plan = _convert_fields(
        source,
        template,
        target_ds=target_ds,
        enabled=frozenset({"names", "resources", "progress", "characters", "inventory", "party"})
        - {disabled},
    )
    before = _decoded_fields(template, ds_format=target_ds).canonical
    after = _decoded_fields(output, ds_format=target_ds).canonical
    assert after[disabled] == before[disabled]
    assert not any(write.planner == disabled for write in plan.writes)
    if disabled != "names":
        assert after["names"]["characters"]["Crono"] == "Hero"
    if disabled != "resources":
        assert after["resources"]["gold"] == 111
    if disabled != "progress":
        assert after["progress"]["timer"] == {"seconds": 333}
    if disabled != "party":
        assert after["party"]["active"] == ["Crono", "Lucca"]
    if disabled != "characters":
        assert after["characters"]["Crono"].get("current_hp") == 100
    if disabled != "inventory":
        assert _decoded_inventory_counts(output, ds_format=target_ds) == {1: 9}
    allowed = set(range(0x28, 0x2C)) if target_ds else set(range(0x1FF0, 0x1FF2))
    base = 0x28 if target_ds else 0
    for write in plan.writes:
        allowed.update(range(base + write.offset, base + write.offset + write.length))
    assert all(
        before == after
        for index, (before, after) in enumerate(zip(template, output, strict=True))
        if index not in allowed
    )


def _disabled_group_fixture(*, ds_format: bool, source: bool) -> bytes:
    raw = bytearray(
        _field_fixture(
            ds_format=ds_format,
            name="Hero" if source else "Other",
            gold=111 if source else 444,
            save_count=22 if source else 55,
            seconds=333 if source else 666,
        )
    )
    party = bytes((0, 2, 128)) if source else bytes((2, 0, 128))
    count, hp = (9, 100) if source else (2, 50)
    if ds_format:
        raw[0x28 + 0x6FC : 0x28 + 0x700] = bytes((1, 0, count, 0))
        raw[0x28 + 0xD38 : 0x28 + 0xD3B] = party
        raw[0x28 + 0x464 : 0x28 + 0x468] = (120).to_bytes(2, "little") + hp.to_bytes(2, "little")
        raw[0x28 + 0x475] = 5
        return write_ds_slot_checksum(bytes(raw), 0)
    raw[0], raw[0x100] = 1, count
    raw[0x580:0x583] = party
    raw[0x203:0x207] = hp.to_bytes(2, "little") + (120).to_bytes(2, "little")
    raw[0x212] = 5
    return write_snes_checksums(bytes(raw))
