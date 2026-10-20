from games.chrono_trigger.synthetic import initialize_save
from saveconv.core.policies.capability_profiles import CHRONO_TRIGGER_DS_DEFAULT
from saveconv.core.policies.mismatch_policy import compatible_policy
from saveconv.games.chrono_trigger.adapters import ds, snes
from saveconv.games.chrono_trigger.planners.inventory import InventoryPlanner
from saveconv.games.chrono_trigger.writers.ds_slot_writer import DsSlotWriter


def test_inventory_count_is_one_byte_and_neighbor_is_preserved() -> None:
    source_bytes = bytearray(snes.FILE_SIZE)
    source_bytes[0] = 0xBD
    source_bytes[0x100] = 4
    source_adapter = snes.SnesSaveAdapter()
    source = source_adapter.extract_ir(
        source_adapter.parse(snes.write_snes_checksums(bytes(source_bytes))),
        0,
    )
    raw = bytearray(ds.MIN_FILE_SIZE)
    initialize_save(raw, "ds-raw")
    raw[4 : 4 + len(ds.FILE_HEADER_MARKER_BYTES)] = ds.FILE_HEADER_MARKER_BYTES
    weapon = ds.SLOT_BASE + ds.WEAPONS_OFFSET
    consumable = ds.SLOT_BASE + ds.CONSUMABLES_OFFSET
    raw[weapon : weapon + 8] = bytes.fromhex("01 00 02 A5 00 00 00 AA")
    raw[consumable : consumable + 4] = bytes.fromhex("01 40 01 5A")
    template = ds.write_ds_slot_checksum(bytes(raw), 0)
    target_adapter = ds.DsSaveAdapter()
    target = target_adapter.extract_ir(target_adapter.parse(template), 0)

    assert target.canonical["inventory"]["native_items"] == [
        {"category": "weapon", "ds_id": 1, "count": 2},
        {"category": "consumable", "ds_id": 0x4001, "count": 1},
    ]
    plan = InventoryPlanner().build_plan(
        source=source,
        source_slot=0,
        target=target,
        target_slot=0,
        profile=CHRONO_TRIGGER_DS_DEFAULT,
        policy=compatible_policy(),
    )
    output = DsSlotWriter().apply_plan(template, plan)

    assert output[weapon : weapon + 8] == bytes.fromhex("01 00 02 A5 00 00 00 AA")
    assert output[consumable : consumable + 4] == bytes.fromhex("01 40 04 5A")
    assert all(write.length == 1 for write in plan.writes if write.field.endswith(".count"))
    for _, start, capacity in ds.INVENTORY_LAYOUT:
        for index in range(capacity):
            opaque = ds.SLOT_BASE + start + 4 * index + 3
            assert output[opaque] == template[opaque]
