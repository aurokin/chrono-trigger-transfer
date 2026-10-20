from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import cast

import pytest

from games.chrono_trigger.synthetic import initialize_save
from saveconv.core.plans.conversion_plan import PlanMeta
from saveconv.core.policies.capability_profiles import default_profiles
from saveconv.core.sidecars.document import build_sidecar_document
from saveconv.games.chrono_trigger import release_check
from saveconv.games.chrono_trigger.adapters import ds, snes


def _saves() -> tuple[bytes, bytes]:
    """Synthetic SNES and DS saves whose default conversion keeps 7 x item 189."""
    snes_raw = bytearray(snes.FILE_SIZE)
    initialize_save(snes_raw, "snes-raw")
    ds_raw = bytearray(ds.MIN_FILE_SIZE)
    initialize_save(ds_raw, "ds-raw")
    marker_end = ds.FILE_HEADER_MARKER_OFFSET + len(ds.FILE_HEADER_MARKER_BYTES)
    ds_raw[ds.FILE_HEADER_MARKER_OFFSET : marker_end] = ds.FILE_HEADER_MARKER_BYTES
    for index in range(3):
        s = index * snes.SLOT_SIZE
        snes_raw[s + snes.PARTY_OFFSET : s + snes.PARTY_OFFSET + 3] = bytes((0, 1, 2))
        snes_raw[s + snes.ITEM_TYPE_OFFSET : s + snes.ITEM_TYPE_OFFSET + 1] = bytes((189,))
        snes_raw[s + snes.ITEM_COUNT_OFFSET : s + snes.ITEM_COUNT_OFFSET + 1] = bytes((7,))
        d = ds.ds_abs(index, 0)
        ds_raw[d + ds.PARTY_OFFSET : d + ds.PARTY_OFFSET + 3] = bytes((0, 1, 2))
        ds_raw[d + ds.CONSUMABLES_OFFSET : d + ds.CONSUMABLES_OFFSET + 4] = b"\x01\x40\x07\x00"
    ds_bytes = bytes(ds_raw)
    for index in range(3):
        ds_bytes = ds.write_ds_slot_checksum(ds_bytes, index)
    return snes.write_snes_checksums(bytes(snes_raw)), ds_bytes


class Layout:
    """A synthetic data directory and local-data root; manifest paths use ``local-data/``."""

    def __init__(self, tmp_path: Path) -> None:
        self.data = tmp_path / "data"
        self.local = tmp_path / "payloads"
        self.data.mkdir()
        self.local.mkdir()

    def payload(self, name: str, content: bytes, *, write: bool = True) -> dict[str, object]:
        if write:
            (self.local / name).write_bytes(content)
        return {"path": f"local-data/{name}", "sha256": hashlib.sha256(content).hexdigest()}

    def manifest(self, name: str, cases: list[dict[str, object]]) -> Path:
        path = self.data / name
        path.write_text(json.dumps({"version": 1, "cases": cases}), encoding="utf-8")
        return path

    def transport(
        self, case_id: str, counts: int = 7, *, reverse: bool = False, **extra: object
    ) -> dict[str, object]:
        snes_bytes, ds_bytes = _saves()
        snes_save = {**self.payload("source.srm", snes_bytes), "slot": 1}
        ds_save = {**self.payload("template.sav", ds_bytes), "slot": 1}
        return {
            "id": case_id,
            "direction": "ds-to-snes" if reverse else "snes-to-ds",
            "source": ds_save if reverse else snes_save,
            "template": snes_save if reverse else ds_save,
            "profile": f"chrono_trigger.{'snes' if reverse else 'ds'}.default",
            "expected_ordinary_counts": {"189": counts},
            **extra,
        }

    def reload(
        self,
        case_id: str,
        *,
        runtime: bytes = b"\x11\x22\x33\x44",
        valid_checksum: bool = True,
        write: bool = True,
    ) -> dict[str, object]:
        raw = bytearray(ds.MIN_FILE_SIZE)
        marker_end = ds.FILE_HEADER_MARKER_OFFSET + len(ds.FILE_HEADER_MARKER_BYTES)
        raw[ds.FILE_HEADER_MARKER_OFFSET : marker_end] = ds.FILE_HEADER_MARKER_BYTES
        raw[ds.ds_abs(0, 0x200) : ds.ds_abs(0, 0x204)] = b"\x11\x22\x33\x44"
        payload = ds.write_ds_slot_checksum(bytes(raw), 0)
        if not valid_checksum:
            payload = payload[: ds.ds_abs(0, 0)] + b"\x01" + payload[ds.ds_abs(0, 0) + 1 :]
        return {
            "id": case_id,
            "format": "ds-raw",
            "save": {**self.payload(f"{case_id}.sav", payload, write=write), "slot": 1},
            "regions": [
                {
                    "name": "sample",
                    "slot_offset": 0x200,
                    "ram_address": 0x72914,
                    "artifact": self.payload(f"{case_id}.bin", runtime, write=write),
                    "length": 4,
                    "expected_differences": [],
                }
            ],
        }


def _by_name(summary: dict[str, object]) -> dict[str, dict[str, object]]:
    manifests = cast(list[dict[str, object]], summary["manifests"])
    return {cast(str, item["manifest"]): item for item in manifests}


def test_statuses_distinguish_failures_from_unavailable_payloads(tmp_path: Path) -> None:
    layout = Layout(tmp_path)
    layout.manifest(
        "mixed_transport_cases.json",
        [
            layout.transport("pass", note="recorded only", expected_dual_group0=0),
            layout.transport("return", reverse=True, ancestry={"direct_case": "pass"}),
            layout.transport("wrong-counts", counts=8),
            {
                **layout.transport("missing"),
                "template": {"path": "local-data/absent.sav", "sha256": "0" * 64, "slot": 1},
            },
        ],
    )
    stale = layout.transport("stale")
    cast(dict[str, object], stale["source"])["sha256"] = "1" * 64
    layout.manifest("stale_transport_cases.json", [stale])
    layout.manifest("good_reload_cases.json", [layout.reload("good")])
    layout.manifest(
        "bad_reload_cases.json",
        [
            layout.reload("changed", runtime=b"\x11\x22\x33\x45"),
            layout.reload("checksum", valid_checksum=False),
        ],
    )
    layout.manifest("absent_reload_cases.json", [layout.reload("absent", write=False)])
    outside = layout.transport("outside")
    cast(dict[str, object], outside["source"])["path"] = "elsewhere/source.srm"
    layout.manifest("outside_transport_cases.json", [outside])
    layout.manifest("ignored_cases.json", [layout.transport("ignored")])

    output = tmp_path / "out" / "summary.json"
    args = ["--output", str(output), "--data", str(layout.data), "--local-data", str(layout.local)]
    assert release_check.main(args) == 1
    summary = cast(dict[str, object], json.loads(output.read_text(encoding="utf-8")))
    assert summary["passed"] is False
    assert summary["complete"] is False
    assert summary["totals"] == {
        "manifests": {"pass": 1, "fail": 4, "unavailable": 1},
        "cases": {"pass": 3, "fail": 4, "unavailable": 2},
    }
    manifests = _by_name(summary)
    assert "ignored_cases.json" not in manifests
    mixed = manifests["mixed_transport_cases.json"]
    assert mixed["status"] == "fail"
    assert mixed["unchecked_case_fields"] == ["note"]
    assert mixed["provenance_case_fields"] == ["ancestry"]
    assert mixed["cases"] == [
        {"id": "pass", "status": "pass"},
        {"id": "return", "status": "pass"},
        {"id": "wrong-counts", "status": "fail", "failures": ["ordinary_counts"]},
        {
            "id": "missing",
            "status": "unavailable",
            "missing_payloads": [str(layout.local / "absent.sav")],
        },
    ]
    stale_case = cast(list[dict[str, object]], manifests["stale_transport_cases.json"]["cases"])[0]
    assert "SHA-256 mismatch" in cast(list[str], stale_case["failures"])[0]
    assert manifests["bad_reload_cases.json"]["cases"] == [
        {"id": "changed", "status": "fail", "failures": ["sample: unexpected_differences"]},
        {"id": "checksum", "status": "fail", "failures": ["selected_checksum"]},
    ]
    assert manifests["absent_reload_cases.json"]["status"] == "unavailable"
    assert manifests["good_reload_cases.json"]["status"] == "pass"
    outside_summary = manifests["outside_transport_cases.json"]
    assert outside_summary["status"] == "fail"
    assert "must start with local-data/" in cast(str, outside_summary["error"])


def test_missing_payloads_alone_do_not_fail_the_run(tmp_path: Path) -> None:
    layout = Layout(tmp_path)
    layout.manifest("some_transport_cases.json", [layout.transport("forward")])
    layout.manifest("absent_reload_cases.json", [layout.reload("absent", write=False)])
    output = tmp_path / "summary.json"
    args = ["--output", str(output), "--data", str(layout.data), "--local-data", str(layout.local)]
    assert release_check.main(args) == 0
    summary = cast(dict[str, object], json.loads(output.read_text(encoding="utf-8")))
    assert summary["passed"] is True
    assert summary["complete"] is False
    assert summary["totals"] == {
        "manifests": {"pass": 1, "fail": 0, "unavailable": 1},
        "cases": {"pass": 1, "fail": 0, "unavailable": 1},
    }


def test_transport_sidecar_is_relocated_checked_and_required(tmp_path: Path) -> None:
    layout = Layout(tmp_path)
    meta = PlanMeta("chrono-trigger", "ds-raw", "snes-raw", "test", 0, 0)
    document = build_sidecar_document(meta, (), {"canonical.progress.timer": 0})
    sidecar = json.dumps(document.to_dict()).encode()
    layout.manifest(
        "sidecar_transport_cases.json",
        [
            layout.transport("bound", sidecar=layout.payload("source.srm.sidecar.json", sidecar)),
            layout.transport("absent", sidecar=layout.payload("absent.json", sidecar, write=False)),
        ],
    )
    summary = _by_name(release_check.build_summary(layout.data, layout.local))
    manifest = summary["sidecar_transport_cases.json"]
    assert manifest["unchecked_case_fields"] == []
    assert manifest["cases"] == [
        {"id": "bound", "status": "pass"},
        {
            "id": "absent",
            "status": "unavailable",
            "missing_payloads": [str(layout.local / "absent.json")],
        },
    ]


@pytest.mark.parametrize("target", ["manifest", "payload"])
def test_summary_never_overwrites_manifests_or_payloads(tmp_path: Path, target: str) -> None:
    layout = Layout(tmp_path)
    manifest = layout.manifest("one_transport_cases.json", [layout.transport("forward")])
    output = manifest if target == "manifest" else layout.local / "source.srm"
    before = output.read_bytes()
    args = ["--output", str(output), "--data", str(layout.data), "--local-data", str(layout.local)]
    assert release_check.main(args) == 1
    assert output.read_bytes() == before


def test_unwritable_summary_is_reported(tmp_path: Path) -> None:
    layout = Layout(tmp_path)
    layout.manifest("absent_reload_cases.json", [layout.reload("absent", write=False)])
    blocker = tmp_path / "blocker"
    blocker.write_text("", encoding="utf-8")
    args = [
        "--output",
        str(blocker / "summary.json"),
        "--data",
        str(layout.data),
        "--local-data",
        str(layout.local),
    ]
    assert release_check.main(args) == 1


@pytest.mark.parametrize("kind", ["missing", "file", "empty", "unrecognized"])
@pytest.mark.parametrize("existing_output", [False, True])
def test_invalid_data_directory_refuses_without_writing(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    kind: str,
    existing_output: bool,
) -> None:
    data = tmp_path / "data"
    if kind == "file":
        data.write_text("not a directory", encoding="utf-8")
    elif kind in {"empty", "unrecognized"}:
        data.mkdir()
        if kind == "unrecognized":
            (data / "notes.json").write_text('{"cases": []}', encoding="utf-8")
    payload = tmp_path / "payload.txt"
    payload.write_text("untouched payload sentinel", encoding="utf-8")
    output = tmp_path / "out" / "summary.json"
    if existing_output:
        output.parent.mkdir()
        output.write_text("untouched summary sentinel", encoding="utf-8")
    before = {path: path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()}

    with pytest.raises(ValueError, match="data directory"):
        release_check.discover(data)
    with pytest.raises(ValueError, match="data directory"):
        release_check.build_summary(data, tmp_path)
    assert release_check.main(["--data", str(data), "--output", str(output)]) == 1

    diagnostic = capsys.readouterr().out
    assert "invalid release data" in diagnostic
    assert str(data) in diagnostic
    if kind in {"empty", "unrecognized"}:
        assert "no transport or reload manifests" in diagnostic
    else:
        assert "does not exist or is not a directory" in diagnostic
    assert {path: path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()} == before
    assert output.exists() is existing_output
    assert output.parent.exists() is existing_output


def test_valid_nonempty_inventory_completes_only_after_cases_pass(tmp_path: Path) -> None:
    layout = Layout(tmp_path)
    layout.manifest("valid_reload_cases.json", [layout.reload("valid")])
    summary = release_check.build_summary(layout.data, layout.local)
    assert summary["passed"] is True
    assert summary["complete"] is True
    assert summary["totals"] == {
        "manifests": {"pass": 1, "fail": 0, "unavailable": 0},
        "cases": {"pass": 1, "fail": 0, "unavailable": 0},
    }


@pytest.mark.parametrize("kind", ["transport", "reload"])
def test_manifest_without_cases_cannot_claim_completion(tmp_path: Path, kind: str) -> None:
    layout = Layout(tmp_path)
    layout.manifest(f"empty_{kind}_cases.json", [])
    output = tmp_path / "summary.json"
    assert release_check.main(["--data", str(layout.data), "--output", str(output)]) == 1
    summary = json.loads(output.read_text(encoding="utf-8"))
    assert summary["passed"] is False
    assert summary["complete"] is False
    assert summary["totals"]["cases"] == {"pass": 0, "fail": 0, "unavailable": 0}
    assert summary["totals"]["manifests"] == {"pass": 0, "fail": 1, "unavailable": 0}


def _scenario_catalog() -> tuple[Path, dict[str, object]]:
    root = Path(__file__).resolve().parents[3]
    catalog = cast(
        dict[str, object],
        json.loads((root / "data" / "release_scenarios.json").read_text(encoding="utf-8")),
    )
    return root, catalog


def test_retired_scenarios_name_removed_profiles_and_existing_successors() -> None:
    _, catalog = _scenario_catalog()
    profile_ids = {profile.profile_id for profile in default_profiles()}
    retired = cast(list[dict[str, object]], catalog["retired_scenarios"])

    assert retired
    for entry in retired:
        superseded = cast(dict[str, dict[str, str]], entry["retired"])["superseded_by"]
        assert set(superseded.values()) <= profile_ids
        assert not set(cast(dict[str, str], entry["profiles"]).values()) & profile_ids


def test_scenario_catalog_references_existing_files_and_every_manifest() -> None:
    root, catalog = _scenario_catalog()
    entries = [
        *cast(list[dict[str, object]], catalog["scenarios"]),
        *cast(list[dict[str, object]], catalog["retired_scenarios"]),
        *cast(list[dict[str, object]], catalog["native_only_records"]),
    ]
    referenced: set[str] = set()
    for entry in entries:
        evidence = cast(dict[str, list[str]], entry.get("evidence", entry))
        referenced.update(evidence["offline_manifests"])
        for path in (*evidence.get("docs", []), *evidence.get("data", [])):
            assert (root / path).is_file(), path
    profile_ids = {profile.profile_id for profile in default_profiles()}
    for entry in cast(list[dict[str, object]], catalog["unadvertised_profiles"]):
        assert {"profile", "note"} <= entry.keys() <= {"profile", "note", "offline_manifests"}
        assert entry["profile"] in profile_ids
        assert isinstance(entry["note"], str) and entry["note"]
        manifests = cast(list[str], entry.get("offline_manifests", []))
        assert isinstance(manifests, list) and all(isinstance(path, str) for path in manifests)
        referenced.update(manifests)
    for boundary in cast(list[dict[str, object]], catalog["excluded_boundaries"]):
        for path in cast(list[str], boundary["sources"]):
            assert (root / path).is_file(), path
    # Archived manifests stay on record but release_check reruns only those directly in data/.
    archived = {path for path in referenced if path.startswith("data/archive/")}
    assert all((root / path).is_file() for path in archived)
    discovered = {f"data/{path.name}" for path, _ in release_check.discover(root / "data")}
    assert referenced - archived == discovered
