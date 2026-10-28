"""Bounded field coordinate rebases, separate from late native admission."""

import pytest

from games.chrono_trigger.directions.test_ds_to_steam_experimental import (
    source,
    source_slot,
    template,
)
from games.chrono_trigger.directions.test_steam_fix import selected
from saveconv.games.chrono_trigger import steam_field
from saveconv.games.chrono_trigger.directions.ds_to_steam_experimental import convert_ds_to_steam
from saveconv.games.chrono_trigger.directions.steam_to_ds_experimental import convert_steam_to_ds
from saveconv.games.chrono_trigger.planners import steam_early
from saveconv.games.chrono_trigger.steam_played_return import (
    capture_played_return,
    restore_played_return,
)


def field_records(map_id: int) -> tuple[bytearray, bytes]:
    slot = source_slot()
    slot[0x228], slot[0x3F7] = 0x5D, 0x80
    ds_xy = steam_field.POINTS[map_id][0]
    slot[0x428:0x42D] = map_id.to_bytes(2, "little") + bytes((*ds_xy, 2))
    target = bytearray(template())
    target[1:0x201] = slot[0x28:0x228]
    # Different template map; only the regenerated words may differ.
    for word in steam_field.LOCAL_WORDS[map_id]:
        slot[0x28 + word * 2 : 0x2A + word * 2] = (0x1234).to_bytes(2, "little")
    return slot, bytes(target)


@pytest.mark.parametrize("map_id", [0x095, 0x130, 0x17C, 0x189, 0x19D])
def test_getters_replace_only_proven_words_across_template_maps(map_id: int) -> None:
    slot, target = field_records(map_id)
    ds_xy, steam_xy = steam_field.POINTS[map_id]
    plan, exported = convert_ds_to_steam(source(slot), target)
    assert exported[0x403:0x405] == bytes(steam_xy)
    for word, value in zip(steam_field.COORDINATE_WORDS[map_id], steam_xy, strict=True):
        assert int.from_bytes(exported[1 + 2 * word : 3 + 2 * word], "little") == value
    owned = {i for w in plan.writes for i in range(w.offset, w.offset + w.length)}
    assert all(
        a == b for i, (a, b) in enumerate(zip(target, exported, strict=True)) if i not in owned
    )
    _, out = convert_steam_to_ds(exported, source(slot))
    assert selected(out)[0x42A:0x42C] == bytes(ds_xy)


@pytest.mark.parametrize("map_id", [0x095, 0x130, 0x17C, 0x189, 0x19D])
def test_elapsed_played_return_rebuilds_locals_on_another_template_map(map_id: int) -> None:
    slot, target = field_records(map_id)
    plan, exported = convert_ds_to_steam(source(slot), target)
    sidecar = capture_played_return(plan, selected(source(slot)), exported)
    played = bytearray(exported)
    played[0xB1E] += 1
    _, returned = restore_played_return(
        sidecar, bytes(played), selected(source()), source_slot=0, target_slot=0
    )
    assert returned[0x42A:0x42C] == bytes(steam_field.POINTS[map_id][0])
    for word, value in zip(
        steam_field.COORDINATE_WORDS[map_id], steam_field.POINTS[map_id][0], strict=True
    ):
        assert int.from_bytes(returned[0x28 + 2 * word : 0x2A + 2 * word], "little") == value


@pytest.mark.parametrize("map_id", [0x095, 0x130, 0x17C, 0x189, 0x19D])
def test_unrelated_words_and_off_point_positions_do_not_acquire_ownership(map_id: int) -> None:
    slot, target = field_records(map_id)
    slot[0x28] ^= 1
    with pytest.raises(ValueError, match=rf"locals differ.*map {map_id:03X}; words 0"):
        convert_ds_to_steam(source(slot), target)
    slot[0x28] ^= 1
    slot[0x42A] += 1
    with pytest.raises(ValueError, match="save-point tile"):
        convert_ds_to_steam(source(slot), target)


def test_normalization_and_native_chapter_qualification_are_independent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    slot, target = field_records(0x19D)
    slot[0x228] = 0xC6
    with pytest.raises(ValueError, match="sampled campaign"):
        convert_ds_to_steam(source(slot), target)
    monkeypatch.setattr(steam_early, "SUPPORTED_COUNTERS", steam_early.SUPPORTED_COUNTERS | {0xC6})
    _, diagnostic = convert_ds_to_steam(source(slot), target)
    assert diagnostic[0x201] == 0xC6
