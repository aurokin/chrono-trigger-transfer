from __future__ import annotations

import pytest

from games.chrono_trigger.synthetic import ds_slot
from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    DecisionRequest,
    PatchWrite,
    PlanIssue,
    PlanMeta,
)
from saveconv.core.policies.capability_profiles import (
    CHRONO_TRIGGER_DS_DEFAULT,
    CapabilityProfile,
)
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters.ds import (
    CHECKSUM_OFFSET,
    CHECKSUM_SIZE,
    EPOCH_NAME_OFFSET,
    FILE_HEADER_MARKER_BYTES,
    FILE_HEADER_MARKER_OFFSET,
    MIN_FILE_SIZE,
    MONEY_OFFSET,
    NAME_OFFSET,
    NAME_STRIDE,
    NAME_TEXT_LENGTH,
    PARTY_EMPTY_SENTINEL,
    PARTY_OFFSET,
    SAVE_COUNT_OFFSET,
    SLOT_SIZE,
    DsSaveAdapter,
    ds_abs,
    write_ds_slot_checksum,
)
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.profiled import build_profiled_plan
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter, DsSlotWriterError


def _encode_ds_text(text: str) -> bytes:
    payload = text.encode("shift_jis")
    if len(payload) > NAME_TEXT_LENGTH:
        raise AssertionError("test fixture text exceeds DS text length")
    return payload + b"\x00" * (NAME_TEXT_LENGTH - len(payload))


def _make_slot(
    *,
    epoch_name: str = "Epoch",
    party: tuple[int, int, int] = (0, 1, 2),
    money: int = 0,
    save_count: int = 0,
    names: tuple[str, ...] | None = None,
) -> bytes:
    slot = ds_slot()
    slot[EPOCH_NAME_OFFSET : EPOCH_NAME_OFFSET + NAME_TEXT_LENGTH] = _encode_ds_text(epoch_name)
    slot[MONEY_OFFSET : MONEY_OFFSET + 4] = money.to_bytes(4, "little")
    slot[SAVE_COUNT_OFFSET : SAVE_COUNT_OFFSET + 4] = save_count.to_bytes(4, "little")
    slot[NAME_OFFSET + 10 : NAME_OFFSET + 16] = b"\xaa" * 6
    slot[NAME_OFFSET + NAME_STRIDE + 10 : NAME_OFFSET + NAME_STRIDE + 16] = b"\xbb" * 6
    slot[EPOCH_NAME_OFFSET + 10 : EPOCH_NAME_OFFSET + 16] = b"\xcc" * 6
    slot[PARTY_OFFSET : PARTY_OFFSET + 3] = bytes(party)
    default_names = names or (
        "Crono",
        "Marle",
        "Lucca",
        "Robo",
        "Frog",
        "Ayla",
        "Magus",
    )
    for index, name in enumerate(default_names):
        start = NAME_OFFSET + index * NAME_STRIDE
        slot[start : start + NAME_TEXT_LENGTH] = _encode_ds_text(name)
    return bytes(slot)


def _make_raw_file() -> bytes:
    raw = bytearray(MIN_FILE_SIZE + 4)
    raw[FILE_HEADER_MARKER_OFFSET : FILE_HEADER_MARKER_OFFSET + len(FILE_HEADER_MARKER_BYTES)] = (
        FILE_HEADER_MARKER_BYTES
    )
    slots = (
        _make_slot(money=111, save_count=1),
        _make_slot(
            epoch_name="Ship",
            party=(PARTY_EMPTY_SENTINEL, PARTY_EMPTY_SENTINEL, PARTY_EMPTY_SENTINEL),
            money=222,
            save_count=2,
            names=("A", "B", "C", "D", "E", "F", "G"),
        ),
        _make_slot(money=333, save_count=3),
    )
    for index, slot in enumerate(slots):
        start = ds_abs(index, 0)
        raw[start : start + SLOT_SIZE] = slot
    raw[-4:] = b"\xde\xad\xbe\xef"
    out = bytes(raw)
    for slot_index in range(3):
        out = write_ds_slot_checksum(out, slot_index)
    return out


def _make_source_ir() -> ChronoTriggerIr:
    return ChronoTriggerIr(
        meta={
            "game": "chrono-trigger",
            "source": {"format": "snes-raw", "slot": 0, "region": None},
            "parser_version": "v1",
            "checksum_valid": True,
            "warnings": [],
        },
        canonical={
            "names": {
                "characters": {
                    "Crono": "NOVA",
                    "Marle": "MIRA",
                    "Lucca": "LUNA",
                    "Robo": "BOLT",
                    "Frog": "GLEN",
                    "Ayla": "AYLA",
                    "Magus": "JANUS",
                },
                "epoch": "Wings",
            },
            "resources": {
                "gold": 987654,
                "save_count": 44,
                "silver_points": None,
                "cat_food": None,
            },
            "party": {"active": ["Crono", "Marle", "Lucca"]},
            "characters": {
                "Crono": {},
                "Marle": {},
                "Lucca": {},
                "Robo": {},
                "Frog": {},
                "Ayla": {},
                "Magus": {},
            },
            "inventory": {
                "native_items": [],
                "canonical_items": [],
                "mapping_ready": False,
            },
            "progress": {
                "timer": None,
                "world": None,
                "position": None,
                "story_state": None,
            },
        },
        native={
            "source": {
                "format_specific": {},
                "offsets": {},
                "raw_checksum": {"expected": 0, "actual": 0},
            },
            "target_templates": {},
        },
        confidence={
            "canonical.names": "confirmed",
            "canonical.party.active": "confirmed",
        },
        opaque={"notes": [], "unknown_regions": []},
    )


def _changed_offsets(before: bytes, after: bytes) -> set[int]:
    return {index for index, (lhs, rhs) in enumerate(zip(before, after, strict=True)) if lhs != rhs}


def test_ds_slot_writer_patches_one_slot_and_preserves_everything_else() -> None:
    template = bytearray(_make_raw_file())
    template[ds_abs(1, PARTY_OFFSET) : ds_abs(1, PARTY_OFFSET) + 3] = bytes((2, 1, 0))
    raw = write_ds_slot_checksum(bytes(template), 1)
    source = _make_source_ir()
    plan = build_profiled_plan(
        source=source,
        source_slot=0,
        target=DsSaveAdapter().extract_ir(DsSaveAdapter().parse(raw), 1),
        target_slot=1,
        profile=MINIMAL_DS_PROFILE,
        policy=compatible_policy(),
    )

    out = DsSlotWriter().apply_plan(raw, plan)
    reparsed = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(out), 1)
    changed_offsets = _changed_offsets(raw, out)
    target_base = ds_abs(1, 0)
    allowed_offsets: set[int] = {
        target_base + absolute
        for write in plan.writes
        for absolute in range(write.offset, write.offset + write.length)
    }
    allowed_offsets.update(
        target_base + absolute
        for absolute in range(CHECKSUM_OFFSET, CHECKSUM_OFFSET + CHECKSUM_SIZE)
    )

    assert reparsed.canonical["names"]["characters"]["Crono"] == "NOVA"
    assert reparsed.canonical["names"]["characters"]["Marle"] == "MIRA"
    assert reparsed.canonical["names"]["epoch"] == "Wings"
    assert reparsed.canonical["resources"]["gold"] == 987654
    assert reparsed.canonical["resources"]["save_count"] == 44
    assert reparsed.canonical["party"]["active"] == ["Crono", "Marle", "Lucca"]
    assert (
        out[ds_abs(0, 0) : ds_abs(0, 0) + SLOT_SIZE] == raw[ds_abs(0, 0) : ds_abs(0, 0) + SLOT_SIZE]
    )
    assert (
        out[ds_abs(2, 0) : ds_abs(2, 0) + SLOT_SIZE] == raw[ds_abs(2, 0) : ds_abs(2, 0) + SLOT_SIZE]
    )
    assert out[: ds_abs(0, 0)] == raw[: ds_abs(0, 0)]
    assert out[MIN_FILE_SIZE:] == raw[MIN_FILE_SIZE:]
    assert changed_offsets <= allowed_offsets
    assert out[ds_abs(1, NAME_OFFSET + 10) : ds_abs(1, NAME_OFFSET + 16)] == bytes(6)
    assert out[
        ds_abs(1, NAME_OFFSET + NAME_STRIDE + 10) : ds_abs(1, NAME_OFFSET + NAME_STRIDE + 16)
    ] == bytes(6)
    assert out[ds_abs(1, EPOCH_NAME_OFFSET + 10) : ds_abs(1, EPOCH_NAME_OFFSET + 16)] == bytes(6)
    assert (
        out[ds_abs(0, CHECKSUM_OFFSET) : ds_abs(0, CHECKSUM_OFFSET + CHECKSUM_SIZE)]
        == raw[ds_abs(0, CHECKSUM_OFFSET) : ds_abs(0, CHECKSUM_OFFSET + CHECKSUM_SIZE)]
    )
    assert (
        out[ds_abs(2, CHECKSUM_OFFSET) : ds_abs(2, CHECKSUM_OFFSET + CHECKSUM_SIZE)]
        == raw[ds_abs(2, CHECKSUM_OFFSET) : ds_abs(2, CHECKSUM_OFFSET + CHECKSUM_SIZE)]
    )


def test_ds_slot_writer_roundtrips_verified_full_roster_trio() -> None:
    template = bytearray(_make_raw_file())
    template[ds_abs(1, PARTY_OFFSET) : ds_abs(1, PARTY_OFFSET) + 3] = bytes((6, 5, 3))
    raw = write_ds_slot_checksum(bytes(template), 1)
    source = _make_source_ir()
    source.canonical["party"]["active"] = ["Robo", "Ayla", "Magus"]
    plan = build_profiled_plan(
        source=source,
        source_slot=0,
        target=DsSaveAdapter().extract_ir(DsSaveAdapter().parse(raw), 1),
        target_slot=1,
        profile=MINIMAL_DS_PROFILE,
        policy=compatible_policy(),
    )

    out = DsSlotWriter().apply_plan(raw, plan)
    reparsed = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(out), 1)

    assert reparsed.canonical["party"]["active"] == ["Robo", "Ayla", "Magus"]


def test_ds_slot_writer_is_noop_for_plan_without_writes() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        )
    )

    out = DsSlotWriter().apply_plan(raw, plan)

    assert out == raw


def test_ds_slot_writer_rejects_unresolved_plan() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        decision_requests=(
            DecisionRequest(
                decision_id="party.choice",
                field="canonical.party.active",
                reason="ambiguous",
                options=({"id": "preserve"},),
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "unresolved" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_invalid_u8_write_payload() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.party.active[0]",
                offset=PARTY_OFFSET,
                length=1,
                encoding="u8",
                planner="party",
                value_preview=999,
            ),
        ),
    )

    with pytest.raises(DsSlotWriterError, match="u8 write is out of range"):
        DsSlotWriter().apply_plan(raw, plan)


def test_ds_slot_writer_rejects_wrong_target_format() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="snes-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        )
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "target format" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_missing_target_slot() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=None,
        )
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "target_slot" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_out_of_range_target_slot() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=99,
        )
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "out of range" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_error_level_plan_issues() -> None:
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        issues=(
            PlanIssue(
                field_group="checkpoint",
                classification="blocked",
                severity="error",
                message="source checkpoint is not recognized",
            ),
            PlanIssue(
                field_group="inventory",
                field="canonical.inventory.items",
                classification="blocked",
                severity="error",
                message="source item has no target mapping",
            ),
            PlanIssue(
                field_group="progress",
                classification="preserve_target",
                severity="warning",
                message="target location retained",
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(b"", plan)
    except DsSlotWriterError as exc:
        assert str(exc) == (
            "cannot apply conversion plan with error-level issues: "
            "checkpoint: source checkpoint is not recognized; "
            "canonical.inventory.items: source item has no target mapping"
        )
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_checksum_invalid_target_slot_template() -> None:
    raw = bytearray(_make_raw_file())
    raw[ds_abs(1, MONEY_OFFSET)] ^= 0x01
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        )
    )

    try:
        DsSlotWriter().apply_plan(bytes(raw), plan)
    except DsSlotWriterError as exc:
        assert "checksum" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_preserves_invalid_non_target_slot_when_patching_valid_slot() -> None:
    raw = bytearray(_make_raw_file())
    raw[ds_abs(0, MONEY_OFFSET)] ^= 0x01
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        )
    )

    out = DsSlotWriter().apply_plan(bytes(raw), plan)

    assert out == bytes(raw)


def test_ds_slot_writer_rejects_checksum_writes_in_plan() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="native.source.raw_checksum",
                offset=CHECKSUM_OFFSET,
                length=4,
                encoding="u32le",
                planner="checksum",
                value_preview=123,
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "checksum" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_unsupported_write_space() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="other",
                field="canonical.resources.gold",
                offset=MONEY_OFFSET,
                length=4,
                encoding="u32le",
                planner="resources",
                value_preview=123,
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "write space" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_overlapping_writes() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.names.epoch",
                offset=EPOCH_NAME_OFFSET,
                length=10,
                encoding="shift_jis",
                planner="names",
                value_preview="Epoch",
            ),
            PatchWrite(
                space="slot",
                field="canonical.names.epoch.partial",
                offset=EPOCH_NAME_OFFSET + 5,
                length=4,
                encoding="shift_jis",
                planner="names",
                value_preview="Wing",
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "overlapping" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_out_of_bounds_write() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.names.epoch",
                offset=SLOT_SIZE - 2,
                length=4,
                encoding="shift_jis",
                planner="names",
                value_preview="AB",
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "out of bounds" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_unsupported_encoding() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.resources.gold",
                offset=MONEY_OFFSET,
                length=4,
                encoding="u64le",
                planner="resources",
                value_preview=123,
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "encoding" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_non_integer_u8_payload() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.party.active[0]",
                offset=PARTY_OFFSET,
                length=1,
                encoding="u8",
                planner="party",
                value_preview="Crono",
            ),
        ),
    )

    with pytest.raises(DsSlotWriterError, match="u8 write requires integer"):
        DsSlotWriter().apply_plan(raw, plan)


def test_ds_slot_writer_rejects_wrong_length_u8_payload() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.party.active[0]",
                offset=PARTY_OFFSET,
                length=2,
                encoding="u8",
                planner="party",
                value_preview=1,
            ),
        ),
    )

    with pytest.raises(DsSlotWriterError, match="length 1"):
        DsSlotWriter().apply_plan(raw, plan)


def test_ds_slot_writer_writes_u16le_fields() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="native.test.u16",
                offset=0x0200,
                length=2,
                encoding="u16le",
                planner="tests",
                value_preview=0x1234,
            ),
        ),
    )

    converted = DsSlotWriter().apply_plan(raw, plan)

    assert converted[ds_abs(1, 0x0200) : ds_abs(1, 0x0202)] == b"\x34\x12"


def test_ds_slot_writer_rejects_non_integer_u16le_payload() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="native.test.u16",
                offset=0x0200,
                length=2,
                encoding="u16le",
                planner="tests",
                value_preview="0x1234",
            ),
        ),
    )

    with pytest.raises(DsSlotWriterError, match="u16le write requires integer"):
        DsSlotWriter().apply_plan(raw, plan)


def test_ds_slot_writer_rejects_out_of_range_u16le_payload() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="native.test.u16",
                offset=0x0200,
                length=2,
                encoding="u16le",
                planner="tests",
                value_preview=0x1_0000,
            ),
        ),
    )

    with pytest.raises(DsSlotWriterError, match="u16le write is out of range"):
        DsSlotWriter().apply_plan(raw, plan)


def test_ds_slot_writer_rejects_wrong_length_u16le_payload() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="native.test.u16",
                offset=0x0200,
                length=4,
                encoding="u16le",
                planner="tests",
                value_preview=0x1234,
            ),
        ),
    )

    with pytest.raises(DsSlotWriterError, match="length 2"):
        DsSlotWriter().apply_plan(raw, plan)


def test_ds_slot_writer_rejects_overlong_shift_jis_text() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.names.epoch",
                offset=EPOCH_NAME_OFFSET,
                length=4,
                encoding="shift_jis",
                planner="names",
                value_preview="TOO-LONG",
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "exceeds field length" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_non_string_shift_jis_value() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.names.epoch",
                offset=EPOCH_NAME_OFFSET,
                length=10,
                encoding="shift_jis",
                planner="names",
                value_preview=123,
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "requires string" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_non_integer_u32_value() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.resources.gold",
                offset=MONEY_OFFSET,
                length=4,
                encoding="u32le",
                planner="resources",
                value_preview="123",
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "requires integer" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_boolean_u32_value() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.resources.gold",
                offset=MONEY_OFFSET,
                length=4,
                encoding="u32le",
                planner="resources",
                value_preview=True,
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "requires integer" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_out_of_range_u32_value() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.resources.gold",
                offset=MONEY_OFFSET,
                length=4,
                encoding="u32le",
                planner="resources",
                value_preview=-1,
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "out of range" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_wrong_u32_length() -> None:
    raw = _make_raw_file()
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.resources.gold",
                offset=MONEY_OFFSET,
                length=2,
                encoding="u32le",
                planner="resources",
                value_preview=1,
            ),
        ),
    )

    try:
        DsSlotWriter().apply_plan(raw, plan)
    except DsSlotWriterError as exc:
        assert "length 4" in str(exc)
    else:
        raise AssertionError("expected DsSlotWriterError")


def test_ds_slot_writer_rejects_invalid_template_header() -> None:
    raw = bytearray(_make_raw_file())
    raw[FILE_HEADER_MARKER_OFFSET] = 0
    plan = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile=MINIMAL_DS_PROFILE.profile_id,
            source_slot=0,
            target_slot=1,
        )
    )

    try:
        DsSlotWriter().apply_plan(bytes(raw), plan)
    except DsSlotWriterError as exc:
        assert "invalid DS target template" in str(exc)
    else:
        raise AssertionError("expected header validation failure")


def test_v2_end_to_end_writes_confirmed_fields_and_preserves_blocked_ones() -> None:
    """Partial v2 pipeline writes inventory while preserving unresolved world bytes."""

    from saveconv.games.chrono_trigger.adapters.ds import (
        CHAR_BASE_POWER_OFFSET,
        CHAR_EXP_OFFSET,
        CHAR_HP_OFFSET,
        CHAR_LEVEL_OFFSET,
        CHAR_WEAPON_OFFSET,
        CONSUMABLES_OFFSET,
        MAP_ID_OFFSET,
        STATUS_BLOCK_OFFSET,
        TIMER_MIRROR_OFFSET,
        TIMER_OFFSET,
        WEAPONS_OFFSET,
    )

    raw = _make_raw_file()
    raw_mutable = bytearray(raw)
    crono_block = ds_abs(1, STATUS_BLOCK_OFFSET)
    raw_mutable[crono_block + 0x18] = 0xAA
    raw_mutable[crono_block + 0x1A] = 0xBB
    raw_mutable[ds_abs(1, WEAPONS_OFFSET) : ds_abs(1, WEAPONS_OFFSET) + 4] = (0x0005).to_bytes(
        2, "little"
    ) + (2).to_bytes(2, "little")
    raw_mutable[ds_abs(1, CONSUMABLES_OFFSET) : ds_abs(1, CONSUMABLES_OFFSET) + 4] = (
        0x4001
    ).to_bytes(2, "little") + (3).to_bytes(2, "little")
    raw_mutable[ds_abs(1, CONSUMABLES_OFFSET + 4) : ds_abs(1, CONSUMABLES_OFFSET + 8)] = (
        0x4090
    ).to_bytes(2, "little") + (1).to_bytes(2, "little")
    raw = write_ds_slot_checksum(bytes(raw_mutable), 1)
    target_ir = DsSaveAdapter().extract_ir(DsSaveAdapter().parse(raw), 1)
    source = ChronoTriggerIr(
        meta={
            "game": "chrono-trigger",
            "source": {"format": "snes-raw", "slot": 0, "region": None},
            "parser_version": "v1",
            "checksum_valid": True,
            "warnings": [],
        },
        canonical={
            "names": {
                "characters": {
                    "Crono": "NOVA",
                    "Marle": "MIRA",
                    "Lucca": "LUNA",
                    "Robo": "BOLT",
                    "Frog": "GLEN",
                    "Ayla": "AYLA",
                    "Magus": "JANUS",
                },
                "epoch": "Wings",
            },
            "resources": {"gold": 9999, "save_count": 10, "silver_points": None, "cat_food": None},
            "party": {"active": ["Crono", "Marle", "Lucca"]},
            "characters": {
                "Crono": {
                    "level": 36,
                    "exp": 6882,
                    "next_level_exp": 123,
                    "current_hp": 262,
                    "max_hp": 262,
                    "stats": {
                        "base_power": 25,
                        "base_stamina": 31,
                        "base_speed": 12,
                        "base_magic": 10,
                        "base_hit": 24,
                        "base_evade": 15,
                        "current_power": 27,
                        "current_stamina": 31,
                        "current_speed": 12,
                        "current_magic": 10,
                        "current_hit": 24,
                        "current_evade": 49,
                    },
                    "equipment": {
                        "weapon": 0x0F,
                        "helmet": 0x7C,
                        "armor": 0x5B,
                        "accessory": 0x95,
                    },
                },
                "Marle": {"level": 38, "exp": 6524, "current_hp": 214, "max_hp": 214},
                "Lucca": {"level": 38, "exp": 6117, "current_hp": 235, "max_hp": 235},
                "Robo": {"level": 32, "exp": 5392, "current_hp": 295, "max_hp": 295},
                "Frog": {"level": 35, "exp": 5627, "current_hp": 244, "max_hp": 244},
                "Ayla": {"level": 38, "exp": 11520, "current_hp": 335, "max_hp": 335},
                "Magus": {"level": 84, "exp": 97780, "current_hp": 650, "max_hp": 650},
            },
            "inventory": {
                "native_items": [
                    {"snes_id": 0xBD, "count": 10},
                    {"snes_id": 0x01, "count": 1},
                ],
                "canonical_items": [],
                "mapping_ready": True,
            },
            "progress": {
                "timer": {"seconds": 23904},
                "world": {"map_id": 200},
                "position": {"x": 0x56, "y": 0x78},
                "story_state": None,
            },
        },
        native={
            "source": {
                "format_specific": {},
                "offsets": {},
                "raw_checksum": {"expected": 0, "actual": 0},
            },
            "target_templates": {},
        },
        confidence={
            "canonical.names": "confirmed",
            "canonical.party.active": "confirmed",
            "canonical.characters.level": "confirmed",
            "canonical.characters.exp": "confirmed",
            "canonical.characters.next_level_exp": "confirmed",
            "canonical.characters.current_hp": "confirmed",
            "canonical.characters.max_hp": "confirmed",
            "canonical.characters.current_mp": "confirmed",
            "canonical.characters.stats": "confirmed",
            "canonical.characters.equipment": "confirmed",
            "canonical.inventory": "confirmed",
            "canonical.progress.timer": "derived",
            "canonical.progress.world": "confirmed",
        },
        opaque={"notes": [], "unknown_regions": []},
    )
    plan = build_profiled_plan(
        source=source,
        source_slot=0,
        target=target_ir,
        target_slot=1,
        profile=CHRONO_TRIGGER_DS_DEFAULT,
        policy=compatible_policy(),
    )

    assert plan.blocked_field_groups == ()
    assert "inventory" in plan.owned_field_groups
    out = DsSlotWriter().apply_plan(raw, plan)

    # Character stats
    assert out[crono_block + CHAR_LEVEL_OFFSET] == 36
    assert (
        int.from_bytes(
            out[crono_block + CHAR_HP_OFFSET : crono_block + CHAR_HP_OFFSET + 2],
            "little",
        )
        == 262
    )
    assert out[crono_block + CHAR_BASE_POWER_OFFSET] == 25
    assert (
        int.from_bytes(
            out[crono_block + CHAR_WEAPON_OFFSET : crono_block + CHAR_WEAPON_OFFSET + 2],
            "little",
        )
        == 0x0F
    )
    assert out[crono_block + CHAR_EXP_OFFSET : crono_block + CHAR_EXP_OFFSET + 4] == (
        6882
    ).to_bytes(4, "little")
    assert out[crono_block + 0x18] == 0xAA
    assert out[crono_block + 0x1A] == 0xBB

    # Timer
    timer_abs = ds_abs(1, TIMER_OFFSET)
    mirror_abs = ds_abs(1, TIMER_MIRROR_OFFSET)
    assert int.from_bytes(out[timer_abs : timer_abs + 4], "little") == 23904
    assert int.from_bytes(out[mirror_abs : mirror_abs + 4], "little") == 23904

    # Map ID preserved
    map_abs = ds_abs(1, MAP_ID_OFFSET)
    assert out[map_abs : map_abs + 2] == raw[map_abs : map_abs + 2]

    _assert_v2_merged_inventory(out)

    # Untouched slots preserved
    assert (
        out[ds_abs(0, 0) : ds_abs(0, 0) + SLOT_SIZE] == raw[ds_abs(0, 0) : ds_abs(0, 0) + SLOT_SIZE]
    )
    assert (
        out[ds_abs(2, 0) : ds_abs(2, 0) + SLOT_SIZE] == raw[ds_abs(2, 0) : ds_abs(2, 0) + SLOT_SIZE]
    )


def _assert_v2_merged_inventory(out: bytes) -> None:
    from saveconv.games.chrono_trigger.adapters.ds import (
        CONSUMABLES_OFFSET,
        KEY_ITEMS_OFFSET,
        WEAPONS_OFFSET,
    )

    # Inventory merged
    cons_abs = ds_abs(1, CONSUMABLES_OFFSET)
    weap_abs = ds_abs(1, WEAPONS_OFFSET)
    key_abs = ds_abs(1, KEY_ITEMS_OFFSET)
    assert out[weap_abs : weap_abs + 4] == (
        (0x0005).to_bytes(2, "little") + (2).to_bytes(2, "little")
    )
    assert out[weap_abs + 4 : weap_abs + 8] == (
        (0x0001).to_bytes(2, "little") + (1).to_bytes(2, "little")
    )
    assert out[cons_abs : cons_abs + 4] == (
        (0x4001).to_bytes(2, "little") + (10).to_bytes(2, "little")
    )
    assert out[cons_abs + 4 : cons_abs + 8] == (
        (0x4090).to_bytes(2, "little") + (1).to_bytes(2, "little")
    )
    assert out[cons_abs + 8 : cons_abs + 12] == b"\x00\x00\x00\x00"
    assert out[key_abs : key_abs + 4] == b"\x00\x00\x00\x00"
    assert out[key_abs + 4 : key_abs + 8] == b"\x00\x00\x00\x00"


# Restricted ownership isolates writer and planner behavior from campaign admission.
MINIMAL_DS_PROFILE = CapabilityProfile(
    profile_id="test.minimal.ds", game="chrono-trigger", target_format="ds-raw",
    write_enabled_field_groups=frozenset({"names", "resources", "party"}),
    description="Restricted test ownership",
)
