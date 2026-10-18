# Story stage 2 prerequisites: the undecoded tails

[Research index](../research/README.md) · [Story transport design](../research/story-transport-design.md) · [Findings data](../../data/story_stage2_prereq_findings.json)

Status: research finding, September 30, 2026. Offline only: the pinned SNES
and DS ROMs, the census saves, the Denadoro campaign saves and the public DS
corpus. No emulator was run, no tracked source changed and no write ownership
changed. The data file records offsets, values, hashes, 26 verified
instruction or table spans and 12 script sites. It holds no payloads.

The [design](../research/story-transport-design.md#stages) makes this decode the gate for
stage 2: SNES `0x816..0x833`, DS `0x43A..0x45B`, DS `0x2138` and DS `0x2166`.
This note also explains the DS `0x43F` divergence and looks again at the
Arris Dome secondary-Y anomaly.

## Answers first

| Region | What it is | Story-coupled | Stage 2 |
|---|---|---|---|
| SNES `0x816..0x833` = DS `0x43C..0x459` | Battle-menu cursor memory, one 4-byte record per character plus the item-list position | No | Safe to leave template-owned. Never reject on a difference |
| DS `0x43A` | Engine byte `game+0x35`; meaning unknown | Not observed (0 in all 52 DS slots) | Template-owned; reject if the template holds a non-zero value |
| DS `0x43B` | DS-only flag at memory `+0x2E110`; an overlay 16 menu predicate reads it (inferred: a menu gate) | Not observed (always 0) | As `0x43A` |
| DS `0x45A..0x45B` | Padding: neither written nor read | No | Ignore; never compare |
| DS `0x2138` | Byte `0x0F` of a DS-only script memory block: the era-reached mask | Yes, DS only | Template-owned inside the 2300 A.D. → Factory window; otherwise reject |
| DS `0x2166` | Byte `0x3D` of the same block: DS menu reveal bits and script flags | Partly, DS only | Same rule as `0x2138` |

- **`0x2138` and `0x2166` are not tails.** They sit in an 80-byte DS-only
  block, slot `0x2129..0x2178`. DS scripts read and write it with eight
  opcodes (`3A 3D 3E 45 46 6E 74 78`). On the SNES the same eight opcodes
  are the invalid-opcode trap, so no SNES leg can produce this state.
- **Inside the stage-2 window nothing moves.** On every DS save from the
  2300 A.D. arrival to the Factory, `0x2138 = 06` and `0x2166 = 07`, the
  rest of the block is 0, and `0x43A`/`0x43B` are 0. A delta inside that
  window can therefore leave all of these bytes with the template.
- **`0x43F` is battle history, not story.** It is Crono's saved tech-list
  code. The DS run used Cyclone before the office save; the SNES run did the
  same later, after grinding in the Factory.
- **The secondary-Y anomaly stays unexplained, but it does not touch stage 2.**
  Stage 2 admits world saves only, and at world saves the two platforms
  agree.

## How each region was identified

The SNES save routine copies eight RAM regions listed at ROM `0x3FFA7B` into
the slot. The last region is `7E2C7C`, length `0x1E`, which lands at slot
`0x816..0x833`. On DS, the serializer at `0x0202CCA0` and the loader at
`0x0202D7A0` bind every byte in `0x43A..0x45B` and the `0x2129..0x2178`
block. Each finding below was then followed to its writers and readers.

### Battle cursor memory (SNES `0x816..0x833`, DS `0x43C..0x459`)

- **Layout.** There are seven 4-byte records, indexed by character ID:
  - `+0`: the last battle command (0 Attack, 1 Tech, 2 Item);
  - `+1`: the tech-list scroll;
  - `+2`: the tech-list row;
  - `+3`: the tech code under the cursor.

  Bytes 28 and 29 hold the shared item-list position.
- **Writers.** Only battle teardown writes the block, and only for active
  party members: SNES `CFFC77`, DS overlay 3 `0x02157AE0`. Two configuration
  bits gate the writes: SNES slot `0x591`, DS slot `0xD7F`. Every save in the
  data holds `0xA0` there, so the command byte `+0` is never written and
  stays 0. New game zeroes the block.
- **Readers.** Only battle initialization reads it: SNES `CCE8D7`, DS
  overlay 3 `0x0215425C`. Both platforms compare the saved tech code with the
  freshly built list and reset the cursor when it no longer matches.
- **Encoding.** The tech codes share one space on both platforms:
  - `0x01` Cyclone, `0x09` Aura and `0x11` Flame Toss;
  - `0x39` Aura Whirl, which matches the DS tech-list registry entry 057.

  The scroll, row and item-list bytes follow each platform's own list layout.
  The DS shows a two-column grid.

The block changes "at story boundaries" only because battles happen between
them.

### The `0x43F` divergence

DS `0x43F` and SNES `0x819` are byte `+3` of Crono's record.

- **Through the prison.** Both runs hold `0x42`, a Crono/Frog dual tech
  (inferred: X-Strike).
- **At the office.** The DS run had used Cyclone (`0x01`) in the prison
  battles before the office save. The SNES run had not.
- **Later.** The SNES run reaches `0x01` too, after grinding with Cyclone in
  the Factory (`factory-b1-l13`).

The census pairing of `0x818..0x819` with `0x43E..0x43F` was correct. The
values agreed until then because both runs had made the same battle choice,
not because the bytes record story.

### DS `0x43A`, `0x43B` and `0x45A..0x45B`

- **`0x43A`.** This is `game+0x35`, the byte after the tertiary location
  tuple. Overlay 0 skips a routine when its bit 7 is set. Overlay 4 writes it
  near sound/control code. Its meaning is not decoded.
- **`0x43B`.** This byte lives at `+0x2E110` in DS-only memory beyond the
  emulated SNES banks. Apart from the serializer, its only reader is the last
  entry of the overlay 16 menu class table. That entry returns 1 when the
  byte is non-zero.
- **Values.** Both bytes are 0 in all 26 distinct census and campaign DS
  slots and in all 26 public-corpus slots.
- **`0x45A..0x45B`.** The serializer writes `0x43C..0x459` and then starts
  the character records at `0x45C`. The loader reads neither byte. They hold
  buffer residue: `88 98` in 47 of 52 slots.

### The DS-only script block (slot `0x2129..0x2178`)

Overlay 4's event dispatch table (`0x0213EE30`) sends eight opcodes to Thumb
handlers that work on `game+0x2503`:

| Opcode | Operation |
|---|---|
| `3A` | Store an immediate byte |
| `3D` / `78` | Copy a local byte or word into the block |
| `3E` / `74` | Copy a block byte or word into a local |
| `45` | Set a bit |
| `46` | Clear a bit |
| `6E` | Compare with one of eight operators and branch |

The SNES dispatch table at `C05D6E` points all eight at `C05F6E`, the
invalid-opcode halt. New game clears the block together with the event
buffer.

**`0x2138`, era reached.** Each gate-arrival map's script sets one bit with
opcode `45` as the first instruction after its object table:

| Bit | Map | Era |
|---|---|---|
| 1 | Truce Canyon portal | 600 A.D. |
| 2 | Bangor Dome | 2300 A.D. |
| 0 | End of Time | End of Time |
| 3 | Mystic Mountains base | 65,000,000 B.C. |
| 4 | Dark Ages portal | 12,000 B.C. |

- **Readers.** The End of Time script tests bit 0 twice. ARM9 `0x0204DEF0`,
  called from overlay 13, copies bits 1–4 into another flag byte; its purpose
  is not traced.
- **Native values.** The value grows in story order: `00`, then `02` at the
  first 600 A.D. save and `06` from the 2300 A.D. arrival. The corpus
  continues with `07`, `0F` and `1F`.

**`0x2166`, reveal bits and flags.**

- **Writers.** The overlay 16 world/field menu ORs bits 0, 1 and 3 when it
  shows an era. Scripts set bits 2, 4 and 5: the prison catwalks, the End of
  Time, the Blackbird and West Cape.
- **Readers.**
  - The overlay 12 menu substitutes name ID `0x5D` for six location-name IDs
    until bits 0–5 are set (inferred: a `???` placeholder).
  - The prison catwalks script also tests bit 2.
- **Native values.** The value goes `00`, `01`, `07`; the corpus continues
  with `0F`, `1F` and `3F`.

**`0x2129`, mode byte.** This byte is outside the requested list, but the
world-save test uses it. Many scripts set and clear its bits 1–5, and bit 7
is set at field saves. Four of the eight public-corpus world saves hold
`0x01`. The census rule "`0x2129 = 0` at world saves" would reject them.
Testing bit 7 alone fits every world save observed. What bit 0 means is
unknown.

## Stage-2 consequences

1. **Battle cursor memory.** Leave it template-owned, exclude it from the
   story record, and never reject on a difference. It is UI state that is
   rewritten after every battle and validated on every read. A stale value at
   worst moves the tech cursor.
2. **DS `0x43A`, `0x43B`.** Leave them template-owned. Reject when the DS
   template holds a non-zero value, because that state has never been seen.
3. **DS `0x45A..0x45B`.** Ignore these bytes in every guard and hash.
4. **DS-only block (`0x2138`, `0x2166` and the late bytes).** This block is
   story-coupled on DS, and SNES legs cannot update it.
   - **Inside the window.** It is constant from the 2300 A.D. arrival to the
     Factory, so the template's values are exact there.
   - **Outside the window.** Reject a SNES → DS delta whose source reaches a
     boundary where DS scripts write the block and the template lacks the
     bits. Known boundaries: a new era's gate arrival, the prison escape,
     Blackbird, West Cape and late DS content.
   - **Why reject.** A stale era bit is set again only if the DS player passes
     that arrival map again. The catwalk branch is not decoded.
   - **Lifting the rejection.** A validated derivation from SNES story state
     (era bits from arrival events) could later replace it.
   - **DS → SNES.** Nothing needs writing: the SNES has no such field, and the
     DS origin keeps its own block.
5. **World-save test.** On DS, test `0x2129 & 0x80`, not `0x2129 = 0`.

## Secondary-Y anomaly

- **The observation.** At the Arris Dome field saves:
  - the SNES secondary tuple is `1F2 (56,46)`;
  - the DS secondary tuple is `1F2 (56,0)`;
  - the DS working copies `0x2052..0x2055` hold tile `(56,44)`.

  After leaving the dome, the DS world save stands at `(56,45)`.
- **What was checked.** No DS game-object store to the secondary Y was found
  on the world-to-field path; the stores that exist belong to other objects.
  The loader restores the tuple unchanged.
- **Why it stays open.** This is the only DS field save in all the data
  whose secondary map is a world map, so it is a single instance.
- **Inference.** The DS returns to the world through its working copies
  rather than the secondary Y.
- **Stage-2 impact.** None, because stage 2 admits world saves only. A field
  save and a world save at one entrance on each platform would settle it for
  stage 3.

## What still blocks stage 2

- A derive-or-reject rule for the DS-only block outside the window. A
  derivation needs native DS saves at the End of Time, 65,000,000 B.C. and
  12,000 B.C.
- The DS world-save test correction for `0x2129`.
- SNES `0x803..0x815`, RAM `00:027E` and `00:0290..02A0`. Unverified
  reference labels call it Epoch and Dactyl state. It is constant in every
  SNES save through the End of Time, but it needs a decode before stage 2
  reaches the Epoch.
- The stage-2 gameplay protocol itself. This audit is static.

## Next native pairs

1. **DS End of Time with Spekkio's magic**, to pair SNES `s10`/`s12`. It sets
   `0x2138` bit 0 and exercises the `0x1E0` tech overlap.
2. **A SNES 2300 A.D. world save after the Bike Key**, to pair DS `d09`. This
   gives the first world/world pair across the Arris boundary.
3. **World saves after the Factory on both platforms**, so that Factory B1 is
   bracketed by world saves.
4. **The 65,000,000 B.C. arrival on both platforms**, to pin `0x2138` bit 3.
5. **A field save and a world save at one entrance on each platform**, for
   the secondary-Y question.

The new Robo-joined pair (SNES `s06`, DS `d10`) is a matched world pair. It
also differs in:

- the active party: SNES kept Lucca, DS kept Marle;
- the history bytes `0x051`, `0x054`, `0x055`, `0x0A4` (`61`/`41`) and
  `0x150` (`0D`/`0E`);
- the inn tuple.

Those bytes are not classified here.

## Limits

- **Script writers.** They were found by scanning every Atel script for the
  eight opcodes and reading each hit in context. There is no full script
  decoder, so other writers may exist, and a hit could be operand data. The
  12 recorded sites are the ones read in context.
- **Unexplained users.** The overlay 13 consumer of `0x2138` and the
  overlay 0/4 users of `0x43A` are located but not explained.
- **Map labels.** They come from a public location list through the ARM9
  map-to-script table, and are navigation labels.
- **Reference disassembly.** The SNES reference disassembly under
  `local-data/references/` guided the search. Its labels are not evidence;
  only ROM bytes and the recorded spans are.
- **Tooling.** The builder and its helpers are in
  `local-data/runtime-probe/story-stage2-prereq-20260930/`, which is ignored.
  They need the local ROMs. The builder regenerates `verified_spans`,
  `script_sites` and `observed_tails`. The narrative fields of the JSON are
  edited by hand.
