from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from games.chrono_trigger.synthetic import initialize_save
from saveconv.core.plans.conversion_plan import SidecarCapture
from saveconv.core.policies.capability_profiles import CHRONO_TRIGGER_DS_DEFAULT
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.core.sidecars.document import (
    build_sidecar_document,
    parse_sidecar_document,
    sidecar_binding_problem,
)
from saveconv.games.chrono_trigger.adapters.ds import (
    EPOCH_NAME_OFFSET,
    FILE_HEADER_MARKER_BYTES,
    FILE_HEADER_MARKER_OFFSET,
    MIN_FILE_SIZE,
    MONEY_OFFSET,
    NAME_OFFSET,
    NAME_STRIDE,
    NAME_TEXT_LENGTH,
    PARTY_OFFSET,
    SAVE_COUNT_OFFSET,
    SLOT_BASE,
    SLOT_SIZE,
    TIMER_MIRROR_OFFSET,
    TIMER_OFFSET,
    DsSaveAdapter,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    FILE_SIZE,
    GOLD_OFFSET,
    NAME_AREA_OFFSET,
    NAME_ENTRY_SIZE,
    TIMER_MAX_SECONDS,
    SnesSaveAdapter,
    encode_snes_name,
    encode_timer_seconds,
    write_snes_checksums,
)
from saveconv.games.chrono_trigger.adapters.snes import PARTY_OFFSET as SNES_PARTY_OFFSET
from saveconv.games.chrono_trigger.adapters.snes import SLOT_SIZE as SNES_SLOT_SIZE
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import SnesToDsDirection
from saveconv.games.chrono_trigger.ds_names import encode_name
from saveconv.games.chrono_trigger.sidecar_lineage import lineage_markers

_NAMES = ("Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus")
FULL_WIDTH_FROG = "\uff26\uff52\uff4f\uff47"


def _ds_save(
    *,
    frog: str = FULL_WIDTH_FROG,
    gold: int = 20_000_000,
    save_count: int = 300,
    seconds: int = 400_000,
) -> bytes:
    raw = bytearray(MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    for slot in range(3):
        base = SLOT_BASE + slot * SLOT_SIZE
        for index, name in enumerate(_NAMES):
            text = encode_name(frog if name == "Frog" else name)
            start = base + NAME_OFFSET + index * NAME_STRIDE
            raw[start : start + NAME_TEXT_LENGTH] = text.ljust(NAME_TEXT_LENGTH, b"\x00")
        raw[base + EPOCH_NAME_OFFSET : base + EPOCH_NAME_OFFSET + 5] = b"Epoch"
        raw[base + PARTY_OFFSET : base + PARTY_OFFSET + 3] = bytes((0, 2, 0x80))
        raw[base + MONEY_OFFSET : base + MONEY_OFFSET + 4] = gold.to_bytes(4, "little")
        raw[base + SAVE_COUNT_OFFSET : base + SAVE_COUNT_OFFSET + 4] = save_count.to_bytes(
            4, "little"
        )
        for offset in (TIMER_OFFSET, TIMER_MIRROR_OFFSET):
            raw[base + offset : base + offset + 4] = seconds.to_bytes(4, "little")
    result = bytes(raw)
    for slot in range(3):
        result = write_ds_slot_checksum(result, slot)
    return result


def _snes_save(*, frog: str = "Toad", gold: int = 100) -> bytes:
    raw = bytearray(FILE_SIZE)
    initialize_save(raw, "snes-raw")
    for slot in range(3):
        base = slot * SNES_SLOT_SIZE
        for index, name in enumerate((*_NAMES, "Epoch")):
            start = base + NAME_AREA_OFFSET + index * NAME_ENTRY_SIZE
            raw[start : start + NAME_ENTRY_SIZE] = encode_snes_name(
                frog if name == "Frog" else name
            )
        raw[base + SNES_PARTY_OFFSET : base + SNES_PARTY_OFFSET + 3] = bytes((0, 2, 0x80))
        raw[base + GOLD_OFFSET : base + GOLD_OFFSET + 3] = gold.to_bytes(3, "little")
    return write_snes_checksums(bytes(raw))


def _export_to_snes(ds_source: bytes) -> tuple[bytes, tuple[SidecarCapture, ...]]:
    execution = DsToSnesDirection().execute_conversion(
        source_bytes=ds_source,
        source_slot=0,
        target_bytes=_snes_save(),
        target_slot=1,
        profile=get_write_target_profile("chrono_trigger.snes.default"),
        policy=compatible_policy(),
    )
    assert execution.output_bytes is not None
    # Serialize and parse, exactly as a sidecar file would travel.
    document = build_sidecar_document(
        execution.report.meta, execution.report.sidecar_captures, execution.export_lineage
    )
    parsed = parse_sidecar_document(json.loads(json.dumps(document.to_dict())))
    assert parsed.lineage["canonical.progress.timer"] == TIMER_MAX_SECONDS
    assert parsed.lineage["canonical.characters.Crono.exp"] == 0
    assert (
        sidecar_binding_problem(
            parsed,
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            source_slot=1,
            source_lineage=SnesToDsDirection().source_lineage(execution.output_bytes, 1),
        )
        is None
    )
    return execution.output_bytes, parsed.entries


def _return_to_ds(snes_bytes: bytes, entries: tuple[SidecarCapture, ...]):
    return SnesToDsDirection().execute_conversion(
        source_bytes=snes_bytes,
        source_slot=1,
        target_bytes=_ds_save(frog="Frog", gold=1, save_count=1, seconds=1),
        target_slot=2,
        profile=CHRONO_TRIGGER_DS_DEFAULT,
        policy=compatible_policy(),
        sidecar_entries=entries,
    )


def _ds_slot(output: bytes, slot: int) -> bytes:
    return output[SLOT_BASE + slot * SLOT_SIZE : SLOT_BASE + (slot + 1) * SLOT_SIZE]


def test_ds_snes_ds_restores_full_width_name_and_saturated_values() -> None:
    snes_bytes, entries = _export_to_snes(_ds_save())
    snes = SnesSaveAdapter()
    exported = snes.extract_ir(snes.parse(snes_bytes), 1).canonical
    assert exported["names"]["characters"]["Frog"] == "Frog"
    assert exported["resources"]["gold"] == 0xFFFFFF
    assert {entry.field for entry in entries} == {
        "canonical.names.characters.Frog",
        "canonical.resources.gold",
        "canonical.resources.save_count",
        "canonical.progress.timer",
        "canonical.ds_history.clear_count",
    }

    returned = _return_to_ds(snes_bytes, entries)

    assert returned.output_bytes is not None
    ds = DsSaveAdapter()
    result = ds.extract_ir(ds.parse(returned.output_bytes), 2).canonical
    assert result["names"]["characters"]["Frog"] == FULL_WIDTH_FROG
    assert result["resources"]["gold"] == 20_000_000
    assert result["resources"]["save_count"] == 300
    slot = _ds_slot(returned.output_bytes, 2)
    for offset in (TIMER_OFFSET, TIMER_MIRROR_OFFSET):
        assert int.from_bytes(slot[offset : offset + 4], "little") == 400_000
    assert {item.status for item in returned.report.sidecar_restorations} == {
        "restored", "not_written",
    }


def test_played_change_keeps_played_value_per_field() -> None:
    snes_bytes, entries = _export_to_snes(_ds_save())
    played = bytearray(snes_bytes)
    base = SNES_SLOT_SIZE
    played[base + GOLD_OFFSET : base + GOLD_OFFSET + 3] = (0xFFFFFF - 500).to_bytes(3, "little")
    frog = base + NAME_AREA_OFFSET + 4 * NAME_ENTRY_SIZE
    played[frog : frog + NAME_ENTRY_SIZE] = encode_snes_name("Kaeru")

    returned = _return_to_ds(write_snes_checksums(bytes(played)), entries)

    assert returned.output_bytes is not None
    ds = DsSaveAdapter()
    result = ds.extract_ir(ds.parse(returned.output_bytes), 2).canonical
    assert result["names"]["characters"]["Frog"] == "Kaeru"
    assert result["resources"]["gold"] == 0xFFFFFF - 500
    assert result["resources"]["save_count"] == 300
    statuses = {item.field: item for item in returned.report.sidecar_restorations}
    gold = statuses["canonical.resources.gold"]
    assert (gold.status, gold.returning_value) == ("played_value_kept", 0xFFFFFF - 500)
    assert statuses["canonical.names.characters.Frog"].status == "played_value_kept"
    assert statuses["canonical.progress.timer"].status == "restored"


def test_unrepresentable_ds_name_returns_after_template_name_round_trip() -> None:
    snes_bytes, entries = _export_to_snes(_ds_save(frog="\u30ab\u30a8\u30eb"))
    frog = next(entry for entry in entries if entry.field.endswith("Frog"))
    assert (frog.original_value, frog.exported_value) == ("\u30ab\u30a8\u30eb", "Toad")

    returned = _return_to_ds(snes_bytes, entries)

    assert returned.output_bytes is not None
    ds = DsSaveAdapter()
    result = ds.extract_ir(ds.parse(returned.output_bytes), 2).canonical
    assert result["names"]["characters"]["Frog"] == "\u30ab\u30a8\u30eb"


def test_snes_ds_snes_restores_name_the_ds_cannot_hold() -> None:
    ellipsis = "." * 12
    forward = SnesToDsDirection().execute_conversion(
        source_bytes=_snes_save(frog=ellipsis),
        source_slot=0,
        target_bytes=_ds_save(frog="Frog", gold=5, save_count=5, seconds=5),
        target_slot=0,
        profile=CHRONO_TRIGGER_DS_DEFAULT,
        policy=compatible_policy(),
    )
    assert forward.output_bytes is not None
    assert [
        (item.field, item.exported_value) for item in forward.report.sidecar_captures
    ] == [
        ("canonical.names.characters.Frog", "Frog"), ("canonical.inventory.snes_full_bag_order", "")
    ]

    reverse = DsToSnesDirection().execute_conversion(
        source_bytes=forward.output_bytes,
        source_slot=0,
        target_bytes=_snes_save(),
        target_slot=2,
        profile=get_write_target_profile("chrono_trigger.snes.default"),
        policy=compatible_policy(),
        sidecar_entries=forward.report.sidecar_captures,
    )

    assert reverse.output_bytes is not None
    frog = 2 * SNES_SLOT_SIZE + NAME_AREA_OFFSET + 4 * NAME_ENTRY_SIZE
    assert reverse.output_bytes[frog : frog + NAME_ENTRY_SIZE] == bytes.fromhex("F1F1F1F10000")


def test_timer_restoration_respects_snes_timer_capacity() -> None:
    # A return into SNES must not restore a value the SNES timer encoding cannot hold.
    entry = SidecarCapture("canonical.progress.timer", TIMER_MAX_SECONDS + 1, 1, "test")
    snes_source = _snes_save()
    ds_bytes = _ds_save(frog="Frog", gold=5, save_count=5, seconds=1)

    reverse = DsToSnesDirection().execute_conversion(
        source_bytes=ds_bytes,
        source_slot=0,
        target_bytes=snes_source,
        target_slot=0,
        profile=get_write_target_profile("chrono_trigger.snes.default"),
        policy=compatible_policy(),
        sidecar_entries=(entry,),
    )

    assert reverse.report.sidecar_restorations[0].status == "unrepresentable"
    snes = SnesSaveAdapter()
    assert reverse.output_bytes is not None
    timer = snes.extract_ir(snes.parse(reverse.output_bytes), 0).canonical["progress"]["timer"]
    assert timer == {"seconds": 1}


def test_restored_field_is_not_recaptured_with_a_contradictory_export() -> None:
    # The DS template's full-width Frog would normally be narrowed and captured on
    # the way back; restoring the original SNES name replaces that derivation.
    ellipsis = "." * 12
    forward = SnesToDsDirection().execute_conversion(
        source_bytes=_snes_save(frog=ellipsis),
        source_slot=0,
        target_bytes=_ds_save(frog=FULL_WIDTH_FROG, gold=5, save_count=5, seconds=5),
        target_slot=0,
        profile=CHRONO_TRIGGER_DS_DEFAULT,
        policy=compatible_policy(),
    )
    assert forward.output_bytes is not None
    assert [item.exported_value for item in forward.report.sidecar_captures] == [
        FULL_WIDTH_FROG, ""
    ]

    reverse = DsToSnesDirection().execute_conversion(
        source_bytes=forward.output_bytes,
        source_slot=0,
        target_bytes=_snes_save(),
        target_slot=0,
        profile=get_write_target_profile("chrono_trigger.snes.default"),
        policy=compatible_policy(),
        sidecar_entries=forward.report.sidecar_captures,
    )

    assert reverse.output_bytes is not None
    frog = NAME_AREA_OFFSET + 4 * NAME_ENTRY_SIZE
    assert reverse.output_bytes[frog : frog + NAME_ENTRY_SIZE] == bytes.fromhex("F1F1F1F10000")
    assert reverse.report.sidecar_restorations[0].status == "restored"
    assert [entry.field for entry in reverse.report.sidecar_captures] == [
        "canonical.ds_history.clear_count",
    ]
    assert not any(item.field.endswith("Frog") for item in reverse.report.assumptions)


def test_lineage_omits_markers_the_slot_does_not_decode() -> None:
    snes = SnesSaveAdapter()
    ir = snes.extract_ir(snes.parse(_snes_save()), 0)
    ir.canonical["progress"]["timer"] = None

    markers = lineage_markers(ir)

    assert "canonical.progress.timer" not in markers
    assert markers["canonical.characters.Magus.exp"] == 0


def test_ds_only_history_travels_in_the_sidecar_and_merges_back() -> None:
    bestiary = SLOT_BASE + 0x20FD
    ds_source = bytearray(_ds_save())
    ds_source[bestiary] = 0x80
    snes_bytes, entries = _export_to_snes(write_ds_slot_checksum(bytes(ds_source), 0))

    returned = _return_to_ds(snes_bytes, entries)

    assert returned.output_bytes is not None
    assert returned.output_bytes[bestiary + 2 * SLOT_SIZE] == 0x80
    restorations = {item.field: item.status for item in returned.report.sidecar_restorations}
    assert restorations["canonical.ds_history.bestiary"] == "restored"


def _schema(name: str) -> dict[str, object]:
    path = Path(__file__).resolve().parents[4] / f"schemas/{name}.schema.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_plans_reports_and_sidecars_match_their_schemas() -> None:
    schema = _schema("conversion-report")
    ds_source = bytearray(_ds_save())
    ds_source[SLOT_BASE + 0x20FD] = 0x80
    reverse = DsToSnesDirection().execute_conversion(
        source_bytes=write_ds_slot_checksum(bytes(ds_source), 0),
        source_slot=0,
        target_bytes=_snes_save(),
        target_slot=1,
        profile=get_write_target_profile("chrono_trigger.snes.default"),
        policy=compatible_policy(),
    )
    assert reverse.output_bytes is not None
    forward = _return_to_ds(reverse.output_bytes, reverse.report.sidecar_captures)

    for execution in (reverse, forward):
        jsonschema.validate(json.loads(json.dumps(execution.report.to_dict())), schema)
        plan = json.loads(json.dumps(execution.plan.to_dict()))
        jsonschema.validate(plan, _schema("conversion-plan"))
    assert reverse.plan.losses
    document = build_sidecar_document(
        reverse.report.meta, reverse.report.sidecar_captures, reverse.export_lineage
    )
    jsonschema.validate(json.loads(json.dumps(document.to_dict())), _schema("conversion-sidecar"))


def test_saturated_clock_does_not_move_arena_training_over_five_round_trips() -> None:
    source = bytearray(_ds_save())
    source[SLOT_BASE + 0x217C] = 5
    for offset, value in ((0x21E0, 399_977), (0x21E4, 400_577)):
        source[SLOT_BASE + offset:SLOT_BASE + offset + 4] = value.to_bytes(4, "little")
    current = write_ds_slot_checksum(bytes(source), 0)
    for _ in range(5):
        snes_bytes, entries = _export_to_snes(current)
        returned = _return_to_ds(snes_bytes, entries)
        assert returned.output_bytes is not None
        slot = _ds_slot(returned.output_bytes, 2)
        for offset, expected in ((TIMER_OFFSET, 400_000), (0x21E0, 399_977), (0x21E4, 400_577)):
            assert int.from_bytes(slot[offset:offset + 4], "little") == expected
        raw = bytearray(returned.output_bytes)
        raw[SLOT_BASE:SLOT_BASE + SLOT_SIZE] = slot
        current = write_ds_slot_checksum(bytes(raw), 0)


@pytest.mark.parametrize(
    "name", ["éàçŒœ", "\uff23\uff48\uff52\uff4f\uff4e\uff4f", "ABCDEF", "カエル", "魔王"]
)
def test_unrepresentable_names_preserve_snes_target_and_return_exactly(name: str) -> None:
    original = _ds_save(frog=name)
    snes_bytes, entries = _export_to_snes(original)
    snes = SnesSaveAdapter()
    names = snes.extract_ir(snes.parse(snes_bytes), 1).canonical["names"]
    assert names["characters"]["Frog"] == "Toad"
    captured = next(entry for entry in entries if entry.field == "canonical.names.characters.Frog")
    assert captured.original_value == name
    assert captured.exported_value == "Toad"
    returned = _return_to_ds(snes_bytes, entries)
    assert returned.output_bytes is not None
    start = NAME_OFFSET + 4 * NAME_STRIDE
    assert _ds_slot(returned.output_bytes, 2)[start:start + NAME_TEXT_LENGTH] == (
        _ds_slot(original, 0)[start:start + NAME_TEXT_LENGTH]
    )
    assert next(item for item in returned.report.sidecar_restorations
                if item.field == captured.field).status == "restored"


def test_snes_capped_clock_returns_with_restoration_after_native_ds_resave() -> None:
    source = bytearray(_snes_save())
    source[0x5E3:0x5EA] = encode_timer_seconds(359999)
    forward = SnesToDsDirection().execute_conversion(
        source_bytes=write_snes_checksums(bytes(source)), source_slot=0,
        target_bytes=_ds_save(seconds=5), target_slot=0,
        profile=CHRONO_TRIGGER_DS_DEFAULT, policy=compatible_policy(),
    )
    assert forward.output_bytes is not None
    assert int.from_bytes(_ds_slot(forward.output_bytes, 0)[TIMER_OFFSET:TIMER_OFFSET+4],
                          "little") == 359940
    reverse = DsToSnesDirection().execute_conversion(
        source_bytes=forward.output_bytes, source_slot=0, target_bytes=_snes_save(),
        target_slot=0, profile=get_write_target_profile("chrono_trigger.snes.default"),
        policy=compatible_policy(), sidecar_entries=forward.report.sidecar_captures,
    )
    assert reverse.output_bytes is not None
    adapter = SnesSaveAdapter()
    assert adapter.extract_ir(adapter.parse(reverse.output_bytes), 0).canonical[
        "progress"]["timer"] == {"seconds": 359999}
