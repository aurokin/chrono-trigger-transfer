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

### 3) `.dsv` is a wrapper, not the canonical DS payload
DeSmuME documents its `.dsv` as raw save data plus emulator-specific footer data, and explicitly says game data starts at offset `0x0000`. An independent conversion script (`dsv2sav`) and public converter tooling corroborate the same wrapper model in practice. [SRC-13] [SRC-18]

**Engineering consequence:** normalize `.dsv` to raw `.sav` internally, and re-wrap only on output if needed.

### 4) Chrono Trigger DS has DS-only content that should not be stomped
Nintendo’s official DS page confirms DS-only additions such as a new dungeon, DS Wireless Play, touch-screen support, and classic mode. [SRC-01] Community material around the Arena also shows extra gameplay state that is treated differently from the normal main-game flow. [SRC-14] Chrono Compendium additionally notes that DS/Steam versions have a separate block for new variables/event flags beyond the original memory space. [SRC-15]

**Engineering consequence:** preserve unknown DS bytes and DS-only state byte-for-byte unless a field is specifically mapped and tested.

## Important derived conclusions

These are not direct quotes from any one source; they are engineering inferences from the source set.

### A) Use a DS template save
Because the DS file contains known slot-local data plus unknown/opaque data, the converter should require a known-good template DS save and modify only one target slot inside it.

### B) Ship a “safe transplant” before a “full migration”
A useful first version can move:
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
