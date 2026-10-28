"""Blackbird's idle cell owns getters, while confiscation scratch stays local."""

import pytest

from games.chrono_trigger.directions.test_ds_to_steam_experimental import (
    source,
    source_slot,
    template,
)
from games.chrono_trigger.directions.test_steam_fix import selected
from saveconv.games.chrono_trigger.adapters.steam import SteamPayloadAdapter
from saveconv.games.chrono_trigger.directions.ds_to_steam_experimental import convert_ds_to_steam
from saveconv.games.chrono_trigger.directions.steam_to_ds_experimental import convert_steam_to_ds
from saveconv.games.chrono_trigger.ds_names import encode_name
from saveconv.games.chrono_trigger.steam_played_return import (
    capture_played_return,
    restore_played_return,
)


def cell_records() -> tuple[bytearray, bytearray]:
    slot = source_slot()
    slot[0x228], slot[0x2D7], slot[0x2E2], slot[0x3F7] = 0xCF, 0x40, 1, 0x80
    slot[0x2EF:0x2F2] = slot[0xD38:0xD3B] = bytes((1, 5, 2))
    slot[0xD3B:0xD41], slot[0xD41] = bytes([0x80]) * 6, 0x64
    slot[0x428:0x42D] = bytes((0x73, 1, 21, 10, 2))
    slot[0x28:0x228] = bytes(512)
    slot[0x2137] = 0x80
    for member in range(3):
        for offset, item in ((0x2E3, 0x2001), (0x2E5, 0x1001), (0x216D, 1), (0x216F, 0x3001)):
            start = offset + member * 4
            slot[start : start + 2] = item.to_bytes(2, "little")
    _, target = convert_ds_to_steam(source(), template())
    steam = bytearray(target)
    steam[0x201:0x401] = slot[0x228:0x428]
    steam[0x401:0x406] = slot[0x428:0x42D]
    steam[0x1E74] = 0x80
    steam[1:0x201] = slot[0x28:0x228]
    return slot, steam


def test_cell_preserves_bounded_scratch_and_regenerates_getters_with_bound_returns() -> None:
    slot, target = cell_records()
    for word in (*range(12, 19), *range(30, 36)):
        slot[0x28 + word * 2 : 0x2A + word * 2] = (0x1234).to_bytes(2, "little")
    for word in (*range(20, 25), 26):
        slot[0x28 + word * 2] = 1
    target[0x1FF] = 3
    plan, exported = convert_ds_to_steam(source(slot), bytes(target))
    assert exported[1:0x201] == (
        target[1:15] + bytes((1, 0, 5, 0, 2, 0, 21, 0, 10, 0)) + target[25:0x201]
    )
    assert all(w.offset < 25 or w.offset >= 0x201 for w in plan.writes if w.offset < 0x201)
    _, reversed_save = convert_steam_to_ds(exported, source(slot))
    assert selected(reversed_save)[0x40:0x4E] == slot[0x40:0x4E]
    for conversion, original, output in (
        (plan, selected(source(slot)), exported),
        (convert_steam_to_ds(exported, source(slot))[0], exported, selected(reversed_save)),
    ):
        sidecar = capture_played_return(conversion, original, output)
        _, restored = restore_played_return(sidecar, output, original, source_slot=0, target_slot=0)
        assert restored == original


@pytest.mark.parametrize("word,byte", [(19, 0), (20, 1), (26, 1), (36, 0)])
def test_unknown_words_and_getter_high_bytes_still_refuse(word: int, byte: int) -> None:
    slot, target = cell_records()
    slot[0x28 + 2 * word + byte] = 1
    with pytest.raises(ValueError, match="locals differ"):
        convert_ds_to_steam(source(slot), bytes(target))


@pytest.mark.parametrize(
    "offset,value",
    [(0x2D7, 0), (0x2E2, 0x11), (0x2E2, 0x80), (0x2137, 0), (0x226, 1), (0x2EF, 0)],
)
def test_incomplete_confiscation_animation_and_unqualified_owners_refuse(
    offset: int, value: int
) -> None:
    slot, target = cell_records()
    slot[offset] = value
    with pytest.raises(ValueError, match="Blackbird"):
        convert_ds_to_steam(source(slot), bytes(target))


def test_cell_requires_its_save_point_and_confiscation_party() -> None:
    slot, target = cell_records()
    slot[0x42A] = 22
    with pytest.raises(ValueError, match="save-point tile"):
        convert_ds_to_steam(source(slot), bytes(target))
    slot[0x42A], slot[0x2EF] = 21, 3
    with pytest.raises(ValueError, match="confiscation owners"):
        convert_ds_to_steam(source(slot), bytes(target))
    slot[0x2EF], target[0x201] = 1, 0x5D
    target[0x401:0x403] = bytes((0x30, 1))
    with pytest.raises(ValueError, match="matching cell"):
        convert_ds_to_steam(source(slot), bytes(target))


def test_cell_latch_uses_dynamic_name_layout_in_both_directions() -> None:
    slot, target = cell_records()
    names = ("CronoX", "MarleX", "LuccaX", "RoboX", "FrogX", "Ayla", "Magus", "Epoch")
    for index, name in enumerate(names):
        slot[0xC98 + 16 * index : 0xCA8 + 16 * index] = encode_name(name).ljust(16, b"\0")
    strings = b"".join(bytes([len(name)]) + name.encode() for name in (*names, *names[:2]))
    target = target[:0xAD6] + strings + target[0xB0F:]
    assert SteamPayloadAdapter().parse(bytes(target)).delta == 7
    _, exported = convert_ds_to_steam(source(slot), bytes(target))
    assert exported[0x1E7B] == 0x80
    _, returned = convert_steam_to_ds(exported, source(slot))
    assert selected(returned)[0x2137] == 0x80


@pytest.mark.parametrize("platform,word", [("ds", 7), ("ds", 10), ("steam", 7), ("steam", 10)])
def test_regenerated_getters_require_the_observed_zero_high_bytes(platform: str, word: int) -> None:
    slot, target = cell_records()
    (slot if platform == "ds" else target)[(0x28 if platform == "ds" else 1) + 2 * word + 1] = 1
    with pytest.raises(ValueError, match="Blackbird"):
        convert_ds_to_steam(source(slot), bytes(target))
