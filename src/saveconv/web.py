"""Browser API over the shipping CLI, using only Python's temporary filesystem.

Artifacts contain JSON byte arrays; the JavaScript bridge exposes Uint8Arrays. Each
conversion gets a fresh directory, so no input or sidecar from another call is discoverable.
"""

from __future__ import annotations

import io
import json
import tempfile
import unicodedata
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Literal, NotRequired, TypedDict, Unpack, cast

from saveconv.cli import _run_player_command, main  # pyright: ignore[reportPrivateUsage]
from saveconv.cli_continue import build_parser
from saveconv.cli_identity import selected_identity_warnings
from saveconv.cli_player import (
    area_refusal,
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
from saveconv.player_refusals import (
    classify_refusal,
    same_platform_message,
    version_refusal_message,
)
from saveconv.player_result import refused_result


class InputFile(TypedDict):
    """An explicitly supplied browser file; paths have no filesystem authority."""

    bytes: bytes | bytearray | memoryview
    filename: str


class SelectedFile(InputFile):
    slot: int
    version: NotRequired[str]


class BrowserOptions(TypedDict, total=False):
    sidecar: InputFile | None
    keepDestinationStory: bool
    unlockNewGamePlus: bool
    preview: bool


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
    try:
        ds.DsSaveAdapter().parse(raw)
    except SaveconvError as exc:
        raise SaveconvError("This is not a supported Chrono Trigger battery save.") from exc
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
        "destination": {"ok": False, "problems": problems},
        "completionProven": False,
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


def _readable_versions(data: bytes) -> list[snes.SnesVersion]:
    """SNES versions whose name table reads every name in this slot."""
    versions: tuple[snes.SnesVersion, ...] = ("usa", "japan")
    return [
        v
        for v in versions
        if not snes.names_have_unknown_bytes(snes.decode_slot_names(data, version=v))
    ]


def _version_check(
    ir: ChronoTriggerIr,
    data: bytes,
    fmt: StoryFormat,
    version: snes.SnesVersion,
    slot: int,
    role: Role,
    detected: bool = False,
) -> dict[str, object]:
    """Expose the adapters' checks of all seven characters and the Epoch."""

    details = [w for w in ir.meta["warnings"] if w.startswith(VERSION_WARNING_PREFIX)]
    suggested = _suggest_name_version(data, version) if details and fmt == "snes-raw" else None
    readable = _readable_versions(data) if fmt == "snes-raw" else []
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
        # The SNES name table this slot was read with, and whether the names decided it.
        "usedVersion": version if fmt == "snes-raw" else None,
        "detected": detected,
        "dsLanguage": {0: "japanese", 1: "english", 3: "french"}.get(language)
        if language is not None
        else None,
        "signals": signals,
        "ok": not details,
        "problems": [_plain_name_problem(detail) for detail in details],
        "detail": "\n".join(_plain_name_problem(d) for d in details) or None,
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
    chosen: snes.SnesVersion | None = "usa",
    role: Role = "source",
) -> dict[str, object]:
    fmt: StoryFormat = "ds-raw" if isinstance(save, ds.DsSaveFile) else "snes-raw"
    data = save.slots[index].data
    # With no version chosen, names that read in one version only decide it (as the CLI does).
    readable = _readable_versions(data) if chosen is None and fmt == "snes-raw" else []
    detected = len(readable) == 1
    version: snes.SnesVersion = readable[0] if detected else chosen or "usa"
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
            "destination": {"ok": True, "problems": []},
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
            "versionCheck": _version_check(ir, data, fmt, version, index + 1, role, detected),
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
            "detail": damaged_bag_message(count),
            "nextStep": classify_refusal(detail)["nextStep"],
        }
    refusals = [classify_refusal(p) for p in problems]
    problems = [refusal["message"] for refusal in refusals]
    detail = "\n".join(problems)
    if not problems:
        return {"ok": True, "problems": []}
    next_step = refusals[0]["nextStep"]
    if "DS-only area" in problems[0]:
        return {
            "ok": False,
            "kind": "ds_only_area",
            "problems": problems,
            "detail": detail,
            "nextStep": next_step,
        }
    return {"ok": False, "problems": problems, "nextStep": next_step}


def inspect(
    raw: bytes,
    filename: str,
    snesVersion: snes.SnesVersion | None = None,
    role: Role = "source",
) -> dict[str, object]:
    """Inspect three slots without modifying the supplied battery save.

    With no ``snesVersion``, each SNES slot whose names read in one version only is read in
    that version; otherwise USA is used.
    """

    try:
        normalized, fmt, wrapper = _load(bytes(raw), filename)
        if fmt == "snes-raw" and snesVersion not in {None, "usa", "japan"}:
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
            else snes.SnesSaveAdapter(version=snesVersion or "usa").parse(normalized)
        )
        slots = [_slot(save, index, snesVersion, role) for index in range(3)]
        # The gate is one byte no checksum covers. In a file without a readable saved game
        # (a blank save an emulator filled with 0xFF, or not a save at all) it says nothing.
        saved = any(slot["state"] == "saved" for slot in slots)
        return {
            "ok": True,
            "platform": fmt.removesuffix("-raw"),
            "wrapper": wrapper,
            "titleNewGamePlusUnlocked": saved and bool(normalized[title_offset]),
            "slots": slots,
        }
    except SaveconvError as exc:
        return {
            "ok": False,
            "error": classify_refusal(str(exc))["message"]
            if "wrapper" in str(exc)
            else "This is not a supported Chrono Trigger battery save. "
            "Choose an 8 KiB SNES save or a complete DS save (raw or DeSmuME).",
        }


def _artifact(path: Path) -> Artifact:
    return {"bytes": list(path.read_bytes()), "filename": path.name}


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
        raise SaveconvError(same_platform_message(source_format.removesuffix("-raw")))
    for selected, role in ((source, "source"), (destination, "destination")):
        if type(selected["slot"]) is not int or not 1 <= selected["slot"] <= 3:
            raise SaveconvError(f"Choose a {role} slot from 1 to 3.")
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
        str(source_path),
        str(target_path),
        "--source-slot",
        str(source["slot"]),
        "--destination-slot",
        str(destination["slot"]),
        "--out",
        str(output),
        "--report",
        str(report),
    ]
    args += _version_arguments(source, destination, src, dst)
    if keep_story:
        args += ["--keep-destination-story"]
    if sidecar is not None:
        sidecar_path = root / "restoration" / _name(sidecar["filename"])
        sidecar_path.parent.mkdir()
        sidecar_path.write_bytes(bytes(sidecar["bytes"]))
        args += ["--restoration-file", str(sidecar_path)]
    return args, output, report, direction


def _refusal(detail: str) -> str | None:
    refusal = classify_refusal(detail)
    return None if refusal["kind"] in {"conversion", "version"} else refusal["message"]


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
        readable = (
            _readable_versions(snes.extract_slots(raw)[selected["slot"] - 1].data)
            if assumed
            else []
        )
        if len(readable) == 1:
            # The conversion reads this save in the only version its names fit; say so
            # instead of reporting an assumption the engine did not make.
            details = selected_identity_warnings(
                raw, fmt, selected["slot"] - 1, role, readable[0], detected=True
            )
            warnings[details[-1]] = _version_signal(
                "snes", readable[0], selected["slot"], role, "detected_version"
            )
            continue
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
        if assumed and details:
            warnings[details[-1]] = _version_signal(
                "snes", "usa", selected["slot"], role, "assumed_version"
            )
    return warnings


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
            "error": version_refusal_message(signal),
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


def _browser_wording(report: dict[str, object]) -> None:
    """The command line looks for a restoration file beside the source; a page cannot."""
    restoration = cast(dict[str, object], report["restorationFile"])
    for holder, key in ((report, "text"), (restoration, "note")):
        value = holder[key]
        holder[key] = (
            value.replace(" was found beside the source,", " was added,")
            if isinstance(value, str)
            else value
        )


def convert(
    source: SelectedFile,
    destination: SelectedFile,
    sidecar: InputFile | None = None,
    keepDestinationStory: bool = False,
    unlockNewGamePlus: bool = False,
    preview: bool = False,
) -> dict[str, object]:
    """Run the normal CLI conversion in an isolated directory and return downloads.

    An uploaded sidecar is explicit: unreadable or mismatched files refuse, just as
    ``--restoration-file`` does. Browsers cannot discover neighboring files on the host disk.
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
            args += ["--preview"] if preview else []
            if unlockNewGamePlus:
                args.append("--unlock-new-game-plus")
            with redirect_stdout(io.StringIO()), redirect_stderr(stderr):
                code = (
                    _run_player_command(build_parser().parse_args(args)) if preview else main(args)
                )
            if code:
                if report_path.exists():
                    refused = cast(dict[str, object], json.loads(report_path.read_bytes()))
                    raise SaveconvError(
                        str(cast(dict[str, object], refused["technical"])["detail"])
                    )
                raise SaveconvError(stderr.getvalue().strip().removeprefix("error: "))
            report = cast(dict[str, object], json.loads(report_path.read_bytes()))
            _browser_wording(report)
            restoration = output.with_name(output.name + ".restoration.json")
            summary = cast(
                dict[str, object], cast(dict[str, object], report["technical"])["playerSummary"]
            )
            public_warnings = cast(list[dict[str, object]], report["warnings"])
            for public, warning in zip(
                public_warnings, cast(list[dict[str, object]], summary["warnings"]), strict=True
            ):
                warning.update(version_warnings.get(str(warning["detail"]), {}))
                # A version signal knows which file it read; the wording alone may not.
                public["subject"] = warning.get("role", public["subject"])
            title = cast(dict[str, object], report["newGamePlus"])
            summary["newGamePlusNotCarried"] = bool(
                title["completionProven"] and not title["titleUnlocked"]
            )
            summary["newGamePlusNotCarriedText"] = (
                title["text"] if summary["newGamePlusNotCarried"] else None
            )
            summary["dsVersionRequiredForKana"] = _kana_required(source, destination, direction)
            return {
                **report,
                "ok": True,
                "direction": direction,
                "outputArtifact": None if preview else _artifact(output),
                "sidecar": _artifact(restoration) if restoration.exists() else None,
                "report": _artifact(report_path),
                "summary": summary,
                "versionSignals": list(version_warnings.values()),
            }
    except VersionChoiceError as exc:
        return {
            **refused_result(str(exc)),
            "ok": False,
            "error": str(exc),
            "detail": str(exc),
            **exc.signal,
            "versionSignals": [exc.signal],
        }
    except (SaveconvError, OSError) as exc:
        failure = {
            **refused_result(str(exc)),
            **_failure(str(exc), list(version_warnings.values())),
        }
        detail = str(exc)
        if sidecar is not None and ("sidecar" in detail or "restoration file" in detail.lower()):
            failure.update(
                kind="restoration_file",
                filename=_name(sidecar["filename"]),
                reason=restoration_reason(detail),
                detail=(
                    detail.split("cannot be used:")[-1]
                    .split("; choose --restoration-file")[0]
                    .strip()
                ),
                error=f"The restoration file '{_name(sidecar['filename'])}' could not "
                f"be used. {restoration_reason(detail)}",
            )
        elif area_refusal(detail):
            failure["kind"] = "ds_only_area"
        elif count := damaged_bag_count(detail):
            failure.update(kind="damaged_bag", count=count)
        return failure


def browser_convert(
    source: SelectedFile,
    destination: SelectedFile,
    snesVersion: str | None = None,
    dsVersion: str | None = None,
    **options: Unpack[BrowserOptions],
) -> dict[str, object]:
    """Assign page version options by detected platform, never by filename."""
    try:
        _, fmt, _ = _load(bytes(source["bytes"]), source["filename"])
    except SaveconvError:
        # The normal conversion boundary supplies the shared refusal payload.
        return _public_browser_result(convert(source, destination, **options))
    source, destination = source.copy(), destination.copy()
    if snesVersion is not None:
        (source if fmt == "snes-raw" else destination)["version"] = snesVersion
    if dsVersion is not None and fmt == "snes-raw":
        destination["version"] = dsVersion
    return _public_browser_result(convert(source, destination, **options))


def _public_browser_result(result: dict[str, object]) -> dict[str, object]:
    """Keep diagnostics in the downloadable report, away from page sentences."""
    keys = {
        "ok",
        "tool",
        "status",
        "direction",
        "source",
        "destination",
        "output",
        "moved",
        "kept",
        "losses",
        "warnings",
        "notes",
        "restorationFile",
        "newGamePlus",
        "refusal",
        "text",
        "actions",
        "versionSignals",
        "outputArtifact",
        "sidecar",
        "report",
    }
    return {key: value for key, value in result.items() if key in keys}
