# Steam Save Initial Field Map

This note records the first repo-owned field anchors recovered from the
archived Chrono Trigger Steam save corpus after validating the executable-
derived outer decrypt path.

It is intentionally narrow: only observations corroborated by repeatable local
decryption or stable repeated offsets belong here.

## Corpus Used

- Archived slot corpus:
  `local-data/agent-ingest/claude-findings/saves/steam/*.bin`
- Shared Steam metadata:
  `local-data/agent-ingest/claude-findings/saves/steam/meta.bin`
  and `common.bin`
- Local game executable:
  [Chrono Trigger.exe](/home/auro/.var/app/com.valvesoftware.Steam/.local/share/Steam/steamapps/common/Chrono%20Trigger/Chrono%20Trigger.exe)
- Local Steam crypto reference:
  [ChronoCrypto.cpp](/home/auro/code/chrono_trigger_transfer/local-data/references/ChronoMod/ChronoCrypto.cpp)

## Repro Path

The current local reproduction script lives at:

- `local-data/rom-analysis/steam/scripts/decrypt_steam_save.py`

That script reproduces the outer decrypt path against a file or directory using
the Chrono Trigger executable as the key source.

## Confirmed Outer Container Facts

- 44 archived slot saves decrypt cleanly with the executable-derived key
  schedule.
- Most archived slot files are `7896` bytes encrypted and `7888` bytes after
  dropping the 8-byte encrypted header.
- One archived slot save, `X12_dreamsepilogue.bin`, is `7904` bytes encrypted
  and `7896` bytes after the same header removal.
- `meta.bin` also decrypts with the same outer path.
- `common.bin` can be processed through the same outer path, but its decrypted
  payload is still opaque and not yet mapped.
- The archived corpus does not currently include any `key.save_%02d` files even
  though the executable references that pattern.

## Confirmed Metadata Anchor

After outer decryption, `meta.bin` begins with a JSON-like metadata prefix:

```json
{"slotInfos": [{"savedTime": "1,650,489,262"}, ... ]}
```

Current local parse result:

- `slotInfos` count: 21
- first few `savedTime` values in the archived metadata:
  - `"1,650,489,262"`
  - `"1"`
  - `"1"`
  - `"1"`
  - `"0"`
  - `"0"`

This is enough to treat `meta.bin` as a real metadata artifact rather than
opaque encrypted noise, but not enough yet to claim the entire file is JSON.
There is still non-JSON trailing content after the readable prefix.

## Confirmed Slot-Payload Anchors

### 1. Stable name table region

Across sampled decrypted slot payloads, the primary player-name region appears
at stable offsets around `0x0AD7`.

Observed offsets in multiple saves:

| Label | Decimal offset | Hex offset |
|---|---:|---:|
| `Crono` | 2775 | `0x0AD7` |
| `Marle` | 2781 | `0x0ADD` |
| `Lucca` | 2787 | `0x0AE3` |
| `Robo` | 2793 | `0x0AE9` |
| `Frog` | 2798 | `0x0AEE` |
| `Ayla` | 2803 | `0x0AF3` |
| `Magus` | 2808 | `0x0AF8` |
| `Epoch` | 2814 | `0x0AFE` |

This region is not plain null-terminated text only. In the baseline sample, it
looks like length-prefixed ASCII:

```text
05 Crono
05 Marle
05 Lucca
04 Robo
04 Frog
04 Ayla
05 Magus
05 Epoch
```

So the current safe statement is:

- the decrypted Steam slot payload contains a stable, human-readable,
  length-prefixed ASCII name table
- the table includes the seven playable-character names and usually the Epoch
  name

One sampled ending save does not contain the literal `Epoch` string at the same
offset, so the slot still needs broader validation before this becomes a full
field contract.

### 2. Repeated early header bytes

The first dword of sampled decrypted slot payloads is usually:

- `0x00000003`

Observed first-4-byte variants across the current archived corpus include:

- `0x00000003`
- `0x0000D503`
- `0x00000503`
- `0x00000703`
- `0x0000D903`

This is a useful clustering anchor, but not yet a semantic field claim.

## What This Means For The Project

- Steam is now a real third corpus, not speculative future work.
- The main blocker is no longer decryption. It is inner layout mapping.
- `meta.bin` is already promising as a save-index / timeline source.
- The name table gives the first stable Steam-side field anchor for alignment
  against DS and SNES structures.

## Immediate Follow-On Work

- classify the full `meta.bin` payload: JSON prefix plus trailing binary
- determine whether `common.bin` carries shared gameplay state or only support
  metadata
- map the rest of the name-table neighborhood
- diff decrypted slot payloads across chapter-labeled archived saves
- compare decrypted Steam anchors against the DS and SNES canonical fields
