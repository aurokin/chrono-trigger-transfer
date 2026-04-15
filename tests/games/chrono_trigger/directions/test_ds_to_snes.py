from __future__ import annotations

from pathlib import Path

import pytest

from saveconv.core.errors import SaveconvError
from saveconv.core.plans.conversion_plan import ConversionPlan, DecisionRequest, PlanMeta
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters.ds import (
    FILE_HEADER_MARKER_BYTES,
    FILE_HEADER_MARKER_OFFSET,
    MIN_FILE_SIZE,
    SLOT_BASE,
    SLOT_SIZE,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    FILE_SIZE as SNES_FILE_SIZE,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    SLOT_SIZE as SNES_SLOT_SIZE,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    write_snes_checksums,
)
from saveconv.games.chrono_trigger.directions.ds_to_snes import (
    DsToSnesDirection,
    available_target_profiles,
    build_changed_ranges,
    get_default_target_profile,
    get_target_profile,
    get_write_target_profile,
)


def _make_ds_slot() -> bytes:
    slot = bytearray(SLOT_SIZE)
    slot[0x027A] = 9
    slot[0x0287] = 1
    slot[0x0D08 : 0x0D08 + 10] = b"Epoch\x00\x00\x00\x00\x00"
    slot[0x0D38 : 0x0D38 + 3] = b"\x00\x01\x02"
    slot[0x0D44 : 0x0D44 + 4] = (12345).to_bytes(4, "little")
    slot[0x0D48 : 0x0D48 + 4] = (7).to_bytes(4, "little")
    names = ("Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus")
    for index, name in enumerate(names):
        start = 0x0C98 + index * 16
        slot[start : start + 10] = name.encode("shift_jis") + b"\x00" * (10 - len(name))
    return bytes(slot)


def _write_ds_raw_fixture(path: Path) -> None:
    raw = bytearray(MIN_FILE_SIZE)
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    for slot_index in range(3):
        start = SLOT_BASE + slot_index * SLOT_SIZE
        raw[start : start + SLOT_SIZE] = _make_ds_slot()
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    path.write_bytes(out)


def _write_snes_fixture(path: Path) -> None:
    raw = bytearray(SNES_FILE_SIZE)
    path.write_bytes(write_snes_checksums(bytes(raw)))


def test_get_default_target_profile_returns_reverse_report_profile() -> None:
    profile = get_default_target_profile()

    assert profile.profile_id == "chrono_trigger.snes.report_v1"
    assert [profile.profile_id for profile in available_target_profiles()] == [
        "chrono_trigger.snes.default",
        "chrono_trigger.snes.safe_v1",
        "chrono_trigger.snes.report_v1",
    ]
    assert get_write_target_profile().profile_id == "chrono_trigger.snes.default"
    assert get_write_target_profile("chrono_trigger.snes.safe_v1").profile_id == (
        "chrono_trigger.snes.safe_v1"
    )


def test_build_plan_from_bytes_owns_reverse_mvp_and_blocks_other_groups(
    tmp_path: Path,
) -> None:
    raw_path = tmp_path / "fixture.sav"
    _write_ds_raw_fixture(raw_path)

    plan = DsToSnesDirection().build_plan_from_bytes(
        source_bytes=raw_path.read_bytes(),
        source_slot=0,
        profile=get_default_target_profile(),
        policy=compatible_policy(),
    )

    assert plan.meta.target_format == "snes-raw"
    assert plan.meta.target_profile == "chrono_trigger.snes.report_v1"
    assert plan.owned_field_groups == ("names", "resources", "party", "progress")
    assert [item.group for item in plan.blocked_field_groups] == [
        "characters",
        "inventory",
    ]
    assert any(write.field == "canonical.names.epoch" for write in plan.writes)
    assert any(write.field == "canonical.resources.gold" for write in plan.writes)
    assert any(write.field == "canonical.party.active[0]" for write in plan.writes)
    assert any(write.field == "canonical.progress.timer" for write in plan.writes)


def test_build_report_from_bytes_marks_losses_and_blocked_groups(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    _write_ds_raw_fixture(raw_path)

    execution = DsToSnesDirection().build_report_from_bytes(
        source_bytes=raw_path.read_bytes(),
        source_slot=0,
        profile=get_default_target_profile(),
        policy=compatible_policy(),
    )

    assert execution.report.status == "warning"
    assert [loss.field for loss in execution.report.losses] == ["canonical.resources.cat_food"]
    assert [issue.field for issue in execution.report.issues if issue.field is not None] == [
        "canonical.resources.silver_points",
        "canonical.resources.cat_food",
        "canonical.progress.world",
        "canonical.progress.position",
        "canonical.characters",
        "canonical.inventory.canonical_items",
        "canonical.inventory.native_items",
    ]
    assert execution.report.outcome_summary == {
        "transferred": ["names", "resources", "party", "progress"],
        "preserved": [],
        "blocked": ["characters", "inventory"],
        "preservation_posture": {
            "source_absent": [],
            "unresolved_mapping": [],
            "archive_exhausted": [],
            "blocked_on_new_evidence": [],
        },
        "resolution_status": "resolved",
        "continuation_status": "unknown",
    }
    assert execution.report.sidecar_recommendation == {
        "recommended": True,
        "filename_suffix": ".saveconv.sidecar.json",
        "payload_keys": ["losses", "issues"],
    }


def test_execute_conversion_writes_one_snes_slot_and_diff_summary(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    template_path = tmp_path / "template.srm"
    _write_ds_raw_fixture(raw_path)
    _write_snes_fixture(template_path)

    execution = DsToSnesDirection().execute_conversion(
        source_bytes=raw_path.read_bytes(),
        source_slot=0,
        target_bytes=template_path.read_bytes(),
        target_slot=1,
        profile=get_write_target_profile(),
        policy=compatible_policy(),
    )

    assert execution.output_bytes is not None
    assert execution.report.byte_diff_summary is not None
    assert execution.report.byte_diff_summary["comparison_space"] == "raw"
    changed_ranges = execution.report.byte_diff_summary["changed_ranges"]
    assert changed_ranges != []
    assert execution.report.outcome_summary == {
        "transferred": ["names", "resources", "party", "progress"],
        "preserved": [],
        "blocked": ["characters", "inventory"],
        "preservation_posture": {
            "source_absent": [],
            "unresolved_mapping": [],
            "archive_exhausted": [],
            "blocked_on_new_evidence": [],
        },
        "resolution_status": "resolved",
        "continuation_status": "unknown",
    }
    assert execution.output_bytes[0:SNES_SLOT_SIZE] == template_path.read_bytes()[0:SNES_SLOT_SIZE]
    assert execution.output_bytes[
        SNES_SLOT_SIZE * 2 : SNES_SLOT_SIZE * 3
    ] == template_path.read_bytes()[SNES_SLOT_SIZE * 2 : SNES_SLOT_SIZE * 3]


def test_execute_conversion_rejects_invalid_target_checksum(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    template_path = tmp_path / "template.srm"
    _write_ds_raw_fixture(raw_path)
    _write_snes_fixture(template_path)
    raw = bytearray(template_path.read_bytes())
    raw[SNES_SLOT_SIZE * 2] ^= 0xFF
    template_path.write_bytes(bytes(raw))

    with pytest.raises(SaveconvError, match="checksum-valid"):
        DsToSnesDirection().execute_conversion(
            source_bytes=raw_path.read_bytes(),
            source_slot=0,
            target_bytes=template_path.read_bytes(),
            target_slot=1,
            profile=get_write_target_profile(),
            policy=compatible_policy(),
        )


def test_build_plan_from_bytes_rejects_invalid_source_checksum(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    _write_ds_raw_fixture(raw_path)
    raw = bytearray(raw_path.read_bytes())
    raw[SLOT_BASE + 0x0D44] ^= 0xFF
    raw_path.write_bytes(bytes(raw))

    with pytest.raises(SaveconvError, match="selected DS source slot checksum is invalid"):
        DsToSnesDirection().build_plan_from_bytes(
            source_bytes=raw_path.read_bytes(),
            source_slot=0,
            profile=get_default_target_profile(),
            policy=compatible_policy(),
        )


def test_get_target_profile_rejects_unknown_profiles(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with pytest.raises(SaveconvError, match="unknown target profile"):
        get_target_profile("missing")

    monkeypatch.setattr(
        "saveconv.games.chrono_trigger.directions.ds_to_snes.available_target_profiles",
        lambda: (),
    )
    with pytest.raises(SaveconvError, match="unknown default target profile"):
        get_target_profile()

    with pytest.raises(SaveconvError, match="unknown target profile"):
        get_write_target_profile("missing")

    monkeypatch.setattr(
        "saveconv.games.chrono_trigger.directions.ds_to_snes.available_target_profiles",
        lambda: (),
    )
    with pytest.raises(SaveconvError, match="unknown default target profile"):
        get_write_target_profile()


def test_build_plan_rejects_non_ir_source() -> None:
    with pytest.raises(TypeError, match="ChronoTriggerIr source"):
        DsToSnesDirection().build_plan(
            source=object(),
            source_slot=0,
            target=None,
            target_slot=1,
            profile=get_default_target_profile(),
            policy=compatible_policy(),
        )


def test_build_changed_ranges_returns_empty_for_identical_bytes() -> None:
    assert build_changed_ranges(b"\x00\x01", b"\x00\x01") == ()


def test_execute_conversion_rejects_unresolved_reverse_plan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw_path = tmp_path / "fixture.sav"
    template_path = tmp_path / "template.srm"
    _write_ds_raw_fixture(raw_path)
    _write_snes_fixture(template_path)

    unresolved = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="ds-raw",
            target_format="snes-raw",
            target_profile="chrono_trigger.snes.default",
            source_slot=0,
            target_slot=1,
        ),
        decision_requests=(
            DecisionRequest(
                decision_id="confirm.reverse.surface",
                field="canonical.progress.timer",
                reason="test",
                options=(),
            ),
        ),
    )

    def _resolve_to_unresolved_plan(*_args: object, **_kwargs: object) -> ConversionPlan:
        return unresolved

    monkeypatch.setattr(
        "saveconv.games.chrono_trigger.directions.ds_to_snes.resolve_conversion_plan",
        _resolve_to_unresolved_plan,
    )

    with pytest.raises(SaveconvError, match="cannot execute unresolved conversion plan"):
        DsToSnesDirection().execute_conversion(
            source_bytes=raw_path.read_bytes(),
            source_slot=0,
            target_bytes=template_path.read_bytes(),
            target_slot=1,
            profile=get_write_target_profile(),
            policy=compatible_policy(),
        )


def test_execute_protocol_wrapper_requires_slots_and_returns_bytes(tmp_path: Path) -> None:
    raw_path = tmp_path / "fixture.sav"
    template_path = tmp_path / "template.srm"
    _write_ds_raw_fixture(raw_path)
    _write_snes_fixture(template_path)
    direction = DsToSnesDirection()

    with pytest.raises(SaveconvError, match="requires explicit source and target slots"):
        direction.execute(
            source_bytes=raw_path.read_bytes(),
            source_slot=None,
            target_bytes=template_path.read_bytes(),
            target_slot=1,
            profile=get_write_target_profile(),
            policy=compatible_policy(),
        )

    output_bytes, report = direction.execute(
        source_bytes=raw_path.read_bytes(),
        source_slot=0,
        target_bytes=template_path.read_bytes(),
        target_slot=1,
        profile=get_write_target_profile(),
        policy=compatible_policy(),
    )

    assert isinstance(output_bytes, bytes)
    assert report.outcome_summary is not None
