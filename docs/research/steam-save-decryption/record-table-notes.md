# Steam Save Record Table Notes

Historical archive evidence; this stream is deferred. Start with the
[Steam research summary](README.md) for its current boundary and the
[restart protocol](plan.md) only if this work is selected again. Local paths,
“current” observations and proposed next steps below refer to the recorded
pass, not a fresh check of this machine.

This note captures the next stable archive-only result after the first field
map and the first candidate-band pass: the mid-file hotspot now resolves into a
regular stepped record table, and the post-name region now has a cleaner word-
level structure.

It remains a research note. The claims below are structural, not semantic
ownership.

## Inputs

- Decrypted archived slot payloads under:
  `local-data/rom-analysis/steam/decrypted/archive/`
- Local summarizer:
  `local-data/rom-analysis/steam/scripts/summarize_candidate_records.py`
- Current summary artifact:
  `local-data/rom-analysis/steam/analysis/candidate-record-summary.json`
- Prior notes:
  [initial-field-map.md](initial-field-map.md)
  and
  [candidate-structure-notes.md](candidate-structure-notes.md)
- Cross-version reference points:
  [file-format-ds.md](../../reference/file-format-ds.md)
  and
  [file-format-snes.md](../../reference/file-format-snes.md)

## Repro Path

Run:

```bash
python3 local-data/rom-analysis/steam/scripts/summarize_candidate_records.py \
  --input-dir local-data/rom-analysis/steam/decrypted/archive \
  --output-json local-data/rom-analysis/steam/analysis/candidate-record-summary.json
```

## Candidate Record Table

The earlier "mid-file hotspot band" is now better described as a fixed table:

- start offset: `0x0433`
- record stride: `0x58`
- record count: `7`
- covered range: `0x0433..0x06AA`

This is materially stronger than the earlier six-window phrasing because the
stepped records continue cleanly past the original hotspot framing and expose a
shared internal geometry.

## Why The Table Looks Real

Each of the seven records has the same stride and the same broad shape:

- a dynamic-looking head in roughly `+0x00..+0x19`
- a large invariant interior run at `+0x1A..+0x28`
- another strongly invariant tail band beginning near `+0x44`

Across the 44-slot archive, every record position keeps the same long invariant
tail region even while the head bytes evolve with progression.

Shared invariant structure visible in every record position:

- `+0x1A..+0x28`
- `+0x2A`
- `+0x2C`
- `+0x2E`
- `+0x30`
- a large tail band beginning at `+0x44`

That pattern is hard to reconcile with one flat progression blob. It fits much
better with repeated entity records that mix dynamic state with fixed per-slot
or per-entity metadata.

## Position-Specific Tail Signatures

The last four bytes of each record are especially strong anchors.

For record positions `0..5`, the final dword is constant across the entire
44-slot archive:

| Record index | Absolute start | Tail dword |
|---|---:|---:|
| `0` | `0x0433` | `0x0001202A` |
| `1` | `0x048B` | `0x0002101A` |
| `2` | `0x04E3` | `0x00030044` |
| `3` | `0x053B` | `0x00042024` |
| `4` | `0x0593` | `0x0005001C` |
| `5` | `0x05EB` | `0x00064042` |

Record `6` is the only partial exception:

- `0x00010001` in 29 archive slots
- `0x004F0001` in 14 archive slots
- `0x00000000` in 1 archive slot

Current safe interpretation:

- the table is position-aware, not just a repeated anonymous blob
- at least six positions carry fully stable per-record identity markers in the
  tail
- record `6` still behaves like the same table family, but its tail marker has
  late-game variation

## Cross-Version Relevance

This table is not field-matched to DS or SNES yet, but two cross-version facts
make it a strong next mapping target:

- the Steam table has `7` repeated records
- the DS format explicitly has `7` character status blocks and `7` character
  name entries

That is not enough to promote semantics by itself. It is enough to say the
best current hypothesis is "playable-character-like entity table" rather than
"generic progression blob."

The SNES side remains a weaker count-only analogue here because the SNES save
stores an `8 * 0x50` block array rather than a directly matching `7 * stride`
layout.

## Record 6 Behavior

The seventh record is unusually stable across much of the early and mid archive
and then diverges in later saves.

That pattern is consistent with a late-changing or late-joining entity record,
but this is still a hypothesis, not a promoted semantic claim.

## Refined Post-Name Structure

The region immediately after the repeated `Crono` / `Marle` pair is now more
usefully described as packed words rather than just "small ids and masks."

Current structure in the non-localized archive:

- `0x0B10..0x0B17`: 8-byte roster-like vector
- `0x0B18..0x0B19`: compact mask-like word
- `0x0B1A..0x0B1D`: unknown progression-sensitive word
- `0x0B1E..0x0B21`: second unknown progression-sensitive word
- `0x0B22..0x0B23`: zero in the normal archive corpus
- `0x0B24..0x0B25`: small/mask-like word

What is stable enough to say:

- the first 8 bytes are not freeform text spillover
- the vector is dominated by low ids and `0x80`-prefixed bytes
- the word at `0x0B18..0x0B19` usually evolves through values like
  `0x00C0`, `0x00E0`, `0x00E8`, `0x00F8`, `0x00FC`, and `0x00FE`, with a few
  higher-bit outliers
- the dword at `0x0B22..0x0B25` is effectively `0x????0000` in the normal
  archive, meaning the low half stays zero while the high half carries a small
  value such as `0x0002`, `0x0006`, `0x0016`, `0x003E`, `0x0040`, or `0x0046`

This strengthens the earlier interpretation that the region is
roster/availability-adjacent rather than opaque padding.

Historical follow-on DS alignment (superseded by DS joined-mask evidence):

- the low byte at `0x0B18` now shares the mask-like values `0xC0`, `0xE8`,
  `0xF8`, `0xFC`, and `0xFE` with DS slot-local `0x0D41`
- the Steam byte behaves like a coarse story-order ladder, while DS `0x0D41`
  is mixed with adjacent DS bytes and template family
- this strengthens `0x0D41` as a DS runtime/template-selection probe target,
  but does not make either field write-owned

See
[ds-steam-gate-alignment.md](../ds-steam-gate-alignment.md)
for the cross-version note.

## Localized Outlier Handling

`X12_dreamsepilogue.bin` remains a special case:

- the vehicle-name slot expands into multibyte localized text
- that shift contaminates the surrounding packed-word interpretation if the
  file is included blindly

For the packed-word structure above, the safe baseline is the non-localized
archive plus explicit treatment of `X12_dreamsepilogue.bin` as an outlier.

## Current Best Interpretation

The Steam decrypted slot payload now has two high-value candidate structures:

1. a fixed `7 * 0x58` stepped record table at `0x0433`
2. a compact roster/availability-adjacent packed region at `0x0B10`

The strongest current working hypothesis is that these two structures are
related and that the record table is character-like. That is still a working
hypothesis, not a promoted truth.

## Next Best Follow-On Work

- compare the `7 * 0x58` table against known DS character families field by
  field, not just by count
- determine whether the `0x0B10` vector order matches active-party order,
  recruitment state, or another roster view
- use a first live save to confirm whether these same structures appear in the
  generated save set without archive-label uncertainty
