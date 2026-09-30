from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from saveconv.cli import main
from saveconv.games.chrono_trigger.adapters.ds import (
    FILE_HEADER_MARKER_BYTES,
    FILE_HEADER_MARKER_OFFSET,
    MIN_FILE_SIZE,
    MONEY_OFFSET,
    NAME_OFFSET,
    NAME_STRIDE,
    PARTY_OFFSET,
    SLOT_BASE,
    SLOT_SIZE,
    DsSaveAdapter,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    FILE_SIZE,
    NAME_AREA_OFFSET,
    NAME_ENTRY_SIZE,
    encode_snes_name,
    write_snes_checksums,
)
from saveconv.games.chrono_trigger.adapters.snes import PARTY_OFFSET as SNES_PARTY_OFFSET
from saveconv.games.chrono_trigger.adapters.snes import SLOT_SIZE as SNES_SLOT_SIZE

_NAMES = ("Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus")
FULL_WIDTH_FROG = "\uff26\uff52\uff4f\uff47"


def _ds_save(path: Path, *, frog: str, gold: int) -> Path:
    raw = bytearray(MIN_FILE_SIZE)
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    for slot in range(3):
        base = SLOT_BASE + slot * SLOT_SIZE
        for index, name in enumerate((*_NAMES, "Epoch")):
            offset = NAME_OFFSET + index * NAME_STRIDE if name != "Epoch" else 0x0D08
            text = (frog if name == "Frog" else name).encode("shift_jis")
            raw[base + offset : base + offset + 10] = text.ljust(10, b"\x00")
        raw[base + PARTY_OFFSET : base + PARTY_OFFSET + 3] = bytes((0, 2, 0x80))
        raw[base + MONEY_OFFSET : base + MONEY_OFFSET + 4] = gold.to_bytes(4, "little")
    result = bytes(raw)
    for slot in range(3):
        result = write_ds_slot_checksum(result, slot)
    path.write_bytes(result)
    return path


def _snes_save(path: Path) -> Path:
    raw = bytearray(FILE_SIZE)
    for slot in range(3):
        base = slot * SNES_SLOT_SIZE
        for index, name in enumerate((*_NAMES, "Epoch")):
            start = base + NAME_AREA_OFFSET + index * NAME_ENTRY_SIZE
            raw[start : start + NAME_ENTRY_SIZE] = encode_snes_name(
                "Toad" if name == "Frog" else name
            )
        raw[base + SNES_PARTY_OFFSET : base + SNES_PARTY_OFFSET + 3] = bytes((0, 2, 0x80))
    path.write_bytes(write_snes_checksums(bytes(raw)))
    return path


def _export(tmp_path: Path, *extra: str) -> tuple[int, Path]:
    source = _ds_save(tmp_path / "source.sav", frog=FULL_WIDTH_FROG, gold=20_000_000)
    template = _snes_save(tmp_path / "template.srm")
    out = tmp_path / "played.srm"
    code = main(
        [
            "ds-to-snes",
            "--ds", str(source), "--ds-slot", "1",
            "--snes-template", str(template), "--snes-slot", "2",
            "--out", str(out),
            *extra,
        ]
    )
    return code, out


def _return(tmp_path: Path, snes: Path, snes_slot: str, *extra: str) -> tuple[int, Path, Path]:
    template = _ds_save(tmp_path / "ds-template.sav", frog="Frog", gold=1)
    out = tmp_path / "back.sav"
    report = tmp_path / "back.report.json"
    code = main(
        [
            "snes-to-ds",
            "--snes", str(snes), "--snes-slot", snes_slot,
            "--ds-template", str(template), "--ds-slot", "1",
            "--out", str(out), "--json-report", str(report),
            *extra,
        ]
    )
    return code, out, report


def _ds_canonical(path: Path) -> Any:
    adapter = DsSaveAdapter()
    return adapter.extract_ir(adapter.parse(path.read_bytes()), 0).canonical


def _sidecar_report(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))["sidecar"]


def test_round_trip_writes_discovers_and_restores_sidecar(tmp_path: Path) -> None:
    report_path = tmp_path / "export.report.json"
    code, played = _export(tmp_path, "--json-report", str(report_path))
    assert code == 0
    sidecar_path = tmp_path / "played.srm.saveconv.sidecar.json"
    sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert sidecar["export"]["target_slot"] == 1
    assert {entry["field"] for entry in sidecar["entries"]} == {
        "canonical.names.characters.Frog",
        "canonical.resources.gold",
    }
    export_report = json.loads(report_path.read_text(encoding="utf-8"))
    assert export_report["sidecar_written"] is True
    assert export_report["sidecar"]["output_path"] == str(sidecar_path)

    code, back, back_report = _return(tmp_path, played, "2")

    assert code == 0
    canonical = _ds_canonical(back)
    assert canonical["names"]["characters"]["Frog"] == FULL_WIDTH_FROG
    assert canonical["resources"]["gold"] == 20_000_000
    report = json.loads(back_report.read_text(encoding="utf-8"))
    assert report["sidecar"]["input"] == {
        "path": str(sidecar_path),
        "origin": "discovered",
        "status": "applied",
        "reason": None,
    }
    assert {item["status"] for item in report["sidecar"]["restorations"]} == {"restored"}
    assert report["sidecar_written"] is False
    assert not (tmp_path / "back.sav.saveconv.sidecar.json").exists()


def test_discovered_sidecar_for_another_slot_is_ignored_and_reported(tmp_path: Path) -> None:
    _, played = _export(tmp_path)

    code, back, report_path = _return(tmp_path, played, "1")

    assert code == 0
    assert _ds_canonical(back)["names"]["characters"]["Frog"] == "Toad"
    sidecar = _sidecar_report(report_path)
    assert sidecar["input"]["status"] == "ignored"
    assert "exported slot 2, not source slot 1" in sidecar["input"]["reason"]
    assert sidecar["restorations"] == []


def test_explicit_mismatched_sidecar_is_rejected(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, played = _export(tmp_path)
    explicit = tmp_path / "played.srm.saveconv.sidecar.json"

    code, back, _ = _return(tmp_path, played, "1", "--sidecar-in", str(explicit))

    assert code == 2
    assert "cannot be used" in capsys.readouterr().err
    assert not back.exists()


def test_required_mode_rejects_unreadable_discovered_sidecar(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    played = _snes_save(tmp_path / "played.srm")
    (tmp_path / "played.srm.saveconv.sidecar.json").write_text("{", encoding="utf-8")

    code, back, _ = _return(tmp_path, played, "2", "--sidecar", "required")

    assert code == 2
    assert "cannot be used" in capsys.readouterr().err
    assert not back.exists()


def test_off_mode_neither_writes_nor_accepts_sidecars(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    report_path = tmp_path / "export.report.json"
    code, played = _export(tmp_path, "--sidecar", "off", "--json-report", str(report_path))
    assert code == 0
    assert not (tmp_path / "played.srm.saveconv.sidecar.json").exists()
    assert json.loads(report_path.read_text(encoding="utf-8"))["sidecar_written"] is False

    code, _, _ = _return(tmp_path, played, "2", "--sidecar", "off", "--sidecar-in", "x.json")
    assert code == 2
    assert "cannot be combined with --sidecar off" in capsys.readouterr().err

    (tmp_path / "back.sav.saveconv.sidecar.json").write_text("{}", encoding="utf-8")
    code, _, _ = _return(tmp_path, played, "2", "--sidecar", "off")
    assert code == 2
    assert "would no longer describe --out" in capsys.readouterr().err


def test_lossless_rewrite_supersedes_a_stale_output_sidecar(tmp_path: Path) -> None:
    played = _snes_save(tmp_path / "played.srm")
    stale = tmp_path / "back.sav.saveconv.sidecar.json"
    stale.write_text("stale", encoding="utf-8")

    code, _, report_path = _return(tmp_path, played, "2")

    assert code == 0
    assert json.loads(stale.read_text(encoding="utf-8"))["entries"] == []
    assert _sidecar_report(report_path)["output_path"] == str(stale)


def test_dry_run_reports_captures_without_writing_a_sidecar(tmp_path: Path) -> None:
    report_path = tmp_path / "dry.report.json"
    code, _ = _export(tmp_path, "--dry-run", "--json-report", str(report_path))

    assert code == 0
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["sidecar_written"] is None
    assert len(report["sidecar"]["captures"]) == 2
    assert not (tmp_path / "played.srm.saveconv.sidecar.json").exists()


def test_report_may_not_alias_the_output_sidecar(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _ = _export(tmp_path, "--json-report", str(tmp_path / "played.srm.saveconv.sidecar.json"))

    assert code == 2
    assert "must not reuse the same path" in capsys.readouterr().err

