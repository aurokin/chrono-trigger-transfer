# Pseudocode

## SNES checksum

Based on the open-source SNES editor. [SRC-06]

```python
def recompute_snes_checksums(raw: bytearray) -> None:
    SLOT_SIZE = 0x0A00
    CHECKSUM_BASE = 0x1FF0

    for slot_index in range(3):
        slot_start = slot_index * SLOT_SIZE
        slot_end = slot_start + SLOT_SIZE

        checksum = 0
        # 16-bit little-endian words across the whole slot
        for pos in range(slot_end - 2, slot_start - 1, -2):
            word = raw[pos] | (raw[pos + 1] << 8)
            if checksum > 0xFFFF:
                checksum -= 0xFFFF
            checksum += word

        checksum &= 0xFFFF
        out = CHECKSUM_BASE + slot_index * 2
        raw[out] = checksum & 0xFF
        raw[out + 1] = (checksum >> 8) & 0xFF
```

## DS slot checksum

Based on the DS save editor source. [SRC-07]

```python
def recompute_ds_slot_checksum(raw: bytearray, slot_index: int) -> None:
    SLOT_BASE = 0x28
    SLOT_SIZE = 0x2800

    start = SLOT_BASE + slot_index * SLOT_SIZE
    checksum = sum(raw[start + 0x04 : start + SLOT_SIZE])

    raw[start + 0x00] = checksum & 0xFF
    raw[start + 0x01] = (checksum >> 8) & 0xFF
    raw[start + 0x02] = (checksum >> 16) & 0xFF
    raw[start + 0x03] = (checksum >> 24) & 0xFF
```

## DeSmuME `.dsv` unwrap

Based on DeSmuME’s documented footer format. [SRC-13]

```python
DSV_COOKIE = b"|-DESMUME SAVE-|"

def unwrap_dsv(dsv: bytes) -> bytes:
    cookie_pos = dsv.rfind(DSV_COOKIE)
    if cookie_pos < 0:
        raise ValueError("not a DSV file")

    footer_start = cookie_pos - 24  # 6 u32 fields before the 16-byte cookie
    padded_size = int.from_bytes(dsv[footer_start + 4 : footer_start + 8], "little")

    if padded_size <= 0 or padded_size > len(dsv):
        raise ValueError("invalid DSV padded_size")

    return dsv[:padded_size]
```

## DS local-to-absolute address helper

Based on `SaveData.cs`. [SRC-07]

```python
def ds_abs(slot_index: int, local_offset: int) -> int:
    return 0x28 + slot_index * 0x2800 + local_offset
```

## Template-first patch flow

```python
def convert_snes_slot_to_ds_template(snes_raw, snes_slot, ds_template_raw, ds_slot):
    snes = parse_snes_file(snes_raw)
    ds = parse_ds_raw(ds_template_raw)

    ir = extract_snes_slot_ir(snes, snes_slot)
    plan = build_patch_plan(ir, policy="compatible")

    out = bytearray(ds.raw_bytes)

    apply_name_patch(out, ds_slot, plan)
    apply_epoch_name_patch(out, ds_slot, plan)
    apply_money_patch(out, ds_slot, plan)
    apply_save_count_patch(out, ds_slot, plan)

    if plan.enable_party:
        apply_party_patch(out, ds_slot, plan)

    recompute_ds_slot_checksum(out, ds_slot)
    return bytes(out)
```
