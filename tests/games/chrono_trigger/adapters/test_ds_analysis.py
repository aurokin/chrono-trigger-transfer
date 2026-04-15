from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

import pytest

import saveconv.games.chrono_trigger.adapters.ds_analysis as ds_analysis_module
from saveconv.core.errors import SaveconvError
from saveconv.games.chrono_trigger.adapters.ds import (
    MAP_ID_OFFSET,
    MONEY_OFFSET,
    POSITION_WORD_OFFSET,
    SLOT_BASE,
    SLOT_COUNT,
    SLOT_SIZE,
    TIMER_OFFSET,
)
from saveconv.games.chrono_trigger.adapters.ds_analysis import (
    build_diagnostic_changes,
    build_experiment_assessment,
    build_known_field_changes,
    build_offset_ranges,
    build_semantic_value_units_changed,
    build_slot_change_report,
    build_status_candidate_family_hits,
    build_watch_window_hits,
    classify_ds_slot_state,
    default_snapshot_path,
    load_ds_compare_report,
    reclassify_conditional_progress_offsets,
    summarize_ds_compare_reports,
    summarize_ds_inspection_reports,
)

_require_string_list = cast(
    Callable[..., list[str]],
    ds_analysis_module.__dict__["_require_string_list"],
)
_extract_compare_report_assessment = cast(
    Callable[..., tuple[str, list[str], list[str]]],
    ds_analysis_module.__dict__["_extract_compare_report_assessment"],
)
_collect_compare_slot_change_summaries = cast(
    Callable[..., tuple[list[dict[str, int]], list[dict[str, object]], list[dict[str, object]]]],
    ds_analysis_module.__dict__["_collect_compare_slot_change_summaries"],
)
_require_slot_number = cast(
    Callable[..., int],
    ds_analysis_module.__dict__["_require_slot_number"],
)
_append_unknown_range_summaries = cast(
    Callable[..., None],
    ds_analysis_module.__dict__["_append_unknown_range_summaries"],
)
_append_watch_window_summaries = cast(
    Callable[..., None],
    ds_analysis_module.__dict__["_append_watch_window_summaries"],
)
_append_status_candidate_summaries = cast(
    Callable[..., None],
    ds_analysis_module.__dict__["_append_status_candidate_summaries"],
)


def test_build_offset_ranges_collapses_contiguous_runs() -> None:
    assert build_offset_ranges([]) == []
    assert build_offset_ranges([5, 6, 8, 10, 11, 11]) == [
        {"start": 5, "end": 6},
        {"start": 8, "end": 8},
        {"start": 10, "end": 11},
    ]


def test_default_snapshot_path_replaces_suffix() -> None:
    assert default_snapshot_path(Path("fixture.sav")) == Path("fixture.inspect.json")


def test_classify_ds_slot_state_detects_valid_placeholder_and_unknown() -> None:
    valid_slot: dict[str, Any] = {
        "checksum_valid": True,
        "warnings": [],
        "resources": {
            "gold": 123,
            "save_count": 1,
            "silver_points": 4,
            "cat_food": 0,
        },
        "party_ids": [0, 1, 2],
        "unknown_party_ids": [],
        "epoch_name": "Epoch",
        "character_names": {"Crono": "Crono"},
    }
    placeholder_slot: dict[str, Any] = {
        "checksum_valid": False,
        "warnings": ["unsupported DS Shift_JIS bytes rendered as replacement text"],
        "resources": {
            "gold": 0xFFFFFFFF,
            "save_count": 0xFFFFFFFF,
            "silver_points": 0xFF,
            "cat_food": 0xFF,
        },
        "party_ids": [0xFF, 0xFF, 0xFF],
        "unknown_party_ids": [0xFF, 0xFF, 0xFF],
        "epoch_name": "\ufffd" * 10,
        "character_names": {"Crono": "\ufffd" * 10},
    }
    unknown_slot: dict[str, Any] = {
        "checksum_valid": True,
        "warnings": ["unexpected but decodable slot state"],
        "resources": {
            "gold": 123,
            "save_count": 1,
            "silver_points": 4,
            "cat_food": 0,
        },
        "party_ids": [0, 1, 2],
        "unknown_party_ids": [],
        "epoch_name": "Epoch",
        "character_names": {"Crono": "Crono"},
    }
    invalid_checksum_slot: dict[str, Any] = {
        "checksum_valid": False,
        "warnings": ["checksum mismatch"],
        "resources": {
            "gold": 123,
            "save_count": 1,
            "silver_points": 4,
            "cat_food": 0,
        },
        "party_ids": [0, 1, 2],
        "unknown_party_ids": [],
        "epoch_name": "Epoch",
        "character_names": {"Crono": "Crono"},
    }

    assert classify_ds_slot_state(valid_slot) == "valid"
    assert classify_ds_slot_state(placeholder_slot) == "placeholder_like"
    assert classify_ds_slot_state(invalid_checksum_slot) == "invalid_checksum"
    assert classify_ds_slot_state(unknown_slot) == "unknown"


def test_build_slot_change_report_separates_checksum_known_and_unknown_offsets() -> None:
    slot_zero_money = SLOT_BASE + MONEY_OFFSET
    slot_one_unknown = SLOT_BASE + SLOT_SIZE + 0x0200

    slot_changes = build_slot_change_report(
        [SLOT_BASE, SLOT_BASE + 1, slot_zero_money, slot_zero_money + 1, slot_one_unknown]
    )

    assert slot_changes[0]["changed_local_offsets"] == [0, 1, MONEY_OFFSET, MONEY_OFFSET + 1]
    assert slot_changes[0]["checksum_local_offsets"] == [0, 1]
    assert slot_changes[0]["known_field_local_offsets"] == [MONEY_OFFSET, MONEY_OFFSET + 1]
    assert slot_changes[0]["unknown_local_offsets"] == []
    assert slot_changes[0]["checksum_only"] is False
    assert slot_changes[1]["changed_local_offsets"] == [0x0200]
    assert slot_changes[1]["checksum_local_offsets"] == []
    assert slot_changes[1]["known_field_local_offsets"] == []
    assert slot_changes[1]["unknown_local_offsets"] == [0x0200]
    assert slot_changes[2]["changed_local_offsets"] == []


def test_build_slot_change_report_treats_map_and_position_offsets_as_known() -> None:
    slot_zero_map = SLOT_BASE + MAP_ID_OFFSET
    slot_zero_position = SLOT_BASE + POSITION_WORD_OFFSET

    slot_changes = build_slot_change_report(
        [
            slot_zero_map,
            slot_zero_map + 1,
            slot_zero_position,
            slot_zero_position + 1,
        ]
    )

    assert slot_changes[0]["known_field_local_offsets"] == [
        MAP_ID_OFFSET,
        MAP_ID_OFFSET + 1,
        POSITION_WORD_OFFSET,
        POSITION_WORD_OFFSET + 1,
    ]
    assert slot_changes[0]["unknown_local_offsets"] == []


def test_reclassify_conditional_progress_offsets_demotes_invalid_slot_progress() -> None:
    slot_zero_timer = SLOT_BASE + TIMER_OFFSET
    slot_zero_map = SLOT_BASE + MAP_ID_OFFSET
    slot_zero_position = SLOT_BASE + POSITION_WORD_OFFSET

    slot_changes = build_slot_change_report(
        [
            slot_zero_timer,
            slot_zero_timer + 1,
            slot_zero_timer + 2,
            slot_zero_timer + 3,
            slot_zero_map,
            slot_zero_map + 1,
            slot_zero_position,
            slot_zero_position + 1,
        ]
    )

    before_slots = cast(
        list[dict[str, object]],
        [{"checksum_valid": False}] + [{"checksum_valid": True} for _ in range(SLOT_COUNT - 1)],
    )
    after_slots = cast(
        list[dict[str, object]],
        [{"checksum_valid": True}] + [{"checksum_valid": True} for _ in range(SLOT_COUNT - 1)],
    )
    reclassified = reclassify_conditional_progress_offsets(
        slot_changes=slot_changes,
        before_slots=before_slots,
        after_slots=after_slots,
    )

    assert reclassified[0]["known_field_local_offsets"] == []
    assert reclassified[0]["unknown_local_offsets"] == [
        MAP_ID_OFFSET,
        MAP_ID_OFFSET + 1,
        POSITION_WORD_OFFSET,
        POSITION_WORD_OFFSET + 1,
        TIMER_OFFSET,
        TIMER_OFFSET + 1,
        TIMER_OFFSET + 2,
        TIMER_OFFSET + 3,
    ]


def test_build_experiment_assessment_marks_clean_and_contaminated_pairs() -> None:
    clean = build_experiment_assessment(
        header_changed_offsets=[],
        tail_changed_offsets=[],
        unknown_slot_changed_offsets=[],
        known_field_changes=[{"field": "epoch_name"}],
        diagnostic_changes=[],
    )
    contaminated = build_experiment_assessment(
        header_changed_offsets=[],
        tail_changed_offsets=[0x7828],
        unknown_slot_changed_offsets=[0x0D4C],
        known_field_changes=[{"field": "party_ids"}, {"field": "resources"}],
        diagnostic_changes=[],
    )

    assert clean == {
        "status": "clean_candidate",
        "change_profile": "single_value_probe",
        "semantic_fields_changed": ["epoch_name"],
        "semantic_value_units_changed": ["epoch_name"],
        "semantic_domains_changed": ["names"],
        "reasons": [],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }
    assert contaminated["status"] == "contaminated"
    assert contaminated["semantic_fields_changed"] == ["party_ids", "resources"]
    assert contaminated["semantic_value_units_changed"] == ["party", "resources"]
    assert contaminated["semantic_domains_changed"] == ["party", "resources"]
    assert contaminated["change_profile"] == "contaminated"
    assert contaminated["reasons"] == [
        "tail bytes changed",
        "unknown slot-region bytes changed",
        "multiple semantic values changed",
    ]


def test_build_experiment_assessment_collapses_party_fields_into_one_domain() -> None:
    assessment = build_experiment_assessment(
        header_changed_offsets=[],
        tail_changed_offsets=[],
        unknown_slot_changed_offsets=[],
        known_field_changes=[
            {"field": "party_active"},
            {"field": "party_ids"},
            {"field": "unknown_party_ids"},
        ],
        diagnostic_changes=[],
    )

    assert assessment == {
        "status": "clean_candidate",
        "change_profile": "single_value_probe",
        "semantic_fields_changed": ["party_active", "party_ids", "unknown_party_ids"],
        "semantic_value_units_changed": ["party"],
        "semantic_domains_changed": ["party"],
        "reasons": [],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_build_experiment_assessment_treats_map_and_position_as_one_movement_bundle() -> None:
    assessment = build_experiment_assessment(
        header_changed_offsets=[],
        tail_changed_offsets=[],
        unknown_slot_changed_offsets=[],
        known_field_changes=[
            {
                "field": "progress.world",
                "before": {"map_id": 464},
                "after": {"map_id": 496},
            },
            {
                "field": "progress.position",
                "before": {"x": 24, "y": 22},
                "after": {"x": 53, "y": 29},
            },
        ],
        diagnostic_changes=[],
    )

    assert assessment == {
        "status": "clean_candidate",
        "change_profile": "movement_bundle",
        "semantic_fields_changed": ["progress.position", "progress.world"],
        "semantic_value_units_changed": ["progress.position", "progress.world"],
        "semantic_domains_changed": ["progress"],
        "reasons": [],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_build_experiment_assessment_marks_empty_semantic_diff_as_no_op_baseline() -> None:
    assessment = build_experiment_assessment(
        header_changed_offsets=[],
        tail_changed_offsets=[],
        unknown_slot_changed_offsets=[],
        known_field_changes=[],
        diagnostic_changes=[],
    )

    assert assessment == {
        "status": "clean_candidate",
        "change_profile": "no_op_baseline",
        "semantic_fields_changed": [],
        "semantic_value_units_changed": [],
        "semantic_domains_changed": [],
        "reasons": [],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_build_experiment_assessment_keeps_diagnostic_plus_header_changes_contaminated() -> None:
    assessment = build_experiment_assessment(
        header_changed_offsets=[0],
        tail_changed_offsets=[],
        unknown_slot_changed_offsets=[],
        known_field_changes=[],
        diagnostic_changes=[{"field": "checksum_valid"}],
    )

    assert assessment == {
        "status": "contaminated",
        "change_profile": "contaminated",
        "semantic_fields_changed": [],
        "semantic_value_units_changed": [],
        "semantic_domains_changed": [],
        "reasons": ["header bytes changed", "diagnostic metadata changed"],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_build_experiment_assessment_marks_single_progress_hotspot_probe() -> None:
    assessment = build_experiment_assessment(
        header_changed_offsets=[],
        tail_changed_offsets=[],
        unknown_slot_changed_offsets=[0x10AF, 0x10B0],
        known_field_changes=[
            {
                "field": "progress.timer",
                "before": {"seconds": 10},
                "after": {"seconds": 11},
            }
        ],
        diagnostic_changes=[],
    )

    assert assessment == {
        "status": "contaminated",
        "change_profile": "progression_hotspot_probe",
        "semantic_fields_changed": ["progress.timer"],
        "semantic_value_units_changed": ["progress.timer"],
        "semantic_domains_changed": ["progress"],
        "reasons": ["unknown slot-region bytes changed"],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_build_experiment_assessment_keeps_multi_progress_plus_unknown_bytes_contaminated() -> None:
    assessment = build_experiment_assessment(
        header_changed_offsets=[],
        tail_changed_offsets=[],
        unknown_slot_changed_offsets=[0x10AF],
        known_field_changes=[
            {
                "field": "progress.timer",
                "before": {"seconds": 10},
                "after": {"seconds": 11},
            },
            {
                "field": "progress.world",
                "before": {"map_id": 464},
                "after": {"map_id": 496},
            },
        ],
        diagnostic_changes=[],
    )

    assert assessment == {
        "status": "contaminated",
        "change_profile": "contaminated",
        "semantic_fields_changed": ["progress.timer", "progress.world"],
        "semantic_value_units_changed": ["progress.timer", "progress.world"],
        "semantic_domains_changed": ["progress"],
        "reasons": [
            "unknown slot-region bytes changed",
            "multiple semantic values changed",
        ],
        "note": "heuristic experiment assessment for fixture triage, not a confirmed save semantic",
    }


def test_build_semantic_value_units_changed_expands_composite_fields() -> None:
    units = build_semantic_value_units_changed(
        [
            {
                "field": "resources",
                "before": {"gold": 10, "save_count": 1, "silver_points": 2, "cat_food": 3},
                "after": {"gold": 11, "save_count": 4, "silver_points": 2, "cat_food": 3},
            },
            {
                "field": "character_names",
                "before": {"Crono": "Crono", "Marle": "Marle"},
                "after": {"Crono": "Hero", "Marle": "Nadia"},
            },
            {
                "field": "party_ids",
                "before": [0, 1, 2],
                "after": [0, 2, 1],
            },
            {
                "field": "progress",
                "before": {
                    "timer": {"seconds": 10},
                    "world": None,
                    "position": None,
                    "story_state": None,
                },
                "after": {
                    "timer": {"seconds": 12},
                    "world": None,
                    "position": None,
                    "story_state": None,
                },
            },
        ]
    )

    assert units == [
        "character_names.Crono",
        "character_names.Marle",
        "party",
        "progress.timer",
        "resources.gold",
        "resources.save_count",
    ]


def test_summarize_ds_compare_reports_aggregates_unknown_ranges_and_statuses(
    tmp_path: Path,
) -> None:
    report_a = tmp_path / "a.compare.json"
    report_b = tmp_path / "b.compare.json"
    report_a.write_text(
        """
{
  "slot_changes": [
    {"slot_number": 1, "unknown_local_ranges": [{"start": 4271, "end": 4451}]},
    {"slot_number": 2, "unknown_local_ranges": []}
  ],
  "exploration": {
    "experiment_assessment": {
      "status": "clean_candidate",
      "semantic_value_units_changed": ["progress.world", "progress.position"],
      "semantic_domains_changed": ["progress"]
    }
  }
}
""".strip()
        + "\n",
        encoding="utf-8",
    )
    report_b.write_text(
        """
{
  "slot_changes": [
    {"slot_number": 1, "unknown_local_ranges": [{"start": 4271, "end": 4451}]},
    {"slot_number": 3, "unknown_local_ranges": [{"start": 8184, "end": 8363}]}
  ],
  "exploration": {
    "experiment_assessment": {
      "status": "contaminated",
      "semantic_value_units_changed": ["party"],
      "semantic_domains_changed": ["party"]
    }
  }
}
""".strip()
        + "\n",
        encoding="utf-8",
    )

    summary = summarize_ds_compare_reports((report_a, report_b))

    assert summary["report_count"] == 2
    assert summary["status_counts"] == {
        "clean_candidate": 1,
        "contaminated": 1,
    }
    assert summary["semantic_value_unit_counts"] == [
        {"semantic_value_unit": "party", "count": 1},
        {"semantic_value_unit": "progress.position", "count": 1},
        {"semantic_value_unit": "progress.world", "count": 1},
    ]
    assert summary["semantic_domain_counts"] == [
        {"semantic_domain": "party", "count": 1},
        {"semantic_domain": "progress", "count": 1},
    ]
    assert summary["unknown_local_range_counts"] == [
        {"slot_number": 1, "start": 4271, "end": 4451, "count": 2},
        {"slot_number": 3, "start": 8184, "end": 8363, "count": 1},
    ]
    assert summary["watch_window_hit_counts"] == []
    assert summary["status_candidate_family_hit_counts"] == []


def test_summarize_ds_compare_reports_aggregates_watch_windows_and_status_candidate_hits(
    tmp_path: Path,
) -> None:
    report_path = tmp_path / "watch.compare.json"
    report_path.write_text(
        """
{
  "slot_changes": [
    {
      "slot_number": 1,
      "unknown_local_ranges": [{"start": 4271, "end": 4451}],
      "watch_window_hits": [{"window_id": "story_hotspot_a", "count": 3}],
      "status_candidate_family_hits": [{"family_id": "status_exp_candidate", "count": 2}]
    }
  ],
  "exploration": {
    "experiment_assessment": {
      "status": "contaminated",
      "semantic_value_units_changed": ["progress.timer"],
      "semantic_domains_changed": ["progress"]
    }
  }
}
""".strip()
        + "\n",
        encoding="utf-8",
    )

    summary = summarize_ds_compare_reports((report_path,))

    assert summary["watch_window_hit_counts"] == [
        {"slot_number": 1, "window_id": "story_hotspot_a", "count": 3}
    ]
    assert summary["status_candidate_family_hit_counts"] == [
        {"slot_number": 1, "family_id": "status_exp_candidate", "count": 2}
    ]
    assert summary["reports"] == [
        {
            "path": str(report_path),
            "status": "contaminated",
            "semantic_value_units_changed": ["progress.timer"],
            "semantic_domains_changed": ["progress"],
            "unknown_local_ranges": [{"slot_number": 1, "start": 4271, "end": 4451}],
            "watch_window_hits": [
                {"slot_number": 1, "window_id": "story_hotspot_a", "count": 3}
            ],
            "status_candidate_family_hits": [
                {"slot_number": 1, "family_id": "status_exp_candidate", "count": 2}
            ],
        }
    ]


def test_summarize_ds_compare_reports_sums_multi_report_watch_windows_and_status_candidate_hits(
    tmp_path: Path,
) -> None:
    first_path = tmp_path / "first.compare.json"
    second_path = tmp_path / "second.compare.json"
    first_path.write_text(
        """
{
  "slot_changes": [
    {
      "slot_number": 1,
      "unknown_local_ranges": [{"start": 4271, "end": 4451}],
      "watch_window_hits": [{"window_id": "story_hotspot_a", "count": 8}],
      "status_candidate_family_hits": [{"family_id": "status_exp_candidate", "count": 5}]
    }
  ],
  "exploration": {
    "experiment_assessment": {
      "status": "clean_candidate",
      "semantic_value_units_changed": ["progress.world"],
      "semantic_domains_changed": ["progress"]
    }
  }
}
""".strip()
        + "\n",
        encoding="utf-8",
    )
    second_path.write_text(
        """
{
  "slot_changes": [
    {
      "slot_number": 1,
      "unknown_local_ranges": [{"start": 4271, "end": 4451}],
      "watch_window_hits": [{"window_id": "story_hotspot_a", "count": 1}],
      "status_candidate_family_hits": [{"family_id": "status_exp_candidate", "count": 2}]
    }
  ],
  "exploration": {
    "experiment_assessment": {
      "status": "contaminated",
      "semantic_value_units_changed": ["progress.timer"],
      "semantic_domains_changed": ["progress"]
    }
  }
}
""".strip()
        + "\n",
        encoding="utf-8",
    )

    summary = summarize_ds_compare_reports((first_path, second_path))

    assert summary["watch_window_hit_counts"] == [
        {"slot_number": 1, "window_id": "story_hotspot_a", "count": 9}
    ]
    assert summary["status_candidate_family_hit_counts"] == [
        {"slot_number": 1, "family_id": "status_exp_candidate", "count": 7}
    ]


def test_build_watch_window_hits_and_status_candidate_family_hits() -> None:
    local_offsets = [0x10AF, 0x10B0, 0x045C + 0x16, 0x045C + 0x17, 0x045C + 0x1C]

    watch_hits = build_watch_window_hits(local_offsets)
    family_hits = build_status_candidate_family_hits(local_offsets)

    assert watch_hits == [
        {
            "window_id": "story_hotspot_a",
            "start": 0x10AF,
            "end": 0x1163,
            "changed_offsets": [0x10AF, 0x10B0],
            "changed_ranges": [{"start": 0x10AF, "end": 0x10B0}],
            "count": 2,
        }
    ]
    assert family_hits == [
        {
            "family_id": "status_exp_candidate",
            "changed_offsets": [0x045C + 0x1C],
            "changed_ranges": [{"start": 0x045C + 0x1C, "end": 0x045C + 0x1C}],
            "count": 1,
        },
        {
            "family_id": "status_unknown_pair_primary",
            "changed_offsets": [0x045C + 0x16, 0x045C + 0x17],
            "changed_ranges": [{"start": 0x045C + 0x16, "end": 0x045C + 0x17}],
            "count": 2,
        },
    ]


def test_load_ds_compare_report_rejects_invalid_payload(tmp_path: Path) -> None:
    path = tmp_path / "bad.compare.json"
    path.write_text("{\"slot_changes\": []}\n", encoding="utf-8")

    with pytest.raises(SaveconvError, match="does not look like a compare-ds-raw report"):
        load_ds_compare_report(path)


def test_load_ds_compare_report_rejects_non_object_and_bad_exploration(tmp_path: Path) -> None:
    list_path = tmp_path / "list.compare.json"
    list_path.write_text("[]\n", encoding="utf-8")
    with pytest.raises(SaveconvError, match="top-level JSON object"):
        load_ds_compare_report(list_path)

    bad_path = tmp_path / "bad.compare.json"
    bad_path.write_text(
        "{\"slot_changes\": [], \"exploration\": []}\n",
        encoding="utf-8",
    )
    with pytest.raises(SaveconvError, match="does not look like a compare-ds-raw report"):
        load_ds_compare_report(bad_path)


def test_load_ds_compare_report_rejects_missing_assessment_and_bad_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    missing_assessment = tmp_path / "missing-assessment.compare.json"
    missing_assessment.write_text(
        "{\"slot_changes\": [], \"exploration\": {}}\n",
        encoding="utf-8",
    )
    with pytest.raises(
        SaveconvError,
        match=r"does not contain exploration\.experiment_assessment",
    ):
        load_ds_compare_report(missing_assessment)

    invalid_json = tmp_path / "invalid.compare.json"
    invalid_json.write_text("{\n", encoding="utf-8")
    with pytest.raises(SaveconvError, match="is not valid JSON"):
        load_ds_compare_report(invalid_json)

    def broken_read_text(self: Path, *, encoding: str) -> str:
        del self, encoding
        raise OSError("blocked")

    monkeypatch.setattr(Path, "read_text", broken_read_text)
    with pytest.raises(SaveconvError, match="could not be read"):
        load_ds_compare_report(tmp_path / "missing.compare.json")


def test_summarize_ds_compare_reports_rejects_empty_input() -> None:
    with pytest.raises(SaveconvError, match="at least one compare report path is required"):
        summarize_ds_compare_reports(())


def test_compare_report_validation_helpers_reject_bad_assessment_shapes(tmp_path: Path) -> None:
    path = tmp_path / "bad.compare.json"

    with pytest.raises(SaveconvError, match="valid experiment assessment"):
        _require_string_list("bad", path=path, context="experiment assessment")
    with pytest.raises(SaveconvError, match="valid experiment assessment"):
        _require_string_list(["ok", 7], path=path, context="experiment assessment")
    with pytest.raises(SaveconvError, match="does not look like a compare-ds-raw report"):
        _extract_compare_report_assessment({}, path=path)
    with pytest.raises(SaveconvError, match="valid experiment assessment"):
        _extract_compare_report_assessment(
            {
                "exploration": {
                    "experiment_assessment": {
                        "status": 7,
                        "semantic_value_units_changed": [],
                        "semantic_domains_changed": [],
                    }
                }
            },
            path=path,
        )


def test_compare_report_slot_change_helpers_reject_bad_top_level_shapes(tmp_path: Path) -> None:
    path = tmp_path / "bad.compare.json"

    with pytest.raises(SaveconvError, match="does not look like a compare-ds-raw report"):
        _collect_compare_slot_change_summaries(
            {"slot_changes": "bad"},
            path=path,
            unknown_local_range_counts=Counter(),
            watch_window_counts=Counter(),
            status_candidate_family_counts=Counter(),
        )
    with pytest.raises(SaveconvError, match="does not look like a compare-ds-raw report"):
        _collect_compare_slot_change_summaries(
            {"slot_changes": ["bad"]},
            path=path,
            unknown_local_range_counts=Counter(),
            watch_window_counts=Counter(),
            status_candidate_family_counts=Counter(),
        )
    with pytest.raises(SaveconvError, match="does not look like a compare-ds-raw report"):
        _require_slot_number({"slot_number": "bad"}, path=path)


def test_compare_report_slot_change_helpers_reject_bad_nested_shapes(tmp_path: Path) -> None:
    path = tmp_path / "bad.compare.json"
    unknown_local_range_counts: Counter[tuple[int, int, int]] = Counter()
    watch_window_counts: Counter[tuple[int, str]] = Counter()
    status_candidate_family_counts: Counter[tuple[int, str]] = Counter()

    with pytest.raises(SaveconvError, match="does not look like a compare-ds-raw report"):
        _append_unknown_range_summaries(
            {"unknown_local_ranges": "bad"},
            slot_number=1,
            path=path,
            unknown_local_range_counts=unknown_local_range_counts,
            slot_range_summaries=[],
        )
    with pytest.raises(SaveconvError, match="does not look like a compare-ds-raw report"):
        _append_unknown_range_summaries(
            {"unknown_local_ranges": ["bad"]},
            slot_number=1,
            path=path,
            unknown_local_range_counts=unknown_local_range_counts,
            slot_range_summaries=[],
        )
    with pytest.raises(SaveconvError, match="does not look like a compare-ds-raw report"):
        _append_unknown_range_summaries(
            {"unknown_local_ranges": [{"start": "bad", "end": 1}]},
            slot_number=1,
            path=path,
            unknown_local_range_counts=unknown_local_range_counts,
            slot_range_summaries=[],
        )
    with pytest.raises(SaveconvError, match="does not look like a compare-ds-raw report"):
        _append_watch_window_summaries(
            {"watch_window_hits": "bad"},
            slot_number=1,
            path=path,
            watch_window_counts=watch_window_counts,
            watch_window_summaries=[],
        )
    with pytest.raises(SaveconvError, match="does not look like a compare-ds-raw report"):
        _append_watch_window_summaries(
            {"watch_window_hits": ["bad"]},
            slot_number=1,
            path=path,
            watch_window_counts=watch_window_counts,
            watch_window_summaries=[],
        )
    with pytest.raises(SaveconvError, match="does not look like a compare-ds-raw report"):
        _append_watch_window_summaries(
            {"watch_window_hits": [{"window_id": 7, "count": "bad"}]},
            slot_number=1,
            path=path,
            watch_window_counts=watch_window_counts,
            watch_window_summaries=[],
        )
    with pytest.raises(SaveconvError, match="does not look like a compare-ds-raw report"):
        _append_status_candidate_summaries(
            {"status_candidate_family_hits": "bad"},
            slot_number=1,
            path=path,
            status_candidate_family_counts=status_candidate_family_counts,
            status_candidate_summaries=[],
        )
    with pytest.raises(SaveconvError, match="does not look like a compare-ds-raw report"):
        _append_status_candidate_summaries(
            {"status_candidate_family_hits": ["bad"]},
            slot_number=1,
            path=path,
            status_candidate_family_counts=status_candidate_family_counts,
            status_candidate_summaries=[],
        )
    with pytest.raises(SaveconvError, match="does not look like a compare-ds-raw report"):
        _append_status_candidate_summaries(
            {"status_candidate_family_hits": [{"family_id": 7, "count": "bad"}]},
            slot_number=1,
            path=path,
            status_candidate_family_counts=status_candidate_family_counts,
            status_candidate_summaries=[],
        )


def test_summarize_ds_inspection_reports_handles_mixed_snapshot_generations(
    tmp_path: Path,
) -> None:
    newer = tmp_path / "new.inspect.json"
    older = tmp_path / "old.inspect.json"
    newer.write_text(
        """
{
  "slots": [
    {
      "checksum_valid": true,
      "warnings": [],
      "characters": {"Crono": {"level": 10}},
      "progress": {
        "timer": {"seconds": 100},
        "world": {"map_id": 464},
        "position": {"x": 24, "y": 22}
      },
      "confidence": {
        "canonical.progress.timer": "confirmed",
        "canonical.characters.exp": "provisional"
      },
      "exploration": {
        "slot_state": "valid",
        "progress_candidates": {
          "map_id_candidate": 464,
          "position_candidate": {"x": 24, "y": 22},
          "era_indicator_candidate": 2
        }
      }
    },
    {
      "checksum_valid": true,
      "warnings": ["odd candidate shape"],
      "confidence": {
        "canonical.progress.timer": "unknown"
      },
      "exploration": {
        "slot_state": "placeholder_like",
        "progress_candidates": {
          "map_id_candidate": "bad",
          "position_candidate": {"x": "bad", "y": 29},
          "era_indicator_candidate": null
        }
      }
    },
    {
      "checksum_valid": false,
      "warnings": [],
      "confidence": {
        "canonical.progress.timer": "unknown"
      },
      "exploration": {
        "slot_state": "unknown",
        "progress_candidates": {
          "position_candidate": null
        }
      }
    }
  ]
}
""".strip()
        + "\n",
        encoding="utf-8",
    )
    older.write_text(
        """
{
  "slots": [
    {
      "checksum_valid": false,
      "warnings": ["checksum mismatch"],
      "confidence": {
        "canonical.progress.timer": "unknown",
        "canonical.characters.exp": "provisional"
      },
      "exploration": {
        "slot_state": "invalid_checksum",
        "progress_candidates": {
          "map_id_candidate": 496,
          "position_candidate": {"x": 53, "y": 29},
          "era_indicator_candidate": 5
        }
      }
    }
  ]
}
""".strip()
        + "\n",
        encoding="utf-8",
    )

    summary = summarize_ds_inspection_reports((newer, older))

    assert summary["report_count"] == 2
    assert summary["total_slot_count"] == 4
    assert summary["slot_state_counts"] == {
        "invalid_checksum": 1,
        "placeholder_like": 1,
        "unknown": 1,
        "valid": 1,
    }
    assert summary["checksum_valid_counts"] == {"False": 2, "True": 2}
    assert summary["canonical_presence_counts"] == {
        "canonical.characters": 1,
        "canonical.progress.position": 1,
        "canonical.progress.timer": 1,
        "canonical.progress.world": 1,
    }
    assert summary["map_id_candidate_counts"] == [
        {"map_id_candidate": 464, "count": 1},
        {"map_id_candidate": 496, "count": 1},
    ]
    assert summary["position_candidate_counts"] == [
        {"x": 24, "y": 22, "count": 1},
        {"x": 53, "y": 29, "count": 1},
    ]
    assert summary["era_indicator_candidate_counts"] == [
        {"era_indicator_candidate": 2, "count": 1},
        {"era_indicator_candidate": 5, "count": 1},
    ]
    confidence_counts = cast(dict[str, dict[str, int]], summary["confidence_counts"])
    assert confidence_counts["canonical.characters.exp"] == {
        "provisional": 2
    }
    assert summary["warning_counts"] == [
        {"warning": "checksum mismatch", "count": 1},
        {"warning": "odd candidate shape", "count": 1},
    ]


def test_summarize_ds_inspection_reports_rejects_invalid_payloads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bad = tmp_path / "bad.inspect.json"
    bad.write_text("{\"oops\": true}\n", encoding="utf-8")
    with pytest.raises(SaveconvError, match="does not look like a DS inspection report"):
        summarize_ds_inspection_reports((bad,))

    wrong_slots = tmp_path / "wrong-slots.inspect.json"
    wrong_slots.write_text("{\"slots\": [1]}\n", encoding="utf-8")
    with pytest.raises(SaveconvError, match="does not look like a DS inspection report"):
        summarize_ds_inspection_reports((wrong_slots,))

    missing_keys = tmp_path / "missing-keys.inspect.json"
    missing_keys.write_text("{\"slots\": [{}]}\n", encoding="utf-8")
    with pytest.raises(SaveconvError, match="does not look like a DS inspection report"):
        summarize_ds_inspection_reports((missing_keys,))

    invalid_json = tmp_path / "invalid.inspect.json"
    invalid_json.write_text("{\n", encoding="utf-8")
    with pytest.raises(SaveconvError, match="is not valid JSON"):
        summarize_ds_inspection_reports((invalid_json,))

    top_level_list = tmp_path / "list.inspect.json"
    top_level_list.write_text("[]\n", encoding="utf-8")
    with pytest.raises(SaveconvError, match="must contain a top-level JSON object"):
        summarize_ds_inspection_reports((top_level_list,))

    def broken_read_text(self: Path, *, encoding: str) -> str:
        del self, encoding
        raise OSError("blocked")

    monkeypatch.setattr(Path, "read_text", broken_read_text)
    with pytest.raises(SaveconvError, match="could not be read"):
        summarize_ds_inspection_reports((tmp_path / "missing.inspect.json",))


def test_summarize_ds_inspection_reports_rejects_empty_input() -> None:
    with pytest.raises(SaveconvError, match="at least one inspection report path is required"):
        summarize_ds_inspection_reports(())


def test_build_semantic_value_units_changed_falls_back_without_value_payloads() -> None:
    units = build_semantic_value_units_changed(
        [
            {"field": "resources"},
            {"field": "party_ids"},
            {"field": "epoch_name"},
        ]
    )

    assert units == ["epoch_name", "party", "resources"]


def test_build_diagnostic_changes_preserves_field_order_across_levels() -> None:
    before_report: dict[str, Any] = {
        "slots": [
            {
                "checksum_valid": True,
                "warnings": [],
                "confidence": {
                    "canonical.names": "confirmed",
                    "canonical.party.active": "provisional",
                },
                "exploration": {
                    "slot_state": "valid",
                    "slot_state_note": "before",
                },
            }
        ]
    }
    after_report: dict[str, Any] = {
        "slots": [
            {
                "checksum_valid": False,
                "warnings": ["checksum mismatch"],
                "confidence": {
                    "canonical.names": "provisional",
                    "canonical.party.active": "unknown",
                },
                "exploration": {
                    "slot_state": "invalid_checksum",
                    "slot_state_note": "after",
                },
            }
        ]
    }

    changes = build_diagnostic_changes(before_report, after_report)

    assert [change["field"] for change in changes] == [
        "checksum_valid",
        "warnings",
        "confidence",
        "exploration.slot_state",
        "exploration.slot_state_note",
    ]


def test_build_known_field_changes_skips_progress_when_slot_is_invalid() -> None:
    before_report: dict[str, Any] = {
        "slots": [
            {
                "checksum_valid": True,
                "resources": {"gold": 1, "save_count": 1, "silver_points": 0, "cat_food": 0},
                "party_active": ["Crono"],
                "party_ids": [0, 128, 128],
                "unknown_party_ids": [],
                "epoch_name": "Epoch",
                "character_names": {"Crono": "Crono"},
                "progress": {
                    "timer": {"seconds": 10},
                    "world": {"map_id": 464},
                    "position": {"x": 24, "y": 22},
                    "story_state": None,
                },
            }
        ]
    }
    after_report: dict[str, Any] = {
        "slots": [
            {
                "checksum_valid": False,
                "resources": {"gold": 1, "save_count": 1, "silver_points": 0, "cat_food": 0},
                "party_active": ["Crono"],
                "party_ids": [0, 128, 128],
                "unknown_party_ids": [],
                "epoch_name": "Epoch",
                "character_names": {"Crono": "Crono"},
                "progress": {
                    "timer": {"seconds": 10},
                    "world": None,
                    "position": None,
                    "story_state": None,
                },
            }
        ]
    }

    assert build_known_field_changes(before_report, after_report) == []
