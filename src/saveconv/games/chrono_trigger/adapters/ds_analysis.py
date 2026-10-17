"""Read-only inspection and diff helpers for raw Chrono Trigger DS saves."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final, cast

from saveconv.core.errors import SaveconvError
from saveconv.games.chrono_trigger.adapters.ds import (
    CAT_FOOD_OFFSET,
    CHECKSUM_OFFSET,
    CHECKSUM_SIZE,
    EPOCH_NAME_OFFSET,
    MAP_ID_OFFSET,
    MONEY_OFFSET,
    NAME_OFFSET,
    NAME_STRIDE,
    NAME_TEXT_LENGTH,
    PARTY_OFFSET,
    PARTY_SIZE,
    POSITION_WORD_OFFSET,
    SAVE_COUNT_OFFSET,
    SILVER_POINTS_OFFSET,
    SLOT_BASE,
    SLOT_COUNT,
    SLOT_SIZE,
    STATUS_BLOCK_OFFSET,
    STATUS_BLOCK_SIZE,
    TIMER_MIRROR_OFFSET,
    TIMER_OFFSET,
    DsSaveAdapter,
)
from saveconv.games.chrono_trigger.slot_summary import inventory_summary, story_summary

CHECKSUM_LOCAL_OFFSETS: Final[frozenset[int]] = frozenset(
    range(CHECKSUM_OFFSET, CHECKSUM_OFFSET + CHECKSUM_SIZE)
)
KNOWN_FIELD_LOCAL_OFFSETS: Final[frozenset[int]] = frozenset(
    {
        SILVER_POINTS_OFFSET,
        CAT_FOOD_OFFSET,
        *range(EPOCH_NAME_OFFSET, EPOCH_NAME_OFFSET + NAME_TEXT_LENGTH),
        *range(PARTY_OFFSET, PARTY_OFFSET + PARTY_SIZE),
        *range(MONEY_OFFSET, MONEY_OFFSET + 4),
        *range(SAVE_COUNT_OFFSET, SAVE_COUNT_OFFSET + 4),
        *range(TIMER_OFFSET, TIMER_OFFSET + 4),
        *range(TIMER_MIRROR_OFFSET, TIMER_MIRROR_OFFSET + 4),
        *range(MAP_ID_OFFSET, MAP_ID_OFFSET + 2),
        *range(POSITION_WORD_OFFSET, POSITION_WORD_OFFSET + 2),
        *(
            offset
            for index in range(7)
            for offset in range(
                NAME_OFFSET + index * NAME_STRIDE,
                NAME_OFFSET + index * NAME_STRIDE + NAME_TEXT_LENGTH,
            )
        ),
    }
)
CONDITIONALLY_KNOWN_PROGRESS_LOCAL_OFFSETS: Final[frozenset[int]] = frozenset(
    {
        *range(TIMER_OFFSET, TIMER_OFFSET + 4),
        *range(TIMER_MIRROR_OFFSET, TIMER_MIRROR_OFFSET + 4),
        *range(MAP_ID_OFFSET, MAP_ID_OFFSET + 2),
        *range(POSITION_WORD_OFFSET, POSITION_WORD_OFFSET + 2),
    }
)
SLOT_STATE_NOTE: Final[str] = (
    "heuristic classification based on checksum status, placeholder patterns, and warnings"
)
EXPERIMENT_ASSESSMENT_NOTE: Final[str] = (
    "heuristic experiment assessment for fixture triage, not a confirmed save semantic"
)
SEMANTIC_FIELD_TO_DOMAIN: Final[dict[str, str]] = {
    "resources": "resources",
    "party_active": "party",
    "party_ids": "party",
    "unknown_party_ids": "party",
    "epoch_name": "names",
    "character_names": "names",
    "progress": "progress",
    "progress.timer": "progress",
    "progress.world": "progress",
    "progress.position": "progress",
    "progress.story_state": "progress",
}
CT012_WATCH_WINDOWS: Final[tuple[tuple[str, int, int], ...]] = (
    ("legacy_progress_lead", 0x0D00, 0x0FFF),
    ("story_hotspot_a", 0x10AF, 0x1163),
    ("story_hotspot_b", 0x13FB, 0x15E2),
    ("story_hotspot_c", 0x1818, 0x18AB),
    ("era_tail_cluster", 0x204A, 0x2138),
)
CT011_CANDIDATE_FAMILY_OFFSETS: Final[dict[str, frozenset[int]]] = {
    "status_exp_candidate": frozenset(
        block_base + offset
        for block_base in range(
            STATUS_BLOCK_OFFSET,
            STATUS_BLOCK_OFFSET + STATUS_BLOCK_SIZE * 7,
            STATUS_BLOCK_SIZE,
        )
        for offset in range(0x1C, 0x20)
    ),
    "status_unknown_pair_primary": frozenset(
        block_base + offset
        for block_base in range(
            STATUS_BLOCK_OFFSET,
            STATUS_BLOCK_OFFSET + STATUS_BLOCK_SIZE * 7,
            STATUS_BLOCK_SIZE,
        )
        for offset in (0x16, 0x17)
    ),
    "status_unknown_pair_secondary": frozenset(
        block_base + offset
        for block_base in range(
            STATUS_BLOCK_OFFSET,
            STATUS_BLOCK_OFFSET + STATUS_BLOCK_SIZE * 7,
            STATUS_BLOCK_SIZE,
        )
        for offset in (0x48, 0x49)
    ),
}


def _as_object_mapping(value: object) -> dict[str, object] | None:
    """Return a JSON-like object mapping when the runtime shape matches."""

    if not isinstance(value, dict):
        return None
    return cast(dict[str, object], value)


def fallback_semantic_value_unit(field: str) -> str:
    """Return the fallback semantic unit name when detailed values are unavailable."""

    if field in {"party_active", "party_ids", "unknown_party_ids"}:
        return "party"
    return field


def is_progress_movement_bundle(semantic_value_units: list[str]) -> bool:
    """Return whether changed progress units match one movement-like bundle."""

    return bool(semantic_value_units) and set(semantic_value_units).issubset(
        {"progress.world", "progress.position"}
    )


def expand_composite_semantic_value_units(
    field: str, before: object, after: object
) -> list[str] | None:
    """Return detailed semantic units for composite fields when possible."""

    if field == "resources":
        before_resources = cast(dict[str, object], before)
        after_resources = cast(dict[str, object], after)
        return [
            f"resources.{key}"
            for key in sorted(before_resources)
            if before_resources[key] != after_resources[key]
        ]
    if field == "character_names":
        before_names = cast(dict[str, object], before)
        after_names = cast(dict[str, object], after)
        return [
            f"character_names.{key}"
            for key in sorted(before_names)
            if before_names[key] != after_names[key]
        ]
    if field == "progress":
        before_progress = cast(dict[str, object], before)
        after_progress = cast(dict[str, object], after)
        return [
            f"progress.{key}"
            for key in sorted(before_progress)
            if before_progress[key] != after_progress[key]
        ]
    return None


def build_semantic_value_units_changed(
    known_field_changes: list[dict[str, object]],
) -> list[str]:
    """Return a flattened list of changed semantic value units for triage."""

    units: set[str] = set()
    for change in known_field_changes:
        field = cast(str, change["field"])
        before = change.get("before")
        after = change.get("after")
        if before is None or after is None:
            units.add(fallback_semantic_value_unit(field))
            continue
        expanded_units = expand_composite_semantic_value_units(field, before, after)
        if expanded_units is not None:
            units.update(expanded_units)
            continue
        units.add(fallback_semantic_value_unit(field))
    return sorted(units)


def build_offset_ranges(offsets: list[int]) -> list[dict[str, int]]:
    """Collapse sorted integer offsets into inclusive contiguous ranges."""

    if not offsets:
        return []
    unique_offsets = sorted(set(offsets))
    ranges: list[dict[str, int]] = []
    start = unique_offsets[0]
    end = start
    for offset in unique_offsets[1:]:
        if offset == end + 1:
            end = offset
            continue
        ranges.append({"start": start, "end": end})
        start = offset
        end = offset
    ranges.append({"start": start, "end": end})
    return ranges


def build_watch_window_hits(local_offsets: list[int]) -> list[dict[str, object]]:
    """Return CT-012 watch-window hits for one slot-local offset list."""

    hits: list[dict[str, object]] = []
    for window_id, start, end in CT012_WATCH_WINDOWS:
        changed_offsets = [offset for offset in local_offsets if start <= offset <= end]
        if not changed_offsets:
            continue
        hits.append(
            {
                "window_id": window_id,
                "start": start,
                "end": end,
                "changed_offsets": changed_offsets,
                "changed_ranges": build_offset_ranges(changed_offsets),
                "count": len(changed_offsets),
            }
        )
    return hits


def build_status_candidate_family_hits(local_offsets: list[int]) -> list[dict[str, object]]:
    """Return CT-011 candidate-family hits for one slot-local offset list."""

    hits: list[dict[str, object]] = []
    local_offset_set = set(local_offsets)
    for family_id, family_offsets in CT011_CANDIDATE_FAMILY_OFFSETS.items():
        changed_offsets = sorted(local_offset_set & family_offsets)
        if not changed_offsets:
            continue
        hits.append(
            {
                "family_id": family_id,
                "changed_offsets": changed_offsets,
                "changed_ranges": build_offset_ranges(changed_offsets),
                "count": len(changed_offsets),
            }
        )
    return hits


def _enrich_unknown_offset_view(slot_change: dict[str, object]) -> dict[str, object]:
    """Attach CT-011/CT-012 focus summaries to one slot-change payload."""

    unknown_local_offsets = cast(list[int], slot_change["unknown_local_offsets"])
    return {
        **slot_change,
        "watch_window_hits": build_watch_window_hits(unknown_local_offsets),
        "status_candidate_family_hits": build_status_candidate_family_hits(unknown_local_offsets),
    }


def classify_ds_slot_state(slot_summary: dict[str, object]) -> str:
    """Classify one inspected DS slot conservatively.

    This is a heuristic triage label derived from checksum status, known
    placeholder patterns, and parser warnings. It is not a confirmed DS
    semantic field.
    """

    if is_placeholder_like_slot(slot_summary):
        return "placeholder_like"
    if slot_summary["checksum_valid"] is True and slot_summary["warnings"] == []:
        return "valid"
    if slot_summary["checksum_valid"] is False:
        return "invalid_checksum"
    return "unknown"


def is_placeholder_like_slot(slot_summary: dict[str, object]) -> bool:
    """Detect slot content that looks like erased filler rather than a live save."""

    resources = cast(dict[str, Any], slot_summary["resources"])
    character_names = cast(dict[str, str], slot_summary["character_names"])
    epoch_name = cast(str, slot_summary["epoch_name"])
    party_ids = cast(list[int], slot_summary["party_ids"])
    unknown_party_ids = cast(list[int], slot_summary["unknown_party_ids"])
    texts = [epoch_name, *character_names.values()]
    return (
        slot_summary["checksum_valid"] is False
        and resources
        == {
            "gold": 0xFFFFFFFF,
            "save_count": 0xFFFFFFFF,
            "silver_points": 0xFF,
            "cat_food": 0xFF,
        }
        and party_ids == [0xFF, 0xFF, 0xFF]
        and unknown_party_ids == [0xFF, 0xFF, 0xFF]
        and all(text_is_all_replacements(text) for text in texts)
    )


def text_is_all_replacements(text: str) -> bool:
    """Return whether ``text`` contains only replacement characters."""

    return text != "" and all(character == "\ufffd" for character in text)


def default_snapshot_path(path: Path) -> Path:
    """Return the default sibling JSON snapshot path for one raw DS save."""

    return path.with_suffix(".inspect.json")


def build_ds_raw_inspection_report(path: Path) -> dict[str, object]:
    """Return a JSON-serializable summary for one raw DS save file."""

    raw_bytes = path.read_bytes()
    adapter = DsSaveAdapter()
    save_file = adapter.parse(raw_bytes)
    slots: list[dict[str, object]] = []
    for slot_index in range(len(save_file.slots)):
        ir = adapter.extract_ir(save_file, slot_index).to_dict()
        meta = cast(dict[str, Any], ir["meta"])
        canonical = cast(dict[str, Any], ir["canonical"])
        names = cast(dict[str, Any], canonical["names"])
        resources = cast(dict[str, Any], canonical["resources"])
        party = cast(dict[str, Any], canonical["party"])
        characters = cast(dict[str, Any], canonical["characters"])
        progress = cast(dict[str, Any], canonical["progress"])
        native = cast(dict[str, Any], ir["native"])
        native_source = cast(dict[str, Any], native["source"])
        format_specific = cast(dict[str, Any], native_source["format_specific"])
        confidence = cast(dict[str, Any], ir["confidence"])
        slot_summary: dict[str, object] = {
            "slot_index": slot_index,
            "slot_number": slot_index + 1,
            "offset": save_file.slots[slot_index].offset,
            "checksum_valid": meta["checksum_valid"],
            "warnings": meta["warnings"],
            "resources": resources,
            "party_active": party["active"],
            "party_ids": format_specific["party_ids"],
            "unknown_party_ids": format_specific["unknown_party_ids"],
            "epoch_name": names["epoch"],
            "character_names": names["characters"],
            "characters": characters,
            "progress": progress,
            "confidence": {
                "canonical.names": confidence["canonical.names"],
                "canonical.party.active": confidence["canonical.party.active"],
                "canonical.characters.level": confidence["canonical.characters.level"],
                "canonical.characters.current_hp": confidence["canonical.characters.current_hp"],
                "canonical.characters.max_hp": confidence["canonical.characters.max_hp"],
                "canonical.characters.base_max_hp": confidence["canonical.characters.base_max_hp"],
                "canonical.characters.current_mp": confidence["canonical.characters.current_mp"],
                "canonical.characters.max_mp": confidence["canonical.characters.max_mp"],
                "canonical.characters.exp": confidence["canonical.characters.exp"],
                "canonical.characters.next_level_exp": confidence[
                    "canonical.characters.next_level_exp"
                ],
                "canonical.characters.stats": confidence["canonical.characters.stats"],
                "canonical.characters.equipment": confidence["canonical.characters.equipment"],
                "canonical.progress.timer": confidence["canonical.progress.timer"],
                "canonical.progress.world": confidence["canonical.progress.world"],
                "canonical.progress.position": confidence["canonical.progress.position"],
                "canonical.progress.story_state": confidence["canonical.progress.story_state"],
            },
        }
        slot_state = classify_ds_slot_state(slot_summary)
        data = save_file.slots[slot_index].data
        live = slot_state == "valid"
        slot_summary["story"] = story_summary(data, "ds-raw") if live else None
        slot_summary["inventory"] = inventory_summary(data, "ds-raw") if live else None
        slot_summary["exploration"] = {
            "slot_state": slot_state,
            "slot_state_note": SLOT_STATE_NOTE,
            "character_status_blocks": format_specific["character_status_blocks"],
            "character_status_blocks_note": (
                "confirmed DS status fields, including EXP and next-level EXP, "
                "are promoted into canonical.characters"
            ),
            "progress_candidates": format_specific["progress_candidates"],
            "progress_candidates_note": (
                "canonical.progress.timer is confirmed, and world.map_id/position are corroborated "
                "on checksum-valid slots; this exploration block retains the raw candidate report "
                "for timer mirror, map, position, and era until CT-012 closes"
            ),
        }
        slots.append(slot_summary)
    return {
        "path": str(path),
        "file_size": len(raw_bytes),
        "sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "header_marker": save_file.header_marker,
        "checksum_expected": list(save_file.checksum_status.expected),
        "checksum_actual": list(save_file.checksum_status.actual),
        "slots": slots,
    }


def write_ds_raw_inspection_snapshot(input_path: Path, *, output_path: Path | None = None) -> Path:
    """Write an inspection report next to a raw DS save and return the output path."""

    destination = output_path if output_path is not None else default_snapshot_path(input_path)
    report = build_ds_raw_inspection_report(input_path)
    destination.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return destination


def build_ds_raw_diff_report(before_path: Path, after_path: Path) -> dict[str, object]:
    """Return a JSON-serializable diff summary for two raw DS save files."""

    before_report = build_ds_raw_inspection_report(before_path)
    after_report = build_ds_raw_inspection_report(after_path)
    before_bytes = before_path.read_bytes()
    after_bytes = after_path.read_bytes()
    shared_size = min(len(before_bytes), len(after_bytes))
    changed_absolute_offsets = [
        offset for offset in range(shared_size) if before_bytes[offset] != after_bytes[offset]
    ]
    changed_absolute_offsets.extend(range(shared_size, len(before_bytes)))
    changed_absolute_offsets.extend(range(shared_size, len(after_bytes)))
    header_changed_offsets = [offset for offset in changed_absolute_offsets if offset < SLOT_BASE]
    slot_region_end = SLOT_BASE + SLOT_COUNT * SLOT_SIZE
    tail_changed_offsets = [
        offset for offset in changed_absolute_offsets if offset >= slot_region_end
    ]
    slot_changes = build_slot_change_report(changed_absolute_offsets)
    slot_changes = reclassify_conditional_progress_offsets(
        slot_changes=slot_changes,
        before_slots=cast(list[dict[str, object]], before_report["slots"]),
        after_slots=cast(list[dict[str, object]], after_report["slots"]),
    )
    checksum_changed_offsets = [
        offset
        for slot_change in slot_changes
        for offset in cast(list[int], slot_change["checksum_absolute_offsets"])
    ]
    known_field_changed_offsets = [
        offset
        for slot_change in slot_changes
        for offset in cast(list[int], slot_change["known_field_absolute_offsets"])
    ]
    unknown_slot_changed_offsets = [
        offset
        for slot_change in slot_changes
        for offset in cast(list[int], slot_change["unknown_absolute_offsets"])
    ]
    known_field_changes = build_known_field_changes(before_report, after_report)
    diagnostic_changes = build_diagnostic_changes(before_report, after_report)
    experiment_assessment = build_experiment_assessment(
        header_changed_offsets=header_changed_offsets,
        tail_changed_offsets=tail_changed_offsets,
        unknown_slot_changed_offsets=unknown_slot_changed_offsets,
        known_field_changes=known_field_changes,
        diagnostic_changes=diagnostic_changes,
    )
    return {
        "before": {
            "path": before_report["path"],
            "file_size": before_report["file_size"],
            "sha256": before_report["sha256"],
        },
        "after": {
            "path": after_report["path"],
            "file_size": after_report["file_size"],
            "sha256": after_report["sha256"],
        },
        "changed_absolute_offsets": changed_absolute_offsets,
        "changed_absolute_ranges": build_offset_ranges(changed_absolute_offsets),
        "changed_counts": {
            "total": len(changed_absolute_offsets),
            "header": len(header_changed_offsets),
            "checksum": len(checksum_changed_offsets),
            "known_field": len(known_field_changed_offsets),
            "unknown_slot": len(unknown_slot_changed_offsets),
            "tail": len(tail_changed_offsets),
        },
        "header_changed_offsets": header_changed_offsets,
        "header_changed_ranges": build_offset_ranges(header_changed_offsets),
        "checksum_changed_offsets": checksum_changed_offsets,
        "checksum_changed_ranges": build_offset_ranges(checksum_changed_offsets),
        "known_field_changed_offsets": known_field_changed_offsets,
        "known_field_changed_ranges": build_offset_ranges(known_field_changed_offsets),
        "unknown_slot_changed_offsets": unknown_slot_changed_offsets,
        "unknown_slot_changed_ranges": build_offset_ranges(unknown_slot_changed_offsets),
        "tail_changed_offsets": tail_changed_offsets,
        "tail_changed_ranges": build_offset_ranges(tail_changed_offsets),
        "slot_changes": slot_changes,
        "known_field_changes": known_field_changes,
        "diagnostic_changes": diagnostic_changes,
        "exploration": {
            "experiment_assessment": experiment_assessment,
        },
    }


def _load_ds_compare_report(path: Path) -> dict[str, object]:
    """Load one saved ``compare-ds-raw`` JSON report from disk."""

    try:
        payload_obj = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise SaveconvError(f"{path} could not be read: {exc.strerror or exc}") from exc
    except json.JSONDecodeError as exc:
        raise SaveconvError(f"{path} is not valid JSON: {exc.msg}") from exc
    payload = _as_object_mapping(payload_obj)
    if payload is None:
        raise SaveconvError(f"{path} must contain a top-level JSON object")
    if "slot_changes" not in payload or "exploration" not in payload:
        raise SaveconvError(f"{path} does not look like a compare-ds-raw report")
    slot_changes = payload["slot_changes"]
    exploration = _as_object_mapping(payload["exploration"])
    if not isinstance(slot_changes, list) or exploration is None:
        raise SaveconvError(f"{path} does not look like a compare-ds-raw report")
    experiment_assessment = _as_object_mapping(exploration.get("experiment_assessment"))
    if experiment_assessment is None:
        raise SaveconvError(f"{path} does not contain exploration.experiment_assessment")
    return payload


def load_ds_compare_report(path: Path) -> dict[str, object]:
    """Public wrapper for loading saved ``compare-ds-raw`` reports in tests/tools."""

    return _load_ds_compare_report(path)


def _require_string_list(value: object, *, path: Path, context: str) -> list[str]:
    """Validate a JSON array of strings from a saved report."""

    if not isinstance(value, list):
        raise SaveconvError(f"{path} does not contain a valid {context}")
    items = cast(list[object], value)
    if not all(isinstance(item, str) for item in items):
        raise SaveconvError(f"{path} does not contain a valid {context}")
    return cast(list[str], items)


def _extract_compare_report_assessment(
    report: dict[str, object], *, path: Path
) -> tuple[str, list[str], list[str]]:
    """Return the validated experiment assessment fields from one compare report."""

    exploration = _as_object_mapping(report.get("exploration"))
    experiment_assessment = (
        _as_object_mapping(exploration.get("experiment_assessment"))
        if exploration is not None
        else None
    )
    if exploration is None or experiment_assessment is None:
        raise SaveconvError(f"{path} does not look like a compare-ds-raw report")
    status = experiment_assessment.get("status")
    if not isinstance(status, str):
        raise SaveconvError(f"{path} does not contain a valid experiment assessment")
    semantic_value_units = _require_string_list(
        experiment_assessment.get("semantic_value_units_changed"),
        path=path,
        context="experiment assessment",
    )
    semantic_domains = _require_string_list(
        experiment_assessment.get("semantic_domains_changed"),
        path=path,
        context="experiment assessment",
    )
    return status, semantic_value_units, semantic_domains


def _collect_compare_slot_change_summaries(
    report: dict[str, object],
    *,
    path: Path,
    unknown_local_range_counts: Counter[tuple[int, int, int]],
    watch_window_counts: Counter[tuple[int, str]],
    status_candidate_family_counts: Counter[tuple[int, str]],
) -> tuple[list[dict[str, int]], list[dict[str, object]], list[dict[str, object]]]:
    """Validate and summarize slot-local compare-report details."""

    slot_range_summaries: list[dict[str, int]] = []
    watch_window_summaries: list[dict[str, object]] = []
    status_candidate_summaries: list[dict[str, object]] = []
    slot_changes_obj = report.get("slot_changes")
    if not isinstance(slot_changes_obj, list):
        raise SaveconvError(f"{path} does not look like a compare-ds-raw report")
    for slot_change_obj in cast(list[object], slot_changes_obj):
        slot_change = _as_object_mapping(slot_change_obj)
        if slot_change is None:
            raise SaveconvError(f"{path} does not look like a compare-ds-raw report")
        slot_number = _require_slot_number(slot_change, path=path)
        _append_unknown_range_summaries(
            slot_change,
            slot_number=slot_number,
            path=path,
            unknown_local_range_counts=unknown_local_range_counts,
            slot_range_summaries=slot_range_summaries,
        )
        _append_watch_window_summaries(
            slot_change,
            slot_number=slot_number,
            path=path,
            watch_window_counts=watch_window_counts,
            watch_window_summaries=watch_window_summaries,
        )
        _append_status_candidate_summaries(
            slot_change,
            slot_number=slot_number,
            path=path,
            status_candidate_family_counts=status_candidate_family_counts,
            status_candidate_summaries=status_candidate_summaries,
        )
    return slot_range_summaries, watch_window_summaries, status_candidate_summaries


def _require_slot_number(slot_change: dict[str, object], *, path: Path) -> int:
    """Return the slot number from one saved compare-report entry."""

    slot_number = slot_change.get("slot_number")
    if not isinstance(slot_number, int):
        raise SaveconvError(f"{path} does not look like a compare-ds-raw report")
    return slot_number


def _append_unknown_range_summaries(
    slot_change: dict[str, object],
    *,
    slot_number: int,
    path: Path,
    unknown_local_range_counts: Counter[tuple[int, int, int]],
    slot_range_summaries: list[dict[str, int]],
) -> None:
    """Record unknown local-range hits from one slot-change payload."""

    unknown_local_ranges_obj = slot_change.get("unknown_local_ranges")
    if not isinstance(unknown_local_ranges_obj, list):
        raise SaveconvError(f"{path} does not look like a compare-ds-raw report")
    for local_range_obj in cast(list[object], unknown_local_ranges_obj):
        local_range = _as_object_mapping(local_range_obj)
        if local_range is None:
            raise SaveconvError(f"{path} does not look like a compare-ds-raw report")
        start = local_range.get("start")
        end = local_range.get("end")
        if not isinstance(start, int) or not isinstance(end, int):
            raise SaveconvError(f"{path} does not look like a compare-ds-raw report")
        key = (slot_number, start, end)
        unknown_local_range_counts[key] += 1
        slot_range_summaries.append(
            {
                "slot_number": slot_number,
                "start": key[1],
                "end": key[2],
            }
        )


def _append_watch_window_summaries(
    slot_change: dict[str, object],
    *,
    slot_number: int,
    path: Path,
    watch_window_counts: Counter[tuple[int, str]],
    watch_window_summaries: list[dict[str, object]],
) -> None:
    """Record watch-window overlaps from one slot-change payload."""

    watch_window_hits_obj = slot_change.get("watch_window_hits", [])
    if not isinstance(watch_window_hits_obj, list):
        raise SaveconvError(f"{path} does not look like a compare-ds-raw report")
    for watch_window_obj in cast(list[object], watch_window_hits_obj):
        watch_window = _as_object_mapping(watch_window_obj)
        if watch_window is None:
            raise SaveconvError(f"{path} does not look like a compare-ds-raw report")
        window_id = watch_window.get("window_id")
        count = watch_window.get("count")
        if not isinstance(window_id, str) or not isinstance(count, int):
            raise SaveconvError(f"{path} does not look like a compare-ds-raw report")
        watch_window_counts[(slot_number, window_id)] += count
        watch_window_summaries.append(
            {
                "slot_number": slot_number,
                "window_id": window_id,
                "count": count,
            }
        )


def _append_status_candidate_summaries(
    slot_change: dict[str, object],
    *,
    slot_number: int,
    path: Path,
    status_candidate_family_counts: Counter[tuple[int, str]],
    status_candidate_summaries: list[dict[str, object]],
) -> None:
    """Record CT-011 candidate-family overlaps from one slot-change payload."""

    family_hits_obj = slot_change.get("status_candidate_family_hits", [])
    if not isinstance(family_hits_obj, list):
        raise SaveconvError(f"{path} does not look like a compare-ds-raw report")
    for family_hit_obj in cast(list[object], family_hits_obj):
        family_hit = _as_object_mapping(family_hit_obj)
        if family_hit is None:
            raise SaveconvError(f"{path} does not look like a compare-ds-raw report")
        family_id = family_hit.get("family_id")
        count = family_hit.get("count")
        if not isinstance(family_id, str) or not isinstance(count, int):
            raise SaveconvError(f"{path} does not look like a compare-ds-raw report")
        status_candidate_family_counts[(slot_number, family_id)] += count
        status_candidate_summaries.append(
            {
                "slot_number": slot_number,
                "family_id": family_id,
                "count": count,
            }
        )


def summarize_ds_compare_reports(paths: Sequence[Path]) -> dict[str, object]:
    """Aggregate saved ``compare-ds-raw`` reports into one corpus summary."""

    if not paths:
        raise SaveconvError("at least one compare report path is required")
    status_counts: Counter[str] = Counter()
    semantic_value_unit_counts: Counter[str] = Counter()
    semantic_domain_counts: Counter[str] = Counter()
    unknown_local_range_counts: Counter[tuple[int, int, int]] = Counter()
    watch_window_counts: Counter[tuple[int, str]] = Counter()
    status_candidate_family_counts: Counter[tuple[int, str]] = Counter()
    report_summaries: list[dict[str, object]] = []

    for path in paths:
        report = _load_ds_compare_report(path)
        status, semantic_value_units, semantic_domains = _extract_compare_report_assessment(
            report, path=path
        )
        status_counts[status] += 1
        semantic_value_unit_counts.update(semantic_value_units)
        semantic_domain_counts.update(semantic_domains)
        (
            slot_range_summaries,
            watch_window_summaries,
            status_candidate_summaries,
        ) = _collect_compare_slot_change_summaries(
            report,
            path=path,
            unknown_local_range_counts=unknown_local_range_counts,
            watch_window_counts=watch_window_counts,
            status_candidate_family_counts=status_candidate_family_counts,
        )
        report_summaries.append(
            {
                "path": str(path),
                "status": status,
                "semantic_value_units_changed": semantic_value_units,
                "semantic_domains_changed": semantic_domains,
                "unknown_local_ranges": slot_range_summaries,
                "watch_window_hits": watch_window_summaries,
                "status_candidate_family_hits": status_candidate_summaries,
            }
        )

    return {
        "report_count": len(paths),
        "status_counts": dict(sorted(status_counts.items())),
        "semantic_value_unit_counts": [
            {"semantic_value_unit": unit, "count": count}
            for unit, count in sorted(
                semantic_value_unit_counts.items(),
                key=lambda item: (-item[1], item[0]),
            )
        ],
        "semantic_domain_counts": [
            {"semantic_domain": domain, "count": count}
            for domain, count in sorted(
                semantic_domain_counts.items(),
                key=lambda item: (-item[1], item[0]),
            )
        ],
        "unknown_local_range_counts": [
            {
                "slot_number": slot_number,
                "start": start,
                "end": end,
                "count": count,
            }
            for (slot_number, start, end), count in sorted(
                unknown_local_range_counts.items(),
                key=lambda item: (-item[1], item[0][0], item[0][1], item[0][2]),
            )
        ],
        "watch_window_hit_counts": [
            {
                "slot_number": slot_number,
                "window_id": window_id,
                "count": count,
            }
            for (slot_number, window_id), count in sorted(
                watch_window_counts.items(),
                key=lambda item: (-item[1], item[0][0], item[0][1]),
            )
        ],
        "status_candidate_family_hit_counts": [
            {
                "slot_number": slot_number,
                "family_id": family_id,
                "count": count,
            }
            for (slot_number, family_id), count in sorted(
                status_candidate_family_counts.items(),
                key=lambda item: (-item[1], item[0][0], item[0][1]),
            )
        ],
        "reports": report_summaries,
    }


def _load_ds_inspection_report(path: Path) -> dict[str, object]:
    """Load one saved ``inspect-ds-raw`` or ``snapshot-ds-raw`` JSON report."""

    try:
        payload_obj = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise SaveconvError(f"{path} could not be read: {exc.strerror or exc}") from exc
    except json.JSONDecodeError as exc:
        raise SaveconvError(f"{path} is not valid JSON: {exc.msg}") from exc
    payload = _as_object_mapping(payload_obj)
    if payload is None:
        raise SaveconvError(f"{path} must contain a top-level JSON object")
    slots_obj = payload.get("slots")
    if not isinstance(slots_obj, list):
        raise SaveconvError(f"{path} does not look like a DS inspection report")
    slots: list[dict[str, object]] = []
    for slot_obj in cast(list[object], slots_obj):
        slot = _as_object_mapping(slot_obj)
        if slot is None:
            raise SaveconvError(f"{path} does not look like a DS inspection report")
        if "exploration" not in slot or "confidence" not in slot:
            raise SaveconvError(f"{path} does not look like a DS inspection report")
        slots.append(slot)
    payload["slots"] = slots
    return payload


def _update_canonical_presence_counts(
    slot: dict[str, object], canonical_presence_counts: Counter[str]
) -> None:
    """Record which canonical DS sections are present in one slot report."""

    progress_obj = slot.get("progress")
    progress = _as_object_mapping(progress_obj) or {}
    if progress.get("timer") is not None:
        canonical_presence_counts["canonical.progress.timer"] += 1
    if progress.get("world") is not None:
        canonical_presence_counts["canonical.progress.world"] += 1
    if progress.get("position") is not None:
        canonical_presence_counts["canonical.progress.position"] += 1
    if slot.get("characters") is not None:
        canonical_presence_counts["canonical.characters"] += 1


def _update_progress_candidate_counts(
    exploration: dict[str, object],
    *,
    map_id_candidate_counts: Counter[int],
    position_candidate_counts: Counter[tuple[int, int]],
    era_indicator_candidate_counts: Counter[int],
) -> None:
    """Record recurring exploration candidate values from one slot report."""

    progress_candidates_obj = exploration.get("progress_candidates")
    progress_candidates = _as_object_mapping(progress_candidates_obj) or {}
    map_id_candidate = progress_candidates.get("map_id_candidate")
    if isinstance(map_id_candidate, int):
        map_id_candidate_counts[map_id_candidate] += 1
    position_candidate_obj = progress_candidates.get("position_candidate")
    position_candidate = _as_object_mapping(position_candidate_obj)
    if position_candidate is not None:
        x = position_candidate.get("x")
        y = position_candidate.get("y")
        if isinstance(x, int) and isinstance(y, int):
            position_candidate_counts[(x, y)] += 1
    era_indicator_candidate = progress_candidates.get("era_indicator_candidate")
    if isinstance(era_indicator_candidate, int):
        era_indicator_candidate_counts[era_indicator_candidate] += 1


def summarize_ds_inspection_reports(paths: Sequence[Path]) -> dict[str, object]:
    """Aggregate saved DS inspection/snapshot reports into one corpus summary."""

    if not paths:
        raise SaveconvError("at least one inspection report path is required")
    slot_state_counts: Counter[str] = Counter()
    checksum_valid_counts: Counter[str] = Counter()
    warning_counts: Counter[str] = Counter()
    confidence_counts: dict[str, Counter[str]] = {}
    map_id_candidate_counts: Counter[int] = Counter()
    position_candidate_counts: Counter[tuple[int, int]] = Counter()
    era_indicator_candidate_counts: Counter[int] = Counter()
    canonical_presence_counts: Counter[str] = Counter()
    report_summaries: list[dict[str, object]] = []
    total_slot_count = 0

    for path in paths:
        report = _load_ds_inspection_report(path)
        slots_obj = report["slots"]
        slots = cast(list[dict[str, object]], slots_obj)
        report_slot_states: Counter[str] = Counter()
        total_slot_count += len(slots)
        for slot in slots:
            exploration = cast(dict[str, object], slot["exploration"])
            slot_state = cast(str, exploration["slot_state"])
            slot_state_counts[slot_state] += 1
            report_slot_states[slot_state] += 1
            checksum_valid_counts[str(slot.get("checksum_valid"))] += 1
            warnings = cast(list[str], slot.get("warnings", []))
            warning_counts.update(warnings)

            confidence = cast(dict[str, str], slot["confidence"])
            for field, value in confidence.items():
                counter = confidence_counts.setdefault(field, Counter())
                counter[value] += 1

            _update_canonical_presence_counts(slot, canonical_presence_counts)
            _update_progress_candidate_counts(
                exploration,
                map_id_candidate_counts=map_id_candidate_counts,
                position_candidate_counts=position_candidate_counts,
                era_indicator_candidate_counts=era_indicator_candidate_counts,
            )

        report_summaries.append(
            {
                "path": str(path),
                "slot_count": len(slots),
                "slot_state_counts": dict(sorted(report_slot_states.items())),
            }
        )

    return {
        "report_count": len(paths),
        "total_slot_count": total_slot_count,
        "slot_state_counts": dict(sorted(slot_state_counts.items())),
        "checksum_valid_counts": dict(sorted(checksum_valid_counts.items())),
        "warning_counts": [
            {"warning": warning, "count": count}
            for warning, count in sorted(
                warning_counts.items(),
                key=lambda item: (-item[1], item[0]),
            )
        ],
        "confidence_counts": {
            field: dict(sorted(counter.items()))
            for field, counter in sorted(confidence_counts.items())
        },
        "canonical_presence_counts": dict(sorted(canonical_presence_counts.items())),
        "map_id_candidate_counts": [
            {"map_id_candidate": map_id, "count": count}
            for map_id, count in sorted(
                map_id_candidate_counts.items(),
                key=lambda item: (-item[1], item[0]),
            )
        ],
        "position_candidate_counts": [
            {"x": x, "y": y, "count": count}
            for (x, y), count in sorted(
                position_candidate_counts.items(),
                key=lambda item: (-item[1], item[0][0], item[0][1]),
            )
        ],
        "era_indicator_candidate_counts": [
            {"era_indicator_candidate": era, "count": count}
            for era, count in sorted(
                era_indicator_candidate_counts.items(),
                key=lambda item: (-item[1], item[0]),
            )
        ],
        "reports": report_summaries,
    }


def build_slot_change_report(changed_absolute_offsets: list[int]) -> list[dict[str, object]]:
    """Group changed absolute offsets into per-slot local change reports."""

    slot_changes: list[dict[str, object]] = []
    for slot_index in range(SLOT_COUNT):
        slot_start = SLOT_BASE + slot_index * SLOT_SIZE
        slot_end = slot_start + SLOT_SIZE
        absolute_offsets = [
            offset for offset in changed_absolute_offsets if slot_start <= offset < slot_end
        ]
        local_offsets = [offset - slot_start for offset in absolute_offsets]
        checksum_local_offsets = [
            offset for offset in local_offsets if offset in CHECKSUM_LOCAL_OFFSETS
        ]
        known_field_local_offsets = [
            offset
            for offset in local_offsets
            if offset in KNOWN_FIELD_LOCAL_OFFSETS and offset not in CHECKSUM_LOCAL_OFFSETS
        ]
        unknown_local_offsets = [
            offset
            for offset in local_offsets
            if offset not in CHECKSUM_LOCAL_OFFSETS and offset not in KNOWN_FIELD_LOCAL_OFFSETS
        ]
        slot_changes.append(
            _enrich_unknown_offset_view(
                {
                    "slot_index": slot_index,
                    "slot_number": slot_index + 1,
                    "changed_local_offsets": local_offsets,
                    "changed_local_ranges": build_offset_ranges(local_offsets),
                    "changed_local_offset_count": len(local_offsets),
                    "checksum_local_offsets": checksum_local_offsets,
                    "checksum_local_ranges": build_offset_ranges(checksum_local_offsets),
                    "checksum_absolute_offsets": [
                        slot_start + offset for offset in checksum_local_offsets
                    ],
                    "known_field_local_offsets": known_field_local_offsets,
                    "known_field_local_ranges": build_offset_ranges(known_field_local_offsets),
                    "known_field_absolute_offsets": [
                        slot_start + offset for offset in known_field_local_offsets
                    ],
                    "unknown_local_offsets": unknown_local_offsets,
                    "unknown_local_ranges": build_offset_ranges(unknown_local_offsets),
                    "unknown_absolute_offsets": [
                        slot_start + offset for offset in unknown_local_offsets
                    ],
                    "checksum_only": bool(local_offsets)
                    and len(local_offsets) == len(checksum_local_offsets),
                }
            )
        )
    return slot_changes


def reclassify_conditional_progress_offsets(
    *,
    slot_changes: list[dict[str, object]],
    before_slots: list[dict[str, object]],
    after_slots: list[dict[str, object]],
) -> list[dict[str, object]]:
    """Demote progress offsets to unknown when either compared slot is checksum-invalid."""

    reclassified: list[dict[str, object]] = []
    for slot_change, before_slot, after_slot in zip(
        slot_changes, before_slots, after_slots, strict=True
    ):
        if before_slot["checksum_valid"] is True and after_slot["checksum_valid"] is True:
            reclassified.append(slot_change)
            continue

        known_field_local_offsets = cast(list[int], slot_change["known_field_local_offsets"])
        demoted_progress_offsets = [
            offset
            for offset in known_field_local_offsets
            if offset in CONDITIONALLY_KNOWN_PROGRESS_LOCAL_OFFSETS
        ]
        if not demoted_progress_offsets:
            reclassified.append(slot_change)
            continue

        remaining_known_offsets = [
            offset
            for offset in known_field_local_offsets
            if offset not in CONDITIONALLY_KNOWN_PROGRESS_LOCAL_OFFSETS
        ]
        unknown_local_offsets = sorted(
            [
                *cast(list[int], slot_change["unknown_local_offsets"]),
                *demoted_progress_offsets,
            ]
        )
        slot_start = SLOT_BASE + cast(int, slot_change["slot_index"]) * SLOT_SIZE
        reclassified.append(
            _enrich_unknown_offset_view(
                {
                    **slot_change,
                    "known_field_local_offsets": remaining_known_offsets,
                    "known_field_local_ranges": build_offset_ranges(remaining_known_offsets),
                    "known_field_absolute_offsets": [
                        slot_start + offset for offset in remaining_known_offsets
                    ],
                    "unknown_local_offsets": unknown_local_offsets,
                    "unknown_local_ranges": build_offset_ranges(unknown_local_offsets),
                    "unknown_absolute_offsets": [
                        slot_start + offset for offset in unknown_local_offsets
                    ],
                }
            )
        )
    return reclassified


def build_known_field_changes(
    before_report: dict[str, object], after_report: dict[str, object]
) -> list[dict[str, object]]:
    """Compare decoded DS fields between two inspection reports."""

    changes: list[dict[str, object]] = []
    before_slots = cast(list[dict[str, object]], before_report["slots"])
    after_slots = cast(list[dict[str, object]], after_report["slots"])
    fields = (
        "resources",
        "party_active",
        "party_ids",
        "unknown_party_ids",
        "epoch_name",
        "character_names",
        "progress",
    )
    for slot_index, (before_slot, after_slot) in enumerate(
        zip(before_slots, after_slots, strict=True)
    ):
        before_checksum_valid = before_slot["checksum_valid"] is True
        after_checksum_valid = after_slot["checksum_valid"] is True
        for field in fields:
            if field == "progress" and not (before_checksum_valid and after_checksum_valid):
                continue
            if field == "progress":
                before_progress = cast(dict[str, object], before_slot[field])
                after_progress = cast(dict[str, object], after_slot[field])
                for key in sorted(before_progress):
                    if before_progress[key] != after_progress[key]:
                        changes.append(
                            {
                                "slot_index": slot_index,
                                "slot_number": slot_index + 1,
                                "field": f"progress.{key}",
                                "before": before_progress[key],
                                "after": after_progress[key],
                            }
                        )
                continue
            if before_slot[field] != after_slot[field]:
                changes.append(
                    {
                        "slot_index": slot_index,
                        "slot_number": slot_index + 1,
                        "field": field,
                        "before": before_slot[field],
                        "after": after_slot[field],
                    }
                )
    return changes


def build_diagnostic_changes(
    before_report: dict[str, object], after_report: dict[str, object]
) -> list[dict[str, object]]:
    """Compare non-semantic inspection metadata between two DS reports."""

    changes: list[dict[str, object]] = []
    before_slots = cast(list[dict[str, object]], before_report["slots"])
    after_slots = cast(list[dict[str, object]], after_report["slots"])
    for slot_index, (before_slot, after_slot) in enumerate(
        zip(before_slots, after_slots, strict=True)
    ):
        top_level_fields = ("checksum_valid", "warnings", "confidence")
        for field in top_level_fields:
            if before_slot[field] != after_slot[field]:
                changes.append(
                    {
                        "slot_index": slot_index,
                        "slot_number": slot_index + 1,
                        "field": field,
                        "before": before_slot[field],
                        "after": after_slot[field],
                    }
                )
        before_exploration = cast(dict[str, object], before_slot["exploration"])
        after_exploration = cast(dict[str, object], after_slot["exploration"])
        for field in ("slot_state", "slot_state_note"):
            if before_exploration[field] != after_exploration[field]:
                changes.append(
                    {
                        "slot_index": slot_index,
                        "slot_number": slot_index + 1,
                        "field": f"exploration.{field}",
                        "before": before_exploration[field],
                        "after": after_exploration[field],
                    }
                )
    return changes


def build_experiment_assessment(
    *,
    header_changed_offsets: list[int],
    tail_changed_offsets: list[int],
    unknown_slot_changed_offsets: list[int],
    known_field_changes: list[dict[str, object]],
    diagnostic_changes: list[dict[str, object]],
) -> dict[str, object]:
    """Return a heuristic cleanliness assessment for one before/after pair."""

    reasons: list[str] = []
    semantic_fields_changed = sorted({cast(str, change["field"]) for change in known_field_changes})
    semantic_value_units_changed = build_semantic_value_units_changed(known_field_changes)
    semantic_domains_changed = sorted(
        {
            SEMANTIC_FIELD_TO_DOMAIN.get(cast(str, change["field"]), cast(str, change["field"]))
            for change in known_field_changes
        }
    )
    if header_changed_offsets:
        reasons.append("header bytes changed")
    if tail_changed_offsets:
        reasons.append("tail bytes changed")
    if unknown_slot_changed_offsets:
        reasons.append("unknown slot-region bytes changed")
    if len(semantic_value_units_changed) > 1 and not is_progress_movement_bundle(
        semantic_value_units_changed
    ):
        reasons.append("multiple semantic values changed")
    if diagnostic_changes:
        reasons.append("diagnostic metadata changed")
    return {
        "status": "contaminated" if reasons else "clean_candidate",
        "change_profile": _experiment_change_profile(
            header_changed_offsets=header_changed_offsets,
            tail_changed_offsets=tail_changed_offsets,
            unknown_slot_changed_offsets=unknown_slot_changed_offsets,
            diagnostic_changes=diagnostic_changes,
            semantic_value_units_changed=semantic_value_units_changed,
            semantic_domains_changed=semantic_domains_changed,
            reasons=reasons,
        ),
        "semantic_fields_changed": semantic_fields_changed,
        "semantic_value_units_changed": semantic_value_units_changed,
        "semantic_domains_changed": semantic_domains_changed,
        "reasons": reasons,
        "note": EXPERIMENT_ASSESSMENT_NOTE,
    }


def _experiment_change_profile(
    *,
    header_changed_offsets: list[int],
    tail_changed_offsets: list[int],
    unknown_slot_changed_offsets: list[int],
    diagnostic_changes: list[dict[str, object]],
    semantic_value_units_changed: list[str],
    semantic_domains_changed: list[str],
    reasons: list[str],
) -> str:
    if (
        diagnostic_changes
        and not header_changed_offsets
        and not tail_changed_offsets
        and not semantic_value_units_changed
        and not unknown_slot_changed_offsets
    ):
        return "diagnostic_only"
    if not reasons and not semantic_value_units_changed:
        return "no_op_baseline"
    if not reasons and is_progress_movement_bundle(semantic_value_units_changed):
        return "movement_bundle"
    if (
        not header_changed_offsets
        and not tail_changed_offsets
        and not diagnostic_changes
        and unknown_slot_changed_offsets
        and semantic_domains_changed == ["progress"]
        and len(semantic_value_units_changed) == 1
    ):
        return "progression_hotspot_probe"
    if not reasons and len(semantic_value_units_changed) == 1:
        return "single_value_probe"
    return "contaminated"
