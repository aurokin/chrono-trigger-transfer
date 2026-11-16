"""Shared action vocabulary and CLI-only presentation of its controls."""

from typing import Literal, cast, get_args

ActionKind = Literal[
    "choose_snes_version",
    "choose_ds_version",
    "enable_new_game_plus_unlock",
    "replace_output",
    "add_restoration_file",
    "choose_slot",
    "run_without_preview",
    "provide_steam_executable",
    "enable_restoration_files",
    "allow_losses",
]
ACTION_KINDS = get_args(ActionKind)


def cli_action(action: dict[str, object]) -> str:
    kind = action["kind"]
    if kind in {"choose_snes_version", "choose_ds_version"}:
        platform = "snes" if kind == "choose_snes_version" else "ds"
        value = (
            action["value"] if "value" in action else " or ".join(cast(list[str], action["values"]))
        )
        return f"Choose --{platform}-version {value}."
    if kind == "choose_slot":
        return f"Choose --{action['role']}-slot N."
    return {
        "enable_new_game_plus_unlock": "Add --unlock-new-game-plus to carry the unlock.",
        "replace_output": "Use --force to replace the output.",
        "add_restoration_file": "Add --restoration-file PATH for the return trip.",
        "run_without_preview": "Run again without --preview to write the save.",
        "provide_steam_executable": "Provide --steam-exe PATH.",
        "enable_restoration_files": "Run without --no-restoration-file.",
        "allow_losses": "Run without --strict after reviewing losses.",
    }[str(kind)]


def cli_hints(payload: dict[str, object]) -> list[str]:
    """Render each action once, excluding the nested diagnostic report."""
    hints = [cli_action(a) for a in cast(list[dict[str, object]], payload.get("actions", []))]
    for key, value in payload.items():
        if key == "technical":
            continue
        if isinstance(value, dict):
            hints.extend(cli_hints(cast(dict[str, object], value)))
        elif isinstance(value, list) and key != "actions":
            for entry in cast(list[object], value):
                if isinstance(entry, dict):
                    hints.extend(cli_hints(cast(dict[str, object], entry)))
    return list(dict.fromkeys(hints))


def cli_result_text(payload: dict[str, object]) -> str:
    return "\n".join([str(payload["text"]), *cli_hints(payload)])
