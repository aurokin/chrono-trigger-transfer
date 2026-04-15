from __future__ import annotations

# pyright: reportPrivateUsage=false
import hashlib
import json
from pathlib import Path
from struct import pack
from typing import cast

import pytest

from saveconv.core.errors import FixtureManifestError
from saveconv.core.fixtures import (
    _derive_ds_slot_summary,
    _derive_slot_summary,
    _find_existing_fixture_identity,
    _is_meaningful_ds_slot_payload,
    _load_json_object,
    _raise_contextual_fixture_probe_error,
    _require_choice,
    _require_int,
    _require_int_list,
    _require_object,
    _require_str,
    _require_string_list,
    _resolve_fixture_path,
    _same_file_identity,
    _validate_fixture_file,
    _validate_fixture_origin,
    _validate_fixture_sha256,
    _validate_fixture_usage,
    _validate_fixture_wrapper,
    _validate_slot_summary,
    index_fixture_corpus,
    probe_fixture_file,
    validate_fixture_manifest,
)
from saveconv.games.chrono_trigger.adapters.ds import (
    EPOCH_NAME_OFFSET,
    FILE_HEADER_MARKER_BYTES,
    FILE_HEADER_MARKER_OFFSET,
    MIN_FILE_SIZE,
    MONEY_OFFSET,
    NAME_OFFSET,
    PARTY_OFFSET,
    SAVE_COUNT_OFFSET,
    SLOT_BASE,
    SLOT_SIZE,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.adapters.ds_dsv import DSV_COOKIE, DsDsvAdapter
from saveconv.games.chrono_trigger.adapters.snes import FILE_SIZE as SNES_FILE_SIZE
from saveconv.games.chrono_trigger.adapters.snes import write_snes_checksums


def _write_ds_raw_fixture(path: Path) -> bytes:
    raw = bytearray(MIN_FILE_SIZE)
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    for slot_index in range(3):
        start = SLOT_BASE + slot_index * SLOT_SIZE
        raw[start : start + SLOT_SIZE] = bytes(SLOT_SIZE)
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    path.write_bytes(out)
    return out


def _fixture_entry(path: Path, raw_bytes: bytes, *, format_id: str = "ds-raw") -> dict[str, object]:
    return {
        "fixture_id": "fixture-a",
        "path": str(path),
        "format": format_id,
        "wrapper": "dsv" if format_id == "ds-dsv" else "raw",
        "size_bytes": len(raw_bytes),
        "sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "origin": {
            "kind": "generated",
            "source_url": None,
            "detail": "pytest local fixture",
        },
        "slot_summary": {
            "slot_count": 3,
            "occupied_slots": [],
        },
        "proves": ["pytest fixture"],
        "confidence": "medium",
        "usage": ["exploration"],
        "notes": ["generated during test"],
    }


def _write_snes_raw_fixture(path: Path) -> bytes:
    raw = bytearray(SNES_FILE_SIZE)
    raw[0] = 0x01
    raw[0x0A00] = 0x01
    out = write_snes_checksums(bytes(raw))
    path.write_bytes(out)
    return out


def test_probe_fixture_detects_wrapped_ds_fixture(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    dsv_path = tmp_path / "fixture.dsv"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    dsv_path.write_bytes(DsDsvAdapter().wrap(raw_bytes))

    report = probe_fixture_file(dsv_path).to_dict()

    assert report["path"] == str(dsv_path)
    assert report["detected_formats"] == ["ds-dsv"]
    assert cast(int, report["size_bytes"]) > len(raw_bytes)


def test_probe_fixture_rejects_ambiguous_dsv_candidate(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    ambiguous_path = tmp_path / "ambiguous.sav"
    ambiguous_bytes = raw_bytes + pack("<6I16s", len(raw_bytes), 0, 0, 0, 0, 0, DSV_COOKIE)
    ambiguous_path.write_bytes(ambiguous_bytes)

    with pytest.raises(FixtureManifestError, match="ambiguous DeSmuME footer candidate"):
        probe_fixture_file(ambiguous_path)


def test_index_fixture_corpus_reports_indexed_files_and_errors(tmp_path: Path) -> None:
    ds_path = tmp_path / "fixture.sav"
    snes_path = tmp_path / "fixture.srm"
    bad_path = tmp_path / "bad.sav"
    _write_ds_raw_fixture(ds_path)
    _write_snes_raw_fixture(snes_path)
    bad_path.write_bytes(b"\x00" * 8)

    report = index_fixture_corpus(tmp_path)

    assert report["candidate_file_count"] == 3
    assert report["indexed_file_count"] == 2
    assert report["error_count"] == 1
    assert report["format_counts"] == {"snes-raw": 1, "ds-raw": 1, "ds-dsv": 0}
    indexed_by_path = {
        entry["path"]: entry for entry in cast(list[dict[str, object]], report["indexed_files"])
    }
    assert indexed_by_path[str(ds_path)]["slot_summary"] == {
        "slot_count": 3,
        "occupied_slots": [],
    }
    assert indexed_by_path[str(snes_path)]["slot_summary"] == {
        "slot_count": 3,
        "occupied_slots": [1, 2],
    }
    assert cast(list[dict[str, object]], report["errors"])[0]["path"] == str(bad_path)


def test_index_fixture_corpus_records_probe_failures_and_file_roots(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    _write_ds_raw_fixture(raw_path)
    ambiguous_path = tmp_path / "ambiguous.sav"
    raw_bytes = raw_path.read_bytes()
    ambiguous_path.write_bytes(
        raw_bytes + pack("<6I16s", len(raw_bytes), 0, 0, 0, 0, 0, DSV_COOKIE)
    )

    report = index_fixture_corpus(ambiguous_path)

    assert report["candidate_file_count"] == 1
    assert report["indexed_file_count"] == 0
    assert report["error_count"] == 1
    assert "ambiguous DeSmuME footer candidate" in cast(
        list[dict[str, str]], report["errors"]
    )[0]["error"]


def test_index_fixture_corpus_keeps_multi_format_entries_without_slot_summary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw_path = tmp_path / "fixture.sav"
    _write_ds_raw_fixture(raw_path)

    class _Probe:
        path = str(raw_path)
        size_bytes = len(raw_path.read_bytes())
        sha256 = hashlib.sha256(raw_path.read_bytes()).hexdigest()
        detected_formats = ("snes-raw", "ds-raw")

    def _mock_probe_fixture_file(_path: Path) -> _Probe:
        return _Probe()

    monkeypatch.setattr(
        "saveconv.core.fixtures.probe_fixture_file", _mock_probe_fixture_file
    )

    report = index_fixture_corpus(tmp_path)
    indexed_files = cast(list[dict[str, object]], report["indexed_files"])

    assert report["candidate_file_count"] == 1
    assert report["indexed_file_count"] == 1
    assert indexed_files[0]["detected_formats"] == ["snes-raw", "ds-raw"]
    assert indexed_files[0]["slot_summary"] is None


def test_iter_fixture_candidate_paths_skips_non_save_file_root_and_non_files(
    tmp_path: Path,
) -> None:
    note_path = tmp_path / "notes.txt"
    note_path.write_text("notes", encoding="utf-8")
    subdir = tmp_path / "subdir"
    subdir.mkdir()

    assert index_fixture_corpus(note_path)["candidate_file_count"] == 0
    assert index_fixture_corpus(tmp_path)["candidate_file_count"] == 0


def test_probe_fixture_rejects_missing_non_file_and_unreadable_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    missing_path = tmp_path / "missing.sav"
    with pytest.raises(FixtureManifestError, match="does not exist"):
        probe_fixture_file(missing_path)

    with pytest.raises(FixtureManifestError, match="must be a regular file"):
        probe_fixture_file(tmp_path)

    raw_path = tmp_path / "fixture.sav"
    _write_ds_raw_fixture(raw_path)

    def _raise_read_error() -> bytes:
        raise OSError("read blocked")

    def _patched_read_bytes(self: Path) -> bytes:
        del self
        return _raise_read_error()

    monkeypatch.setattr(Path, "read_bytes", _patched_read_bytes)
    with pytest.raises(FixtureManifestError, match="could not be read"):
        probe_fixture_file(raw_path)


def test_validate_fixture_manifest_rejects_duplicate_paths(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    digest = hashlib.sha256(raw_bytes).hexdigest()
    manifest_path = tmp_path / "fixtures.manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "version": 1,
                "fixtures": [
                    {
                        "fixture_id": "fixture-a",
                        "path": raw_path.name,
                        "format": "ds-raw",
                        "wrapper": "raw",
                        "size_bytes": len(raw_bytes),
                        "sha256": digest,
                        "origin": {
                            "kind": "generated",
                            "source_url": None,
                            "detail": "pytest local fixture",
                        },
                        "slot_summary": {
                            "slot_count": 3,
                            "occupied_slots": [],
                        },
                        "proves": ["duplicate-path guard"],
                        "confidence": "medium",
                        "usage": ["exploration"],
                        "notes": ["generated during test"],
                    },
                    {
                        "fixture_id": "fixture-b",
                        "path": str(raw_path),
                        "format": "ds-raw",
                        "wrapper": "raw",
                        "size_bytes": len(raw_bytes),
                        "sha256": digest,
                        "origin": {
                            "kind": "generated",
                            "source_url": None,
                            "detail": "pytest local fixture",
                        },
                        "slot_summary": {
                            "slot_count": 3,
                            "occupied_slots": [],
                        },
                        "proves": ["duplicate-path guard"],
                        "confidence": "medium",
                        "usage": ["exploration"],
                        "notes": ["generated during test"],
                    },
                ],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(FixtureManifestError, match="reuses the same file"):
        validate_fixture_manifest(manifest_path)


def test_validate_fixture_manifest_rejects_hard_link_alias_path(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    alias_path = tmp_path / "fixture-link.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    alias_path.hardlink_to(raw_path)
    manifest_path = tmp_path / "fixtures.manifest.json"
    first = _fixture_entry(raw_path, raw_bytes)
    second = _fixture_entry(alias_path, raw_bytes)
    second["fixture_id"] = "fixture-b"
    manifest_path.write_text(
        json.dumps({"version": 1, "fixtures": [first, second]}),
        encoding="utf-8",
    )

    with pytest.raises(FixtureManifestError, match="reuses the same file"):
        validate_fixture_manifest(manifest_path)


def test_same_file_identity_falls_back_to_stat_and_find_existing_identity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw_path = tmp_path / "fixture.sav"
    alias_path = tmp_path / "fixture-link.sav"
    _write_ds_raw_fixture(raw_path)
    alias_path.hardlink_to(raw_path)

    def broken_samefile(self: Path, other: Path) -> bool:
        del self, other
        raise OSError("simulated samefile failure")

    monkeypatch.setattr(Path, "samefile", broken_samefile)

    assert _same_file_identity(raw_path, alias_path) is True
    assert (
        _find_existing_fixture_identity(
            fixture_path=alias_path,
            seen_paths={raw_path.resolve(strict=False): ("fixture-a", raw_path)},
        )
        == "fixture-a"
    )


def test_find_existing_fixture_identity_returns_none_for_missing_or_non_file(
    tmp_path: Path,
) -> None:
    missing_path = tmp_path / "missing.sav"
    assert _find_existing_fixture_identity(fixture_path=missing_path, seen_paths={}) is None
    assert _find_existing_fixture_identity(
        fixture_path=tmp_path,
        seen_paths={},
    ) is None


def test_same_file_identity_raises_when_samefile_and_stat_fail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    left_path = tmp_path / "left.sav"
    right_path = tmp_path / "right.sav"
    left_path.write_bytes(b"left")
    right_path.write_bytes(b"right")

    def broken_samefile(self: Path, other: Path) -> bool:
        del self, other
        raise OSError("simulated samefile failure")

    def broken_samestat(left: object, right: object) -> bool:
        del left, right
        raise OSError("simulated samestat failure")

    monkeypatch.setattr(Path, "samefile", broken_samefile)
    monkeypatch.setattr("saveconv.core.fixtures.os.path.samestat", broken_samestat)

    with pytest.raises(FixtureManifestError, match="could not verify file identity"):
        _same_file_identity(left_path, right_path)


def test_find_existing_fixture_identity_skips_missing_seen_entries(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    _write_ds_raw_fixture(raw_path)
    missing_seen = tmp_path / "gone.sav"

    assert (
        _find_existing_fixture_identity(
            fixture_path=raw_path,
            seen_paths={missing_seen.resolve(strict=False): ("fixture-a", missing_seen)},
        )
        is None
    )


def test_load_json_object_rejects_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text("{", encoding="utf-8")

    with pytest.raises(FixtureManifestError, match="not valid JSON"):
        _load_json_object(path)


def test_load_json_object_rejects_non_object_json(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text("[]", encoding="utf-8")

    with pytest.raises(FixtureManifestError, match="top-level JSON object"):
        _load_json_object(path)


def test_require_helpers_reject_bad_values() -> None:
    with pytest.raises(FixtureManifestError, match=r"ctx\.name must be a non-empty string"):
        _require_str({"name": ""}, "name", context="ctx")
    with pytest.raises(FixtureManifestError, match=r"ctx\.count must be an integer >= 1"):
        _require_int({"count": True}, "count", context="ctx", minimum=1)
    with pytest.raises(FixtureManifestError, match=r"ctx\.payload must be an object"):
        _require_object({"payload": []}, "payload", context="ctx")
    with pytest.raises(FixtureManifestError, match=r"ctx\.items must be a list"):
        _require_string_list({"items": "bad"}, "items", context="ctx")
    with pytest.raises(
        FixtureManifestError,
        match=r"ctx\.items\[0\] must be a non-empty string",
    ):
        _require_string_list({"items": ["", "ok"]}, "items", context="ctx")
    with pytest.raises(
        FixtureManifestError,
        match=r"ctx\.items must contain at least 1 item",
    ):
        _require_string_list({"items": []}, "items", context="ctx")
    with pytest.raises(FixtureManifestError, match=r"ctx\.choice must be one of"):
        _require_choice(value="bad", context="ctx.choice", choices={"good"})
    with pytest.raises(FixtureManifestError, match=r"ctx\.items must be a list"):
        _require_int_list({"items": "bad"}, "items", context="ctx", minimum=1)
    with pytest.raises(
        FixtureManifestError,
        match=r"ctx\.items\[0\] must be an integer >= 1",
    ):
        _require_int_list({"items": [True]}, "items", context="ctx", minimum=1)


def test_resolve_fixture_path_supports_relative_and_absolute(tmp_path: Path) -> None:
    manifest_path = tmp_path / "fixtures.manifest.json"
    manifest_path.write_text("{}", encoding="utf-8")
    relative = _resolve_fixture_path(manifest_path=manifest_path, relative_path="fixture.sav")
    absolute = _resolve_fixture_path(
        manifest_path=manifest_path,
        relative_path=str(tmp_path / "fixture.sav"),
    )

    assert relative == tmp_path / "fixture.sav"
    assert absolute == tmp_path / "fixture.sav"


def test_validate_fixture_wrapper_rejects_format_mismatch() -> None:
    with pytest.raises(FixtureManifestError, match="wrapper must be 'raw'"):
        _validate_fixture_wrapper(
            {"wrapper": "dsv"},
            context="fixtures[0]",
            format_id="ds-raw",
        )


def test_validate_fixture_sha256_rejects_non_hex() -> None:
    with pytest.raises(FixtureManifestError, match="sha256 must be 64 lowercase hex characters"):
        _validate_fixture_sha256({"sha256": "G" * 64}, context="fixtures[0]")


def test_validate_fixture_origin_rejects_bad_values() -> None:
    with pytest.raises(FixtureManifestError, match=r"origin\.kind must be one of"):
        _validate_fixture_origin(
            {"origin": {"kind": "bad", "source_url": None, "detail": "x"}},
            context="fixtures[0]",
        )
    with pytest.raises(
        FixtureManifestError,
        match=r"origin\.source_url must be null or a non-empty string",
    ):
        _validate_fixture_origin(
            {"origin": {"kind": "generated", "source_url": "", "detail": "x"}},
            context="fixtures[0]",
        )


def test_validate_slot_summary_rejects_duplicate_and_out_of_range_slots() -> None:
    with pytest.raises(FixtureManifestError, match="occupied_slots must be unique"):
        _validate_slot_summary(
            {"slot_summary": {"slot_count": 3, "occupied_slots": [1, 1]}},
            context="fixtures[0]",
        )
    with pytest.raises(FixtureManifestError, match=r"within 1\.\.slot_count"):
        _validate_slot_summary(
            {"slot_summary": {"slot_count": 3, "occupied_slots": [4]}},
            context="fixtures[0]",
        )


def test_validate_slot_summary_returns_declared_shape_without_file_context() -> None:
    assert _validate_slot_summary(
        {"slot_summary": {"slot_count": 3, "occupied_slots": [1, 3]}},
        context="fixtures[0]",
    ) == {"slot_count": 3, "occupied_slots": [1, 3]}


def test_validate_slot_summary_rejects_file_mismatch(tmp_path: Path) -> None:
    snes_path = tmp_path / "fixture.srm"
    _write_snes_raw_fixture(snes_path)

    with pytest.raises(FixtureManifestError, match="does not match file-derived summary"):
        _validate_slot_summary(
            {"slot_summary": {"slot_count": 3, "occupied_slots": [1]}},
            context="fixtures[0]",
            fixture_path=snes_path,
            format_id="snes-raw",
        )


def test_validate_fixture_usage_rejects_invalid_and_duplicate_values() -> None:
    with pytest.raises(FixtureManifestError, match="usage entries must be one of"):
        _validate_fixture_usage({"usage": ["bad"]}, context="fixtures[0]")
    with pytest.raises(FixtureManifestError, match="usage entries must be unique"):
        _validate_fixture_usage(
            {"usage": ["exploration", "exploration"]},
            context="fixtures[0]",
        )


def test_validate_fixture_file_rejects_missing_size_hash_and_format(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    digest = hashlib.sha256(raw_bytes).hexdigest()

    with pytest.raises(FixtureManifestError, match="path does not exist"):
        _validate_fixture_file(
            fixture_path=tmp_path / "missing.sav",
            context="fixtures[0]",
            size_bytes=len(raw_bytes),
            sha256=digest,
            format_id="ds-raw",
        )
    with pytest.raises(FixtureManifestError, match="size_bytes does not match"):
        _validate_fixture_file(
            fixture_path=raw_path,
            context="fixtures[0]",
            size_bytes=len(raw_bytes) + 1,
            sha256=digest,
            format_id="ds-raw",
        )
    with pytest.raises(FixtureManifestError, match="sha256 does not match"):
        _validate_fixture_file(
            fixture_path=raw_path,
            context="fixtures[0]",
            size_bytes=len(raw_bytes),
            sha256="0" * 64,
            format_id="ds-raw",
        )
    with pytest.raises(FixtureManifestError, match="does not match detected formats"):
        _validate_fixture_file(
            fixture_path=raw_path,
            context="fixtures[0]",
            size_bytes=len(raw_bytes),
            sha256=digest,
            format_id="snes-raw",
        )

    junk_path = tmp_path / "junk.bin"
    junk_bytes = b"\xAA" * 64
    junk_path.write_bytes(junk_bytes)
    with pytest.raises(FixtureManifestError, match="detected formats: none"):
        _validate_fixture_file(
            fixture_path=junk_path,
            context="fixtures[0]",
            size_bytes=len(junk_bytes),
            sha256=hashlib.sha256(junk_bytes).hexdigest(),
            format_id="ds-raw",
        )


def test_validate_fixture_file_accepts_matching_fixture(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)

    probe = _validate_fixture_file(
        fixture_path=raw_path,
        context="fixtures[0]",
        size_bytes=len(raw_bytes),
        sha256=hashlib.sha256(raw_bytes).hexdigest(),
        format_id="ds-raw",
    )

    assert probe.detected_formats == ("ds-raw",)


def test_validate_fixture_manifest_wraps_missing_and_directory_paths(tmp_path: Path) -> None:
    manifest_path = tmp_path / "fixtures.manifest.json"

    missing_entry = _fixture_entry(tmp_path / "missing.sav", b"\x00", format_id="ds-raw")
    missing_entry["size_bytes"] = 1
    missing_entry["sha256"] = hashlib.sha256(b"\x00").hexdigest()
    manifest_path.write_text(
        json.dumps({"version": 1, "fixtures": [missing_entry]}),
        encoding="utf-8",
    )
    with pytest.raises(FixtureManifestError, match=r"fixtures\[0\]\.path does not exist"):
        validate_fixture_manifest(manifest_path)

    dir_entry = _fixture_entry(tmp_path, b"\x00", format_id="ds-raw")
    dir_entry["size_bytes"] = 1
    dir_entry["sha256"] = hashlib.sha256(b"\x00").hexdigest()
    manifest_path.write_text(
        json.dumps({"version": 1, "fixtures": [dir_entry]}),
        encoding="utf-8",
    )
    with pytest.raises(FixtureManifestError, match=r"fixtures\[0\]\.path must be a regular file"):
        validate_fixture_manifest(manifest_path)


def test_validate_fixture_manifest_wraps_unreadable_fixture_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw_path = tmp_path / "fixture.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    manifest_path = tmp_path / "fixtures.manifest.json"
    manifest_path.write_text(
        json.dumps({"version": 1, "fixtures": [_fixture_entry(raw_path, raw_bytes)]}),
        encoding="utf-8",
    )

    original_read_bytes = Path.read_bytes

    def patched_read_bytes(self: Path) -> bytes:
        if self == raw_path:
            raise OSError("read blocked")
        return original_read_bytes(self)

    monkeypatch.setattr(Path, "read_bytes", patched_read_bytes)

    with pytest.raises(FixtureManifestError, match=r"fixtures\[0\]\.path could not be read"):
        validate_fixture_manifest(manifest_path)


def test_raise_contextual_fixture_probe_error_covers_known_message_shapes(
    tmp_path: Path,
) -> None:
    fixture_path = tmp_path / "fixture.sav"

    with pytest.raises(FixtureManifestError, match=r"fixtures\[0\]\.path does not exist"):
        _raise_contextual_fixture_probe_error(
            fixture_path=fixture_path,
            context="fixtures[0]",
            cause=FixtureManifestError(f"{fixture_path} does not exist"),
        )
    with pytest.raises(FixtureManifestError, match=r"fixtures\[0\]\.path must be a regular file"):
        _raise_contextual_fixture_probe_error(
            fixture_path=fixture_path,
            context="fixtures[0]",
            cause=FixtureManifestError(f"{fixture_path} must be a regular file"),
        )
    with pytest.raises(FixtureManifestError, match=r"fixtures\[0\]\.path could not be read"):
        _raise_contextual_fixture_probe_error(
            fixture_path=fixture_path,
            context="fixtures[0]",
            cause=FixtureManifestError(f"{fixture_path} could not be read: blocked"),
        )
    with pytest.raises(
        FixtureManifestError,
        match=r"fixtures\[0\]\.path is an ambiguous DeSmuME footer candidate",
    ):
        _raise_contextual_fixture_probe_error(
            fixture_path=fixture_path,
            context="fixtures[0]",
            cause=FixtureManifestError(f"{fixture_path} is an ambiguous DeSmuME footer candidate"),
        )
    with pytest.raises(FixtureManifestError, match="other failure"):
        _raise_contextual_fixture_probe_error(
            fixture_path=fixture_path,
            context="fixtures[0]",
            cause=FixtureManifestError("other failure"),
        )


def test_validate_fixture_file_rejects_non_file_and_wrapped_raw_mismatch(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    dsv_path = tmp_path / "fixture.dsv"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    dsv_bytes = DsDsvAdapter().wrap(raw_bytes)
    dsv_path.write_bytes(dsv_bytes)
    digest = hashlib.sha256(dsv_bytes).hexdigest()

    with pytest.raises(FixtureManifestError, match="must be a regular file"):
        _validate_fixture_file(
            fixture_path=tmp_path,
            context="fixtures[0]",
            size_bytes=1,
            sha256="0" * 64,
            format_id="ds-raw",
        )
    with pytest.raises(FixtureManifestError, match="does not match detected formats"):
        _validate_fixture_file(
            fixture_path=dsv_path,
            context="fixtures[0]",
            size_bytes=len(dsv_bytes),
            sha256=digest,
            format_id="ds-raw",
        )


def test_validate_fixture_manifest_rejects_bad_top_level_shapes(tmp_path: Path) -> None:
    path = tmp_path / "fixtures.manifest.json"
    path.write_text(json.dumps({"version": 2, "fixtures": []}), encoding="utf-8")
    with pytest.raises(FixtureManifestError, match=r"manifest\.version must equal 1"):
        validate_fixture_manifest(path)

    path.write_text(json.dumps({"version": 1, "fixtures": "bad"}), encoding="utf-8")
    with pytest.raises(FixtureManifestError, match="must contain at least one fixture"):
        validate_fixture_manifest(path)

    path.write_text(json.dumps({"version": 1, "fixtures": []}), encoding="utf-8")
    with pytest.raises(FixtureManifestError, match="must contain at least one fixture"):
        validate_fixture_manifest(path)

    path.write_text(json.dumps({"version": 1, "fixtures": [], "extra": True}), encoding="utf-8")
    with pytest.raises(FixtureManifestError, match="manifest has unsupported keys: extra"):
        validate_fixture_manifest(path)


def test_validate_fixture_manifest_rejects_non_object_entries(tmp_path: Path) -> None:
    path = tmp_path / "fixtures.manifest.json"
    path.write_text(json.dumps({"version": 1, "fixtures": ["bad"]}), encoding="utf-8")

    with pytest.raises(FixtureManifestError, match="fixtures\\[0\\] must be an object"):
        validate_fixture_manifest(path)


def test_validate_fixture_manifest_rejects_duplicate_fixture_id(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    entry = _fixture_entry(raw_path, raw_bytes)
    manifest_path = tmp_path / "fixtures.manifest.json"
    manifest_path.write_text(
        json.dumps({"version": 1, "fixtures": [entry, dict(entry)]}),
        encoding="utf-8",
    )

    with pytest.raises(FixtureManifestError, match="duplicate fixture_id"):
        validate_fixture_manifest(manifest_path)


def test_validate_fixture_manifest_rejects_bad_field_values(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    manifest_path = tmp_path / "fixtures.manifest.json"

    entry = _fixture_entry(raw_path, raw_bytes)
    entry["format"] = "bad"
    manifest_path.write_text(json.dumps({"version": 1, "fixtures": [entry]}), encoding="utf-8")
    with pytest.raises(FixtureManifestError, match="format must be one of"):
        validate_fixture_manifest(manifest_path)

    entry = _fixture_entry(raw_path, raw_bytes)
    entry["confidence"] = "bad"
    manifest_path.write_text(json.dumps({"version": 1, "fixtures": [entry]}), encoding="utf-8")
    with pytest.raises(FixtureManifestError, match="confidence must be one of"):
        validate_fixture_manifest(manifest_path)


def test_validate_fixture_manifest_accepts_matching_ds_raw_and_dsv_entries(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    dsv_path = tmp_path / "fixture.dsv"
    dsv_bytes = DsDsvAdapter().wrap(raw_bytes)
    dsv_path.write_bytes(dsv_bytes)
    manifest_path = tmp_path / "fixtures.manifest.json"
    raw_entry = _fixture_entry(raw_path, raw_bytes)
    dsv_entry = _fixture_entry(dsv_path, dsv_bytes, format_id="ds-dsv")
    dsv_entry["fixture_id"] = "fixture-b"

    manifest_path.write_text(
        json.dumps({"version": 1, "fixtures": [raw_entry, dsv_entry]}),
        encoding="utf-8",
    )

    report = validate_fixture_manifest(manifest_path)

    assert report["fixture_count"] == 2
    assert report["format_counts"] == {"snes-raw": 0, "ds-raw": 1, "ds-dsv": 1}
    assert cast(list[dict[str, object]], report["fixtures"])[1]["detected_formats"] == ["ds-dsv"]


def test_validate_fixture_manifest_accepts_experiment_metadata(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    manifest_path = tmp_path / "fixtures.manifest.json"
    entry = _fixture_entry(raw_path, raw_bytes)
    entry["experiment"] = {
        "family": "ct012-progress-map-vs-story",
        "role": "before",
        "focus_domains": ["progress"],
    }
    manifest_path.write_text(
        json.dumps({"version": 1, "fixtures": [entry]}),
        encoding="utf-8",
    )

    report = validate_fixture_manifest(manifest_path)

    assert cast(list[dict[str, object]], report["fixtures"])[0]["experiment"] == {
        "family": "ct012-progress-map-vs-story",
        "role": "before",
        "focus_domains": ["progress"],
    }


def test_validate_fixture_manifest_omits_absent_experiment_metadata_from_report(
    tmp_path: Path,
) -> None:
    raw_path = tmp_path / "fixture.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    manifest_path = tmp_path / "fixtures.manifest.json"
    entry = _fixture_entry(raw_path, raw_bytes)
    manifest_path.write_text(
        json.dumps({"version": 1, "fixtures": [entry]}),
        encoding="utf-8",
    )

    report = validate_fixture_manifest(manifest_path)

    assert "experiment" not in cast(list[dict[str, object]], report["fixtures"])[0]


def test_validate_fixture_manifest_rejects_bad_experiment_metadata(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    manifest_path = tmp_path / "fixtures.manifest.json"
    entry = _fixture_entry(raw_path, raw_bytes)
    entry["experiment"] = {
        "family": "ct011-status-mp",
        "role": "bad",
        "focus_domains": ["progress"],
    }
    manifest_path.write_text(
        json.dumps({"version": 1, "fixtures": [entry]}),
        encoding="utf-8",
    )

    with pytest.raises(FixtureManifestError, match=r"experiment\.role must be one of"):
        validate_fixture_manifest(manifest_path)


def test_validate_fixture_manifest_rejects_duplicate_experiment_focus_domains(
    tmp_path: Path,
) -> None:
    raw_path = tmp_path / "fixture.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    manifest_path = tmp_path / "fixtures.manifest.json"
    entry = _fixture_entry(raw_path, raw_bytes)
    entry["experiment"] = {
        "family": "ct012-progress-map-vs-story",
        "role": "before",
        "focus_domains": ["progress", "progress"],
    }
    manifest_path.write_text(
        json.dumps({"version": 1, "fixtures": [entry]}),
        encoding="utf-8",
    )

    with pytest.raises(
        FixtureManifestError,
        match=r"experiment\.focus_domains entries must be unique",
    ):
        validate_fixture_manifest(manifest_path)


def test_validate_fixture_manifest_rejects_non_object_experiment_metadata(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    manifest_path = tmp_path / "fixtures.manifest.json"
    entry = _fixture_entry(raw_path, raw_bytes)
    entry["experiment"] = "bad"
    manifest_path.write_text(
        json.dumps({"version": 1, "fixtures": [entry]}),
        encoding="utf-8",
    )

    with pytest.raises(FixtureManifestError, match=r"fixtures\[0\]\.experiment must be an object"):
        validate_fixture_manifest(manifest_path)


def test_validate_fixture_manifest_rejects_null_experiment_metadata(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    manifest_path = tmp_path / "fixtures.manifest.json"
    entry = _fixture_entry(raw_path, raw_bytes)
    entry["experiment"] = None
    manifest_path.write_text(
        json.dumps({"version": 1, "fixtures": [entry]}),
        encoding="utf-8",
    )

    with pytest.raises(FixtureManifestError, match=r"fixtures\[0\]\.experiment must be an object"):
        validate_fixture_manifest(manifest_path)


def test_derive_slot_summary_supports_snes_and_dsv(tmp_path: Path) -> None:
    snes_path = tmp_path / "fixture.srm"
    _write_snes_raw_fixture(snes_path)
    raw_path = tmp_path / "fixture.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    dsv_path = tmp_path / "fixture.dsv"
    dsv_path.write_bytes(DsDsvAdapter().wrap(raw_bytes))

    assert _derive_slot_summary(fixture_path=snes_path, format_id="snes-raw") == {
        "slot_count": 3,
        "occupied_slots": [1, 2],
    }
    assert _derive_slot_summary(fixture_path=dsv_path, format_id="ds-dsv") == {
        "slot_count": 3,
        "occupied_slots": [],
    }


def test_meaningful_ds_slot_payload_helpers_cover_blank_placeholder_and_live_cases() -> None:
    assert _is_meaningful_ds_slot_payload(b"") is False
    assert _derive_ds_slot_summary(_write_ds_raw_fixture_bytes()) == {
        "slot_count": 3,
        "occupied_slots": [],
    }

    placeholder_slot = bytes([0xFF]) * SLOT_SIZE
    assert _is_meaningful_ds_slot_payload(placeholder_slot) is False

    structured_placeholder = bytearray(bytes([0xFF]) * SLOT_SIZE)
    structured_placeholder[-1] = 0x00
    assert _is_meaningful_ds_slot_payload(bytes(structured_placeholder)) is False

    live_slot = bytearray(SLOT_SIZE)
    live_slot[MONEY_OFFSET : MONEY_OFFSET + 4] = (5).to_bytes(4, "little")
    live_slot[SAVE_COUNT_OFFSET : SAVE_COUNT_OFFSET + 4] = (1).to_bytes(4, "little")
    assert _is_meaningful_ds_slot_payload(bytes(live_slot)) is True

    epoch_only_slot = bytearray(SLOT_SIZE)
    epoch_only_slot[EPOCH_NAME_OFFSET : EPOCH_NAME_OFFSET + 5] = b"Epoch"
    assert _is_meaningful_ds_slot_payload(bytes(epoch_only_slot)) is True

    named_only_slot = bytearray(SLOT_SIZE)
    named_only_slot[NAME_OFFSET : NAME_OFFSET + 5] = b"Crono"
    assert _is_meaningful_ds_slot_payload(bytes(named_only_slot)) is True

    party_only_slot = bytearray(SLOT_SIZE)
    party_only_slot[PARTY_OFFSET] = 0x01
    assert _is_meaningful_ds_slot_payload(bytes(party_only_slot)) is True


def _write_ds_raw_fixture_bytes() -> bytes:
    raw = bytearray(MIN_FILE_SIZE)
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    return out


def test_validate_fixture_manifest_rejects_extra_nested_properties(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    raw_bytes = _write_ds_raw_fixture(raw_path)
    manifest_path = tmp_path / "fixtures.manifest.json"

    entry = _fixture_entry(raw_path, raw_bytes)
    entry["extra"] = "bad"
    manifest_path.write_text(json.dumps({"version": 1, "fixtures": [entry]}), encoding="utf-8")
    with pytest.raises(FixtureManifestError, match=r"fixtures\[0\] has unsupported keys: extra"):
        validate_fixture_manifest(manifest_path)

    entry = _fixture_entry(raw_path, raw_bytes)
    cast(dict[str, object], entry["origin"])["extra"] = "bad"
    manifest_path.write_text(json.dumps({"version": 1, "fixtures": [entry]}), encoding="utf-8")
    with pytest.raises(
        FixtureManifestError,
        match=r"fixtures\[0\]\.origin has unsupported keys: extra",
    ):
        validate_fixture_manifest(manifest_path)

    entry = _fixture_entry(raw_path, raw_bytes)
    cast(dict[str, object], entry["slot_summary"])["extra"] = "bad"
    manifest_path.write_text(json.dumps({"version": 1, "fixtures": [entry]}), encoding="utf-8")
    with pytest.raises(
        FixtureManifestError,
        match=r"fixtures\[0\]\.slot_summary has unsupported keys: extra",
    ):
        validate_fixture_manifest(manifest_path)
