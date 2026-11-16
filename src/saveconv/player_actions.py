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


_VERSION_NAMES = {
    ("snes", "japan"): "a Japanese Super Famicom save",
    ("snes", "usa"): "a USA SNES save",
    ("ds", "japan"): "a Japanese DS save",
    ("ds", "usa"): "a USA or European DS save",
}


def cli_action(action: dict[str, object]) -> str:
    """The command-line form of one action, worded so it stands on its own line."""
    kind = action["kind"]
    if kind in {"choose_snes_version", "choose_ds_version"}:
        platform = "snes" if kind == "choose_snes_version" else "ds"
        if "value" in action:
            value = str(action["value"])
            what = _VERSION_NAMES.get((platform, value), f"the {value} version")
            return f"If this is {what}, add --{platform}-version {value}."
        choices = " or ".join(
            f"--{platform}-version {value}" for value in cast(list[str], action["values"])
        )
        return f"Say which version this is: {choices}."
    if kind == "choose_slot":
        return f"Choose the slot with --{action['role']}-slot N."
    return {
        "enable_new_game_plus_unlock": (
            "To carry the title screen's New Game+ unlock, add --unlock-new-game-plus."
        ),
        "replace_output": "To replace the existing output, add --force.",
        "add_restoration_file": (
            "If this save came from the other version before, add --restoration-file PATH."
        ),
        "run_without_preview": "To write the save, run again without --preview.",
        "provide_steam_executable": "For a Steam save, add --steam-exe PATH.",
        "enable_restoration_files": "Run without --no-restoration-file.",
        "allow_losses": "After reviewing the losses, run without --strict.",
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
    return "\n".join([str(payload["text"]), *(f"  {hint}" for hint in cli_hints(payload))])
