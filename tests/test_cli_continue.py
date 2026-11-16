"""Positional conversions use the same transaction and return-state rules."""

import json
from pathlib import Path

import pytest

from saveconv.cli import main
from test_cli_player import player_inputs


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("wrapped", [False, True])
def test_positional_conversion_return_and_preview(
    tmp_path: Path, reverse: bool, wrapped: bool
) -> None:
    source, destination = player_inputs(tmp_path, wrapped=wrapped)
    if reverse:
        source, destination = destination, source
    output = tmp_path / ("result.srm" if reverse else "result.sav")
    report = tmp_path / "report.json"
    args = [str(source), str(destination), "--out", str(output), "--report", str(report)]
    assert main([*args, "--preview"]) == 0
    assert not output.exists()
    assert json.loads(report.read_text(encoding="utf-8"))["status"] == "preview"
    report.unlink()
    assert main(args) == 0
    restoration = Path(f"{output}.restoration.json")
    assert restoration.exists() and report.exists()
    assert main(args) == 2
    assert main([*args, "--force"]) == 0
    assert main([str(output), str(source), "--preview"]) == 0
    assert (
        main([str(output), str(source), "--preview", "--restoration-file", str(restoration)]) == 0
    )


@pytest.mark.parametrize("out_format", ["raw", "dsv"])
def test_positional_wrapper_override_and_no_restoration(tmp_path: Path, out_format: str) -> None:
    source, destination = player_inputs(tmp_path)
    output = tmp_path / "result.sav"
    assert (
        main(
            [
                str(source),
                str(destination),
                "--out",
                str(output),
                "--out-format",
                out_format,
                "--no-restoration-file",
                "--strict",
            ]
        )
        == 0
    )
    assert not Path(f"{output}.restoration.json").exists()
    assert (len(output.read_bytes()) > 0x8000) == (out_format == "dsv")


def test_strict_accepts_a_restorable_loss_but_refuses_without_restoration(tmp_path: Path) -> None:
    from saveconv.games.chrono_trigger.adapters import ds

    destination, source = player_inputs(tmp_path)
    raw = bytearray(source.read_bytes())
    offset = ds.SLOT_BASE + ds.MONEY_OFFSET
    raw[offset : offset + 4] = (20_000_000).to_bytes(4, "little")
    source.write_bytes(ds.write_ds_slot_checksum(bytes(raw), 0))
    args = [str(source), str(destination), "--keep-destination-story", "--preview"]
    assert main([*args, "--strict"]) == 0
    assert main([*args, "--strict", "--no-restoration-file"]) == 2
    assert main([*args, "--no-restoration-file"]) == 0


def test_no_restoration_refuses_a_stale_legacy_pair(tmp_path: Path) -> None:
    source, destination = player_inputs(tmp_path)
    output = tmp_path / "result.sav"
    args = [str(source), str(destination), "--out", str(output)]
    assert main(args) == 0
    restoration = Path(f"{output}.restoration.json")
    legacy = Path(f"{output}.saveconv.sidecar.json")
    restoration.rename(legacy)
    previous = output.read_bytes()
    assert main([*args, "--force", "--no-restoration-file"]) == 2
    assert output.read_bytes() == previous


@pytest.mark.parametrize("out_format", ["raw", "dsv"])
def test_wrapper_override_requires_ds_destination(tmp_path: Path, out_format: str) -> None:
    destination, source = player_inputs(tmp_path)
    assert main([str(source), str(destination), "--preview", "--out-format", out_format]) == 2
