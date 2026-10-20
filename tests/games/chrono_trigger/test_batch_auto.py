from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, cast

import pytest

import saveconv.games.chrono_trigger.template_compatibility as tc
from games.chrono_trigger.synthetic import ds_slot, initialize_save, snes_slot
from saveconv.core.policies.capability_profiles import default_profiles
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters.ds import (
    EPOCH_NAME_OFFSET,
    FILE_HEADER_MARKER_BYTES,
    FILE_HEADER_MARKER_OFFSET,
    MAP_ID_OFFSET,
    MIN_FILE_SIZE,
    MONEY_OFFSET,
    NAME_OFFSET,
    NAME_STRIDE,
    NAME_TEXT_LENGTH,
    PARTY_OFFSET,
    POSITION_WORD_OFFSET,
    SAVE_COUNT_OFFSET,
    SLOT_BASE,
    SLOT_SIZE,
    TIMER_MIRROR_OFFSET,
    TIMER_OFFSET,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    FILE_SIZE as SNES_FILE_SIZE,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    GOLD_OFFSET,
    NAME_AREA_OFFSET,
    NAME_ENTRY_SIZE,
    PLAYER_XY_OFFSET,
    WORLD_OFFSET,
    write_snes_checksums,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    PARTY_OFFSET as SNES_PARTY_OFFSET,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    SAVE_COUNT_OFFSET as SNES_SAVE_COUNT_OFFSET,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    SLOT_SIZE as SNES_SLOT_SIZE,
)
from saveconv.games.chrono_trigger.batch_auto import (
    BatchAutoEntry,
    build_batch_auto_snes_to_ds_report,
    summarize_batch_auto_snes_to_ds_reports,
)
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


def _target_profile() -> Any:
    return next(
        profile
        for profile in default_profiles()
        if profile.profile_id == "chrono_trigger.ds.default"
    )


def _encode_ds_text(text: str) -> bytes:
    payload = text.encode("shift_jis")
    return payload + b"\x00" * (NAME_TEXT_LENGTH - len(payload))


def _write_ds_template(path: Path) -> None:
    raw = bytearray(MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    slot = ds_slot()
    slot[EPOCH_NAME_OFFSET : EPOCH_NAME_OFFSET + NAME_TEXT_LENGTH] = _encode_ds_text("Epoch")
    slot[PARTY_OFFSET : PARTY_OFFSET + 3] = b"\x00\x01\x02"
    slot[MONEY_OFFSET : MONEY_OFFSET + 4] = (123).to_bytes(4, "little")
    slot[SAVE_COUNT_OFFSET : SAVE_COUNT_OFFSET + 4] = (4).to_bytes(4, "little")
    slot[TIMER_OFFSET : TIMER_OFFSET + 4] = (3600).to_bytes(4, "little")
    slot[TIMER_MIRROR_OFFSET : TIMER_MIRROR_OFFSET + 4] = (3600).to_bytes(4, "little")
    slot[MAP_ID_OFFSET : MAP_ID_OFFSET + 2] = (464).to_bytes(2, "little")
    slot[POSITION_WORD_OFFSET : POSITION_WORD_OFFSET + 2] = (
        (24 | (22 << 8)).to_bytes(2, "little")
    )
    for index, name in enumerate(("Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus")):
        start = NAME_OFFSET + index * NAME_STRIDE
        slot[start : start + NAME_TEXT_LENGTH] = _encode_ds_text(name)
    for slot_index in range(3):
        start = SLOT_BASE + slot_index * SLOT_SIZE
        raw[start : start + SLOT_SIZE] = slot
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    path.write_bytes(out)


def _make_snes_slot() -> bytes:
    slot = snes_slot()
    slot[SNES_PARTY_OFFSET : SNES_PARTY_OFFSET + 3] = b"\x00\x01\x02"
    slot[SNES_SAVE_COUNT_OFFSET] = 9
    slot[GOLD_OFFSET : GOLD_OFFSET + 3] = (654321).to_bytes(3, "little")
    slot[WORLD_OFFSET : WORLD_OFFSET + 2] = (464).to_bytes(2, "little")
    slot[PLAYER_XY_OFFSET] = 24
    slot[PLAYER_XY_OFFSET + 1] = 22
    default_names = (
        b"\xad\xae\xb5\xa0\x00\x00",
        b"\xac\xa8\xb1\xa0\x00\x00",
        b"\xab\xb4\xad\xa0\x00\x00",
        b"\xa1\xae\xab\xb3\x00\x00",
        b"\xa6\xab\xa4\xad\x00\x00",
        b"\xa0\xb8\xab\xa0\x00\x00",
        b"\xa9\xa0\xad\xb4\xb2\x00",
        b"\xb6\xa8\xad\xa6\xb2\x00",
    )
    for index, name_bytes in enumerate(default_names):
        start = NAME_AREA_OFFSET + index * NAME_ENTRY_SIZE
        slot[start : start + NAME_ENTRY_SIZE] = name_bytes
    return bytes(slot)


def _write_snes_fixture(path: Path) -> None:
    raw = bytearray(SNES_FILE_SIZE)
    raw[0:SNES_SLOT_SIZE] = _make_snes_slot()
    path.write_bytes(write_snes_checksums(bytes(raw)))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_manifest(path: Path, snes_path: Path, *, include_ds: bool = False) -> None:
    fixtures: list[dict[str, object]] = [
        {
            "fixture_id": "source",
            "path": snes_path.name,
            "format": "snes-raw",
            "wrapper": "raw",
            "size_bytes": snes_path.stat().st_size,
            "sha256": _sha256(snes_path),
            "origin": {"kind": "generated", "source_url": None, "detail": "test"},
            "slot_summary": {"slot_count": 3, "occupied_slots": [1]},
            "proves": ["batch source"],
            "confidence": "high",
            "usage": ["regression"],
            "notes": [],
        }
    ]
    if include_ds:
        ds_path = path.parent / "extra.sav"
        _write_ds_template(ds_path)
        fixtures.append(
            {
                "fixture_id": "extra-ds",
                "path": ds_path.name,
                "format": "ds-raw",
                "wrapper": "raw",
                "size_bytes": ds_path.stat().st_size,
                "sha256": _sha256(ds_path),
                "origin": {"kind": "generated", "source_url": None, "detail": "test"},
                "slot_summary": {"slot_count": 3, "occupied_slots": [1, 2, 3]},
                "proves": ["ignored by batch SNES runner"],
                "confidence": "high",
                "usage": ["regression"],
                "notes": [],
            }
        )
    path.write_text(json.dumps({"version": 1, "fixtures": fixtures}), encoding="utf-8")


def _candidate(template_path: Path) -> TemplateCandidate:
    return TemplateCandidate(
        template_id="template-slot1",
        fixture_id="template",
        family_id="family",
        spawn_profile_id="late_open_hub_anchor",
        path=str(template_path),
        slot_number=1,
        band_id="late_open_hub",
        active_party=("Crono", "Marle", "Lucca"),
        support_level="trusted",
        selection_role="primary",
        map_id=464,
        position={"x": 24, "y": 22},
        notes=(),
    )


def _ranking(template_path: Path) -> SnesTemplateRanking:
    band = ProgressionBand(
        band_id="late_open_hub",
        label="End of Time / Late-Open Hub",
        confidence="weak",
        map_id=464,
        position={"x": 24, "y": 22},
        reasons=("source world matches late-open hub",),
    )
    target_band = ProgressionBand(
        band_id="late_open_hub",
        label="End of Time / Late-Open Hub",
        confidence="strong",
        map_id=464,
        position={"x": 24, "y": 22},
        reasons=("trusted template anchor",),
    )
    compatibility = TemplateCompatibility(
        classification="risky",
        score=80,
        source_band=band,
        target_band=target_band,
        reasons=("same band but weaker source evidence",),
    )
    candidate = _candidate(template_path)
    party_match = cast(
        Any,
        tc._party_match_payload,  # pyright: ignore[reportPrivateUsage]
    )(("Crono", "Marle", "Lucca"), candidate.active_party)
    ranked = RankedTemplateCandidate(
        rank=1,
        candidate=candidate,
        compatibility=compatibility,
        selection_policy=assess_template_selection_policy(
            candidate=candidate,
            compatibility=compatibility,
        ),
        party_match=party_match,
        reasons=("catalog prefers this candidate as the primary anchor for its band",),
    )
    return SnesTemplateRanking(
        source_band=band,
        ranked_candidates=(ranked,),
        source_party=("Crono", "Marle", "Lucca"),
    )


def test_build_batch_auto_snes_to_ds_report_summarizes_manifest_slots(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    template_path = tmp_path / "template.sav"
    manifest_path = tmp_path / "fixtures.json"
    _write_snes_fixture(snes_path)
    _write_ds_template(template_path)
    _write_manifest(manifest_path, snes_path, include_ds=True)

    def _mock_rank_templates(
        self: SnesToDsDirection,
        *,
        source_bytes: bytes,
        source_slot: int,
        include_supporting_only: bool = True,
        top: int | None = None,
    ) -> SnesTemplateRanking:
        del self, source_bytes, source_slot, top
        assert include_supporting_only is False
        return _ranking(template_path)

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)

    report = build_batch_auto_snes_to_ds_report(
        manifest_path=manifest_path,
        profile=_target_profile(),
        policy=compatible_policy(),
        include_supporting_only=False,
    )

    assert report.status == "ok"
    assert report.totals == {"fixtures": 2, "snes_slots": 1, "ok": 1, "errors": 0}
    entry = report.entries[0]
    assert entry.fixture_id == "source"
    assert entry.source_slot == 1
    assert entry.selected_template is not None
    assert entry.selected_template["template_id"] == "template-slot1"
    assert entry.template_compatibility is not None
    assert entry.template_compatibility["classification"] == "risky"
    assert entry.outcome_summary is not None
    assert entry.outcome_summary["continuation_status"] == "risky"
    payload = report.to_dict()
    assert payload["dry_run"] is True
    assert cast(list[dict[str, object]], payload["entries"])[0]["status"] == "ok"


def test_build_batch_auto_snes_to_ds_report_records_slot_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snes_path = tmp_path / "source.srm"
    manifest_path = tmp_path / "fixtures.json"
    _write_snes_fixture(snes_path)
    _write_manifest(manifest_path, snes_path)

    def _mock_rank_templates(
        self: SnesToDsDirection,
        *,
        source_bytes: bytes,
        source_slot: int,
        include_supporting_only: bool = True,
        top: int | None = None,
    ) -> SnesTemplateRanking:
        del self, source_bytes, source_slot, include_supporting_only, top
        return SnesTemplateRanking(
            source_band=_ranking(tmp_path / "missing.sav").source_band,
            ranked_candidates=(),
        )

    monkeypatch.setattr(SnesToDsDirection, "rank_templates", _mock_rank_templates)

    report = build_batch_auto_snes_to_ds_report(
        manifest_path=manifest_path,
        profile=_target_profile(),
        policy=compatible_policy(),
    )

    assert report.status == "error"
    assert report.totals["errors"] == 1
    assert report.entries[0].selected_template is None
    assert "no curated DS templates" in report.entries[0].issues[0]


def test_batch_auto_entry_to_dict_serializes_errors() -> None:
    entry = BatchAutoEntry(
        fixture_id="source",
        source_path="source.srm",
        source_slot=1,
        status="error",
        source_band=None,
        selected_template=None,
        template_compatibility=None,
        outcome_summary=None,
        issues=("failed",),
    )

    assert entry.to_dict()["issues"] == ["failed"]


def test_summarize_batch_auto_snes_to_ds_reports_counts_risks(tmp_path: Path) -> None:
    report_path = tmp_path / "batch.json"
    report_path.write_text(
        json.dumps(
            {
                "status": "error",
                "manifest_path": "fixtures.json",
                "dry_run": True,
                "totals": {"fixtures": 3, "snes_slots": 3, "ok": 2, "errors": 1},
                "entries": [
                    {
                        "fixture_id": "trusted",
                        "source_path": "trusted.srm",
                        "source_slot": 1,
                        "status": "ok",
                        "source_band": {"band_id": "late_open_hub"},
                        "selected_template": {
                            "template_id": "dethguild_slot1",
                            "family_id": "dethguild",
                        },
                        "template_compatibility": {"classification": "compatible"},
                        "outcome_summary": {
                            "continuation_status": "trusted",
                            "blocked": ["story_state"],
                        },
                        "issues": [],
                    },
                    {
                        "fixture_id": "risky",
                        "source_path": "risky.srm",
                        "source_slot": 1,
                        "status": "ok",
                        "source_band": {"band_id": "final_approach"},
                        "selected_template": {
                            "template_id": "gamefaqs_18485_slot1",
                            "family_id": "gamefaqs_18485",
                        },
                        "template_compatibility": {"classification": "risky"},
                        "outcome_summary": {
                            "continuation_status": "risky",
                            "blocked": ["story_state", "world"],
                        },
                        "issues": [],
                    },
                    {
                        "fixture_id": "failed",
                        "source_path": "failed.srm",
                        "source_slot": 2,
                        "status": "error",
                        "source_band": None,
                        "selected_template": None,
                        "template_compatibility": None,
                        "outcome_summary": None,
                        "issues": ["failed"],
                    },
                ],
            }
        ),
        encoding="utf-8",
    )

    summary = summarize_batch_auto_snes_to_ds_reports([report_path])

    assert summary["status"] == "warning"
    assert summary["report_count"] == 1
    assert summary["entry_count"] == 3
    counts = cast(dict[str, dict[str, int]], summary["counts"])
    assert counts["entry_status"] == {"error": 1, "ok": 2}
    assert counts["source_band"] == {"final_approach": 1, "late_open_hub": 1}
    assert counts["selected_template"] == {
        "dethguild_slot1": 1,
        "gamefaqs_18485_slot1": 1,
    }
    assert counts["template_family"] == {"dethguild": 1, "gamefaqs_18485": 1}
    assert counts["compatibility"] == {"compatible": 1, "risky": 1}
    assert counts["continuation_status"] == {"risky": 1, "trusted": 1}
    assert counts["blocked_groups"] == {"story_state": 2, "world": 1}
    risks = cast(list[dict[str, object]], summary["risk_entries"])
    assert [risk["reason"] for risk in risks] == ["non_compatible_template", "entry_error"]


def test_summarize_batch_auto_snes_to_ds_reports_marks_clean_reports_ok(tmp_path: Path) -> None:
    report_path = tmp_path / "batch.json"
    report_path.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "fixture_id": "trusted",
                        "source_path": "trusted.srm",
                        "source_slot": 1,
                        "status": "ok",
                        "source_band": {"band_id": "late_open_hub"},
                        "selected_template": {
                            "template_id": "dethguild_slot1",
                            "family_id": "dethguild",
                        },
                        "template_compatibility": {"classification": "compatible"},
                        "outcome_summary": {
                            "continuation_status": "trusted",
                            "blocked": [],
                        },
                        "issues": [],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    summary = summarize_batch_auto_snes_to_ds_reports([report_path])

    assert summary["status"] == "ok"
    assert summary["risk_entries"] == []


def test_summarize_batch_auto_snes_to_ds_reports_rejects_invalid_json(tmp_path: Path) -> None:
    report_path = tmp_path / "batch.json"
    report_path.write_text("{", encoding="utf-8")

    with pytest.raises(Exception, match="is not valid JSON"):
        summarize_batch_auto_snes_to_ds_reports([report_path])


def test_summarize_batch_auto_snes_to_ds_reports_rejects_non_object_json(
    tmp_path: Path,
) -> None:
    report_path = tmp_path / "batch.json"
    report_path.write_text("[]", encoding="utf-8")

    with pytest.raises(Exception, match="top-level JSON object"):
        summarize_batch_auto_snes_to_ds_reports([report_path])


def test_summarize_batch_auto_snes_to_ds_reports_rejects_missing_entries(
    tmp_path: Path,
) -> None:
    report_path = tmp_path / "batch.json"
    report_path.write_text(json.dumps({}), encoding="utf-8")

    with pytest.raises(Exception, match="entries must be a list"):
        summarize_batch_auto_snes_to_ds_reports([report_path])


def test_summarize_batch_auto_snes_to_ds_reports_rejects_bad_entries(tmp_path: Path) -> None:
    report_path = tmp_path / "batch.json"
    report_path.write_text(json.dumps({"entries": ["bad"]}), encoding="utf-8")

    with pytest.raises(Exception, match=r"entries\[0\] must be an object"):
        summarize_batch_auto_snes_to_ds_reports([report_path])


def test_summarize_batch_auto_snes_to_ds_reports_flags_non_trusted_continuation(
    tmp_path: Path,
) -> None:
    report_path = tmp_path / "batch.json"
    report_path.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "fixture_id": "shifted",
                        "source_path": "shifted.srm",
                        "source_slot": 1,
                        "status": "ok",
                        "source_band": {"band_id": "late_open_hub"},
                        "selected_template": {
                            "template_id": "dethguild_slot1",
                            "family_id": "dethguild",
                        },
                        "template_compatibility": {"classification": "compatible"},
                        "outcome_summary": {
                            "continuation_status": "risky",
                            "blocked": "bad",
                        },
                        "issues": [],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    summary = summarize_batch_auto_snes_to_ds_reports([report_path])

    risks = cast(list[dict[str, object]], summary["risk_entries"])
    assert risks[0]["reason"] == "non_trusted_continuation"
    counts = cast(dict[str, dict[str, int]], summary["counts"])
    assert counts["blocked_groups"] == {}
