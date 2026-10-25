from __future__ import annotations

import pytest

from saveconv.core.plans.conversion_plan import SidecarCapture
from saveconv.core.sidecars.document import SidecarError
from saveconv.games.chrono_trigger.planners import ds_history
from saveconv.games.chrono_trigger.sidecar_validation import validate_sidecar_entries


def _entry(field: str, original: str | int, exported: str | int = 0) -> SidecarCapture:
    return SidecarCapture(field, original, exported, "test")


@pytest.mark.parametrize(
    "entry",
    [
        _entry("canonical.inventory.ds_only[0x4014]", 99),
        _entry("canonical.inventory.ds_only[0x402A]", 1),
        _entry("canonical.inventory.ds_only[0x502C]", 1),
        _entry("canonical.characters.Crono.equipment.armor", 0x1021, 0x5A),
        _entry("canonical.characters.Ayla.equipment.weapon", 0x0000, 0),
        _entry("canonical.progress.blackbird_stash[2].helmet", 0x2019, 0x7B),
        _entry("canonical.resources.gold", 20_000_000, 0xFFFFFF),
        _entry("canonical.resources.save_count", 300, 255),
        _entry("canonical.progress.timer", 400_000, 359_999),
        _entry("canonical.names.epoch", "Epoch", "Epoch"),
        _entry("canonical.names.characters.Crono", "éàçŒœ", "Crono"),
        _entry("canonical.names.characters.Crono", "\uff23\uff48\uff52\uff4f\uff4e\uff4f", "Crono"),
        _entry("canonical.ds_history.arena_clock", 400_000, ""),
    ],
)
def test_declared_native_values_are_accepted(entry: SidecarCapture) -> None:
    validate_sidecar_entries((entry,), "ds-raw")


@pytest.mark.parametrize(
    "entry", [
        _entry("canonical.characters.Crono.equipment.armor", 91, 0x1001),
        _entry("canonical.progress.blackbird_stash[0].weapon", 1, 1),
        _entry("canonical.inventory.ds_only[0x4014]", 1),
        _entry("canonical.ds_history.bestiary", "00" * 48, ""),
    ],
)
def test_ds_only_captures_cannot_claim_a_snes_origin(entry: SidecarCapture) -> None:
    with pytest.raises(SidecarError, match="requires DS-origin"):
        validate_sidecar_entries((entry,), "snes-raw")


def test_shared_scalar_and_name_captures_can_originate_on_snes() -> None:
    validate_sidecar_entries(
        (_entry("canonical.resources.save_count", 255, 99),
         _entry("canonical.names.epoch", "Epoch", "Epoch")), "snes-raw",
    )


@pytest.mark.parametrize(
    "entry",
    [
        _entry("canonical.inventory.ds_only[0x4020]", 100),
        _entry("canonical.inventory.ds_only[0x4020]", 0),
        _entry("canonical.inventory.ds_only[0x4020]", "1"),
        _entry("canonical.inventory.ds_only[0x4020]", True),
        _entry("canonical.inventory.ds_only[0x4020]", 1, "0"),
        _entry("canonical.inventory.ds_only[0xFFFF]", 1),
        _entry("canonical.inventory.ds_only[0x0056]", 1),
        _entry("canonical.inventory.ds_only[0x4001]", 1),
        _entry("canonical.inventory.ds_only[0x402B]", 1),
        _entry("canonical.inventory.ds_only[0x502D]", 1),
        _entry("canonical.inventory.ds_only[0x40014]", 1),
        _entry("canonical.inventory.ds_only[bad]", 1),
        _entry("canonical.characters.Crono.equipment.armor", 0xFFFF, 0x5B),
        _entry("canonical.characters.Crono.equipment.armor", 0x1021, 0xFF),
        _entry("canonical.characters.Crono.equipment.armor", "0x1021", 0x5B),
        _entry("canonical.characters.Crono.equipment.weapon", 0x101, 0),
        _entry("canonical.characters.Crono.equipment.cape", 1),
        _entry("canonical.characters.Nobody.equipment.armor", 0x1021, 0x5B),
        _entry("canonical.progress.blackbird_stash[3].armor", 0x1021, 0x5B),
        _entry("canonical.ds_history.bestiary", "zz", ""),
        _entry("canonical.ds_history.bestiary", "zz" * 48, ""),
        _entry("canonical.ds_history.bestiary", "01", ""),
        _entry("canonical.ds_history.bestiary", 1, ""),
        _entry("canonical.ds_history.bestiary", "  " * 48, ""),
        _entry("canonical.ds_history.bestiary", "00" * 48, 0),
        _entry("canonical.ds_history.unknown", "00", ""),
        _entry("canonical.ds_history.arena_clock", "400000", ""),
        _entry("canonical.resources.gold", "lots"),
        _entry("canonical.resources.gold", -1),
        _entry("canonical.progress.timer", 0x1_0000_0000),
        _entry("canonical.names.epoch", 1, "Epoch"),
        _entry("canonical.names.epoch", "Epoch", 1),
        _entry("canonical.names.epoch", "\ud800", "Epoch"),
        _entry("canonical.names.epoch", "Epoch", "\udfff"),
        SidecarCapture("canonical.names.epoch", "Epoch", "Epoch", "\ud800"),
    ],
)
def test_malformed_payloads_refuse_cleanly_before_restoration(entry: SidecarCapture) -> None:
    with pytest.raises(SidecarError, match="sidecar"):
        validate_sidecar_entries((entry,), "ds-raw")


@pytest.mark.parametrize(("field", "size"), ds_history.capture_sizes().items())
def test_every_history_region_requires_its_exact_hex_length(field: str, size: int) -> None:
    validate_sidecar_entries((_entry(field, "01" * size, ""),), "ds-raw")
    with pytest.raises(SidecarError, match="exactly"):
        validate_sidecar_entries((_entry(field, "01" * (size + 1), ""),), "ds-raw")


@pytest.mark.parametrize(
    ("platform", "original", "exported"),
    [
        ("ds", "A\x00B", "Crono"),
        ("ds", "x" * 17, "Crono"),
        ("ds", "\U0001f600", "Crono"),
        ("snes", "A\x00B", "Crono"),
        ("snes", "x" * 6, "Crono"),
        ("snes", "\uff26", "Crono"),
        ("ds", "Crono", "A\x00B"),
        ("snes", "Crono", "A\x00B"),
    ],
)
def test_names_require_native_encoding_capacity_and_no_terminator(
    platform: str, original: str, exported: str
) -> None:
    with pytest.raises(SidecarError, match="name is not representable"):
        validate_sidecar_entries(
            (_entry("canonical.names.characters.Crono", original, exported),), f"{platform}-raw"
        )
