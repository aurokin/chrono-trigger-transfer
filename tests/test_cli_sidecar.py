from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, cast

import pytest

import saveconv.games.chrono_trigger.template_compatibility as tc
from games.chrono_trigger.synthetic import initialize_save
from saveconv.cli import main
from saveconv.core.plans.conversion_plan import PlanMeta
from saveconv.core.sidecars.document import build_sidecar_document
from saveconv.games.chrono_trigger.adapters.ds import (
    EPOCH_NAME_OFFSET,
    FILE_HEADER_MARKER_BYTES,
    FILE_HEADER_MARKER_OFFSET,
    MIN_FILE_SIZE,
    MONEY_OFFSET,
    NAME_OFFSET,
    NAME_STRIDE,
    PARTY_OFFSET,
    SLOT_BASE,
    SLOT_SIZE,
    TIMER_MIRROR_OFFSET,
    TIMER_OFFSET,
    DsSaveAdapter,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.adapters.ds_dsv import DsDsvAdapter
from saveconv.games.chrono_trigger.adapters.snes import (
    FILE_SIZE,
    NAME_AREA_OFFSET,
    NAME_ENTRY_SIZE,
    encode_snes_name,
    write_snes_checksums,
)
from saveconv.games.chrono_trigger.adapters.snes import PARTY_OFFSET as SNES_PARTY_OFFSET
from saveconv.games.chrono_trigger.adapters.snes import SLOT_SIZE as SNES_SLOT_SIZE
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesTemplateRanking,
    SnesToDsDirection,
)
from saveconv.games.chrono_trigger.template_compatibility import (
    ProgressionBand,
    RankedTemplateCandidate,
    TemplateCandidate,
    TemplateCompatibility,
    assess_template_selection_policy,
)

_NAMES = ("Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus")
FULL_WIDTH_FROG = "\uff26\uff52\uff4f\uff47"
ELLIPSIS_FROG = "." * 12


def _ds_save(path: Path, *, frog: str, gold: int, seconds: int = 7200) -> Path:
    raw = bytearray(MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    for slot in range(3):
        base = SLOT_BASE + slot * SLOT_SIZE
        for index, name in enumerate((*_NAMES, "Epoch")):
            offset = NAME_OFFSET + index * NAME_STRIDE if name != "Epoch" else EPOCH_NAME_OFFSET
            text = (frog if name == "Frog" else name).encode("shift_jis")
            raw[base + offset : base + offset + 10] = text.ljust(10, b"\x00")
        raw[base + PARTY_OFFSET : base + PARTY_OFFSET + 3] = bytes((0, 2, 0x80))
        raw[base + MONEY_OFFSET : base + MONEY_OFFSET + 4] = gold.to_bytes(4, "little")
        for offset in (TIMER_OFFSET, TIMER_MIRROR_OFFSET):
            raw[base + offset : base + offset + 4] = seconds.to_bytes(4, "little")
    result = bytes(raw)
    for slot in range(3):
        result = write_ds_slot_checksum(result, slot)
    path.write_bytes(result)
    return path


def _snes_save(path: Path, *, frog: str = "Toad") -> Path:
    raw = bytearray(FILE_SIZE)
    initialize_save(raw, "snes-raw")
    for slot in range(3):
        base = slot * SNES_SLOT_SIZE
        for index, name in enumerate((*_NAMES, "Epoch")):
            start = base + NAME_AREA_OFFSET + index * NAME_ENTRY_SIZE
            raw[start : start + NAME_ENTRY_SIZE] = encode_snes_name(
                frog if name == "Frog" else name
            )
        raw[base + SNES_PARTY_OFFSET : base + SNES_PARTY_OFFSET + 3] = bytes((0, 2, 0x80))
    path.write_bytes(write_snes_checksums(bytes(raw)))
    return path


def _export(tmp_path: Path, *extra: str) -> tuple[int, Path]:
    source = _ds_save(tmp_path / "source.sav", frog=FULL_WIDTH_FROG, gold=20_000_000)
    template = _snes_save(tmp_path / "template.srm")
    out = tmp_path / "played.srm"
    code = main(
        [
            "ds-to-snes",
            "--force",
            "--target-profile",
            "chrono_trigger.snes.default",
            "--ds",
            str(source),
            "--ds-slot",
            "1",
            "--snes-template",
            str(template),
            "--snes-slot",
            "2",
            "--out",
            str(out),
            *extra,
        ]
    )
    return code, out


def _return(tmp_path: Path, snes: Path, snes_slot: str, *extra: str) -> tuple[int, Path, Path]:
    template = _ds_save(tmp_path / "ds-template.sav", frog="Frog", gold=1)
    out = tmp_path / "back.sav"
    report = tmp_path / "back.report.json"
    code = main(
        [
            "snes-to-ds",
            "--force",
            "--target-profile",
            "chrono_trigger.ds.safe_v1",
            "--snes",
            str(snes),
            "--snes-slot",
            snes_slot,
            "--ds-template",
            str(template),
            "--ds-slot",
            "1",
            "--out",
            str(out),
            "--json-report",
            str(report),
            *extra,
        ]
    )
    return code, out, report


def _ds_canonical(path: Path) -> Any:
    adapter = DsSaveAdapter()
    return adapter.extract_ir(adapter.parse(path.read_bytes()), 0).canonical


def _json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def test_round_trip_writes_discovers_and_restores_sidecar(tmp_path: Path) -> None:
    report_path = tmp_path / "export.report.json"
    code, played = _export(tmp_path, "--json-report", str(report_path))
    assert code == 0
    sidecar_path = tmp_path / "played.srm.saveconv.sidecar.json"
    sidecar = _json(sidecar_path)
    assert sidecar["export"]["target_slot"] == 1
    assert sidecar["lineage"]["canonical.progress.timer"] == 7200
    assert {entry["field"] for entry in sidecar["entries"]} == {
        "canonical.names.characters.Frog",
        "canonical.resources.gold",
        "canonical.ds_history.clear_count",
    }
    export_report = _json(report_path)
    assert export_report["sidecar_written"] is True
    assert export_report["sidecar"]["output_path"] == str(sidecar_path)
    assert export_report["sidecar_recommendation"]["payload_keys"] == ["entries"]

    code, back, back_report = _return(tmp_path, played, "2")

    assert code == 0
    canonical = _ds_canonical(back)
    assert canonical["names"]["characters"]["Frog"] == FULL_WIDTH_FROG
    assert canonical["resources"]["gold"] == 20_000_000
    report = _json(back_report)
    assert report["sidecar"]["input"] == {
        "path": str(sidecar_path),
        "origin": "discovered",
        "status": "applied",
        "reason": None,
    }
    assert {item["status"] for item in report["sidecar"]["restorations"]} == {
        "restored", "unsupported_field",
    }
    assert report["sidecar_written"] is False
    assert not (tmp_path / "back.sav.saveconv.sidecar.json").exists()


def test_written_sidecar_carries_the_story_baseline_and_the_return_reports_a_delta(
    tmp_path: Path,
) -> None:
    export_report_path = tmp_path / "export.report.json"
    _, played = _export(tmp_path, "--json-report", str(export_report_path))
    sidecar = _json(tmp_path / "played.srm.saveconv.sidecar.json")
    assert sidecar["schema_version"] == 2
    assert set(sidecar["story"]["ancestor"]) == {"events", "locations", "roster", "joined", "keys"}
    assert "ds_world" in sidecar["story"]["origin"]
    export_story = _json(export_report_path)["story"]
    assert export_story["writes"] == "none (stage 0)"
    assert export_story["governing_check"] == "join"

    _, _, back_report = _return(tmp_path, played, "2")

    story = _json(back_report)["story"]
    assert story["governing_check"] == "delta"
    assert story["delta"]["status"] == "computed"
    assert story["delta"]["events"] == []
    # The return template is not the export's source, so the fork check fails.
    assert story["delta"]["fork_check"]["passed"] is False
    assert story["delta"]["verdict"] == "rejected"


def test_version_1_sidecar_restores_exactly_as_a_version_2_sidecar(tmp_path: Path) -> None:
    _, played = _export(tmp_path)
    sidecar_path = tmp_path / "played.srm.saveconv.sidecar.json"
    _, back, report_path = _return(tmp_path, played, "2")
    with_story = (back.read_bytes(), _json(report_path))
    version_1 = _json(sidecar_path)
    del version_1["story"]
    version_1["schema_version"] = 1
    sidecar_path.write_text(json.dumps(version_1), encoding="utf-8")

    code, back, report_path = _return(tmp_path, played, "2")

    assert code == 0
    report = _json(report_path)
    assert back.read_bytes() == with_story[0]
    assert report["sidecar"] == with_story[1]["sidecar"]
    assert report["sidecar"]["input"]["status"] == "applied"
    assert report["story"]["delta"]["status"] == "no_ancestor"


def test_malformed_story_still_restores_fields_and_reports_an_unreadable_delta(
    tmp_path: Path,
) -> None:
    _, played = _export(tmp_path)
    sidecar_path = tmp_path / "played.srm.saveconv.sidecar.json"
    document = _json(sidecar_path)
    document["story"]["origin_settled_sha256"] = "not-a-digest"
    sidecar_path.write_text(json.dumps(document), encoding="utf-8")

    code, back, report_path = _return(tmp_path, played, "2", "--sidecar", "required")

    assert code == 0
    assert _ds_canonical(back)["names"]["characters"]["Frog"] == FULL_WIDTH_FROG
    report = _json(report_path)
    assert report["sidecar"]["input"]["status"] == "applied"
    assert {item["status"] for item in report["sidecar"]["restorations"]} == {
        "restored", "unsupported_field",
    }
    delta = report["story"]["delta"]
    assert (delta["status"], delta["verdict"]) == ("unreadable", "rejected")
    assert "SHA-256 hex digest" in delta["reason"]


def test_stale_sidecar_beside_an_overwritten_source_is_not_restored(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, played = _export(tmp_path)
    # A new playthrough replaces the exported save. Its Frog matches the exported
    # value, but its play time is lower than the exported lineage allows.
    _snes_save(played, frog="Frog")

    code, back, report_path = _return(tmp_path, played, "2", "--sidecar", "required")

    assert code == 0
    assert _ds_canonical(back)["names"]["characters"]["Frog"] == "Frog"
    sidecar = _json(report_path)["sidecar"]
    assert sidecar["input"]["status"] == "ignored"
    assert "canonical.progress.timer is 0, below the exported 7200" in sidecar["input"]["reason"]
    assert sidecar["restorations"] == []
    stderr = capsys.readouterr().err
    assert "ignored" in stderr
    assert "canonical.progress.timer is 0, below the exported 7200" in stderr


@pytest.mark.parametrize("mode", ["auto", "required"])
def test_discovered_sidecar_for_another_slot_is_ignored_in_every_mode(
    tmp_path: Path, mode: str
) -> None:
    _, played = _export(tmp_path)

    code, back, report_path = _return(tmp_path, played, "1", "--sidecar", mode)

    assert code == 0
    assert _ds_canonical(back)["names"]["characters"]["Frog"] == "Toad"
    sidecar = _json(report_path)["sidecar"]
    assert sidecar["input"]["status"] == "ignored"
    assert "exported slot 2, not source slot 1" in sidecar["input"]["reason"]


def test_explicit_mismatched_sidecar_is_rejected(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, played = _export(tmp_path)
    explicit = tmp_path / "played.srm.saveconv.sidecar.json"

    code, back, _ = _return(tmp_path, played, "1", "--sidecar-in", str(explicit))

    assert code == 2
    assert "cannot be used" in capsys.readouterr().err
    assert not back.exists()


def test_unreadable_discovered_sidecar_is_ignored_unless_required(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    played = _snes_save(tmp_path / "played.srm")
    (tmp_path / "played.srm.saveconv.sidecar.json").write_text("{", encoding="utf-8")

    code, back, _ = _return(tmp_path, played, "2", "--sidecar", "required")
    assert code == 2
    assert "cannot be used" in capsys.readouterr().err
    assert not back.exists()

    code, back, report_path = _return(tmp_path, played, "2")
    assert code == 0
    assert _json(report_path)["sidecar"]["input"]["status"] == "ignored"


def _pairing_sidecar(path: Path, *, exported_slot: int = 0) -> None:
    meta = PlanMeta("chrono-trigger", "snes-raw", "ds-raw", "test", 1, exported_slot)
    document = build_sidecar_document(meta, (), {"canonical.progress.timer": 0})
    path.write_text(json.dumps(document.to_dict()), encoding="utf-8")


def test_off_mode_never_reads_or_writes_and_refuses_only_a_pairing_sidecar(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    report_path = tmp_path / "export.report.json"
    code, played = _export(tmp_path, "--sidecar", "off", "--json-report", str(report_path))
    assert code == 0
    assert not (tmp_path / "played.srm.saveconv.sidecar.json").exists()
    assert _json(report_path)["sidecar_written"] is False

    code, _, _ = _return(tmp_path, played, "2", "--sidecar", "off", "--sidecar-in", "x.json")
    assert code == 2
    assert "cannot be combined with --sidecar off" in capsys.readouterr().err

    existing = tmp_path / "back.sav.saveconv.sidecar.json"
    existing.write_text("{}", encoding="utf-8")
    code, back, _ = _return(tmp_path, played, "2", "--sidecar", "off")
    assert code == 0
    assert existing.read_text(encoding="utf-8") == "{}"

    back.unlink()
    _pairing_sidecar(existing, exported_slot=2)
    code, back, _ = _return(tmp_path, played, "2", "--sidecar", "off")
    assert code == 0

    back.unlink()
    _pairing_sidecar(existing)
    code, back, _ = _return(tmp_path, played, "2", "--sidecar", "off")
    assert code == 2
    assert "would pair with the new --out" in capsys.readouterr().err
    assert not back.exists()


def test_lossless_rewrite_supersedes_a_stale_output_sidecar(tmp_path: Path) -> None:
    played = _snes_save(tmp_path / "played.srm")
    stale = tmp_path / "back.sav.saveconv.sidecar.json"
    stale.write_text("stale", encoding="utf-8")

    code, _, report_path = _return(tmp_path, played, "2")

    assert code == 0
    assert _json(stale)["entries"] == []
    assert _json(report_path)["sidecar"]["output_path"] == str(stale)


def test_dry_run_reports_captures_without_writing_a_sidecar(tmp_path: Path) -> None:
    report_path = tmp_path / "dry.report.json"
    code, _ = _export(tmp_path, "--dry-run", "--json-report", str(report_path))

    assert code == 0
    report = _json(report_path)
    assert report["sidecar_written"] is None
    assert len(report["sidecar"]["captures"]) == 3
    assert not (tmp_path / "played.srm.saveconv.sidecar.json").exists()


def test_report_may_not_alias_the_output_sidecar(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _ = _export(tmp_path, "--json-report", str(tmp_path / "played.srm.saveconv.sidecar.json"))

    assert code == 2
    assert "must not reuse the same path" in capsys.readouterr().err


def _band(confidence: str) -> ProgressionBand:
    return ProgressionBand(
        band_id="early_present",
        label="Early Present",
        confidence=cast(Any, confidence),
        map_id=496,
        position={"x": 53, "y": 29},
        reasons=("test anchor",),
    )


def _single_candidate_ranking(template: Path) -> SnesTemplateRanking:
    candidate = TemplateCandidate(
        template_id="temp_catalog_slot1",
        fixture_id="fixture",
        family_id="temp_catalog",
        spawn_profile_id="early_present_anchor",
        path=str(template),
        slot_number=1,
        band_id="early_present",
        active_party=("Crono", "Marle"),
        support_level="trusted",
        selection_role="primary",
        map_id=496,
        position={"x": 53, "y": 29},
        notes=(),
    )
    compatibility = TemplateCompatibility(
        classification="risky",
        score=80,
        source_band=_band("weak"),
        target_band=_band("strong"),
        reasons=("test",),
    )
    party_match = cast(
        Any,
        tc._party_match_payload,  # pyright: ignore[reportPrivateUsage]
    )(("Crono", "Marle"), candidate.active_party)
    ranked = RankedTemplateCandidate(
        rank=1,
        candidate=candidate,
        compatibility=compatibility,
        selection_policy=assess_template_selection_policy(
            candidate=candidate, compatibility=compatibility
        ),
        party_match=party_match,
        reasons=("test",),
    )
    return SnesTemplateRanking(source_band=_band("weak"), ranked_candidates=(ranked,))


def test_auto_snes_to_ds_restores_from_a_discovered_sidecar(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, played = _export(tmp_path)
    template = _ds_save(tmp_path / "catalog.sav", frog="Frog", gold=1)
    ranking = _single_candidate_ranking(template)

    def _rank(self: SnesToDsDirection, **kwargs: object) -> SnesTemplateRanking:
        del self, kwargs
        return ranking

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _rank)
    out = tmp_path / "auto.sav"
    report_path = tmp_path / "auto.report.json"

    code = main(
        [
            "auto-snes-to-ds",
            "--target-profile",
            "chrono_trigger.ds.default",
            "--snes",
            str(played),
            "--snes-slot",
            "2",
            "--allow-untrusted-template",
            "--out",
            str(out),
            "--json-report",
            str(report_path),
        ]
    )

    assert code == 0
    assert _ds_canonical(out)["names"]["characters"]["Frog"] == FULL_WIDTH_FROG
    assert _json(report_path)["sidecar"]["input"]["status"] == "applied"


def test_dsv_export_sidecar_restores_through_its_raw_contents(tmp_path: Path) -> None:
    source = _snes_save(tmp_path / "source.srm", frog=ELLIPSIS_FROG)
    raw_template = _ds_save(tmp_path / "template.sav", frog="Frog", gold=1)
    dsv_template = tmp_path / "template.dsv"
    dsv_template.write_bytes(DsDsvAdapter().wrap(raw_template.read_bytes()))
    exported = tmp_path / "played.dsv"
    code = main(
        [
            "snes-to-ds",
            "--target-profile",
            "chrono_trigger.ds.safe_v1",
            "--snes",
            str(source),
            "--snes-slot",
            "1",
            "--ds-template",
            str(dsv_template),
            "--ds-slot",
            "1",
            "--out",
            str(exported),
        ]
    )
    assert code == 0
    sidecar = tmp_path / "played.dsv.saveconv.sidecar.json"
    assert _json(sidecar)["export"]["target_format"] == "ds-dsv"
    # The reverse command needs raw DS bytes, so the sidecar is named explicitly.
    raw = tmp_path / "played-raw.sav"
    raw.write_bytes(DsDsvAdapter().parse(exported.read_bytes()).raw_bytes)
    back = tmp_path / "back.srm"

    code = main(
        [
            "ds-to-snes",
            "--target-profile",
            "chrono_trigger.snes.default",
            "--ds",
            str(raw),
            "--ds-slot",
            "1",
            "--snes-template",
            str(_snes_save(tmp_path / "snes-template.srm")),
            "--snes-slot",
            "3",
            "--sidecar-in",
            str(sidecar),
            "--out",
            str(back),
        ]
    )

    assert code == 0
    frog = 2 * SNES_SLOT_SIZE + NAME_AREA_OFFSET + 4 * NAME_ENTRY_SIZE
    assert back.read_bytes()[frog : frog + NAME_ENTRY_SIZE] == bytes.fromhex("F1F1F1F10000")


def test_abrupt_exit_keeps_previous_artifacts_and_allows_fresh_recovery(tmp_path: Path) -> None:
    source = _ds_save(tmp_path / "source.sav", frog=FULL_WIDTH_FROG, gold=12_345)
    template = _snes_save(tmp_path / "template.srm")

    def arguments(output: Path) -> list[str]:
        return [
            "ds-to-snes",
            "--force",
            "--target-profile",
            "chrono_trigger.snes.default",
            "--ds",
            str(source),
            "--ds-slot",
            "1",
            "--snes-template",
            str(template),
            "--snes-slot",
            "2",
            "--out",
            str(output),
            "--json-report",
            str(output.with_suffix(".report.json")),
        ]

    interrupted = tmp_path / "interrupted.srm"
    assert main(arguments(interrupted)) == 0
    previous_paths = (
        interrupted,
        interrupted.with_name(interrupted.name + ".saveconv.sidecar.json"),
        interrupted.with_suffix(".report.json"),
    )
    previous = {path: path.read_bytes() for path in previous_paths}
    _ds_save(source, frog=FULL_WIDTH_FROG, gold=20_000_000)
    inputs = {path: path.read_bytes() for path in (source, template)}
    expected = tmp_path / "expected.srm"
    assert main(arguments(expected)) == 0

    # Exit after publishing the new save, before publishing its sidecar/report.
    # os._exit bypasses rollback on every supported platform.
    child = """
import os, sys
from pathlib import Path
import saveconv.cli as cli
destination = Path(sys.argv[1])
replace = cli.os.replace
def interrupted_replace(source, target):
    replace(source, target)
    if Path(target) == destination:
        os._exit(91)
cli.os.replace = interrupted_replace
raise SystemExit(cli.main(sys.argv[2:]))
"""
    result = subprocess.run(
        [sys.executable, "-c", child, str(interrupted), *arguments(interrupted)],
        capture_output=True,
        check=False,
    )
    assert result.returncode == 91, result.stderr.decode()
    assert interrupted.read_bytes() == expected.read_bytes()
    assert not previous_paths[1].exists()
    assert not previous_paths[2].exists()
    for path, payload in previous.items():
        backups = tuple(
            backup
            for backup in tmp_path.glob(f".{path.name}.*.bak")
            if backup.read_bytes() == payload
        )
        assert len(backups) == 1

    recovered = tmp_path / "recovered.srm"
    assert main(arguments(recovered)) == 0
    assert recovered.read_bytes() == expected.read_bytes()
    recovered_sidecar = recovered.with_name(recovered.name + ".saveconv.sidecar.json")
    expected_sidecar = expected.with_name(expected.name + ".saveconv.sidecar.json")
    assert recovered_sidecar.read_bytes() == expected_sidecar.read_bytes()
    report = _json(recovered.with_suffix(".report.json"))
    assert report["sidecar_written"] is True
    assert report["sidecar"]["output_path"] == str(recovered_sidecar)
    expected_report = _json(expected.with_suffix(".report.json"))
    assert report["sidecar"]["captures"] == expected_report["sidecar"]["captures"]
    assert all(path.read_bytes() == payload for path, payload in inputs.items())


@pytest.mark.parametrize("required", [False, True])
@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        ("count", "1..99"),
        ("lineage-surrogate", "valid Unicode"),
        ("unknown-lineage", "unknown marker"),
        ("name-nul", "not representable"),
        ("story-surrogate", "valid Unicode"),
    ],
)
def test_malformed_discovered_payload_warns_or_refuses_by_mode(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    required: bool,
    mutation: str,
    message: str,
) -> None:
    code, played = _export(tmp_path)
    assert code == 0
    sidecar = played.with_name(played.name + ".saveconv.sidecar.json")
    payload = _json(sidecar)
    if mutation == "count":
        payload["entries"] = [
            {
                "field": "canonical.inventory.ds_only[0x4020]",
                "original_value": 100,
                "exported_value": 0,
                "reason": "test",
            }
        ]
    elif mutation == "name-nul":
        payload["entries"] = [
            {
                "field": "canonical.names.characters.Crono",
                "original_value": "A\x00B",
                "exported_value": "Crono",
                "reason": "test",
            }
        ]
    elif mutation == "story-surrogate":
        payload["story"]["ancestor"] = {"\ud800": "00"}
    else:
        payload["lineage"]["\ud800" if mutation == "lineage-surrogate" else "unknown"] = 0
    sidecar.write_text(json.dumps(payload), encoding="utf-8")
    capsys.readouterr()

    code, back, report_path = _return(
        tmp_path, played, "2", "--sidecar", "required" if required else "auto"
    )

    assert code == (2 if required else 0)
    assert back.exists() is not required
    stderr = capsys.readouterr().err
    assert message in stderr
    assert "Traceback" not in stderr
    if required:
        assert "cannot be used" in stderr
    else:
        assert "ignored" in stderr
        assert _json(report_path)["sidecar"]["input"]["status"] == "ignored"
