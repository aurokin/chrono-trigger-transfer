from __future__ import annotations

import argparse
import json
from pathlib import Path

import pytest

from saveconv.cli import (
    add_resolution_args,
    build_parser,
    build_policy_from_args,
    load_decision_inputs_from_args,
    main,
)


def test_cli_resolution_helpers_parse_policy_and_decisions(tmp_path: Path) -> None:
    decisions_path = tmp_path / "answers.json"
    decisions_path.write_text(
        json.dumps(
            {
                "game": "chrono-trigger",
                "decisions": [
                    {
                        "decision_id": "party.toggle",
                        "field": "canonical.party.active",
                        "resolution": "skip",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    parser = add_resolution_args(argparse.ArgumentParser())
    args: argparse.Namespace = parser.parse_args(
        [
            "--policy",
            "strict",
            "--on-lossy",
            "warn",
            "--interactive",
            "--decision",
            "party.toggle=keep",
            "--decisions-file",
            str(decisions_path),
        ]
    )

    policy = build_policy_from_args(args)
    file_decisions, cli_decisions = load_decision_inputs_from_args(args)

    assert policy.mode.value == "strict"
    assert policy.on_lossy.value == "warn"
    assert policy.interactive is True
    assert file_decisions[0].source == "decision_file"
    assert cli_decisions[0].key == "party.toggle"
    assert cli_decisions[0].resolution == "keep"


def test_cli_resolution_helpers_use_permissive_and_default_paths() -> None:
    parser = add_resolution_args(argparse.ArgumentParser())

    permissive_args: argparse.Namespace = parser.parse_args(["--policy", "permissive"])
    default_args: argparse.Namespace = parser.parse_args([])

    permissive_policy = build_policy_from_args(permissive_args)
    default_policy = build_policy_from_args(default_args)
    permissive_inputs = load_decision_inputs_from_args(permissive_args)
    default_inputs = load_decision_inputs_from_args(default_args)

    assert permissive_policy.mode.value == "permissive"
    assert default_policy.mode.value == "compatible"
    assert permissive_inputs == ((), ())
    assert default_inputs == ((), ())


def test_build_parser_accepts_resolution_flags_on_real_cli_surface() -> None:
    parser = build_parser()

    with pytest.raises(SystemExit):
        parser.parse_args(["--policy", "strict"])

    with pytest.raises(SystemExit):
        parser.parse_args(
            [
                "--policy",
                "strict",
                "--decision",
                "party.toggle=skip",
                "inspect-ds-raw",
                "example.sav",
            ]
        )

    with pytest.raises(SystemExit):
        parser.parse_args(
            [
                "inspect-ds-raw",
                "example.sav",
                "--policy",
                "permissive",
                "--decision",
                "party.toggle=skip",
            ]
        )

    args = parser.parse_args(
        [
            "snes-to-ds",
            "--policy",
            "strict",
            "--decision",
            "party.toggle=skip",
            "--snes",
            "source.srm",
            "--snes-slot",
            "1",
            "--ds-template",
            "template.sav",
            "--ds-slot",
            "2",
            "--dry-run",
        ]
    )

    assert args.command == "snes-to-ds"
    assert args.policy == "strict"
    assert args.decision == ["party.toggle=skip"]


def test_root_help_does_not_advertise_resolution_flags(
    capsys: pytest.CaptureFixture[str],
) -> None:
    parser = build_parser()

    with pytest.raises(SystemExit):
        parser.parse_args(["--help"])

    help_text = capsys.readouterr().out
    assert "--policy" not in help_text
    assert "--decision" not in help_text


def test_inspect_ds_raw_help_does_not_advertise_resolution_flags(
    capsys: pytest.CaptureFixture[str],
) -> None:
    parser = build_parser()

    with pytest.raises(SystemExit):
        parser.parse_args(["inspect-ds-raw", "--help"])

    help_text = capsys.readouterr().out
    assert "--policy" not in help_text
    assert "--decision" not in help_text


def test_main_rejects_future_resolution_flags_on_current_cli_surface(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    save_path = tmp_path / "example.sav"
    save_path.write_bytes(b"not-a-real-save")

    with pytest.raises(SystemExit) as exc_info:
        main(["--policy", "strict", "inspect-ds-raw", str(save_path)])

    assert exc_info.value.code == 2
    assert "unrecognized arguments" in capsys.readouterr().err
