"""Restoration-sidecar file handling for conversion commands.

Discovery reads ``<source>.restoration.json`` beside the source, with the legacy
``<source>.saveconv.sidecar.json`` as a fallback. Positional conversions write
``<output>.restoration.json``; the transitional Steam commands keep the legacy name.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal

from saveconv.core.errors import SaveconvError
from saveconv.core.json_input import read_json
from saveconv.core.plans.conversion_plan import PlanMeta, SidecarCapture
from saveconv.core.plans.report import ConversionReport, SidecarInputPayload
from saveconv.core.policies.mismatch_policy import SidecarMode
from saveconv.core.sidecars.document import (
    SidecarDocument,
    SidecarError,
    SidecarStory,
    UnreadableSidecarStory,
    build_sidecar_document,
    parse_sidecar_document,
    sidecar_binding_problem,
    sidecar_path_for,
)
from saveconv.games.chrono_trigger.sidecar_lineage import cycle_evidence, record_new_game_plus
from saveconv.games.chrono_trigger.sidecar_validation import validate_sidecar_entries

SidecarOrigin = Literal["explicit", "discovered"]


@dataclass(frozen=True, slots=True)
class SidecarPaths:
    """Sidecar files one conversion command may read and write."""

    mode: SidecarMode
    input_path: Path | None = None
    input_origin: SidecarOrigin = "discovered"
    output_path: Path | None = None
    search_folder: Path | None = None

    def collision_paths(self) -> list[tuple[str, Path]]:
        """Return labelled paths for the shared input/output alias guard."""

        paths: list[tuple[str, Path]] = []
        if self.input_path is not None:
            label = "restoration file" if self.input_origin == "explicit" else "discovered sidecar"
            paths.append((label, self.input_path))
        if self.output_path is not None:
            paths.append(("output sidecar", self.output_path))
        return paths


@dataclass(frozen=True, slots=True)
class SidecarInput:
    """Entries and story records from a sidecar bound to this return trip, plus its report."""

    entries: tuple[SidecarCapture, ...] = ()
    candidates: tuple[str, ...] = ()
    report: SidecarInputPayload | None = None
    # Story ancestor/origin (schema version 2): the story report's delta reads it.
    story: SidecarStory | UnreadableSidecarStory | None = None
    # Progress markers recorded at export; planners compare the play clock with the source's.
    lineage: Mapping[str, int] | None = None


def locate_sidecars(
    args: argparse.Namespace,
    *,
    mode: SidecarMode,
    source_path: Path,
    output_path: Path | None,
    dry_run: bool,
) -> SidecarPaths:
    """Resolve sidecar paths without reading them; ``off`` reads nothing."""

    explicit = getattr(args, "sidecar_in", None)
    written = None if dry_run or output_path is None else Path(f"{output_path}.restoration.json")
    if mode is SidecarMode.OFF:
        return SidecarPaths(mode=mode, output_path=written)
    if explicit is not None:
        return SidecarPaths(
            mode=mode, input_path=Path(explicit), input_origin="explicit", output_path=written
        )
    discovered = Path(f"{source_path}.restoration.json")
    if not discovered.exists():
        discovered = sidecar_path_for(source_path)
    return SidecarPaths(
        mode=mode,
        input_path=discovered if discovered.exists() else None,
        search_folder=source_path.parent,
        output_path=written,
    )


def _read_document(path: Path) -> SidecarDocument:
    try:
        document = parse_sidecar_document(read_json(path))
        validate_sidecar_entries(document.entries, document.export.source_format)
        return document
    except (OSError, ValueError) as exc:
        raise SidecarError(str(exc)) from exc


def _input_record(
    paths: SidecarPaths, path: Path, status: Literal["applied", "ignored"], reason: str | None
) -> SidecarInputPayload:
    return {"path": str(path), "origin": paths.input_origin, "status": status, "reason": reason}


def _ignored_input(paths: SidecarPaths, path: Path, reason: str) -> SidecarInput:
    print(f"Restoration file {path} found but ignored: {reason}", file=sys.stderr)
    return SidecarInput(report=_input_record(paths, path, "ignored", reason))


def _discover_bound(
    paths: SidecarPaths,
    source_format: str,
    target_format: str,
    source_slot: int,
    lineage: Mapping[str, int],
    new_game_plus: bool,
) -> tuple[Path | None, tuple[str, ...]]:
    """Find a renamed restoration file in the source's folder.

    Progress markers that merely have not gone backwards also fit unrelated, more advanced
    saves, so only a file whose markers all equal the source's (the unplayed output) is
    used. Other fitting files are named for the player to confirm with ``--restoration-file``.
    """

    if paths.search_folder is None:
        return None, ()
    exact: list[Path] = []
    possible: list[Path] = []
    for candidate in sorted(
        {
            *paths.search_folder.glob("*.saveconv.sidecar.json"),
            *paths.search_folder.glob("*.restoration.json"),
        }
    ):
        try:
            document = _read_document(candidate)
        except SidecarError:
            continue
        if (
            sidecar_binding_problem(
                document,
                game="chrono-trigger",
                source_format=source_format,
                target_format=target_format,
                source_slot=source_slot,
                source_lineage=lineage,
                cycle=cycle_evidence(document.story, new_game_plus),
            )
            is None
        ):
            same = all(lineage.get(key) == value for key, value in document.lineage.items())
            (exact if same else possible).append(candidate)
    if len(exact) == 1:
        print(f"Restoration file discovered by content: {exact[0]}", file=sys.stderr)
        return exact[0], ()
    return None, tuple(str(path) for path in (exact or possible))


def load_sidecar_input(
    paths: SidecarPaths,
    *,
    source_format: str,
    target_format: str,
    source_slot: int,
    source_lineage: Callable[[], Mapping[str, int]],
    source_new_game_plus: Callable[[], bool] = lambda: False,
) -> SidecarInput:
    """Read and bind the located sidecar.

    An explicit sidecar must be readable and bound, or the command fails. A
    discovered sidecar that is bound elsewhere (another game, platform or slot,
    or a save whose lineage markers regressed) is ignored and reported in every
    mode; an unreadable discovered sidecar is an error only under ``required``.
    ``source_new_game_plus`` reads the source slot's New Game+ latch: with a first-cycle
    export it admits the markers a New Game+ start resets.
    """

    path = paths.input_path
    candidates: tuple[str, ...] = ()
    if path is None and paths.mode is not SidecarMode.OFF:
        path, candidates = _discover_bound(
            paths, source_format, target_format, source_slot, source_lineage(),
            source_new_game_plus(),
        )
    if path is None:
        return SidecarInput(candidates=candidates)
    if paths.output_path is not None and path.resolve() == paths.output_path.resolve():
        raise SaveconvError(
            "The output restoration file would replace the input restoration file; "
            "choose another --out path."
        )
    explicit = paths.input_origin == "explicit"
    try:
        document = _read_document(path)
    except SidecarError as exc:
        if explicit or paths.mode is SidecarMode.REQUIRED:
            raise SaveconvError(
                f"Restoration file {path} cannot be used: {exc}; "
                "choose --restoration-file PATH for this source slot"
            ) from exc
        return _ignored_input(paths, path, str(exc))
    problem = sidecar_binding_problem(
        document,
        game="chrono-trigger",
        source_format=source_format,
        target_format=target_format,
        source_slot=source_slot,
        source_lineage=source_lineage(),
        cycle=cycle_evidence(document.story, source_new_game_plus()),
    )
    if problem is not None:
        if explicit:
            raise SaveconvError(
                f"Restoration file {path} cannot be used: {problem}; "
                "choose --restoration-file PATH for this source slot"
            )
        return _ignored_input(paths, path, problem)
    return SidecarInput(
        entries=document.entries,
        report=_input_record(paths, path, "applied", None),
        story=document.story,
        lineage=document.lineage,
    )


def _refuse_stale_pairing(
    path: Path, meta: PlanMeta, lineage: Mapping[str, int], new_game_plus: bool
) -> None:
    """Reject ``off`` writes whose output would bind an existing, older sidecar.

    A later return trip would discover that sidecar beside the new output. It is
    left untouched when it could not bind there anyway (unreadable, another
    platform or slot, or lineage the new output does not descend from).
    ``new_game_plus`` is the new output slot's New Game+ latch.
    """

    if not path.exists():
        return
    try:
        document = _read_document(path)
    except SidecarError:
        return
    assert meta.target_slot is not None
    problem = sidecar_binding_problem(
        document,
        game=meta.game,
        source_format=meta.target_format,
        target_format=meta.source_format,
        source_slot=meta.target_slot,
        source_lineage=lineage,
        cycle=cycle_evidence(document.story, new_game_plus),
    )
    if problem is None:
        raise SaveconvError(
            f"existing sidecar {path} would pair with the new --out; "
            "remove it or enable restoration files"
        )


def sidecar_file(
    paths: SidecarPaths,
    report: ConversionReport,
    lineage: Mapping[str, int],
    story: SidecarStory | None = None,
) -> tuple[Path, bytes] | None:
    """Return the sidecar to stage with a real write, if any.

    Outside ``off``, write the current return record, superseding any older sidecar. A written
    sidecar also carries ``story``: the output's story record (the ancestor), the
    source's record (the origin), the origin settled-slot hash and the profile.
    """

    path = paths.output_path
    if path is None:
        return None
    if paths.mode is SidecarMode.OFF:
        # The written story's ancestor is the new output slot's own record.
        new_game_plus = story is not None and bool(record_new_game_plus(story.ancestor))
        _refuse_stale_pairing(path, report.meta, lineage, new_game_plus)
        # Only positional SNES/DS writes use this transaction; also protect legacy artifacts.
        legacy = path.with_name(
            path.name.removesuffix(".restoration.json") + ".saveconv.sidecar.json"
        )
        _refuse_stale_pairing(legacy, report.meta, lineage, new_game_plus)
        return None
    document = build_sidecar_document(report.meta, report.sidecar_captures, lineage, story)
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
