from __future__ import annotations

from dataclasses import replace

import pytest

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    DecisionRequest,
    PatchWrite,
    PlanIssue,
    PlanMeta,
)
from saveconv.core.policies.capability_profiles import CHRONO_TRIGGER_SNES_DEFAULT
from saveconv.games.chrono_trigger.adapters.snes import (
    CHECKSUM_BASE,
    FILE_SIZE,
    GOLD_OFFSET,
    NAME_AREA_OFFSET,
    NAME_ENTRY_SIZE,
    PARTY_OFFSET,
    SAVE_COUNT_OFFSET,
    SLOT_SIZE,
    TIME_OFFSET,
    SnesSaveAdapter,
    write_snes_checksums,
)
from saveconv.games.chrono_trigger.writers.snes_slot_writer import (
    SnesSlotWriter,
    SnesSlotWriterError,
)


def _make_snes_slot(
    *,
    gold: int = 0,
    save_count: int = 0,
    party: tuple[int, int, int] = (0, 1, 2),
) -> bytes:
    slot = bytearray(SLOT_SIZE)
    slot[PARTY_OFFSET : PARTY_OFFSET + 3] = bytes(party)
    slot[SAVE_COUNT_OFFSET] = save_count
    slot[GOLD_OFFSET : GOLD_OFFSET + 3] = gold.to_bytes(3, "little")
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


def _make_raw_file() -> bytes:
    raw = bytearray(FILE_SIZE)
    raw[0:SLOT_SIZE] = _make_snes_slot(gold=111, save_count=1)
    raw[SLOT_SIZE : SLOT_SIZE * 2] = _make_snes_slot(gold=222, save_count=2)
    raw[SLOT_SIZE * 2 : SLOT_SIZE * 3] = _make_snes_slot(gold=333, save_count=3)
    return write_snes_checksums(bytes(raw))


def _make_plan() -> ConversionPlan:
    return ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="ds-raw",
            target_format="snes-raw",
            target_profile=CHRONO_TRIGGER_SNES_DEFAULT.profile_id,
            source_slot=0,
            target_slot=1,
        ),
        owned_field_groups=("names", "resources", "party", "progress"),
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.names.characters.Crono",
                offset=NAME_AREA_OFFSET,
                length=NAME_ENTRY_SIZE,
                encoding="snes_text",
                planner="names",
                value_preview="Crono",
            ),
            PatchWrite(
                space="slot",
                field="canonical.names.epoch",
                offset=NAME_AREA_OFFSET + 7 * NAME_ENTRY_SIZE,
                length=NAME_ENTRY_SIZE,
                encoding="snes_text",
                planner="names",
                value_preview="Epoch",
            ),
            PatchWrite(
                space="slot",
                field="canonical.resources.gold",
                offset=GOLD_OFFSET,
                length=3,
                encoding="u24le",
                planner="resources",
                value_preview=12345,
            ),
            PatchWrite(
                space="slot",
                field="canonical.resources.save_count",
                offset=SAVE_COUNT_OFFSET,
                length=1,
                encoding="u8",
                planner="resources",
                value_preview=7,
            ),
            PatchWrite(
                space="slot",
                field="canonical.party.active[0]",
                offset=PARTY_OFFSET,
                length=1,
                encoding="u8",
                planner="party",
                value_preview=0,
            ),
            PatchWrite(
                space="slot",
                field="canonical.party.active[1]",
                offset=PARTY_OFFSET + 1,
                length=1,
                encoding="u8",
                planner="party",
                value_preview=1,
            ),
            PatchWrite(
                space="slot",
                field="canonical.party.active[2]",
                offset=PARTY_OFFSET + 2,
                length=1,
                encoding="u8",
                planner="party",
                value_preview=2,
            ),
            PatchWrite(
                space="slot",
                field="canonical.progress.timer",
                offset=TIME_OFFSET,
                length=7,
                encoding="snes_timer",
                planner="progress",
                value_preview=3661,
            ),
        ),
    )


@pytest.mark.parametrize(
    "value,length,message",
    [
        (True, 2, "requires integer"),
        (-1, 2, "out of range"),
        (0x10000, 2, "out of range"),
        (1, 1, "must have length 2"),
    ],
)
def test_snes_writer_rejects_invalid_u16_writes(value: int, length: int, message: str) -> None:
    plan = ConversionPlan(
        meta=_make_plan().meta,
        writes=(
            PatchWrite(
                space="slot",
                field="canonical.characters.Crono.current_mp",
                offset=0x207,
                length=length,
                encoding="u16le",
                planner="characters",
                value_preview=value,
            ),
        ),
    )

    with pytest.raises(SnesSlotWriterError, match=message):
        SnesSlotWriter().apply_plan(_make_raw_file(), plan)


def _changed_offsets(before: bytes, after: bytes) -> set[int]:
    return {index for index, (lhs, rhs) in enumerate(zip(before, after, strict=True)) if lhs != rhs}


def test_snes_slot_writer_patches_one_slot_and_preserves_everything_else() -> None:
    raw = _make_raw_file()
    plan = _make_plan()

    out = SnesSlotWriter().apply_plan(raw, plan)
    reparsed = SnesSaveAdapter().extract_ir(SnesSaveAdapter().parse(out), 1)
    changed_offsets = _changed_offsets(raw, out)
    target_base = SLOT_SIZE
    allowed_offsets: set[int] = {
        target_base + absolute
        for write in plan.writes
        for absolute in range(write.offset, write.offset + write.length)
    }
    allowed_offsets.update(range(CHECKSUM_BASE + 2, CHECKSUM_BASE + 4))

    assert reparsed.canonical["names"]["characters"]["Crono"] == "Crono"
    assert reparsed.canonical["names"]["epoch"] == "Epoch"
    assert reparsed.canonical["resources"]["gold"] == 12345
    assert reparsed.canonical["resources"]["save_count"] == 7
    assert reparsed.canonical["party"]["active"] == ["Crono", "Marle", "Lucca"]
    assert reparsed.canonical["progress"]["timer"] == {"seconds": 3661}
    assert out[0:SLOT_SIZE] == raw[0:SLOT_SIZE]
    assert out[SLOT_SIZE * 2 : SLOT_SIZE * 3] == raw[SLOT_SIZE * 2 : SLOT_SIZE * 3]
    assert changed_offsets <= allowed_offsets


def test_snes_slot_writer_rejects_invalid_templates_and_plans() -> None:
    writer = SnesSlotWriter()
    raw = bytearray(_make_raw_file())
    raw[CHECKSUM_BASE + 2] ^= 0xFF
    with pytest.raises(SnesSlotWriterError, match="checksum-valid"):
        writer.validate_template(bytes(raw), target_slot=1)
    with pytest.raises(SnesSlotWriterError, match="invalid SNES target template"):
        writer.validate_template(_make_raw_file(), target_slot=9)

    wrong_format = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="ds-raw",
            target_format="ds-raw",
            target_profile="bad",
            target_slot=1,
        )
    )
    with pytest.raises(SnesSlotWriterError, match="target format"):
        writer.apply_plan(_make_raw_file(), wrong_format)

    unresolved = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="ds-raw",
            target_format="snes-raw",
            target_profile="bad",
            target_slot=1,
        ),
        decision_requests=(
            DecisionRequest(
                decision_id="x",
                field="canonical.names.characters.Crono",
                reason="x",
                options=(),
            ),
        ),
    )
    with pytest.raises(SnesSlotWriterError, match="unresolved"):
        writer.apply_plan(_make_raw_file(), unresolved)

    error_issue = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="ds-raw",
            target_format="snes-raw",
            target_profile="bad",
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
    with pytest.raises(SnesSlotWriterError, match="error-level issues") as exc_info:
        writer.apply_plan(b"", error_issue)
    assert str(exc_info.value) == (
        "cannot apply conversion plan with error-level issues: "
        "checkpoint: source checkpoint is not recognized; "
        "canonical.inventory.items: source item has no target mapping"
    )

    missing_target_slot = ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="ds-raw",
            target_format="snes-raw",
            target_profile="bad",
            target_slot=None,
        ),
    )
    with pytest.raises(SnesSlotWriterError, match=r"plan\.meta\.target_slot"):
        writer.apply_plan(_make_raw_file(), missing_target_slot)


def test_snes_slot_writer_rejects_bad_write_shapes_and_values() -> None:
    writer = SnesSlotWriter()
    meta = PlanMeta(
        game="chrono-trigger",
        source_format="ds-raw",
        target_format="snes-raw",
        target_profile=CHRONO_TRIGGER_SNES_DEFAULT.profile_id,
        target_slot=1,
    )
    with pytest.raises(SnesSlotWriterError, match="unsupported write space"):
        writer.apply_plan(
            _make_raw_file(),
            ConversionPlan(
                meta=meta,
                writes=(
                    PatchWrite(
                        space="other",
                        field="x",
                        offset=0,
                        length=1,
                        encoding="u8",
                        planner="x",
                        value_preview=1,
                    ),
                ),
            ),
        )

    with pytest.raises(SnesSlotWriterError, match="out of bounds"):
        writer.apply_plan(
            _make_raw_file(),
            ConversionPlan(
                meta=meta,
                writes=(
                    PatchWrite(
                        space="slot",
                        field="x",
                        offset=SLOT_SIZE - 1,
                        length=2,
                        encoding="u8",
                        planner="x",
                        value_preview=1,
                    ),
                ),
            ),
        )

    with pytest.raises(SnesSlotWriterError, match="overlapping slot writes"):
        writer.apply_plan(
            _make_raw_file(),
            ConversionPlan(
                meta=meta,
                writes=(
                    PatchWrite(
                        space="slot",
                        field="a",
                        offset=0,
                        length=3,
                        encoding="u24le",
                        planner="a",
                        value_preview=1,
                    ),
                    PatchWrite(
                        space="slot",
                        field="b",
                        offset=2,
                        length=3,
                        encoding="u24le",
                        planner="b",
                        value_preview=2,
                    ),
                ),
            ),
        )

    with pytest.raises(SnesSlotWriterError, match="requires string value"):
        writer.apply_plan(
            _make_raw_file(),
            ConversionPlan(
                meta=meta,
                writes=(
                    PatchWrite(
                        space="slot",
                        field="canonical.names.characters.Crono",
                        offset=NAME_AREA_OFFSET,
                        length=NAME_ENTRY_SIZE,
                        encoding="snes_text",
                        planner="names",
                        value_preview=1,
                    ),
                ),
            ),
        )

    with pytest.raises(SnesSlotWriterError, match="must have length 6"):
        writer.apply_plan(
            _make_raw_file(),
            ConversionPlan(
                meta=meta,
                writes=(
                    PatchWrite(
                        space="slot",
                        field="canonical.names.characters.Crono",
                        offset=NAME_AREA_OFFSET,
                        length=NAME_ENTRY_SIZE - 1,
                        encoding="snes_text",
                        planner="names",
                        value_preview="Crono",
                    ),
                ),
            ),
        )

    with pytest.raises(SnesSlotWriterError, match="unsupported SNES slot write encoding"):
        writer.apply_plan(
            _make_raw_file(),
            ConversionPlan(
                meta=meta,
                writes=(
                    PatchWrite(
                        space="slot",
                        field="x",
                        offset=0,
                        length=1,
                        encoding="u32le",
                        planner="x",
                        value_preview=1,
                    ),
                ),
            ),
        )

    with pytest.raises(SnesSlotWriterError, match="requires integer value"):
        writer.apply_plan(
            _make_raw_file(),
            ConversionPlan(
                meta=meta,
                writes=(
                    PatchWrite(
                        space="slot",
                        field="canonical.resources.save_count",
                        offset=SAVE_COUNT_OFFSET,
                        length=1,
                        encoding="u8",
                        planner="resources",
                        value_preview="7",
                    ),
                ),
            ),
        )

    with pytest.raises(SnesSlotWriterError, match="out of range"):
        writer.apply_plan(
            _make_raw_file(),
            ConversionPlan(
                meta=meta,
                writes=(
                    PatchWrite(
                        space="slot",
                        field="canonical.resources.save_count",
                        offset=SAVE_COUNT_OFFSET,
                        length=1,
                        encoding="u8",
                        planner="resources",
                        value_preview=0x100,
                    ),
                ),
            ),
        )

    with pytest.raises(SnesSlotWriterError, match="must have length 1"):
        writer.apply_plan(
            _make_raw_file(),
            ConversionPlan(
                meta=meta,
                writes=(
                    PatchWrite(
                        space="slot",
                        field="canonical.resources.save_count",
                        offset=SAVE_COUNT_OFFSET,
                        length=2,
                        encoding="u8",
                        planner="resources",
                        value_preview=7,
                    ),
                ),
            ),
        )

    with pytest.raises(SnesSlotWriterError, match="requires integer value"):
        writer.apply_plan(
            _make_raw_file(),
            ConversionPlan(
                meta=meta,
                writes=(
                    PatchWrite(
                        space="slot",
                        field="canonical.resources.gold",
                        offset=GOLD_OFFSET,
                        length=3,
                        encoding="u24le",
                        planner="resources",
                        value_preview="12345",
                    ),
                ),
            ),
        )

    with pytest.raises(SnesSlotWriterError, match="out of range"):
        writer.apply_plan(
            _make_raw_file(),
            ConversionPlan(
                meta=meta,
                writes=(
                    PatchWrite(
                        space="slot",
                        field="canonical.resources.gold",
                        offset=GOLD_OFFSET,
                        length=3,
                        encoding="u24le",
                        planner="resources",
                        value_preview=0x1000000,
                    ),
                ),
            ),
        )

    with pytest.raises(SnesSlotWriterError, match="must have length 3"):
        writer.apply_plan(
            _make_raw_file(),
            ConversionPlan(
                meta=meta,
                writes=(
                    PatchWrite(
                        space="slot",
                        field="canonical.resources.gold",
                        offset=GOLD_OFFSET,
                        length=2,
                        encoding="u24le",
                        planner="resources",
                        value_preview=12345,
                    ),
                ),
            ),
        )

    with pytest.raises(SnesSlotWriterError, match="unsupported SNES name character"):
        writer.apply_plan(
            _make_raw_file(),
            ConversionPlan(
                meta=meta,
                writes=(
                    PatchWrite(
                        space="slot",
                        field="canonical.names.characters.Crono",
                        offset=NAME_AREA_OFFSET,
                        length=NAME_ENTRY_SIZE,
                        encoding="snes_text",
                        planner="names",
                        value_preview="☃bad☃",
                    ),
                ),
            ),
        )

    with pytest.raises(SnesSlotWriterError, match="requires integer value"):
        writer.apply_plan(
            _make_raw_file(),
            ConversionPlan(
                meta=meta,
                writes=(
                    PatchWrite(
                        space="slot",
                        field="canonical.progress.timer",
                        offset=TIME_OFFSET,
                        length=7,
                        encoding="snes_timer",
                        planner="progress",
                        value_preview="3661",
                    ),
                ),
            ),
        )

    with pytest.raises(SnesSlotWriterError, match="must have length 7"):
        writer.apply_plan(
            _make_raw_file(),
            ConversionPlan(
                meta=meta,
                writes=(
                    PatchWrite(
                        space="slot",
                        field="canonical.progress.timer",
                        offset=TIME_OFFSET,
                        length=5,
                        encoding="snes_timer",
                        planner="progress",
                        value_preview=3661,
                    ),
                ),
            ),
        )

    with pytest.raises(SnesSlotWriterError, match="SNES timer seconds are out of range"):
        writer.apply_plan(
            _make_raw_file(),
            ConversionPlan(
                meta=meta,
                writes=(
                    PatchWrite(
                        space="slot",
                        field="canonical.progress.timer",
                        offset=TIME_OFFSET,
                        length=7,
                        encoding="snes_timer",
                        planner="progress",
                        value_preview=100 * 3600,
                    ),
                ),
            ),
        )


def test_a_name_that_already_reads_as_the_planned_text_keeps_its_bytes() -> None:
    """SNES blanks 0xFF (backspace) and 0xEF (space) read the same; a returning save keeps
    its own spelling instead of the encoder's 0xEF."""

    raw = bytearray(_make_raw_file())
    lucca = SLOT_SIZE + NAME_AREA_OFFSET + 2 * NAME_ENTRY_SIZE
    original = bytes((0xFF, 0xFF, 0xFF, 0xBC, 0xBA, 0x00))
    raw[lucca : lucca + NAME_ENTRY_SIZE] = original
    template = write_snes_checksums(bytes(raw))
    write = PatchWrite(
        space="slot",
        field="canonical.names.characters.Lucca",
        offset=NAME_AREA_OFFSET + 2 * NAME_ENTRY_SIZE,
        length=NAME_ENTRY_SIZE,
        encoding="snes_text",
        planner="names",
        value_preview="   ca",
    )

    def apply(name: str) -> bytes:
        plan = replace(_make_plan(), writes=(replace(write, value_preview=name),))
        return SnesSlotWriter().apply_plan(template, plan)[lucca : lucca + NAME_ENTRY_SIZE]

    assert apply("   ca") == original
    assert apply("Luc") == bytes((0xAB, 0xCE, 0xBC, 0, 0, 0))
