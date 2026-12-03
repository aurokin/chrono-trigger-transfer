from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import cast

import pytest

from saveconv.games.chrono_trigger import runtime_validation as validation
from saveconv.games.chrono_trigger.adapters import ds, snes
from symlink_helpers import symlink_or_skip


def _artifact(path: Path, payload: bytes) -> dict[str, object]:
    path.write_bytes(payload)
    return {"path": str(path), "sha256": hashlib.sha256(payload).hexdigest()}


def _manifest(tmp_path: Path, format_id: str = "ds-raw") -> dict[str, object]:
    if format_id == "ds-raw":
        raw = bytearray(ds.MIN_FILE_SIZE)
        marker_end = ds.FILE_HEADER_MARKER_OFFSET + len(ds.FILE_HEADER_MARKER_BYTES)
        raw[ds.FILE_HEADER_MARKER_OFFSET:marker_end] = ds.FILE_HEADER_MARKER_BYTES
        raw[ds.ds_abs(1, 0x200) : ds.ds_abs(1, 0x204)] = b"\x11\x22\x33\x44"
        raw[ds.ds_abs(0, ds.CHECKSUM_OFFSET)] = 1
        payload = ds.write_ds_slot_checksum(bytes(raw), 1)
    else:
        raw = bytearray(snes.FILE_SIZE)
        raw[snes.SLOT_SIZE + 0x200 : snes.SLOT_SIZE + 0x204] = b"\x11\x22\x33\x44"
        payload = snes.write_snes_slot_checksum(bytes(raw), 1)
    save = _artifact(tmp_path / f"{format_id}.save", payload)
    save["slot"] = 2
    return {
        "version": 1,
        "cases": [
            {
                "id": format_id,
                "format": format_id,
                "save": save,
                "regions": [
                    {
                        "name": "sample",
                        "slot_offset": 0x200,
                        "ram_address": 0x72914,
                        "artifact": _artifact(tmp_path / f"{format_id}.bin", b"\x11\x22\x33\x44"),
                        "length": 4,
                        "expected_differences": [],
                    }
                ],
                "evidence": {"provenance": "synthetic byte comparison, no runtime claim"},
            }
        ],
    }


def _case(document: dict[str, object]) -> dict[str, object]:
    return cast(list[dict[str, object]], document["cases"])[0]


def _region(document: dict[str, object]) -> dict[str, object]:
    return cast(list[dict[str, object]], _case(document)["regions"])[0]


def _write(tmp_path: Path, document: object) -> Path:
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


@pytest.mark.parametrize("format_id", ["ds-raw", "snes-raw"])
def test_full_region_comparison_and_only_selected_checksum(tmp_path: Path, format_id: str) -> None:
    document = _manifest(tmp_path, format_id)
    if format_id == "ds-raw":
        parsed = ds.DsSaveAdapter().parse((tmp_path / "ds-raw.save").read_bytes())
        assert not parsed.checksum_status.is_valid()
        assert parsed.checksum_status.actual[1] == parsed.checksum_status.expected[1]
    manifest = _write(tmp_path, document)
    output = tmp_path / "reports" / "result.json"
    assert validation.main([str(manifest), "--output", str(output)]) == 0
    report = cast(dict[str, object], json.loads(output.read_text(encoding="utf-8")))
    assert report["passed"] is True
    result = cast(list[dict[str, object]], report["cases"])[0]
    assert result["selected_checksum_valid"] is True
    assert result["evidence"] == _case(document)["evidence"]
    region = cast(list[dict[str, object]], result["regions"])[0]
    assert region["status"] == "exact"
    assert region["actual_differences"] == []


@pytest.mark.parametrize("mode", ["observed", "unexpected", "stale", "wrong_value"])
def test_difference_sets_must_match_exactly(tmp_path: Path, mode: str) -> None:
    document = _manifest(tmp_path)
    region = _region(document)
    if mode != "stale":
        region["artifact"] = _artifact(tmp_path / "changed.bin", b"\x12\x22\x34\x44")
    if mode != "unexpected":
        region["expected_differences"] = [
            {"offset": 2, "saved": 0x33, "runtime": 0x34},
            {"offset": 0, "saved": 0x11, "runtime": 0x13 if mode == "wrong_value" else 0x12},
        ]
    output = tmp_path / "result.json"
    assert validation.main([str(_write(tmp_path, document)), "--output", str(output)]) == (
        0 if mode == "observed" else 1
    )
    result = validation.run_case(validation.load_cases(tmp_path / "cases.json")[0])
    checked = cast(list[dict[str, object]], result["regions"])[0]
    assert checked["status"] == (
        "observed_differences" if mode == "observed" else "unexpected_differences"
    )
    assert checked["passed"] is (mode == "observed")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("version", True),
        ("cases", []),
        ("cases", {}),
        ("id", "  "),
        ("id", 1),
        ("format", "dsv"),
        ("slot", True),
        ("slot", 0),
        ("slot", 4),
        ("sha256", "0" * 63),
        ("sha256", "g" * 64),
        ("regions", []),
        ("regions", [None]),
        ("length", False),
        ("length", 0),
        ("length", 0x2801),
        ("slot_offset", -1),
        ("slot_offset", 0x27FF),
        ("ram_address", -1),
        ("ram_address", 0xFFFFFFFF),
        ("expected_differences", None),
        ("expected_differences", [{"offset": 4, "saved": 1, "runtime": 2}]),
        ("expected_differences", [{"offset": True, "saved": 1, "runtime": 2}]),
        ("expected_differences", [{"offset": 0, "saved": 256, "runtime": 2}]),
        ("expected_differences", [{"offset": 0, "saved": 1, "runtime": -1}]),
        ("expected_differences", [{"offset": 0, "saved": 1, "runtime": 1}]),
        ("evidence", []),
    ],
)
def test_malformed_manifest_never_overwrites_input(
    tmp_path: Path, field: str, value: object
) -> None:
    document = _manifest(tmp_path)
    if field in ("version", "cases"):
        target = document
    elif field in ("slot", "sha256"):
        target = cast(dict[str, object], _case(document)["save"])
    elif field in ("id", "format", "regions", "evidence"):
        target = _case(document)
    else:
        target = _region(document)
    target[field] = value
    manifest = _write(tmp_path, document)
    save = tmp_path / "ds-raw.save"
    original = save.read_bytes()
    assert validation.main([str(manifest), "--output", str(save)]) == 1
    assert save.read_bytes() == original
    assert validation.main([str(manifest), "--output", str(tmp_path / "not-written.json")]) == 1
    assert not (tmp_path / "not-written.json").exists()


@pytest.mark.parametrize("duplicate", ["case", "region", "difference"])
def test_duplicate_declarations_rejected(tmp_path: Path, duplicate: str) -> None:
    document = _manifest(tmp_path)
    if duplicate == "case":
        document["cases"] = [_case(document)] * 2
    elif duplicate == "region":
        _case(document)["regions"] = [_region(document)] * 2
    else:
        _region(document)["expected_differences"] = [{"offset": 0, "saved": 1, "runtime": 2}] * 2
    with pytest.raises(ValueError, match="duplicate"):
        validation.load_cases(_write(tmp_path, document))


@pytest.mark.parametrize(
    "failure", ["save_hash", "capture_hash", "short", "missing", "parse", "checksum"]
)
def test_payload_failures_produce_failed_reports(tmp_path: Path, failure: str) -> None:
    document = _manifest(tmp_path)
    save = cast(dict[str, object], _case(document)["save"])
    region = _region(document)
    artifact = cast(dict[str, object], region["artifact"])
    if failure == "save_hash":
        save["sha256"] = "0" * 64
    elif failure == "capture_hash":
        artifact["sha256"] = "0" * 64
    elif failure == "short":
        region["artifact"] = _artifact(tmp_path / "short.bin", b"\x11\x22\x33")
    elif failure == "missing":
        Path(cast(str, artifact["path"])).unlink()
    else:
        path = Path(cast(str, save["path"]))
        payload = bytearray(path.read_bytes())
        payload[ds.ds_abs(1, 0x300)] ^= 1
        if failure == "parse":
            payload = payload[:12]
        save.update(_artifact(path, bytes(payload)))
    result = validation.run_case(validation.load_cases(_write(tmp_path, document))[0])
    assert result["passed"] is False
    if failure == "checksum":
        assert result["selected_checksum_valid"] is False
    elif failure in ("capture_hash", "short", "missing"):
        checked = cast(list[dict[str, object]], result["regions"])[0]
        assert checked["passed"] is False
        assert checked["error"]
    else:
        assert result["error"]


@pytest.mark.parametrize("target", ["manifest", "save", "capture"])
@pytest.mark.parametrize("alias", ["direct", "symlink", "hardlink"])
def test_output_cannot_overwrite_any_input(tmp_path: Path, target: str, alias: str) -> None:
    manifest = _write(tmp_path, _manifest(tmp_path))
    protected = {
        "manifest": manifest,
        "save": tmp_path / "ds-raw.save",
        "capture": tmp_path / "ds-raw.bin",
    }[target]
    output = protected
    if alias != "direct":
        output = tmp_path / "alias"
        if alias == "symlink":
            symlink_or_skip(output, protected)
        else:
            output.hardlink_to(protected)
    original = protected.read_bytes()
    assert validation.main([str(manifest), "--output", str(output)]) == 1
    assert protected.read_bytes() == original


def test_manifest_read_and_report_write_errors(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "output"
    assert validation.main([str(tmp_path / "missing.json"), "--output", str(output)]) == 1
    assert not output.exists()
    manifest = _write(tmp_path, _manifest(tmp_path))
    output.mkdir()
    assert validation.main([str(manifest), "--output", str(output)]) == 1
    assert "cannot write validation report" in capsys.readouterr().out
