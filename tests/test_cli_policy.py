from __future__ import annotations

import argparse
import json
from pathlib import Path

from saveconv.cli import (
    add_resolution_args,
    build_policy_from_args,
    load_decision_inputs_from_args,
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
