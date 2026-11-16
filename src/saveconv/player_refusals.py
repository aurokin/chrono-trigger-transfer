"""One classification and actionable explanation for player conversion refusals."""

from __future__ import annotations

import re
from typing import TypedDict


class Refusal(TypedDict):
    kind: str
    message: str
    nextStep: str


def area_refusal(message: str) -> str | None:
    """Keep the actionable DS-only-area instruction ahead of save-point hints."""
    area = re.search(r"This save was made inside a DS-only area [^.]*\.[^.]*\.", message)
    return area[0] if area else None


def damaged_bag_count(message: str) -> int:
    # Planner errors can repeat an entry in admission and inventory diagnostics.
    # Ordinary admission diagnostics can be long; do not run the bag matcher on them.
    entries = (
        len(set(re.findall(r"([^()]+ inventory [^()]+): requires a nonzero ID", message)))
        if "requires a nonzero ID" in message
        else 0
    )
    stated = re.search(r"The item bag in this save is damaged: (\d+) entries", message)
    return entries or (int(stated[1]) if stated else 0)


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


def same_platform_message(platform: str) -> str:
    return (
        f"Both files are {platform.upper()} saves. "
        "Choose one SNES save and one DS save (or a Steam save with --steam-exe)."
    )


def classify_refusal(detail: str) -> Refusal:
    """Classify the underlying failure before considering incidental name warnings."""
    detail = detail.strip()
    area = area_refusal(detail)
    if area:
        return {
            "kind": "ds_only_area",
            "message": area,
            "nextStep": (
                "Leave the DS-only area and save on the world map or at another save point."
            ),
        }
    count = damaged_bag_count(detail)
    if count:
        return {
            "kind": "damaged_bag",
            "message": damaged_bag_message(count),
            "nextStep": "Use an undamaged in-game save.",
        }
    choice = _choice_refusal(detail)
    if choice is not None:
        return choice
    lower = detail.lower()
    for keys, kind, message, action in (
        (
            ("sidecar", "restoration file"),
            "restoration_file",
            "The restoration file could not be used. " + restoration_reason(detail),
            "Choose the restoration file from this save's earlier conversion.",
        ),
        (
            ("different platforms", "choose a snes save and a ds save"),
            "same_platform",
            "Choose one SNES save and one DS save (or a Steam save with --steam-exe).",
            "Choose a file from another platform.",
        ),
        (
            ("already exists",),
            "output_exists",
            "The output already exists.",
            "Choose a fresh output path or use --force to replace it.",
        ),
        (
            ("empty/unused", "is empty"),
            "empty_slot",
            "The selected slot is empty.",
            "Choose a slot saved in the game.",
        ),
        (
            ("checksum", "unusable", "slot from", "usable slots"),
            "invalid_slot",
            "No usable save in this slot (never saved, or unreadable).",
            "Save again in the game, then choose a saved slot.",
        ),
        (
            ("save point",),
            "save_point",
            "Save on the world map or at an in-game save point before converting.",
            "Save on the world map or at an in-game save point, then retry.",
        ),
        (
            ("story counter", "past the corpus evidence"),
            "story_position",
            "This story position is beyond the supported campaign.",
            "Choose a supported campaign save.",
        ),
        (
            ("marker", "not a supported chrono trigger battery save"),
            "save_record",
            "This file does not contain a recognized Chrono Trigger save record.",
            "Choose a complete in-game battery save.",
        ),
        (
            ("wrapper", "raw battery save"),
            "wrapper",
            "Export a raw battery save from the emulator before converting.",
            "Export a complete raw battery save.",
        ),
        (
            ("steam",),
            "steam_gate",
            detail,
            (
                "Use a real DS save for the intermediate trip and provide "
                "--steam-exe PATH for Steam conversions."
            ),
        ),
    ):
        if any(key in lower for key in keys):
            return {"kind": kind, "message": message, "nextStep": action}
    if "tech" in lower and ("inconsistent" in lower or "invalid" in lower):
        return {
            "kind": "techniques",
            "message": "Technique data is inconsistent. Save again in the source game, then retry.",
            "nextStep": "Save again in the source game, then retry.",
        }
    if "name" in lower:
        return {
            "kind": "version",
            "message": (
                "Some names cannot be read. Check --snes-version usa or japan "
                "and use a supported in-game save."
            ),
            "nextStep": "Choose the version matching your game, then retry.",
        }
    cleaned = re.sub(
        r"cannot apply conversion plan with error-level issues: (canonical\.[\w.\[\]]+: )?",
        "",
        detail,
    )
    return {
        "kind": "conversion",
        "message": cleaned,
        "nextStep": "Check the detailed report and choose a supported in-game save.",
    }


def version_refusal_message(signal: dict[str, object]) -> str:
    if signal["platform"] == "ds":
        return (
            "The names in this DS save could not be read. Check that it is an in-game "
            "save from a supported DS version and try again."
        )
    if signal["suggestedVersion"] == "japan":
        return (
            "The names in this save look like they are from the Japanese Super Famicom "
            "version. Choose 'Japan · Super Famicom' for this file and try again."
        )
    if signal["suggestedVersion"] == "usa":
        return (
            "The names in this save do not fit the Japanese Super Famicom version. "
            "Choose 'USA · SNES' for this file and try again."
        )
    return (
        "The names in this save could not be read in the selected version. "
        "Check its version and save again in a supported game."
    )


def _choice_refusal(detail: str) -> Refusal | None:
    if any(key in detail for key in ("must not reuse", "would pair with", "rollback failed")):
        return {
            "kind": "output_conflict",
            "message": detail.replace("sidecar", "restoration file"),
            "nextStep": "Choose a fresh output path and keep your input files.",
        }
    if "DS save could not be read" in detail or "Choose --snes-version" in detail:
        return {
            "kind": "version",
            "message": detail,
            "nextStep": "Choose the matching game version and retry.",
        }
    if "These names use kana." in detail:
        return {
            "kind": "version",
            "message": detail,
            "nextStep": "Choose --ds-version japan or usa, then retry.",
        }
    if "--strict" in detail or "lossy conversion" in detail.lower():
        return {
            "kind": "strict_loss",
            "message": "This trip would lose values that cannot be restored.",
            "nextStep": "Keep restoration files enabled, or omit --strict after reviewing losses.",
        }
    if "Both files are " in detail or "both are Steam saves" in detail:
        return {
            "kind": "same_platform",
            "message": detail,
            "nextStep": "Choose a file from another platform.",
        }
    if detail.startswith("Choose --") and "usable slots" in detail:
        return {"kind": "invalid_slot", "message": detail, "nextStep": "Choose one saved slot."}
    if (
        detail.startswith("The ")
        and "slot" in detail
        and ("is empty" in detail or "is unusable" in detail)
    ):
        return {
            "kind": "empty_slot" if "is empty" in detail else "invalid_slot",
            "message": detail,
            "nextStep": "Choose a slot saved in the game.",
        }
    return None
