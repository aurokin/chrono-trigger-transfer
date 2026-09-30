"""Restoration-sidecar file handling for conversion commands.

Discovery rule: without ``--sidecar-in``, a return trip looks for
``<source file name>.saveconv.sidecar.json`` beside its source save. A real
write pairs ``<--out file name>.saveconv.sidecar.json`` with its output.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal

from saveconv.core.errors import SaveconvError
from saveconv.core.plans.conversion_plan import SidecarCapture
from saveconv.core.plans.report import ConversionReport, SidecarInputPayload
from saveconv.core.policies.mismatch_policy import SidecarMode
from saveconv.core.sidecars.document import (
    SidecarError,
    build_sidecar_document,
    parse_sidecar_document,
    sidecar_binding_problem,
    sidecar_path_for,
)

SidecarOrigin = Literal["explicit", "discovered"]


@dataclass(frozen=True, slots=True)
class SidecarPaths:
    """Sidecar files one conversion command may read and write."""

    mode: SidecarMode
    input_path: Path | None = None
    input_origin: SidecarOrigin = "discovered"
    output_path: Path | None = None

    def collision_paths(self) -> list[tuple[str, Path]]:
        """Return labelled paths for the shared input/output alias guard."""

        paths: list[tuple[str, Path]] = []
        if self.input_path is not None:
            label = "--sidecar-in" if self.input_origin == "explicit" else "discovered sidecar"
            paths.append((label, self.input_path))
        if self.output_path is not None:
            paths.append(("output sidecar", self.output_path))
        return paths


@dataclass(frozen=True, slots=True)
class SidecarInput:
    """Entries from a sidecar bound to this return trip, plus its report record."""

    entries: tuple[SidecarCapture, ...] = ()
    report: SidecarInputPayload | None = None


def locate_sidecars(
    args: argparse.Namespace,
    *,
    mode: SidecarMode,
    source_path: Path,
    output_path: Path | None,
    dry_run: bool,
) -> SidecarPaths:
    """Resolve sidecar paths without reading them.

    ``off`` neither reads nor writes sidecars, and refuses to leave an existing
    sidecar beside a new output where later discovery could misread it.
    """

    explicit = getattr(args, "sidecar_in", None)
    written = None if dry_run or output_path is None else sidecar_path_for(output_path)
    if mode is SidecarMode.OFF:
        if explicit is not None:
            raise SaveconvError("--sidecar-in cannot be combined with --sidecar off")
        if written is not None and written.exists():
            raise SaveconvError(
                f"existing sidecar {written} would no longer describe --out; "
                "remove it or rerun without --sidecar off"
            )
        return SidecarPaths(mode=mode)
    if explicit is not None:
        return SidecarPaths(
            mode=mode, input_path=Path(explicit), input_origin="explicit", output_path=written
        )
    discovered = sidecar_path_for(source_path)
    return SidecarPaths(
        mode=mode,
        input_path=discovered if discovered.exists() else None,
        output_path=written,
    )


def load_sidecar_input(
    paths: SidecarPaths,
    *,
    source_format: str,
    target_format: str,
    source_slot: int,
) -> SidecarInput:
    """Read and bind the located sidecar.

    An explicit or ``required`` sidecar that cannot be bound is an error; a
    discovered one under ``auto`` is ignored and reported.
    """

    path = paths.input_path
    if path is None:
        return SidecarInput()
    try:
        document = parse_sidecar_document(json.loads(path.read_text(encoding="utf-8")))
        problem = sidecar_binding_problem(
            document,
            game="chrono-trigger",
            source_format=source_format,
            target_format=target_format,
            source_slot=source_slot,
        )
        if problem is not None:
            raise SidecarError(problem)
    except (OSError, ValueError, SidecarError) as exc:
        if paths.input_origin == "explicit" or paths.mode is SidecarMode.REQUIRED:
            raise SaveconvError(f"sidecar {path} cannot be used: {exc}") from exc
        return SidecarInput(
            report={
                "path": str(path),
                "origin": paths.input_origin,
                "status": "ignored",
                "reason": str(exc),
            }
        )
    return SidecarInput(
        entries=document.entries,
        report={
            "path": str(path),
            "origin": paths.input_origin,
            "status": "applied",
            "reason": None,
        },
    )


def sidecar_file(paths: SidecarPaths, report: ConversionReport) -> tuple[Path, bytes] | None:
    """Return the sidecar to stage with a real write, if any.

    A sidecar is written when the plan captured values, or to supersede an
    older sidecar that would otherwise describe a previous output.
    """

    path = paths.output_path
    if path is None or (not report.sidecar_captures and not path.exists()):
        return None
    document = build_sidecar_document(report.meta, report.sidecar_captures)
    payload = json.dumps(document.to_dict(), ensure_ascii=False, indent=2) + "\n"
    return path, payload.encode("utf-8")


def annotate_report(
    report: ConversionReport,
    *,
    sidecar_input: SidecarInput,
    written: Path | None,
    dry_run: bool,
) -> ConversionReport:
    """Record sidecar file activity in the conversion report."""

    return replace(
        report,
        sidecar_input=sidecar_input.report,
        sidecar_output_path=None if written is None else str(written),
        sidecar_written=None if dry_run else written is not None,
    )
