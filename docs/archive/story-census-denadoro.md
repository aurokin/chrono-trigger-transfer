# Story census: extension to Denadoro

[Research index](../research/README.md) · [Story transport design](../research/story-transport-design.md) · [Base census data](../../data/story_transport_census.json) · [Extension data](../../data/story_transport_census_denadoro.json) · [Stage 2 plan](../research/story-stage2-plan.md) · [Stage 2 prerequisites](story-stage2-prereqs.md)

Status: research finding, October 1, 2026. Offline only: no emulator was run,
no tracked source changed and no write ownership changed. This extends the
[base census](../research/story-transport-design.md#2-census) with the matched native
saves of the [SNES](../implementation/native-campaign-snes.md) and
[DS](../implementation/native-campaign-ds.md) campaigns from Arris Dome to the
Denadoro Silver Earring. It uses the same decoders, classes, comparisons and
delta simulation. The data file holds the new findings only, with paths and
hashes. The builder is in
`local-data/runtime-probe/story-census-denadoro-20261001/` (ignored).

## Answers first

- **Census.** 9 new matched boundaries, from the Bike Key (`0x37`) to the
  Silver Earring (`0x5D`). 10 pairs were examined; the second Factory B1 save
  is a duplicate. Across the 9 pairs, 95 event bytes differ, 8 to 13 per
  pair, at 19 distinct indices. 86 are history (class b), 9 are scene
  (class b). None is a platform encoding (class a) and none is unexplained
  (class c).
- **Alignment holds to Denadoro.** All 10 shared transitions change the same
  bytes to the same values once history and scene bytes are set aside; 2
  match outright. No event index is DS-only: the indices that changed on
  one platform only are route chests (chest rule on both ROMs) and `0x1EC`
  (SNES battle-code writer, same script readers on both). Bytewise
  delta simulation reproduces the native counterpart in 5 of 20
  applications; every other mismatch is history or scene.
- **DS-only script block.** It changes in exactly one story bit through
  Denadoro: `0x2138` `06 → 07` (bit 0) at the End of Time. Heckran, Zombor
  and Denadoro change nothing. The bit is **derivable** from shared event
  `0x0A8&40`, which the same End of Time script sets on both ROMs. The rule
  holds on all 60 valid DS slots examined. Stage 2 can therefore extend past
  the 2300 A.D. window as far as the Silver Earring as far as the DS-only
  block is concerned. Beyond Denadoro it stays reject.
- **SNES `0x803..0x815`** (probable vehicle state) is constant in every
  native SNES save through `0x5D`.
- **New scene byte.** Event `0x1EC` is the last-battle status. It is not
  pinned by the world-save test and must join `0x1EE` as excluded scene
  state.
- **Recommended next window: stage 2c**, world saves from Heckran (`0x51`)
  through Zenan Bridge (`0x57`) to Zombor (`0x5A`). The End of Time crossing
  should follow 2b.

## 1. Inputs

All saves are slot 1 under
`local-data/runtime-probe/campaign-denadoro-20260930/`. The chains start at
the last base-census saves, SNES `s04` and DS `d08` (Arris Dome
pre-Guardian).

| Pair | Counter | SNES | DS | Save types | Differing event bytes |
|---|---|---|---|---|---:|
| Bike Key | `37` | `s05` | `d09` | field / world | 10 |
| Robo joined | `3C` | `s06` | `d10` | world / world | 9 |
| Factory B1 (pre-boss) | `3C` | `s07` | `d11` | field / field | 13 |
| Factory B1 after grinding (duplicate) | `3C` | `s09` | `d12` | field / field | 13 |
| End of Time, Spekkio magic | `4D` | `s12` | `d13` | field / field | 13 |
| Heckran (pre-boss) | `4E` | `s13` | `d16` | field / field | 12 |
| Heckran defeated | `51` | `s15` | `d19` | world / world | 11 |
| Zenan Bridge (pre-boss) | `57` | `s16` | `d20` | world / world | 9 |
| Zombor defeated | `5A` | `s17` | `d21` | world / world | 8 |
| Silver Earring | `5D` | `s19` | `d22` | field / world | 10 |

SNES `s10` (End of Time before magic, `0x4C`) is a SNES-only chain step.

## 2. Event differences at matched boundaries

| Event | Meaning | Class | Evidence |
|---|---|---|---|
| `0x051`, `0x054`, `0x055`, `0x166..0x16C` | Fair history and inn tuple, as in the base census. The inn tuple converges at Zenan Bridge: the SNES run rested at an inn with the same tuple | b history | Base census |
| `0x0A4&20` | Arris left console toggle (SNES route) | b history | Stage 2 traces |
| `0x150` | Proto Dome stay-behind choice: SNES Marle `0D`, DS Lucca `0E`. Both clear `&03` at the End of Time (`→ 0C`) | b history | Stage 2 traces; this census |
| `0x010&0E`, `0x058&01`, `0x05C&20` | Factory chests 121–123 and two Factory flags, set before the SNES B1 save and after the DS one (timing) | b history | Chest rule; both campaign logs |
| `0x058&20`, `0x011&07`, `0x013&18` | Crane Room console (script `0x2A` obj9 fn1) and chests 128–130 and 147–148: optional Factory detours on the DS route only. They persist to Denadoro | b history | Chest rule; DS campaign log |
| `0x004&80` | Chest 31, Guardia Kitchen 600 A.D., DS route only | b history | Chest rule; DS campaign log |
| `0x1CF`, `0x1ED` | Field-save latch and song latch (field/world pairs) | b scene | Base census |
| `0x1EC` | Last-battle status: DS lost the optional Spekkio fight before `d13` | b scene | Section 4 |
| `0x1EE` | Battle scratch | b scene | Base census |

Roster, joined mask and keys:

- The **joined mask** (`F8` from Robo on) and **keys** are equal in all 10
  pairs.
- The **roster** differs only from Robo to the Factory: SNES kept Lucca, DS
  kept Marle. From the End of Time on, both run Crono, Marle and Lucca with
  identical rosters.

Location:

- World/world pairs differ only by standing tile and the last-exit caches
  (route).
- Bike Key and Silver Earring mix a SNES save-point save with a DS world
  save.
- No location difference is unexplained.

## 3. Consecutive transitions

Net event bytes changed, excluding `0x1EE`. Per-save steps, including
other-region counts, are in the JSON.

| Step | SNES | DS | Same bytes, same values? |
|---|---:|---:|---|
| Arris pre-Guardian → Bike Key | 5 | 5 | After history and scene: `0x0A4&20` route, latches |
| Bike Key → Robo | 7 | 5 | After history and scene: `0x150` choice, SNES latches clear |
| Robo → Factory B1 | 4 | 2 | After history: Factory timing |
| Factory B1 → after grinding | 0 | 5 | After history: DS detours and timing |
| Factory → End of Time (SNES via `s10`) | 6 | 7 | After history and scene: `0x150` before-value, DS `0x1EC` |
| End of Time → Heckran pre-boss | 7 | 8 | After scene: DS `0x1EC` cleared |
| Heckran pre-boss → Heckran | 3 | 3 | **Identical** |
| Heckran → Zenan Bridge | 8 | 5 | After history: SNES inn, DS chest 31 |
| Zenan Bridge → Zombor | 2 | 2 | **Identical** |
| Zombor → Silver Earring | 4 | 3 | After scene: SNES field save |

Story bytes that change identically on both platforms have both-ROM producers
with identical script sites. The census traced them with the ct021 decoders
and the chest rule:

| Transition | Bytes |
|---|---|
| End of Time | `0x0A8&40`, `0x0E1&02` (Spekkio room), `0x1D0&03` (Factory password, Power Core), magic access `0x1E0 = 47` |
| Medina, Heckran Cave | `0x199&80`, `0x19A&40`, `0x19C&20`, `0x1A2&01`, `0x1A3&02`, `0x1AE`, `0x1F0&01` |
| 600 A.D. | `0x0A6&01` (Truce Canyon Portal), `0x0A9&1E` (Jerky chain), `0x19A&07` (Zenan Bridge) |
| Denadoro | `0x074&03` (Gauntlet), chest 50 `0x007&04` |

The bitwise merge fails once more: on the step to the End of Time,
`0x150` (`0D`/`0E → 0C`) keeps the other platform's bit. `0x150` needs a
value merge, as the 2b admission proposes.

## 4. Outside the event buffer

### DS-only script block (`0x2129..0x2178`)

| Byte | 2300 A.D. → Factory | End of Time | Heckran → Silver Earring |
|---|---|---|---|
| `0x2138` (era reached) | `06` | `07` (bit 0 set) | `07` |
| `0x2166` (reveal bits, flags) | `07` | `07` | `07` |
| `0x2129` | bit 7 at field saves only | bit 7 (field) | bit 7 at field saves only |
| other block bytes | 0 | 0 | 0 |

**Derivation of `0x2138` bit 0.** The End of Time script `0x11B`
(map `0x1D0`) does two things:

- On DS it sets bit 0 in its object-table preamble.
- On both ROMs it sets event `0x0A8&40` in obj28 fn1, at identical sites.

No decoded or raw-scanned script clears `0x0A8&40`. Bits 0–5 of `0x0A8` are
cleared on End of Time entry.

Observed:

- `0x2138&01` = `0x0A8&40` = (counter ≥ `0x4C`) on all 60 valid DS slots:
  33 in the native census and campaign files, 27 in the public corpus.
- `0x0A8&40` = (counter ≥ `0x4C`) on all 55 valid SNES slots.

The rule:

- **SNES → DS:** OR `0x01` into `0x2138` when the source has `0x0A8&40`.
- **DS → SNES:** nothing to write.

This is static plus observational. It has not been runtime-tested on a
converted save.

**Beyond Denadoro: not derivable yet.** The corpus is monotone in the
counter:

| Bit | Absent up to | Present from |
|---|---|---|
| `0x2138` bit 3 (65,000,000 B.C.) | `0x69` | `0x7E` |
| `0x2138` bit 4 (12,000 B.C.) | `0x8D` | `0x9F` |
| `0x2166` bit 3 | `0x9F` | `0xA2` |
| `0x2166` bit 4 | `0xA2` | `0xD2` |
| `0x2166` bit 5 | `0xD5` | `0xD6` |

Late corpus slots also fill other block bytes. Still, no matched native pair
exists, the `0x2166` menu bits depend on menu use, and no shared event
equivalent was identified. Those boundaries stay rejected.

### Other regions

- **SNES `0x803..0x815`.** Constant `00 00 A0 00 A0 01 00…` in all 12
  native SNES saves of this extension (counters `0x34..0x5D`). Only the late
  corpus slot (`0xD4`) differs. It does not block any window before the
  Epoch.
- **Event `0x1EC`, last-battle status.**
  - **Writers.** Battle code only: SNES `C1813D` stores `01` and `C18179`
    stores `00`. The reference label `StatusLastBattleFought` is unverified,
    and the DS writer is not traced.
  - **Readers.** 9 scripts on both ROMs, plus DS-only script `0x250`.
  - **Why it matters.** A public-corpus DS *world* save holds `01`, so the
    world-save test does not pin it. Exclude it from the story record with
    `0x1EE`, never write it, and never reject on it.
  - **Shipped code.** `story_state.EXCLUDED_EVENTS` holds only `0x1EE`, so a
    return whose played leg lost an optional battle reports `0x1EC` as an
    unadmitted change and is rejected. That is fail-closed, but it is a false
    rejection.
- **DS mode bytes.** At the End of Time save, `0x204A = 2`, a value not seen
  before (5 at world saves, 3 at other field saves). The world-save test,
  with `0x2129` checked on bit 7 only, passes on all 6 DS and 4 SNES world
  saves.
- **DS join bytes.** These are `0xD5A..0xD5B = 1F 03`, `0x20AE = 1F`,
  `0xD6F = 03` and `0x20AC = 08` from Robo through the Silver Earring.
- **DS `0xD7C`.** It goes `01 → 13 → 04` and is not monotone. It is
  inferred to be menu cursor state, not story.
- **Battle cursor memory.** It changes after battles, as the prerequisites
  decode predicts.

## 5. Stage 2b open items

| Item | Answer |
|---|---|
| 4. DS join bytes rule (`0xD5A..0xD5B`, `0x20AE`) | **Holds** on all 11 DS saves of this extension, including the 6 after the Factory. No one joins after Robo, so this shows stability, not a second derivation. Runtime confirmation is still open |
| 5. DS-only counter readers | **Answered** (map labels unverified): see the readers list below |
| 2. Two-way rules | **Scope correction**: see the rules list below |
| 6. Factory | **Partly answered**: see the Factory list below |
| 1, 3 | Code and runtime work; not answerable offline |

**DS-only counter readers (item 5).**

- `IfStorylineLt 0x3A` in scripts `0x8` and `0x9` belongs to maps `0x00B`
  and `0x052`. Both are labelled Ending Selector, so a normal campaign cannot
  enter them.
- GetStoryline in `0x11B` cannot see window values. Both routes first reach
  the End of Time after the Factory, at `0x4C` (SNES) and `0x4D` (DS).

**Two-way rules (item 2).** At the End of Time, `0x150&03` clears while the
joined mask stays `F8`, which persists to `0x5D`. The rules must read:

- joined `F8` ⇔ counter ≥ `0x3C`;
- `0x150&03` ∈ {01, 02} ⇔ `0x3C` ≤ counter < `0x4C`.

**Factory (item 6).**

- **Answered.** No later save holds the map-init toggles `0x058&18`.
- **New history.** The DS-only detours left `0x058&20` and chests 128–130
  and 147–148.
- **Still open.** No world save exists between the Factory and the End of
  Time, and the won-race `0x154` value is still unobserved.

## 6. Recommended next window

Stage 2c followed this recommendation ([plan](../research/story-stage2c-plan.md)).

**Stage 2c: Heckran world (`0x51`) → Zenan Bridge world (`0x57`) → Zombor
world (`0x5A`).**

Why this window:

- It has three matched world/world native pairs. Their transitions are
  identical apart from history: the SNES inn rest and DS chest 31.
- Roster, joined mask, keys, magic access, DS join bytes, the DS-only block
  and SNES `0x803..0x815` are constant. It needs neither 2b's party handling
  nor any DS-only derivation.
- Its story bytes are few and traced on both ROMs: the counter, `0x0A6&01`,
  `0x0A9&1E` and `0x19A&07`.

What is new:

- The primary world map changes era (`0x1F0 → 0x1F1`). Stage 2a wrote
  locations on `0x1F2` only, so the location and DS world-copy writes need a
  check across world maps.

What should wait:

- **The End of Time crossing** (Robo `0x3C` → Heckran `0x51`). It needs:
  - 2b's roster handling plus the `0x150` clear;
  - the `0x1E0` tech coupling;
  - the derived `0x2138` bit;
  - many Factory, Medina and Heckran entries.

  It has no world save at the End of Time. It should follow 2b.
- **Denadoro** (`0x5A → 0x5D`). It needs a SNES world save at `0x5D`; the
  SNES earring save is a save-point save.

## Limits

- **Routes.** There is one route per platform, with known route differences:
  the Proto Dome choice, the Factory detours, the Spekkio fight, the inn and
  the kitchen chest.
- **Producers.** These come from the ct021 decoders. DS table-indexed
  accesses and undecoded spans are raw-scanned only. `0x1EC` is traced on the
  SNES ROM only.
- **Derivation.** The `0x2138` derivation rests on one native transition per
  platform plus corpus consistency.
- **Map labels.** These come from the mcred location list and are navigation
  labels.
