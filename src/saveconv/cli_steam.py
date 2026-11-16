"""Bounded DS/Steam CLI commands; executable-derived cipher material stays in memory."""

import argparse
import json
import sys
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
from typing import cast

from saveconv.cli_sidecar import SidecarInput, SidecarPaths, locate_sidecars
from saveconv.cli_steam_io import folder_snapshot, validate_paths, write_fresh
from saveconv.core.errors import SaveconvError
from saveconv.core.json_input import read_json
from saveconv.core.plans.conversion_plan import ConversionPlan, PlanIssue, PlanMeta
from saveconv.core.plans.report import ConversionReport, FileProvenance, build_conversion_report
from saveconv.core.policies.mismatch_policy import SidecarMode
from saveconv.core.sidecars.document import (
    SidecarDocument,
    parse_sidecar_document,
    sidecar_path_for,
)
from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter, classify_dsv_candidate
from saveconv.games.chrono_trigger.adapters.steam_container import (
    EXECUTABLE_SHA256,
    STEAM_BUILD_ID,
    SteamCipher,
)
from saveconv.games.chrono_trigger.directions.steam import SteamExecution, execute
from saveconv.games.chrono_trigger.planners.steam_to_ds import PROFILE as DS_PROFILE
from saveconv.games.chrono_trigger.steam_common import slot_filename
from saveconv.games.chrono_trigger.steam_layout import FORMAT_ID
from saveconv.games.chrono_trigger.steam_story import STORY_PROFILE
from saveconv.player_refusals import classify_refusal
from saveconv.player_result import build_result
from saveconv.player_summary import build_player_summary


@dataclass(frozen=True, slots=True)
class _Paths:
    ds: Path
    steam: Path
    slot: Path
    executable: Path
    output: Path
    report: Path | None
    sidecars: SidecarPaths
    to_steam: bool


def _paths(args: argparse.Namespace) -> _Paths:
    to_steam = args.command == "ds-to-steam"
    ds = Path(args.ds if to_steam else args.ds_template)
    steam = Path(args.steam_template if to_steam else args.steam)
    filename = slot_filename(args.steam_slot - 1)
    slot = steam / filename if steam.is_dir() else steam
    if slot.name == "save_03.bin":
        raise SaveconvError(
            "save_03.bin is the Resume slot and cannot be selected. "
            "Choose a populated manual slot: "
            "1/2 use save_00.bin/save_01.bin; manual slot 4 uses save_20.bin"
        )
    if slot.name != filename:
        raise SaveconvError(
            f"Steam manual slot {args.steam_slot} requires {filename}, not {slot.name}"
        )
    output = Path(args.out)
    sidecars = locate_sidecars(
        args,
        mode=SidecarMode(args.sidecar),
        source_path=ds if to_steam else steam,
        output_path=output,
        dry_run=args.dry_run,
    )
    report = None if args.json_report is None else Path(args.json_report)
    paths = _Paths(ds, steam, slot, Path(args.steam_exe), output, report, sidecars, to_steam)
    inputs = [ds, steam, paths.executable]
    if sidecars.input_path is not None:
        inputs.append(sidecars.input_path)
    outputs = [path for path in (output, report, sidecars.output_path) if path is not None]
    if args.dry_run:
        outputs.extend((sidecar_path_for(output), Path(f"{output}.restoration.json")))
    validate_paths(inputs, outputs, force=args.force)
    return paths


def _provenance(path: Path, raw: bytes) -> FileProvenance:
    return FileProvenance(str(path.absolute()), sha256(raw).hexdigest())


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=True, indent=2) + "\n").encode("utf-8")


def _convert(
    args: argparse.Namespace,
    paths: _Paths,
    cipher: SteamCipher,
    ds_raw: bytes,
    steam_raw: bytes,
    sidecar: SidecarDocument | None,
) -> tuple[SteamExecution, bytes]:
    container = cipher.decrypt(steam_raw)
    wrapper = None
    if not paths.to_steam:
        kind = classify_dsv_candidate(ds_raw)
        if kind == "valid_dsv":
            wrapper = DsDsvAdapter().parse(ds_raw)
            ds_raw = wrapper.raw_bytes
    execution = execute(
        ds_raw if paths.to_steam else container.payload,
        container.payload if paths.to_steam else ds_raw,
        to_steam=paths.to_steam,
        ds_slot=args.ds_slot - 1,
        steam_slot=args.steam_slot - 1,
        sidecar=sidecar,
        capture=args.sidecar != "off",
    )
    output = execution.output
    if paths.to_steam:
        output = cipher.encrypt(replace(container, payload=output))
    elif wrapper is not None:
        output = DsDsvAdapter().wrap(output, previous=wrapper)
    return execution, output


def _blocked(args: argparse.Namespace, paths: _Paths, reason: str) -> ConversionPlan:
    source_format, target_format = (
        ("ds-raw", FORMAT_ID) if paths.to_steam else (FORMAT_ID, "ds-raw")
    )
    source_slot, target_slot = (
        (args.ds_slot - 1, args.steam_slot - 1)
        if paths.to_steam
        else (args.steam_slot - 1, args.ds_slot - 1)
    )
    return ConversionPlan(
        PlanMeta(
            "chrono-trigger",
            source_format,
            target_format,
            STORY_PROFILE if paths.to_steam else DS_PROFILE,
            source_slot,
            target_slot,
        ),
        issues=(PlanIssue("steam_admission", "blocked", "error", reason),),
    )


def _attempt(
    args: argparse.Namespace,
    paths: _Paths,
    ds_raw: bytes,
    steam_raw: bytes,
) -> tuple[ConversionPlan, SteamExecution | None, bytes | None, str | None]:
    ignored = None
    try:
        cipher = SteamCipher.from_executable(paths.executable)
        sidecar = (
            None
            if paths.sidecars.input_path is None
            else parse_sidecar_document(read_json(paths.sidecars.input_path))
        )
        if sidecar is not None and paths.sidecars.input_origin == "discovered":
            formats = {sidecar.export.source_format, sidecar.export.target_format}
            if formats != {"ds-raw", FORMAT_ID}:
                ignored = (
                    "Restoration file belongs to a different platform pair; "
                    "ignored for this DS/Steam hop"
                )
                sidecar = None
        execution, output = _convert(args, paths, cipher, ds_raw, steam_raw, sidecar)
        if ignored is not None:
            execution = replace(
                execution,
                plan=replace(execution.plan, warnings=(*execution.plan.warnings, ignored)),
            )
        if args.strict and execution.plan.losses and execution.sidecar is None:
            raise SaveconvError("Steam losses require a restoration file under --strict.")
        return execution.plan, execution, output, ignored
    except (OSError, ValueError, SaveconvError) as exc:
        reason = (
            str(exc).replace("sidecar", "restoration file").replace("Sidecar", "Restoration file")
        )
        return _blocked(args, paths, f"Steam conversion: {reason}"), None, None, ignored


def _report(
    args: argparse.Namespace,
    paths: _Paths,
    plan: ConversionPlan,
    execution: SteamExecution | None,
    output: bytes | None,
    ds_raw: bytes,
    steam_raw: bytes,
    *,
    folder_output: bool,
    sidecar_ignored: str | None,
) -> ConversionReport:
    source_path, template_path = (
        (paths.ds, paths.slot) if paths.to_steam else (paths.slot, paths.ds)
    )
    source_raw, template_raw = (ds_raw, steam_raw) if paths.to_steam else (steam_raw, ds_raw)
    captured = None if execution is None else execution.sidecar
    report = replace(
        build_conversion_report(plan),
        source_file=_provenance(source_path, source_raw),
        template_file=_provenance(template_path, template_raw),
        sidecar_written=None if args.dry_run else False,
        sidecar_captures=() if captured is None else captured.entries,
    )
    if paths.sidecars.input_path is not None:
        report = replace(
            report,
            sidecar_input={
                "path": str(paths.sidecars.input_path),
                "origin": paths.sidecars.input_origin,
                "status": "applied"
                if execution is not None and sidecar_ignored is None
                else "ignored",
                "reason": sidecar_ignored
                or (None if execution is not None else plan.issues[0].message),
            },
        )
    if not args.dry_run and output is not None:
        assert paths.output is not None
        output_file = paths.output / paths.slot.name if folder_output else paths.output
        written = paths.sidecars.output_path if captured is not None else None
        report = replace(
            report,
            output_file=_provenance(output_file, output),
            sidecar_output_path=None if written is None else str(written),
            sidecar_written=written is not None,
        )
    return report


def _write(
    args: argparse.Namespace,
    paths: _Paths,
    report: ConversionReport,
    execution: SteamExecution | None,
    output: bytes | None,
    members: dict[str, bytes] | None,
) -> dict[str, object]:
    summary = build_player_summary(
        report, SidecarInput(report=report.sidecar_input), args.dry_run, args.sidecar != "off"
    )
    payload = build_result(
        report, summary, args.dry_run, str(paths.output),
        "steam-folder" if members is not None else "steam" if paths.to_steam else (
            "dsv" if classify_dsv_candidate(output or b"") == "valid_dsv" else "raw"
        ),
    )
    if output is None:
        payload.update(status="refused", refusal=classify_refusal(report.issues[0].message))
    technical = cast(dict[str, object], payload["technical"])
    cast(dict[str, object], technical["meta"])["steam"] = {
        "build_id": STEAM_BUILD_ID,
        "required_executable_sha256": EXECUTABLE_SHA256,
        "manual_slot": args.steam_slot,
        "slot_file": paths.slot.name,
        "companions": "preserved unchanged" if members is not None else "not written",
        "preserved_file_sha256": {} if members is None else {
            name: sha256(raw).hexdigest() for name, raw in members.items()
            if name != paths.slot.name
        },
        "default_slot": "unchanged; explicitly select the imported manual slot through Load",
    }
    files: list[tuple[Path, bytes]] = []
    if paths.report is not None and not args.dry_run:
        files.append((paths.report, _json_bytes(payload)))
    folder = None
    if output is not None and not args.dry_run:
        assert paths.output is not None and execution is not None
        if execution.sidecar is not None:
            assert paths.sidecars.output_path is not None
            files.append((paths.sidecars.output_path, _json_bytes(execution.sidecar.to_dict())))
        if members is None:
            files.append((paths.output, output))
        else:
            members[paths.slot.name] = output
            folder = paths.output
    write_fresh(files, folder=folder, members=members, force=args.force)
    return summary


def _run(args: argparse.Namespace, paths: _Paths) -> int:
    """Validate the complete prospective output, including sidecar, on dry runs."""
    members = folder_snapshot(paths.steam) if paths.to_steam and paths.steam.is_dir() else None
    ds_raw, steam_raw = paths.ds.read_bytes(), paths.slot.read_bytes()
    plan, execution, output, ignored = _attempt(args, paths, ds_raw, steam_raw)
    if args.sidecar == "off" and any(
        path.exists() for path in (sidecar_path_for(paths.output),
                                   Path(f"{paths.output}.restoration.json"))
    ):
        raise SaveconvError("Remove the stale restoration file before replacing this Steam output.")
    report = _report(
        args,
        paths,
        plan,
        execution,
        output,
        ds_raw,
        steam_raw,
        folder_output=members is not None,
        sidecar_ignored=ignored,
    )
    summary = _write(args, paths, report, execution, output, members)
    if output is None:
        print(f"error: {plan.issues[0].message}", file=sys.stderr)
        return 2
    print(summary["text"], file=sys.stderr)
    if not args.dry_run:
        print(str(paths.output))
        if report.sidecar_output_path is not None:
            print(
                f"Restoration file written: {report.sidecar_output_path} "
                "(keep outside the Steam save folder)",
                file=sys.stderr,
            )
    for warning in report.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    return 0


def run_steam(args: argparse.Namespace) -> int:
    """Report refusals with exit 2 and never modify source/template files."""
    try:
        return _run(args, _paths(args))
    except (OSError, ValueError, SaveconvError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
