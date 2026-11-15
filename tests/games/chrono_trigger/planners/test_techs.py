from __future__ import annotations

from typing import Literal

import pytest

from games.chrono_trigger.synthetic import initialize_save
from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanIssue,
    PlanLoss,
    PlanMeta,
    PreservedTargetFeature,
)
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.techs import (
    TECH_PRESERVATION_REASONS,
    TechPreservedFeature,
    emit_tech_state,
)
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter
from saveconv.games.chrono_trigger.writers.snes_slot_writer import SnesSlotWriter


def _fixture(fmt: str, *, source: bool) -> tuple[bytes, ChronoTriggerIr]:
    if fmt == "ds-raw":
        adapter = ds
        raw = bytearray([0xA5]) * ds.MIN_FILE_SIZE
        initialize_save(raw, "ds-raw")
        raw[4 : 4 + len(ds.FILE_HEADER_MARKER_BYTES)] = ds.FILE_HEADER_MARKER_BYTES
        slot, base, stride, width = 0x28, 0x45C, 0x60, 4
    else:
        adapter = snes
        raw = bytearray([0xA5]) * snes.FILE_SIZE
        slot, base, stride, width = 0, 0x200, 0x50, 3
    counts = [1, 2, 3, 4, 5, 6, 8] if source else [0] * 7
    raw[slot + adapter.TECH_COUNTS_OFFSET : slot + adapter.TECH_COUNTS_OFFSET + 7] = bytes(counts)
    raw[slot + adapter.TECH_SINGLE_MASKS_OFFSET : slot + adapter.TECH_SINGLE_MASKS_OFFSET + 7] = (
        bytes((0xFF << (8 - count)) & 0xFF for count in counts)
    )
    for index in range(15):
        raw[slot + adapter.TECH_DUAL_MASKS_OFFSET + index] = (
            (0xA0, 0x40, 0)[index % 3] | 7 if source else 0xFB
        )
        raw[slot + adapter.TECH_TRIPLE_MASKS_OFFSET + index] = (
            (0x80 if index % 2 == 0 else 0) | 3 if source else 0xD5
        )
    # Equal grant bits; only the template sets the opaque high bit, which must survive.
    raw[slot + adapter.MAGIC_ACCESS_OFFSET] = 0x53 if source else 0xD3
    for index in range(7):
        char = slot + base + index * stride
        total = 1_234_567 + index if source else 0
        remaining = 321 + index if source else 0
        raw[char + adapter.CHAR_TOTAL_TP_OFFSET : char + adapter.CHAR_TOTAL_TP_OFFSET + width] = (
            total.to_bytes(width, "little")
        )
        raw[
            char + adapter.CHAR_NEXT_TECH_TP_OFFSET : char + adapter.CHAR_NEXT_TECH_TP_OFFSET + 2
        ] = remaining.to_bytes(2, "little")
    if fmt == "ds-raw":
        data = ds.write_ds_slot_checksum(bytes(raw), 0)
        reader = ds.DsSaveAdapter()
        return data, reader.extract_ir(reader.parse(data), 0)
    else:
        data = snes.write_snes_checksums(bytes(raw))
        snes_reader = snes.SnesSaveAdapter()
        return data, snes_reader.extract_ir(snes_reader.parse(data), 0)


def _plan(
    source: ChronoTriggerIr,
    target: ChronoTriggerIr,
    *,
    safe: bool = True,
    magic_follows_story: bool = False,
) -> ConversionPlan:
    writes: list[PatchWrite] = []
    issues: list[PlanIssue] = []
    losses: list[PlanLoss] = []
    preserved: list[PreservedTargetFeature] = []
    fmt = target.meta["source"]["format"]
    emit_tech_state(
        source=source,
        target=target,
        target_format=fmt,
        loadouts_safe=safe,
        writes=writes,
        issues=issues,
        losses=losses,
        preserved=preserved,
        magic_follows_story=magic_follows_story,
    )
    return ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format=source.meta["source"]["format"],
            target_format=fmt,
            target_profile="tech-test",
            source_slot=0,
            target_slot=0,
        ),
        owned_field_groups=("characters",),
        writes=tuple(writes),
        issues=tuple(issues),
        losses=tuple(losses),
        preserved_target_features=tuple(preserved),
    )


@pytest.mark.parametrize(
    "source_format,target_format",
    [
        ("snes-raw", "ds-raw"),
        ("ds-raw", "snes-raw"),
    ],
)
def test_tech_state_writes_shared_bits_and_preserves_all_other_bytes(
    source_format: str,
    target_format: str,
) -> None:
    _, source = _fixture(source_format, source=True)
    template, target = _fixture(target_format, source=False)
    plan = _plan(source, target)
    assert not plan.issues
    if target_format == "ds-raw":
        output = DsSlotWriter().apply_plan(template, plan)
        reader = ds.DsSaveAdapter()
        result = reader.extract_ir(reader.parse(output), 0)
        base, checksum_bytes = 0x28, set(range(0x28, 0x2C))
    else:
        output = SnesSlotWriter().apply_plan(template, plan)
        snes_reader = snes.SnesSaveAdapter()
        result = snes_reader.extract_ir(snes_reader.parse(output), 0)
        base, checksum_bytes = 0, set(range(0x1FF0, 0x2000))
    techs = result.canonical.get("techs")
    source_techs = source.canonical.get("techs")
    assert techs is not None and source_techs is not None
    assert techs["counts"] == source_techs["counts"]
    assert techs["single_masks"] == source_techs["single_masks"]
    assert techs["dual_masks"] == [0xBB, 0x5B, 0x1B] * 5
    assert techs["triple_masks"] == [0xD5 if index % 2 == 0 else 0x55 for index in range(15)]
    assert techs["magic_access_mask"] == 0xD3
    assert result.canonical["characters"]["Crono"].get("total_tp") == 1_234_567
    assert result.canonical["characters"]["Crono"].get("next_tech_tp") == 321
    assert result.canonical["characters"]["Magus"].get("total_tp") == 1_234_573
    changed = {
        index for index, (old, new) in enumerate(zip(template, output, strict=True)) if old != new
    }
    owned = {base + write.offset + byte for write in plan.writes for byte in range(write.length)}
    assert changed <= owned | checksum_bytes


def test_rejected_loadout_preserves_entire_coupled_tech_state() -> None:
    _, source = _fixture("snes-raw", source=True)
    _, target = _fixture("ds-raw", source=False)
    plan = _plan(source, target, safe=False)
    assert not plan.writes
    assert plan.preserved_target_features[0].field == "canonical.techs"
    assert "loadout" in plan.issues[0].message
    assert {loss.field for loss in plan.losses} == {
        *(
            f"canonical.techs.{field}"
            for field in (
                "counts",
                "single_masks",
                "dual_masks",
                "triple_masks",
            )
        ),
        *(
            f"canonical.characters.{name}.{field}"
            for name in snes.CHARACTER_NAMES
            for field in ("total_tp", "next_tech_tp")
        ),
    }
    crono_total = next(loss for loss in plan.losses if loss.field.endswith("Crono.total_tp"))
    assert crono_total.source_value == 1_234_567
    assert crono_total.written_value == 0


def test_differing_magic_access_preserves_the_whole_tech_unit() -> None:
    # A post-Spekkio source onto a pre-Spekkio template must not grant magic early.
    _, source = _fixture("snes-raw", source=True)
    _, target = _fixture("ds-raw", source=False)
    target_techs = target.canonical.get("techs")
    assert target_techs is not None
    target_techs["magic_access_mask"] = 0x80
    plan = _plan(source, target)
    assert not plan.writes
    assert plan.preserved_target_features[0].field == "canonical.techs"
    assert "magic access differs" in plan.issues[0].message
    magic = next(loss for loss in plan.losses if loss.field.endswith("magic_access_mask"))
    assert (magic.source_value, magic.written_value) == (0x53, 0x80)


@pytest.mark.parametrize(
    ("safe", "magic", "code"), [(False, 0x80, "loadout"), (True, 0x80, "magic_access")]
)
def test_the_preserved_unit_records_the_first_reason_as_a_typed_code(
    safe: bool, magic: int, code: str
) -> None:
    """The story crossing's Spekkio override matches the code; the message is its rendering."""

    _, source = _fixture("snes-raw", source=True)
    _, target = _fixture("ds-raw", source=False)
    target_techs = target.canonical.get("techs")
    assert target_techs is not None
    target_techs["magic_access_mask"] = magic

    (feature,) = _plan(source, target, safe=safe).preserved_target_features

    assert isinstance(feature, TechPreservedFeature) and feature.code == code
    assert feature.reason == TECH_PRESERVATION_REASONS[feature.code]
    assert feature.to_dict()["code"] == code


def test_magic_follows_story_skips_only_the_magic_access_check() -> None:
    """With the story vouching for the grant, a differing 0x1E0 transfers; the TP check that
    the magic-access reason used to mask still runs."""

    _, source = _fixture("snes-raw", source=True)
    _, target = _fixture("ds-raw", source=False)
    target_techs = target.canonical.get("techs")
    assert target_techs is not None
    target_techs["magic_access_mask"] = 0x80

    written = _plan(source, target, magic_follows_story=True)
    assert not written.preserved_target_features
    magic = next(w for w in written.writes if w.field == "canonical.techs.magic_access_mask")
    assert magic.value_preview == 0xD3

    source.canonical["characters"]["Crono"]["total_tp"] = 10_000_000
    (feature,) = _plan(source, target, magic_follows_story=True).preserved_target_features
    assert isinstance(feature, TechPreservedFeature) and feature.code == "tp_unconfirmed"
    (masked,) = _plan(source, target).preserved_target_features
    assert isinstance(masked, TechPreservedFeature) and masked.code == "magic_access"


def test_preservation_does_not_report_equal_values_or_opaque_bits_as_losses() -> None:
    _, source = _fixture("snes-raw", source=True)
    _, target = _fixture("ds-raw", source=True)
    target_techs = target.canonical.get("techs")
    assert target_techs is not None
    target_techs["dual_masks"] = [value ^ 1 for value in target_techs["dual_masks"]]
    target_techs["triple_masks"] = [value ^ 1 for value in target_techs["triple_masks"]]
    target_techs["magic_access_mask"] ^= 0x80

    plan = _plan(source, target, safe=False)

    assert not plan.writes
    assert not plan.losses
    assert plan.preserved_target_features


def test_tech_preservation_does_not_duplicate_whole_character_losses() -> None:
    _, source = _fixture("snes-raw", source=True)
    _, target = _fixture("ds-raw", source=False)
    existing = PlanLoss(
        field="canonical.characters.Crono.total_tp",
        class_="lossy",
        reason="whole character retained",
        source_value=1_234_567,
    )
    losses = [existing]
    emit_tech_state(
        source=source,
        target=target,
        target_format="ds-raw",
        loadouts_safe=False,
        writes=[],
        issues=[],
        losses=losses,
        preserved=[],
    )
    assert len(losses) == 18  # equal magic access is not reported as a loss
    assert sum(loss.field == existing.field for loss in losses) == 1
    assert losses[0] is existing


@pytest.mark.parametrize("fault", ["counter", "tp", "confidence", "missing"])
def test_incomplete_or_inconsistent_tech_state_is_preserved(fault: str) -> None:
    _, source = _fixture("ds-raw", source=True)
    _, target = _fixture("snes-raw", source=False)
    techs = source.canonical.get("techs")
    assert techs is not None
    if fault == "counter":
        techs["counts"][0] = 9
    elif fault == "tp":
        source.canonical["characters"]["Crono"]["total_tp"] = 10_000_000
    elif fault == "confidence":
        source.confidence["canonical.characters.Crono.next_tech_tp"] = "unknown"
    else:
        del source.canonical["techs"]
    plan = _plan(source, target)
    assert not plan.writes
    assert plan.issues[0].classification == "preserve_target"


@pytest.mark.parametrize("field", ["total_tp", "next_tech_tp"])
def test_tp_survives_canonical_serialization(field: Literal["total_tp", "next_tech_tp"]) -> None:
    _, source = _fixture("ds-raw", source=True)
    assert source.to_dict()["canonical"]["characters"]["Crono"].get(field) is not None


@pytest.mark.parametrize("fault", ["source-confidence", "target-confidence", "missing", "format"])
def test_tech_transport_requires_confirmed_source_and_matching_decoded_target(fault: str) -> None:
    _, source = _fixture("snes-raw", source=True)
    _, target = _fixture("ds-raw", source=False)
    if fault == "source-confidence":
        source.confidence["canonical.techs"] = "unknown"
    elif fault == "target-confidence":
        target.confidence["canonical.techs"] = "unknown"
    writes: list[PatchWrite] = []
    issues: list[PlanIssue] = []
    losses: list[PlanLoss] = []
    preserved: list[PreservedTargetFeature] = []
    emit_tech_state(
        source=source,
        target=None if fault == "missing" else target,
        target_format="snes-raw" if fault == "format" else "ds-raw",
        loadouts_safe=True,
        writes=writes,
        issues=issues,
        losses=losses,
        preserved=preserved,
    )
    assert not writes
    assert issues[0].classification == "preserve_target"
    assert preserved[0].field == "canonical.techs"


@pytest.mark.parametrize(
    "fault",
    [
        "short-array",
        "negative-byte",
        "large-byte",
        "boolean-byte",
        "negative-gate",
        "large-gate",
        "boolean-gate",
    ],
)
def test_malformed_tech_bytes_never_reach_a_writer(fault: str) -> None:
    _, source = _fixture("snes-raw", source=True)
    _, target = _fixture("ds-raw", source=False)
    techs = source.canonical.get("techs")
    assert techs is not None
    if fault == "short-array":
        techs["dual_masks"].pop()
    elif fault == "negative-byte":
        techs["triple_masks"][0] = -1
    elif fault == "large-byte":
        techs["triple_masks"][0] = 256
    elif fault == "boolean-byte":
        techs["triple_masks"][0] = True
    elif fault == "negative-gate":
        techs["magic_access_mask"] = -1
    elif fault == "large-gate":
        techs["magic_access_mask"] = 256
    else:
        techs["magic_access_mask"] = True
    plan = _plan(source, target)
    assert not plan.writes
    assert "invalid or inconsistent" in plan.issues[0].message


def test_invalid_target_flags_prevent_opaque_bit_merging() -> None:
    _, source = _fixture("ds-raw", source=True)
    _, target = _fixture("snes-raw", source=False)
    techs = target.canonical.get("techs")
    assert techs is not None
    techs["single_masks"][0] = 256
    plan = _plan(source, target)
    assert not plan.writes
    assert "invalid or inconsistent" in plan.issues[0].message


@pytest.mark.parametrize(
    "field,value",
    [
        ("total_tp", None),
        ("total_tp", -1),
        ("total_tp", True),
        ("next_tech_tp", None),
        ("next_tech_tp", -1),
        ("next_tech_tp", 65536),
    ],
)
def test_tp_validation_preserves_the_whole_unit(
    field: Literal["total_tp", "next_tech_tp"],
    value: int | None,
) -> None:
    _, source = _fixture("ds-raw", source=True)
    _, target = _fixture("snes-raw", source=False)
    source.canonical["characters"]["Magus"][field] = value
    plan = _plan(source, target)
    assert not plan.writes
    assert "TP totals or next-tech countdowns" in plan.issues[0].message


def test_unsupported_native_format_is_rejected() -> None:
    _, source = _fixture("snes-raw", source=True)
    _, target = _fixture("ds-raw", source=False)
    target.meta["source"]["format"] = "unsupported-native"
    with pytest.raises(ValueError, match="unsupported tech target format"):
        _plan(source, target)


def test_the_all_singles_flag_follows_the_techs_unless_unconfirmed() -> None:
    _, source = _fixture("ds-raw", source=True)
    _, target = _fixture("snes-raw", source=False)
    source.canonical["characters"]["Magus"]["tech_flags"] = 0x90  # eight techs learned

    writes = _plan(source, target).writes
    flags = {w.field: w.value_preview for w in writes if "tech_flags" in w.field}
    source.confidence["canonical.characters.tech_flags"] = "unknown"
    unconfirmed = [w for w in _plan(source, target).writes if "tech_flags" in w.field]

    assert flags["canonical.characters.Magus.tech_flags"] == 0x90
    assert unconfirmed == []


@pytest.mark.parametrize(
    "source_format,target_format", [("snes-raw", "ds-raw"), ("ds-raw", "snes-raw")]
)
@pytest.mark.parametrize(
    "name,index,count,mask",
    [("Ayla", 5, 8, 0), ("Frog", 4, 2, 255)],
    ids=["enhasa", "gamefaqs18311"],
)
def test_native_unusual_techniques_are_carried_with_a_player_warning(
    source_format: str, target_format: str, name: str, index: int, count: int, mask: int
) -> None:
    _, source = _fixture(source_format, source=True)
    template, target = _fixture(target_format, source=False)
    techs = source.canonical.get("techs")
    assert techs is not None
    techs["counts"][index], techs["single_masks"][index] = count, mask
    source.canonical["characters"][name]["tech_flags"] = 0x90 if count == 8 else 0x80
    plan = _plan(source, target)
    assert not plan.preserved_target_features
    assert len(plan.issues) == 1
    assert (
        plan.issues[0].message
        == f"{name}'s technique data is unusual in this save; it is carried as it is"
    )
    if target_format == "ds-raw":
        reader = ds.DsSaveAdapter()
        result = reader.extract_ir(reader.parse(DsSlotWriter().apply_plan(template, plan)), 0)
    else:
        snes_reader = snes.SnesSaveAdapter()
        result = snes_reader.extract_ir(
            snes_reader.parse(SnesSlotWriter().apply_plan(template, plan)), 0
        )
    result_techs = result.canonical.get("techs")
    assert result_techs is not None
    assert result_techs["counts"][index] == count
    assert result_techs["single_masks"][index] == mask


@pytest.mark.parametrize("flags,confirmed", [(None, True), (0x80, True), (0x90, False)])
def test_unusual_completed_tech_count_requires_the_native_learning_stop_flag(
    flags: int | None, confirmed: bool,
) -> None:
    _, source = _fixture("ds-raw", source=True)
    _, target = _fixture("snes-raw", source=False)
    techs = source.canonical.get("techs")
    assert techs is not None
    techs["counts"][5], techs["single_masks"][5] = 8, 0
    source.canonical["characters"]["Ayla"]["tech_flags"] = flags
    if not confirmed:
        source.confidence["canonical.characters.Ayla.tech_flags"] = "unknown"
    assert not _plan(source, target).writes
