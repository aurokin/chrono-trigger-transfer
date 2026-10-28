"""Guarded name/history recovery without rolling back played shared state."""

import json
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import jsonschema
import pytest

from games.chrono_trigger.directions.test_ds_to_steam_experimental import (
    source,
    source_slot,
    template,
)
from saveconv.core.plans.conversion_plan import DecisionRequest, PlanIssue
from saveconv.core.sidecars.document import SidecarDocument, SidecarError, parse_sidecar_document
from saveconv.games.chrono_trigger.adapters import ds
from saveconv.games.chrono_trigger.adapters.steam import SteamPayloadAdapter
from saveconv.games.chrono_trigger.directions.ds_to_steam_experimental import convert_ds_to_steam
from saveconv.games.chrono_trigger.directions.steam_to_ds_experimental import convert_steam_to_ds
from saveconv.games.chrono_trigger.ds_names import decode_name, encode_name
from saveconv.games.chrono_trigger.steam_played_return import (
    capture_played_return,
    restore_played_return,
)
from saveconv.games.chrono_trigger.steam_sidecar import capture_exact_return
from saveconv.games.chrono_trigger.steam_vehicles import VEHICLE_FIELDS, observations
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter
from saveconv.games.chrono_trigger.writers.steam_payload_writer import SteamPayloadWriter


def ds_original() -> bytes:
    slot = source_slot()
    slot[0xD48] = 69
    slot[0x20B4] = 0x49
    slot[0xD8A] = 0x21
    slot[0x209D] = 0x40
    slot[0x21DD] = 0x32  # Captured Arena record must survive play on Steam.
    slot[0xC98:0xCA8] = (
        encode_name("\uff23\uff52\uff4f\uff4e\uff4f").ljust(12, b"\0").ljust(16, b"\x19")
    )
    return source(slot)


def ds_slot(raw: bytes) -> bytes:
    return ds.DsSaveAdapter().parse(raw).slots[0].data


def ds_capture() -> tuple[SidecarDocument, bytes, bytes]:
    original = ds_original()
    plan, exported = convert_ds_to_steam(original, template(), target_slot=5)
    sidecar = capture_played_return(plan, ds_slot(original), exported)
    schema = Path(__file__).resolve().parents[4] / "schemas/conversion-sidecar.schema.json"
    jsonschema.validate(sidecar.to_dict(), json.loads(schema.read_text()))
    return parse_sidecar_document(json.loads(json.dumps(sidecar.to_dict()))), original, exported


def steam_capture() -> tuple[SidecarDocument, bytes, bytes]:
    _, base = convert_ds_to_steam(source(), template())
    original = bytearray(base)
    original[0xB1D], original[0xB21] = 17, 23
    field = next(
        f
        for f in SteamPayloadAdapter().parse(base).fields
        if f.path == "native.repeated_names.Crono"
    )
    original[field.offset : field.offset + 5] = b"Other"
    plan, exported = convert_steam_to_ds(bytes(original), source(), 5, 0)
    sidecar = capture_played_return(plan, bytes(original), ds_slot(exported))
    return sidecar, bytes(original), ds_slot(exported)


@pytest.mark.parametrize("origin", ["ds", "steam"])
def test_new_sidecar_unchanged_export_still_recovers_the_exact_slot(origin: str) -> None:
    sidecar, original, exported = ds_capture() if origin == "ds" else steam_capture()
    _, restored = restore_played_return(
        sidecar,
        exported,
        ds_slot(source()) if origin == "ds" else template(),
        source_slot=sidecar.export.target_slot,
        target_slot=sidecar.export.source_slot,
    )
    assert restored == (ds_slot(original) if origin == "ds" else original)


@pytest.mark.parametrize("renamed", [False, True])
def test_ds_return_keeps_played_shared_values_and_restores_only_bounded_losses(
    renamed: bool,
) -> None:
    sidecar, original, exported = ds_capture()
    played = bytearray(exported)
    played[0x436] = 63  # Current HP, shared bag quantity, gold and elapsed time changed in play.
    played[0x9A3] = 7
    played[0xB1A:0xB1D] = (300).to_bytes(3, "little")
    played[0xB1E:0xB21] = (4000).to_bytes(3, "little")
    played[0x446:0x44A] = (20).to_bytes(4, "little")  # Crono EXP is monotonic.
    if renamed:
        played[0xAD7:0xADC] = b"Hello"
    target = source_slot()
    target[0x20B4] = 0x80
    target[0xD8A] = 0x02
    target[0x209D] = 0x01
    target[0x21DD] = 0x77
    target[0x28] = 0x55  # Unowned local state stays the template's.
    target_file = source(target)
    plan, restored = restore_played_return(
        sidecar,
        bytes(played),
        ds_slot(target_file),
        source_slot=5,
        target_slot=0,
    )
    assert restored[0x466] == 63
    assert restored[0xB0A] == 7
    assert int.from_bytes(restored[0xD44:0xD48], "little") == 300
    assert int.from_bytes(restored[0xD4C:0xD50], "little") == 4000
    assert restored[0xD4C:0xD50] == restored[0x21E8:0x21EC]
    assert int.from_bytes(restored[0x478:0x47C], "little") == 20
    assert restored[0x20B4] == 0xC9 and restored[0xD8A] == 0x23 and restored[0x209D] == 0x41
    assert restored[0x21DD] == 0x32 and restored[0x28] == 0x55 and restored[0xD48] == 0
    if renamed:
        assert decode_name(restored[0xC98:0xCA8]) == "Hello"
        assert plan.sidecar_restorations[0].status == "played_value_kept"
    else:
        assert restored[0xC98:0xCA8] == ds_slot(original)[0xC98:0xCA8]
        assert plan.sidecar_restorations[0].status == "restored"
    assert ds_slot(DsSlotWriter().apply_plan(target_file, plan)) == restored
    owned = {i for w in plan.writes for i in range(w.offset, w.offset + w.length)} | set(range(4))
    assert all(
        restored[i] == ds_slot(target_file)[i] for i in range(ds.SLOT_SIZE) if i not in owned
    )


@pytest.mark.parametrize("renamed", [False, True])
def test_steam_return_guards_repeated_names_and_preserves_unknown_template_bytes(
    renamed: bool,
) -> None:
    sidecar, _, exported = steam_capture()
    played = bytearray(exported)
    played[0xD48] += 1
    played[0xD4C:0xD50] = (4000).to_bytes(4, "little")
    played[0xD44:0xD48] = (300).to_bytes(4, "little")
    if renamed:
        played[0xC98:0xCA8] = encode_name("Hello").ljust(16, b"\0")
    played = ds_slot(source(played))
    plan, restored = restore_played_return(
        sidecar,
        played,
        template(),
        source_slot=0,
        target_slot=5,
    )
    payload = SteamPayloadAdapter().parse(restored)
    assert payload.names[8] == ("Hello" if renamed else "Other")
    assert plan.sidecar_restorations[0].status == ("played_value_kept" if renamed else "restored")
    assert restored[0xB1D] == 17 and restored[0xB21] == 23
    assert int.from_bytes(restored[0xB1A:0xB1D], "little") == 300
    assert int.from_bytes(restored[0xB1E:0xB21], "little") == 4000
    assert SteamPayloadWriter().apply_plan(template(), plan) == restored


def test_repeated_name_restoration_refuses_an_unrepresentable_individual_length() -> None:
    _, original, exported = steam_capture()
    payload = SteamPayloadAdapter().parse(original)
    field = next(f for f in payload.fields if f.path == "native.repeated_names.Crono")
    longer = original[: field.offset - 1] + b"\x06Others" + original[field.offset + 5 :]
    plan, output = convert_steam_to_ds(longer, source(), 5, 0)
    sidecar = capture_played_return(plan, longer, ds_slot(output))
    played = bytearray(exported)
    played[0xD48] += 1
    restore, result = restore_played_return(
        sidecar,
        ds_slot(source(played)),
        template(),
        source_slot=0,
        target_slot=5,
    )
    assert restore.sidecar_restorations[0].status == "unrepresentable"
    assert SteamPayloadAdapter().parse(result).names[8] == "Crono"


@pytest.mark.parametrize(
    "offset,value,message",
    [
        (0xB1E, 0, "below the exported"),
        (0x201, 8, "counter regressed"),
        (0xB1D, 1, "upper bytes changed"),
        (0xB21, 1, "upper bytes changed"),
        (0x3D0, 0x10, "cycle marker"),
        (0x3FC, 0x45, "cycle marker"),
        (0x1E66, 1, "cycle marker"),
        (0x1E1F, 2, "Vehicle"),
        (0x201, 0x22, "sampled"),
        (0x436, 71, "HP/MP"),
    ],
)
def test_played_steam_return_refusals(offset: int, value: int, message: str) -> None:
    sidecar, _, exported = ds_capture()
    played = bytearray(exported)
    played[offset] = value
    with pytest.raises((SidecarError, ValueError), match=message):
        restore_played_return(
            sidecar, bytes(played), ds_slot(source()), source_slot=5, target_slot=0
        )


def test_every_exp_and_ds_count_are_lineage_guards() -> None:
    slot = source_slot()
    for i in range(7):
        offset = 0x45C + i * 96 + 28
        slot[offset : offset + 4] = (100).to_bytes(4, "little")
    _, original = convert_ds_to_steam(source(slot), template())
    plan, output = convert_steam_to_ds(original, source(slot), 5, 0)
    exported = ds_slot(output)
    exported = bytearray(exported)
    exported[0xD48] = 5
    exported = ds_slot(source(exported))
    sidecar = capture_played_return(plan, original, exported)
    for offset in (0xD48, *(0x45C + i * 96 + 28 for i in range(7))):
        played = bytearray(exported)
        played[offset] -= 1
        with pytest.raises(SidecarError, match="below the exported"):
            restore_played_return(
                sidecar,
                ds_slot(source(played)),
                template(),
                source_slot=0,
                target_slot=5,
            )


@pytest.mark.parametrize("offset,value", [(0x3F7, 0x10), (0x423, 0x45), (0x2129, 1)])
def test_inconsistent_ds_cycle_templates_and_played_returns_refuse(
    offset: int, value: int
) -> None:
    sidecar, _, exported = steam_capture()
    target = bytearray(exported)
    target[offset] = value
    with pytest.raises((ValueError, SidecarError), match=r"cycle marker|new-cycle"):
        restore_played_return(
            sidecar,
            ds_slot(source(target)),
            template(),
            source_slot=0,
            target_slot=5,
        )
    _, steam = convert_ds_to_steam(source(), template())
    if offset == 0x423:
        # A completed target is a valid template; incoming source cycle state wins.
        _, output = convert_steam_to_ds(steam, source(target))
        assert ds_slot(output)[0x423] == 0
    else:
        with pytest.raises(ValueError, match="cycle marker"):
            convert_steam_to_ds(steam, source(target))


def test_legacy_and_malformed_sidecars_never_enable_played_snapshot_recovery() -> None:
    sidecar, original, exported = ds_capture()
    played = bytearray(exported)
    played[-1] ^= 1
    plan, _ = convert_ds_to_steam(original, template(), target_slot=5)
    legacy = capture_exact_return(plan, ds_slot(original), exported)
    cases = [
        (legacy, "both experimental"),
        (replace(sidecar, entries=sidecar.entries[::-1]), "both experimental"),
        (
            replace(
                sidecar, entries=(sidecar.entries[0], replace(sidecar.entries[1], original_value=3))
            ),
            "hex text",
        ),
        (
            replace(
                sidecar,
                entries=(sidecar.entries[0], replace(sidecar.entries[1], original_value="zz")),
            ),
            "hex text",
        ),
        (
            replace(
                sidecar,
                entries=(sidecar.entries[0], replace(sidecar.entries[1], exported_value="0" * 64)),
            ),
            "digest mismatch",
        ),
        (replace(sidecar, lineage={}), "lineage does not match"),
        (replace(sidecar, lineage={"canonical.progress.timer": 0}), "lineage does not match"),
    ]
    for document, message in cases:
        with pytest.raises(SidecarError, match=message):
            restore_played_return(
                document,
                bytes(played),
                ds_slot(source()),
                source_slot=5,
                target_slot=0,
            )
    for source_index, target_index in ((1, 0), (5, 1)):
        with pytest.raises(SidecarError, match="different"):
            restore_played_return(
                sidecar,
                bytes(played),
                ds_slot(source()),
                source_slot=source_index,
                target_slot=target_index,
            )


def test_capture_refuses_unresolved_and_nonreproducing_exports() -> None:
    original = source()
    plan, exported = convert_ds_to_steam(original, template())
    plans = (
        replace(plan, decision_requests=(DecisionRequest("x", "x", "x", ()),)),
        replace(plan, issues=(PlanIssue("x", "blocked", "error", "x"),)),
    )
    for blocked in plans:
        with pytest.raises(SidecarError, match="unresolved"):
            capture_played_return(blocked, ds_slot(original), exported)
    changed = bytearray(exported)
    changed[0x436] = 63
    with pytest.raises(SidecarError, match="does not reproduce"):
        capture_played_return(plan, ds_slot(original), bytes(changed))


@pytest.mark.parametrize("delta", [0, 7])
def test_packed_vehicle_observations_never_confuse_selector_and_epoch_x(delta: int) -> None:
    raw = bytearray(template("Epoch1234567" if delta else "Epoch"))
    for i, (_, offset, size) in enumerate(VEHICLE_FIELDS.values()):
        raw[offset + delta : offset + delta + size] = (i + 1).to_bytes(size, "little")
    result = observations(bytes(raw), delta)
    assert result["selector"] == 3 and result["epoch.x"] == 4
    assert len(result) == 13
    assert (
        SteamPayloadAdapter()
        .extract_ir(SteamPayloadAdapter().parse(bytes(raw)))
        .canonical["progress"]["story_state"]
        is not None
    )


def test_consistent_digests_do_not_override_conflicting_snapshot_shared_values() -> None:
    sidecar, _, exported = ds_capture()
    changed = bytearray(exported)
    changed[0x436] = 63
    entries = (
        replace(sidecar.entries[0], exported_value=sha256(changed).hexdigest()),
        replace(sidecar.entries[1], original_value=changed.hex()),
    )
    with pytest.raises(SidecarError, match="Snapshot export does not reproduce"):
        restore_played_return(
            replace(sidecar, entries=entries),
            bytes(changed),
            ds_slot(source()),
            source_slot=5,
            target_slot=0,
        )


def test_glyph_width_only_changes_do_not_discard_independent_steam_repeated_names() -> None:
    sidecar, _, exported = steam_capture()
    played = bytearray(exported)
    played[0xC98:0xCA8] = encode_name("\uff23\uff52\uff4f\uff4e\uff4f").ljust(16, b"\0")
    plan, output = restore_played_return(
        sidecar,
        ds_slot(source(played)),
        template(),
        source_slot=0,
        target_slot=5,
    )
    assert SteamPayloadAdapter().parse(output).names[8] == "Other"
    assert plan.sidecar_restorations[0].status == "restored"


@pytest.mark.parametrize("origin", ["ds", "steam"])
def test_a_later_played_hop_can_capture_the_actually_restored_export(origin: str) -> None:
    sidecar, original, exported = ds_capture() if origin == "ds" else steam_capture()
    if origin == "ds":
        played = bytearray(exported)
        played[0xB1E:0xB21] = (4000).to_bytes(3, "little")
        returning = bytes(played)
        template_slot = ds_slot(original)
    else:
        played = bytearray(exported)
        played[0xD48] += 1
        returning = ds_slot(source(played))
        template_slot = original
    plan, first_return = restore_played_return(
        sidecar,
        returning,
        template_slot,
        source_slot=sidecar.export.target_slot,
        target_slot=sidecar.export.source_slot,
    )
    next_sidecar = capture_played_return(plan, returning, first_return)
    if origin == "ds":
        continued = bytearray(first_return)
        continued[0xD44:0xD48] = (200).to_bytes(4, "little")
        continued = ds_slot(source(continued))
    else:
        continued = bytearray(first_return)
        continued[0xB1A:0xB1D] = (200).to_bytes(3, "little")
        continued = bytes(continued)
    _, second_return = restore_played_return(
        next_sidecar,
        continued,
        returning,
        source_slot=sidecar.export.source_slot,
        target_slot=sidecar.export.target_slot,
    )
    gold_start, gold_width = (0xB1A, 3) if origin == "ds" else (0xD44, 4)
    assert int.from_bytes(second_return[gold_start : gold_start + gold_width], "little") == 200
