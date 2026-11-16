"""Player-facing input defaults and explanations shared by the CLI entry points."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Literal, cast

from saveconv.cli_sidecar import SidecarInput
from saveconv.core.errors import SaveconvError
from saveconv.core.plans.report import ConversionReport

PLAYER_COMMANDS = {"convert", "snes-to-ds", "ds-to-snes"}
# Item losses lead with "Name (0xID): "; list a readable number of names per line.
_ITEM_NAME = re.compile(r"(.+?) \(0x[0-9A-Fa-f]{4}\): ")
_NAMES_SHOWN = 12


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
    if save.checksum_status.expected[slot - 1] != save.checksum_status.actual[slot - 1]:
        return
    data = save.slots[slot - 1].data
    if snes.is_empty_slot(data):
        return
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
    auto = args.command == "convert"
    if auto:
        source, destination = Path(args.source), Path(args.destination)
    elif args.command == "snes-to-ds":
        source, destination = Path(args.snes), Path(args.ds_template)
    else:
        source, destination = Path(args.ds), Path(args.snes_template)
    forward = len(source.read_bytes()) == 0x2000
    command = "snes-to-ds" if forward else "ds-to-snes"
    if not auto and args.command != command:
        _inspect(source, args.snes_version or "usa", "source")
        platform = "SNES" if forward else "DS"
        raise SaveconvError(f"This looks like a {platform} save; use {command}.")
    source_slot, destination_slot = _resolve_slots(args, source, destination, forward, auto)
    if not forward:
        _validate_ds_source(source)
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
    if auto:
        args.command = command
        print(f"Detected direction: {command}.", file=sys.stderr)


def _resolve_slots(
    args: argparse.Namespace,
    source: Path,
    destination: Path,
    forward: bool,
    auto: bool,
) -> tuple[int, int]:
    source_flag, destination_flag = (
        ("--snes-slot", "--ds-slot") if forward else ("--ds-slot", "--snes-slot")
    )
    source_slot = args.source_slot if auto else getattr(args, source_flag[2:].replace("-", "_"))
    destination_slot = (
        args.destination_slot if auto else getattr(args, destination_flag[2:].replace("-", "_"))
    )
    if auto:
        source_flag, destination_flag = "--source-slot", "--destination-slot"
    if auto or source_slot is None or destination_slot is None:
        source_info = _inspect(source, args.snes_version or "usa", "source")
        destination_info = _inspect(destination, args.snes_version or "usa", "destination")
        if source_info["platform"] == destination_info["platform"]:
            raise SaveconvError("Choose a SNES save and a DS save to continue on.")
        source_slot = _slot(source_info, source_slot, "source", source_flag)
        destination_slot = _slot(
            destination_info, destination_slot, "destination", destination_flag
        )
    return source_slot, destination_slot


def _finish_defaults(
    args: argparse.Namespace,
    source: Path,
    destination: Path,
    source_slot: int,
    forward: bool,
) -> None:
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


def _loss_lines(report: ConversionReport) -> list[str]:
    """One line per kind of loss; item losses list the item names the report carries."""
    from saveconv.web import kept_description, kept_loss, plain_loss

    grouped: dict[str, list[str]] = {}
    for loss in report.losses:
        if kept_loss({"field": loss.field, "reason": loss.reason}):
            grouped.setdefault(kept_description(loss.field), [])
            continue
        what = loss.reason if "ds_history" in loss.field else plain_loss(loss.field)
        grouped.setdefault(what, []).append(loss.reason)
    lines: list[str] = []
    for what, reasons in grouped.items():
        if not reasons:
            lines.append(f"Kept: {what}")
            continue
        names = [match[1] for reason in reasons if (match := _ITEM_NAME.match(reason))]
        if names and len(names) == len(reasons):
            shown = ", ".join(names[:_NAMES_SHOWN])
            more = f" and {len(names) - _NAMES_SHOWN} more" if len(names) > _NAMES_SHOWN else ""
            lines.append(f"Loss: {what} Items: {shown}{more}.")
        elif reasons == [what]:
            lines.append(f"Loss: {what}.")
        elif len(reasons) == 1:
            lines.append(f"Loss: {what} ({reasons[0]})")
        else:
            lines.append(f"Loss: {what} ({len(reasons)} values; details are in the report)")
    return lines


def _kept_line(report: ConversionReport, restored: bool) -> str:
    """What the destination save keeps, in the words the page uses."""
    kept = ["its button layout and platform-only settings", "its other save slots"]
    if report.meta.target_format == "ds-raw" and not restored:
        kept.insert(0, "its DS-only content (Arena, Lost Sanctum, Extras)")
    if report.meta.target_profile.endswith(".default"):
        kept.insert(0, "its story, location and available party")
    return f"Kept from the destination: {', '.join(kept)}."


def player_summary(
    report: ConversionReport,
    restoration: SidecarInput,
    dry_run: bool,
    enabled: bool = True,
) -> str:
    """Explain the report's actual moves, losses and destination preservation."""
    outcome = report.to_dict()["outcome_summary"]
    assert isinstance(outcome, dict)
    labels = {
        "resources": "gold and save counts",
        "characters": "character stats",
        "progress": "play time",
        "techs": "techniques",
        "campaign_story": "story and location",
        "options": "battle and message settings",
    }
    groups = cast(list[str], outcome["transferred"])
    if any("names" in loss.field for loss in report.losses):
        groups = [group for group in groups if group != "names"]
    moved = ", ".join(labels.get(group, group) for group in groups) or "no values"
    if report.meta.target_profile.endswith(".campaign"):
        moved += ", story and location"
    used = restoration.report
    applied = enabled and used is not None and used["status"] == "applied"
    lines = [
        f"{'Preview' if dry_run else 'Moved'}: {moved}.",
        _kept_line(report, applied),
        *_loss_lines(report),
    ]
    if not enabled:
        lines.append("Restoration files were ignored (--sidecar off).")
    elif used is None:
        lines.append(
            "No restoration file from an earlier conversion was found beside the source, so "
            "this is treated as a first trip. If this save came from the other version "
            "before, convert again with --sidecar-in PATH."
        )
    elif applied:
        restored = sum(item.status == "restored" for item in report.sidecar_restorations)
        lines.append(f"Restoration file used: {used['path']}; {restored} values restored.")
    else:
        lines.append(f"Restoration file found but ignored: {used['reason']}")
    lines.append(
        f"Load slot {(report.meta.target_slot or 0) + 1}; "
        "check your party and inventory, then save and reload in game."
    )
    lines.extend(_issue_notes(report))
    return "\n".join(lines)


def _issue_notes(report: ConversionReport) -> list[str]:
    return [
        f"Note: {issue.message}"
        for issue in report.issues
        if issue.severity == "warning"
        and issue.classification != "lossy"
        and issue.field_group != "title_unlock"
    ]


def _validate_ds_source(source: Path) -> None:
    from saveconv.games.chrono_trigger.adapters.ds_dsv import (
        DsDsvAdapter,
        classify_dsv_candidate,
    )

    raw = source.read_bytes()
    candidate = classify_dsv_candidate(raw)
    if candidate == "valid_dsv":
        DsDsvAdapter().unwrap(raw)
    elif candidate == "ambiguous_dsv_candidate" or source.suffix.lower() == ".dsv":
        raise SaveconvError("The DeSmuME wrapper is malformed. Export a raw save first.")


def print_output_kind(report: ConversionReport, output: bytes, path: Path) -> None:
    if report.meta.target_format != "ds-raw" or len(output) < 0x8000:
        return
    from saveconv.games.chrono_trigger.adapters.ds_dsv import classify_dsv_candidate

    kind = "DeSmuME .dsv wrapped" if classify_dsv_candidate(output) == "valid_dsv" else "raw DS"
    print(f"Wrote a {kind} save to {path}.", file=sys.stderr)


def completion_hint(source: Path, slot: int, destination: Path, version: str) -> str | None:
    try:
        source_info = _inspect(source, version, "source")
        destination_info = _inspect(destination, version, "destination")
    except SaveconvError:
        return None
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
    if (
        snes.is_empty_slot(source_data)
        or not any(data)
        or (data[ds.SLOT_MARKER_OFFSET : ds.RECORD_LENGTH_OFFSET] == ds.UNUSED_SLOT_MARKER_BYTES)
    ):
        args.ds_version = "usa"
        return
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


def area_refusal(message: str) -> str | None:
    """Keep the actionable DS-only-area instruction ahead of save-point hints."""
    area = re.search(r"This save was made inside a DS-only area [^.]*\.[^.]*\.", message)
    return area[0] if area else None


def damaged_bag_count(message: str) -> int:
    # Planner errors can repeat an entry in admission and inventory diagnostics.
    return len(set(re.findall(r"([^()]+ inventory [^()]+): requires a nonzero ID", message)))


def damaged_bag_message(count: int) -> str:
    return (
        f"The item bag in this save is damaged: {count} entries have a missing item "
        "or a quantity outside 1-99. The game itself does not produce this."
    )


def restoration_reason(detail: str) -> str:
    """Explain binding failures without paths, schema names or CLI instructions."""
    if "sidecar describes a " in detail or "sidecar restores " in detail:
        return "It belongs to the other conversion direction."
    if any(
        key in detail
        for key in (
            "exported slot",
            "continuation of the export",
            "written for game",
        )
    ):
        return "It belongs to a different save or slot."
    if "lineage" in detail:
        return "Its play history could not be matched to this save."
    return "It is not a readable restoration file from this converter."


def explain_failure(message: str) -> str:
    """Lead known conversion refusals with the action the player can take."""
    area = area_refusal(message)
    if area:
        return area
    count = damaged_bag_count(message)
    if count:
        return damaged_bag_message(count) + " " + message
    if "Restoration file " in message and "cannot be used:" in message:
        return restoration_reason(message) + " " + message
    message = re.sub(
        r"cannot apply conversion plan with error-level issues: (canonical\.[\w.\[\]]+: )?",
        "",
        message,
    )
    if "checksum" in message.lower():
        detail = message.replace("target", "destination")
        return f"{detail}. Save again in the game, then retry with that save."
    if "tech" in message.lower() and ("inconsistent" in message or "invalid" in message):
        return (
            "Technique data is inconsistent. Save again in the source game, then retry. "
            + re.sub(r" \(to keep the template's story[^)]*\)", "", message)
        )
    if "save point" in message.lower():
        return "Save on the world map or at an in-game save point, then retry. " + message
    if "name" in message.lower() and "Campaign story" in message:
        return (
            "Some names cannot be read. Check --snes-version usa or japan and use a supported "
            "in-game save. " + re.sub(r" \(to keep the template's story[^)]*\)", "", message)
        )
    return message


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
