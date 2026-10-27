"""Public generated payload behavior plus optional private archive invariants."""

from __future__ import annotations

import json
import os
from dataclasses import replace
from pathlib import Path

import jsonschema
import pytest

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    DecisionRequest,
    PatchWrite,
    PlanIssue,
    PlanMeta,
    PreserveRegion,
)
from saveconv.games.chrono_trigger.adapters.steam import SteamPayloadAdapter
from saveconv.games.chrono_trigger.adapters.steam_container import SteamCipher
from saveconv.games.chrono_trigger.steam_layout import FORMAT_ID, OWNERSHIP, PROFILE_ID
from saveconv.games.chrono_trigger.writers.steam_payload_writer import SteamPayloadWriter

ROOT = Path(__file__).resolve().parents[4]
LOCAL = Path(os.environ.get("SAVECONV_LOCAL_DATA", ROOT / "local-data"))
ADAPTER = SteamPayloadAdapter()
WRITER = SteamPayloadWriter()


def generated_payload(epoch: str = "Epoch") -> bytes:
    """Synthetic slot with visible opaque sentinels, no game assets or executable."""
    names = ("Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus", epoch, "Crono", "Marle")
    strings = b"".join(bytes([len(name.encode())]) + name.encode() for name in names)
    roster = 0xAD6 + len(strings)
    data = bytearray(b"\xa5" * (7882 + roster - 0xB0F))
    data[0] = 3
    data[0x430:0x698] = bytes(7 * 0x58)
    for i in range(7):
        data[0x430 + i * 0x58] = i
    data[0x430 + 6 : 0x430 + 8] = (321).to_bytes(2, "little")
    data[0x430 + 21] = 12
    data[0x430 + 44 : 0x430 + 46] = (0x22).to_bytes(2, "little")
    data[0x430 + 62] = 28
    data[0x698:0xAA9] = bytes(0xAA9 - 0x698)
    data[0x698:0x69B] = b"\x22\x00\x03"
    data[0xAA9:0xAB0] = bytes([2] * 7)
    data[0xAB0:0xAB7] = bytes([0xC0] * 7)
    data[0xAD6:roster] = strings
    data[roster : roster + 9] = bytes((0, 2, 0x81, 0x83, 0x84, 0x85, 0x86, 0x80, 0x81))
    data[0x201] = 0x4C
    data[0x401:0x406] = b"\xf0\x01\x08\x09\x02"
    return bytes(data)


def plan(*writes: PatchWrite) -> ConversionPlan:
    return ConversionPlan(
        PlanMeta("chrono-trigger", FORMAT_ID, FORMAT_ID, PROFILE_ID, 0, 0),
        owned_field_groups=(OWNERSHIP,),
        writes=writes,
    )


def hp_write(value: int = 123) -> PatchWrite:
    return PatchWrite(
        "slot", "canonical.characters.Crono.current_hp", 0x436, 2, "u16le", "m38-research", value
    )


@pytest.mark.parametrize("epoch", ["Epoch", "時の翼あ", "", "Renamed"])
def test_ir_dynamic_layout_and_unknown_encodings(epoch: str) -> None:
    raw = generated_payload(epoch)
    payload = ADAPTER.parse(raw)
    ir = ADAPTER.extract_ir(payload, 20)
    jsonschema.validate(
        ir.to_dict(), json.loads((ROOT / "schemas/chrono-trigger-ir.schema.json").read_text())
    )
    assert ir.meta["checksum_valid"] is None
    assert ir.canonical["names"]["epoch"] == epoch
    assert ir.canonical["resources"]["gold"] == 0xA5A5A5
    assert ir.canonical["resources"]["save_count"] is None
    assert ir.canonical["progress"]["timer"] == {"seconds": 0xA5A5A5}
    story = ir.canonical["progress"]["story_state"]
    assert story is not None and story["counter"] == 0x4C
    native = ir.native["source"]["format_specific"]
    assert native["story_counter"] == 0x4C
    assert native["roster_offset"] == 0xB0F + len(epoch.encode()) - 5
    assert native["tech_counts_match_masks"] is True
    assert native["unknown_party_ids"] == []
    assert set(ir.confidence.values()) == {"unknown", "provisional", "confirmed"}
    assert len(ir.opaque["unknown_regions"]) > 1
    assert WRITER.apply_plan(raw, plan()) == raw


def test_player_state_candidates() -> None:
    ir = ADAPTER.extract_ir(ADAPTER.parse(generated_payload()))
    assert ir.canonical["characters"]["Crono"].get("current_hp") == 321
    assert ir.canonical["characters"]["Crono"].get("level") == 12
    assert ir.canonical["characters"]["Crono"].get("stats", {}).get("current_power") == 28
    assert ir.canonical["characters"]["Crono"].get("equipment", {}).get("weapon") == 0x22
    assert ir.canonical["party"]["active"] == ["Crono", "Lucca"]
    assert ir.canonical["progress"]["world"] == {"map_id": 0x1F0}
    assert ir.canonical["progress"]["position"] == {"x": 8, "y": 9}
    assert ir.canonical["inventory"]["mapping_ready"] is False
    assert ir.canonical["inventory"]["native_items"][0] == {
        "category": "weapon",
        "index": 0,
        "offset": 0x698,
        "item_id": 0x22,
        "quantity": 3,
    }


@pytest.mark.parametrize("epoch", ["Epoch", "Renamed"])
@pytest.mark.parametrize("event, opened", [(0, False), (8, False), (0x10, True), (0x1E, True)])
def test_organ_observation_distinguishes_passage_from_other_switches(
    epoch: str, event: int, opened: bool
) -> None:
    raw = bytearray(generated_payload(epoch))
    raw[0x300] = event
    ir = ADAPTER.extract_ir(ADAPTER.parse(bytes(raw)))
    story = ir.canonical["progress"]["story_state"]
    assert story is not None
    assert story["cathedral_organ_passage_open"] is opened
    path = "canonical.progress.story_state.cathedral_organ_passage_open"
    assert ir.confidence[path] == "confirmed"
    assert ir.confidence["canonical.progress.story_state"] == "provisional"
    assert ir.confidence["native.events"] == "provisional"


@pytest.mark.parametrize("remaining", [7940, 9200])
def test_native_next_exp_values_remain_stored_state(remaining: int) -> None:
    raw = bytearray(generated_payload())
    raw[0x655] = 37
    raw[0x674:0x676] = remaining.to_bytes(2, "little")
    payload = ADAPTER.parse(bytes(raw))
    ir = ADAPTER.extract_ir(payload)
    assert ir.canonical["characters"]["Magus"].get("next_level_exp") == remaining
    for name in ("Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus"):
        path = f"canonical.characters.{name}.next_level_exp"
        field = next(field for field in payload.fields if field.path == path)
        assert field.confidence == ir.confidence[path] == "confirmed"
        assert field.evidence == "data/steam_unknowns.json#magus"
        assert ir.confidence[f"canonical.characters.{name}.exp"] == "provisional"


@pytest.mark.parametrize("epoch", ["Epoch", "時の翼あ"])
@pytest.mark.parametrize("gold, seconds", [(0, 0), (65540, 65530), (0xFFFFFF, 0xFFFFFF)])
def test_resource_writes_preserve_independent_upper_bytes(
    epoch: str, gold: int, seconds: int
) -> None:
    raw = bytearray(generated_payload(epoch))
    roster = ADAPTER.parse(bytes(raw)).roster_offset
    raw[roster + 14] = 1
    raw[roster + 18] = 2
    writes = (
        PatchWrite(
            "slot", "canonical.resources.gold", roster + 11, 3, "u24le", "native control", gold
        ),
        PatchWrite(
            "slot",
            "canonical.progress.timer.seconds",
            roster + 15,
            3,
            "u24le",
            "native control",
            seconds,
        ),
    )
    out = WRITER.apply_plan(bytes(raw), plan(*writes))
    expected = bytearray(raw)
    expected[roster + 11 : roster + 14] = gold.to_bytes(3, "little")
    expected[roster + 15 : roster + 18] = seconds.to_bytes(3, "little")
    assert out == expected
    ir = ADAPTER.extract_ir(ADAPTER.parse(out))
    assert ir.canonical["resources"]["gold"] == gold
    assert ir.canonical["progress"]["timer"] == {"seconds": seconds}
    assert ir.native["source"]["format_specific"]["clear_save_generation_count"] == 1
    assert ir.native["source"]["format_specific"]["ending_completion_count"] == 2
    assert ir.confidence["canonical.resources.gold"] == "confirmed"
    assert ir.confidence["canonical.progress.timer"] == "confirmed"
    for invalid in (
        replace(writes[0], length=4, encoding="u32le"),
        replace(writes[0], value_preview=0x1000000),
    ):
        with pytest.raises(ValueError):
            WRITER.apply_plan(bytes(raw), plan(invalid))


@pytest.mark.parametrize(
    "raw, message",
    [
        (b"", "envelope"),
        (bytes(8000), "envelope"),
        (generated_payload()[: 0xAD6 + 10], "name length"),
        (generated_payload()[:0xAD6] + b"\xff" + bytes(140), "name length"),
        (generated_payload()[:0xAD6] + b"\x01A" + bytes(8), "Truncated"),
        (generated_payload() + b"\x00", "dynamic name layout"),
        (generated_payload()[:0x430] + b"\x07" + generated_payload()[0x431:], "identity"),
    ],
    ids=[
        "empty",
        "wrong-prefix",
        "short-name",
        "truncated-u8-length",
        "missing-length",
        "trailing-byte",
        "wrong-character-id",
    ],
)
def test_reject_unsupported_payloads(raw: bytes, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        ADAPTER.parse(raw)


def test_invalid_utf8_and_slot_index() -> None:
    raw = bytearray(generated_payload())
    raw[0xAD7] = 0xFF
    with pytest.raises(UnicodeDecodeError):
        ADAPTER.parse(bytes(raw))
    for index in (-1, 21):
        with pytest.raises(ValueError, match="slot index"):
            ADAPTER.extract_ir(ADAPTER.parse(generated_payload()), index)
    raw = bytearray(generated_payload())
    raw[0xB0F] = 0xFF
    assert ADAPTER.extract_ir(ADAPTER.parse(bytes(raw))).native["source"]["format_specific"][
        "unknown_party_ids"
    ] == [255]


def test_bounded_edits_preserve_every_other_byte_and_dynamic_names() -> None:
    raw = generated_payload("時の翼あ")
    payload = ADAPTER.parse(raw)
    name_field = next(f for f in payload.fields if f.path == "canonical.names.characters.Crono")
    rename = PatchWrite(
        "slot",
        name_field.path,
        name_field.offset,
        name_field.length,
        "utf8",
        "m38-research",
        "Hello",
    )
    out = WRITER.apply_plan(raw, plan(hp_write(), rename))
    expected = bytearray(raw)
    expected[0x436:0x438] = (123).to_bytes(2, "little")
    expected[0xAD7:0xADC] = b"Hello"
    assert out == bytes(expected)
    ir = ADAPTER.extract_ir(ADAPTER.parse(out))
    assert ir.canonical["names"]["characters"]["Crono"] == "Hello"
    assert ir.native["source"]["format_specific"]["repeated_names"] == ["Crono", "Marle"]
    assert len(out) == len(raw)


@pytest.mark.parametrize(
    "write, message",
    [
        (replace(hp_write(), field="canonical.resources.save_count"), "ownership"),
        (
            replace(
                hp_write(), field="canonical.progress.story_state.cathedral_organ_passage_open"
            ),
            "ownership",
        ),
        (replace(hp_write(), space="file"), "ownership"),
        (replace(hp_write(), offset=0x437), "boundary"),
        (replace(hp_write(), length=1), "boundary"),
        (replace(hp_write(), encoding="u32le"), "boundary"),
        (replace(hp_write(), value_preview=True), "integer"),
        (replace(hp_write(), value_preview=-1), "integer"),
        (replace(hp_write(), value_preview=65536), "integer"),
        (PatchWrite("slot", "canonical.names.epoch", 0xAFF, 5, "utf8", "m38", 1), "text"),
        (PatchWrite("slot", "canonical.names.epoch", 0xAFF, 5, "utf8", "m38", "A\0BCD"), "NUL"),
        (
            PatchWrite("slot", "canonical.names.epoch", 0xAFF, 5, "utf8", "m38", "longer"),
            "byte length",
        ),
    ],
)
def test_refuse_unowned_or_malformed_edits(write: PatchWrite, message: str) -> None:
    # Preceding strings vary in other tests; locate Epoch from the parsed layout.
    if write.field == "canonical.names.epoch":
        field = next(f for f in ADAPTER.parse(generated_payload()).fields if f.path == write.field)
        write = replace(write, offset=field.offset)
    with pytest.raises(ValueError, match=message):
        WRITER.apply_plan(generated_payload(), plan(write))


def test_plan_scope_resolution_and_preservation_guards() -> None:
    base = plan(hp_write())
    invalid = [
        (replace(base, meta=replace(base.meta, game="other")), "target/profile"),
        (replace(base, meta=replace(base.meta, target_format="ds-raw")), "target/profile"),
        (replace(base, meta=replace(base.meta, target_profile="supported")), "target/profile"),
        (replace(base, meta=replace(base.meta, target_slot=None)), "target slot"),
        (replace(base, meta=replace(base.meta, target_slot=21)), "target slot"),
        (replace(base, decision_requests=(DecisionRequest("x", "x", "x", ()),)), "unresolved"),
        (replace(base, issues=(PlanIssue("x", "blocked", "error", "stop"),)), "unresolved"),
        (replace(base, owned_field_groups=()), "ownership"),
        (replace(base, writes=(hp_write(), hp_write())), "Overlapping"),
        (replace(base, preserve_regions=(PreserveRegion("slot", 0x436, 0x438),)), "preserve"),
    ]
    for invalid_plan, message in invalid:
        with pytest.raises(ValueError, match=message):
            WRITER.apply_plan(generated_payload(), invalid_plan)
    assert WRITER.apply_plan(
        generated_payload(),
        replace(
            base, preserve_regions=(PreserveRegion("file", 0, 8000), PreserveRegion("slot", 0, 2))
        ),
    )


def test_private_archive_full_field_noop_and_container_roundtrip() -> None:
    executable = LOCAL / "roms/chrono-trigger/steam-pc/Chrono Trigger.exe"
    archive = LOCAL / "agent-ingest/claude-findings/saves/steam"
    if not executable.exists() or not archive.exists():
        pytest.skip("Private Steam executable/archive unavailable")
    cipher = SteamCipher.from_executable(executable)
    paths = [p for p in sorted(archive.glob("*.bin")) if p.stem not in {"meta", "common"}]
    assert len(paths) == 44
    for path in paths:
        raw = path.read_bytes()
        container = cipher.decrypt(raw)
        payload = ADAPTER.parse(container.payload)
        ir = ADAPTER.extract_ir(payload)
        jsonschema.validate(
            ir.to_dict(), json.loads((ROOT / "schemas/chrono-trigger-ir.schema.json").read_text())
        )
        writes = tuple(
            PatchWrite(
                "slot",
                f.path,
                f.offset,
                f.length,
                f.encoding,
                "m38-research",
                payload.data[f.offset : f.offset + f.length].decode("utf8")
                if f.encoding == "utf8"
                else int.from_bytes(payload.data[f.offset : f.offset + f.length], "little"),
            )
            for f in payload.fields
        )
        assert WRITER.apply_plan(payload.data, plan()) == payload.data
        out = WRITER.apply_plan(payload.data, plan(*writes))
        assert out == payload.data
        assert cipher.encrypt(replace(container, payload=out)) == raw
