# Open Questions and Experiments

This document is intentionally blunt. These are the parts that are **not solved yet**.

## Open technical questions

## Q1 — What is the full DS item/equipment ID dictionary?
What we know:
- DS inventory categories and ranges are known.
- Each entry is `u16 id + u16 count`.
What we do not know:
- the complete ID→item-name tables in a reliable, extractable form
- whether any IDs differ by region
- which DS items correspond to which SNES items when names changed

### Current policy
Do not write DS inventory in v1.

## Q2 — What is the exact field map of the DS character status blocks?
What we know:
- there are 7 blocks
- each block starts at `0x045C + i*96`
What we do not know:
- level offset
- HP/MP offsets
- equipment offsets
- temp/base stat layout
- per-block padding or flags

### Current policy
Preserve DS status blocks in v1.

## Q3 — Where are DS story flags and location fields?
What we know:
- the DS version added new event/variable space according to Chrono Compendium’s note
- the official DS release adds extra content
What we do not know:
- a trustworthy map for the flag blocks
- location/era/coordinate fields
- postgame / NG+ semantics

### Current policy
Preserve story/location data from the DS template in v1.

## Q4 — Is the provisional DS party ordering exactly the playable-character order?
It is partially corroborated:
- 0 Crono
- 1 Marle
- 2 Lucca
- 3 Robo
- 4 Frog
- 5 Ayla
- 6 Magus
- 0x80 empty

What we now know from one real before/after party-order pair:
- `0 = Crono`
- `2 = Lucca`
- `4 = Frog`
- slot-local party bytes live at `0x0D38..0x0D3A`

What we still do not know:
- whether `1 = Marle`, `3 = Robo`, `5 = Ayla`, and `6 = Magus` are correct
- whether empty-sentinel behavior is fully characterized across all party positions
- whether adjacent unknown bytes always stay stable in a truly clean party-only experiment

The current real pair is useful but contaminated. Alongside the party-byte swap, it also changed:
- save count at local `0x0D48`
- unknown slot-local bytes at `0x0D4C`, `0x0D5C`, `0x0D70`, and `0x21E8`
- tail bytes outside the visible slot region

Extra observations from that pair:
- local `0x0D4C` and `0x21E8` changed in lockstep from `0x0D94` to `0x0D67`, which suggests duplicated metadata or a cached pointer-like value rather than an isolated party byte
- local `0x0D5C` and `0x0D70` sit in the dense structured region immediately after the known party and resource fields, so future party experiments should watch that neighborhood carefully
- the pair remained checksum-valid before and after, so the contamination is semantic, not file-corruption noise

So it is not enough to enable party writes in a release build.

### Current policy
Keep party mapping disabled in the v1-safe default profile until the fixture is complete.

## Q5 — What is the meaning of the DS bytes outside the visible slot region?
What we know:
- the visible slot base is `0x28`
- there are 3 visible slots of `0x2800`
What we do not know:
- the full semantics of bytes before `0x28`
- the full semantics of any remaining bytes beyond the visible slot blocks in a larger raw save
- whether the observed tail changes during party-order experimentation are save metadata, emulator bookkeeping, or a mirror of slot-local state

Current exploratory evidence:
- local `0x0D4C` and local `0x21E8` have matched as the same 32-bit value across every real save inspected so far
- one party-order save pair changed both of those locations in lockstep from `0x00000D94` to `0x00000D67`
- that same pair also changed local `0x0D5C`, local `0x0D70`, and tail bytes outside the visible slot region
- the early-game save and one member of the party-order pair share the same values for `0x0D4C`, `0x21E8`, `0x0D5C`, `0x0D70`, and the observed tail words even though their visible party layouts differ

Inference:
- `0x0D4C` and `0x21E8` are likely duplicated metadata, cached pointers, or save-session state rather than direct encodings of the visible active-party order
- `0x0D5C` and `0x0D70` are likely adjacent metadata or menu/session fields near the known party/resource region, not primary party bytes themselves
- the observed tail changes are more likely bookkeeping or mirrored metadata than the actual party-order source of truth

### Current policy
Preserve these bytes exactly.

## Q6 — What are the exact DS name-buffer termination and padding rules?
What we know:
- the visible character-name buffers start at `0x0C98 + i*16`
- the Epoch-name buffer starts at `0x0D08`
- currently trusted sources support writing at most 10 bytes of Shift_JIS payload
What we do not know:
- whether the 10-byte visible payload is null-terminated, length-prefixed, or fixed-width only
- whether the remaining 6 bytes of the 16-byte stride are always padding
- whether any of those remaining bytes carry metadata that must be preserved

### Current policy
Write only the confirmed visible text payload and preserve the remainder of each DS name stride unchanged.

## Recommended experiments

## Experiment E1 — verify DS party IDs
Method:
1. create a DS save where only party slot 1 changes,
2. export raw save after each change,
3. diff the target slot,
4. confirm byte values and roster order.

Current evidence:
- one real save pair changed party order from `[0, 4, 2]` to `[0, 2, 4]`
- that corroborates `0 = Crono`, `2 = Lucca`, and `4 = Frog`
- the pair also changed save count, unknown slot-local bytes, and tail bytes, so it must be treated as contaminated evidence rather than a closing proof

Deliverable:
- `verified_party_ids.json`

## Experiment E2 — verify name-buffer semantics
Method:
1. rename one character at a time in DS,
2. export raw save,
3. diff around `0x0C98 + i*16`,
4. determine termination and padding behavior,
5. confirm whether the remaining 6 bytes of each 16-byte stride carry other metadata.

Deliverable:
- `verified_name_buffers.md`

## Experiment E3 — map one DS stat block
Method:
1. capture raw save,
2. level up one character or change exactly one stat via controlled play/editor,
3. diff the relevant 96-byte block,
4. repeat for HP, MP, equipment, and level.

Deliverable:
- `verified_status_block_map.json`

## Experiment E4 — derive DS item IDs
Method:
1. make a clean DS template,
2. add exactly one item of a chosen type,
3. export raw save,
4. diff the category ranges,
5. build ID tables progressively.

Deliverable:
- `ds_item_dictionary.tsv`

## Experiment E5 — discover story/location fields
Method:
1. save on two adjacent maps without changing party or inventory,
2. diff slot-local bytes,
3. then progress exactly one story trigger and diff again,
4. separate location bytes from flag bytes.

Deliverable:
- `ds_progress_notes.md`

## Experiment E6 — SNES↔DS item crosswalk
Method:
1. obtain authoritative or verified item name lists from both versions,
2. normalize renamed labels manually where needed,
3. confirm edge cases by controlled-save tests,
4. emit a crosswalk table with confidence labels.

Deliverable:
- `snes_to_ds_item_crosswalk.tsv`

## Data collection discipline

For every experiment:
- keep the before/after raw saves,
- document exact in-game action,
- note emulator and region,
- diff both absolute and slot-local offsets,
- do not collapse multiple changes into one fixture.

## Controlled-fixture workflow

Store local DS saves under `local-data/saves/chrono-trigger-ds/`.

Suggested naming:
- `ct-ds-party-slot1-before.sav`
- `ct-ds-party-slot1-after-lucca.sav`
- `ct-ds-name-crono-before.sav`
- `ct-ds-name-crono-after-meow.sav`
- `ct-ds-item-tonic-before.sav`
- `ct-ds-item-tonic-after-plus1.sav`

Recommended command flow:
1. Baseline one save with `uv run ct-convert inspect-ds-raw path/to/save.sav`.
2. Write a reusable baseline snapshot with `uv run ct-convert snapshot-ds-raw path/to/save.sav`.
3. After one controlled in-game change, compare the pair with `uv run ct-convert compare-ds-raw before.sav after.sav`.
4. If the compare output is worth preserving, redirect it to a sibling `.compare.json` file.
5. Promote only stable findings into committed tests or docs.

Interpretation rule:
- Treat `inspect-ds-raw`, `snapshot-ds-raw`, and `compare-ds-raw` as the stable comparison workflow.
- Treat anything nested under the JSON `exploration` section as heuristic reverse-engineering support.
- `exploration.slot_state` is a heuristic triage label based on checksum state,
  placeholder-like byte patterns, and warnings. It is not a verified DS semantic field.
- `exploration.experiment_assessment` is a fixture-cleanliness hint, not a confirmed save semantic.
- Some decoded values outside `exploration` are still provisional. In particular, DS `party_active`
  names should be interpreted together with `confidence["canonical.party.active"]`, not as verified roster proof.

Valid single-variable experiment rules:
1. Change exactly one thing between the two saves.
2. Save in the same slot before and after.
3. Keep party, map, inventory, and story state unchanged unless one of those is the variable under test.
4. Preserve both raw `.sav` files and the generated `.inspect.json` baseline.
5. Treat any unrelated changed offsets as contamination until explained.

## Shipping rule

No field graduates from “preserve” to “write” until:
1. a raw offset or mapping is identified,
2. the behavior is reproduced on a controlled fixture,
3. the field is covered by an automated test,
4. the field is documented in this folder.
