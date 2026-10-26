"""Name-encoding clues warn without asserting region or changing output bytes."""

from __future__ import annotations

import json
import os
from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest

from games.chrono_trigger.planners.story_saves import Save, save, slot_base
from saveconv import web
from saveconv.cli import main
from saveconv.cli_identity import report_input_identity
from saveconv.core.plans.conversion_plan import ConversionPlan, PlanMeta
from saveconv.core.plans.report import build_conversion_report, with_input_warnings
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter
from saveconv.games.chrono_trigger.adapters.identity import (
    VALIDATED_VERSIONS,
    VERSION_WARNING_PREFIX,
)
from saveconv.games.chrono_trigger.corpus import load_corpus
from saveconv.games.chrono_trigger.story_state import StoryFormat


def _name(original: Save, text: str | bytes, *, epoch: bool = False) -> Save:
    raw = bytearray(original.raw)
    slot = original.ir.meta["source"]["slot"]
    assert slot is not None
    base = slot_base(original.fmt, slot)
    if original.fmt == "ds-raw":
        offset = ds.EPOCH_NAME_OFFSET if epoch else ds.NAME_OFFSET
        value = text.encode("shift_jis") if isinstance(text, str) else text
        width = ds.NAME_TEXT_LENGTH
    else:
        offset = snes.NAME_AREA_OFFSET + (7 * snes.NAME_ENTRY_SIZE if epoch else 0)
        assert isinstance(text, bytes)
        value, width = text, snes.NAME_ENTRY_SIZE
    raw[base + offset : base + offset + width] = value.ljust(width, b"\x00")
    return Save(bytes(raw), original.fmt, slot)


@pytest.mark.parametrize("text", ["クロノ", "まおう", "魔王", "ｸﾛﾉ"])
def test_japanese_names_are_validated(text: str) -> None:
    original = _name(save("ds-raw", 0), text)
    assert not any(w.startswith(VERSION_WARNING_PREFIX) for w in original.ir.meta["warnings"])
    assert original.ir.meta["source"]["region"] is None


@pytest.mark.parametrize("text", ["\uff23\uff52\uff4f\uff4e\uff4f", "Hero!", "\u3000", "éàç"])
def test_latin_names_and_spaces_are_not_a_region_marker(text: str) -> None:
    from saveconv.games.chrono_trigger.ds_names import encode_name

    original = _name(save("ds-raw", 0), encode_name(text))
    assert not any(w.startswith(VERSION_WARNING_PREFIX) for w in original.ir.meta["warnings"])


@pytest.mark.parametrize("fmt, text", [("snes-raw", b"\x80"), ("ds-raw", b"\x81")])
@pytest.mark.parametrize("epoch", [False, True])
def test_undecodable_names_explain_affected_field(
    fmt: StoryFormat, text: bytes, epoch: bool
) -> None:
    original = _name(save(fmt, 0), text, epoch=epoch)
    warnings = [w for w in original.ir.meta["warnings"] if w.startswith(VERSION_WARNING_PREFIX)]
    assert len(warnings) == 1
    assert ("Epoch" if epoch else "Crono") in warnings[0]
    assert VALIDATED_VERSIONS in warnings[0]


@pytest.mark.parametrize("status", ["ok", "warning", "error"])
def test_input_warning_preserves_failure_status_and_deduplicates(status: str) -> None:
    meta = PlanMeta("chrono-trigger", "snes-raw", "ds-raw", "test", None, None)
    report = build_conversion_report(ConversionPlan(meta=meta))
    if status == "warning":
        report = replace(report, status="warning")
    elif status == "error":
        report = replace(report, status="error")
    assert report_input_identity(report, b"", b"") is report
    changed = with_input_warnings(report, ("one", "one"))
    assert changed.warnings == ("one",)
    assert changed.status == ("error" if status == "error" else "warning")


@pytest.mark.parametrize(
    "fmt,role",
    [
        ("snes-raw", "source"),
        ("ds-raw", "source"),
        ("ds-raw", "destination"),
    ],
)
def test_cli_and_browser_warn_on_selected_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], fmt: StoryFormat, role: str
) -> None:
    other: StoryFormat = "ds-raw" if fmt == "snes-raw" else "snes-raw"
    source_fmt, target_fmt = (fmt, other) if role == "source" else (other, fmt)
    source, target = save(source_fmt, 0), save(target_fmt, 2)
    value = b"\x81" if fmt == "ds-raw" else b"\x80"
    if role == "source":
        source = _name(source, value)
    else:
        target = _name(target, value)
    src, dst = source_fmt.removesuffix("-raw"), target_fmt.removesuffix("-raw")
    source_path, target_path = tmp_path / "source", tmp_path / "target"
    source_path.write_bytes(source.raw)
    target_path.write_bytes(target.raw)
    report_path, output_path = tmp_path / "report.json", tmp_path / "continued"
    args = [
        f"{src}-to-{dst}",
        f"--{src}",
        str(source_path),
        f"--{src}-slot",
        "1",
        f"--{dst}-template",
        str(target_path),
        f"--{dst}-slot",
        "3",
        "--target-profile",
        f"chrono_trigger.{dst}.default",
        "--snes-version",
        "usa",
        "--json-report",
        str(report_path),
        "--out",
        str(output_path),
    ]
    assert main(args) == 0
    assert f"{role} slot {1 if role == 'source' else 3}:" in capsys.readouterr().err
    report = json.loads(report_path.read_text(encoding="utf-8"))
    warnings = [w for w in report["warnings"] if w.startswith(VERSION_WARNING_PREFIX)]
    assert len(warnings) == 1
    result = web.convert(
        {"bytes": source.raw, "filename": "source", "slot": 1, "version": "usa"},
        {"bytes": target.raw, "filename": "target", "slot": 3, "version": "usa"},
        keepDestinationStory=True,
    )
    assert result["ok"] is True, result
    summary = cast(dict[str, object], result["summary"])
    entries = cast(list[dict[str, str]], summary["warnings"])
    entry = next(w for w in entries if w["detail"].startswith(VERSION_WARNING_PREFIX))
    assert "USA" in entry["text"] and role in entry["detail"]
    assert entry["kind"] == "version" and entry["role"] == role
    assert entry["platform"] == fmt.removesuffix("-raw")
    assert bytes(cast(web.Artifact, result["output"])["bytes"]) == output_path.read_bytes()
    # Dry-run emits the same warning and report without requiring an output path.
    assert main([*args[:-2], "--dry-run"]) == 0
    assert warnings[0] in capsys.readouterr().err


def test_dsv_destination_and_source_only_reverse_report(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ds_save = _name(save("ds-raw", 0), b"\x81", epoch=True)
    snes_save = save("snes-raw", 0)
    meta = PlanMeta("chrono-trigger", "snes-raw", "ds-raw", "test", 0, 0)
    report = build_conversion_report(ConversionPlan(meta=meta))
    wrapped = DsDsvAdapter().wrap(ds_save.raw)
    annotated = report_input_identity(report, snes_save.raw, wrapped)
    assert "destination slot 1:" in annotated.warnings[-1]
    assert "Epoch" in annotated.warnings[-1]
    source_path, report_path = tmp_path / "source.sav", tmp_path / "report.json"
    source_path.write_bytes(ds_save.raw)
    assert (
        main(
            [
                "ds-to-snes-report",
                "--ds",
                str(source_path),
                "--ds-slot",
                "1",
                "--json-report",
                str(report_path),
            ]
        )
        == 0
    )
    assert "source slot 1:" in capsys.readouterr().err
    assert "Version check:" in report_path.read_text(encoding="utf-8")


def test_corpus_has_no_version_warning() -> None:
    root = Path(os.environ.get("SAVECONV_LOCAL_DATA", "local-data"))
    corpus = load_corpus(Path("data/sample_corpus.json"))
    saves = [item for point in corpus.points for item in (point.snes, point.ds)]
    saves += [item for _, _, item in corpus.unpaired]
    checked = 0
    for item in saves:
        raw = item.file(root)
        if raw is None:
            continue
        meta = PlanMeta("chrono-trigger", item.platform, "ds-raw", "test", item.slot - 1, None)
        report = report_input_identity(build_conversion_report(ConversionPlan(meta=meta)), raw)
        assert not report.warnings, (item.path, item.slot, report.warnings)
        checked += 1
    if not checked:
        pytest.skip("private native corpus unavailable")
    assert checked == len(saves)


def test_existing_campaign_refusal_keeps_the_version_clue(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fmt, other = "snes-raw", "ds-raw"
    source = _name(save(fmt, 0), b"\x80")
    target = save(other, 0)
    src, dst = fmt.removesuffix("-raw"), other.removesuffix("-raw")
    source_path, target_path, output = tmp_path / "source", tmp_path / "target", tmp_path / "out"
    source_path.write_bytes(source.raw)
    target_path.write_bytes(target.raw)
    args = [
        f"{src}-to-{dst}",
        f"--{src}",
        str(source_path),
        f"--{src}-slot",
        "1",
        f"--{dst}-template",
        str(target_path),
        f"--{dst}-slot",
        "1",
    ]
    assert main([*args, "--out", str(output)]) == 2
    stderr = capsys.readouterr().err
    assert "warning: Version check: source slot 1:" in stderr
    assert "History transport requires" in stderr or "Campaign story requires" in stderr
    assert not output.exists()
    report = tmp_path / "report.json"
    assert main([*args, "--dry-run", "--json-report", str(report)]) == 2
    assert "Version check:" in report.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "raw",
    [bytes.fromhex("851f851e851d"), "\uff23\uff48\uff52\uff4f\uff4e\uff4f".encode("shift_jis")],
)
@pytest.mark.parametrize("epoch", [False, True])
def test_native_french_names_do_not_trigger_version_guard(raw: bytes, epoch: bool) -> None:
    original = _name(save("ds-raw", 0), raw, epoch=epoch)
    assert not any(w.startswith(VERSION_WARNING_PREFIX) for w in original.ir.meta["warnings"])
    assert original.ir.confidence["canonical.names"] == "confirmed"


def test_wrong_destination_version_cli_refuses_without_output_and_reports_dry_run(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source, target = save("ds-raw", 0), _name(save("snes-raw", 2), b"\x80")
    source_path, target_path = tmp_path / "ds", tmp_path / "snes"
    source_path.write_bytes(source.raw)
    target_path.write_bytes(target.raw)
    output, report = tmp_path / "out", tmp_path / "report.json"
    args = [
        "ds-to-snes",
        "--ds",
        str(source_path),
        "--ds-slot",
        "1",
        "--snes-template",
        str(target_path),
        "--snes-slot",
        "3",
        "--snes-version",
        "usa",
        "--json-report",
        str(report),
    ]
    assert main([*args, "--out", str(output)]) == 2
    assert "Choose --snes-version japan" in capsys.readouterr().err
    assert not output.exists()
    assert main([*args, "--dry-run"]) == 2
    assert json.loads(report.read_text(encoding="utf-8"))["status"] == "error"
    assert target_path.read_bytes() == target.raw
