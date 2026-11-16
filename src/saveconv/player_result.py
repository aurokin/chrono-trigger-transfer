"""Public result envelope shared by CLI reports and the browser engine.

The technical report is deliberately nested: player consumers need no planner or
policy knowledge. A missing fact is null rather than an inferred claim.
"""

from __future__ import annotations

from typing import Literal, cast

from saveconv import __version__
from saveconv.core.plans.report import ConversionReport
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter, classify_dsv_candidate
from saveconv.games.chrono_trigger.planners.title_unlock import completion_proofs
from saveconv.player_refusals import classify_refusal
from saveconv.player_summary import MOVE_LABELS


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
    used = report.sidecar_input
    restored = sum(item.status == "restored" for item in report.sidecar_restorations)
    captures = {item.field for item in report.sidecar_captures}
    losses = [
        {**loss, "restorable": loss["field"] in captures or (
            str(loss["field"]).startswith("native.inventory.arena.")
            and "native.steam_exact_return.slot_v1" in captures
        )}
        for loss in cast(list[dict[str, object]], summary["losses"])
    ]
    unlock = cast(dict[str, object], summary["newGamePlus"])
    return {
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
            "loadSlot": None if report.meta.target_slot is None else report.meta.target_slot + 1,
        },
        "moved": [
            {"kind": group, "what": MOVE_LABELS.get(group, group)}
            for group in cast(list[str], summary["transferred"])
        ],
        "kept": summary["kept"],
        "losses": losses,
        "warnings": [
            {"kind": "input_warning", **warning}
            for warning in cast(list[dict[str, object]], summary["warnings"])
        ],
        "notes": summary["notes"],
        "restorationFile": {
            "written": bool(report.sidecar_written),
            "used": {"file": used["path"], "restoredCount": restored}
            if used is not None and used["status"] == "applied"
            else None,
            "candidates": summary["restorationCandidates"],
            "note": summary["restorationNote"],
        },
        "newGamePlus": {
            "completionProven": facts.get("completionProven"),
            "titleUnlocked": bool(unlock["applied"]) or facts.get("titleUnlocked"),
            "carried": unlock["applied"],
            "text": unlock["reason"],
        },
        "refusal": None,
        "text": summary["text"],
        "technical": {**report.to_dict(), "playerSummary": summary},
    }


def refused_result(detail: str) -> dict[str, object]:
    """Return the same public fields for a refusal before a plan exists."""
    return {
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
