# Story transport stage 2d: Medina to Heckran, and the gap to the End of Time

[Research index](README.md) · [Evidence data](../../data/story_stage2d_admission_evidence.json) · [Stage 2c plan](story-stage2c-plan.md) · [Stage 2b plan](story-stage2b-plan.md) · [Denadoro census](story-census-denadoro.md) · [Stage 2 prerequisites](story-stage2-prereqs.md) · [Design](story-transport-design.md#stages)

Status: feasibility study and plan, October 2, 2026. Offline only. No emulator
was run, no tracked source changed and no write ownership changed. It follows
the [stage 2b](story-stage2b-plan.md) and [stage 2c](story-stage2c-plan.md)
plans in structure, evidence standard and guard style.

- **Script traces** use the ct021 decoders under
  `local-data/runtime-probe/ct021-household-static-20260930/`.
- **Save scans** read every SNES and DS slot under `local-data/` with the
  repository's adapters and `story_state`.
- **Event simulations** apply the crossing's merge to native events and diff
  the result against the native counterpart.
- **Scratch tools** are in
  `local-data/runtime-probe/story-stage2d-plan-20261002/` (ignored).

## Answers first

- **The gap.** Between the 2b window (Robo joined, `0x3C`, 2300 A.D. world)
  and the 2c window (Heckran defeated, `0x51`, 1000 A.D. world) the counter
  runs `3C → 3F → 40 → 42 → 45 → 48 → 49 → 4A/4B → 4C → 4D → 4E → 51`. Those
  steps are the Factory, the R-Series, the Proto Dome rejoin, the End of Time
  arrival and talks, Spekkio, the Medina arrival and Heckran.
- **Feasibility verdict.**
  - **No world-save window can be admitted from today's saves.** Every native
    and gate save at a gap counter is a save-point (field) save, apart from the
    2b window's own `0x3C` saves. The only world saves are:
    - one SNES 2300 A.D. save at `0x4E` from the 2c gate's alignment detour;
    - a DS 2300 A.D. save at `0x3C` made after entering the Factory;
    - one public-corpus DS save at `0x4E`, which fails the world-save test on a
      stale prison countdown.

    No counter in the gap has a world-save pair on both platforms.
  - **World saves could tile the gap, given new native recordings.** Every
    boundary except the End of Time is followed by a reachable world map:
    - 2300 A.D. at `0x3C` after entering the Factory, at `0x42` after the
      R-Series (the script moves the party onto the 2300 A.D. world) and at
      `0x45` after the rejoin;
    - 2300 A.D. at `0x4D`/`0x4E` through the Proto Dome pillar;
    - 1000 A.D. at `0x4E`.

    No world save is possible from `0x48` to `0x4C`: the End of Time and
    Spekkio's room exit only to each other until `0x4D`. A hop can bracket
    them. **Medina cannot give a `0x4D` world save:** entering the Imps' house
    sets `0x4E` before the party can move. A detour through the Bangor Dome
    gate and the Guardia Forest pillar reaches the 1000 A.D. world at `0x4D`
    (inferred, not played).
  - **Stage 3 is not required for coverage. It is required to convert the
    saves players actually make here:** the Factory B1, End of Time and Heckran
    Cave save points. [Section 6](#6-the-smallest-stage-3-step-the-spekkio-hop)
    outlines the smallest stage-3 step.
- **Magic.**
  - **What `0x1E0` is.** It is a per-character grant mask, bit `1 << character`.
  - **What Spekkio does.** One script, identical on both ROMs, makes these
    changes:
    - it sets the bit of each active member;
    - it sets `0x40` together with Crono's bit;
    - for Crono, Marle, Lucca and Frog, it forces the tech count to 3, ORs `E0`
      into the single mask and sets the next-tech TP;
    - for Robo, it sets `0x1E2&01` and changes no tech;
    - it sets the counter `0x4D` and `0x0E1&02`.

    MP is unchanged. On DS the tech registry follows the masks (`03 → 07`), and
    no other DS-only byte changes.
  - **The tech plan already moves `0x1E0`, in every profile.** It writes the
    source's low seven bits with the masks, counts and TP. Nothing compares the
    result with the target's story.
  - **The crossing profiles.** They pin `0x1E0` equal on every save (W5).
  - **What moving magic needs.** Moving magic across a crossing is consistent
    with the guarded tech transfer only as one **Spekkio unit**: the counter,
    `0x0E1&02`, `0x1E0`, `0x1E2&07` and the tech plan. New guard **M1** checks
    that the planned `0x1E0` is what the output's story and masks imply.
- **Proposed window: stage 2d, `0x4E → 0x51` on the 1000 A.D. map.** It extends
  the 2c window downward, as 2b extended 2a. The new pair is (`0x4E`,
  `0x1F0`). It admits:
  - the counter value `0x4E`;
  - `0x1F0&01`, the vortex after Heckran;
  - `0x1A3&02`, the first entry to the cave;
  - the cave's one-time ambush bits in `0x1AE`, per bit, as history;
  - `0x19A&40`, a position trigger near Melchior's hut.

  Magic, the roster, keys and the DS-only block are constant in the window, so
  W5 stays as it is. The native event simulation of `4E → 51`, run from the
  cave save points, reproduces the counterpart exactly in both directions.
- **What 2d needs first.** World saves at `0x4E` on both platforms, before and
  after the cave. Step 0 of the gate records them from aligned lineages.
- **Not in 2d:**
  - the Factory and the End of Time crossing, with magic (`0x3C → 0x4D`);
  - the [stage-3 Spekkio hop](#6-the-smallest-stage-3-step-the-spekkio-hop);
  - the [2e outline](#7-beyond-2d-the-end-of-time-crossing-at-world-saves).

## 1. Feasibility

### Saves in the gap

These are all distinct slots in `local-data/` with `0x3C` ≤ counter ≤ `0x51`,
except the 2a/2b gate saves at `0x3C` on the 2300 A.D. world, which belong to
the 2b window. They were found by a scan of every SNES and DS slot. "World"
means the slot passes `story_state.world_save_problems`. Hashes are in the
[evidence data](../../data/story_stage2d_admission_evidence.json).

| Label | Platform | Counter | Primary | Type | Lineage |
|---|---|---|---|---|---|
| `s06` / `d10` | SNES / DS | `3C` | `0x1F2` (114,52) / (114,51) | world | Native; the 2b window's last pair |
| N5-source | DS | `3C` | `0x1F2` (115,37) | world | 2b gate Leg A play-on: entered the Factory and left (`0x058&04`) |
| `s07`, `s09` | SNES | `3C` | `0x0E5` Factory B1 | field | Native |
| B7p1 | SNES | `3C` | `0x0E5` | field | 2b gate Leg B play-on |
| `d11`, `d12` | DS | `3C` | `0x0E5` | field | Native |
| A9b, A9c | DS | `3C` | `0x0E5` | field | 2b gate Leg A play-on |
| A9d | DS | `49` | `0x1D0` End of Time | field | 2b gate Leg A play-on, after the exchange and Gaspar's first talk |
| `s10`, B7p2 | SNES | `4C` | `0x1D0` | field | Native; 2b gate Leg B play-on |
| `s12` / `d13` | SNES / DS | `4D` | `0x1D0` | field | Native, after Spekkio |
| `s13` / `d16` | SNES / DS | `4E` | `0x031` Heckran Cave | field | Native |
| S0c / D0a | SNES / DS | `4E` | `0x031` | field | 2c gate step 0, the aligned lineage |
| S0b | SNES | `4E` | `0x1F2` (81,31) | **world** | 2c gate step 0 detour (native replay from `s13`, cave bits set, `0x14C = 02`) |
| corpus-4E | DS | `4E` | `0x1F0` (116,47) | fails (`0x197 = 03`) | Public corpus; Medina side before the cave |
| corpus-4D | DS | `4D` | `0x1DA` | field | Public corpus |
| `s15` / `d19` | SNES / DS | `51` | `0x1F0` | world | Native; the 2c window's first pair |

- **Field/field pairs at one save point** exist at Factory B1 (B7p1 and
  `d11` have identical tuples), at the End of Time (`s10`/`s12`/B7p2 against
  `d13`, with equal secondary and tertiary tuples) and at Heckran Cave (S0c
  against D0a).
- **A native field → field step across a story boundary at one save point**
  exists once: SNES `s10 → s12`, Spekkio, with identical tuples. There is no
  DS `0x4C` End of Time save; A9d stopped at `0x49`.
- **The corpus `0x4E` world save** fails only on `0x197 = 03`. That byte's
  only writers are the prison scripts (`0x19A` writes `03`, `0x1BC` counts
  down), so this is that player's undrained prison countdown, not Medina state.
  The world-save test would also reject such a player in every crossing window.
  This is a general limit, recorded here rather than relaxed.

### The counter sequence and where world saves can be made

| Counter | Set by (both ROMs identical) | World map reachable at this counter |
|---|---|---|
| `3C` | `0x15B` Proto Dome (join) | 2300 A.D.; also after entering the Factory (N5-source, `0x058&04`). 1000 A.D. through the Bangor Dome gate, which below `0x48` leads to Guardia Forest (`0x014`), from `0x3C` to `0x45` (inferred) |
| `3F` | Power Core `0x0EB`, the generator (a direct write) | No: the R-Series trigger stands between the Power Core and the exit (inferred) |
| `40` | `0x29` Security Center `0x0E6`, the R-Series scene | No (inferred) |
| `42` | `0x29` right after the R-Series battle; Robo rejoins | **Yes**: the script moves the party onto the 2300 A.D. world at (54,24). A9d's DS copies (432,192), its last world position before the End of Time, are that tile |
| `45` | `0x15B` Proto Dome door scene (the stay-behind member rejoins) | Yes, 2300 A.D., by walking back out (inferred) |
| `48` | `0x11B` End of Time arrival | No: the End of Time and Spekkio's room exit only to each other, and every pillar needs `0x4D` |
| `49`, `4A`, `4B` | `0x11B`: Gaspar's first talk, the bucket or another object, Gaspar again | No |
| `4C` | `0x11C` on entering Spekkio's room (`0x1D1`) | No |
| `4D` | `0x11C` fn (9,3), the grant | 2300 A.D. through the Proto Dome pillar (it crosses `0xE3`, which raises `0x14C`). 1000 A.D. only by a detour: the Bangor Dome gate (at `0x48` or more it sets `0x0A6&02` and leads to the End of Time), then the Guardia Forest pillar to `0x014`, `0x013` and the world (inferred, not played). Not through Medina |
| `4E` | `0x1A1` Medina Portal (`0x024`) obj0 fn0, on any entry while the counter is below `0x4E`, before the party can move | 1000 A.D. Medina side, before and after the cave (the corpus save at (116,47)); 2300 A.D. (S0b) |
| `51` | `0x1AC` Heckran | 1000 A.D. after the vortex |

### What stage 3 would require in the gap

The design's stage 3 is save-point (field) saves. The gap's field saves show
what it would have to own:

- **Scene bytes.**
  - `0x1CF&80` is set at every field save on both platforms and cleared by a
    native reload.
  - `0x1ED` is the song latch.
  - `0x1EC`/`0x1EE` are already excluded.

  A field-to-field hop at one save point holds `0x1CF&80` on all three saves,
  so it needs no write. A field-to-world hop needs a rule.
- **Location.** At a save point the saved third tuple is the entry tuple; the
  reload uses the save-point tile (the declared reload triples). The gap's
  secondaries are field maps (`0x0E4`/`0x0E6`, `0x1D1`/`0x0E2`, `0x02F`), not
  world maps, so the **secondary-Y anomaly**, which concerns a world-map
  secondary (Arris Dome), does not arise in these saves. It stays open for
  saves whose secondary is a world map.
- **DS mode bytes and copies.** At field saves:
  - `0x204A = 3` (`2` at the End of Time);
  - `0x2050 = 2` (`0` at the End of Time);
  - `0x2129` has bit 7 set;
  - `0x2052..0x2055` hold the last world position, not the primary:
    - Factory (115,36);
    - End of Time (54,24), the R-Series drop tile;
    - Heckran Cave (85,56).

  The SNES has no counterpart bytes. A SNES → DS field hop must keep the
  template's copies, so the template must stand at the same save point with
  the same last world exit.
- **DS locals** `0x28..0x227`. Field reloads already needed per-case locals
  declarations: the DS End of Time reload declared five bytes with no native
  precedent. They are transient scene state, but a field save resumes inside
  the scene's map, so leaving them with the template is less safe than at a
  world save.
- **Smallest step that avoids most of this.** A hop whose ancestor, source and
  template stand at **one save point**, with the location template-owned. See
  [section 6](#6-the-smallest-stage-3-step-the-spekkio-hop).

## 2. Magic at Spekkio

### What changes (save diffs)

| Save | Counter | `0x1E0` | `0x0E1` | Counts C/M/L | Single masks C/M/L | Next TP C/M/L | `0x0A8&40` | DS `0x2138` |
|---|---|---|---|---|---|---|---|---|
| `s09` | `3C` | `00` | `00` | 2, 1, 2 | `C0 80 C0` | 0 / 3 / 0 | 0 | — |
| `s10` | `4C` | `00` | `00` | 2, 1, 2 | `C0 80 C0` | 0 / 3 / 0 | 1 | — |
| B7p2 | `4C` | `00` | `00` | 2, 2, 2 | `C0 C0 C0` | 0 / 0 / 0 | 1 | — |
| `s12` | `4D` | `47` | `02` | 3, 3, 3 | `E0 E0 E0` | 160 / 150 / 160 | 1 | — |
| `d12` | `3C` | `00` | `00` | 2, 2, 2 | `C0 C0 C0` | 0 / 0 / 0 | 0 | `06` |
| A9d | `49` | `00` | `00` | 2, 2, 2 | `C0 C0 C0` | 0 / 0 / 0 | 1 | `07` |
| `d13` | `4D` | `47` | `02` | 3, 3, 3 | `E0 E0 E0` | 160 / 150 / 160 | 1 | `07` |

- **The whole SNES diff `s10 → s12`** (same save point, same tuples) is 17
  bytes:
  - magic and techs: the next-tech TP of Crono, Marle and Lucca, the counts
    `0x430..0x432`, the single masks `0x437..0x439`, `0x1E0`;
  - story: the counter and `0x0E1&02`;
  - re-save: the save count, RNG and timer.

  MP and maximum MP do not change.
- **On DS the same bytes change**, plus the tech registry's first bytes
  (`03 → 07` per character), which `apply_tech_registry` already derives from
  the masks. Dual and triple masks are unchanged. **No DS-only byte changes at
  Spekkio.**
- **The event simulation** of `s10 → s12` onto A9d changes exactly the counter,
  `0x0E1&02` and `0x1E0`. The other residuals are A9d's own route: the chests
  and `0x058&40`.
- **`0x2138` bit 0 is the End of Time arrival, not Spekkio.** A9d holds
  `0x0A8&40` and `0x2138 = 07` at counter `0x49`.
  - This breaks the census's side claim "= counter ≥ `0x4C`".
  - It confirms the derivation `0x2138&01 = 0x0A8&40` on one more DS slot.
  - Statically, the DS sets the bit on every End of Time entry, from `0x48`,
    and `0x0A8&40` follows in Gaspar's first talk, just before `0x49`. The two
    would differ only in a save made at `0x48` before that talk (inferred), so
    a derivation needs a source at `0x49` or more.

### What `0x1E0` means (static, both ROMs identical)

- **The Spekkio grant script.** `0x11C` (map `0x1D1`) function (9,3) does all
  of the following:
  - For Crono, when he is active and his bit is clear, it sets bits `0x01` and
    `0x40` together.
  - For each other active member whose bit is clear, it sets that bit: Marle
    `0x02`, Lucca `0x04`, Robo `0x08` (plus `0x1E2&01`), Frog `0x10`.
  - For Crono, Marle, Lucca and Frog, it sets the tech count to 3, ORs `E0`
    into the single mask and sets the next-tech TP (`0xA0`, or `0x96` for
    Marle).
  - It ends with `SetStoryline 0x4D` and `0x0E1&02`.
- **Later visits.** Function (8,3) checks Marle, Lucca and Frog in `0x1E0`, and
  Robo, Ayla and Magus in `0x1E2` bits 0–2. It never checks Crono.
- **Readers.** The battle learn gate tests bit `1 << character` when the next
  tech is a magic tech: SNES `C1:F49A`, and a DS `ldrb [r0,#0x1e0]`. A locked
  character keeps earning TP but stalls with next TP 0, as in `s10`, B7p2 and
  A9d. The menu also reads the byte per character.
- **Corpus values fit.** `0x4D` for a Crono, Lucca and Robo party, and `0x57`
  (Crono, Marle, Lucca, Frog). The Frog bit at counter `0x4D` is unexplained,
  and a guess is a later visit (unverified).
- **So `0x1E0` is per-character progression**, granted with tech-count
  changes and story bits. It is not pure story.

### How the converter treats it today

- **Every profile.** `techs.emit_tech_state` (`planners/techs.py`) writes
  `(source & 0x7F) | (template & 0x80)` to `0x1E0`. It does this in the same
  unit as the counts, masks and TP, in both directions.
  - `_preservation_reason` keeps the template's techs only on unsafe
    loadouts, unconfirmed or invalid tech data.
  - `_valid_techs` does not compare `0x1E0` with the masks, the counter or
    `0x0E1`.
- **The crossing profiles.** W5 (`story_crossing.return_failures`) requires
  `0x1E0` to be equal in the ancestor, source and template, and the planned
  write to equal the template byte. So no crossing window can move magic.
- **Consequence for the default profiles (finding, not changed here).**
  - **The direction checked statically.** A `0x4C` source onto a template
    after Spekkio clears the template's magic bits. No later script grants
    Crono's bit, since function (8,3) skips him, so he would stay locked out of
    magic (inferred).
  - **The reverse.** A source after Spekkio onto a template before it gives
    magic before Spekkio. Whether the first Spekkio talk then still sets
    `0x4D` was not traced: the grant is gated on the clear bit.

  Both are story-preserving profiles writing a story-coupled byte. Neither
  has been played.

### Is moving magic consistent with the guarded tech transfer?

Only if `0x1E0` travels as part of a **Spekkio unit**:

- the counter `0x4C → 0x4D`;
- `0x0E1&02`;
- `0x1E0` and `0x1E2&07`;
- the tech counts, masks and TP, which the tech plan already writes from the
  source.

The tech plan supplies the per-character half and the crossing supplies the
story half. They must agree, so a crossing that moves magic adds this guard:

| # | Check | Rejection reason |
|---|---|---|
| M1 | On the planned output (merged events plus the tech plan's writes): below counter `0x4D`, `0x1E0 & 0x7F = 0`, `0x0E1&02 = 0` and `0x1E2&07 = 0`. At `0x4D` or above, `0x1E0&41 = 41` and `0x0E1&02` is set. For Crono, Marle, Lucca and Frog, a count of 3 or more requires the character's bit, because the third tech is magic (the battle learn gate's rule). The template bit `0x80` is ignored | `magic access 0x1E0 does not match the story: …` |
| W5′ | Replaces W5 **only on a hop that crosses `0x4D`**: the ancestor and template hold the pre-magic value, the source the post-magic value, and the planned write equals the source's low bits. On every other hop W5 is unchanged | `magic access 0x1E0 must agree with the tech plan` |

2d does not cross `0x4D`, so 2d keeps W5 unchanged and does not need M1. M1
belongs to the hop that carries Spekkio:
[section 6](#6-the-smallest-stage-3-step-the-spekkio-hop) or
[section 7](#7-beyond-2d-the-end-of-time-crossing-at-world-saves). Applying M1
to the default profiles' tech transfer is a separate decision, outside story
transport.

## 3. Stage 2d evidence: `0x4E → 0x51`

### Native steps

| Step | Both platforms | Notes |
|---|---|---|
| `4D → 4E` (End of Time → Heckran Cave save point) | `0x000` 4D→4E, `0x199&80`, `0x19C&20`, `0x1A2&01` (Medina arrival), `0x19A&40` (near Melchior's hut), `0x1A3&02`, `0x1AE` 00→B7 (the cave's ambushes) | Identical on both, apart from the excluded `0x1EC` |
| `4E → 51` (cave save point → Heckran world save) | `0x000` 4E→51, `0x1F0&01`, `0x1CF&80` (field → world) | **Identical** on both platforms |

- **The event simulation, `4E → 51`.** The native SNES step onto `d16`
  reproduces `d19`'s events exactly. The DS step onto `s13` reproduces `s15`'s.
  The aligned 2c lineage (S0c → S-Heck-aligned onto D0a) reproduces the A1
  anchor's events. The changed bits are exactly the counter, `0x1F0&01` and
  the scene latch.
- **The pre-cave state.** The corpus world save at `0x4E` holds the Medina
  bits with `0x19A&40`, `0x1A3&02` and `0x1AE` clear. So a natural `0x4E` world
  save (Medina, then the world map, before the cave) has the cave bits clear.
- **Constant through the window,** on every `0x4E`/`0x51` save of both
  platforms:
  - the roster `00 01 02 82 81 03 80 80 80` and the joined mask `F8`;
  - the keys;
  - `0x1E0 = 47`, `0x0E1 = 02` and `0x1E2 = 00`;
  - `0x150 = 0C`;
  - DS `0x2138 = 07` and `0x2166 = 07`.

### Producers

Every site of the admitted masks is identical on both ROMs by kind, bits,
script and object function:

| Mask | Writers | Readers |
|---|---|---|
| `SetStoryline 0x4E` | `0x1A1` Medina Portal (`0x024`), map init after the portal scene, guarded by `IfStorylineLt 0x4E` | `IfStorylineLt 0x51` in `0x11B` (End of Time) and `0x1AC` |
| `SetStoryline 0x51` | `0x1AC` Heckran Cave Passageways (`0x02F`) | as 2c |
| `0x1F0&01` | `0x1AC` obj3 fn1: the vortex's Yes prompt after Heckran, then `ChangeLocation 0x1F0 (55,50)` | none found outside the cave (to confirm in the gate) |
| `0x1A3&02` | `0x1AD` (`0x030` Heckran Cave Entrance) obj0 fn0 on first entry, after an ambush battle (mandatory); set again in `0x1AC` | `0x1AD` fn0, fn8, fn9 |
| `0x1AE` | One-time ambush battles: `&01` `0x030` obj10; `&02`/`&04` river regions in `0x031`; `&08`/`&10` regions in `0x02F`; `&20`/`&40`/`&80` objects 1, 2 and 21 in `0x02F` | the same cave scripts |
| `0x19A&40` | A position trigger in `0x1A5` (map `0x028`, mcred "Melchior's Kitchen", world (87,65)) while the counter is below `0x51`; optional (inferred) | `0x1A5` only |

- **`0x1AE` is route-dependent.** The native `B7` lacks `&08` and `&40`,
  which other routes through the cave can set. Those two bits stay nominated
  until step 0 observes them; a change rejects as nominated until then.
- **The vortex can be declined** (inferred). A `0x51` world save may then lack
  `0x1F0&01`, so 2d pins the bit only at `0x4E`. A counter-only `4E → 51` hop
  from a post-cave save then looks like a declined vortex and passes.
- **Mandatory before any `0x4E` world save:** `0x1A2&01` and `0x19C&20` (a
  position trigger covering the Imps' house exit) and `0x199&80` (the gate
  arrival branch).
- **0x1F0's other bits stay out.** One DS-only site writes `0x1F0&10` in the
  2300 A.D. Arris Dome script `0x007` obj11 fn0. It is outside this window and
  not admitted.

### Locations

- **Heckran Cave exit.** `0x030` (36,28) leads to the world at (85,57) on
  `0x1F0`. The cave field saves' DS copies (680, 448) = (85,56) agree.
- **The vortex.** After Heckran, the vortex is a script
  `ChangeLocation 0x1F0 (55,50)`, as in 2c.
- **No era change.** Both window counters stand on `0x1F0`, and both platforms'
  1000 A.D. world saves already pass the 2c position and copy checks.

## 4. Stage 2d plan

### Window

| Choice | Decision |
|---|---|
| Extend 2c or a new window | **Extend 2c**, relabelled `2d`. A separate window could not carry a `0x4E → 0x51` hop, because its source would resolve to 2c |
| Pairs | 2c's (`51`,`0x1F0`), (`57`,`0x1F1`), (`5A`,`0x1F1`) plus (`4E`,`0x1F0`) |
| Story masks | 2c's (`0x000`, `0x0A6&01`, `0x0A9&1E`, `0x19A&07`) plus `0x1A3&02` and `0x1F0&01`. `0x1AE` and `0x19A&40` are global history entries |
| DS bytes (W3) | Unchanged: `0x2138 = 07` |
| Keys | No key gain or loss (as 2c) |
| `0x4D` | **Out** on both maps. On `0x1F2` it adds the Proto Dome pillar, `0x14C` and an era change for no new boundary. On `0x1F0` it needs the Bangor detour, which sets `0x0A6&02`, and no save holds it |
| Hops `0x4E → 0x57`/`0x5A` | Allowed, because the window is one. Leg C gates `4E → 57` |

### Admitted entries (admission table version 7)

| Entry | Merge | Observed | Window scope | Admission route |
|---|---|---|---|---|
| `0x000` | value | adds `0x4E` | 2b/2d (W2) | `SetStoryline 4E` identical; matched native `4E → 51` on both platforms |
| `0x1F0&01` | bitfield (story) | `00`, `01` | 2d | `0x1AC` obj3 fn1 identical; matched `4E → 51` (an identical transition) |
| `0x1A3&02` | bitfield (story) | `00`, `02` | 2d | `0x1AD` obj0 fn0 identical; matched `4D → 4E` |
| `0x1AE&01/02/04/10/20/80` | bitfield (history), one entry per bit | `00` and the bit | global | One-time ambush sites, identical; matched `4D → 4E` on both |
| `0x1AE&08`, `0x1AE&40` | | | | **Stay nominated** until step 0 observes them |
| `0x19A&40` | bitfield (history) | `00`, `40` | global | Position trigger in `0x1A5`, identical; matched `4D → 4E` on both |
| `0x199&80`, `0x19C&20`, `0x1A2&01` | | | | **Not admitted.** Set before any `0x4E` world save; constant in the window; pinned by W11 |

### Guards

All 2b and 2c guards carry over. W5 (magic) is unchanged.

| # | Mode | Check | Rejection reason |
|---|---|---|---|
| W2 | both | The window gains (`0x4E`, `0x1F0`) | unchanged |
| W11 | both | **Pins.** At `4E`: `0x199&80`, `0x19C&20` and `0x1A2&01` set; `0x1F0&01 = 00`; `0x1A3&02` is `00` or `02`; 2c bits 0. At `51`/`57`/`5A`: the Medina bits set, `0x1A3&02 = 02`, and the 2c pins. `0x1F0&01` is free from `51` on (a declined vortex) | `story bits and counter disagree: …` |
| W13 | both | **Magic constant in 2d.** `0x1E0&41 = 41` and `0x0E1&02` set on every 2d save | `magic access and story counter disagree: …` |
| D3′ | delta | The 2d story masks | `not supported in the 2d window: …` |

- **W13** is a two-way rule. It pins the post-Spekkio state on every save of
  the window, so a synthetic or hand-edited `0x4E` save without magic rejects
  even though W5 holds. Repeat visits to Spekkio during a leg change `0x1E0`;
  W5 rejects them.
- **Route bans:**
  - an ambush bit not yet observed (`0x1AE&08`, `0x1AE&40`), until step 0;
  - reaching Medina by the Bangor detour and a door rather than the pillar,
    which leaves `0x199&80` clear (inferred route, W11);
  - a Spekkio fight or talk that sets other `0x0E1` bits (D5, not admitted);
  - a new Spekkio grant during the leg (W5);
  - the 2c bans: the Gold Helm, an inn rest and chest 31.
- **Synthetic partial crossings,** each rejected:
  - `0x4E` with `0x1F0&01` set;
  - `0x51` with `0x1A3&02` clear;
  - `0x4E` without `0x199&80`;
  - `0x4E` with `0x1E0 = 00`.

### Writes

These are unchanged from 2c:

- events `(template & ~c) | (source & c)`, with the value merge for the
  counter;
- the three tuples;
- the DS copies;
- bookkeeping.

No key, roster or magic write.

### Files

| File | Change |
|---|---|
| `planners/story_crossing.py` | `WINDOW_2C` → `WINDOW_2D` (stage `"2d"`): the new pair, story masks and pins. W13 in `_pinned_failures`. `WINDOWS = (WINDOW_2B, WINDOW_2D)` |
| `story_report.py` | `StoryStage` adds `"2d"`; `report_stage`'s fallback names `"2d"` |
| `data/story_admission_table.json` | Version 7, stage `2d`: the counter's observed list gains `0x4E`; the new entries above |
| `story_admission.py` | Docstring: version 7 |
| `core/policies/capability_profiles.py` | Crossing descriptions name the 2d window |
| `docs/implementation/operator-guide.md` | The 2c subsection becomes "Stage 2d window: Medina to Zombor" |

### Tests

These go in `test_story_crossing.py`, parametrized by format.

1. **W2.** `0x4E` on `0x1F0` resolves to 2d. `0x4E` on `0x1F2` and `0x4D` on
   either map reject.
2. **Writes.** `4E → 51` writes exactly the counter, `0x1F0&01` and the tuples
   from a post-cave ancestor. From a pre-cave ancestor it also writes
   `0x1A3&02`, the changed `0x1AE` bits and, when changed, `0x19A&40`. No
   other byte changes. A declined vortex (`0x51` without `0x1F0&01`) passes.
3. **`4E → 57` in one hop** writes the 2c bits as well, and L1 holds.
4. **W11 and W13.** The synthetic partial crossings above reject. A change of
   `0x1AE&08` or `0x1AE&40` rejects as nominated.
5. **Scope.** A 2d return that changes `0x0A4` or `0x150` rejects under D3′.
6. **Unchanged 2b and 2c verdicts.** Every existing crossing test keeps its
   result; only the stage label changes from `2c` to `2d`.
7. **Local data** (`test_story_census.py`, skipped when absent). After step 0,
   the aligned `0x4E` pairs anchor with W1 only, and the played legs replay.

## 5. Gameplay gate (2d)

**General rules.** These are the 2c rules: declarations before play, immediate
save and fresh reload after each conversion, `--sidecar-in`, Wait mode, and
returns onto the recorded origin.

**Inputs:**

| Label | Path | sha256 (prefix) |
|---|---|---|
| S-EoT | `campaign-denadoro-20260930/snes-agent/s12/frozen/end-of-time-spekkio.srm` | `ea8a722b60f857eb` |
| D-EoT | `campaign-denadoro-20260930/ds-agent/d13/frozen/eot-magic.sav` | `e0717478410f6d2d` |
| S-Cave2 | `story-crossing-2c-20261001/snes-S0c/frozen/heckran-pre2.srm` | `f919bc8e5c6a1917` |
| D-Cave2 | `story-crossing-2c-20261001/ds-D0a/frozen/heckran-pre2.sav` | `8ecce45905fb4ffc` |
| S-Heck-aligned, D-Heck2 | the 2c gate anchors | see the [2c record](../../data/story_crossing_2c_runtime_validation.json) |

### Step 0: aligned `0x4E` world saves (native play, no conversion)

**Post-cave pair (short).**

1. From S-Cave2 and D-Cave2, walk out of the cave: the 2c R1 route, the
   `0x031` currents with a held-B dash, then `0x030` → the world at (85,57).
2. World-save on the same tile and facing on both platforms.

S-Cave2 and D-Cave2 descend from the joined 2c pair, so these saves should
join modulo fair history and the inn tuple. Accept them only if both
directions pass A1/A2.

**Pre-cave pair (longer, required for the natural case).**

1. From S-EoT and D-EoT, replay the 2c amendment A0 detour from the End of
   Time:
   - SNES: the Arris left console (`0x0A4` 61→41), the Crane Room console
     (`0x058&20`), chests 128–130, 147 and 148;
   - both platforms: the `0xE3` corridor until `0x14C = 10`.
2. Return through the Medina pillar. Visit Melchior's hut, then save on the
   world at one tile before the cave on both platforms.
3. Accept them only if both directions pass A1/A2, and the cave bits and
   `0x1F0&01` are clear.

If the DS route differs in a story byte (it held `0x058&40` in A9c, the B,B
crane code), stop and record it; the pre-cave legs then wait.

### Leg A: DS plays the cave and Heckran

1. **Anchor.** SNES pre-cave → DS onto the DS pre-cave save (crossing
   profile). Expect W1 only.
2. **DS play.** Heckran Cave, the save point (keep a copy: N1), Heckran, the
   vortex, and a world save at the vortex tile.
3. **Convert.** DS → SNES onto the SNES pre-cave all-slot copy.
   - **Declared writes:** `0x000` 4E→51, `0x1F0` 00→01, `0x1A3` 00→02,
     the `0x1AE` bits the leg set (declared from the source after play, before
     the conversion), and the tuples with primary `0x1F0`.
   - Nothing else changes, and the stage warning names 2d.
4. **SNES checks.**
   - The cave: no Heckran, and the cave entrance scene does not replay.
   - Medina: the post-Heckran state.
   - The 2c continuation: Leene Square Telepod → Truce Canyon (`0x54`) still
     works.

### Leg B: SNES plays the cave and Heckran (mirror)

1. **Anchor.** DS pre-cave → SNES.
2. **SNES play** as in Leg A.
3. **Convert.** SNES → DS, with the DS copies at the vortex tile × 8.
4. **DS checks** as in Leg A, plus the DS minimap on the world.

### Leg C: one `4E → 57` conversion

From the post-cave anchor, DS plays Heckran, the era change and the Jerky
chain to `0x57`, and returns in one hop. This joins 2d to the era-change checks
of 2c (position, file-select text, music, minimap, the forest and castle, and a
re-save diff).

**Continuation.** At the end of each leg: one battle, a world save and a
conversion back, expecting an empty story delta.

### Controls

Each control must exit with status 2, write no output and name exactly the
expected reason.

| # | Control | Inputs | Expected |
|---|---|---|---|
| N1 | Field save | The Leg A cave save-point copy, with the anchor sidecar | G3 |
| P1 | Partial cave (played, positive) | A pre-cave copy: enter `0x030` and the river, leave, world-save, convert | Passes; writes `0x1A3&02` and the ambush bits set |
| N2 | Unobserved ambush (played) | A copy that triggers `0x1AE&08` or `&40`, if step 0 has not observed it | `not supported in the 2d window: 0x1AE&08 (nominated only)` |
| N3 | `0x4E` on the 2300 A.D. world | S0b as an anchor (no sidecar) onto the DS post-cave save | W2 `counter 0x4E on map 0x1F2` |
| N4 | `0x4D` world save (played) | From D-EoT, the Proto Dome pillar, a 2300 A.D. world save, converted as an anchor onto the SNES pre-cave save | W2 `counter 0x4D` (A1 may join) |
| N5 | Spekkio revisit (played) | A pre-cave copy: put Robo in the party, visit Spekkio (`0x1E0` gains `08`, `0x1E2&01`), return, world-save | W5 |
| N6 | Synthetic: `0x4E` with `0x1F0&01` set | A step-0 save, re-checksummed | W11 |
| N7 | Synthetic: `0x4E` with `0x1E0 = 00` | A step-0 save, re-checksummed | W13 |
| N8 | Cross-window | Unit test only: a 2b ancestor with a 2d source | `crosses story-crossing windows` |
| N9 | 1a profile on a crossing | Leg A's return with the story-history profile | D3 `outside stage 1a` |
| N10 | Forked template | A return onto its origin after one extra battle and save | D2 |

N5 doubles as the played check that W5 still catches a magic change inside a
window.

## 6. The smallest stage-3 step: the Spekkio hop

This is not proposed for implementation yet. It is the cheapest way to move
magic.

- **Scope.** One hop at the End of Time save point (`0x1D0` (24,22)):
  - the ancestor and template at `0x4C` (Spekkio's room entered, no grant
    yet);
  - the source at `0x4D` (after the grant).
- **Writes.** The counter, `0x0E1&02` and, through W5′/M1, the tech plan's
  `0x1E0`, counts, masks and TP. No location, roster, key or DS-only write:
  - `0x2138` bit 0 is already set at End of Time arrival on every save;
  - the location stays with the template, which stands at the same save point.
- **Field rules, local to this hop:**
  - every save has primary `0x1D0` at the save-point tile;
  - `0x1CF&80` is set on all three saves;
  - DS `0x204A = 2`, `0x2050 = 0`, `0x2129` bit 7 set, and the template's
    copies kept.
- **Evidence.**
  - SNES has the native step (`s10 → s12`, same tuples).
  - DS needs one native `0x4C` End of Time save: A9d stopped at `0x49`, and
    `d13` is a different lineage.
- **Gate.** Both directions. After each return:
  - in battle, Crono, Marle and Lucca cast their first magic;
  - TP accrues toward the next magic tech;
  - Spekkio gives the post-grant talk;
  - the Medina pillar opens.
- **Risk.** The DS locals at a field save. The DS End of Time reload already
  declared five locals bytes. A same-save-point template keeps its own.

Its sidecar lineage cannot chain into 2d, because a hop's saves must share one
window. Continuity across the End of Time therefore still needs either 2e or a
merged window.

## 7. Beyond 2d: the End of Time crossing at world saves

An outline of "2e", for after 2d and the 2b gate's play-on findings:

- **Hops.** `0x3C`/`0x42`/`0x45` on `0x1F2` → `0x4D`/`0x4E` on `0x1F2`, through
  the Proto Dome pillar, or `0x4E` on `0x1F0`.
- **What crosses:**
  - the Factory bits (`0x058&25`, `0x05C&20`, `0x1D0&03`, chests);
  - the R-Series and the rejoin (`0x150&03` clears on entering Proto Dome at
    `0x42` and again in the `0x45` scene, not at the End of Time as the census
    said);
  - the exchange roster (`00 01 02 82 81 03`, the player's choice of three);
  - `0x0A8&40`, `0x0E1&02`;
  - the Spekkio unit (M1, W5′);
  - `0x14C` (the `0xE3` corridor counter, saturating at `0x10`);
  - DS `0x2138` bit 0, by the derivation `0x2138&01 = 0x0A8&40`.
- **Window.** It would merge 2b and 2d into one window, because a hop's saves
  must share a window.
- **Native pairs needed:** world saves at `0x42`, `0x45` and `0x4D` on
  `0x1F2`, on both platforms.

## 8. Risks

1. **The assumption most likely to be wrong:** that the Medina and cave
   bytes vary only in the admitted ways.
   - `0x1AE` is route-dependent ambush history, and two of its bits are
     unseen.
   - A declined vortex leaves `0x51` without `0x1F0&01` (inferred).
   - The pre-cave state rests on one corpus save and the static trace until
     step 0 records it.
2. **Step 0's pre-cave replay** depends on the 2c A0 detour working again from
   the End of Time. The DS B,B crane code (`0x058&40`) already split one
   play-on from the native route.
3. **Magic in the default profiles.** The tech plan moves `0x1E0` without
   story agreement. This is outside 2d, but it is a known way to make a
   story-inconsistent save.
4. **`0x1F0&01` readers** were not exhaustively listed outside the cave.
   Leg A's Medina check covers the visible ones.
5. **Decoder coverage.** Producers come from the ct021 decoders. The `0x1AE`
   bit meanings are not decoded beyond their sites.

## 9. What blocks 2d

- The 2c gate's Leg B half-leg (blocked at Zombor) does not block 2d, but 2d
  relabels the window that gate validated.
- Step 0's aligned `0x4E` pairs.
- The code in [section 4](#4-stage-2d-plan).
- The gameplay gate in [section 5](#5-gameplay-gate-2d).

## Limits

- **Routes.** One native route per platform. Both visited Melchior's hut and
  finished the cave before saving. No native `0x4E` world save exists.
- **Producers.** These come from the ct021 decoders. DS table-indexed accesses
  and undecoded spans were raw-scanned only. The decoders give opcodes
  `DC..DF` (change location) a length of 2; they are 5 bytes on SNES and 6 on
  DS. A patched scratch copy cut the undecodable functions from 43 to 31
  (SNES) and 25 to 8 (DS). The ct021 tools were not changed.
- **Reachability.** The `0x42`/`0x45` world-map claims are static or inferred
  from the play-on records; no save was made there.
- **Map labels.** These come from the mcred location list and are navigation
  labels.
