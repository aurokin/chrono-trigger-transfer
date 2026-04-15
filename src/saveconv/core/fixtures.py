"""Fixture provenance helpers for local and public save samples."""

from __future__ import annotations

import hashlib
import json
import os
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal, Never, Protocol, cast

from saveconv.core.errors import FixtureManifestError, SaveconvError
from saveconv.games.chrono_trigger.adapters.ds import (
    CAT_FOOD_OFFSET,
    EPOCH_NAME_OFFSET,
    MONEY_OFFSET,
    NAME_TEXT_LENGTH,
    PARTY_OFFSET,
    PARTY_SIZE,
    SAVE_COUNT_OFFSET,
    SILVER_POINTS_OFFSET,
    DsSaveAdapter,
    decode_ds_text,
    decode_slot_names,
    read_u32le,
)
from saveconv.games.chrono_trigger.adapters.ds import (
    CHECKSUM_SIZE as DS_CHECKSUM_SIZE,
)
from saveconv.games.chrono_trigger.adapters.ds import (
    SLOT_COUNT as DS_SLOT_COUNT,
)
from saveconv.games.chrono_trigger.adapters.ds_dsv import (
    DsDsvAdapter,
    classify_dsv_candidate,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    SLOT_COUNT as SNES_SLOT_COUNT,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    SnesSaveAdapter,
    is_empty_slot,
)

FixtureFormat = Literal["snes-raw", "ds-raw", "ds-dsv"]
FixtureConfidence = Literal["high", "medium", "low"]
FixtureUsage = Literal["regression", "exploration"]
FixtureOriginKind = Literal[
    "public_archive",
    "public_page",
    "local_capture",
    "generated",
    "external_repo",
]

_FORMAT_ORDER: Final[tuple[FixtureFormat, ...]] = ("snes-raw", "ds-raw", "ds-dsv")
_CONFIDENCE_VALUES: Final[set[str]] = {"high", "medium", "low"}
_USAGE_VALUES: Final[set[str]] = {"regression", "exploration"}
_ORIGIN_KIND_VALUES: Final[set[str]] = {
    "public_archive",
    "public_page",
    "local_capture",
    "generated",
    "external_repo",
}
_MANIFEST_KEYS: Final[frozenset[str]] = frozenset({"version", "fixtures"})
_FIXTURE_KEYS: Final[frozenset[str]] = frozenset(
    {
        "fixture_id",
        "path",
        "format",
        "wrapper",
        "size_bytes",
        "sha256",
        "origin",
        "slot_summary",
        "proves",
        "confidence",
        "usage",
        "notes",
        "experiment",
    }
)
_ORIGIN_KEYS: Final[frozenset[str]] = frozenset({"kind", "source_url", "detail"})
_SLOT_SUMMARY_KEYS: Final[frozenset[str]] = frozenset({"slot_count", "occupied_slots"})
_EXPERIMENT_KEYS: Final[frozenset[str]] = frozenset({"family", "role", "focus_domains"})
_EXPERIMENT_ROLE_VALUES: Final[set[str]] = {"before", "after", "reference"}
_EXPERIMENT_FOCUS_DOMAIN_VALUES: Final[set[str]] = {
    "names",
    "resources",
    "party",
    "characters",
    "inventory",
    "progress",
    "diagnostic",
}


class _BytesParser(Protocol):
    """Callable parser signature used by fixture probing."""

    def __call__(self, raw_bytes: bytes) -> object: ...


@dataclass(frozen=True, slots=True)
class FixtureProbe:
    """Fingerprint and format-detection summary for one local fixture file."""

    path: str
    size_bytes: int
    sha256: str
    detected_formats: tuple[FixtureFormat, ...]

    def to_dict(self) -> dict[str, object]:
        """Serialize to a stable JSON-friendly dictionary."""

        return {
            "path": self.path,
            "size_bytes": self.size_bytes,
            "sha256": self.sha256,
            "detected_formats": list(self.detected_formats),
        }


def _normalize_path(path: Path) -> Path:
    """Return a stable path identity for duplicate checks."""

    return path.expanduser().resolve(strict=False)


def _sha256_hex(raw_bytes: bytes) -> str:
    """Return the lowercase SHA-256 digest for one payload."""

    return hashlib.sha256(raw_bytes).hexdigest()


def _load_json_object(path: Path) -> dict[str, object]:
    """Load one UTF-8 JSON object from disk."""

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise FixtureManifestError(f"{path} is not valid JSON: {exc.msg}") from exc
    if not isinstance(payload, dict):
        raise FixtureManifestError(f"{path} must contain a top-level JSON object")
    return cast(dict[str, object], payload)


def _require_str(mapping: dict[str, object], key: str, *, context: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or value == "":
        raise FixtureManifestError(f"{context}.{key} must be a non-empty string")
    return value


def _require_int(mapping: dict[str, object], key: str, *, context: str, minimum: int = 0) -> int:
    value = mapping.get(key)
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise FixtureManifestError(f"{context}.{key} must be an integer >= {minimum}")
    return value


def _require_object(mapping: dict[str, object], key: str, *, context: str) -> dict[str, object]:
    value = mapping.get(key)
    if not isinstance(value, dict):
        raise FixtureManifestError(f"{context}.{key} must be an object")
    return cast(dict[str, object], value)


def _require_string_list(
    mapping: dict[str, object],
    key: str,
    *,
    context: str,
    minimum_length: int = 1,
) -> list[str]:
    value_unknown = mapping.get(key)
    if not isinstance(value_unknown, list):
        raise FixtureManifestError(f"{context}.{key} must be a list")
    value = cast(list[object], value_unknown)
    out: list[str] = []
    for index, item in enumerate(value):
        if not isinstance(item, str) or item == "":
            raise FixtureManifestError(
                f"{context}.{key}[{index}] must be a non-empty string"
            )
        out.append(item)
    if len(out) < minimum_length:
        raise FixtureManifestError(
            f"{context}.{key} must contain at least {minimum_length} item(s)"
        )
    return out


def _require_choice(
    *,
    value: str,
    context: str,
    choices: set[str],
) -> str:
    if value not in choices:
        allowed = ", ".join(sorted(choices))
        raise FixtureManifestError(f"{context} must be one of: {allowed}")
    return value


def _require_only_keys(
    mapping: dict[str, object], *, context: str, allowed_keys: frozenset[str]
) -> None:
    """Reject unexpected object keys so runtime validation matches the schema."""

    unexpected = sorted(key for key in mapping if key not in allowed_keys)
    if unexpected:
        joined = ", ".join(unexpected)
        raise FixtureManifestError(f"{context} has unsupported keys: {joined}")


def _append_detected_format(
    detected_formats: list[FixtureFormat],
    *,
    format_id: FixtureFormat,
    parser: _BytesParser,
    raw_bytes: bytes,
) -> None:
    """Append one format id when its parser succeeds."""

    try:
        parser(raw_bytes)
    except SaveconvError:
        return
    detected_formats.append(format_id)


def probe_fixture_file(path: Path) -> FixtureProbe:
    """Fingerprint one local fixture and report which save formats parse successfully."""

    if not path.exists():
        raise FixtureManifestError(f"{path} does not exist")
    if not path.is_file():
        raise FixtureManifestError(f"{path} must be a regular file")
    try:
        raw_bytes = path.read_bytes()
    except OSError as exc:
        raise FixtureManifestError(f"{path} could not be read: {exc.strerror or exc}") from exc
    detected_formats: list[FixtureFormat] = []
    _append_detected_format(
        detected_formats,
        format_id="snes-raw",
        parser=SnesSaveAdapter().parse,
        raw_bytes=raw_bytes,
    )
    dsv_candidate = classify_dsv_candidate(raw_bytes)
    if dsv_candidate == "ambiguous_dsv_candidate":
        raise FixtureManifestError(f"{path} is an ambiguous DeSmuME footer candidate")
    if dsv_candidate == "valid_dsv":
        detected_formats.append("ds-dsv")
    else:
        _append_detected_format(
            detected_formats,
            format_id="ds-raw",
            parser=DsSaveAdapter().parse,
            raw_bytes=raw_bytes,
        )
    return FixtureProbe(
        path=str(path),
        size_bytes=len(raw_bytes),
        sha256=_sha256_hex(raw_bytes),
        detected_formats=tuple(detected_formats),
    )


def index_fixture_corpus(root: Path) -> dict[str, object]:
    """Recursively index likely local save fixtures under one root path."""

    if not root.exists():
        raise FixtureManifestError(f"{root} does not exist")
    candidate_paths = list(_iter_fixture_candidate_paths(root))
    format_counts: Counter[str] = Counter()
    indexed_files: list[dict[str, object]] = []
    errors: list[dict[str, object]] = []

    for path in candidate_paths:
        try:
            probe = probe_fixture_file(path)
        except FixtureManifestError as exc:
            errors.append({"path": str(path), "error": str(exc)})
            continue
        detected_formats = list(probe.detected_formats)
        if not detected_formats:
            errors.append(
                {
                    "path": str(path),
                    "error": f"{path} did not match any known fixture format",
                }
            )
            continue
        slot_summary = None
        if len(detected_formats) == 1:
            slot_summary = _derive_slot_summary(
                fixture_path=path,
                format_id=detected_formats[0],
            )
            format_counts[detected_formats[0]] += 1
        indexed_files.append(
            {
                "path": probe.path,
                "size_bytes": probe.size_bytes,
                "sha256": probe.sha256,
                "detected_formats": detected_formats,
                "slot_summary": slot_summary,
            }
        )

    return {
        "root": str(root),
        "candidate_file_count": len(candidate_paths),
        "indexed_file_count": len(indexed_files),
        "error_count": len(errors),
        "format_counts": {
            format_id: format_counts.get(format_id, 0) for format_id in _FORMAT_ORDER
        },
        "indexed_files": indexed_files,
        "errors": errors,
    }


def validate_fixture_manifest(manifest_path: Path) -> dict[str, object]:
    """Validate one fixture manifest against local files and claimed formats."""

    payload = _load_json_object(manifest_path)
    _require_only_keys(payload, context="manifest", allowed_keys=_MANIFEST_KEYS)
    version = _require_int(payload, "version", context="manifest", minimum=1)
    if version != 1:
        raise FixtureManifestError("manifest.version must equal 1")
    fixtures_unknown = payload.get("fixtures")
    if not isinstance(fixtures_unknown, list):
        raise FixtureManifestError("manifest.fixtures must contain at least one fixture")
    fixtures_value = cast(list[object], fixtures_unknown)
    if len(fixtures_value) == 0:
        raise FixtureManifestError("manifest.fixtures must contain at least one fixture")

    seen_ids: set[str] = set()
    seen_paths: dict[Path, tuple[str, Path]] = {}
    validated_fixtures: list[dict[str, object]] = []
    format_counts: dict[str, int] = {format_id: 0 for format_id in _FORMAT_ORDER}
    usage_counts: dict[str, int] = {usage: 0 for usage in sorted(_USAGE_VALUES)}

    for index, fixture_value in enumerate(fixtures_value):
        validated = _validate_fixture_entry(
            fixture_value=fixture_value,
            fixture_index=index,
            manifest_path=manifest_path,
            seen_ids=seen_ids,
            seen_paths=seen_paths,
        )
        format_counts[cast(str, validated["format"])] += 1
        for usage_value in cast(list[str], validated["usage"]):
            usage_counts[usage_value] += 1
        validated_fixtures.append(validated)

    return {
        "manifest_path": str(manifest_path),
        "version": 1,
        "fixture_count": len(validated_fixtures),
        "format_counts": format_counts,
        "usage_counts": usage_counts,
        "fixtures": validated_fixtures,
    }


def _iter_fixture_candidate_paths(root: Path):
    """Yield likely save-fixture paths under ``root`` in stable order."""

    candidate_suffixes = {".sav", ".srm", ".dsv"}
    if root.is_file():
        if root.suffix.lower() in candidate_suffixes:
            yield root
        return
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix.lower() in candidate_suffixes:
            yield path


def _require_int_list(
    mapping: dict[str, object],
    key: str,
    *,
    context: str,
    minimum: int,
) -> list[int]:
    value_unknown = mapping.get(key)
    if not isinstance(value_unknown, list):
        raise FixtureManifestError(f"{context}.{key} must be a list")
    value = cast(list[object], value_unknown)
    out: list[int] = []
    for index, item in enumerate(value):
        if not isinstance(item, int) or isinstance(item, bool) or item < minimum:
            raise FixtureManifestError(
                f"{context}.{key}[{index}] must be an integer >= {minimum}"
            )
        out.append(item)
    return out


def _validate_fixture_entry(
    *,
    fixture_value: object,
    fixture_index: int,
    manifest_path: Path,
    seen_ids: set[str],
    seen_paths: dict[Path, tuple[str, Path]],
) -> dict[str, object]:
    context = f"fixtures[{fixture_index}]"
    if not isinstance(fixture_value, dict):
        raise FixtureManifestError(f"{context} must be an object")
    fixture = cast(dict[str, object], fixture_value)
    _require_only_keys(fixture, context=context, allowed_keys=_FIXTURE_KEYS)
    fixture_id = _require_str(fixture, "fixture_id", context=context)
    if fixture_id in seen_ids:
        raise FixtureManifestError(f"duplicate fixture_id: {fixture_id}")
    seen_ids.add(fixture_id)

    fixture_path = _resolve_fixture_path(
        manifest_path=manifest_path,
        relative_path=_require_str(fixture, "path", context=context),
    )
    normalized_path = _normalize_path(fixture_path)
    previous_entry = seen_paths.get(normalized_path)
    if previous_entry is not None:
        raise FixtureManifestError(
            f"{context}.path reuses the same file as fixture_id {previous_entry[0]}"
        )
    existing_identity_fixture = _find_existing_fixture_identity(
        fixture_path=fixture_path,
        seen_paths=seen_paths,
    )
    if existing_identity_fixture is not None:
        raise FixtureManifestError(
            f"{context}.path reuses the same file as fixture_id {existing_identity_fixture}"
        )
    seen_paths[normalized_path] = (fixture_id, fixture_path)

    format_id = cast(
        FixtureFormat,
        _require_choice(
            value=_require_str(fixture, "format", context=context),
            context=f"{context}.format",
            choices=set(_FORMAT_ORDER),
        ),
    )
    wrapper = _validate_fixture_wrapper(fixture, context=context, format_id=format_id)
    size_bytes = _require_int(fixture, "size_bytes", context=context, minimum=1)
    sha256 = _validate_fixture_sha256(fixture, context=context)
    probe = _validate_fixture_file(
        fixture_path=fixture_path,
        context=context,
        size_bytes=size_bytes,
        sha256=sha256,
        format_id=format_id,
    )
    _validate_fixture_origin(fixture, context=context)
    has_experiment = "experiment" in fixture
    experiment = _validate_fixture_experiment(fixture, context=context)
    slot_summary = _validate_slot_summary(
        fixture,
        context=context,
        fixture_path=fixture_path,
        format_id=format_id,
    )
    proves = _require_string_list(fixture, "proves", context=context, minimum_length=1)
    confidence = _require_choice(
        value=_require_str(fixture, "confidence", context=context),
        context=f"{context}.confidence",
        choices=_CONFIDENCE_VALUES,
    )
    usage = _validate_fixture_usage(fixture, context=context)
    notes = _require_string_list(fixture, "notes", context=context, minimum_length=0)
    validated_fixture: dict[str, object] = {
        "fixture_id": fixture_id,
        "path": str(fixture_path),
        "format": format_id,
        "wrapper": wrapper,
        "size_bytes": size_bytes,
        "sha256": sha256,
        "detected_formats": list(probe.detected_formats),
        "slot_summary": slot_summary,
        "proves": list(proves),
        "confidence": confidence,
        "usage": list(usage),
        "notes": list(notes),
    }
    if has_experiment:
        validated_fixture["experiment"] = experiment
    return validated_fixture


def _resolve_fixture_path(*, manifest_path: Path, relative_path: str) -> Path:
    fixture_path = Path(relative_path)
    if fixture_path.is_absolute():
        return fixture_path
    return manifest_path.parent / fixture_path


def _same_file_identity(left: Path, right: Path) -> bool:
    """Return whether two existing paths refer to the same file identity."""

    try:
        return left.samefile(right)
    except OSError as exc:
        try:
            return os.path.samestat(left.stat(), right.stat())
        except OSError as stat_exc:
            raise FixtureManifestError(
                f"could not verify file identity for existing fixture paths: {left} vs {right}"
            ) from (stat_exc if stat_exc is not exc else exc)


def _find_existing_fixture_identity(
    *, fixture_path: Path, seen_paths: dict[Path, tuple[str, Path]]
) -> str | None:
    """Return the earlier fixture id when ``fixture_path`` aliases an existing file."""

    if not fixture_path.exists() or not fixture_path.is_file():
        return None
    for fixture_id, previous_path in seen_paths.values():
        if not previous_path.exists() or not previous_path.is_file():
            continue
        if _same_file_identity(fixture_path, previous_path):
            return fixture_id
    return None


def _validate_fixture_wrapper(
    fixture: dict[str, object],
    *,
    context: str,
    format_id: FixtureFormat,
) -> Literal["raw", "dsv"]:
    wrapper = cast(
        Literal["raw", "dsv"],
        _require_choice(
            value=_require_str(fixture, "wrapper", context=context),
            context=f"{context}.wrapper",
            choices={"raw", "dsv"},
        ),
    )
    expected_wrapper = "dsv" if format_id == "ds-dsv" else "raw"
    if wrapper != expected_wrapper:
        raise FixtureManifestError(
            f"{context}.wrapper must be {expected_wrapper!r} for format {format_id!r}"
        )
    return wrapper


def _validate_fixture_sha256(fixture: dict[str, object], *, context: str) -> str:
    sha256 = _require_str(fixture, "sha256", context=context)
    if len(sha256) != 64 or any(char not in "0123456789abcdef" for char in sha256):
        raise FixtureManifestError(f"{context}.sha256 must be 64 lowercase hex characters")
    return sha256


def _validate_fixture_origin(fixture: dict[str, object], *, context: str) -> None:
    origin = _require_object(fixture, "origin", context=context)
    _require_only_keys(origin, context=f"{context}.origin", allowed_keys=_ORIGIN_KEYS)
    _require_choice(
        value=_require_str(origin, "kind", context=f"{context}.origin"),
        context=f"{context}.origin.kind",
        choices=_ORIGIN_KIND_VALUES,
    )
    source_url = origin.get("source_url")
    if source_url is not None and (not isinstance(source_url, str) or source_url == ""):
        raise FixtureManifestError(
            f"{context}.origin.source_url must be null or a non-empty string"
        )
    _require_str(origin, "detail", context=f"{context}.origin")


def _validate_fixture_experiment(
    fixture: dict[str, object], *, context: str
) -> dict[str, object] | None:
    if "experiment" not in fixture:
        return None
    experiment_value = fixture["experiment"]
    if experiment_value is None:
        raise FixtureManifestError(f"{context}.experiment must be an object")
    if not isinstance(experiment_value, dict):
        raise FixtureManifestError(f"{context}.experiment must be an object")
    experiment = cast(dict[str, object], experiment_value)
    _require_only_keys(
        experiment,
        context=f"{context}.experiment",
        allowed_keys=_EXPERIMENT_KEYS,
    )
    family = _require_str(experiment, "family", context=f"{context}.experiment")
    role = _require_choice(
        value=_require_str(experiment, "role", context=f"{context}.experiment"),
        context=f"{context}.experiment.role",
        choices=_EXPERIMENT_ROLE_VALUES,
    )
    focus_domains = _require_string_list(
        experiment,
        "focus_domains",
        context=f"{context}.experiment",
        minimum_length=1,
    )
    for index, domain in enumerate(focus_domains):
        _require_choice(
            value=domain,
            context=f"{context}.experiment.focus_domains[{index}]",
            choices=_EXPERIMENT_FOCUS_DOMAIN_VALUES,
        )
    if len(set(focus_domains)) != len(focus_domains):
        raise FixtureManifestError(f"{context}.experiment.focus_domains entries must be unique")
    return {
        "family": family,
        "role": role,
        "focus_domains": list(focus_domains),
    }


def _validate_slot_summary(
    fixture: dict[str, object],
    *,
    context: str,
    fixture_path: Path | None = None,
    format_id: FixtureFormat | None = None,
) -> dict[str, object]:
    slot_summary = _require_object(fixture, "slot_summary", context=context)
    _require_only_keys(
        slot_summary,
        context=f"{context}.slot_summary",
        allowed_keys=_SLOT_SUMMARY_KEYS,
    )
    slot_count = _require_int(
        slot_summary,
        "slot_count",
        context=f"{context}.slot_summary",
        minimum=1,
    )
    occupied_slots = _require_int_list(
        slot_summary,
        "occupied_slots",
        context=f"{context}.slot_summary",
        minimum=1,
    )
    if len(set(occupied_slots)) != len(occupied_slots):
        raise FixtureManifestError(f"{context}.slot_summary.occupied_slots must be unique")
    if any(slot > slot_count for slot in occupied_slots):
        raise FixtureManifestError(
            f"{context}.slot_summary.occupied_slots must be within 1..slot_count"
        )
    validated: dict[str, object] = {
        "slot_count": slot_count,
        "occupied_slots": list(occupied_slots),
    }
    if fixture_path is None or format_id is None:
        return validated
    derived = _derive_slot_summary(fixture_path=fixture_path, format_id=format_id)
    if validated != derived:
        raise FixtureManifestError(
            f"{context}.slot_summary does not match file-derived summary: expected {derived}"
        )
    return derived


def _validate_fixture_usage(fixture: dict[str, object], *, context: str) -> list[str]:
    usage = _require_string_list(fixture, "usage", context=context, minimum_length=1)
    invalid_usage = [value for value in usage if value not in _USAGE_VALUES]
    if invalid_usage:
        allowed = ", ".join(sorted(_USAGE_VALUES))
        raise FixtureManifestError(f"{context}.usage entries must be one of: {allowed}")
    if len(set(usage)) != len(usage):
        raise FixtureManifestError(f"{context}.usage entries must be unique")
    return usage


def _validate_fixture_file(
    *,
    fixture_path: Path,
    context: str,
    size_bytes: int,
    sha256: str,
    format_id: FixtureFormat,
) -> FixtureProbe:
    if not fixture_path.exists():
        raise FixtureManifestError(f"{context}.path does not exist: {fixture_path}")
    if not fixture_path.is_file():
        raise FixtureManifestError(f"{context}.path must be a regular file: {fixture_path}")
    probe: FixtureProbe
    try:
        probe = probe_fixture_file(fixture_path)
    except FixtureManifestError as exc:
        _raise_contextual_fixture_probe_error(
            fixture_path=fixture_path,
            context=context,
            cause=exc,
        )
    if probe.size_bytes != size_bytes:
        raise FixtureManifestError(
            f"{context}.size_bytes does not match local file size {probe.size_bytes}"
        )
    if probe.sha256 != sha256:
        raise FixtureManifestError(f"{context}.sha256 does not match local file digest")
    if format_id not in probe.detected_formats:
        detected = ", ".join(probe.detected_formats) or "none"
        raise FixtureManifestError(
            f"{context}.format {format_id!r} does not match detected formats: {detected}"
        )
    return probe


def _raise_contextual_fixture_probe_error(
    *,
    fixture_path: Path,
    context: str,
    cause: FixtureManifestError,
) -> Never:
    """Re-raise probe errors with manifest-entry context."""

    message = str(cause)
    if message.startswith(f"{fixture_path} does not exist"):
        raise FixtureManifestError(f"{context}.path does not exist: {fixture_path}") from cause
    if message.startswith(f"{fixture_path} must be a regular file"):
        raise FixtureManifestError(
            f"{context}.path must be a regular file: {fixture_path}"
        ) from cause
    if message.startswith(f"{fixture_path} could not be read:"):
        detail = message.removeprefix(f"{fixture_path} could not be read: ").strip()
        raise FixtureManifestError(
            f"{context}.path could not be read: {fixture_path} ({detail})"
        ) from cause
    if message.endswith("is an ambiguous DeSmuME footer candidate"):
        raise FixtureManifestError(
            f"{context}.path is an ambiguous DeSmuME footer candidate: {fixture_path}"
        ) from cause
    raise cause


def _derive_slot_summary(*, fixture_path: Path, format_id: FixtureFormat) -> dict[str, object]:
    """Return the file-derived slot summary for one validated fixture."""

    raw_bytes = fixture_path.read_bytes()
    if format_id == "snes-raw":
        save_file = SnesSaveAdapter().parse(raw_bytes)
        occupied_slots = [
            slot.index + 1 for slot in save_file.slots if not is_empty_slot(slot.data)
        ]
        derived: dict[str, object] = {
            "slot_count": SNES_SLOT_COUNT,
            "occupied_slots": occupied_slots,
        }
        return derived
    if format_id == "ds-dsv":
        raw_bytes = DsDsvAdapter().unwrap(raw_bytes)
    return _derive_ds_slot_summary(raw_bytes)


def _derive_ds_slot_summary(raw_bytes: bytes) -> dict[str, object]:
    """Return the occupied-slot summary for one raw DS payload."""

    adapter = DsSaveAdapter()
    save_file = adapter.parse(raw_bytes)
    occupied_slots = [
        slot.index + 1
        for slot in save_file.slots
        if _is_meaningful_ds_slot_payload(slot.data)
    ]
    derived: dict[str, object] = {
        "slot_count": DS_SLOT_COUNT,
        "occupied_slots": occupied_slots,
    }
    return derived


def _is_meaningful_ds_slot_payload(slot_bytes: bytes) -> bool:
    """Return whether one DS slot looks like a real save rather than filler."""

    payload = slot_bytes[DS_CHECKSUM_SIZE:]
    if not payload:
        return False
    if all(value == 0x00 for value in payload):
        return False
    if all(value == 0xFF for value in payload):
        return False

    resources = {
        "gold": read_u32le(slot_bytes, MONEY_OFFSET),
        "save_count": read_u32le(slot_bytes, SAVE_COUNT_OFFSET),
        "silver_points": slot_bytes[SILVER_POINTS_OFFSET],
        "cat_food": slot_bytes[CAT_FOOD_OFFSET],
    }
    epoch_name = decode_ds_text(
        slot_bytes[EPOCH_NAME_OFFSET : EPOCH_NAME_OFFSET + NAME_TEXT_LENGTH]
    )
    names = decode_slot_names(slot_bytes)
    party_ids = list(slot_bytes[PARTY_OFFSET : PARTY_OFFSET + PARTY_SIZE])
    if (
        resources
        == {
            "gold": 0xFFFFFFFF,
            "save_count": 0xFFFFFFFF,
            "silver_points": 0xFF,
            "cat_food": 0xFF,
        }
        and party_ids == [0xFF, 0xFF, 0xFF]
        and epoch_name != ""
        and all(character == "\ufffd" for character in epoch_name)
        and all(name != "" and all(character == "\ufffd" for character in name) for name in names)
    ):
        return False
    if any(value != 0 for value in resources.values()):
        return True
    if epoch_name != "":
        return True
    if any(name != "" for name in names):
        return True
    return any(value != 0 for value in party_ids)
