"""Player-facing input defaults and explanations shared by the CLI entry points."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Literal, cast

from saveconv.core.errors import SaveconvError
from saveconv.core.plans.report import ConversionReport
from saveconv.player_refusals import (
    area_refusal as area_refusal,
)
from saveconv.player_refusals import (
    classify_refusal,
)
from saveconv.player_refusals import (
    damaged_bag_count as damaged_bag_count,
)
from saveconv.player_refusals import (
    damaged_bag_message as damaged_bag_message,
)
from saveconv.player_refusals import (
    restoration_reason as restoration_reason,
)
from saveconv.player_summary import player_summary as player_summary


def _inspect(path: Path, version: str, role: str) -> dict[str, object]:
    # Import lazily: the browser API invokes the CLI for its write transaction.
    from saveconv.web import inspect

    result = inspect(
        path.read_bytes(),
        path.name,
        cast(Literal["usa", "japan"], version),
        cast(Literal["source", "destination"], role),
    )
    if not result["ok"]:
        raise SaveconvError(str(result["error"]))
    return result


def _slot(info: dict[str, object], chosen: int | None, role: str, flag: str) -> int:
    slots = cast(list[dict[str, object]], info["slots"])
    if chosen is None:
        usable = [s for s in slots if s["state"] == "saved"]
        if len(usable) != 1:
            raise SaveconvError(f"Choose {flag} N: {role} has {len(usable)} usable slots.")
        chosen = cast(int, usable[0]["index"])
        message = (
            f"Source slot {chosen} was chosen automatically."
            if role == "source"
            else f"Destination slot {chosen} is replaced in the new copy."
        )
        print(message, file=sys.stderr)
    if not 1 <= chosen <= len(slots):
        raise SaveconvError(f"Choose {flag} 1, 2 or 3 for the DS/SNES {role}.")
    selected = slots[chosen - 1]
    if selected["state"] != "saved":
        reason = (
            "empty" if selected["state"] == "empty" else "unusable (invalid checksum or record)"
        )
        raise SaveconvError(
            f"The {role} slot {chosen} is {reason}. Save again in the game, then choose {flag} N."
        )
    return chosen


def _version(args: argparse.Namespace, path: Path, slot: int, role: str) -> None:
    from saveconv.games.chrono_trigger.adapters import snes

    save = snes.SnesSaveAdapter().parse(path.read_bytes())
    data = save.slots[slot - 1].data
    readable = [
        v
        for v in ("usa", "japan")
        if not snes.names_have_unknown_bytes(snes.decode_slot_names(data, version=v))
    ]
    if len(readable) != 1:
        return
    detected = readable[0]
    if args.snes_version is not None and args.snes_version != detected:
        if role == "destination":
            return
        raise SaveconvError(
            f"The {role} names cannot be read using {args.snes_version}. "
            f"Choose --snes-version {detected}."
        )
    print(
        f"SNES names read fully only using {detected}; using --snes-version {detected}.",
        file=sys.stderr,
    )
    args.snes_version = detected


def prepare(args: argparse.Namespace) -> None:
    """Resolve direction, valid-slot defaults, output name and readable SNES encoding."""
    source, destination = Path(args.source), Path(args.destination)
    if is_steam(source) or is_steam(destination):
        _prepare_steam(args)
        return
    forward = len(source.read_bytes()) == 0x2000
    command = "snes-to-ds" if forward else "ds-to-snes"
    source_slot, destination_slot = _resolve_slots(args, source, destination)
    args.snes_slot, args.ds_slot = (
        (source_slot, destination_slot) if forward else (destination_slot, source_slot)
    )
    args.snes, args.ds = str(source), str(source)
    args.ds_template, args.snes_template = str(destination), str(destination)
    _version(
        args,
        source if forward else destination,
        args.snes_slot,
        "source" if forward else "destination",
    )
    _finish_defaults(args, source, destination, source_slot, forward)
    args.command = command
    print(f"Detected direction: {command}.", file=sys.stderr)


def _resolve_slots(
    args: argparse.Namespace,
    source: Path,
    destination: Path,
) -> tuple[int, int]:
    source_info = _inspect(source, args.snes_version or "usa", "source")
    destination_info = _inspect(destination, args.snes_version or "usa", "destination")
    if source_info["platform"] == destination_info["platform"]:
        raise SaveconvError("Choose a SNES save and a DS save to continue on.")
    return (
        _slot(source_info, args.source_slot, "source", "--source-slot"),
        _slot(destination_info, args.destination_slot, "destination", "--destination-slot"),
    )


def _finish_defaults(
    args: argparse.Namespace,
    source: Path,
    destination: Path,
    source_slot: int,
    forward: bool,
) -> None:
    if not forward and getattr(args, "out_format", None) is not None:
        raise SaveconvError("--out-format applies only to a DS destination.")
    if forward:
        _ds_version(args, source, destination)
    if not getattr(args, "unlock_new_game_plus", False):
        hint = completion_hint(source, source_slot, destination, args.snes_version or "usa")
        if hint:
            print(hint, file=sys.stderr)
    if args.keep_destination_story:
        args.target_profile = f"chrono_trigger.{'ds' if forward else 'snes'}.default"
    if args.out is None:
        args.out = str(destination.with_name(f"{destination.stem}-continued{destination.suffix}"))
        print(f"Output: {args.out}", file=sys.stderr)


def require_fresh(paths: list[Path | None], force: bool) -> None:
    """Protect existing saves, restoration files and reports before staging writes."""
    if force:
        return
    for path in paths:
        if path is not None and (path.exists() or path.is_symlink()):
            raise SaveconvError(
                f"Use a fresh output path; already exists: {path}. Use --force to replace it."
            )


def print_output_kind(report: ConversionReport, output: bytes, path: Path) -> None:
    if report.meta.target_format != "ds-raw" or len(output) < 0x8000:
        return
    from saveconv.games.chrono_trigger.adapters.ds_dsv import classify_dsv_candidate

    kind = "DeSmuME .dsv wrapped" if classify_dsv_candidate(output) == "valid_dsv" else "raw DS"
    print(f"Wrote a {kind} save to {path}.", file=sys.stderr)


def completion_hint(source: Path, slot: int, destination: Path, version: str) -> str | None:
    # Both callers have already inspected the selected inputs.
    source_info = _inspect(source, version, "source")
    destination_info = _inspect(destination, version, "destination")
    selected = cast(list[dict[str, object]], source_info["slots"])[slot - 1]
    if selected.get("completionProven") and not destination_info["titleNewGamePlusUnlocked"]:
        return (
            "New Game+ title unlock was not carried. Add --unlock-new-game-plus "
            "to carry the completed game's unlock."
        )
    return None


def _ds_version(args: argparse.Namespace, source: Path, destination: Path) -> None:
    if args.ds_version is not None:
        return
    from saveconv.games.chrono_trigger.adapters import ds, snes
    from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter, classify_dsv_candidate

    raw = destination.read_bytes()
    if classify_dsv_candidate(raw) == "valid_dsv":
        raw = DsDsvAdapter().unwrap(raw)
    data = ds.DsSaveAdapter().parse(raw).slots[cast(int, args.ds_slot) - 1].data
    language = int.from_bytes(data[0x2208:0x220C], "little")
    source_data = (
        snes.SnesSaveAdapter().parse(source.read_bytes()).slots[cast(int, args.snes_slot) - 1].data
    )
    names = snes.decode_slot_names(source_data, version=args.snes_version or "usa")
    if (
        language != 0
        and args.snes_version == "japan"
        and any(ord(char) > 127 for name in names for char in name)
    ):
        raise SaveconvError(
            "These names use kana. Choose --ds-version japan for Japanese DS, "
            "or --ds-version usa (also Europe) to keep the destination names."
        )
    args.ds_version = "japan" if language == 0 else "usa"
    label = {0: "Japanese", 1: "English", 3: "French"}.get(language, "unknown")
    if language in {0, 1, 3}:
        print(
            f"DS destination language: {label}; USA and Europe share the same name rules.",
            file=sys.stderr,
        )


def explain_failure(message: str) -> str:
    """Lead known conversion refusals with the action the player can take."""
    refusal = classify_refusal(message)
    if refusal["kind"] == "ds_only_area":
        return refusal["message"]
    if refusal["kind"] == "conversion":
        return refusal["message"]
    if refusal["kind"] == "damaged_bag":
        return refusal["message"] + " " + message.removeprefix(refusal["message"]).lstrip()
    if refusal["kind"] == "version":
        return refusal["message"] + " " + message
    return message + " " + refusal["message"] + " " + refusal["nextStep"]


def refusal_cause(report: ConversionReport) -> str | None:
    """Use the underlying planner finding rather than its campaign admission fallback."""
    if any("destination names cannot be read" in issue.message for issue in report.issues):
        return None
    bag_detail = "\n".join(issue.message for issue in report.issues)
    if count := damaged_bag_count(bag_detail):
        return damaged_bag_message(count) + "\n" + bag_detail
    for issue in report.issues:
        if issue.field == "canonical.techs" and "invalid or inconsistent" in issue.message:
            return "Technique data is inconsistent. Save again in the source game, then retry."
        if issue.field_group == "names" and "source names are not confirmed" in issue.message:
            return (
                "Some source names cannot be read. Check --snes-version usa or japan, "
                "then save again in the source game and retry."
            )
    return None


def is_steam(path: Path) -> bool:
    """Steam accepts a folder or a named manual/resume save file."""
    return path.is_dir() or re.fullmatch(r"save_\d\d\.bin", path.name) is not None


def _steam_manual_slot(path: Path, chosen: int | None, role: str) -> int:
    from saveconv.games.chrono_trigger.steam_common import slot_filename

    available = [
        index + 1 for index in range(20)
        if (path / slot_filename(index)).is_file()
    ] if path.is_dir() else [
        index + 1 for index in range(20) if path.name == slot_filename(index)
    ]
    if chosen is None:
        if len(available) != 1:
            raise SaveconvError(
                f"Choose --{role}-slot N: Steam {role} has {len(available)} manual slots. "
                "Resume save_03.bin cannot be selected."
            )
        chosen = available[0]
        print(f"Steam {role} manual slot {chosen} was chosen automatically.", file=sys.stderr)
    return chosen


def _prepare_steam(args: argparse.Namespace) -> None:
    """Resolve positional inputs without widening any Steam admission gate."""
    source, destination = Path(args.source), Path(args.destination)
    to_steam = is_steam(destination)
    if is_steam(source) and to_steam:
        raise SaveconvError("Choose saves from different platforms; both are Steam saves.")
    ds = source if to_steam else destination
    if len(ds.read_bytes()) == 0x2000:
        raise SaveconvError(
            "SNES <-> Steam requires two steps through a real DS save: "
            "convert SNES <-> DS first, then DS <-> Steam with --steam-exe PATH."
        )
    if args.steam_exe is None:
        raise SaveconvError("DS <-> Steam requires --steam-exe PATH to your own pinned executable.")
    if args.keep_destination_story or args.unlock_new_game_plus or args.out_format:
        raise SaveconvError(
            "Steam uses its bounded story conversion; keep-destination-story, title unlock "
            "and wrapper overrides are unavailable for this pair."
        )
    role = "source" if to_steam else "destination"
    args.ds_slot = _slot(_inspect(ds, "usa", role),
                         args.source_slot if to_steam else args.destination_slot,
                         role, f"--{role}-slot")
    steam = destination if to_steam else source
    role = "destination" if to_steam else "source"
    args.steam_slot = _steam_manual_slot(steam,
                                 args.destination_slot if to_steam else args.source_slot, role)
    args.ds, args.ds_template = str(ds), str(ds)
    args.steam, args.steam_template = str(steam), str(steam)
    args.command = "ds-to-steam" if to_steam else "steam-to-ds"
    args.sidecar = "off" if args.no_restoration_file else "auto"
    if args.out is None:
        output = destination.with_name(f"{destination.stem}-continued{destination.suffix}")
        # File-mode Steam templates still belong to a protected save-folder tree.
        for parent in destination.parents:
            if all((parent / name).exists() for name in ("meta.bin", "common.bin")):
                output = parent.parent / output.name
        args.out = str(output)
        print(f"Output: {args.out}", file=sys.stderr)
    print(f"Detected direction: {args.command}.", file=sys.stderr)
