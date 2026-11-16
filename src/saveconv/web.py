"""Browser API over the shipping CLI, using only Python's temporary filesystem.

Artifacts contain JSON byte arrays; the JavaScript bridge exposes Uint8Arrays. Each
conversion gets a fresh directory, so no input or sidecar from another call is discoverable.
"""

from __future__ import annotations

import io
import json
import re
import tempfile
import unicodedata
from contextlib import redirect_stderr, redirect_stdout
from importlib.resources import files
from pathlib import Path
from typing import Literal, NotRequired, TypedDict, cast

from saveconv.cli import main
from saveconv.cli_identity import selected_identity_warnings
from saveconv.cli_player import (
    area_refusal,
    completion_hint,
    damaged_bag_count,
    damaged_bag_message,
    restoration_reason,
)
from saveconv.core.errors import SaveconvError
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter, classify_dsv_candidate
from saveconv.games.chrono_trigger.adapters.identity import VERSION_WARNING_PREFIX
from saveconv.games.chrono_trigger.ir import CharacterCanonicalDict, ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.title_unlock import completion_proofs
from saveconv.games.chrono_trigger.slot_summary import story_summary
from saveconv.games.chrono_trigger.story_state import StoryFormat


class InputFile(TypedDict):
    """An explicitly supplied browser file; paths have no filesystem authority."""

    bytes: bytes | bytearray | memoryview
    filename: str


class SelectedFile(InputFile):
    slot: int
    version: NotRequired[str]


Role = Literal["source", "destination"]


class VersionChoiceError(SaveconvError):
    """An invalid explicit version choice, with its file identity intact."""

    def __init__(self, message: str, signal: dict[str, object]) -> None:
        super().__init__(message)
        self.signal = signal


class Artifact(TypedDict):
    bytes: list[int]
    filename: str


def _name(filename: str) -> str:
    return Path(filename.replace("\\", "/")).name or "save"


def _load(raw: bytes, filename: str) -> tuple[bytes, StoryFormat, str]:
    candidate = classify_dsv_candidate(raw)
    wrapper = "raw"
    if candidate == "valid_dsv":
        raw = DsDsvAdapter().unwrap(raw)
        wrapper = "dsv"
    elif candidate == "ambiguous_dsv_candidate" or filename.lower().endswith(".dsv"):
        raise SaveconvError(
            "The DeSmuME wrapper is malformed or ambiguous. Export a raw save first."
        )
    if wrapper == "raw" and len(raw) == snes.FILE_SIZE:
        return raw, "snes-raw", "raw"
    # A valid footer says nothing about the inner payload's size or DS header.
    ds.DsSaveAdapter().parse(raw)
    return raw, "ds-raw", wrapper


def _blank_slot(index: int, state: str, problems: list[str]) -> dict[str, object]:
    return {
        "index": index + 1,
        "state": state,
        "party": [],
        "leaderLevel": None,
        "playtime": None,
        "saveCount": None,
        "gold": None,
        "counter": None,
        "chapter": None,
        "location": None,
        "newGamePlus": False,
        "finishedGame": False,
        "campaignSource": {"ok": False, "problems": problems},
        "keepStorySource": {"ok": False, "problems": problems},
        "versionCheck": {"ok": None, "problems": [], "detail": None, "signals": []},
    }


def _version_signal(
    platform: str,
    version: str | None,
    slot: int | None,
    role: Role,
    reason: str,
    suggested: str | None = None,
) -> dict[str, object]:
    return {
        "kind": "version",
        "role": role,
        "platform": platform,
        "chosenVersion": version,
        "suggestedVersion": suggested,
        "slot": slot,
        "reason": reason,
    }


def _suggest_name_version(data: bytes, version: snes.SnesVersion) -> snes.SnesVersion | None:
    alternate: snes.SnesVersion = "japan" if version == "usa" else "usa"
    return (
        None
        if snes.names_have_unknown_bytes(snes.decode_slot_names(data, version=alternate))
        else alternate
    )


def _version_check(
    ir: ChronoTriggerIr,
    data: bytes,
    fmt: StoryFormat,
    version: snes.SnesVersion,
    slot: int,
    role: Role,
) -> dict[str, object]:
    """Expose the adapters' checks of all seven characters and the Epoch."""

    details = [w for w in ir.meta["warnings"] if w.startswith(VERSION_WARNING_PREFIX)]
    suggested = _suggest_name_version(data, version) if details and fmt == "snes-raw" else None
    readable = []
    if fmt == "snes-raw":
        readable = [
            v
            for v in ("usa", "japan")
            if not snes.names_have_unknown_bytes(snes.decode_slot_names(data, version=v))
        ]
    language = int.from_bytes(data[0x2208:0x220C], "little") if fmt == "ds-raw" else None
    signals = (
        [
            _version_signal(
                fmt.removesuffix("-raw"),
                version if fmt == "snes-raw" else None,
                slot,
                role,
                "name_encoding",
                suggested,
            )
        ]
        if details
        else []
    )
    return {
        "namesContainKana": fmt == "snes-raw"
        and any(
            "\u3040" <= char <= "\u30ff"
            for name in snes.decode_slot_names(data, version=version)
            for char in name
        ),
        "suggestedVersion": readable[0] if len(readable) == 1 else suggested,
        "readableVersions": readable,
        "dsLanguage": {0: "japanese", 1: "english", 3: "french"}.get(language)
        if language is not None
        else None,
        "signals": signals,
        "ok": not details,
        "problems": [_plain_name_problem(detail) for detail in details],
        "detail": "\n".join(details) or None,
    }


def _plain_name_problem(detail: str) -> str:
    if "SNES names contain bytes outside the USA name table" in detail:
        return (
            "Some names cannot be read as the USA SNES version. "
            "If this save is from the Japanese Super Famicom, choose Japan."
        )
    if "SNES names contain bytes outside the JAPAN name table" in detail:
        return (
            "Some names cannot be read as the Japanese Super Famicom version. "
            "If this save is from the USA SNES version, choose USA."
        )
    return (
        "Some names cannot be read as supported DS text. "
        "Check that this is an in-game save from a supported DS version."
    )


def _player_summary(ir: ChronoTriggerIr) -> dict[str, object]:
    canonical = ir.canonical
    party = canonical["party"]["active"]
    names = canonical["names"]["characters"]
    characters = canonical["characters"]
    timer = canonical["progress"]["timer"]
    seconds = None if timer is None else cast(int, timer["seconds"])
    return {
        "party": [
            unicodedata.normalize("NFKC", cast(str, names[member] or member)) for member in party
        ],
        "leaderLevel": cast(CharacterCanonicalDict, characters[party[0]]).get("level")
        if party
        else None,
        "playtime": None if seconds is None else f"{seconds // 3600:02}:{seconds // 60 % 60:02}",
        "saveCount": canonical["resources"]["save_count"],
        "gold": canonical["resources"]["gold"],
    }


def _slot(
    save: ds.DsSaveFile | snes.SnesSaveFile,
    index: int,
    version: snes.SnesVersion = "usa",
    role: Role = "source",
) -> dict[str, object]:
    fmt: StoryFormat = "ds-raw" if isinstance(save, ds.DsSaveFile) else "snes-raw"
    data = save.slots[index].data
    marker = data[ds.SLOT_MARKER_OFFSET : ds.RECORD_LENGTH_OFFSET]
    empty = (
        not any(data) or marker == ds.UNUSED_SLOT_MARKER_BYTES
        if fmt == "ds-raw"
        else snes.is_empty_slot(data)
    )
    if empty:
        return _blank_slot(index, "empty", ["This slot has no saved game."])
    try:
        if fmt == "ds-raw":
            ds.validate_slot_record(data, role="source", slot_index=index)
        if save.checksum_status.expected[index] != save.checksum_status.actual[index]:
            raise SaveconvError("This slot's checksum is invalid. Save again in the game first.")
        if isinstance(save, ds.DsSaveFile):
            ir = ds.DsSaveAdapter().extract_ir(save, index)
        else:
            ir = snes.SnesSaveAdapter(version=version).extract_ir(save, index)
        story = story_summary(data, fmt)
    except SaveconvError:
        return _blank_slot(
            index, "invalid", ["No usable save in this slot (never saved, or unreadable)."]
        )
    result = _blank_slot(index, "saved", [])
    result.update(_player_summary(ir))
    result.update(
        {
            "counter": story["counter"],
            "location": (
                "world"
                if story["save_kind"] == "world"
                else (
                    None
                    if "field save off a save point (0x1CF&80 is clear)"
                    in cast(list[str], story["campaign_problems"])
                    else "save point"
                )
            ),
            "newGamePlus": story["new_game_plus"],
            # A New Game+ cycle proves a prior clear; the title gate is file-level only.
            "finishedGame": bool(story["new_game_plus"])
            or (fmt == "ds-raw" and int.from_bytes(data[0xD54:0xD56], "little") > 0),
            "completionProven": bool(completion_proofs(save.raw_bytes, data, fmt)),
            "campaignSource": _campaign_check(story),
            # The default profiles do not admit or transport the source's story.
            # Player values and destination-dependent constraints are checked at conversion.
            "keepStorySource": {"ok": True, "problems": []},
            "versionCheck": _version_check(ir, data, fmt, version, index + 1, role),
        }
    )
    return result


def _campaign_check(story: dict[str, object]) -> dict[str, object]:
    problems = list(cast(list[str], story["campaign_problems"]))
    if int(str(story["map_id"]), 16) >= 0x1F8:
        problems.insert(
            0,
            "This save was made inside a DS-only area (Arena of the Ages, Lost "
            "Sanctum or Dimensional Vortex). Leave the area, save on the world "
            "map or at another save point, and convert that save.",
        )
    detail = "\n".join(problems)
    count = damaged_bag_count(detail)
    if count:
        return {
            "ok": False,
            "kind": "damaged_bag",
            "count": count,
            "problems": [damaged_bag_message(count)],
            "detail": detail,
        }
    if problems and "DS-only area" in problems[0]:
        return {"ok": False, "kind": "ds_only_area", "problems": problems, "detail": detail}
    return {"ok": not problems, "problems": problems}


def inspect(
    raw: bytes, filename: str, snesVersion: snes.SnesVersion = "usa", role: Role = "source"
) -> dict[str, object]:
    """Inspect three slots without modifying the supplied battery save."""

    try:
        normalized, fmt, wrapper = _load(bytes(raw), filename)
        if fmt == "snes-raw" and snesVersion not in {"usa", "japan"}:
            signal = _version_signal("snes", snesVersion, None, role, "invalid_choice")
            return {
                "ok": False,
                "error": "Choose SNES version usa or japan.",
                **signal,
                "versionSignals": [signal],
            }
        title_offset = 0x7859 if fmt == "ds-raw" else 0x1FE2
        save = (
            ds.DsSaveAdapter().parse(normalized)
            if fmt == "ds-raw"
            else snes.SnesSaveAdapter(version=snesVersion).parse(normalized)
        )
        return {
            "ok": True,
            "platform": fmt.removesuffix("-raw"),
            "wrapper": wrapper,
            "titleNewGamePlusUnlocked": bool(normalized[title_offset]),
            "slots": [_slot(save, index, snesVersion, role) for index in range(3)],
        }
    except SaveconvError:
        return {
            "ok": False,
            "error": "This is not a supported Chrono Trigger battery save. "
            "Choose an 8 KiB SNES save or a complete DS save (raw or DeSmuME).",
        }


def _artifact(path: Path) -> Artifact:
    return {"bytes": list(path.read_bytes()), "filename": path.name}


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


_plain_loss = plain_loss


def _plain_warning(warning: str) -> str:
    if "technique data is unusual in this save" in warning:
        return warning
    if "SNES name encoding defaults to USA" in warning:
        return "Choose the SNES game's version. USA is assumed until you choose."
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


def _capture_label(field: str) -> str:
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


def _sidecar_holds(sidecar: dict[str, object]) -> list[str]:
    """Describe recorded captures only, including zero-valued cycle evidence."""

    captures = cast(list[dict[str, object]], sidecar["captures"])
    fields = [str(capture["field"]) for capture in captures]
    items = sum(field.startswith("canonical.inventory.ds_only[") for field in fields)
    held = [f"DS-only items: {items} {'entry' if items == 1 else 'entries'}"] if items else []
    held.extend(
        dict.fromkeys(
            _capture_label(field)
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
    entries: list[dict[str, object]] = []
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
        if entry not in entries:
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


def _summary(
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
        "sidecarHolds": _sidecar_holds(sidecar) if report.get("sidecar_written") else [],
        "newGamePlus": _title_unlock_summary(report, unlock),
        "sidecarUsed": {"status": "none", "reason": "No restoration file was supplied."}
        if used is None
        else {
            "status": used["status"],
            "reason": used["reason"] or "The restoration file matched this return trip.",
        },
    }


def _version_arguments(
    source: SelectedFile, destination: SelectedFile, src: str, dst: str
) -> list[str]:
    args: list[str] = []
    snes_file = source if src == "snes" else destination
    if "version" in snes_file:
        if snes_file["version"] not in {"usa", "japan"}:
            raise VersionChoiceError(
                "Choose SNES version usa or japan.",
                _version_signal(
                    "snes",
                    snes_file["version"],
                    snes_file["slot"],
                    "source" if src == "snes" else "destination",
                    "invalid_choice",
                ),
            )
        args += ["--snes-version", snes_file["version"]]
    if dst == "ds" and "version" in destination:
        if destination["version"] not in {"usa", "europe", "japan"}:
            raise VersionChoiceError(
                "Choose DS version usa, europe or japan.",
                _version_signal(
                    "ds",
                    destination["version"],
                    destination["slot"],
                    "destination",
                    "invalid_choice",
                ),
            )
        args += ["--ds-version", destination["version"]]
    return args


def _arguments(
    source: SelectedFile,
    destination: SelectedFile,
    root: Path,
    keep_story: bool,
    sidecar: InputFile | None,
) -> tuple[list[str], Path, Path, str]:
    source_bytes, target_bytes = bytes(source["bytes"]), bytes(destination["bytes"])
    _, source_format, _ = _load(source_bytes, source["filename"])
    _, target_format, _ = _load(target_bytes, destination["filename"])
    if source_format == target_format:
        raise SaveconvError("Choose a source and destination from different platforms.")
    for selected in (source, destination):
        if type(selected["slot"]) is not int or not 1 <= selected["slot"] <= 3:
            raise SaveconvError("Choose a save slot from 1 to 3.")
    source_path = root / "source" / _name(source["filename"])
    target_path = root / "destination" / _name(destination["filename"])
    for path, payload in ((source_path, source_bytes), (target_path, target_bytes)):
        path.parent.mkdir()
        path.write_bytes(payload)
    output = root / (
        _name(destination["filename"]).rsplit(".", 1)[0] + "-continued" + target_path.suffix
    )
    report = root / (output.name + ".report.json")
    src, dst = source_format.removesuffix("-raw"), target_format.removesuffix("-raw")
    direction = f"{src}-to-{dst}"
    args = [
        direction,
        f"--{src}",
        str(source_path),
        f"--{src}-slot",
        str(source["slot"]),
        f"--{dst}-template",
        str(target_path),
        f"--{dst}-slot",
        str(destination["slot"]),
        "--out",
        str(output),
        "--json-report",
        str(report),
    ]
    args += _version_arguments(source, destination, src, dst)
    if keep_story:
        args += ["--target-profile", f"chrono_trigger.{dst}.default"]
    if sidecar is not None:
        sidecar_path = root / "restoration.json"
        sidecar_path.write_bytes(bytes(sidecar["bytes"]))
        args += ["--sidecar-in", str(sidecar_path)]
    return args, output, report, direction


def _refusal(detail: str) -> str | None:
    area = area_refusal(detail)
    if area:
        return area
    count = damaged_bag_count(detail)
    if count:
        return damaged_bag_message(count)
    if "sidecar" in detail or "restoration file" in detail.lower():
        return "The restoration file could not be used. " + restoration_reason(detail)
    if "tech" in detail.lower() and ("inconsistent" in detail or "invalid" in detail):
        return "The technique data is inconsistent. Save again in the source game and retry."
    for key, message in (
        ("different platforms", "Choose a SNES save and a DS save."),
        ("slot from", "Choose a save slot from 1 to 3."),
        ("sidecar", "The restoration file could not be used with this save and slot."),
        ("empty/unused", "The selected slot is empty. Choose a slot saved in the game."),
        ("checksum", "No usable save in this slot (never saved, or unreadable)."),
        ("save point", "Save on the world map or at an in-game save point before converting."),
        ("story counter", "This story position is beyond the supported campaign."),
        ("marker", "This file does not contain a recognized Chrono Trigger save record."),
        ("wrapper", "Export a raw battery save from the emulator before converting."),
    ):
        if key in detail:
            return message
    return None


def _conversion_version_warnings(
    source: SelectedFile,
    destination: SelectedFile,
) -> dict[str, dict[str, object]]:
    warnings: dict[str, dict[str, object]] = {}
    for selected, role in ((source, "source"), (destination, "destination")):
        role = cast(Role, role)
        raw, fmt, _ = _load(bytes(selected["bytes"]), selected["filename"])
        version = cast(snes.SnesVersion, selected.get("version", "usa"))
        assumed = fmt == "snes-raw" and "version" not in selected
        details = selected_identity_warnings(
            raw, fmt, selected["slot"] - 1, role, None if assumed else version
        )
        name_details = details[:-1] if assumed else details
        suggested = None
        if name_details and fmt == "snes-raw":
            data = snes.extract_slots(raw)[selected["slot"] - 1].data
            suggested = _suggest_name_version(data, version)
        for detail in name_details:
            warnings[detail] = _version_signal(
                fmt.removesuffix("-raw"),
                version if fmt == "snes-raw" else selected.get("version"),
                selected["slot"],
                role,
                "name_encoding",
                suggested,
            )
        if assumed:
            warnings[details[-1]] = _version_signal(
                "snes", "usa", selected["slot"], role, "assumed_version"
            )
    return warnings


def _version_refusal(signal: dict[str, object]) -> str:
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


def _causing_signal(detail: str, name_signals: list[dict[str, object]]) -> dict[str, object]:
    """Prefer the SNES destination clue when its name guard is what refused.

    A source name clue only warns, so reporting it would describe the wrong file.
    """

    if "destination names cannot be read" in detail:
        return next(
            (s for s in name_signals if s["role"] == "destination" and s["platform"] == "snes"),
            name_signals[0],
        )
    return name_signals[0]


def _failure(
    detail: str,
    signals: list[dict[str, object]],
) -> dict[str, object]:
    concrete = _refusal(detail)
    name_signals = [s for s in signals if s["reason"] == "name_encoding"]
    if concrete is None and name_signals:
        signal = _causing_signal(detail, name_signals)
        return {
            "ok": False,
            "error": _version_refusal(signal),
            "detail": detail,
            **signal,
            "versionSignals": signals,
        }
    return {
        "ok": False,
        "error": concrete
        or (
            "The conversion could not be completed. Check the selected slots and use "
            "a supported in-game save; see the details for the reason."
        ),
        "detail": detail,
        "versionSignals": signals,
    }


def _kana_required(source: SelectedFile, destination: SelectedFile, direction: str) -> bool:
    if direction != "snes-to-ds":
        return False
    raw, _, _ = _load(bytes(destination["bytes"]), destination["filename"])
    data = ds.DsSaveAdapter().parse(raw).slots[destination["slot"] - 1].data
    names = snes.decode_slot_names(
        snes.SnesSaveAdapter().parse(bytes(source["bytes"])).slots[source["slot"] - 1].data,
        version=cast(snes.SnesVersion, source.get("version", "usa")),
    )
    return int.from_bytes(data[0x2208:0x220C], "little") != 0 and any(
        "\u3040" <= char <= "\u30ff" for name in names for char in name
    )


def convert(
    source: SelectedFile,
    destination: SelectedFile,
    sidecar: InputFile | None = None,
    keepDestinationStory: bool = False,
    unlockNewGamePlus: bool = False,
) -> dict[str, object]:
    """Run the normal CLI conversion in an isolated directory and return downloads.

    An uploaded sidecar is explicit: unreadable or mismatched files refuse, just as
    ``--sidecar-in`` does. Browsers cannot discover neighboring files on the host disk.
    """

    stderr = io.StringIO()
    version_warnings: dict[str, dict[str, object]] = {}
    try:
        with tempfile.TemporaryDirectory(prefix="saveconv-web-") as directory:
            args, output, report_path, direction = _arguments(
                source,
                destination,
                Path(directory),
                keepDestinationStory,
                sidecar,
            )
            version_warnings = _conversion_version_warnings(source, destination)
            if unlockNewGamePlus:
                args.append("--unlock-new-game-plus")
            with redirect_stdout(io.StringIO()), redirect_stderr(stderr):
                code = main(args)
            if code:
                raise SaveconvError(stderr.getvalue().strip())
            report = cast(dict[str, object], json.loads(report_path.read_bytes()))
            restoration = output.with_name(output.name + ".saveconv.sidecar.json")
            summary = _summary(report, unlockNewGamePlus, version_warnings)
            summary["newGamePlusNotCarried"] = bool(
                False
                if unlockNewGamePlus
                else completion_hint(
                    Path(args[2]),
                    source["slot"],
                    Path(args[6]),
                    (source if direction == "snes-to-ds" else destination).get("version", "usa"),
                )
            )
            summary["newGamePlusNotCarriedText"] = (
                "New Game + stays off on the new copy's title screen. Select the New Game + "
                "unlock option to carry the completed game's unlock."
                if summary["newGamePlusNotCarried"]
                else None
            )
            summary["dsVersionRequiredForKana"] = _kana_required(source, destination, direction)
            return {
                "ok": True,
                "direction": direction,
                "output": _artifact(output),
                "sidecar": _artifact(restoration) if restoration.exists() else None,
                "report": _artifact(report_path),
                "summary": summary,
                "versionSignals": list(version_warnings.values()),
            }
    except VersionChoiceError as exc:
        return {
            "ok": False,
            "error": str(exc),
            "detail": str(exc),
            **exc.signal,
            "versionSignals": [exc.signal],
        }
    except (SaveconvError, OSError) as exc:
        failure = _failure(str(exc), list(version_warnings.values()))
        detail = str(exc)
        if sidecar is not None and ("sidecar" in detail or "restoration file" in detail.lower()):
            failure.update(
                kind="restoration_file",
                filename=_name(sidecar["filename"]),
                reason=restoration_reason(detail),
                detail=(
                    detail.split("cannot be used:")[-1].split("; choose --sidecar-in")[0].strip()
                ),
                error=f"The restoration file '{_name(sidecar['filename'])}' could not "
                f"be used. {restoration_reason(detail)}",
            )
        elif area_refusal(detail):
            failure["kind"] = "ds_only_area"
        elif count := damaged_bag_count(detail):
            failure.update(kind="damaged_bag", count=count)
        return failure
