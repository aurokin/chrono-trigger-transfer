# Steam Save Candidate Structure Notes

Historical archive evidence; this stream is deferred. Start with the
[Steam research summary](README.md) for its current boundary and the
[restart protocol](plan.md) only if this work is selected again. Local paths,
“current” observations and proposed next steps below refer to the recorded
pass, not a fresh check of this machine.

This note records the next layer of post-decrypt structure clues from
chapter-to-chapter diffs across the archived Steam slot corpus.

It deliberately stops short of semantic claims. The goal here is to capture
repeatable change bands that are good next mapping targets.

The follow-on note
[record-table-notes.md](record-table-notes.md)
now tightens Candidate Band A into a fixed stepped table and refines the
post-name region into packed words.

## Inputs

- Decrypted archived slot payloads under:
  `local-data/rom-analysis/steam/decrypted/archive/`
- First-pass field anchors in
  [initial-field-map.md](initial-field-map.md)
- Local helper for pairwise comparison:
  `local-data/rom-analysis/steam/scripts/compare_decrypted_slots.py`

## Pair Set Used

The current candidate notes are grounded in diffs between selected
chapter-labelled saves:

- `01_millenialfair.bin -> 02_thequeenreturns.bin`
- `02_thequeenreturns.bin -> 03_avanishedprincess.bin`
- `08_thederelictfactory.bin -> 09_theendoftime.bin`
- `13_therareredrock.bin -> 14_footprintsfollow.bin`
- `18_forwardtothepast.bin -> 19_unnaturalselection.bin`
- `24_whatliesbeyond.bin -> 25_lavosbeckons.bin`
- `28_thefatedhour.bin -> 29_dreamsend.bin`
- `X11_reunion.bin -> X12_dreamsepilogue.bin`

## Candidate Band A: Repeating Mid-File Progression Records

The decrypted slot payload has a highly repeatable progression-sensitive band
from roughly `0x0440` through `0x062F`.

Within that band, the strongest recurring change windows currently center on:

- `0x0441..0x0476`
- `0x048C..0x04CE`
- `0x04E4..0x0526`
- `0x053C..0x057E`
- `0x0594..0x05D6`
- `0x05EC..0x062E`

Observations:

- These windows recur in a regular stepped pattern.
- Several chapter-to-chapter transitions touch the same subwindows repeatedly,
  even when the exact changed bytes differ.
- The windows frequently appear as paired subregions separated by about `0x30`.
- The overall stepping strongly suggests repeated records or repeated logical
  families rather than one flat story blob.

Current safe interpretation:

- this band is one of the best current candidates for per-entity or
  progression-sensitive record structures
- it is worth testing against known DS/SNES character or roster state
- it is **not** yet safe to call it "character blocks", "inventory blocks",
  or any other specific semantic family

## Candidate Band B: Roster / Availability-Adjacent Region Near `0x0B10`

The first pass already identified a structured region at `0x0B10..0x0B19`
immediately after the repeated `Crono` / `Marle` pair in the name table
neighborhood.

Diffing chapter-labelled saves strengthens that region materially:

- early progression pairs often change `0x0B10..0x0B12` and `0x0B18..0x0B24`
- later progression pairs can widen those changes to most or all of
  `0x0B10..0x0B24`
- the ending save transition `X11 -> X12` expands the changed span further to
  about `0x0AFD..0x0B28`, which matches the localized vehicle-name change plus
  adjacent structured bytes

Examples:

- `01 -> 02` merged changes include `0x0B10..0x0B12` and `0x0B18..0x0B24`
- `18 -> 19` merged changes include `0x0B10..0x0B15` and `0x0B1E..0x0B24`
- `X11 -> X12` merged changes include `0x0AFD..0x0B28`

Current safe interpretation:

- this is a real compact structure immediately adjacent to the localized name
  table
- it likely carries roster, availability, formation, or other party-adjacent
  state
- the byte pattern is too structured to dismiss as padding
- semantics remain ambiguous until live Steam saves or stronger cross-reference
  work closes the loop

Additional constraint after excluding the localized ending-save outlier
`X12_dreamsepilogue.bin`:

- bytes `0x0B10..0x0B17` now mostly range over small ids and `0x80`-prefixed
  values
- bytes `0x0B18` currently range over `0xC0`, `0xE0`, `0xE8`, `0xF8`,
  `0xFC`, and `0xFE`
- byte `0x0B19` currently ranges over `0x00`, `0x06`, and `0x10`

That strengthens the "structured roster/availability-adjacent state" reading
and weakens the idea that this region is just opaque spillover from nearby
text.

## Candidate Band C: `meta.bin` Is Mostly Metadata, Not Payload

`meta.bin` now looks much more like a metadata sidecar than a gameplay-state
container:

- after outer decryption it begins with a JSON-like `slotInfos` prefix
- the readable prefix is currently 447 bytes long
- only 9 bytes of trailing binary remain after that prefix in the archived
  corpus

Current safe interpretation:

- `meta.bin` is likely closer to save-index / timestamp / slot-summary metadata
  than to the main gameplay payload
- the main gameplay structure work should stay focused on the slot `.bin`
  payloads and on `common.bin`

## What Looks Less Promising Right Now

- plain-string hunting outside the name table has low yield so far
- there is no obvious second large human-readable field family elsewhere in the
  decrypted slot payload
- `common.bin` still does not expose an equally clean text or JSON anchor after
  outer decryption

## Next Best Mapping Moves

- compare the six repeating mid-file windows against known SNES/DS
  per-character families
- test whether the `0x0B10..0x0B24` region tracks active roster changes,
  recruitment, or formation changes in a live save set
- classify `common.bin` before assuming the slot files are fully self-contained
- use localized-name variants to learn the text encoding contract for the Steam
  name table
