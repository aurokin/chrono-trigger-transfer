"""Player actions remain usable on both surfaces without leaking CLI syntax."""

import ast
import json
from pathlib import Path

import pytest

from saveconv.player_actions import ACTION_KINDS, cli_action, cli_hints
from saveconv.player_refusals import classify_refusal


@pytest.mark.parametrize("kind", ACTION_KINDS)
def test_each_action_has_a_cli_hint(kind: str) -> None:
    action: dict[str, object] = {"kind": kind, "values": ["usa", "japan"], "role": "source"}
    assert "--" in cli_action(action)
    assert cli_hints(
        {
            "actions": [action],
            "technical": {"actions": [action]},
            "restorationFile": {"candidates": ["earlier.restoration.json"], "actions": [action]},
        }
    ) == [cli_action(action)]


@pytest.mark.parametrize(
    "detail,kind",
    [
        ("These names use kana.", "choose_ds_version"),
        ("Some names cannot be read", "choose_snes_version"),
        ("The destination slot 2 is empty", "choose_slot"),
        ("output already exists", "replace_output"),
        ("--strict refuses lossy conversion", "enable_restoration_files"),
        ("Steam requires --steam-exe PATH", "provide_steam_executable"),
        ("sidecar could not be read /private/input.json", "add_restoration_file"),
    ],
)
def test_refusals_offer_structured_actions_without_flags_or_paths(detail: str, kind: str) -> None:
    refusal = classify_refusal(detail)
    assert refusal.get("actions", [])[0]["kind"] == kind
    assert "--" not in json.dumps(refusal)
    assert "/private" not in json.dumps(refusal)


def test_browser_facing_sentence_templates_have_no_flags() -> None:
    root = Path(__file__).resolve().parents[1] / "src/saveconv"
    # These modules produce the shared success/preview sentences. Refusal inputs
    # can contain argv, so their published results are exercised separately above.
    for name in ("player_summary.py", "player_result.py", "player_refusals.py"):
        tree = ast.parse((root / name).read_text(encoding="utf-8"))
        if name == "player_refusals.py":
            nodes = [
                n
                for n in tree.body
                if isinstance(n, ast.FunctionDef)
                and n.name
                in {
                    "classify_refusal",
                    "_neutral_refusal",
                    "version_refusal_message",
                    "same_platform_message",
                }
            ]
        else:
            nodes = [tree]
        assert all(
            "--" not in node.value
            for parent in nodes
            for node in ast.walk(parent)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
        )
