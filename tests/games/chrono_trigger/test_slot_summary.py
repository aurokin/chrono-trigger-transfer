from __future__ import annotations

from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.inventory_layout import CONSUMABLES_OFFSET, KEY_ITEMS_OFFSET
from saveconv.games.chrono_trigger.slot_summary import inventory_summary, story_summary
from saveconv.games.chrono_trigger.story_state import JOINED_OFFSET

_ROSTER = bytes((0, 2, 0x80, 1, 0x80, 0x80, 0x80, 0x80, 0x80))


def _snes_world_save() -> bytes:
    slot = bytearray(snes.SLOT_SIZE)
    slot[0x5F3:0x5F5] = (0x1F1).to_bytes(2, "little")
    slot[0], slot[0x100] = 0xD0, 1  # one key item
    slot[1], slot[0x101] = 0xBD, 12  # twelve Tonics
    slot[snes.PARTY_OFFSET : snes.PARTY_OFFSET + 9] = _ROSTER
    slot[JOINED_OFFSET["snes-raw"]] = 0xE0
    slot[0x603] = 0x33
    return bytes(slot)


def _ds_field_save(*, counter: int, latch: int, items: tuple[int, ...]) -> bytes:
    slot = bytearray(ds.SLOT_SIZE)
    slot[0x428:0x42A] = (0x047).to_bytes(2, "little")
    slot[KEY_ITEMS_OFFSET : KEY_ITEMS_OFFSET + 3] = bytes((0x01, 0x50, 1))
    for index, item_id in enumerate(items):
        offset = CONSUMABLES_OFFSET + index * 4
        slot[offset : offset + 3] = item_id.to_bytes(2, "little") + bytes((3,))
    slot[ds.PARTY_OFFSET : ds.PARTY_OFFSET + 9] = _ROSTER
    slot[JOINED_OFFSET["ds-raw"]] = 0xF0
    slot[0x228] = counter
    slot[0x228 + 0x1CF] = latch
    return bytes(slot)


def test_story_summary_reads_the_position_party_and_campaign_admission() -> None:
    story = story_summary(_snes_world_save(), "snes-raw")

    assert story == {
        "counter": "0x33",
        "map_id": "0x1F1",
        "save_kind": "world",
        "new_game_plus": False,
        "joined": ["Crono", "Marle", "Lucca"],
        "active": ["Crono", "Lucca"],
        "reserve": ["Marle"],
        "campaign_source": True,
        "campaign_problems": [],
    }


def test_story_summary_explains_why_the_campaign_refuses_a_source() -> None:
    off_save_point = story_summary(_ds_field_save(counter=0x40, latch=0, items=()), "ds-raw")
    past_evidence = story_summary(_ds_field_save(counter=0xD7, latch=0x90, items=()), "ds-raw")

    assert off_save_point["save_kind"] == "field"
    assert off_save_point["campaign_source"] is False
    assert off_save_point["campaign_problems"] == [
        "field save off a save point (0x1CF&80 is clear)"
    ]
    assert past_evidence["new_game_plus"] is True
    assert past_evidence["campaign_problems"] == ["story counter is past 0xD6"]


def test_inventory_summary_lists_shared_items_in_snes_ids_and_ds_only_items_natively() -> None:
    # DS 0x4001 is the shared Tonic (SNES 0xBD); 0x40F0 is past the shared consumables.
    slot = _ds_field_save(counter=0x40, latch=0x80, items=(0x4001, 0x40F0))

    assert inventory_summary(slot, "ds-raw") == {
        "items": [{"id": "0xBD", "count": 3}],
        "key_items": [{"id": "0x5001", "count": 1}],
        "ds_only": [{"id": "0x40F0", "count": 3}],
        "errors": [],
    }
    assert inventory_summary(_snes_world_save(), "snes-raw")["items"] == [
        {"id": "0xBD", "count": 12}
    ]
