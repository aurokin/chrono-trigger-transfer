"""SNES bag order returns independently of played quantities and membership."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import jsonschema
import pytest
from story_saves import Save, patch, save

from saveconv.core.plans.conversion_plan import ConversionPlan, SidecarCapture
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.core.sidecars.document import (
    SidecarError,
    build_sidecar_document,
    parse_sidecar_document,
)
from saveconv.games.chrono_trigger.adapters import snes
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    get_write_target_profile,
)
from saveconv.games.chrono_trigger.directions.snes_to_ds import (
    SnesToDsDirection,
    get_target_profile,
)
from saveconv.games.chrono_trigger.inventory_state import inspect_inventory
from saveconv.games.chrono_trigger.planners.sidecar_restore import apply_sidecar_restoration
from saveconv.games.chrono_trigger.planners.snes_bag import (
    FULL_ORDER_FIELD,
    ORDER_FIELD,
    capture_order,
)
from saveconv.games.chrono_trigger.planners.source_inventory import snes_bag_writes
from saveconv.games.chrono_trigger.sidecar_validation import validate_sidecar_entries

_BAG = [(0xBE, 9), (1, 2), (0x5B, 3), (0xBD, 4)]


def _source() -> Save:
    entries = [*_BAG[:2], (0xD6, 1), *_BAG[2:]]
    changes = {index: item for index, (item, _) in enumerate(entries)}
    changes.update({0x100 + index: count for index, (_, count) in enumerate(entries)})
    return patch(save("snes-raw", 0), changes)


def _export(profile: str) -> tuple[Save, Save, tuple[SidecarCapture, ...]]:
    source = _source()
    result = SnesToDsDirection().execute_conversion(
        source_bytes=source.raw,
        source_slot=0,
        target_bytes=save("ds-raw", 2).raw,
        target_slot=2,
        profile=get_target_profile(f"chrono_trigger.ds.{profile}"),
        policy=compatible_policy(),
        output_wrapper="raw",
        input_wrapper_hint="ds-raw",
    )
    assert result.output_bytes is not None
    document = build_sidecar_document(
        result.report.meta,
        result.report.sidecar_captures,
        result.export_lineage,
        result.export_story,
    ).to_dict()
    schema = json.loads(Path("schemas/conversion-sidecar.schema.json").read_text(encoding="utf-8"))
    jsonschema.validate(document, schema)
    entries = parse_sidecar_document(json.loads(json.dumps(document))).entries
    capture = next(entry for entry in entries if entry.field == FULL_ORDER_FIELD)
    assert capture.original_value == "be01d65bbd"
    assert capture.exported_value == ""
    return source, Save(result.output_bytes, "ds-raw", 2), entries


def _returned_bag(
    source: Save,
    played: Save,
    entries: tuple[SidecarCapture, ...],
    profile: str,
    *,
    expected_keys: tuple[tuple[int, int], ...] = ((0xD6, 1),),
):
    result = DsToSnesDirection().execute_conversion(
        source_bytes=played.raw,
        source_slot=2,
        target_bytes=source.raw,
        target_slot=0,
        profile=get_write_target_profile(f"chrono_trigger.snes.{profile}"),
        policy=compatible_policy(),
        sidecar_entries=entries,
    )
    assert result.output_bytes is not None
    slot = snes.extract_slots(result.output_bytes)[0].data
    inventory = inspect_inventory(slot, "snes-raw")
    assert not inventory["errors"]
    assert tuple((item["item_id"], item["count"]) for item in inventory["keys"]) == expected_keys
    return [(item["item_id"], item["count"]) for item in inventory["ordinary"]], result


def _full_bag(raw: bytes) -> list[tuple[int, int]]:
    slot = snes.extract_slots(raw)[0].data
    return [(slot[index], slot[0x100 + index]) for index in range(256) if slot[index]]


@pytest.mark.parametrize("profile", ["campaign", "default"])
@pytest.mark.parametrize("played", [False, True])
def test_round_trip_keeps_order_and_uses_returning_counts_and_membership(
    profile: str, played: bool
) -> None:
    source, exported, entries = _export(profile)
    expected = _BAG
    if played:
        # Remove the weapon, change a count, and acquire two weapons in reverse ID
        # order plus one consumable. New items must follow DS list order even
        # under the default reverse planner, which normally sorts SNES IDs.
        consumable_index = next(
            item["index"]
            for item in inspect_inventory(exported.slot, "ds-raw")["ordinary"]
            if item["item_id"] == 0xBE
        )
        exported = patch(
            exported,
            {
                0x6FC: 3,
                0x6FE: 7,
                0x700: 2,
                0x702: 8,
                0xB0A + 4 * consumable_index: 6,
                0xB10: 3,
                0xB11: 0x40,
                0xB12: 5,
            },
        )
        expected = [(0xBE, 6), (0x5B, 3), (0xBD, 4), (3, 7), (2, 8), (0xBF, 5)]
    bag, returned = _returned_bag(source, exported, entries, profile)
    assert bag == expected
    restoration = next(
        item for item in returned.plan.sidecar_restorations if item.field == FULL_ORDER_FIELD
    )
    assert restoration.status == "restored"
    assert returned.output_bytes is not None
    if not played:
        assert _full_bag(returned.output_bytes) == _full_bag(source.raw)
    elif profile == "campaign":
        assert _full_bag(returned.output_bytes) == [
            (0xBE, 6),
            (0xD6, 1),
            (0x5B, 3),
            (0xBD, 4),
            (3, 7),
            (2, 8),
            (0xBF, 5),
        ]


@pytest.mark.parametrize("profile", ["campaign", "default"])
def test_an_old_sidecar_without_order_keeps_the_existing_return_behavior(profile: str) -> None:
    source, exported, entries = _export(profile)
    old = tuple(entry for entry in entries if entry.field != FULL_ORDER_FIELD)
    old_bag, old_result = _returned_bag(source, exported, old, profile)
    absent_bag, absent_result = _returned_bag(source, exported, (), profile)
    assert old_bag == absent_bag
    assert old_result.output_bytes == absent_result.output_bytes


@pytest.mark.parametrize("profile", ["campaign", "default"])
def test_ordinary_only_sidecars_still_restore_only_the_ordinary_projection(profile: str) -> None:
    source, exported, _ = _export(profile)
    entry = SidecarCapture(ORDER_FIELD, "be015bbd", "", "legacy ordinary order")
    bag, result = _returned_bag(source, exported, (entry,), profile)
    assert bag == _BAG
    assert result.output_bytes is not None
    expected = [*_BAG, (0xD6, 1)] if profile == "campaign" else [*_BAG[:2], (0xD6, 1), *_BAG[2:]]
    assert _full_bag(result.output_bytes) == expected


def test_key_ids_require_the_full_capture() -> None:
    validate_sidecar_entries(
        (SidecarCapture(FULL_ORDER_FIELD, "be01d65bbd", "", "full"),), "snes-raw"
    )
    with pytest.raises(SidecarError, match="unsupported SNES item ID"):
        validate_sidecar_entries(
            (SidecarCapture(ORDER_FIELD, "be01d65bbd", "", "old"),), "snes-raw"
        )


@pytest.mark.parametrize("profile", ["campaign", "default"])
@pytest.mark.parametrize("change", ["count", "replace", "add", "remove"])
def test_played_key_membership_counts_and_flags_come_from_the_returning_plan(
    profile: str, change: str
) -> None:
    source, exported, entries = _export(profile)
    changes = {
        "count": {0xBB6: 5, 0xBB7: 0xA5},
        "replace": {0xBB4: 8, 0xBB6: 3, 0xBB7: 0xA5},
        "add": {0xBB8: 8, 0xBB9: 0x50, 0xBBA: 3, 0xBBB: 0xA5},
        "remove": dict.fromkeys(range(0xBB4, 0xBB8), 0),
    }
    keys = {
        "count": ((0xD6, 5),),
        "replace": ((0xD7, 3),),
        "add": ((0xD6, 1), (0xD7, 3)),
        "remove": (),
    }
    expected_keys = keys[change] if profile == "campaign" else ((0xD6, 1),)
    played = patch(exported, changes[change])
    _, result = _returned_bag(source, played, entries, profile, expected_keys=expected_keys)
    _, baseline = _returned_bag(source, played, (), profile, expected_keys=expected_keys)
    assert result.output_bytes is not None and baseline.output_bytes is not None
    expected = [
        *_BAG[:2],
        *(pair for pair in expected_keys if pair[0] == 0xD6),
        *_BAG[2:],
        *(pair for pair in expected_keys if pair[0] != 0xD6),
    ]
    assert _full_bag(result.output_bytes) == expected
    # Restoration moves only bag pairs: story/key flags remain exactly as the
    # returning planner wrote them, including the default's preserved story.
    assert (
        snes.extract_slots(result.output_bytes)[0].data[0x200:]
        == (snes.extract_slots(baseline.output_bytes)[0].data[0x200:])
    )


@pytest.mark.parametrize("reverse", [False, True])
def test_full_capture_takes_precedence_over_a_legacy_capture(reverse: bool) -> None:
    source, exported, entries = _export("campaign")
    legacy = SidecarCapture(ORDER_FIELD, "bd5b01be", "", "conflicting legacy projection")
    combined = (*entries, legacy) if reverse else (legacy, *entries)
    _, result = _returned_bag(source, exported, combined, "campaign")
    assert result.output_bytes is not None
    assert _full_bag(result.output_bytes) == _full_bag(source.raw)


def test_source_holes_are_not_captured_or_resurrected() -> None:
    source = patch(_source(), {5: 0xBE, 0x105: 9, 0: 0, 0x100: 0})
    capture = capture_order(source.ir)[0]
    assert capture.original_value == "01d65bbdbe"
    original, exported, _ = _export("campaign")
    _, result = _returned_bag(original, exported, (capture,), "campaign")
    assert result.output_bytes is not None
    slot = snes.extract_slots(result.output_bytes)[0].data
    assert _full_bag(result.output_bytes) == [(1, 2), (0xD6, 1), (0x5B, 3), (0xBD, 4), (0xBE, 9)]
    assert slot[:5] == bytes.fromhex("01d65bbdbe")
    assert not any(slot[5:0x100])


@pytest.mark.parametrize("field", [ORDER_FIELD, FULL_ORDER_FIELD])
@pytest.mark.parametrize("original", ["", "be015bbd"])
def test_order_capture_accepts_empty_and_ordinary_id_sequences(field: str, original: str) -> None:
    validate_sidecar_entries((SidecarCapture(field, original, "", "order"),), "snes-raw")


@pytest.mark.parametrize("field", [ORDER_FIELD, FULL_ORDER_FIELD])
@pytest.mark.parametrize(
    ("original", "exported", "platform"),
    [
        (1, "", "snes-raw"),
        (True, "", "snes-raw"),
        ("be", 0, "snes-raw"),
        ("be", "be", "snes-raw"),
        ("be" * 257, "", "snes-raw"),
        ("b", "", "snes-raw"),
        ("BE", "", "snes-raw"),
        ("be 01", "", "snes-raw"),
        ("zz", "", "snes-raw"),
        ("be01be", "", "snes-raw"),
        ("00", "", "snes-raw"),
        ("1b", "", "snes-raw"),
        ("ff", "", "snes-raw"),
        ("be", "", "ds-raw"),
    ],
)
def test_order_capture_rejects_wrong_types_ids_duplicates_and_lengths(
    field: str, original: str | int, exported: str | int, platform: str
) -> None:
    with pytest.raises(SidecarError, match="sidecar"):
        validate_sidecar_entries((SidecarCapture(field, original, exported, "order"),), platform)


def test_capture_requires_valid_raw_snes_evidence() -> None:
    source = _source().ir
    assert len(capture_order(source)) == 1
    source.meta["checksum_valid"] = False
    assert capture_order(source) == ()
    source.meta["checksum_valid"] = True
    source.native["source"]["format_specific"].pop("inventory_validation")
    assert capture_order(source) == ()
    assert capture_order(patch(_source(), {0: 0xFF}).ir) == ()
    assert capture_order(save("ds-raw", 0).ir) == ()


def test_order_restoration_requires_existing_snes_bag_writes() -> None:
    source, exported, entries = _export("campaign")
    _, result = _returned_bag(source, exported, (), "campaign")
    capture = tuple(entry for entry in entries if entry.field == FULL_ORDER_FIELD)
    for plan in (
        ConversionPlan(meta=replace(result.plan.meta, target_format="ds-raw")),
        ConversionPlan(meta=result.plan.meta),
        replace(
            result.plan,
            writes=tuple(
                write
                for write in result.plan.writes
                if write.field != "canonical.inventory.native_items[0].count"
            ),
        ),
    ):
        restored = apply_sidecar_restoration(plan, source=exported.ir, entries=capture)
        assert restored.writes == plan.writes
        assert restored.sidecar_restorations[0].status == "not_written"


def test_empty_captured_bag_puts_all_acquired_items_in_returning_ds_order() -> None:
    source, exported, _ = _export("default")
    exported = patch(exported, {0x6FC: 3, 0x700: 2, 0x702: 8})
    entries = (SidecarCapture(ORDER_FIELD, "", "", "empty export"),)
    bag, _ = _returned_bag(source, exported, entries, "default")
    assert bag == [(3, 2), (2, 8), (0x5B, 3), (0xBE, 9), (0xBD, 4)]


def test_selling_every_ordinary_item_does_not_restore_captured_membership() -> None:
    source, exported, entries = _export("campaign")
    # Clear only the weapon, armor and consumable arrays used by the fixture.
    changes = dict.fromkeys((*range(0x6FC, 0x700), *range(0x8B8, 0x8BC), *range(0xB08, 0xB10)), 0)
    bag, _ = _returned_bag(source, patch(exported, changes), entries, "campaign")
    assert bag == []


def test_legacy_restoration_keeps_keys_opaque_ids_holes_and_write_ownership() -> None:
    source, exported, _ = _export("campaign")
    _, result = _returned_bag(source, exported, (), "campaign")
    writes = snes_bag_writes([(0xD6, 1), (1, 2), (0, 0), (0xFF, 8), (0xBE, 9)], set())
    # Include unrelated writes from the real plan to verify that they stay exact.
    unrelated = tuple(write for write in result.plan.writes if write.offset >= 0x200)
    plan = replace(result.plan, writes=(*writes, *unrelated))
    restored = apply_sidecar_restoration(
        plan,
        source=exported.ir,
        entries=(SidecarCapture(ORDER_FIELD, "be015bbd", "", "legacy"),),
    )
    assert restored.writes == (
        *snes_bag_writes([(0xD6, 1), (0xBE, 9), (0, 0), (0xFF, 8), (1, 2)], set()),
        *unrelated,
    )
