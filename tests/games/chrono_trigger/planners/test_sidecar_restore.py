from __future__ import annotations

from dataclasses import replace

import pytest

from saveconv.core.plans.conversion_plan import (
    ConversionPlan,
    PatchWrite,
    PlanMeta,
    SidecarCapture,
    SidecarValue,
)
from saveconv.games.chrono_trigger.adapters.snes import (
    FILE_SIZE,
    GOLD_OFFSET,
    NAME_AREA_OFFSET,
    SnesSaveAdapter,
    encode_snes_name,
    write_snes_checksums,
)
from saveconv.games.chrono_trigger.equipment_stats import DERIVED_FIELDS, STATS
from saveconv.games.chrono_trigger.ir import ChronoTriggerIr
from saveconv.games.chrono_trigger.planners.sidecar_restore import apply_sidecar_restoration

_FROG = "canonical.names.characters.Frog"


def _source() -> ChronoTriggerIr:
    raw = bytearray(FILE_SIZE)
    for index, name in enumerate(("Crono", "Marle", "Lucca", "Robo", "Frog", "Ayla", "Magus")):
        start = NAME_AREA_OFFSET + index * 6
        raw[start : start + 6] = encode_snes_name(name)
    raw[GOLD_OFFSET : GOLD_OFFSET + 3] = (0xFFFFFF).to_bytes(3, "little")
    adapter = SnesSaveAdapter()
    return adapter.extract_ir(adapter.parse(write_snes_checksums(bytes(raw))), 0)


def _plan(*writes: PatchWrite) -> ConversionPlan:
    return ConversionPlan(
        meta=PlanMeta(
            game="chrono-trigger",
            source_format="snes-raw",
            target_format="ds-raw",
            target_profile="test",
            source_slot=0,
            target_slot=0,
        ),
        writes=writes,
    )


def _write(field: str, encoding: str, length: int, value: SidecarValue) -> PatchWrite:
    return PatchWrite("slot", field, 0x10, length, encoding, "test", value)


def test_restoration_replaces_only_the_bound_write_value() -> None:
    gold = _write("canonical.resources.gold", "u32le", 4, 0xFFFFFF)
    name = _write(_FROG, "ds_name", 10, "Frog")
    plan = apply_sidecar_restoration(
        _plan(gold, name),
        source=_source(),
        entries=(SidecarCapture("canonical.resources.gold", 20_000_000, 0xFFFFFF, "clamped"),),
    )

    assert plan.writes == (
        _write("canonical.resources.gold", "u32le", 4, 20_000_000),
        name,
    )
    assert plan.sidecar_restorations[0].status == "restored"


@pytest.mark.parametrize(
    ("entry", "writes", "status"),
    [
        (SidecarCapture("canonical.party.active", "x", "y", "r"), (), "unsupported_field"),
        (SidecarCapture(_FROG, "A\x00B", "Frog", "r"),
         (_write(_FROG, "ds_name", 10, "Frog"),), "unrepresentable"),
        (SidecarCapture(_FROG, "\uff26", "Frog", "r"), (), "not_written"),
        (SidecarCapture(_FROG, "\uff26", "Toad", "r"), (), "played_value_kept"),
        # Same text but a different type is not the exported value.
        (
            SidecarCapture("canonical.resources.gold", 1, str(0xFFFFFF), "r"),
            (),
            "played_value_kept",
        ),
        (
            SidecarCapture(_FROG, "😀", "Frog", "r"),
            (_write(_FROG, "ds_name", 10, "Frog"),),
            "unrepresentable",
        ),
        (
            SidecarCapture(_FROG, "ABCDEFGHIJK", "Frog", "r"),
            (_write(_FROG, "ds_name", 10, "Frog"),),
            "unrepresentable",
        ),
        (
            SidecarCapture(_FROG, "\uff26", "Frog", "r"),
            (_write(_FROG, "snes_text", 6, "Frog"),),
            "unrepresentable",
        ),
        (
            SidecarCapture(_FROG, "Kaeru", "Frog", "r"),
            (_write(_FROG, "u8", 1, 0),),
            "unrepresentable",
        ),
        (
            SidecarCapture("canonical.resources.gold", "lots", 0xFFFFFF, "r"),
            (_write("canonical.resources.gold", "u24le", 3, 0xFFFFFF),),
            "unrepresentable",
        ),
        (
            SidecarCapture("canonical.resources.gold", 0x1000000, 0xFFFFFF, "r"),
            (_write("canonical.resources.gold", "u24le", 3, 0xFFFFFF),),
            "unrepresentable",
        ),
        (
            SidecarCapture("canonical.resources.gold", 1, 0xFFFFFF, "r"),
            (_write("canonical.resources.gold", "opaque", 3, 0xFFFFFF),),
            "unrepresentable",
        ),
    ],
)
def test_restoration_keeps_planned_value_when_entry_cannot_be_restored(
    entry: SidecarCapture, writes: tuple[PatchWrite, ...], status: str
) -> None:
    plan = apply_sidecar_restoration(_plan(*writes), source=_source(), entries=(entry,))

    assert plan.writes == writes
    assert plan.sidecar_restorations[0].status == status


def test_snes_text_restoration_accepts_encodable_name() -> None:
    write = _write(_FROG, "snes_text", 6, "Frog")
    plan = apply_sidecar_restoration(
        _plan(write),
        source=_source(),
        entries=(SidecarCapture(_FROG, "A...", "Frog", "r"),),
    )

    assert plan.writes[0].value_preview == "A..."


def _entry_pair(category: str, index: int, item_id: int, count: int) -> tuple[PatchWrite, ...]:
    return (
        _write(f"canonical.inventory.{category}[{index}].ds_id", "u16le", 2, item_id),
        _write(f"canonical.inventory.{category}[{index}].count", "u8", 1, count),
    )


def _ds_only(item_id: int, count: int) -> SidecarCapture:
    return SidecarCapture(f"canonical.inventory.ds_only[0x{item_id:04X}]", count, 0, "DS-only")


def _values(plan: ConversionPlan) -> dict[str, object]:
    return {write.field: write.value_preview for write in plan.writes}


def test_a_ds_only_item_returns_to_the_first_free_entry_of_its_category() -> None:
    writes = (
        _write(_FROG, "snes_text", 6, "Frog"),
        *_entry_pair("consumable", 0, 0x4001, 7),
        *_entry_pair("consumable", 1, 0, 0),
    )

    plan = apply_sidecar_restoration(
        _plan(*writes), source=_source(), entries=(_ds_only(0x4020, 3),)
    )

    values = _values(plan)
    entry = "canonical.inventory.consumable[1]"
    assert (values[f"{entry}.ds_id"], values[f"{entry}.count"]) == (0x4020, 3)
    assert plan.sidecar_restorations[0].status == "restored"


@pytest.mark.parametrize(
    ("writes", "status", "reason"),
    [
        ((), "not_written", "does not write this inventory"),
        (_entry_pair("key_item", 0, 0x5020, 1), "not_written", "already holds"),
        (_entry_pair("key_item", 0, 0x5001, 1), "unrepresentable", "no free entry"),
    ],
)
def test_a_ds_only_item_that_cannot_return_is_reported(
    writes: tuple[PatchWrite, ...], status: str, reason: str
) -> None:
    plan = apply_sidecar_restoration(
        _plan(*writes), source=_source(), entries=(_ds_only(0x5020, 1),)
    )

    restoration = plan.sidecar_restorations[0]
    assert restoration.status == status and reason in restoration.reason
    assert plan.writes == writes


_CRONO = "canonical.characters.Crono."
_ARMOR = SidecarCapture(f"{_CRONO}equipment.armor", 0x1021, 0x5A, "DS-only gear")


def _gear_source(armor: int) -> ChronoTriggerIr:
    source = _source()
    character = source.canonical["characters"]["Crono"]
    character["equipment"] = {**character.get("equipment", {}), "armor": armor}
    return source


def _character_writes() -> tuple[PatchWrite, ...]:
    values = {
        **{f"stats.base_{stat}": 10 for stat in STATS},
        **{field: 0 for field in DERIVED_FIELDS},
        "level": 20,
        "base_max_hp": 300,
        "current_hp": 250,
        "equipment.weapon": 0x0002,
        "equipment.armor": 0x1000,
        "equipment.helmet": 0x2000,
        "equipment.accessory": 0x3000,
    }
    return tuple(_write(f"{_CRONO}{field}", "u16le", 2, value) for field, value in values.items())


def test_ds_only_gear_is_re_equipped_with_ds_stats_when_the_slot_stayed_empty() -> None:
    plan = apply_sidecar_restoration(
        _plan(*_character_writes()), source=_gear_source(0x5A), entries=(_ARMOR,)
    )

    values = {k.removeprefix(_CRONO): v for k, v in _values(plan).items()}
    assert values["equipment.armor"] == 0x1021
    assert values["stats.current_power"] == 20  # base 10, armor power +10
    assert values["stats.current_defense"] == 10 + 83
    assert (values["max_hp"], values["current_hp"]) == (300, 250)
    assert plan.sidecar_restorations[0].status == "restored"


@pytest.mark.parametrize(
    ("armor", "writes", "status"),
    [
        (0x5B, _character_writes(), "unrepresentable"),
        (0x5A, _character_writes()[1:], "not_written"),
    ],
)
def test_ds_only_gear_that_cannot_return_is_reported(
    armor: int, writes: tuple[PatchWrite, ...], status: str
) -> None:
    plan = apply_sidecar_restoration(_plan(*writes), source=_gear_source(armor), entries=(_ARMOR,))

    assert plan.writes == writes
    assert plan.sidecar_restorations[0].status == status


@pytest.mark.parametrize(
    "field",
    ["canonical.characters.Crono.equipment.cape", "canonical.characters.Nobody.equipment.armor"],
)
def test_unknown_gear_fields_are_not_restorable(field: str) -> None:
    entry = SidecarCapture(field, 0x1021, 0x5A, "r")

    plan = apply_sidecar_restoration(_plan(), source=_source(), entries=(entry,))

    assert plan.sidecar_restorations[0].status == "unsupported_field"


_STASH = "canonical.progress.blackbird_stash[0].weapon"
_STASH_ENTRY = SidecarCapture(_STASH, 0x005D, 0x00, "DS-only stash piece")


@pytest.mark.parametrize(
    ("returning", "status", "value"),
    [(0x0000, "restored", 0x005D), (0x0001, "played_value_kept", 0x0001)],
)
def test_a_ds_only_stash_piece_returns_while_the_stash_still_holds_it_empty(
    returning: int, status: str, value: int
) -> None:
    plan = apply_sidecar_restoration(
        _plan(_write(_STASH, "u16le", 2, returning)), source=_source(), entries=(_STASH_ENTRY,)
    )

    assert _values(plan)[_STASH] == value
    assert plan.sidecar_restorations[0].status == status


# Event 0x0BA after the Blackbird restore: bit 0 clear, bit 7 set (P1b's SNES save: 0x86).
# The same event when the sidecar was exported from the cell: confiscated, not given back.
_LIVE = 0x01
_RETURNED = PatchWrite("slot", "flags", 0x228 + 0x0BA, 1, "u8", "campaign_story", 0x86)


def test_a_stash_piece_given_back_on_snes_also_returns_to_the_bag() -> None:
    """Hardening P1b: recovery on SNES equipped an empty slot for the DS-only piece; on
    return the piece goes back to the stash history and to the bag, not only the stash."""

    plan = apply_sidecar_restoration(
        _plan(_RETURNED, _write(_STASH, "u16le", 2, 0), *_entry_pair("weapon", 0, 0, 0)),
        source=_source(),
        entries=(_STASH_ENTRY,),
        exported_stash_flags=_LIVE,
    )

    values = _values(plan)
    assert values[_STASH] == 0x005D
    weapon = "canonical.inventory.weapon[0]"
    assert (values[f"{weapon}.ds_id"], values[f"{weapon}.count"]) == (0x005D, 1)
    assert plan.sidecar_restorations[0].status == "restored"
    assert "given back on SNES" in plan.sidecar_restorations[0].reason


@pytest.mark.parametrize(
    ("template_flags", "planned_flags", "in_bag"),
    [(0x86, None, True), (0x81, None, False), (0x86, 0x81, False), (0x81, 0x86, True)],
)
def test_stash_recovery_uses_the_planned_flag_before_the_preserved_template(
    template_flags: int, planned_flags: int | None, in_bag: bool
) -> None:
    template = bytearray(0x2179)
    template[_RETURNED.offset] = template_flags
    flags = () if planned_flags is None else (replace(_RETURNED, value_preview=planned_flags),)
    plan = apply_sidecar_restoration(
        replace(
            _plan(*flags, _write(_STASH, "u16le", 2, 0), *_entry_pair("weapon", 0, 0, 0)),
            owned_field_groups=("campaign_story",),
        ),
        source=_source(),
        entries=(_STASH_ENTRY,),
        key_template=bytes(template),
        exported_stash_flags=_LIVE,
    )

    values = _values(plan)
    assert values[_STASH] == 0x005D
    assert values["canonical.inventory.weapon[0].ds_id"] == (0x005D if in_bag else 0)
    assert values["canonical.inventory.weapon[0].count"] == int(in_bag)
    assert plan.sidecar_restorations[0].status == "restored"


def test_a_stash_piece_given_back_on_snes_without_a_free_bag_entry_is_reported() -> None:
    plan = apply_sidecar_restoration(
        _plan(_RETURNED, _write(_STASH, "u16le", 2, 0)),
        source=_source(),
        entries=(_STASH_ENTRY,),
        exported_stash_flags=_LIVE,
    )

    assert _values(plan)[_STASH] == 0
    assert plan.sidecar_restorations[0].status == "unrepresentable"


@pytest.mark.parametrize("exported", [0x86, None])
def test_a_stash_already_given_back_before_export_adds_nothing_to_the_bag(
    exported: int | None,
) -> None:
    """Release review R2-01: after a restore on DS the pieces are already in the source's
    bag or gear; adding stash copies duplicated them on every round trip. Without the
    sidecar's source record (older sidecars) nothing is added either."""

    plan = apply_sidecar_restoration(
        _plan(_RETURNED, _write(_STASH, "u16le", 2, 0), *_entry_pair("weapon", 0, 0, 0)),
        source=_source(),
        entries=(_STASH_ENTRY,),
        exported_stash_flags=exported,
    )

    values = _values(plan)
    assert values[_STASH] == 0x005D  # the stash history still returns
    assert values["canonical.inventory.weapon[0].count"] == 0


def test_a_ds_only_stash_piece_is_not_restored_when_the_stash_is_not_written() -> None:
    plan = apply_sidecar_restoration(_plan(), source=_source(), entries=(_STASH_ENTRY,))

    assert plan.sidecar_restorations[0].status == "not_written"


@pytest.mark.parametrize(
    ("category", "item_id"),
    [("weapon", 0x005D), ("armor", 0x1021), ("helmet", 0x2019),
     ("accessory", 0x3028), ("consumable", 0x4014), ("key_item", 0x501D)],
)
@pytest.mark.parametrize(("held", "captured"), [(1, 99), (99, 1)])
def test_captured_ds_only_stack_replaces_a_different_template_count(
    category: str, item_id: int, held: int, captured: int
) -> None:
    writes = _entry_pair(category, 0, item_id, held)
    plan = apply_sidecar_restoration(
        _plan(*writes), source=_source(), entries=(_ds_only(item_id, captured),)
    )
    assert plan.writes[0] == writes[0]
    assert plan.writes[1].value_preview == captured
    assert plan.sidecar_restorations[0].status == "restored"
    assert "count replaced" in plan.sidecar_restorations[0].reason


def test_re_equipped_slot_returns_captured_piece_to_bag() -> None:
    plan = apply_sidecar_restoration(
        _plan(*_character_writes(), *_entry_pair("armor", 0, 0, 0)),
        source=_gear_source(0x5B), entries=(_ARMOR,),
    )
    assert _values(plan)["canonical.inventory.armor[0].ds_id"] == 0x1021
    assert _values(plan)[f"{_CRONO}equipment.armor"] == 0x1000
    assert plan.sidecar_restorations[0].status == "restored"


def test_re_equipped_slot_without_bag_capacity_reports_loss() -> None:
    plan = apply_sidecar_restoration(
        _plan(*_character_writes()), source=_gear_source(0x5B), entries=(_ARMOR,),
    )
    assert plan.sidecar_restorations[0].status == "unrepresentable"
    assert plan.losses[0].source_value == 0x1021


def test_bound_bag_drops_template_only_set_before_adding_captures() -> None:
    from saveconv.games.chrono_trigger.planners.ds_bag import without_template_exclusives

    writes = (*_entry_pair("armor", 0, 0x1021, 7), *_entry_pair("armor", 1, 0x1001, 2))
    cleared = without_template_exclusives(writes, None)
    plan = apply_sidecar_restoration(
        _plan(*cleared), source=_gear_source(0x5B),
        entries=(_ARMOR, _ds_only(0x1021, 3)),
    )
    assert _values(plan)["canonical.inventory.armor[0].count"] == 4
    assert _values(plan)["canonical.inventory.armor[1].count"] == 2


def test_bound_return_clears_only_exclusive_key_ids_and_counts() -> None:
    from saveconv.games.chrono_trigger.inventory_layout import KEY_ITEMS_OFFSET
    from saveconv.games.chrono_trigger.planners.ds_bag import without_template_exclusives

    raw = bytearray(0x2800)
    raw[KEY_ITEMS_OFFSET:KEY_ITEMS_OFFSET + 4] = bytes((0x20, 0x50, 4, 0x80))
    writes = without_template_exclusives((), bytes(raw))
    assert [write.value_preview for write in writes] == [0, 0]
    assert [write.offset for write in writes] == [KEY_ITEMS_OFFSET, KEY_ITEMS_OFFSET + 2]
    assert without_template_exclusives(writes, bytes(raw)) == writes


# A return that began New Game+ after the export follows the game's own start: clock,
# gold and stash reset, flagged DS-only items removed, worn gear moved to the bag.
@pytest.mark.parametrize(
    ("entry", "writes"),
    [
        (SidecarCapture("canonical.progress.timer", 400_000, 359_940, "clamped"),
         (_write("canonical.progress.timer", "u32le", 4, 359_940),)),
        (SidecarCapture("canonical.resources.gold", 20_000_000, 0xFFFFFF, "clamped"),
         (_write("canonical.resources.gold", "u32le", 4, 0xFFFFFF),)),
        (_ds_only(0x4020, 2), _entry_pair("consumable", 0, 0, 0)),
        (_ds_only(0x501D, 1), _entry_pair("key_item", 0, 0, 0)),
        (_STASH_ENTRY, (_write(_STASH, "u16le", 2, 0), *_entry_pair("weapon", 0, 0, 0))),
    ],
    ids=["timer", "gold", "quest-item", "quest-key", "stash"],
)
def test_a_new_cycle_leaves_out_what_new_game_plus_resets(
    entry: SidecarCapture, writes: tuple[PatchWrite, ...]
) -> None:
    plan = apply_sidecar_restoration(
        _plan(*writes), source=_source(), entries=(entry,), new_cycle=True,
        exported_stash_flags=0x86,
    )

    assert plan.writes == writes
    restoration = plan.sidecar_restorations[0]
    assert restoration.status == "not_written"
    assert restoration.reason.startswith("captured in another New Game+ cycle")


def test_a_new_cycle_keeps_unflagged_ds_only_items() -> None:
    plan = apply_sidecar_restoration(
        _plan(*_entry_pair("consumable", 0, 0, 0)), source=_source(),
        entries=(_ds_only(0x401B, 2),), new_cycle=True,
    )

    assert _values(plan)["canonical.inventory.consumable[0].ds_id"] == 0x401B
    assert plan.sidecar_restorations[0].status == "restored"


def test_a_new_cycle_returns_worn_ds_only_gear_to_the_bag_not_the_character() -> None:
    plan = apply_sidecar_restoration(
        _plan(*_character_writes(), *_entry_pair("armor", 0, 0, 0)),
        source=_gear_source(0x5A), entries=(_ARMOR,), new_cycle=True,
    )

    values = _values(plan)
    assert values["canonical.inventory.armor[0].ds_id"] == 0x1021
    assert values[f"{_CRONO}equipment.armor"] == 0x1000
    assert plan.sidecar_restorations[0].status == "restored"


@pytest.mark.parametrize(("bag", "status"), [(True, "restored"), (False, "unrepresentable")])
def test_a_new_cycle_returns_gear_confiscated_at_export_to_the_bag(
    bag: bool, status: str
) -> None:
    writes = (_write(_STASH, "u16le", 2, 0), *(_entry_pair("weapon", 0, 0, 0) if bag else ()))
    plan = apply_sidecar_restoration(
        _plan(*writes), source=_source(), entries=(_STASH_ENTRY,),
        exported_stash_flags=_LIVE, new_cycle=True,
    )

    values = _values(plan)
    assert values[_STASH] == 0  # New Game+ cleared the stash
    assert values.get("canonical.inventory.weapon[0].ds_id", 0) == (0x005D if bag else 0)
    assert plan.sidecar_restorations[0].status == status


def test_a_new_cycle_restores_a_kept_name_as_within_a_cycle() -> None:
    plan = apply_sidecar_restoration(
        _plan(_write(_FROG, "ds_name", 10, "Frog")), source=_source(),
        entries=(SidecarCapture(_FROG, "\uff26rog", "Frog", "narrowed"),), new_cycle=True,
    )

    assert _values(plan)[_FROG] == "\uff26rog"
    assert plan.sidecar_restorations[0].status == "restored"
