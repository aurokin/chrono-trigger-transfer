# Scope and Goals

## In scope

Build a converter for **Chrono Trigger SNES save data to Chrono Trigger DS save data**.

The deliverable should be a small library plus a CLI, or equivalent, that can:

1. read a Chrono Trigger SNES SRAM save,
2. read a Chrono Trigger DS raw save or DeSmuME `.dsv`,
3. patch one DS slot using a controlled conversion policy,
4. recompute any required checksums,
5. write a valid DS save back out.

## Explicit product goal

Let a player who progressed on the SNES version continue on the DS version **without losing the DS save container, without corrupting the slot, and without accidentally destroying DS-only content**.

## Out of scope for this folder

These may come later, but they are not required for the first Chrono Trigger handoff:

- support for other games,
- generic JRPG save-conversion abstractions beyond what Chrono Trigger itself needs,
- savestate conversion,
- PlayStation/mobile/Steam support,
- reverse conversion DS → SNES,
- generating a DS save from nothing,
- editing or synthesizing DS-only extra-content state,
- hardcoding assumptions about the unknown parts of the DS save.

## Non-goals for v1

A v1 shipping build should **not** try to do all of the following unless the missing research gets filled in:

- remap story/event flags,
- remap precise map position,
- remap play time to a DS-native timer field,
- remap every item/equipment slot,
- remap every character stat block to DS format,
- unlock Lost Sanctum / Dimensional Vortex / Arena progress.

## Design constraints

### Safety first
If a field is not confidently mapped, preserve the DS template bytes.

### Raw-save first
Canonical internal IO should be:
- SNES raw SRAM (`.srm` / raw `.sav`)
- DS raw cart save (`.sav`)

Support `.dsv` only through a wrapper adapter, because DeSmuME documents `.dsv` as raw save data plus a footer.

### Single-game focus
The internal architecture may be adapter-based, but the implementation should optimize for Chrono Trigger first.

### Reproducibility
Every confirmed behavior should be represented in tests:
- slot count,
- slot size,
- checksum behavior,
- wrapper strip/add,
- byte-preservation rules.

## Acceptance criteria for the first useful release

A build counts as successful when all of the following are true:

1. It loads a valid SNES save with 3 slots.
2. It loads a valid DS raw save and a DS `.dsv`.
3. It writes back a DS save that still opens in emulator/game.
4. The selected DS target slot shows the intended names, party, money, and save count.
5. All non-target DS bytes remain unchanged except for checksum or wrapper bytes that must change.
6. The converter refuses unsupported or malformed inputs with specific error messages.

## Product recommendation

Make the user provide a **known-good DS template save** for the same region/version they intend to play. The converter should patch exactly one target slot inside that template.

That avoids guessing at:
- global/system areas,
- DS-only extras,
- unknown tail bytes,
- region-specific quirks.

