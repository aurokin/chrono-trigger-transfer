# DS Runtime RAM Crosswalk

This is a bounded evidence record, not the current capability list. Use the
[mapping matrix](../overview/mapping-matrix.md) for ownership and the
[research index](README.md) for related investigations.

This note promotes derived findings from a normal melonDS DS cartridge-save
load. Raw saves, ROMs, screenshots, and RAM dumps remain ignored under
`local-data/`.

## Source Boundary

Runtime inputs:

- accepted DS save hash:
  `c20f80a409258ca169de25932efd14d81e247eee9b6fb91fe411a4e5684d3b50`
- post-load RAM dump hash:
  `f3b9a6ada696d9c412b4448e48b9574354821e604342d58fd5433d1b52b85b82`
- loaded slot: slot 3, zero-based slot index `2`
- DS slot base: `0x5028`

The run loaded slot 3 through the normal cartridge-save menu using only D-pad,
A, B, Start, and Select. No savestates or touch inputs were used.

## Address Model

RetroArch `READ_CORE_MEMORY` exposes a flat 4 MiB RAM window. For the AR and
overlay addresses already used in the repo:

```text
DS bus address = 0x02000000 + flat RAM offset
```

The strongest observed bridge is:

```text
flat_ram_offset = 0x7291c + (slot_local_offset - 0x0464)
```

This is now runtime-confirmed for observed exact-copy regions. It is not a
whole-slot memcpy model.

## Confirmed Exact Regions

| Field family | Slot-local | Flat RAM | DS bus | Width | Result |
|---|---:|---:|---:|---:|---|
| Character 0 prefix | `0x0464` | `0x7291c` | `0x0207291c` | `0x12` | Exact prefix, then diverges |
| Character 1 prefix | `0x04c4` | `0x7297c` | `0x0207297c` | `0x12` | Exact prefix, then diverges |
| Character 2 | `0x0524` | `0x729dc` | `0x020729dc` | `0x60` | Exact |
| Character 3 | `0x0584` | `0x72a3c` | `0x02072a3c` | `0x60` | Exact |
| Character 4 | `0x05e4` | `0x72a9c` | `0x02072a9c` | `0x60` | Exact |
| Character 5 | `0x0644` | `0x72afc` | `0x02072afc` | `0x60` | Exact |
| Character 6 | `0x06a4` | `0x72b5c` | `0x02072b5c` | `0x60` | Exact |
| Inventory: weapons | `0x06fc` | `0x72bb4` | `0x02072bb4` | `0x1bc` | Exact |
| Inventory: armors | `0x08b8` | `0x72d70` | `0x02072d70` | `0xc8` | Exact |
| Inventory: helmets | `0x0980` | `0x72e38` | `0x02072e38` | `0x9c` | Exact |
| Inventory: accessories | `0x0a1c` | `0x72ed4` | `0x02072ed4` | `0xec` | Exact |
| Inventory: consumables | `0x0b08` | `0x72fc0` | `0x02072fc0` | `0xac` | Exact |
| Inventory: key items | `0x0bb4` | `0x7306c` | `0x0207306c` | `0xb4` | Exact |
| Character names | `0x0c98` | `0x73150` | `0x02073150` | `0x70` | Exact |
| Epoch name area | `0x0d08` | `0x731c0` | `0x020731c0` | `0x30` | Exact |
| State/money prefix | `0x0d30` | `0x731e8` | `0x020731e8` | `0x2c` | Exact prefix, then diverges |
| NG+ adjacent area | `0x0d41` | `0x731f9` | `0x020731f9` | `0x08` | Exact |
| Money | `0x0d44` | `0x731fc` | `0x020731fc` | `0x04` | Exact `u32le`, value `6274` |

The character-band result is especially useful because it validates the
AR-derived character block base `0x0207291c` against an actual loaded cartridge
save.

## Offline Validator

The crosswalk can be exercised without launching RetroArch:

```bash
uv run ct-convert validate-ds-runtime-crosswalk path/to/chrono-trigger.sav --ds-slot 3
```

With only a DS save, the command predicts the expected runtime RAM mirrors and
hashes each observed region. With a RAM dump, it validates the exact/prefix
regions byte-for-byte and exits non-zero if any checked region diverges:

```bash
uv run ct-convert validate-ds-runtime-crosswalk path/to/chrono-trigger.sav \
  --ds-slot 3 \
  --ram-dump path/to/memory-000000-3fffff.hex
```

The command accepts binary RAM dumps and whitespace-separated byte-hex dumps.
The divergent extras / unlock regions remain research-only in the report and
do not decide pass/fail.

## Divergent Regions

The extras / unlock family did not match as a flat verbatim copy in this
post-load sample:

| Field family | Slot-local | Flat RAM | DS bus | Tested width | Result |
|---|---:|---:|---:|---:|---|
| Extras block AR anchor | `0x2056` | `0x7450e` | `0x0207450e` | `0x7d` | Not exact |
| Bestiary segment AR anchor | `0x20a3` | `0x7455b` | `0x0207455b` | `0x30` | Not exact at expected bridge |
| Unlock byte | `0x2110` | `0x745c8` | `0x020745c8` | `0x01` | Save `0xff`, RAM `0x07` |

This supports the overlay-derived interpretation that the `0x020745xx` family
contains live transformed unlock state rather than a simple save-byte mirror.
It should remain a research target, not a write-owned save surface.

## Implications

- The provisional money bridge in `action-replay-codes.md` is now confirmed by
  a normal post-load runtime sample.
- The character/status, inventory, and name bands can be used as offline
  validation anchors for future converted saves.
- `0x020745c8` should be treated as a live runtime bitfield/control byte. Its
  save-side relationship is real enough to investigate, but not direct enough
  to promote.

The machine-readable derived table is tracked in
`src/saveconv/data/ds_runtime_ram_crosswalk.json`.
