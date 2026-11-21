from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from saveconv.core.errors import PlanResolutionError
from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PlanLoss,
    PlanMeta,
    SidecarCapture,
)
from saveconv.core.plans.resolve import resolve_conversion_plan
from saveconv.core.policies.mismatch_policy import SidecarMode, compatible_policy
from saveconv.core.sidecars.document import (
    CycleEvidence,
    SidecarError,
    SidecarStory,
    UnreadableSidecarStory,
    build_sidecar_document,
    parse_sidecar_document,
    sidecar_binding_problem,
    sidecar_path_for,
)

_META = PlanMeta(
    game="chrono-trigger",
    source_format="ds-raw",
    target_format="snes-raw",
    target_profile="chrono_trigger.snes.default",
    source_slot=0,
    target_slot=1,
)
_ENTRY = SidecarCapture("canonical.resources.gold", 20_000_000, 0xFFFFFF, "clamped")
_TIMER = "canonical.progress.timer"
_EXP = "canonical.characters.Crono.exp"
_LINEAGE = {_TIMER: 3600, _EXP: 440}
_STORY = SidecarStory(
    ancestor={"events": bytes((0x33, 0)), "keys": b""},
    origin={"events": bytes((0x33, 1)), "keys": b"\x01\x50\x01"},
    origin_settled_sha256="ab" * 32,
    profile_id="chrono_trigger.snes.campaign",
)


def _payload() -> dict[str, Any]:
    return build_sidecar_document(_META, (_ENTRY,), _LINEAGE, _STORY).to_dict()


def test_sidecar_path_keeps_the_full_save_name() -> None:
    assert sidecar_path_for(Path("out/result.srm")) == Path(
        "out/result.srm.saveconv.sidecar.json"
    )


def test_document_round_trips_through_json_shape() -> None:
    parsed = parse_sidecar_document(_payload())

    assert parsed.entries == (_ENTRY,)
    assert parsed.export.target_slot == 1
    assert parsed.lineage == _LINEAGE
    assert parsed.story == _STORY
    assert parsed.to_dict() == _payload()
    assert _payload()["schema_version"] == 2
    assert _payload()["story"] == {
        "ancestor": {"events": "3300", "keys": ""},
        "origin": {"events": "3301", "keys": "015001"},
        "origin_settled_sha256": "ab" * 32,
        "profile_id": "chrono_trigger.snes.campaign",
    }


def test_version_1_documents_load_without_story() -> None:
    payload = _payload()
    del payload["story"]
    payload["schema_version"] = 1

    parsed = parse_sidecar_document(payload)

    assert parsed.story is None
    assert parsed.entries == (_ENTRY,)
    assert parsed.lineage == _LINEAGE


def test_version_2_story_may_be_null() -> None:
    assert parse_sidecar_document(_mutated(("story",), None)).story is None


def test_version_2_story_without_a_profile_reads_as_none() -> None:
    payload: Any = _payload()
    del payload["story"]["profile_id"]

    story = parse_sidecar_document(payload).story

    assert story == replace(_STORY, profile_id=None)
    assert parse_sidecar_document(_mutated(("story", "profile_id"), None)).story == story


def test_build_requires_explicit_slots() -> None:
    with pytest.raises(SidecarError, match="explicit source and target slots"):
        build_sidecar_document(replace(_META, target_slot=None), (), {})


def _mutated(path: tuple[str | int, ...], value: object) -> object:
    payload = _payload()
    container: Any = payload
    for key in path[:-1]:
        container = container[key]
    container[path[-1]] = value
    return payload


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ([], "document must be an object"),
        (_mutated(("schema",), "other"), "schema must be"),
        (_mutated(("schema_version",), 3), "unsupported sidecar schema_version"),
        (_mutated(("schema_version",), True), "unsupported sidecar schema_version"),
        (_mutated(("schema_version",), 1), "schema_version 1 has no story"),
        (_mutated(("export",), None), "export must be an object"),
        (_mutated(("entries",), {}), "entries must be a list"),
        (_mutated(("entries", 0), "gold"), r"entries\[\] must be an object"),
        (_mutated(("entries", 0, "field"), ""), "field must be a non-empty string"),
        (_mutated(("entries", 0, "field"), "\ud800"), "valid Unicode"),
        (_mutated(("entries", 0, "reason"), "\udfff"), "valid Unicode"),
        (_mutated(("entries", 0, "original_value"), "\ud800"), "valid Unicode"),
        (_mutated(("entries", 0, "exported_value"), "\udfff"), "valid Unicode"),
        (_mutated(("entries", 0, "original_value"), True), "must be a string or integer"),
        (_mutated(("entries", 0, "exported_value"), 1.5), "must be a string or integer"),
        (_mutated(("export", "target_slot"), -1), "0-based slot index"),
        (_mutated(("export", "source_slot"), False), "0-based slot index"),
        (_mutated(("export", "game"), 3), "export.game must be"),
        (_mutated(("entries",), [_payload()["entries"][0]] * 2), "must not repeat a field"),
        (_mutated(("lineage",), None), "lineage must be an object"),
        (_mutated(("lineage",), {"unknown": 0}), "unknown marker"),
        (_mutated(("lineage",), {"\ud800": 0}), "valid Unicode"),
        (_mutated(("lineage", _TIMER), "\udfff"), "valid Unicode"),
        (_mutated(("story", "ancestor"), {"\ud800": "00"}), "valid Unicode"),
        (_mutated(("story", "profile_id"), "\udfff"), "valid Unicode"),
        (_mutated(("export", "target_profile"), "\ud800"), "valid Unicode"),
        (_mutated(("lineage", _TIMER), -1), "non-negative integer"),
        (_mutated(("lineage", _TIMER), True), "non-negative integer"),
    ],
)
def test_parse_rejects_malformed_documents(payload: object, message: str) -> None:
    with pytest.raises(SidecarError, match=message):
        parse_sidecar_document(payload)


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({}, None),
        ({"game": "other"}, "written for game"),
        ({"source_format": "ds-raw"}, "not a ds-raw source"),
        ({"target_format": "snes-raw"}, "not snes-raw values"),
        ({"source_slot": 0}, "exported slot 2, not source slot 1"),
        (
            {"source_lineage": {_TIMER: 9000, _EXP: 440}},
            None,
        ),
        (
            {"source_lineage": {_TIMER: 3599, _EXP: 900}},
            "source canonical.progress.timer is 3599, below the exported 3600",
        ),
        (
            {"source_lineage": {_TIMER: 3600}},
            "source lacks lineage marker canonical.characters.Crono.exp",
        ),
    ],
)
def test_binding_requires_platform_slot_game_and_descending_lineage(
    overrides: dict[str, Any], message: str | None
) -> None:
    arguments: dict[str, Any] = {
        "game": "chrono-trigger",
        "source_format": "snes-raw",
        "target_format": "ds-dsv",
        "source_slot": 1,
        "source_lineage": _LINEAGE,
    } | overrides
    problem = sidecar_binding_problem(parse_sidecar_document(_payload()), **arguments)

    if message is None:
        assert problem is None
    else:
        assert problem is not None
        assert message in problem


def test_binding_rejects_sidecar_without_lineage_markers() -> None:
    document = parse_sidecar_document(build_sidecar_document(_META, (_ENTRY,), {}).to_dict())

    problem = sidecar_binding_problem(
        document,
        game="chrono-trigger",
        source_format="snes-raw",
        target_format="ds-raw",
        source_slot=1,
        source_lineage=_LINEAGE,
    )

    assert problem == "sidecar records no lineage markers, so descent cannot be checked"


def test_required_sidecar_accepts_captured_losses_and_names_uncaptured_ones() -> None:
    loss = PlanLoss(field=_ENTRY.field, class_="lossy", reason="clamped")
    other = PlanLoss(field="canonical.inventory.native_items", class_="lossy", reason="ds-only")
    policy = replace(compatible_policy(), sidecar=SidecarMode.REQUIRED)
    captured = ConversionPlan(meta=_META, losses=(loss,), sidecar_captures=(_ENTRY,))

    assert resolve_conversion_plan(captured, policy=policy) == captured
    with pytest.raises(PlanResolutionError, match="native_items"):
        resolve_conversion_plan(replace(captured, losses=(loss, other)), policy=policy)


def test_document_matches_published_schema_keys() -> None:
    schema = json.loads(Path("schemas/conversion-sidecar.schema.json").read_text(encoding="utf-8"))
    payload = _payload()

    assert set(schema["required"]) | {"story"} == set(payload)
    assert schema["allOf"][0]["then"]["required"] == ["story"]
    assert schema["properties"]["schema"]["const"] == payload["schema"]
    assert payload["schema_version"] == max(schema["properties"]["schema_version"]["enum"])
    story = schema["properties"]["story"]
    assert set(story["required"]) | {"profile_id"} == set(story["properties"])
    assert set(story["properties"]) == set(payload["story"])
    assert set(schema["properties"]["export"]["required"]) == set(payload["export"])
    assert set(schema["properties"]["entries"]["items"]["required"]) == set(payload["entries"][0])


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ({k: v for k, v in _payload().items() if k != "story"}, "schema_version 2 requires story"),
        (_mutated(("story",), []), "story must be an object"),
        (_mutated(("story", "ancestor"), None), "story.ancestor must be an object"),
        (_mutated(("story", "origin", "events"), 1), "story.origin.events must be a hex string"),
        (_mutated(("story", "origin", "events"), "xyz"), "origin.events must be a hex string"),
        (_mutated(("story", "origin_settled_sha256"), "ab"), "SHA-256 hex digest"),
        (_mutated(("story", "origin_settled_sha256"), "AB" * 32), "SHA-256 hex digest"),
        (_mutated(("story", "profile_id"), ""), "story.profile_id must be a non-empty string"),
        (_mutated(("story", "profile_id"), 1), "story.profile_id must be a non-empty string"),
    ],
)
def test_malformed_story_keeps_the_restorable_entries(payload: object, message: str) -> None:
    parsed = parse_sidecar_document(payload)

    assert isinstance(parsed.story, UnreadableSidecarStory)
    assert message in parsed.story.reason
    assert parsed.entries == (_ENTRY,)
    assert parsed.lineage == _LINEAGE
    assert parsed.to_dict()["story"] is None


@pytest.mark.parametrize(
    ("source_format", "exported_timer", "returning_timer", "accepted"),
    [("snes-raw", 1000, 2000, True), ("snes-raw", 359999, 359999, True),
     ("snes-raw", 1000, 999, False), ("snes-raw", None, None, False),
     ("ds-raw", 1000, 2000, False)],
)
def test_snes_save_count_wrap_requires_a_nonregressed_clock(
    source_format: str, exported_timer: int | None, returning_timer: int | None, accepted: bool
) -> None:
    marker = "canonical.resources.save_count"
    exported = {marker: 99}
    returning = {marker: 0}
    if exported_timer is not None and returning_timer is not None:
        exported[_TIMER] = exported_timer
        returning[_TIMER] = returning_timer
    document = build_sidecar_document(
        replace(_META, target_format=source_format, source_format="ds-raw"), (), exported
    )
    problem = sidecar_binding_problem(
        document, game="chrono-trigger", source_format=source_format,
        target_format="ds-raw", source_slot=1, source_lineage=returning,
    )
    assert (problem is None) == accepted


def test_new_game_plus_clock_reset_refuses_without_cycle_evidence() -> None:
    # Without the game's cycle evidence, a wrapped count and retained EXP cannot override
    # the regressed clock.
    document = build_sidecar_document(
        _META, (_ENTRY,), _LINEAGE | {"canonical.resources.save_count": 99}
    )
    problem = sidecar_binding_problem(
        document, game="chrono-trigger", source_format="snes-raw", target_format="ds-raw",
        source_slot=1,
        source_lineage={_TIMER: 10, _EXP: 440, "canonical.resources.save_count": 0},
    )
    assert problem is not None and "timer is 10, below the exported 3600" in problem


@pytest.mark.parametrize(
    ("platform", "exported", "current", "accepted"),
    [("ds", 359999, 359940, True), ("ds", 359999, 359939, False),
     ("snes", 400000, 359999, True), ("snes", 400000, 359998, False)],
)
def test_legacy_export_native_clock_saturation(
    platform: str, exported: int, current: int, accepted: bool
) -> None:
    source = f"{platform}-raw"
    target = "snes-raw" if platform == "ds" else "ds-raw"
    document = build_sidecar_document(
        replace(_META, source_format=target, target_format=source), (),
        {_TIMER: exported, _EXP: 9999999},
    )
    problem = sidecar_binding_problem(
        document, game="chrono-trigger", source_format=source, target_format=target,
        source_slot=1, source_lineage={_TIMER: current, _EXP: 9999999},
    )
    assert (problem is None) == accepted
    assert sidecar_binding_problem(
        document, game="chrono-trigger", source_format=source, target_format=target,
        source_slot=1, source_lineage={_TIMER: current, _EXP: 9999998},
    ) is not None


_COUNT = "canonical.resources.save_count"
_NEW_CYCLE = CycleEvidence(exported=False, returning=True)


@pytest.mark.parametrize(
    ("source_format", "returning", "cycle", "message"),
    [
        ("snes-raw", {_TIMER: 10, _COUNT: 1, _EXP: 440}, _NEW_CYCLE, None),
        ("ds-raw", {_TIMER: 10, _COUNT: 99, _EXP: 500}, _NEW_CYCLE, None),
        # A DS start keeps the save count, and no start lowers EXP.
        ("ds-raw", {_TIMER: 10, _COUNT: 1, _EXP: 440}, _NEW_CYCLE, "save_count is 1"),
        ("snes-raw", {_TIMER: 10, _COUNT: 1, _EXP: 439}, _NEW_CYCLE, "exp is 439"),
        # Without a first-cycle export, the lower clock is another save.
        ("snes-raw", {_TIMER: 10, _COUNT: 99, _EXP: 440}, CycleEvidence(None, True),
         "not a continuation"),
        ("snes-raw", {_TIMER: 10, _COUNT: 99, _EXP: 440}, CycleEvidence(False, False),
         "not a continuation"),
        # Between two New Game+ slots the lower clock itself shows a later cycle.
        ("snes-raw", {_TIMER: 10, _COUNT: 1, _EXP: 440}, CycleEvidence(True, True), None),
        ("ds-raw", {_TIMER: 10, _COUNT: 99, _EXP: 440}, CycleEvidence(True, True), None),
        ("ds-raw", {_TIMER: 10, _COUNT: 99, _EXP: 439}, CycleEvidence(True, True),
         "exp is 439"),
    ],
    ids=["snes", "ds", "ds-count", "exp", "unknown", "first-cycle", "snes-in-cycle",
         "ds-in-cycle", "in-cycle-exp"],
)
def test_a_new_cycle_since_export_admits_only_the_markers_new_game_plus_resets(
    source_format: str, returning: dict[str, int], cycle: CycleEvidence, message: str | None
) -> None:
    other = "ds-raw" if source_format == "snes-raw" else "snes-raw"
    document = build_sidecar_document(
        replace(_META, source_format=other, target_format=source_format), (),
        {_TIMER: 3600, _COUNT: 99, _EXP: 440},
    )
    problem = sidecar_binding_problem(
        document, game="chrono-trigger", source_format=source_format, target_format=other,
        source_slot=1, source_lineage=returning, cycle=cycle,
    )
    assert problem is None if message is None else problem is not None and message in problem
