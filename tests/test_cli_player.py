"""Player conversions: detection, safe defaults, refusals and restoration discovery."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from games.chrono_trigger.planners.story_saves import save
from games.chrono_trigger.test_snes_japanese import japanese_save
from saveconv.cli import main
from saveconv.cli_sidecar import SidecarPaths, load_sidecar_input
from saveconv.core.policies.mismatch_policy import SidecarMode
from saveconv.core.sidecars.document import sidecar_path_for
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter


def player_inputs(tmp_path: Path, *, wrapped: bool = False) -> tuple[Path, Path]:
    source, target = tmp_path / "source.srm", tmp_path / ("target.dsv" if wrapped else "target.sav")
    snes_raw = bytearray(save("snes-raw", 0).raw)
    snes_raw[snes.SLOT_SIZE : 3 * snes.SLOT_SIZE] = bytes(2 * snes.SLOT_SIZE)
    source.write_bytes(snes.write_snes_checksums(bytes(snes_raw)))
    ds_raw = bytearray(save("ds-raw", 0).raw)
    ds_raw[0x7859] = 0
    ds_raw[ds.SLOT_BASE + 0x2208 : ds.SLOT_BASE + 0x220C] = (1).to_bytes(4, "little")
    ds_raw[ds.SLOT_BASE + ds.SLOT_SIZE : ds.SLOT_BASE + 3 * ds.SLOT_SIZE] = bytes(2 * ds.SLOT_SIZE)
    ds_bytes = bytes(ds_raw)
    for slot in range(3):
        ds_bytes = ds.write_ds_slot_checksum(ds_bytes, slot)
    target.write_bytes(DsDsvAdapter().wrap(ds_bytes) if wrapped else ds_bytes)
    return source, target


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("wrapped", [False, True])
def test_detected_conversion_defaults_and_short_preview(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    reverse: bool,
    wrapped: bool,
) -> None:
    snes, ds = player_inputs(tmp_path, wrapped=wrapped)
    source, destination = (ds, snes) if reverse else (snes, ds)
    command = ["convert", str(source), str(destination)]
    assert main([*command, "--dry-run"]) == 0
    preview = capsys.readouterr()
    assert len(preview.err.splitlines()) < 30
    assert "Preview:" in preview.err and preview.out == ""
    assert "Source slot 1 was chosen" in preview.err
    assert "slot 1 is replaced in the new copy" in preview.err
    assert "--restoration-file PATH" in preview.err
    output = destination.with_name(destination.stem + "-continued" + destination.suffix)
    assert not output.exists()
    assert main(command) == 0
    assert output.exists()
    assert main(command) == 2
    assert "--force" in capsys.readouterr().err
    assert main([*command, "--force"]) == 0


@pytest.mark.parametrize("which", ["save", "report", "restoration"])
def test_existing_artifacts_are_preserved_until_force(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    which: str,
) -> None:
    source, destination = player_inputs(tmp_path)
    output, report = tmp_path / "result.sav", tmp_path / "report.json"
    existing = {"save": output, "report": report, "restoration": sidecar_path_for(output)}[which]
    existing.write_bytes(b"original")
    args = [
        "convert",
        str(source),
        str(destination),
        "--out",
        str(output),
        "--json-report",
        str(report),
    ]
    assert main(args) == 2
    assert existing.read_bytes() == b"original"
    assert "Use a fresh output path" in capsys.readouterr().err
    assert main([*args, "--force"]) == 0


def test_defaults_require_unique_usable_slots_and_explicit_slots_still_work(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source, destination = player_inputs(tmp_path)
    raw = bytearray(source.read_bytes())
    raw[0xA00:0x1400] = raw[:0xA00]
    from saveconv.games.chrono_trigger.adapters.snes import write_snes_checksums

    source.write_bytes(write_snes_checksums(bytes(raw)))
    assert main(["convert", str(source), str(destination), "--dry-run"]) == 2
    assert "--source-slot N" in capsys.readouterr().err
    assert main(["convert", str(source), str(destination), "--source-slot", "2", "--dry-run"]) == 0


@pytest.mark.parametrize("invalid", ["empty", "checksum"])
def test_selected_unusable_slot_gets_actionable_refusal(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    invalid: str,
) -> None:
    source, destination = player_inputs(tmp_path)
    raw = bytearray(source.read_bytes())
    if invalid == "empty":
        raw[:0xA00] = bytes(0xA00)
    else:
        raw[2] ^= 1
    source.write_bytes(raw)
    assert main(["convert", str(source), str(destination), "--source-slot", "1", "--dry-run"]) == 2
    text = capsys.readouterr().err
    assert "source slot 1" in text and "Save again in the game" in text
    assert "Version check:" not in text


@pytest.mark.parametrize("bad", [b"not a save", b"broken wrapper"], ids=["invalid", "dsv"])
def test_detected_command_rejects_unrecognized_files(tmp_path: Path, bad: bytes) -> None:
    source, destination = player_inputs(tmp_path)
    source = source.with_suffix(".dsv")
    source.write_bytes(bad)
    assert main(["convert", str(source), str(destination), "--dry-run"]) == 2


def test_keep_story_alias_and_explicit_plan_json(tmp_path: Path) -> None:
    source, destination = player_inputs(tmp_path)
    report = tmp_path / "report.json"
    assert (
        main(
            [
                "convert",
                str(source),
                str(destination),
                "--keep-destination-story",
                "--dry-run",
                "--print-plan",
                "--json-report",
                str(report),
            ]
        )
        == 0
    )
    assert json.loads(report.read_text(encoding="utf-8"))["technical"]["meta"][
        "target_profile"
    ].endswith(".default")


def test_same_platform_refuses(tmp_path: Path) -> None:
    source, _ = player_inputs(tmp_path)
    assert main(["convert", str(source), str(source), "--dry-run"]) == 2


def test_renamed_restoration_discovered_by_binding_and_ambiguity_is_not_guessed(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    target, source = player_inputs(tmp_path)
    raw = bytearray(source.read_bytes())
    offset = ds.SLOT_BASE + ds.MONEY_OFFSET
    raw[offset : offset + 4] = (20_000_000).to_bytes(4, "little")
    source.write_bytes(ds.write_ds_slot_checksum(bytes(raw), 0))
    exported = tmp_path / "played.srm"
    assert (
        main(
            [
                "convert",
                str(source),
                str(target),
                "--keep-destination-story",
                "--out",
                str(exported),
            ]
        )
        == 0
    )
    restoration = sidecar_path_for(exported)
    renamed = tmp_path / "renamed.saveconv.sidecar.json"
    restoration.rename(renamed)
    document = json.loads(renamed.read_text(encoding="utf-8"))
    lineage = document["lineage"]
    paths = SidecarPaths(mode=SidecarMode.AUTO, search_folder=tmp_path)

    def load():
        return load_sidecar_input(
            paths,
            source_format="snes-raw",
            target_format="ds-raw",
            source_slot=0,
            source_lineage=lambda: lineage,
        )

    (tmp_path / "bad.saveconv.sidecar.json").write_text("{}", encoding="utf-8")
    assert load().report is not None
    assert "discovered by content" in capsys.readouterr().err
    # A played or unrelated, more advanced save also "has not gone backwards": name the
    # file for the player instead of applying it.
    exported_lineage = dict(lineage)
    lineage = {key: value + 1 for key, value in exported_lineage.items()}
    assert load().report is None
    assert "may belong to this save" in capsys.readouterr().err
    lineage = exported_lineage
    (tmp_path / "second.saveconv.sidecar.json").write_bytes(renamed.read_bytes())
    assert load().report is None
    assert "Multiple restoration files match" in capsys.readouterr().err


def test_omitted_japanese_encoding_is_selected_and_wrong_explicit_choice_refuses(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source, destination = player_inputs(tmp_path)
    source.write_bytes(japanese_save())
    args = [
        "convert",
        str(source),
        str(destination),
        "--source-slot",
        "1",
        "--dry-run",
        "--ds-version",
        "japan",
    ]
    assert main(args) == 0
    assert "using --snes-version japan" in capsys.readouterr().err
    assert main([*args, "--snes-version", "usa"]) == 2
    assert "Choose --snes-version japan" in capsys.readouterr().err


@pytest.mark.parametrize("reverse", [False, True])
def test_old_command_wrong_role_names_the_right_command(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    reverse: bool,
) -> None:
    snes_path, ds_path = player_inputs(tmp_path)
    args = (
        ["ds-to-snes", "--ds", str(snes_path), "--snes-template", str(ds_path)]
        if reverse
        else ["snes-to-ds", "--snes", str(ds_path), "--ds-template", str(snes_path)]
    )
    assert main([*args, "--dry-run"]) == 2
    assert f"use {'snes-to-ds' if reverse else 'ds-to-snes'}" in capsys.readouterr().err


def test_explicit_reverse_rejects_malformed_dsv(tmp_path: Path) -> None:
    destination, source = player_inputs(tmp_path)
    broken = source.with_suffix(".dsv")
    broken.write_bytes(source.read_bytes() + b"broken")
    assert (
        main(
            [
                "ds-to-snes",
                "--ds",
                str(broken),
                "--snes-template",
                str(destination),
                "--ds-slot",
                "1",
                "--snes-slot",
                "1",
                "--dry-run",
            ]
        )
        == 2
    )


def test_ambiguous_ds_language_only_asks_for_version_when_kana_must_move(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source, destination = player_inputs(tmp_path)
    source.write_bytes(japanese_save())
    raw = bytearray(destination.read_bytes())
    raw[ds.SLOT_BASE + 0x2208 : ds.SLOT_BASE + 0x220C] = (1).to_bytes(4, "little")
    destination.write_bytes(ds.write_ds_slot_checksum(bytes(raw), 0))
    args = ["convert", str(source), str(destination), "--source-slot", "1", "--dry-run"]
    assert main(args) == 2
    assert "Choose --ds-version japan" in capsys.readouterr().err
    assert main([*args, "--ds-version", "japan"]) == 0


def test_completed_source_announces_optional_title_unlock(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source, destination = player_inputs(tmp_path)
    source.write_bytes(save("snes-raw", 0, {0x1CF: 0x10}).raw)
    assert (
        main(
            [
                "convert",
                str(source),
                str(destination),
                "--source-slot",
                "1",
                "--destination-slot",
                "1",
                "--dry-run",
            ]
        )
        == 0
    )
    assert "New Game+ title unlock was not carried" in capsys.readouterr().err
    target = bytearray(destination.read_bytes())
    target[0x7859] = 1
    destination.write_bytes(target)
    assert (
        main(
            [
                "convert",
                str(source),
                str(destination),
                "--source-slot",
                "1",
                "--destination-slot",
                "1",
                "--dry-run",
            ]
        )
        == 0
    )
    assert "New Game+ title unlock was not carried" not in capsys.readouterr().err


def test_restoration_input_cannot_be_replaced_by_output(tmp_path: Path) -> None:
    from saveconv.core.errors import SaveconvError

    path = tmp_path / "restoration.json"
    paths = SidecarPaths(mode=SidecarMode.AUTO, input_path=path, output_path=path)
    with pytest.raises(SaveconvError, match="replace the input restoration"):
        load_sidecar_input(
            paths,
            source_format="snes-raw",
            target_format="ds-raw",
            source_slot=0,
            source_lineage=lambda: {},
        )
    assert (
        load_sidecar_input(
            SidecarPaths(mode=SidecarMode.AUTO),
            source_format="snes-raw",
            target_format="ds-raw",
            source_slot=0,
            source_lineage=lambda: {},
        ).report
        is None
    )


def test_field_save_off_a_save_point_names_the_next_step(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source, destination = player_inputs(tmp_path)
    source.write_bytes(save("snes-raw", 0, map_id=1).raw)
    assert (
        main(
            [
                "convert",
                str(source),
                str(destination),
                "--source-slot",
                "1",
                "--destination-slot",
                "1",
                "--dry-run",
            ]
        )
        == 2
    )
    assert "Save on the world map or at an in-game save point" in capsys.readouterr().err


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("dry_run", [False, True])
@pytest.mark.parametrize("fault", ["tech", "names"])
def test_campaign_refusal_reports_the_underlying_player_state_cause(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    dry_run: bool,
    fault: str,
    reverse: bool,
) -> None:
    source, destination = player_inputs(tmp_path)
    if reverse:
        source, destination = destination, source
    adapter = ds if reverse else snes
    base = ds.SLOT_BASE if reverse else 0
    raw = bytearray(source.read_bytes())
    if fault == "tech":
        raw[base + adapter.TECH_COUNTS_OFFSET] = 9
    else:
        offset = base + (ds.NAME_OFFSET if reverse else snes.NAME_AREA_OFFSET)
        raw[offset : offset + 6] = b"\x81" + bytes(5) if reverse else bytes([1]) * 6
    source.write_bytes(
        ds.write_ds_slot_checksum(bytes(raw), 0)
        if reverse
        else snes.write_snes_checksums(bytes(raw))
    )
    args = [
        "convert",
        str(source),
        str(destination),
        "--source-slot",
        "1",
        "--destination-slot",
        "1",
    ]
    assert main([*args, *(["--dry-run"] if dry_run else [])]) == 2
    text = capsys.readouterr().err
    assert ("Technique data is inconsistent" if fault == "tech" else "Some source names") in text
    assert "--target-profile" not in text
    if fault == "names":
        assert "Technique data is inconsistent" not in text
