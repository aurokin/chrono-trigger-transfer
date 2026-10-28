"""Generated counter, late field and Arena contracts; native gates stay closed."""

from dataclasses import replace

import pytest

from games.chrono_trigger.directions.test_ds_to_steam_experimental import (
    source,
    source_slot,
    template,
)
from games.chrono_trigger.directions.test_steam_played_return import steam_capture
from games.chrono_trigger.test_title_unlock import fixture
from saveconv.core.sidecars.document import SidecarError
from saveconv.games.chrono_trigger import steam_field
from saveconv.games.chrono_trigger.adapters import ds, ds_settings
from saveconv.games.chrono_trigger.adapters.steam import SteamPayloadAdapter
from saveconv.games.chrono_trigger.adapters.steam_container import SteamContainer
from saveconv.games.chrono_trigger.directions.ds_to_steam_experimental import convert_ds_to_steam
from saveconv.games.chrono_trigger.directions.steam_to_ds_experimental import convert_steam_to_ds
from saveconv.games.chrono_trigger.planners import steam_early
from saveconv.games.chrono_trigger.planners.steam_to_ds import plan_steam_to_ds
from saveconv.games.chrono_trigger.steam_common import SteamCommon
from saveconv.games.chrono_trigger.steam_cycle import (
    CYCLE_OWNERSHIP,
    apply_ds_title,
    ending_count,
    map_ds_title,
)
from saveconv.games.chrono_trigger.steam_layout import FORMAT_ID
from saveconv.games.chrono_trigger.steam_played_return import (
    capture_played_return,
    restore_played_return,
)
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter
from saveconv.games.chrono_trigger.writers.steam_payload_writer import SteamPayloadWriter


def selected(raw: bytes) -> bytes:
    return ds.DsSaveAdapter().parse(raw).slots[0].data


def with_settings(raw: bytes) -> bytes:
    native = fixture("ds-raw")
    return raw[: ds.SETTINGS_RECORD_OFFSET] + native[ds.SETTINGS_RECORD_OFFSET :]


@pytest.mark.parametrize("count", [0, 1, 2, 99])
@pytest.mark.parametrize("epoch", ["Epoch", "EpochX"])
def test_ending_count_transfers_independently_of_generation_and_save_lineage(
    count: int,
    epoch: str,
) -> None:
    original = source_slot()
    original[0xD54:0xD56] = count.to_bytes(2, "little")
    original[0xD48:0xD4C] = (1234).to_bytes(4, "little")
    # Different Epoch byte lengths relocate both Steam completion counters.
    from saveconv.games.chrono_trigger.ds_names import encode_name

    original[0xD08:0xD18] = encode_name(epoch).ljust(16, b"\0")
    target = bytearray(template(epoch))
    roster = SteamPayloadAdapter().parse(bytes(target)).roster_offset
    target[roster + 14] = 7
    conversion, exported = convert_ds_to_steam(source(original), bytes(target))
    assert exported[roster + 14] == 7 and exported[roster + 18] == count
    assert CYCLE_OWNERSHIP in conversion.owned_field_groups
    reverse, returned = convert_steam_to_ds(exported, source())
    assert int.from_bytes(selected(returned)[0xD54:0xD56], "little") == count
    assert selected(returned)[0xD48:0xD4C] == selected(source())[0xD48:0xD4C]
    assert DsSlotWriter().apply_plan(source(), reverse) == returned


@pytest.mark.parametrize("fmt,value", [("ds-raw", 100), ("ds-raw", 256), (FORMAT_ID, 100)])
def test_unrepresentable_ending_counts_refuse(fmt: str, value: int) -> None:
    raw = source_slot() if fmt == "ds-raw" else bytearray(template())
    start, size = (0xD54, 2) if fmt == "ds-raw" else (0xB21, 1)
    raw[start : start + size] = value.to_bytes(size, "little")
    with pytest.raises(ValueError, match=r"0\.\.99"):
        ending_count(bytes(raw), fmt, 0xB0F)


@pytest.mark.parametrize("marker", [0x45, 0x4F])
def test_ng_mapping_prepares_slot_and_file_latches_but_direction_stays_closed(
    marker: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, baseline = convert_ds_to_steam(source(), template())
    steam = bytearray(baseline)
    steam[0x3D0], steam[0x3FC], steam[0x1E66] = 0x10, marker, 5
    steam[0xB1D], steam[0xB21] = 2, 3
    target = with_settings(source())
    payload = SteamPayloadAdapter().parse(bytes(steam))
    prepared = apply_ds_title(
        plan_steam_to_ds(payload, template=selected(target)), bytes(steam), target
    )
    out = DsSlotWriter().apply_plan(target, prepared)
    assert selected(out)[0x2129] == 1  # Steam-only bit 04 does not enter DS.
    assert selected(out)[0x3F7] == 0x10 and selected(out)[0x423] == marker
    assert ending_count(selected(out), "ds-raw") == 3
    assert ds_settings.title_unlocked(out)
    allowed = {ds.ds_abs(0, i) for i in range(ds.SLOT_SIZE)} | {
        ds_settings.TITLE_GATE_OFFSET,
        *range(ds.SETTINGS_RECORD_OFFSET, ds.SETTINGS_RECORD_OFFSET + 4),
    }
    assert all(a == b for i, (a, b) in enumerate(zip(target, out, strict=True)) if i not in allowed)
    with pytest.raises(ValueError, match="first-cycle"):
        convert_steam_to_ds(bytes(steam), target)
    with pytest.raises(ValueError, match="first-cycle"):
        convert_ds_to_steam(out, template())

    # Diagnostic only: inspect the dormant reverse mapping without authorizing NG+.
    def diagnostic_cycle(data: bytes, format_id: str, delta: int = 0) -> None:
        pass

    monkeypatch.setattr(steam_early, "require_first_cycle", diagnostic_cycle)
    _, returned = convert_ds_to_steam(out, template())
    assert returned[0x1E66] == 1 and returned[0xB21] == 3
    assert returned[0xB1D] == 0  # Unbound DS history cannot invent a generation.


@pytest.mark.parametrize("proof", ["none", "file", "slot"])
@pytest.mark.parametrize("already", [0, 7])
def test_ds_to_steam_common_latch_is_monotonic_and_other_globals_exact(
    proof: str, already: int
) -> None:
    raw = with_settings(source())
    if proof == "file":
        body = bytearray(raw)
        body[ds_settings.TITLE_GATE_OFFSET] = 1
        raw = ds_settings.write_settings_checksum(bytes(body))
    if proof == "slot":
        slot = bytearray(selected(raw))
        slot[0x3F7] |= 0x10
        raw = with_settings(source(slot))
    body = bytearray(range(27))
    body[2] = already
    common = SteamCommon(SteamContainer(bytes(body), b"\xa5", bytes(8)))
    mapped = map_ds_title(raw, common)
    expected = bytearray(body)
    expected[2] = already or int(proof != "none")
    assert mapped.container == replace(common.container, payload=bytes(expected))
    damaged = bytearray(raw)
    damaged[ds.SLOT_BASE + 0xD44] ^= 1
    with pytest.raises(ValueError, match="checksum"):
        map_ds_title(bytes(damaged), common)
    with pytest.raises(ds.DsAdapterError, match="slot"):
        map_ds_title(raw, common, -1)


@pytest.mark.parametrize("map_id,counter", [(0x194, 0xC3), (0x1DA, 0xD6)])
def test_proven_late_points_and_regenerated_locals_roundtrip_without_widening_counters(
    map_id: int,
    counter: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = source_slot()
    x, y = steam_field.POINTS[map_id][0]
    original[0x228], original[0x3F7] = counter, 0x80
    original[0x428:0x42D] = map_id.to_bytes(2, "little") + bytes((x, y, 0))
    # The rest of the bank is identical; only proven regenerated words differ.
    target = bytearray(template())
    target[1:0x201] = original[0x28:0x228]
    target[0x3D0] = 0x80
    sx, sy = steam_field.POINTS[map_id][1]
    target[0x401:0x406] = map_id.to_bytes(2, "little") + bytes((sx, sy, 2))
    for i in steam_field.LOCAL_WORDS[map_id]:
        target[1 + 2 * i : 3 + 2 * i] = (99).to_bytes(2, "little")
    with pytest.raises(ValueError, match="sampled"):
        convert_ds_to_steam(source(original), bytes(target))
    monkeypatch.setattr(
        steam_early, "SUPPORTED_COUNTERS", steam_early.SUPPORTED_COUNTERS | {counter}
    )
    plan, exported = convert_ds_to_steam(source(original), bytes(target))
    assert exported[0x403:0x405] == bytes((sx, sy))
    assert SteamPayloadWriter().apply_plan(bytes(target), plan) == exported
    _, returned = convert_steam_to_ds(exported, source(original))
    assert selected(returned)[0x42A:0x42C] == bytes((x, y))
    values = steam_field.normalized_values(selected(returned), "ds-raw", "ds-raw", 0xD38)
    for key, value in values.items():
        if key.startswith("native.locals."):
            i = int(key.rpartition(".")[2])
            assert (
                int.from_bytes(selected(returned)[0x28 + i * 2 : 0x2A + i * 2], "little") == value
            )
    bad = bytearray(exported)
    bad[1] ^= 1
    with pytest.raises(ValueError, match="locals differ"):
        convert_steam_to_ds(bytes(bad), source(original))
    off = bytearray(original)
    off[0x42A] += 1
    with pytest.raises(ValueError, match="save-point tile"):
        convert_ds_to_steam(source(off), bytes(target))
    # Same local indices on another map have no ownership.
    off[0x428:0x42A] = (0x19D).to_bytes(2, "little")
    with pytest.raises(ValueError, match="locals differ"):
        convert_ds_to_steam(source(off), bytes(target))


def test_played_return_cannot_restore_clear_generation_after_an_ending_count_change() -> None:
    sidecar, _, exported = steam_capture()
    played = bytearray(exported)
    played[0xD48] += 1
    played[0xD54] += 1
    with pytest.raises(SidecarError, match="unchanged ending count"):
        restore_played_return(
            sidecar, selected(source(played)), template(), source_slot=0, target_slot=5
        )


@pytest.mark.parametrize("start,end", [(0, 0), (3400, 4000), (3000, 3200)])
def test_arena_offline_sidecar_preserves_every_record_byte_and_remaining_seconds(
    start: int, end: int
) -> None:
    slot = source_slot()
    slot[0x217C:0x21E0] = bytes(range(100))
    slot[0x21EC:0x21F0] = bytes((17, 18, 19, 20))
    slot[0x2134:0x2138] = bytes((1, 2, 3, 0x0C))
    slot[0x21E0:0x21E4] = start.to_bytes(4, "little")
    slot[0x21E4:0x21E8] = end.to_bytes(4, "little")
    raw = source(slot)
    plan, exported = convert_ds_to_steam(raw, template())
    sidecar = capture_played_return(plan, selected(raw), exported)
    played = bytearray(exported)
    played[0xB1E:0xB21] = (4000).to_bytes(3, "little")
    target = source_slot()
    target[0x2137] = 1  # DS EOT bit survives independently of captured Arena bits.
    _, returned = restore_played_return(
        sidecar,
        bytes(played),
        selected(source(target)),
        source_slot=0,
        target_slot=0,
    )
    assert returned[0x217C:0x21E0] == slot[0x217C:0x21E0]
    assert returned[0x21EC:0x21F0] == slot[0x21EC:0x21F0]
    assert returned[0x2134:0x2138] == bytes((1, 2, 3, 0x0D))
    assert returned[0x21E8:0x21EC] == (4000).to_bytes(4, "little")
    for offset, stamp in ((0x21E0, start), (0x21E4, end)):
        shifted = int.from_bytes(returned[offset : offset + 4], "little")
        assert shifted - 4000 == stamp - 3457 if stamp else shifted == 0


@pytest.mark.parametrize("unlocked", [False, True])
def test_explicit_common_proof_maps_file_latch_without_inventing_slot_completion(
    unlocked: bool,
) -> None:
    _, steam = convert_ds_to_steam(source(), template())
    common_body = bytearray(27)
    common_body[2] = int(unlocked)
    common = SteamCommon(SteamContainer(bytes(common_body), b"", bytes(8)))
    target = with_settings(source())
    plan, out = convert_steam_to_ds(steam, target, source_common=common)
    assert ds_settings.title_unlocked(out) is unlocked
    assert selected(out)[0x2129] == 0
    assert selected(out)[0x3F7] & 0x10 == 0
    assert ending_count(selected(out), "ds-raw") == 0
    assert common.container.payload == bytes(common_body)
    assert DsSlotWriter().apply_plan(target, plan) == out
