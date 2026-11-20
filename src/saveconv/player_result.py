"""Public result envelope shared by CLI reports and the browser engine.

The technical report is deliberately nested: player consumers need no planner or
policy knowledge. A missing fact is null rather than an inferred claim.
"""

from __future__ import annotations

import re
from pathlib import PurePosixPath, PureWindowsPath
from typing import Literal, cast, get_args

from saveconv import __version__
from saveconv.core.plans.report import ConversionReport
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter, classify_dsv_candidate
from saveconv.games.chrono_trigger.planners.title_unlock import completion_proofs
from saveconv.player_refusals import classify_refusal
from saveconv.player_summary import MOVE_LABELS, load_instruction

# All public `kind` values, including refusals. New values must be added here.
PlayerKind = Literal[
    "names",
    "resources",
    "party",
    "characters",
    "inventory",
    "progress",
    "techs",
    "options",
    "story",
    "campaign_story",
    "native",
    "arena",
    "ds_areas",
    "ds_records",
    "ds_only_item",
    "equipment",
    "name_kept",
    "save_count",
    "play_time",
    "gold",
    "bag_order",
    "party_kept",
    "story_kept",
    "settings_kept",
    "other",
    "input_warning",
    "ds_gates",
    "ds_only_area",
    "damaged_bag",
    "restoration_file",
    "same_platform",
    "output_exists",
    "empty_slot",
    "invalid_slot",
    "save_point",
    "story_position",
    "save_record",
    "wrapper",
    "steam_gate",
    "techniques",
    "version",
    "conversion",
    "output_conflict",
    "strict_loss",
    "save_slots_kept",
]
PLAYER_KINDS = get_args(PlayerKind)


def portable(value: object) -> object:
    """Keep relative player paths; absolute paths disclose only the filename."""
    if isinstance(value, str):
        if PurePosixPath(value).is_absolute() or PureWindowsPath(value).is_absolute():
            return value.replace("\\", "/").rsplit("/", 1)[-1]
        return re.sub(r"(?<![\w.:/])/(?:[^\s;(),]+/)+([^\s;(),]+)", r"\1", value)
    if isinstance(value, dict):
        return {str(k): portable(v) for k, v in cast(dict[str, object], value).items()}
    if isinstance(value, list):
        return [portable(v) for v in cast(list[object], value)]
    return value


def _entries(entries: list[dict[str, object]]) -> list[dict[str, object]]:
    """Group player entries; retain per-field diagnostics only under technical."""
    result: list[dict[str, object]] = []
    for entry in entries:
        clean = {k: v for k, v in entry.items() if k in {"kind", "what", "items", "restorable"}}
        match = next(
            (
                r
                for r in result
                if all(r.get(k) == clean.get(k) for k in ("kind", "what", "restorable"))
            ),
            None,
        )
        if match is None:
            result.append(
                {
                    **clean,
                    **(
                        {"items": [dict(i) for i in cast(list[dict[str, object]], clean["items"])]}
                        if "items" in clean
                        else {}
                    ),
                }
            )
        elif "items" in clean:
            items = cast(list[object], match.setdefault("items", []))
            for item in cast(list[dict[str, object]], clean["items"]):
                existing = next(
                    (i for i in cast(list[dict[str, object]], items) if i["id"] == item["id"]), None
                )
                if existing is None:
                    items.append(dict(item))
                else:
                    existing["count"] = cast(int, existing["count"]) + cast(int, item["count"])
    return result


def _file(report: ConversionReport, source: bool) -> dict[str, object]:
    provenance = report.source_file if source else report.template_file
    fmt = report.meta.source_format if source else report.meta.target_format
    slot = report.meta.source_slot if source else report.meta.target_slot
    return {
        "file": None if provenance is None else provenance.path,
        "platform": ("steam" if fmt.startswith("steam") else fmt.removesuffix("-raw")),
        "version": None,
        "slot": None if slot is None else slot + 1,
    }


def input_facts(
    source: bytes,
    destination: bytes,
    report: ConversionReport,
    snes_version: str,
    ds_version: str | None,
    output_wrapper: str = "match_input",
) -> dict[str, object]:
    """Record inspected facts from the exact selected inputs, before any write."""

    def normalized(raw: bytes) -> bytes:
        return DsDsvAdapter().unwrap(raw) if classify_dsv_candidate(raw) == "valid_dsv" else raw

    destination_wrapper = "dsv" if classify_dsv_candidate(destination) == "valid_dsv" else "raw"
    source, destination = normalized(source), normalized(destination)
    fmt: Literal["ds-raw", "snes-raw"] = (
        "ds-raw" if report.meta.source_format == "ds-raw" else "snes-raw"
    )
    slot = report.meta.source_slot
    assert slot is not None
    source_save = (
        ds.DsSaveAdapter().parse(source)
        if fmt == "ds-raw"
        else snes.SnesSaveAdapter().parse(source)
    )
    target_offset = 0x7859 if report.meta.target_format == "ds-raw" else 0x1FE2
    return {
        "sourceVersion": snes_version if fmt == "snes-raw" else ds_version,
        "destinationVersion": ds_version if fmt == "snes-raw" else snes_version,
        "completionProven": bool(completion_proofs(source, source_save.slots[slot].data, fmt)),
        "titleUnlocked": bool(destination[target_offset]),
        "outputFormat": destination_wrapper if output_wrapper == "match_input" else output_wrapper,
    }


def output_message(
    report: ConversionReport, preview: bool, output_file: str | None, output_format: str
) -> str:
    label = (
        "DeSmuME .dsv save"
        if output_format == "dsv"
        else "raw DS save"
        if report.meta.target_format == "ds-raw"
        else "SNES save"
        if report.meta.target_format == "snes-raw"
        else "Steam save"
    )
    output_line = (
        f"Would write {output_file} ({label})." if preview else f"Wrote {output_file} ({label})."
    )
    if report.sidecar_written:
        output_line += (
            f"\nRestoration file written: {report.sidecar_output_path} "
            "(it holds what this version cannot store, for the return trip)."
        )
    return output_line


def restorable_losses(
    report: ConversionReport, summary: dict[str, object]
) -> list[dict[str, object]]:
    captures = {item.field for item in report.sidecar_captures}
    return [
        {
            **loss,
            "restorable": all(field in captures for field in cast(list[str], loss["captureFields"]))
            or (
                str(loss["field"]).startswith("native.inventory.arena.")
                and "native.steam_exact_return.slot_v1" in captures
            ),
        }
        for loss in cast(list[dict[str, object]], summary["losses"])
    ]


def restoration_actions(
    used: object | None, summary: dict[str, object]
) -> list[dict[str, object]]:
    if not summary["restorationEnabled"]:
        return [{"kind": "enable_restoration_files"}]
    return (
        [{"kind": "add_restoration_file", "candidates": summary["restorationCandidates"]}]
        if used is None
        else []
    )


def _restoration_result(report: ConversionReport, summary: dict[str, object]) -> dict[str, object]:
    used = report.sidecar_input
    restored = sum(item.status == "restored" for item in report.sidecar_restorations)
    return {
        "written": bool(report.sidecar_written),
        "used": {"file": used["path"], "restoredCount": restored}
        if used is not None and used["status"] == "applied"
        else None,
        "candidates": summary["restorationCandidates"],
        "note": summary["restorationNote"],
        "actions": restoration_actions(used, summary),
    }


def _warning_subject(text: str, report: ConversionReport) -> str | None:
    """Name the file a warning is about, when it is about one file."""
    if "technique data is unusual" in text:
        return "source"
    if "USA SNES is assumed" in text or text.startswith("The names in this save read only"):
        return "source" if _file(report, True)["platform"] == "snes" else "destination"
    if text.startswith("The destination keeps"):
        return "destination"
    return None


def build_result(
    report: ConversionReport,
    summary: dict[str, object],
    preview: bool,
    output_file: str | None,
    output_format: str,
    facts: dict[str, object] | None = None,
) -> dict[str, object]:
    """Publish one summary while keeping the complete diagnostic report available."""
    facts = facts or {}
    losses = restorable_losses(report, summary)
    unlock = cast(dict[str, object], summary["newGamePlus"])
    title_text = unlock["reason"]
    offer_unlock = bool(
        facts.get("completionProven") and not facts.get("titleUnlocked") and not unlock["requested"]
    )
    if offer_unlock:
        title_text = (
            "New Game+ title unlock was not carried. You can carry the completed game's unlock."
        )
    text = output_message(report, preview, output_file, output_format) + "\n" + str(summary["text"])
    if title_text != "Not requested." and str(title_text) not in text:
        text = str(title_text) + "\n" + text
    return cast(
        dict[str, object],
        portable(
            {
                "tool": {"name": "ct-convert", "version": __version__},
                "status": "preview" if preview else "converted",
                "direction": str(_file(report, True)["platform"])
                + "-to-"
                + str(_file(report, False)["platform"]),
                "source": {**_file(report, True), "version": facts.get("sourceVersion")},
                "destination": {**_file(report, False), "version": facts.get("destinationVersion")},
                "output": {
                    "file": output_file,
                    "format": output_format,
                    "loadSlot": None
                    if report.meta.target_slot is None
                    else report.meta.target_slot + 1,
                    "loadInstruction": load_instruction(report),
                },
                "moved": [
                    {"kind": group, "what": MOVE_LABELS.get(group, group)}
                    for group in cast(list[str], summary["transferred"])
                ],
                "kept": _entries(cast(list[dict[str, object]], summary["kept"])),
                "losses": _entries(losses),
                "actions": [{"kind": "run_without_preview"}] if preview else [],
                "warnings": [
                    {
                        "kind": "input_warning",
                        "text": warning["text"],
                        "subject": _warning_subject(str(warning["text"]), report),
                        "actions": [{"kind": "choose_snes_version", "value": "japan"}]
                        if "USA SNES is assumed" in str(warning["text"])
                        else [],
                    }
                    for warning in cast(list[dict[str, object]], summary["warnings"])
                ],
                "notes": [
                    {"kind": n["kind"], "text": n["text"]}
                    for n in cast(list[dict[str, object]], summary["notes"])
                ],
                "restorationFile": _restoration_result(report, summary),
                "newGamePlus": {
                    "completionProven": facts.get("completionProven"),
                    "titleUnlocked": bool(unlock["applied"]) or facts.get("titleUnlocked"),
                    "carried": unlock["applied"],
                    "text": title_text,
                    "actions": [{"kind": "enable_new_game_plus_unlock"}] if offer_unlock else [],
                },
                "refusal": None,
                "text": text,
                "technical": {**report.to_dict(), "playerSummary": summary},
            }
        ),
    )


def refused_result(detail: str) -> dict[str, object]:
    """Return the same public fields for a refusal before a plan exists."""
    return cast(
        dict[str, object],
        portable(
            {
                "tool": {"name": "ct-convert", "version": __version__},
                "status": "refused",
                "direction": None,
                "source": None,
                "destination": None,
                "output": None,
                "moved": [],
                "kept": [],
                "losses": [],
                "warnings": [],
                "notes": [],
                "restorationFile": {"written": False, "used": None, "candidates": [], "note": None},
                "newGamePlus": {
                    "completionProven": None,
                    "titleUnlocked": None,
                    "carried": False,
                    "text": None,
                },
                "refusal": classify_refusal(detail),
                "technical": {"detail": detail},
            }
        ),
    )
