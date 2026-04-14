# Stream 2: SNES ROM Cross-Reference

SNES-side save semantics are already well-understood at the byte level, but
the DS format notes state the DS map word at `0x0428` is a direct copy of
the SNES world word, and the mcred reference editor exposes additional SNES
offsets (world byte at `0x5F3`, position at `0x5F5`/`0x5F6`) that map
directly onto DS slot semantics we have not yet resolved.

That link means the SNES ROM can close several DS `candidate` questions
without touching the DS binary at all.

This stream is intentionally smaller than Stream 1. It only exists to answer
questions that cross the SNES ↔ DS boundary.

## Scope

Use the SNES CT ROM and existing SNES-side reference material to resolve
the value domains and encodings of fields that the DS save inherits
verbatim.

## Questions Closed By This Stream If Successful

- What are the legal values of the SNES world/era byte, and how do they map
  onto the DS era candidate at `0x204A`?
- Which bits (if any) of the DS map word `0x0428` encode era versus room,
  and where does the game read them at runtime?
- Which SNES SRAM offsets hold story/event flags, and do the equivalent
  offsets exist verbatim in the DS slot layout?

## Primary Inputs

- `local-data/roms/Chrono Trigger (USA) [SNES].sfc` (4 MB, already on disk)
- mcred SNES editor field map in
  [Party.go](/home/auro/code/chrono_trigger_transfer/local-data/references/mcred-chrono-trigger-save-editor/internal/app/party/Party.go)
- EpochEditor SRAM layout in
  [SramConstants.cs](/home/auro/code/chrono_trigger_transfer/local-data/references/EpochEditor/src/EpochEditor.SramUtilities/SramConstants.cs)
- mcred location table in
  [Locations.go](/home/auro/code/chrono_trigger_transfer/local-data/references/mcred-chrono-trigger-save-editor/internal/app/locations/Locations.go)

## Supporting Inputs

- Public Data Crystal CT (SNES) RAM map at datacrystal.tcrf.net.
- The known SNES ↔ DS direct-copy claims in
  [docs/reference/file-format-ds.md](/home/auro/code/chrono_trigger_transfer/docs/reference/file-format-ds.md)
- [docs/implementation/progress-validation.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/progress-validation.md)
  for the current DS-side progress boundary.

## Required Tooling

- Any 65c816 disassembler: `bsnes-plus`, `Mesen-S`, or `asar` for
  cross-check.
- Alternative: radare2 with 65816 plugin.
- Existing community CT (SNES) disassembly projects (e.g. Temporal Flux) are
  valuable as secondary references but not required to start.

## Working Directory

All extracted artifacts live under `local-data/rom-analysis/snes/`
(gitignored). Findings flow back into this file and downstream into
`data/confirmed_ds_offsets.json` only via the existing promotion gate.

## Phase Plan

### Phase 1: Anchor The Existing Evidence

Goal: confirm mcred/EpochEditor's SNES offsets match what the SNES game
actually loads and stores.

Method:
1. Load the SNES ROM in a disassembler.
2. Find references to the SRAM bank (typically `$700000..$7FFFFF`).
3. Confirm the known SRAM offsets (`0x580` member bytes, `0x5E6` hours,
   `0x5F3` world, `0x5F5` posX, `0x5F6` posY) are loaded/stored as expected.

Exit criteria:
- At least five known-offset fields are anchored in SNES code with ROM
  addresses.

### Phase 2: Resolve The World/Era Question

Goal: a complete table of legal SNES world byte values with the in-game
label each value represents.

Method:
1. Find all reads of `SRAM + 0x5F3`.
2. Find the lookup tables the game uses to translate world byte into
   palette / music / NPC state / map-room overlay.
3. Enumerate the values observed in those lookups and cross-reference
   against:
   - the DS era candidate at `0x204A` (`2`, `3`, `5` observed so far),
   - mcred's location table entries `0x01F0..0x01F7` (the named era
     entries).

Exit criteria:
- `local-data/rom-analysis/snes/notes/world-byte-values.json` lists every
  legal SNES world value with its label.
- A clear yes/no answer exists for whether DS `0x204A` is the same field
  or a re-encoded variant.

### Phase 3: Story/Event Flag Hunt

Goal: locate the SNES story/event flag block and check whether its DS
equivalent appears at the same slot-local offset.

Method:
1. Find a small set of early story flags by searching for writes
   immediately after known plot triggers (Crono meeting Marle, Leene Bell
   seen, Lavos cutscene). Community resources catalog many of these.
2. Dump the SNES slot-local offset range that contains those writes.
3. Compare to the DS slot-local hotspots from the archive pass:
   `0x10AF..0x1163`, `0x13FB..0x15E2`, `0x1818..0x18AB`, `0x204A..0x2138`.
4. Flag any clean 1:1 offset match as a candidate for Stream 1 to confirm
   in ARM9 disassembly.

Exit criteria:
- The SNES story-flag block is located with at least one documented entry.
- A short note records whether DS story state appears at the same offset
  or has moved, and by how much.

### Phase 4: Promotion

Promotion follows the same gate as Stream 1. Findings flow back through
this research doc first, then into `data/` and `docs/implementation/` only
after a controlled reproduction and test.

## Risks

- Community SNES disassemblies already cover most of this ground;
  duplicating effort is possible. Use them as a shortcut rather than
  re-deriving from scratch.
- The DS remake added an event/variable space not present in the SNES save.
  SNES evidence can only justify DS ownership for fields that are verbatim
  direct copies. Non-matching DS fields stay `candidate` or `unknown`.
- mcred's location table is structured for editor labeling, not for game
  truth. Treat it as a helpful label source, not as a verified value
  domain.

## Definition Of Done

This stream is complete when:

- legal SNES world/era values are fully enumerated,
- the SNES story/event flag block has a slot-local offset and width, and
- each cross-reference either matches the DS layout or is explicitly
  marked as non-matching with a reason.
