"""Shared player wording and summary construction for CLI and browser reports."""

from __future__ import annotations

import json
import re
from importlib.resources import files
from pathlib import Path
from typing import cast

from saveconv.cli_sidecar import SidecarInput
from saveconv.core.plans.report import ConversionReport

_ITEM_NAME = re.compile(r"(.+?) \(0x[0-9A-Fa-f]{4}\): ")
_NAMES_SHOWN = 12


def plain_loss(field: str) -> str:
    for key, message in (
        (
            "ds_history",
            "DS-only records and progress stay behind on SNES; the restoration file "
            "brings them back on the return to DS.",
        ),
        ("ds_only", "DS-only items cannot be used on SNES; keep the restoration file."),
        ("equipment", "Some equipment cannot be used on the destination platform."),
        ("names", "Names that cannot be represented were kept from the destination."),
        ("gold", "Gold was limited to the destination game's maximum."),
        ("save_count", "The save count was limited to the destination game's maximum."),
        ("timer", "Play time was limited to the destination game's maximum."),
        ("bag_order", "SNES bag order is retained in the restoration file."),
        ("party", "The destination's party was kept with its story."),
        ("inventory", "Some inventory values were adjusted for the destination game."),
    ):
        if key in field:
            return message
    return "A value was adjusted to fit the destination game; see the report for details."


def _plain_warning(warning: str) -> str:
    if "technique data is unusual in this save" in warning:
        return warning
    if "SNES name encoding defaults to USA" in warning:
        return "USA SNES is assumed; for Japanese Super Famicom, add --snes-version japan."
    for prefix, text in (
        (
            "Version check:",
            "A selected save has names outside the validated text formats. "
            "USA/Japan SNES and USA/Europe/Japan DS are validated; its region is unconfirmed.",
        ),
        (
            "No recorded world entrance for field map",
            "This save point has no recorded way out to the world map on DS; "
            "the DS keeps the destination's map position copies.",
        ),
        ("Experimental Cathedral checkpoint:", "This checkpoint transfer has limited validation."),
        ("Experimental cat/candy history:", "Only the tested cat and candy history transfers."),
        ("Experimental household transfer", "Some later household interactions are unverified."),
        ("Experimental Silver Points transfer:", "Only tested early fair saves transfer points."),
        ("Fair history bytes", "The destination keeps its fair history and trial choices."),
        (
            "active party membership differs",
            "The destination keeps its party members with its story.",
        ),
        (
            "Tech state retained because",
            "The destination keeps technique values to match its story.",
        ),
        (
            "New Game+ unlock skipped:",
            "The source shows no completed game; converted without the unlock.",
        ),
    ):
        if warning.startswith(prefix):
            return text
    for prefix, text in (
        (
            "Experimental DS/Steam:",
            "Steam transfer is limited to tested saves; unsupported locations are refused.",
        ),
        (
            "Experimental Steam/DS",
            "Steam transfer is limited to tested saves; unsupported locations are refused.",
        ),
        (
            "Completed D6 field admission",
            "Completed-game saves can carry New Game+ progress on this Steam trip.",
        ),
        ("DS glyph width", "Names use the destination game's text style."),
        ("Save lineage,", "The destination keeps its platform-only history and save records."),
        ("DS histories,", "The destination keeps its platform-only history and save records."),
    ):
        if warning.startswith(prefix):
            return text
    return warning


_HISTORY_LABELS = {
    "minimap": "DS map exploration",
    "area_registry": "DS visited areas",
    "music_history": "DS music history",
    "tech_registry": "DS technique collection",
    "item_registry": "DS item collection",
    "bestiary": "DS bestiary",
    "extras_unlocks": "DS Extras unlocks",
    "extras_endings": "DS endings history",
    "arena": "DS Arena monster and progress",
    "arena_clock": "DS Arena training times",
    "ds_areas": "DS bonus-dungeon progress",
    "ds_only_events": "DS-only events and playthrough cycle",
}


def capture_label(field: str) -> str:
    if field.startswith("canonical.ds_history."):
        return _HISTORY_LABELS.get(field.removeprefix("canonical.ds_history."), "DS-only history")
    if ".equipment." in field:
        character, part = field.removeprefix("canonical.characters.").split(".equipment.")
        return f"DS-only gear unequipped for the SNES: {character.title()}'s {part}"
    if field.startswith("canonical.progress.blackbird_stash["):
        return "DS-only gear in the Blackbird equipment stash"
    for prefix, label in (
        ("canonical.inventory.snes_", "SNES bag order"),
        ("canonical.names.", "Original names before text conversion"),
        ("canonical.resources.save_count", "The save count above the destination's maximum"),
        ("canonical.resources.gold", "Gold above the destination's maximum"),
        ("canonical.progress.timer", "Play time above the destination's maximum"),
    ):
        if field.startswith(prefix):
            return label
    return "Other values the destination cannot store (see the report)"


def restoration_contents(sidecar: dict[str, object]) -> list[str]:
    """Describe recorded captures only, including zero-valued cycle evidence."""

    captures = cast(list[dict[str, object]], sidecar["captures"])
    fields = [str(capture["field"]) for capture in captures]
    items = sum(field.startswith("canonical.inventory.ds_only[") for field in fields)
    held = [f"DS-only items: {items} {'entry' if items == 1 else 'entries'}"] if items else []
    held.extend(
        dict.fromkeys(
            capture_label(field)
            for field in fields
            if not field.startswith("canonical.inventory.ds_only[")
        )
    )
    return held


def _title_unlock_summary(report: dict[str, object], requested: bool) -> dict[str, object]:
    if not requested:
        return {"requested": False, "applied": False, "reason": "Not requested."}
    issues = cast(list[dict[str, object]], report["issues"])
    title_issues = [issue for issue in issues if issue["field_group"] == "title_unlock"]
    detail = str(title_issues[-1]["message"])
    writes = cast(list[dict[str, object]], report.get("file_writes", []))
    applied = any(write["planner"] == "title_unlock" for write in writes)
    if applied:
        reason = "The game was finished, so this file's title screen now offers New Game +."
    elif "already unlocked" in detail:
        reason = "This file's title screen already offers New Game +."
    else:
        reason = "the source shows no completed game; converted without the unlock"
    return {"requested": True, "applied": applied, "reason": reason, "detail": detail}


def _loss_kind(field: str) -> str:
    for key, kind in (
        ("ds_history.arena", "arena"),
        ("ds_history.ds_areas", "ds_areas"),
        ("ds_history", "ds_records"),
        ("ds_only", "ds_only_item"),
        ("equipment", "equipment"),
        ("blackbird_stash", "equipment"),
        ("names", "name_kept"),
        ("save_count", "save_count"),
        ("timer", "play_time"),
        ("bag_order", "bag_order"),
        ("snes_", "bag_order"),
        ("options", "settings_kept"),
        ("tech", "techs"),
        ("gold", "gold"),
        ("inventory", "inventory"),
        ("party", "party_kept"),
        ("story", "story_kept"),
    ):
        if key in field:
            return kind
    return "other"


def _loss_entry(loss: dict[str, object]) -> dict[str, object]:
    field, reason = str(loss["field"]), str(loss["reason"])
    result: dict[str, object] = {
        "kind": _loss_kind(field),
        "field": field,
        "what": plain_loss(field),
        "detail": reason,
        "captureFields": loss.get("capture_fields") or [field],
    }
    if "ds_history" in field:
        result["what"] = reason
    match = (
        re.search(r"\[0x([0-9A-Fa-f]+)\]", field)
        if field.startswith("canonical.inventory.")
        else None
    )
    value = loss.get("source_value")
    item = int(match[1], 16) if match else value if result["kind"] == "equipment" else None
    if isinstance(item, int):
        names = cast(
            dict[str, str],
            json.loads(
                files("saveconv.data").joinpath("item_names.json").read_text(encoding="utf-8")
            ),
        )
        count = value if isinstance(value, int) and result["kind"] != "equipment" else 1
        if isinstance(value, dict):
            count = cast(dict[str, object], value).get("count", 1)
        result["items"] = [
            {"id": item, "name": names.get(f"0x{item:04X}", "Unknown item"), "count": count}
        ]
    if result.get("detail") == result["what"]:
        result.pop("detail")
    return result


def kept_loss(loss: dict[str, object]) -> bool:
    return any(
        text in str(loss["reason"])
        for text in (
            "retained because",
            "preserved DS template story",
            "party membership",
        )
    ) or _loss_kind(str(loss["field"])) in {"party_kept", "story_kept"}


def kept_description(field: str) -> str:
    if "party" in field:
        return plain_loss(field)
    if "key_item" in field:
        return "The destination keeps its key items with its story."
    return "The destination keeps these technique values to match its story."


def _report_notes(report: dict[str, object]) -> list[str]:
    notes = list(cast(list[str], report["warnings"]))
    notes.extend(
        str(issue["message"])
        for issue in cast(list[dict[str, object]], report.get("issues", []))
        if issue["severity"] == "warning" and issue.get("classification") != "lossy"
    )
    return list(dict.fromkeys(notes))


def _kept_features(report: dict[str, object]) -> list[dict[str, object]]:
    entries: list[dict[str, object]] = [
        {"kind": "save_slots_kept", "what": "The destination keeps its other save slots."}
    ]
    meta = cast(dict[str, str], report["meta"])
    if meta["target_profile"].endswith(".default"):
        entries.append(
            {
                "kind": "story_kept",
                "what": "The destination keeps its story, location and available party.",
            }
        )
    for feature in cast(list[dict[str, object]], report.get("preserved_target_features", [])):
        field = str(feature["field"])
        if field.startswith("canonical.options"):
            what = "The destination keeps its button layout and platform-only settings."
        elif field == "canonical.ds_history":
            what = str(feature["reason"])
        elif field == "canonical.inventory.ds_only":
            what = (
                "The destination's DS-only bag items stay. DS-only equipment displaced "
                "by the incoming equipment moves to the bag."
            )
        else:
            continue
        entry = {
            "kind": _loss_kind(field),
            "field": field,
            "what": what,
            "detail": feature["reason"],
        }
        existing = next((e for e in entries if e["what"] == what), None)
        if field.startswith("canonical.options"):
            if existing is None:
                entries.append(
                    {"kind": "settings_kept", "what": what, "details": [feature["reason"]]}
                )
            else:
                cast(list[object], existing["details"]).append(feature["reason"])
        elif existing is None:
            if entry["what"] == entry["detail"]:
                entry.pop("detail")
            entries.append(entry)
    return entries


def _derived_notes(report: dict[str, object]) -> list[dict[str, str]]:
    return [
        {
            "kind": "ds_gates",
            "text": "DS bonus areas open as the shared story reaches "
            "the Black Omen. The destination keeps its bonus-area quest and chest progress.",
            "detail": str(entry["reason"]),
        }
        for entry in cast(list[dict[str, object]], report.get("assumptions", []))
        if str(entry["reason"]).startswith("DS unlock rule:")
    ]


def summarize(
    report: dict[str, object],
    unlock: bool,
    version_warnings: dict[str, dict[str, object]] | None = None,
) -> dict[str, object]:
    outcome = cast(dict[str, object], report["outcome_summary"])
    sidecar = cast(dict[str, object], report["sidecar"])
    used = cast(dict[str, object] | None, sidecar["input"])
    losses = cast(list[dict[str, object]], report["losses"])
    warnings = _report_notes(report)
    # The title unlock is reported through newGamePlus, not as moved playthrough state.
    transferred = [g for g in cast(list[str], outcome["transferred"]) if g != "title_unlock"]
    meta = cast(dict[str, str], report["meta"])
    if meta["target_profile"].endswith(".campaign"):
        transferred.append("story")
    kept_names = any("names" in str(loss["field"]) for loss in losses)
    if kept_names:
        transferred = [group for group in transferred if group != "names"]
    return {
        "keptNames": kept_names,
        "keptDestinationStory": meta["target_profile"].endswith(".default"),
        "restorationNote": "No restoration file was used." if used is None else None,
        "transferred": transferred,
        "losses": [_loss_entry(loss) for loss in losses if not kept_loss(loss)],
        "kept": [
            *_kept_features(report),
            *[
                {
                    **_loss_entry(loss),
                    "what": kept_description(str(loss["field"])),
                }
                for loss in losses
                if kept_loss(loss)
            ],
        ],
        "notes": _derived_notes(report),
        "warnings": [
            {
                "text": _plain_warning(warning),
                "detail": warning,
                **(version_warnings or {}).get(warning, {}),
            }
            for warning in warnings
            if not warning.startswith("Campaign story transport:")
        ],
        "sidecarHolds": restoration_contents(sidecar) if report.get("sidecar_written") else [],
        "newGamePlus": _title_unlock_summary(report, unlock),
        "sidecarUsed": {"status": "none", "reason": "No restoration file was supplied."}
        if used is None
        else {
            "status": used["status"],
            "reason": used["reason"] or "The restoration file matched this return trip.",
        },
    }


def loss_lines(report: ConversionReport) -> list[str]:
    """One line per kind of loss; item losses list the item names the report carries."""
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
        else:
            lines.append(f"Loss: {what.rstrip('.')}.")
    return lines


def kept_line(report: ConversionReport, restored: bool) -> str:
    """What the destination save keeps, in the words the page uses."""
    kept = ["its button layout and platform-only settings", "its other save slots"]
    if report.meta.target_format == "ds-raw" and not restored:
        kept.insert(0, "its DS-only content (Arena, Lost Sanctum, Extras)")
    if report.meta.target_profile.endswith(".default"):
        kept.insert(0, "its story, location and available party")
    return f"Kept from the destination: {', '.join(kept)}."


MOVE_LABELS = {
    "resources": "gold and save counts",
    "characters": "character stats",
    "progress": "play time",
    "story": "story and location",
    "techs": "techniques",
    "campaign_story": "story and location",
    "options": "battle and message settings",
    "native": "shared story and inventory",
}


def player_summary(
    report: ConversionReport,
    restoration: SidecarInput,
    dry_run: bool,
    enabled: bool,
    summary: dict[str, object],
) -> str:
    """Explain the report's actual moves, losses and destination preservation."""
    outcome = report.to_dict()["outcome_summary"]
    assert isinstance(outcome, dict)
    groups = [g for g in cast(list[str], outcome["transferred"]) if g != "title_unlock"]
    if any("names" in loss.field for loss in report.losses):
        groups = [group for group in groups if group != "names"]
    moved = ", ".join(MOVE_LABELS.get(group, group) for group in groups) or "no values"
    if report.meta.target_profile.endswith(".campaign"):
        moved += ", story and location"
    used = restoration.report
    applied = enabled and used is not None and used["status"] == "applied"
    lines = [
        f"{'Preview' if dry_run else 'Moved'}: {moved}.",
        kept_line(report, applied),
        *loss_lines(report),
    ]
    if not enabled:
        lines.append("Restoration files were ignored (--no-restoration-file).")
    elif used is None:
        lines.append(
            "No restoration file from an earlier conversion was found beside the source, so "
            "this is treated as a first trip. If this save came from the other version "
            "before, convert again with --restoration-file PATH."
        )
    elif applied:
        restored = sum(item.status == "restored" for item in report.sidecar_restorations)
        noun = "value" if restored == 1 else "values"
        lines.append(
            f"Restoration file used: {Path(str(used['path'])).name}; {restored} {noun} restored."
        )
    else:
        lines.append(f"Restoration file found but ignored: {used['reason']}")
    lines.extend(_warning_lines(summary))
    lines.append(_load_instruction(report, dry_run))
    return "\n".join(lines)


def build_player_summary(
    report: ConversionReport, restoration: SidecarInput, preview: bool, enabled: bool = True
) -> dict[str, object]:
    """Build the player payload once, retaining detailed diagnostics separately."""
    requested = any(issue.field_group == "title_unlock" for issue in report.issues)
    summary = summarize(report.to_dict(), requested)
    text = player_summary(report, restoration, preview, enabled, summary)
    title = cast(dict[str, object], summary["newGamePlus"])
    if requested:
        text = str(title["reason"]) + "\n" + text
    return {
        **summary,
        "text": text,
        "restorationCandidates": list(restoration.candidates),
    }


def _warning_lines(notes: dict[str, object]) -> list[str]:
    return list(
        dict.fromkeys(
            f"Note: {w['text']}" for w in cast(list[dict[str, object]], notes["warnings"])
        )
    )


def _load_instruction(report: ConversionReport, preview: bool) -> str:
    prefix = (
        "Preview only: no files written. Run again without --preview, then load slot "
        if preview
        else "Load slot "
    )
    return (
        prefix + f"{(report.meta.target_slot or 0) + 1}; "
        "check your party and inventory, then save and reload in game."
    )
