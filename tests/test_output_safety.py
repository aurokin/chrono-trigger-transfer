from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

import saveconv.cli as cli
from games.chrono_trigger.synthetic import initialize_save
from saveconv.games.chrono_trigger import transport_validation
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.template_compatibility import catalog_template_candidates


def _ds_bytes() -> bytes:
    raw = bytearray(ds.MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    start = ds.FILE_HEADER_MARKER_OFFSET
    raw[start : start + len(ds.FILE_HEADER_MARKER_BYTES)] = ds.FILE_HEADER_MARKER_BYTES
    payload = bytes(raw)
    for index in range(3):
        payload = ds.write_ds_slot_checksum(payload, index)
    return payload


def _conversion_inputs(tmp_path: Path) -> tuple[Path, Path]:
    source, template = tmp_path / "source.srm", tmp_path / "template.sav"
    raw = bytearray(snes.FILE_SIZE)
    initialize_save(raw, "snes-raw")
    source.write_bytes(snes.write_snes_checksums(bytes(raw)))
    template.write_bytes(_ds_bytes())
    return source, template


def _conversion_args(source: Path, template: Path, output: Path, report: Path) -> list[str]:
    return [
        "snes-to-ds",
        "--force",
        "--target-profile",
        "chrono_trigger.ds.safe_v1",
        "--snes",
        str(source),
        "--snes-slot",
        "1",
        "--ds-template",
        str(template),
        "--ds-slot",
        "1",
        "--out",
        str(output),
        "--json-report",
        str(report),
    ]


@pytest.mark.parametrize(
    ("output_name", "report_name"),
    [("result.sav", "RESULT.SAV"), ("caf\u00e9.sav", "cafe\u0301.sav")],
)
def test_conversion_rejects_aliases_between_absent_outputs(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    output_name: str,
    report_name: str,
) -> None:
    source, template = _conversion_inputs(tmp_path)
    originals = source.read_bytes(), template.read_bytes()
    output, report = tmp_path / output_name, tmp_path / report_name
    assert not output.exists() and not report.exists()

    assert cli.main(_conversion_args(source, template, output, report)) == 2

    assert "must not reuse the same path" in capsys.readouterr().err
    assert not output.exists() and not report.exists()
    assert (source.read_bytes(), template.read_bytes()) == originals
    assert not list(tmp_path.glob(".*.tmp"))


def _fixture_manifest(path: Path, save: Path) -> None:
    payload = save.read_bytes()
    fixture: dict[str, object] = {
        "fixture_id": "empty-ds",
        "path": str(save),
        "format": "ds-raw",
        "wrapper": "raw",
        "size_bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "origin": {"kind": "generated", "source_url": None, "detail": "synthetic safety test"},
        "slot_summary": {"slot_count": 3, "occupied_slots": []},
        "proves": ["output path safety"],
        "confidence": "medium",
        "usage": ["regression"],
        "notes": [],
    }
    path.write_text(json.dumps({"version": 1, "fixtures": [fixture]}), encoding="utf-8")


def _alias(target: Path, path: Path, kind: str) -> Path:
    if kind == "direct":
        return target
    if kind == "hardlink":
        path.hardlink_to(target)
    else:
        path.symlink_to(target)
    return path


@pytest.mark.parametrize("alias_kind", ["direct", "hardlink", "symlink"])
def test_batch_dry_run_preserves_ds_fixture_even_without_snes_entries(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], alias_kind: str
) -> None:
    save = tmp_path / "source.sav"
    original = _ds_bytes()
    save.write_bytes(original)
    manifest = tmp_path / "fixtures.json"
    _fixture_manifest(manifest, save)
    manifest_bytes = manifest.read_bytes()
    output = _alias(save, tmp_path / "report.json", alias_kind)

    assert (
        cli.main(
            [
                "batch-auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--manifest",
                str(manifest),
                "--dry-run",
                "--out-report",
                str(output),
                "--template-root",
                str(tmp_path),
            ]
        )
        == 2
    )

    assert "must not reuse the same path" in capsys.readouterr().err
    assert save.read_bytes() == output.read_bytes() == original
    assert manifest.read_bytes() == manifest_bytes


def test_batch_dry_run_preserves_catalog_template_outside_manifest(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    save = tmp_path / "source.sav"
    original = _ds_bytes()
    save.write_bytes(original)
    manifest = tmp_path / "fixtures.json"
    _fixture_manifest(manifest, save)
    candidate = catalog_template_candidates(include_supporting_only=False)[0]
    template = tmp_path / candidate.path
    assert template.is_relative_to(tmp_path)
    template.parent.mkdir(parents=True)
    template.write_bytes(original)
    report = tmp_path / "report.json"
    report.hardlink_to(template)

    assert (
        cli.main(
            [
                "batch-auto-snes-to-ds",
                "--target-profile",
                "chrono_trigger.ds.default",
                "--manifest",
                str(manifest),
                "--dry-run",
                "--out-report",
                str(report),
                "--template-root",
                str(tmp_path),
                "--exclude-supporting-only",
            ]
        )
        == 2
    )

    assert "must not reuse the same path" in capsys.readouterr().err
    assert template.read_bytes() == report.read_bytes() == original
    assert save.read_bytes() == original


@pytest.mark.parametrize("alias_kind", ["direct", "hardlink", "symlink"])
def test_reverse_report_preserves_decisions_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], alias_kind: str
) -> None:
    source = tmp_path / "source.sav"
    source.write_bytes(_ds_bytes())
    decisions = tmp_path / "decisions.json"
    original = json.dumps({"game": "chrono-trigger", "decisions": []}).encode()
    decisions.write_bytes(original)
    report = _alias(decisions, tmp_path / "report.json", alias_kind)

    assert (
        cli.main(
            [
                "ds-to-snes-report",
                "--ds",
                str(source),
                "--ds-slot",
                "1",
                "--decisions-file",
                str(decisions),
                "--json-report",
                str(report),
            ]
        )
        == 2
    )

    assert "must not reuse the same path" in capsys.readouterr().err
    assert decisions.read_bytes() == report.read_bytes() == original
    assert source.read_bytes() == _ds_bytes()


@pytest.mark.parametrize("phase", ["backup", "commit"])
@pytest.mark.parametrize("ordinal", [1, 2])
@pytest.mark.parametrize("after_rename", [False, True])
def test_interrupted_conversion_restores_existing_output_and_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    phase: str,
    ordinal: int,
    after_rename: bool,
) -> None:
    source, template = _conversion_inputs(tmp_path)
    output, report = tmp_path / "result.sav", tmp_path / "report.json"
    original_output, original_report = template.read_bytes(), b'{"old_report": true}\n'
    output.write_bytes(original_output)
    report.write_bytes(original_report)
    replace = cli.os.replace
    count = 0

    def interrupted_replace(src: str | Path, dst: str | Path) -> None:
        nonlocal count
        matches = Path(dst).suffix == ".bak" if phase == "backup" else Path(src).suffix == ".tmp"
        if matches:
            count += 1
        interrupt = matches and count == ordinal
        if interrupt and not after_rename:
            raise KeyboardInterrupt("before rename")
        replace(src, dst)
        if interrupt:
            raise KeyboardInterrupt("after rename")

    monkeypatch.setattr(cli.os, "replace", interrupted_replace)
    with pytest.raises(KeyboardInterrupt, match="rename"):
        cli.main(_conversion_args(source, template, output, report))

    assert output.read_bytes() == original_output
    assert report.read_bytes() == original_report
    assert not list(tmp_path.glob(".*.bak"))
    assert not list(tmp_path.glob(".*.tmp"))


def test_interrupt_after_first_new_output_commit_removes_partial_outputs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, template = _conversion_inputs(tmp_path)
    output, report = tmp_path / "result.sav", tmp_path / "report.json"
    replace = cli.os.replace
    assert not output.exists() and not report.exists()

    def interrupted_replace(src: str | Path, dst: str | Path) -> None:
        replace(src, dst)
        if Path(src).suffix == ".tmp" and Path(dst) == output:
            raise KeyboardInterrupt("new output committed")

    monkeypatch.setattr(cli.os, "replace", interrupted_replace)
    with pytest.raises(KeyboardInterrupt, match="new output committed"):
        cli.main(_conversion_args(source, template, output, report))

    assert not output.exists() and not report.exists()
    assert not list(tmp_path.glob(".*.tmp"))
    assert not list(tmp_path.glob(".*.bak"))


@pytest.mark.parametrize("initial_phase", ["backup", "commit"])
@pytest.mark.parametrize("after_restore", [False, True])
def test_second_interrupt_during_rollback_preserves_original_backups(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    initial_phase: str,
    after_restore: bool,
) -> None:
    source, template = _conversion_inputs(tmp_path)
    output, report = tmp_path / "result.sav", tmp_path / "report.json"
    original_output, original_report = template.read_bytes(), b'{"old_report": true}\n'
    output.write_bytes(original_output)
    report.write_bytes(original_report)
    replace = cli.os.replace

    def interrupted_replace(src: str | Path, dst: str | Path) -> None:
        if initial_phase == "backup" and Path(src) == report and Path(dst).suffix == ".bak":
            replace(src, dst)
            raise KeyboardInterrupt("backup interrupted")
        if Path(src).suffix == ".tmp":
            raise KeyboardInterrupt("commit interrupted")
        if Path(src).suffix == ".bak":
            if after_restore:
                replace(src, dst)
            raise KeyboardInterrupt("recovery interrupted")
        replace(src, dst)

    monkeypatch.setattr(cli.os, "replace", interrupted_replace)
    with pytest.raises(KeyboardInterrupt, match="recovery interrupted"):
        cli.main(_conversion_args(source, template, output, report))

    backup_paths = list(tmp_path.glob(".*.bak"))
    assert backup_paths
    recoverable = {path.read_bytes() for path in backup_paths}
    recoverable.update(path.read_bytes() for path in (output, report) if path.exists())
    assert original_output in recoverable
    assert original_report in recoverable
    assert not list(tmp_path.glob(".*.tmp"))


def _transport_manifest(path: Path, source: Path, template: Path) -> None:
    def fixture(value: Path) -> dict[str, object]:
        return {
            "path": str(value),
            "sha256": hashlib.sha256(value.read_bytes()).hexdigest(),
            "slot": 1,
        }

    path.write_text(
        json.dumps(
            {
                "version": 1,
                "cases": [
                    {
                        "id": "forward",
                        "direction": "snes-to-ds",
                        "source": fixture(source),
                        "template": fixture(template),
                        "profile": "chrono_trigger.ds.default",
                        "expected_ordinary_counts": {},
                    }
                ],
            }
        ), encoding="utf-8"
    )


@pytest.mark.parametrize("protected", ["source", "template", "manifest"])
def test_transport_report_rejects_hardlink_to_any_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], protected: str
) -> None:
    source, template = _conversion_inputs(tmp_path)
    manifest = tmp_path / "cases.json"
    _transport_manifest(manifest, source, template)
    paths = {"source": source, "template": template, "manifest": manifest}
    originals = {name: path.read_bytes() for name, path in paths.items()}
    output = tmp_path / "report.json"
    output.hardlink_to(paths[protected])

    assert transport_validation.main([str(manifest), "--output", str(output)]) == 1

    assert "overwrite" in capsys.readouterr().out
    assert {name: path.read_bytes() for name, path in paths.items()} == originals


@pytest.mark.parametrize("occupied", ["output", "report"])
def test_conversion_refuses_a_directory_in_place_of_an_output_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], occupied: str
) -> None:
    source, template = _conversion_inputs(tmp_path)
    output, report = tmp_path / "result.sav", tmp_path / "report.json"
    directory = output if occupied == "output" else report
    directory.mkdir()
    (directory / "keep.txt").write_bytes(b"kept")

    assert cli.main(_conversion_args(source, template, output, report)) == 2

    assert f"error: output path is a directory: {directory}\n" in capsys.readouterr().err
    assert (directory / "keep.txt").read_bytes() == b"kept"
    assert sorted(path.name for path in tmp_path.iterdir()) == sorted(
        ["source.srm", "template.sav", directory.name]
    )
