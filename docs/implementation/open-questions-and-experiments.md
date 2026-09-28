# Open Questions and Experiments

This document is intentionally blunt. These are the parts that are **not solved yet**.

Use the [implementation plan](implementation-plan.md) for the active work
order. This file retains the question catalog and controlled-fixture methods.

## Open technical questions

## Q1 — What is the full DS item/equipment ID dictionary? **[RESOLVED]**
What we know:
- DS inventory categories and ranges are known.
- Each four-byte entry is `u16 id + u8 count + one opaque byte`; preserve the fourth byte.
- The SNES→DS crosswalk covers all 6 categories: weapons (identity mapping), armors/helmets/accessories/consumables/key items (sequential 1-based with DS category prefixes 0x1000-0x5000).
- DS-exclusive items exist (11 weapons, 7 armors, 4 helmets, 9 accessories) but are not in the crosswalk since they have no SNES source.
- Crosswalk is implemented in `src/saveconv/games/chrono_trigger/crosswalk.py` and verified against real saves.

What we still do not know:
- whether any IDs differ by region (DS JP vs DS US)
- complete ID→item-name tables (we have ID mappings but not a full name dictionary)

### Current policy
The crosswalk and deterministic template-aware merge are both integrated. The
default migration profile can now write the five ordinary DS inventory category arrays
when a decoded target template inventory is available. DS-exclusive items still
cannot be created from SNES source data and must be preserved from the target
template. The key-item array stays byte-identical with template story state;
differing source key quantities are reported as losses.

The implemented contract is documented in:
- [inventory-merge-design.md](inventory-merge-design.md)

## Q2 — What remains unresolved in DS character status?

The old archive status map misidentified HP, MP, level, and accuracy/evasion.
The [runtime mapping corrections](runtime-mapping-corrections.md) replace that
map; the [DS format reference](../reference/file-format-ds.md) lists the current
subset. SNES equipment order and max MP were also corrected against local editor
source. Current code transfers those corrected fields.

Remaining questions:
- validate transferred growth and equipment behavior across more fixtures;
- exercise transferred learned techs, TP, and magic access through gameplay;
- determine meanings of remaining padding/flags only when needed for fidelity.

EXP, next-level distance, base/effective HP, growth baselines, and combat stats
are now mapped; see [character validation](character-fidelity-validation.md).
Learned techs, TP, and magic access transfer as one guarded unit; unknown bits
and story/location state remain preserved.

## Q3 — Where are DS story flags and location fields? **[PARTIALLY RESOLVED]**
What we know:
- Timer is at slot-local `0x0D4C` (u32le, total seconds) with a mirror at `0x21E8`
- Map ID is at slot-local `0x0428` (u16le, SNES-compatible direct copy)
- The DS version added new event/variable space according to Chrono Compendium’s note
- `slot+0x0D41` is now the strongest coarse gate candidate. It shares a
  mask-like value ladder with Steam `0x0B18`, and the current ROM/static bridge
  maps RAM `0x020731F9` to this slot-local byte.
- The inferred late block `slot+0x2056..0x20D2` now has a working segment
  model: `2 + 4 + 9 + 15 + 44 + 3 + 48` bytes. The first two segments look
  like coarse family selectors, while `0x2074..0x209F` carries the densest
  archive variation.

What we still do not know:
- a trustworthy map for the story/event flag blocks
- era/world indicator (only 3 of ~7 values confirmed)
- postgame / NG+ semantics
- whether `0x0D41` represents story progress, menu availability, roster
  availability, or only a template/progression family signal
- whether the `0x2056..0x20D2` block should ever be synthesized, or only
  preserved/copied from the selected DS template

### Current policy
v2 writes timer only. DS read-side extraction now exposes map ID and packed
coordinates canonically, but world/map writes, story flags, and era remain
preserve-target until the source word is split cleanly.
The `0x0D41`, `0x2056..0x20D2`, and `0x2110` candidates are not write-owned.

## Q4 — What are the adjacent DS metadata fields near the confirmed party region? **[PARTIALLY RESOLVED]**
The active-party roster order is now verified:
- 0 Crono
- 1 Marle
- 2 Lucca
- 3 Robo
- 4 Frog
- 5 Ayla
- 6 Magus
- 0x80 empty padding marker

What we now know:
- `0x0D4C` is the play-time timer (u32le, total seconds) — confirmed by SRC-08 and empirical observation
- `0x21E8` is the timer mirror — same value, written in lockstep
- The observed lockstep change in the contaminated pair was a timer increment between saves, not pointer-like metadata

What we still do not know:
- the semantics of `0x0D5C` and `0x0D70` (adjacent to party/resource fields)
- what the observed tail changes mean outside the visible slot region

### Current policy
v2 writes timer at `0x0D4C` and mirror at `0x21E8`. Party bytes at `0x0D38-0x0D3A`. Adjacent unknown bytes preserved exactly.

## Q5 — What is the meaning of the DS bytes outside the visible slot region?
What we know:
- the visible slot base is `0x28`
- there are 3 visible slots of `0x2800`
- `0x0D4C` and `0x21E8` are now confirmed as the play-time timer and its mirror (u32le seconds)
- the lockstep change in the party-order experiment was simply the timer incrementing between saves

What we still do not know:
- the full semantics of bytes before `0x28`
- the full semantics of any remaining bytes beyond the visible slot blocks in a larger raw save
- the meaning of `0x0D5C` and `0x0D70` (adjacent metadata)
- whether the observed tail changes during party-order experimentation are save metadata, emulator bookkeeping, or a mirror of slot-local state

### Current policy
Preserve these bytes exactly (except timer at `0x0D4C` and mirror at `0x21E8`, which are now owned by the progress planner in v2).

## Q6 — What are the exact DS name-buffer termination and padding rules?
What we know:
- the visible character-name buffers start at `0x0C98 + i*16`
- the Epoch-name buffer starts at `0x0D08`
- currently trusted sources support writing at most 10 bytes of Shift_JIS payload
- an all-zero converted name truncates trial dialogue; name-specific nonzero blank encoding and its runtime gates are recorded in [name-codec validation](name-codec-validation.md)
What we do not know:
- whether the 10-byte visible payload is null-terminated, length-prefixed, or fixed-width only
- whether the remaining 6 bytes of the 16-byte stride are always padding
- whether any of those remaining bytes carry metadata that must be preserved

### Current policy
Write only the confirmed visible text payload and preserve the remainder of each DS name stride unchanged.

## Recommended experiments

## Experiment E1 — characterize metadata adjacent to the DS party region
Method:
1. create DS saves where party order changes but save slot, map, and inventory are held as constant as possible,
2. export raw save after each change,
3. diff the target slot,
4. isolate the repeated non-party changes near `0x0D4C`, `0x0D5C`, `0x0D70`, `0x21E8`, and the tail.

Current evidence:
- roster ordering is already closed by the broader public/local corpus
- one real save pair still shows repeated adjacent metadata changes worth isolating further

Deliverable:
- `ds_party_region_notes.md`

## Experiment E2 — verify name-buffer semantics
Method:
1. rename one character at a time in DS,
2. export raw save,
3. diff around `0x0C98 + i*16`,
4. determine termination and padding behavior,
5. confirm whether the remaining 6 bytes of each 16-byte stride carry other metadata.

Deliverable:
- `verified_name_buffers.md`

## Experiment E3 — map one DS stat block **[RESOLVED]**
The original archive resolution was incorrect for several fields. Runtime
cartridge-load checks corrected HP/MP/level and accuracy/evasion; see
[runtime mapping corrections](runtime-mapping-corrections.md). Subsequent [character validation](character-fidelity-validation.md) establishes
EXP/next-level distance and identifies `+0x10` as base max HP.

## Experiment E4 — derive DS item IDs **[RESOLVED]**
Resolved via crosswalk analysis of SNES→DS category ranges, verified against real save data, and implemented in `src/saveconv/games/chrono_trigger/crosswalk.py`.

## Experiment E5 — discover story/location fields
Method:
1. save on two adjacent maps without changing party or inventory,
2. diff slot-local bytes,
3. then progress exactly one story trigger and diff again,
4. separate location bytes from flag bytes.

Deliverable:
- `ds_progress_notes.md`

Current priority:
- First isolate `slot+0x0D41` with surrounding bytes `0x0D5C`, `0x0D70`, and
  `0x2110`.
- Then drill into the `slot+0x2056..0x20D2` segment family, especially the
  coarse selector bytes at `0x2056..0x205B` and high-variation segment
  `0x2074..0x209F`.
- Runtime validation should sample RAM `0x020731F9`, `0x0207450E..0x0207458A`,
  and `0x020745C8` only after a slot has been fully loaded in-game.

## Experiment E6 — SNES↔DS item crosswalk **[RESOLVED]**
Resolved as a read-side crosswalk. The crosswalk uses structural rules (identity for weapons, sequential 1-based for all other categories) rather than name-matching, which sidesteps the renamed-label problem entirely. Implemented in `src/saveconv/games/chrono_trigger/crosswalk.py`. Verification: consumable IDs name-matched 22/24 against 100% save extraction; equipment decoded across 3 real saves.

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
4. If the pair belongs to a tracked family, record matching manifest
   `experiment` metadata on both saves:
   same `family`, paired `before`/`after` roles, and narrow `focus_domains`.
5. If the compare output is worth preserving, redirect it to a sibling `.compare.json` file.
6. Promote only stable findings into committed tests or docs.

Interpretation rule:
- Treat `inspect-ds-raw`, `snapshot-ds-raw`, and `compare-ds-raw` as the stable comparison workflow.
- Treat anything nested under the JSON `exploration` section as heuristic reverse-engineering support.
- `exploration.slot_state` is a heuristic triage label based on checksum state,
  placeholder-like byte patterns, and warnings. It is not a verified DS semantic field.
- `exploration.experiment_assessment` is a fixture-cleanliness hint, not a confirmed save semantic.
- `exploration.experiment_assessment.change_profile` is a quick controlled-pair
  label, not a proof of what changed semantically.
- Some decoded values outside `exploration` are still provisional, but DS `party_active`
  is now treated as verified when `confidence["canonical.party.active"] == "confirmed"`.
- The corrected DS status subset, including MP and accuracy/evasion, appears in
  `slots[].characters`; EXP remains exploratory.
- Confirmed DS timer seconds may appear in `slots[].progress.timer`.
- Confirmed DS map ID and packed position may appear in
  `slots[].progress.world` and `slots[].progress.position`.
- The era candidate remains exploratory under `exploration.progress_candidates`.
- `slot_changes[*].watch_window_hits` and
  `slot_changes[*].status_candidate_family_hits` are prioritization aids for
  CT-012 and CT-011 follow-up, not promotion evidence by themselves.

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
