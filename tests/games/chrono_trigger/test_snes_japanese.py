"""Version-selected Japanese SFC names, safe fallback and exact sidecar returns."""

from __future__ import annotations

import json
import unicodedata
from pathlib import Path
from typing import Literal, cast

import pytest

from games.chrono_trigger.planners.story_saves import save
from saveconv import web
from saveconv.cli import main
from saveconv.cli_identity import selected_identity_warnings
from saveconv.core.errors import SaveconvError
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.core.sidecars.document import build_sidecar_document, parse_sidecar_document
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesToDsDirection,
    get_target_profile,
)
from saveconv.games.chrono_trigger.snes_japanese import SnesVersion

_DEFAULTS = (
    ("クロノ", "8edeba000000"),
    ("マール", "bce5da000000"),
    ("ルッカ", "dacc8a000000"),
    ("ロボ", "de4800000000"),
    ("カエル", "8aaeda000000"),
    ("エイラ", "aeacd6000000"),
    ("魔王", "fdfe00000000"),
    ("シルバード", "96da40e56600"),
)


def japanese_save(*, name: str = "がぱヴ゛゜", slot: int = 0) -> bytes:
    raw = bytearray(save("snes-raw", slot).raw)
    for index, (_, value) in enumerate(_DEFAULTS):
        start = slot * snes.SLOT_SIZE + snes.NAME_AREA_OFFSET + 6 * index
        raw[start : start + 6] = bytes.fromhex(value)
    start = slot * snes.SLOT_SIZE + snes.NAME_AREA_OFFSET
    raw[start : start + 6] = snes.encode_snes_name(name, version="japan")
    return snes.write_snes_checksums(bytes(raw))


def names(raw: bytes, version: SnesVersion = "japan", slot: int = 0) -> tuple[str, ...]:
    return snes.decode_slot_names(snes.extract_slots(raw)[slot].data, version=version)


@pytest.mark.parametrize(
    ("text", "raw"),
    (
        *_DEFAULTS,
        ("がぱヴ゛゜", "4b6a68e7f000"),
        ("あいうえお", "abada9afb100"),
        ("01234", "737475767700"),
        ("", "ffffffffff00"),
    ),
)
def test_rom_glyphs_and_five_glyph_fields(text: str, raw: str) -> None:
    assert snes.decode_snes_name(bytes.fromhex(raw), version="japan") == text
    assert snes.encode_snes_name(text, version="japan").hex() == raw


@pytest.mark.parametrize("text", ["あいうえおか", "Latin", "é", "が\x00", "あ..."])
def test_japanese_codec_refuses_unsupported_or_long_names(text: str) -> None:
    with pytest.raises(snes.SnesAdapterError):
        snes.encode_snes_name(text, version="japan")


def test_selected_codec_is_authoritative_and_unknown_bytes_stay_unknown() -> None:
    raw = japanese_save()
    adapter = snes.SnesSaveAdapter(version="japan")
    ir = adapter.extract_ir(adapter.parse(raw), 0)
    assert ir.confidence["canonical.names"] == "confirmed"
    assert not selected_identity_warnings(raw, "snes-raw", 0, "source", "japan")
    assert names(raw, "usa") != names(raw)
    changed = bytearray(raw)
    changed[snes.NAME_AREA_OFFSET] = 0x13  # USA name token is not a JP glyph.
    changed = snes.write_snes_checksums(bytes(changed))
    ir = adapter.extract_ir(adapter.parse(changed), 0)
    assert ir.confidence["canonical.names"] == "provisional"
    assert "<0x13>" in cast(str, ir.canonical["names"]["characters"]["Crono"])
    assert (
        "JAPAN name table"
        in selected_identity_warnings(changed, "snes-raw", 0, "source", "japan")[0]
    )


@pytest.mark.parametrize("ds_version", ["usa", "europe", "japan"])
def test_campaign_names_and_bound_return_to_a_different_japanese_template(ds_version: str) -> None:
    source = japanese_save()
    target = save("ds-raw", 0).raw
    forward = SnesToDsDirection(
        snes_version="japan", ds_version=cast(Literal["usa", "europe", "japan"], ds_version)
    ).execute_conversion(
        source_bytes=source,
        source_slot=0,
        target_bytes=target,
        target_slot=0,
        profile=get_target_profile(),
        policy=compatible_policy(),
    )
    assert forward.output_bytes is not None
    ds_ir = ds.DsSaveAdapter().extract_ir(ds.DsSaveAdapter().parse(forward.output_bytes), 0)
    if ds_version == "japan":
        assert ds_ir.canonical["names"]["characters"]["Crono"] == names(source)[0]
        assert not forward.report.losses
    else:
        assert ds_ir.canonical["names"] == save("ds-raw", 0).ir.canonical["names"]
        assert len([loss for loss in forward.report.losses if ".names." in loss.field]) == 8
    sidecar = parse_sidecar_document(
        build_sidecar_document(
            forward.report.meta,
            forward.report.sidecar_captures,
            forward.export_lineage,
            forward.export_story,
        ).to_dict()
    )
    template = japanese_save(name="あいうえお")
    backward = DsToSnesDirection(snes_version="japan").execute_conversion(
        source_bytes=forward.output_bytes,
        source_slot=0,
        target_bytes=template,
        target_slot=0,
        profile=get_write_target_profile(),
        policy=compatible_policy(),
        sidecar_entries=sidecar.entries,
        sidecar_story=sidecar.story,
    )
    assert backward.output_bytes is not None
    assert names(backward.output_bytes) == names(source)
    assert (
        backward.output_bytes[snes.SLOT_SIZE : snes.CHECKSUM_BASE]
        == (template[snes.SLOT_SIZE : snes.CHECKSUM_BASE])
    )
    assert snes.validate_snes_checksums(backward.output_bytes).is_valid()


def test_cli_and_browser_use_selected_slot_and_explicit_versions(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    raw, target = japanese_save(slot=2), save("ds-raw", 1).raw
    source, template, out = (tmp_path / name for name in ("jp.srm", "jp.sav", "out.sav"))
    source.write_bytes(raw)
    template.write_bytes(target)
    args = [
        "snes-to-ds",
        "--snes",
        str(source),
        "--snes-slot",
        "3",
        "--ds-template",
        str(template),
        "--ds-slot",
        "2",
        "--snes-version",
        "japan",
        "--ds-version",
        "japan",
    ]
    assert main([*args, "--out", str(out)]) == 0
    assert "Version check:" not in capsys.readouterr().err
    result = web.convert(
        {"bytes": raw, "filename": "jp.srm", "slot": 3, "version": "japan"},
        {"bytes": target, "filename": "jp.sav", "slot": 2, "version": "japan"},
    )
    assert result["ok"] is True, result
    assert bytes(cast(web.Artifact, result["outputArtifact"])["bytes"]) == out.read_bytes()
    inspected = web.inspect(raw, "jp.srm", snesVersion="japan")
    assert cast(list[dict[str, object]], inspected["slots"])[2]["party"] == [
        unicodedata.normalize("NFKC", text) for text in (names(raw, slot=2)[0], "ルッカ", "マール")
    ]
    returned = web.convert(
        {"bytes": out.read_bytes(), "filename": "jp.sav", "slot": 2},
        {"bytes": raw, "filename": "jp.srm", "slot": 3, "version": "japan"},
    )
    assert returned["ok"] is True, returned
    assert names(bytes(cast(web.Artifact, returned["outputArtifact"])["bytes"]), slot=2) == names(
        raw, slot=2
    )


@pytest.mark.parametrize(("source_version", "target_version"), [("wrong", "usa"), ("usa", "wrong")])
def test_browser_rejects_unknown_version(source_version: str, target_version: str) -> None:
    result = web.convert(
        {"bytes": save("snes-raw", 0).raw, "filename": "srm", "slot": 1, "version": source_version},
        {"bytes": save("ds-raw", 0).raw, "filename": "sav", "slot": 1, "version": target_version},
    )
    assert result["ok"] is False


def test_omitted_version_warns_without_claiming_detection(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source, template, report = (tmp_path / name for name in ("source", "template", "report"))
    source.write_bytes(save("snes-raw", 0).raw)
    template.write_bytes(save("ds-raw", 0).raw)
    assert (
        main(
            [
                "snes-to-ds",
                "--snes",
                str(source),
                "--snes-slot",
                "1",
                "--ds-template",
                str(template),
                "--ds-slot",
                "1",
                "--dry-run",
                "--json-report",
                str(report),
            ]
        )
        == 0
    )
    assert "defaults to USA" in capsys.readouterr().err
    payload = json.loads(report.read_text(encoding="utf-8"))["technical"]
    assert any("defaults to USA" in warning for warning in payload["warnings"])
    result = web.convert(
        {"bytes": source.read_bytes(), "filename": "source", "slot": 1},
        {"bytes": template.read_bytes(), "filename": "template", "slot": 1},
    )
    assert result["ok"] is True
    warnings = cast(list[dict[str, str]], cast(dict[str, object], result["summary"])["warnings"])
    assert any("Choose the SNES" in warning["text"] for warning in warnings)


def test_ds_origin_names_return_into_a_different_template_and_retained_bytes_stay_exact() -> None:
    original = bytearray(save("ds-raw", 0).raw)
    start = ds.ds_abs(0, ds.NAME_OFFSET)
    original[start : start + 16] = bytes.fromhex("48851f726f7300").ljust(16, b"\x00")  # Héros
    original = ds.write_ds_slot_checksum(bytes(original), 0)
    to_snes = DsToSnesDirection(snes_version="japan").execute_conversion(
        source_bytes=original,
        source_slot=0,
        target_bytes=japanese_save(),
        target_slot=0,
        profile=get_write_target_profile(),
        policy=compatible_policy(),
    )
    assert to_snes.output_bytes is not None
    sidecar = parse_sidecar_document(
        build_sidecar_document(
            to_snes.report.meta,
            to_snes.report.sidecar_captures,
            to_snes.export_lineage,
            to_snes.export_story,
        ).to_dict()
    )
    target = bytearray(save("ds-raw", 0).raw)
    # Native history after a terminator must stay byte-exact when a name is retained.
    target[start + 5 : start + 16] = bytes.fromhex("00abcdef00123456007890")
    target = ds.write_ds_slot_checksum(bytes(target), 0)
    direction = SnesToDsDirection(snes_version="japan")
    retained = direction.execute_conversion(
        source_bytes=to_snes.output_bytes,
        source_slot=0,
        target_bytes=target,
        target_slot=0,
        profile=get_target_profile(),
        policy=compatible_policy(),
    )
    assert retained.output_bytes is not None
    assert retained.output_bytes[start : start + 16] == target[start : start + 16]
    returned = direction.execute_conversion(
        source_bytes=to_snes.output_bytes,
        source_slot=0,
        target_bytes=target,
        target_slot=0,
        profile=get_target_profile(),
        policy=compatible_policy(),
        sidecar_entries=sidecar.entries,
    )
    assert returned.output_bytes is not None
    assert returned.output_bytes[start : start + 128] == original[start : start + 128]
    assert any(
        item.field == "canonical.names.characters.Crono" and item.status == "restored"
        for item in returned.report.sidecar_restorations
    )


def test_japanese_source_preserves_unknown_destination_names_without_encoding_them() -> None:
    target = bytearray(save("ds-raw", 0).raw)
    start = ds.ds_abs(0, ds.NAME_OFFSET)
    target[start : start + 16] = b"\x81\x00".ljust(16, b"\x00")
    target = ds.write_ds_slot_checksum(bytes(target), 0)
    execution = SnesToDsDirection(snes_version="japan").execute_conversion(
        source_bytes=japanese_save(),
        source_slot=0,
        target_bytes=target,
        target_slot=0,
        profile=get_target_profile("chrono_trigger.ds.default"),
        policy=compatible_policy(),
    )
    assert execution.output_bytes is not None
    assert execution.output_bytes[start : start + 128] == target[start : start + 128]


@pytest.mark.parametrize("text", ["", "12345"])
def test_shared_blank_and_digit_names_do_not_require_a_japanese_ds_destination(text: str) -> None:
    source = japanese_save(name=text)
    forward = SnesToDsDirection(snes_version="japan").execute_conversion(
        source_bytes=source,
        source_slot=0,
        target_bytes=save("ds-raw", 0).raw,
        target_slot=0,
        profile=get_target_profile(),
        policy=compatible_policy(),
    )
    assert forward.output_bytes is not None
    ir = ds.DsSaveAdapter().extract_ir(ds.DsSaveAdapter().parse(forward.output_bytes), 0)
    assert ir.canonical["names"]["characters"]["Crono"] == text
    assert all(loss.field != "canonical.names.characters.Crono" for loss in forward.report.losses)


def test_incomplete_ds_name_evidence_cannot_create_a_retained_name_write() -> None:
    from saveconv.games.chrono_trigger.planners.names import NamesPlanner

    raw = japanese_save()
    source = snes.SnesSaveAdapter(version="japan").extract_ir(snes.SnesSaveAdapter().parse(raw), 0)
    target = save("ds-raw", 0).ir
    target.canonical["names"]["characters"]["Crono"] = None
    target.confidence["canonical.names"] = "unknown"
    plan = NamesPlanner().build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=0,
        profile=get_target_profile(),
        policy=compatible_policy(),
    )
    assert not plan.writes
    assert not any(
        entry.field == "canonical.names.characters.Crono" for entry in plan.sidecar_captures
    )


def test_japanese_wave_glyph_uses_the_ds_jis_spelling() -> None:
    from saveconv.games.chrono_trigger.ds_names import encode_name

    text = snes.decode_snes_name(bytes.fromhex("fc0000000000"), version="japan")
    assert text == "\u301c"
    assert encode_name(text) == bytes.fromhex("8160")
    assert snes.encode_snes_name(text, version="japan") == bytes.fromhex("fc0000000000")


def test_unknown_japanese_target_name_refuses_before_writing() -> None:
    target = bytearray(japanese_save())
    target[snes.NAME_AREA_OFFSET] = 0x13
    target = snes.write_snes_checksums(bytes(target))
    direction = DsToSnesDirection(snes_version="japan")
    result = direction.execute_conversion(
        dry_run=True,
        source_bytes=save("ds-raw", 0).raw,
        source_slot=0,
        target_bytes=target,
        target_slot=0,
        profile=get_write_target_profile("chrono_trigger.snes.default"),
        policy=compatible_policy(),
    )
    assert result.output_bytes is None
    assert result.report.status == "error"
    assert "Check --snes-version usa or --snes-version japan" in result.report.issues[-1].message
    with pytest.raises(SaveconvError, match="destination names cannot be read"):
        direction.execute_conversion(
            source_bytes=save("ds-raw", 0).raw, source_slot=0,
            target_bytes=target, target_slot=0,
            profile=get_write_target_profile("chrono_trigger.snes.default"),
            policy=compatible_policy(),
        )
    assert not any(
        entry.field == "canonical.names.characters.Crono"
        for entry in result.report.sidecar_captures
    )
    assert selected_identity_warnings(target, "snes-raw", 0, "destination", "japan")
