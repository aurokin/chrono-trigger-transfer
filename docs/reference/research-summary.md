# Research Summary

This document turns the collected research into actionable engineering conclusions.

## Source quality tiers used here

### Tier A — official / primary
- Nintendo product page for Chrono Trigger DS. [SRC-01]
- Square Enix product page. [SRC-02]
- DeSmuME format documentation for `.dsv`. [SRC-13]

### Tier B — open-source tooling with inspectable code
- SNES save editor source (`mcred/chrono-trigger-save-editor`). [SRC-06]
- SNES SRAM editor source (`codergal6502/EpochEditor`). [SRC-17]
- DS save editor source (`turtle-insect/ChronoTrigger`). [SRC-07] [SRC-08] [SRC-09] [SRC-10] [SRC-11] [SRC-12]
- `.dsv` conversion script (`j-tai/dsv2sav`). [SRC-18]

### Tier C — community reverse-engineering and guides
- Data Crystal SNES technical pages. [SRC-03] [SRC-04] [SRC-05]
- GameFAQs Arena guide. [SRC-14]
- Chrono Compendium event-flag note. [SRC-15]

### Tier D — public fixture archives
- RetroMaggedon SNES save archive. [SRC-19]
- FantasyAnime SNES save archive. [SRC-20]
- Zophar Chrono Trigger save archive. [SRC-21]
- GameFAQs Chrono Trigger DS save listing. [SRC-22]
- The Tech Game Chrono Trigger DS save listing. [SRC-23]
- Deth Guild direct Chrono Trigger DS raw save. [SRC-24]

## Chrono Trigger DS save sample hunt status

We checked public GitHub codebases, issue/search surfaces, and archive/download pages for machine-usable Chrono Trigger DS save samples. The outcome so far is:

- no repo-embedded DS save samples were found in the inspected save-editor / converter repositories
- no usable GitHub issue attachment or release-asset sample surfaced during the hunt
- multiple public raw DS fixtures now exist and have been validated locally
- archive/catalog pages are still useful because they may yield more controlled fixture variants

### Candidate DS sample pages

| URL | Artifact type | Directly downloadable? | Reusable in our repo? | Notes |
|---|---|---|---|---|
| http://www.dethguild.com/wp-content/uploads/files/misc_games/saves_DS/CHRONO%20TRIGGER%20SQUARE%20ENIX_01.sav | Raw DS `.sav`, 65,536 bytes | Yes | Yes | Best public DS fixture found so far. Downloaded locally, validated by `probe-fixture`, and currently tracked as an exploration fixture with sibling inspection output. |
| https://gamefaqs.gamespot.com/ds/950181-chrono-trigger/saves | Action Replay Max DS `.dst` and `.duc` save listings | Yes, once the container files are captured and the 500-byte ARDS header is stripped | Yes | We now have locally extracted raw DS saves from multiple GameFAQs entries, including 18484, 18485, 18486, and 18490 as standard 65,536-byte raw fixtures plus larger padded variants that can be trimmed safely. |
| https://drive.google.com/file/d/17fUixfyTI9gUn52EmLLXJ0pEaO8Gj0JF/view?usp=sharing | Raw DS `.sav` / DraStic-origin battery save, 65,536 bytes | Yes | Yes | Downloaded locally and validated as `ds-raw`. Useful as a public single-populated-slot fixture with custom names. |
| https://www.thetechgame.com/Downloads/id%3D67023/chrono-trigger-ds-j-r4-save.html | Archived DS save listing / likely save package | Not directly accessible during crawl; the page redirected without exposing a usable file URL | Possibly, if a mirrored download can be recovered | Useful lead, but currently lower confidence than GameFAQs because the page surface was not reachable and the site indicates a registered-user download gate |

### GitHub codebases checked for embedded samples

| Repository | What it contributes | Embedded DS save sample found? | Reusable in our repo? |
|---|---|---|---|
| `mcred/chrono-trigger-save-editor` | SNES save-editor source and checksum logic | No | Yes, as a format-reference source |
| `codergal6502/EpochEditor` | SNES editor source confirming slot size, checksum, and offsets | No | Yes, as an independent SNES corroboration source |
| `turtle-insect/ChronoTrigger` | DS editor source exposing the raw layout and offsets | No | Yes, as the best current DS raw-layout reference |
| `j-tai/dsv2sav` | `.dsv` wrapper conversion logic | No | Yes, as wrapper-model corroboration |

## High-confidence conclusions

### 1) The SNES save format is mature enough to parse confidently
Public technical sources and an open-source save editor agree on:
- raw SRAM size of 0x2000 bytes,
- three slots of 0x0A00 bytes each,
- checksum storage near the end of the file,
- stable offsets for inventory, party, names, gold, time, world, coordinates, and character blocks. [SRC-03] [SRC-04] [SRC-06]

External corroboration is now stronger than before: `EpochEditor` independently matches the same slot lengths, checksum storage, active-party offsets, save-count offset, gold offset, and empty-party sentinel behavior. [SRC-17]

**Engineering consequence:** the SNES side can be treated as a solved parser problem for an MVP.

### 2) The DS save format is only partially mapped
The DS save editor source exposes:
- a recognizable format marker in the file header,
- a visible-slot base of `0x28`,
- a slot stride of `0x2800`,
- a per-slot checksum stored at local offset `0x0000`,
- several general-field offsets,
- character-name storage,
- grouped inventory block ranges. [SRC-07] [SRC-08] [SRC-09] [SRC-10] [SRC-11] [SRC-12]

But the same public sources do **not** provide a complete, authoritative map for:
- DS story/event flags,
- precise location fields,
- DS timer/play-time storage,
- full character stat block semantics,
- an audited SNES↔DS item/equipment ID crosswalk.

**Engineering consequence:** a full destructive rewrite of a DS slot is too risky for v1.

For inventory specifically, the earlier crosswalk-only boundary has now moved:
the default `chrono_trigger.ds.default` migration profile implements deterministic,
template-aware writes for the six DS category arrays when a target template
inventory decodes cleanly. DS-exclusive items and ambiguous template state still
stay preserve-target.

### 3) `.dsv` is a wrapper, not the canonical DS payload
DeSmuME documents its `.dsv` as raw save data plus emulator-specific footer data, and explicitly says game data starts at offset `0x0000`. An independent conversion script (`dsv2sav`) and public converter tooling corroborate the same wrapper model in practice. [SRC-13] [SRC-18]

**Engineering consequence:** normalize `.dsv` to raw `.sav` internally, and re-wrap only on output if needed.

### 4) Chrono Trigger DS has DS-only content that should not be stomped
Nintendo’s official DS page confirms DS-only additions such as a new dungeon, DS Wireless Play, touch-screen support, and classic mode. [SRC-01] Community material around the Arena also shows extra gameplay state that is treated differently from the normal main-game flow. [SRC-14] Chrono Compendium additionally notes that DS/Steam versions have a separate block for new variables/event flags beyond the original memory space. [SRC-15]

**Engineering consequence:** preserve unknown DS bytes and DS-only state byte-for-byte unless a field is specifically mapped and tested.

### 5) Public fixture archives are now available for SNES-side hardening
Multiple public raw SNES save archives are usable as regression inputs after local validation. The highest-value candidate fixtures are:
- RetroMaggedon SNES save zips. [SRC-19]
- FantasyAnime raw `.srm` save sets. [SRC-20]
- Zophar raw `.srm` fixtures on the Chrono Trigger save list. [SRC-21]

These archives can strengthen byte-preservation and parser/regression coverage without changing the ship target or requiring manual save generation.

The normalized local archive now has a shortlist-backed SNES working subset:
- the baseline public seeds remain in `fixtures.snes.manifest.json`
- the FantasyAnime chapter saves now give clean early, midgame, late, Black Omen,
  and Lavos progression coverage
- the Zophar `bester` save adds a useful mixed valid/invalid-slot edge case

**Engineering consequence:** SNES hardening no longer needs blind archive mining
before it can produce useful regression work.

### 6) Public DS fixtures now exist as a small raw-save corpus, but controlled DS evidence is still thinner
Public DS save listings and small archive entries exist on GameFAQs and The Tech Game. [SRC-22] [SRC-23]
More importantly, the research pass now yielded several locally validated public DS raw fixtures:
- one live direct-download raw Chrono Trigger DS `.sav` from Deth Guild, [SRC-24]
- one public Reddit/Google Drive binary that validates locally as `ds-raw`, [SRC-25]
- and multiple raw saves extracted from public GameFAQs Action Replay `.duc` / `.dst` containers. [SRC-22]
- the current locally preserved Claude-derived mirror now also retains the surrounding Steam corpus,
  conversion notes, and source inventories under `local-data/agent-ingest/claude-findings/`
  so the original ad hoc working folder is no longer the only source of that evidence.

**Engineering consequence:** DS work is no longer blocked on the existence of any public raw fixture; it is blocked on getting the right variety of controlled fixtures for specific mapping questions.

The normalized local archive has now been dispositioned more explicitly:
- the current canonical DS analysis subset is the 64 KB raw corpus tracked by
  `local-data/agent-ingest/claude-findings/saves/fixtures.ds.manifest.json`
- that canonical subset now includes the trimmed GameFAQs raws `18311`, `18394`,
  and `22851` after probe/inspect validation
- the extracted DeSmuME flash image is preserved as a clean empty template/support
  artifact, and a final savestate carve pass did not surface any additional usable
  gameplay save beyond that erased flash blob
- the Steam `.bin` corpus is now an active research input rather than future
  inventory only, because executable-derived outer decryption works on the
  archived slot saves and on `meta.bin`
- the broader SNES chapter corpus is now explicitly a live regression-hardening
  input rather than just archival preservation
- a broader CT-012 compare sweep over the expanded DS corpus did not yield a
  cleaner story-only hotspot than the original `18484 -> 18485` pair, which
  suggests the current archive is near-exhausted for story/event narrowing
  without better controlled fixtures

## Important derived conclusions

These are not direct quotes from any one source; they are engineering inferences from the source set.

### A) Use a DS template save
Because the DS file contains known slot-local data plus unknown/opaque data, the converter should require a known-good template DS save and modify only one target slot inside it.

### A1) Prefer progression-band-aware templates over blind story-byte guesses
The current archive is now strong enough to cluster DS saves into a few coarse
progression/template bands even though story/event ownership remains incomplete.

**Engineering consequence:** the next user-facing bridge should be a
progression-band-aware template workflow rather than more blind CT-012 byte
hunting. Preserve unresolved DS story/event bytes from a compatible template,
then migrate owned player-state fields onto it.

The new missed-value pass sharpened one more conclusion: the SNES chapter corpus
already carries stable source-side `world_raw` clusters and spawn coordinates
that should feed the same progression model. The biggest remaining leverage is
therefore not more DS-only template UX, but a shared SNES↔DS coarse
progression-band model plus a portability-first matrix for high-value unresolved
fields.

### B) Ship a “safe transplant” before a “full migration”
The shipped default should continue to move only the safest fields:
- names,
- party composition,
- gold,
- save count,

while leaving:
- event flags,
- location,
- stats,
- inventory,
- extras

untouched until each mapping is verified.

The repo can still carry legacy compatibility/debug profiles, but the default
user path should stay at the validated migration boundary until each added
field group is fully justified. In practice, that means the current default
migration profile can claim template-aware inventory writes when a decoded
target template inventory is available, but should still avoid world/map writes
until world/era splitting is implemented.

That validation work is now being tracked explicitly in:
- [status-block-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/status-block-validation.md)
- [progress-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/progress-validation.md)

Recent corpus-wide CT-011 tightening adds three practical conclusions:
- DS `char_id` at `+0x00` is stable as the roster index `0..6` on populated slots,
  while erased slots use `0xFF` and corrupted slots can carry garbage.
- DS EXP at `+0x1C` behaves like a real experience field, but public edited saves
  show same-level divergence large enough that it remains preserve-target for the
  current v2 scope unless controlled fixtures later justify something stronger.
- DS MP still has no corroborated field candidate, so it remains explicitly
  `unknown` in the machine-readable offset map.
- DS bytes `+0x16/+0x17` and `+0x48/+0x49` are clearly stat-like, but the current
  checksum-valid corpus now shows multiple real populated-slot deviations,
  especially on level-99 Marle blocks, so they remain exploratory only.

Recent corpus-wide CT-012 tightening adds two practical conclusions:
- DS map ID and packed position now have enough corroboration to be promoted on
  the read side for checksum-valid slots.
- the era candidate at `0x204A` is still useful but not stable enough to
  promote, because map `474` still appears with both era values `2` and `3`
  even after expanding the corpus to 25 checksum-valid slots.

### D) Planner and writer work is now better grounded than the remaining DS reverse engineering
The external research materially reduces source risk for:
- SNES planner inputs,
- DS `.dsv` unwrap/rewrap support,
- safe template-first orchestration.

But it does **not** eliminate the need for local controlled fixtures for:
- DS party verification,
- DS item dictionaries,
- DS status blocks,
- DS story/location mapping.

### C) Preserve every unowned byte
The writer should follow a strict ownership model:
- if the converter did not intentionally map the byte, it must preserve the byte.

## Risk register

### Low risk
- SNES slot parsing
- SNES checksum writing
- DS `.dsv` wrapper strip/add
- DS slot checksum writing
- DS field patching for already-confirmed offsets

### Medium risk
- SNES name decoding edge cases
- party ID crosswalk confirmation on DS
- Unicode/Shift_JIS truncation rules

### High risk
- DS inventory conversion without confirmed DS ID dictionaries
- DS stat conversion without field map
- event/story remapping
- generating a DS save from scratch

## Recommendation to the coding agent

Treat this project as two deliverables:

### Deliverable 1 — safe converter
Implement the template-first field transplant and testing harness.

### Deliverable 2 — reverse-engineering platform
Add controlled-diff tooling and fixture generation so that remaining DS offsets can be mapped systematically.

That sequencing keeps the first delivery useful while making later expansion much easier.

## Immediate planning impact

This source pass does not close the remaining DS semantic questions, but it does strengthen the basis for:
- proceeding with field planners and capability profiles (`CT-005`)
- keeping `.dsv` handling as a dedicated wrapper layer
- optionally tightening SNES reference docs and invariants further using `EpochEditor` as an independent cross-check
- hardening SNES-side regression coverage with public raw save fixtures
- treating DS save-file hunting as a source of better controlled variants rather than as a blocker on any public DS raw fixture at all
