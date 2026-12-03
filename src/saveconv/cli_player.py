"""Player-facing input defaults and explanations shared by the CLI entry points."""

from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal, cast

from saveconv.cli_sidecar import SidecarPaths, locate_sidecars
from saveconv.core.errors import SaveconvError
from saveconv.core.plans.report import ConversionReport
from saveconv.core.policies.mismatch_policy import (
    ConversionPolicy,
    LossyBehavior,
    SidecarMode,
    compatible_policy,
)
from saveconv.games.chrono_trigger.directions.ds_to_snes import DsToSnesDirection
from saveconv.games.chrono_trigger.directions.snes_to_ds import OutputWrapperMode, SnesToDsDirection
from saveconv.games.chrono_trigger.snes_japanese import SnesVersion
from saveconv.player_actions import cli_hints
from saveconv.player_refusals import (
    area_refusal as area_refusal,
)
from saveconv.player_refusals import (
    classify_refusal,
    same_platform_message,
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


@dataclass(frozen=True, slots=True)
class ConversionRequest:
    """Resolved inputs and options for a SNES/DS conversion."""

    direction: SnesToDsDirection | DsToSnesDirection
    source: Path
    destination: Path
    source_slot: int
    destination_slot: int
    output: Path
    report: Path | None
    policy: ConversionPolicy
    sidecars: SidecarPaths
    profile_id: str | None
    snes_version: SnesVersion | None
    snes_version_detected: bool
    ds_version: Literal["usa", "europe", "japan"] | None
    output_wrapper: OutputWrapperMode
    dry_run: bool
    force: bool
    unlock_new_game_plus: bool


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
            else f"Destination slot {chosen} was chosen automatically."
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


def _version(args: argparse.Namespace, path: Path, slot: int, role: str) -> bool:
    from saveconv.games.chrono_trigger.adapters import snes

    save = snes.SnesSaveAdapter().parse(path.read_bytes())
    data = save.slots[slot - 1].data
    readable = [
        v
        for v in ("usa", "japan")
        if not snes.names_have_unknown_bytes(snes.decode_slot_names(data, version=v))
    ]
    if len(readable) != 1:
        return False
    detected = readable[0]
    if args.snes_version is not None and args.snes_version != detected:
        if role == "destination":
            return False
        raise SaveconvError(
            f"The {role} names cannot be read using {args.snes_version}. "
            f"Choose --snes-version {detected}."
        )
    # The result says so (identity warning), for the command line and the page alike.
    automatic = args.snes_version is None
    args.snes_version = detected
    return automatic


def prepare(args: argparse.Namespace) -> ConversionRequest | None:
    """Resolve a SNES/DS conversion; return None after preparing ``args`` for a Steam pair."""
    source, destination = Path(args.source), Path(args.destination)
    if is_steam(source) or is_steam(destination):
        _prepare_steam(args)
        return None
    forward = len(source.read_bytes()) == 0x2000
    source_slot, destination_slot = _resolve_slots(args, source, destination)
    version_detected = (
        _version(args, source, source_slot, "source")
        if forward
        else _version(args, destination, destination_slot, "destination")
    )
    if not forward and args.out_format is not None:
        raise SaveconvError("--out-format applies only to a DS destination.")
    if forward:
        _ds_version(args, source, destination, source_slot, destination_slot)
    profile_id = None
    if args.keep_destination_story:
        profile_id = f"chrono_trigger.{'ds' if forward else 'snes'}.default"
    if args.out is None:
        args.out = str(destination.with_name(f"{destination.stem}-continued{destination.suffix}"))
    output = Path(args.out)
    report = Path(args.json_report) if args.json_report is not None else None
    direction = (
        SnesToDsDirection(snes_version=args.snes_version or "usa", ds_version=args.ds_version)
        if forward
        else DsToSnesDirection(snes_version=args.snes_version or "usa")
    )
    policy = _conversion_policy(args)
    sidecars = locate_sidecars(
        args, mode=policy.sidecar, source_path=source, output_path=output, dry_run=args.dry_run
    )
    return ConversionRequest(
        direction=direction,
        source=source,
        destination=destination,
        source_slot=source_slot - 1,
        destination_slot=destination_slot - 1,
        output=output,
        report=report,
        policy=policy,
        sidecars=sidecars,
        profile_id=profile_id,
        snes_version=args.snes_version,
        snes_version_detected=version_detected,
        ds_version=args.ds_version,
        output_wrapper=args.out_format or "match_input",
        dry_run=args.dry_run,
        force=args.force,
        unlock_new_game_plus=args.unlock_new_game_plus,
    )


def _resolve_slots(
    args: argparse.Namespace,
    source: Path,
    destination: Path,
) -> tuple[int, int]:
    source_info = _inspect(source, args.snes_version or "usa", "source")
    destination_info = _inspect(destination, args.snes_version or "usa", "destination")
    if source_info["platform"] == destination_info["platform"]:
        raise SaveconvError(same_platform_message(str(source_info["platform"])))
    print(
        f"Continuing your {str(source_info['platform']).upper()} save "
        f"on {str(destination_info['platform']).upper()}.",
        file=sys.stderr,
    )
    return (
        _slot(source_info, args.source_slot, "source", "--source-slot"),
        _slot(destination_info, args.destination_slot, "destination", "--destination-slot"),
    )


def _conversion_policy(args: argparse.Namespace) -> ConversionPolicy:
    """Use restoration support to enforce the player's strict-loss preference."""
    mode = SidecarMode.REQUIRED if args.strict else SidecarMode.AUTO
    return replace(
        compatible_policy(),
        sidecar=SidecarMode.OFF if args.no_restoration_file else mode,
        on_lossy=LossyBehavior.FAIL
        if args.strict and args.no_restoration_file
        else LossyBehavior.WARN,
    )


def require_fresh(paths: list[Path | None], force: bool) -> None:
    """Protect existing saves, restoration files and reports before staging writes."""
    if force:
        return
    for path in paths:
        if path is not None and os.path.lexists(path):
            raise SaveconvError(
                f"Use a fresh output path; already exists: {path}. Use --force to replace it."
            )


def _ds_version(
    args: argparse.Namespace, source: Path, destination: Path, source_slot: int, ds_slot: int
) -> None:
    if args.ds_version is not None:
        return
    from saveconv.games.chrono_trigger.adapters import ds, snes
    from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter, classify_dsv_candidate

    raw = destination.read_bytes()
    if classify_dsv_candidate(raw) == "valid_dsv":
        raw = DsDsvAdapter().unwrap(raw)
    data = ds.DsSaveAdapter().parse(raw).slots[ds_slot - 1].data
    language = int.from_bytes(data[0x2208:0x220C], "little")
    source_data = snes.SnesSaveAdapter().parse(source.read_bytes()).slots[source_slot - 1].data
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


def explain_failure(message: str) -> str:
    """Lead known conversion refusals with the action the player can take."""
    refusal = classify_refusal(message)
    if refusal["kind"] == "conversion":
        return re.sub(
            r"cannot apply conversion plan with error-level issues: (canonical\.[\w.\[\]]+: )?",
            "",
            message,
        )
    if refusal["kind"] in {
        "output_conflict",
    }:
        return message
    if refusal["kind"] == "ds_only_area":
        return refusal["message"]
    return " ".join([refusal["message"], refusal["nextStep"], *cli_hints(dict(refusal))])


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
            if report.meta.source_format == "ds-raw":
                return (
                    "The names in this DS save could not be read. "
                    "Save again in a supported DS game, then retry."
                )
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

    available = (
        [index + 1 for index in range(20) if (path / slot_filename(index)).is_file()]
        if path.is_dir()
        else [index + 1 for index in range(20) if path.name == slot_filename(index)]
    )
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
    args.ds_slot = _slot(
        _inspect(ds, "usa", role),
        args.source_slot if to_steam else args.destination_slot,
        role,
        f"--{role}-slot",
    )
    steam = destination if to_steam else source
    role = "destination" if to_steam else "source"
    args.steam_slot = _steam_manual_slot(
        steam, args.destination_slot if to_steam else args.source_slot, role
    )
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
    _announce_steam(to_steam)


def _announce_steam(to_steam: bool) -> None:
    source, destination = ("DS", "Steam") if to_steam else ("Steam", "DS")
    print(f"Continuing your {source} save on {destination}.", file=sys.stderr)
