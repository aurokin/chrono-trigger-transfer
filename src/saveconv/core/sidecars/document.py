"""Restoration sidecar documents written beside lossy conversion outputs.

A sidecar holds source values the destination could not represent, each bound
to the value actually exported. It is only a hint for a later return trip:
binding checks here decide whether a document belongs to that return trip, and
game planners decide field by field whether the returning save still holds the
exported value.

Lineage markers are monotonic progress counters (for example play time, save
count and total EXP) read from the exported slot. The native SNES save count
wraps; a lower count is consistent with continuation when the clock has not
regressed. A New Game+ start resets the play clock on both platforms and the SNES
save count, so those markers may be lower when the returning save is in a New Game+
cycle that can have begun after the export (:class:`CycleEvidence`). Other counters
cannot decrease during continuation, so a decrease shows the sidecar belongs to a
different or overwritten save. This is plausibility, not cryptographic proof; the
per-field value check still applies.

Schema version 2 adds a ``story`` object: the story record exactly as written
to the exported slot (the ancestor), the source's full story record (the
origin), a hash of the origin slot without its re-save-only fields and the
profile that wrote the export. Records are named byte regions whose meaning the
game defines; an older version 2 story without ``profile_id`` reads as ``None``.
Version 1 documents still
load, with no story. A missing or malformed version 2 story never discards the
restorable entries: the document loads with an :class:`UnreadableSidecarStory`.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import cast

from saveconv.core.errors import SaveconvError
from saveconv.core.plans.conversion_plan import PlanMeta, SidecarCapture
from saveconv.core.sidecars.manifest import DEFAULT_SIDECAR_FILENAME_SUFFIX

SIDECAR_SCHEMA_ID = "saveconv.restoration-sidecar"
SIDECAR_SCHEMA_VERSION = 2
_READABLE_SCHEMA_VERSIONS = frozenset((1, SIDECAR_SCHEMA_VERSION))
_LINEAGE_MARKERS = frozenset({
    "canonical.progress.timer", "canonical.resources.save_count",
    *(f"canonical.characters.{name}.exp" for name in
      ("Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus")),
})


class SidecarError(SaveconvError):
    """Raised when a sidecar document is malformed or bound to another export."""


@dataclass(frozen=True, slots=True)
class CycleEvidence:
    """Whether the exported and the returning slot are in a New Game+ cycle.

    ``exported`` is ``None`` when the document does not show the exported slot's cycle
    (no readable story ancestor). A first-cycle export returning in a New Game+ cycle
    proves that a cycle started since the export. The game does not number cycles, so
    between two New Game+ slots only ``clock_restarted`` (the returning play clock is
    below the exported one, which continued play never produces) shows a later cycle.
    That is as plausible as the rest of the lineage check: another New Game+ save whose
    characters all have at least the exported EXP fits too.
    """

    exported: bool | None
    returning: bool
    clock_restarted: bool = False

    @property
    def started_since_export(self) -> bool:
        if self.exported is None or not self.returning:
            return False
        return not self.exported or self.clock_restarted


@dataclass(frozen=True, slots=True)
class SidecarExport:
    """Identity of the conversion that wrote the sidecar (0-based slots)."""

    game: str
    source_format: str
    target_format: str
    target_profile: str
    source_slot: int
    target_slot: int


@dataclass(frozen=True, slots=True)
class SidecarStory:
    """Story records bound to one export (schema version 2).

    ``ancestor`` is the record as written to the exported slot, ``origin`` the
    source slot's record, and ``origin_settled_sha256`` the source slot hash
    without save count, timer and other re-save-only bytes. Both records map
    game-defined region names to raw bytes. ``profile_id`` names the capability
    profile of the export; it is ``None`` when the document predates it.
    """

    ancestor: Mapping[str, bytes]
    origin: Mapping[str, bytes]
    origin_settled_sha256: str
    profile_id: str | None = None

    def to_dict(self) -> dict[str, object]:
        """Serialize records as lower-case hex strings."""

        return {
            "ancestor": {name: data.hex() for name, data in self.ancestor.items()},
            "origin": {name: data.hex() for name, data in self.origin.items()},
            "origin_settled_sha256": self.origin_settled_sha256,
            "profile_id": self.profile_id,
        }


@dataclass(frozen=True, slots=True)
class UnreadableSidecarStory:
    """A version 2 story that failed validation; ``reason`` says why."""

    reason: str


@dataclass(frozen=True, slots=True)
class SidecarDocument:
    """One parsed or newly built restoration sidecar."""

    export: SidecarExport
    entries: tuple[SidecarCapture, ...]
    lineage: Mapping[str, int] = field(default_factory=dict[str, int])
    story: SidecarStory | UnreadableSidecarStory | None = None

    def to_dict(self) -> dict[str, object]:
        """Serialize to the shape described by ``conversion-sidecar.schema.json``."""

        return {
            "schema": SIDECAR_SCHEMA_ID,
            "schema_version": SIDECAR_SCHEMA_VERSION,
            "export": asdict(self.export),
            "lineage": dict(self.lineage),
            "entries": [asdict(entry) for entry in self.entries],
            "story": self.story.to_dict() if isinstance(self.story, SidecarStory) else None,
        }


def sidecar_path_for(save_path: Path) -> Path:
    """Return the sidecar path paired with one save file (full name plus suffix)."""

    return save_path.with_name(save_path.name + DEFAULT_SIDECAR_FILENAME_SUFFIX)


def build_sidecar_document(
    meta: PlanMeta,
    captures: tuple[SidecarCapture, ...],
    lineage: Mapping[str, int],
    story: SidecarStory | None = None,
) -> SidecarDocument:
    """Build a sidecar for one executed conversion whose meta names the output format.

    ``lineage`` holds the monotonic progress markers decoded from the output slot.
    """

    if meta.source_slot is None or meta.target_slot is None:
        raise SidecarError("sidecar export requires explicit source and target slots")
    return SidecarDocument(
        export=SidecarExport(
            game=meta.game,
            source_format=meta.source_format,
            target_format=meta.target_format,
            target_profile=meta.target_profile,
            source_slot=meta.source_slot,
            target_slot=meta.target_slot,
        ),
        entries=captures,
        lineage=dict(lineage),
        story=story,
    )


def _mapping(value: object, label: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise SidecarError(f"sidecar {label} must be an object")
    return cast(dict[str, object], value)


def validate_sidecar_text(value: str, label: str) -> str:
    """Reject JSON lone surrogates before a capture reaches UTF-8 report serialization."""

    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise SidecarError(f"sidecar {label} must be valid Unicode text") from exc
    return value


def _validate_text_tree(value: object) -> None:
    """Validate all input text, including metadata keys and optional story records."""

    pending = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            validate_sidecar_text(item, "text")
        elif isinstance(item, dict):
            mapping = cast(dict[str, object], item)
            for key in mapping:
                validate_sidecar_text(key, "metadata key")
            pending.extend(mapping.values())
        elif isinstance(item, list):
            pending.extend(cast(list[object], item))


def _string(mapping: dict[str, object], key: str, label: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value:
        raise SidecarError(f"sidecar {label}.{key} must be a non-empty string")
    return validate_sidecar_text(value, f"{label}.{key}")


def _slot(mapping: dict[str, object], key: str) -> int:
    value = mapping.get(key)
    if type(value) is not int or value < 0:
        raise SidecarError(f"sidecar export.{key} must be a 0-based slot index")
    return value


def _value(mapping: dict[str, object], key: str) -> str | int:
    value = mapping.get(key)
    if isinstance(value, str):
        return validate_sidecar_text(value, f"entries[].{key}")
    if type(value) is int:
        return value
    raise SidecarError(f"sidecar entries[].{key} must be a string or integer")


def _parse_lineage(raw: object) -> dict[str, int]:
    lineage = _mapping(raw, "lineage")
    for key, value in lineage.items():
        if key not in _LINEAGE_MARKERS:
            raise SidecarError(f"sidecar lineage has unknown marker {key!r}")
        if type(value) is not int or value < 0:
            raise SidecarError(f"sidecar lineage.{key} must be a non-negative integer")
    return cast(dict[str, int], lineage)


def _parse_record(raw: object, label: str) -> dict[str, bytes]:
    record = _mapping(raw, label)
    regions: dict[str, bytes] = {}
    for name, value in record.items():
        if not isinstance(value, str):
            raise SidecarError(f"sidecar {label}.{name} must be a hex string")
        try:
            regions[name] = bytes.fromhex(value)
        except ValueError as exc:
            raise SidecarError(f"sidecar {label}.{name} must be a hex string") from exc
    return regions


def _parse_story(document: dict[str, object]) -> SidecarStory | UnreadableSidecarStory | None:
    if "story" not in document:
        return UnreadableSidecarStory("sidecar schema_version 2 requires story")
    raw = document["story"]
    if raw is None:
        return None
    try:
        return _parse_story_object(raw)
    except SidecarError as exc:
        return UnreadableSidecarStory(str(exc))


def _parse_story_object(raw: object) -> SidecarStory:
    story = _mapping(raw, "story")
    digest = _string(story, "origin_settled_sha256", "story")
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        raise SidecarError("sidecar story.origin_settled_sha256 must be a SHA-256 hex digest")
    profile_id = None if story.get("profile_id") is None else _string(story, "profile_id", "story")
    return SidecarStory(
        ancestor=_parse_record(story.get("ancestor"), "story.ancestor"),
        origin=_parse_record(story.get("origin"), "story.origin"),
        origin_settled_sha256=digest,
        profile_id=profile_id,
    )


def _parse_entry(raw: object) -> SidecarCapture:
    entry = _mapping(raw, "entries[]")
    return SidecarCapture(
        field=_string(entry, "field", "entries[]"),
        original_value=_value(entry, "original_value"),
        exported_value=_value(entry, "exported_value"),
        reason=_string(entry, "reason", "entries[]"),
    )


def parse_sidecar_document(payload: object) -> SidecarDocument:
    """Validate untrusted JSON and return a sidecar document."""

    _validate_text_tree(payload)
    document = _mapping(payload, "document")
    if document.get("schema") != SIDECAR_SCHEMA_ID:
        raise SidecarError(f"sidecar schema must be {SIDECAR_SCHEMA_ID!r}")
    version = document.get("schema_version")
    if type(version) is not int or version not in _READABLE_SCHEMA_VERSIONS:
        raise SidecarError(f"unsupported sidecar schema_version: {version!r}")
    if version == 1 and "story" in document:
        raise SidecarError("sidecar schema_version 1 has no story")
    export = _mapping(document.get("export"), "export")
    raw_entries = document.get("entries")
    if not isinstance(raw_entries, list):
        raise SidecarError("sidecar entries must be a list")
    entries = tuple(_parse_entry(item) for item in cast(list[object], raw_entries))
    fields = [entry.field for entry in entries]
    if len(set(fields)) != len(fields):
        raise SidecarError("sidecar entries must not repeat a field")
    return SidecarDocument(
        export=SidecarExport(
            game=_string(export, "game", "export"),
            source_format=_string(export, "source_format", "export"),
            target_format=_string(export, "target_format", "export"),
            target_profile=_string(export, "target_profile", "export"),
            source_slot=_slot(export, "source_slot"),
            target_slot=_slot(export, "target_slot"),
        ),
        entries=entries,
        lineage=_parse_lineage(document.get("lineage")),
        story=None if version == 1 else _parse_story(document),
    )


def _platform(format_id: str) -> str:
    """Collapse wrapper variants such as ``ds-raw``/``ds-dsv`` to their platform."""

    return format_id.split("-", 1)[0]


def _identity_problem(
    export: SidecarExport,
    *,
    game: str,
    source_format: str,
    target_format: str,
    source_slot: int,
) -> str | None:
    if export.game != game:
        return f"sidecar was written for game {export.game!r}"
    if _platform(export.target_format) != _platform(source_format):
        return (
            f"sidecar describes a {export.target_format} export, not a "
            f"{source_format} source"
        )
    if _platform(export.source_format) != _platform(target_format):
        return (
            f"sidecar restores {export.source_format} values, not {target_format} values"
        )
    if export.target_slot != source_slot:
        return (
            f"sidecar describes exported slot {export.target_slot + 1}, "
            f"not source slot {source_slot + 1}"
        )
    return None


_TIMER = "canonical.progress.timer"
_SAVE_COUNT = "canonical.resources.save_count"
# Native play-clock caps in seconds. A clock stopped there no longer advances.
_TIMER_CAPS: dict[str, int] = {"ds": 359_940, "snes": 359_999}


def clock_restarted(
    exported: Mapping[str, int], returning: Mapping[str, int], *, source_format: str
) -> bool:
    """Whether the returning play clock is below the exported one.

    A clock stopped at the native cap is not: older exports could record more than the
    cap, which the game brings down on save.
    """

    recorded, current = exported.get(_TIMER), returning.get(_TIMER)
    if recorded is None or current is None:
        return False
    return current < recorded and current != _TIMER_CAPS.get(_platform(source_format))


def _lineage_problem(
    exported: Mapping[str, int], returning: Mapping[str, int], *,
    snes_count_wrap: bool, timer_cap: int | None, cycle: CycleEvidence | None,
) -> str | None:
    if not exported:
        return "sidecar records no lineage markers, so descent cannot be checked"
    # Older exports could exceed a native clock cap; the game normalizes them
    # on save. Normalize only this marker, retaining every other lineage guard.
    if timer_cap is not None and returning.get(_TIMER) == timer_cap:
        exported = {**exported, _TIMER: min(exported.get(_TIMER, timer_cap), timer_cap)}
    # New Game+ resets the clock on both platforms and the save count on SNES only.
    reset = {_TIMER, *((_SAVE_COUNT,) if snes_count_wrap else ())}
    new_cycle = cycle is not None and cycle.started_since_export
    for marker, value in exported.items():
        current = returning.get(marker)
        if current is None:
            return f"source lacks lineage marker {marker}"
        if current < value and not (new_cycle and marker in reset) and not _count_wrapped(
            marker, exported, returning, snes_count_wrap
        ):
            return (
                f"source {marker} is {current}, below the exported {value}; "
                "the source is not a continuation of the export"
            )
    return None


def _count_wrapped(
    marker: str, exported: Mapping[str, int], returning: Mapping[str, int], allowed: bool
) -> bool:
    """A wrapping SNES save count is consistent with a nonregressed play clock.

    Equality also admits a saturated clock, which native SNES play cannot advance.
    """

    return (
        allowed
        and marker == _SAVE_COUNT
        and _TIMER in exported
        and returning.get(_TIMER, -1) >= exported[_TIMER]
    )

def sidecar_binding_problem(
    document: SidecarDocument,
    *,
    game: str,
    source_format: str,
    target_format: str,
    source_slot: int,
    source_lineage: Mapping[str, int],
    cycle: CycleEvidence | None = None,
) -> str | None:
    """Return why a sidecar does not belong to this return trip, or ``None``.

    A return trip reads the exported platform and slot, writes back to the
    platform the export came from, and must not have regressed any lineage
    marker recorded at export, except the markers a New Game+ start resets when
    ``cycle`` shows that one can have begun since the export. The clock comparison
    of ``cycle`` is filled in here from the two lineages.
    """

    chrono_trigger = game == "chrono-trigger"
    cycle = (
        replace(cycle, clock_restarted=clock_restarted(
            document.lineage, source_lineage, source_format=source_format
        ))
        if cycle is not None and chrono_trigger
        else None
    )
    return _identity_problem(
        document.export,
        game=game,
        source_format=source_format,
        target_format=target_format,
        source_slot=source_slot,
    ) or _lineage_problem(
        document.lineage, source_lineage,
        timer_cap=_TIMER_CAPS.get(_platform(source_format)) if chrono_trigger else None,
        snes_count_wrap=chrono_trigger and _platform(source_format) == "snes",
        cycle=cycle,
    )
