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
    (*_DEFAULTS, (
        "がぱヴ゛゜", "4b6a68e7f000"),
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
    assert bytes(cast(web.Artifact, result["output"])["bytes"]) == out.read_bytes()
    inspected = web.inspect(raw, "jp.srm", snesVersion="japan")
    assert cast(list[dict[str, object]], inspected["slots"])[2]["party"] == [
        unicodedata.normalize("NFKC", text) for text in (names(raw, slot=2)[0], "ルッカ", "マール")
    ]
    returned = web.convert(
        {"bytes": out.read_bytes(), "filename": "jp.sav", "slot": 2},
        {"bytes": raw, "filename": "jp.srm", "slot": 3, "version": "japan"},
    )
    assert returned["ok"] is True, returned
    assert names(bytes(cast(web.Artifact, returned["output"])["bytes"]), slot=2) == names(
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
    payload = json.loads(report.read_text())
    assert any("defaults to USA" in warning for warning in payload["warnings"])
    result = web.convert(
        {"bytes": source.read_bytes(), "filename": "source", "slot": 1},
        {"bytes": template.read_bytes(), "filename": "template", "slot": 1},
    )
    assert result["ok"] is True
    warnings = cast(list[dict[str, str]], cast(dict[str, object], result["summary"])["warnings"])
    assert any("Choose the SNES" in warning["text"] for warning in warnings)
