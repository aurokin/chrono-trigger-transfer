# Story transport stage 2d: Medina to Heckran, and the gap to the End of Time

[Research index](README.md) · [Evidence data](../../data/story_stage2d_admission_evidence.json) · [Stage 2c plan](story-stage2c-plan.md) · [Stage 2b plan](story-stage2b-plan.md) · [Denadoro census](../archive/story-census-denadoro.md) · [Stage 2 prerequisites](../archive/story-stage2-prereqs.md) · [Design](story-transport-design.md#stages)

Retired on October 17, 2026 (M7): the story-crossing profiles of stage 2d were
replaced by the campaign profiles, which convert every available recorded input.

Status: feasibility study and plan, October 2, 2026. Offline only. No emulator
was run, no tracked source changed and no write ownership changed. It follows
the [stage 2b](story-stage2b-plan.md) and [stage 2c](story-stage2c-plan.md)
plans in structure, evidence standard and guard style.

Implementation, October 2, 2026: change S2 and the stage 2d code of
[section 4](#4-stage-2d-plan) are implemented, with admission table version 7.
The 14 controls of [section 5](#5-gameplay-gate-2d) run as synthetic unit tests
with their full reason sets. One change from the plan (review finding F1):
`0x19A&40` and the `0x1AE` ambush entries are story entries of the 2d window,
not global history, so stage 1a and the stage 0 join judge them as before
version 7. N9 therefore also lists `0x19A` and `0x1AE`, and N14 rejects on A1
(`events differ outside history entries: 0x19A`) instead of A2. Step 0 and the
gameplay gate later passed ([validation](../implementation/story-crossing-2d-validation.md)).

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
  - **The tech plan since `de1e3d1`.** Every profile keeps the template's
    whole tech unit when the source's and template's `0x1E0` differ. In a
    crossing this surfaces only as the opaque player-guard reason, so 2d adds
    a named reason, **W5a** ("magic access differs").
  - **The crossing profiles.** They pin `0x1E0` equal on every save (W5).
  - **The probe** ([magic-access risk](magic-access-default-risk.md)) showed
    that a Spekkio revisit re-grants Crono's bit on DS. This plan's earlier
    inference that nothing re-grants it was wrong there; SNES is unplayed.
  - **What moving magic needs.** Moving magic across a crossing is consistent
    with the guarded tech transfer only as one **Spekkio unit**: the counter,
    `0x0E1&02`, `0x1E0`, `0x1E2&07` and the tech plan. New guard **M1** checks
    that the planned `0x1E0` is what the output's story and masks imply.
- **Proposed window: stage 2d, `0x4E → 0x51` on the 1000 A.D. map.** It extends
  the 2c window downward, as 2b extended 2a. The new pair is (`0x4E`,
  `0x1F0`). It admits:
  - the counter value `0x4E`;
  - `0x1F0&01`, the vortex after Heckran, pinned to `01` from `0x51` on;
  - `0x1A3&02`, the first entry to the cave;
  - the cave's one-time ambush bits in `0x1AE`, per bit, as history;
  - `0x19A&40`, a position trigger near Melchior's hut.

  Magic, the roster, keys and the DS-only block are constant in the window, so
  W5 stays as it is. The native event simulation of `4E → 51`, run from the
  cave save points, reproduces the counterpart exactly in both directions.
- **Event `0x14C` should become template-owned (change S2, before 2d).** It is
  the Proto Dome Portal touch counter. Its only readers, on both ROMs, are in
  that room's object 13, which gives a one-time Power Tab at `0x10`. Today it
  blocks joins between real lineages (`00`) and the 2c aligned one (`10`).
- **Every control was run offline first.** A scratch prototype patches the
  proposed window and table into the current converter in-process. Every
  positive leg passes, and every control rejects. The planner collects every
  failure, so each control lists its full reason set.
- **What 2d needs first.**
  - Change S2.
  - World saves at `0x4E` on both platforms, before and after the cave. Step 0
    records them from aligned lineages. It also triggers the two unseen
    ambush bits, skips Melchior's hut so that the leg converts it, and tries a
    declined vortex on DS.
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

Updated for commits `b0122dd` (the [magic-access probe](magic-access-default-risk.md))
and `de1e3d1`:

- **Every profile, since `de1e3d1`.** `techs._preservation_reason` keeps the
  template's whole tech unit (counts, masks, TP and `0x1E0`) when
  `source & 0x7F` and `template & 0x7F` differ, with the reason "Tech state
  retained because magic access differs from the target's story". Each skipped
  field is reported as a loss. When the low bits agree,
  `techs.emit_tech_state` still writes `(source & 0x7F) | (template & 0x80)`
  with the rest of the unit.
- **The probe, played.** It replaces this plan's earlier inference.
  - Magic before Spekkio was seen in the Tech menu, and Spekkio's ceremony
    still ran.
  - Removing magic after Spekkio was undone on DS by talking to Spekkio again,
    **Crono's bit included**. Function (8,3) does not test Crono's bit, but the
    DS run re-granted it; SNES was not played.
- **The crossing profiles.** W5 (`story_crossing.return_failures`) requires
  `0x1E0` to be equal in the ancestor, source and template, and the planned
  write to equal the template byte. So no crossing window moves magic.
- **What a crossing user sees today.** A difference in `0x1E0` now makes the
  tech plan keep the template's unit. The crossing's player guard then rejects
  with its opaque text, "Story history requires loss-free player transfer,
  including play time". The prototype (section 5) shows it:
  - an anchor whose two lineages met Spekkio with different parties (SNES
    `0x4D`, DS `0x47`) is rejected with that text plus A1 "events differ
    outside history entries: 0x1E0";
  - a return whose leg revisited Spekkio is rejected with that text plus D3′,
    D5 and W5.

  Neither names magic. **New reason W5a** (crossing profiles, anchors and
  returns): when the source's and template's `0x1E0 & 0x7F` differ, add
  `magic access differs: source 0x4D (Crono, Lucca, Robo), template 0x47
  (Crono, Marle, Lucca); the parties met Spekkio differently or a leg
  revisited him. Convert with a default profile, which keeps the target's
  techs`. It names the members from the bits. It is added to the other
  reasons, and does not replace them, because the planner collects every
  failure.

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

Since `de1e3d1`, a Spekkio-crossing hop also needs the crossing to override
the tech plan's preservation: the source and template differ in `0x1E0` by
design, so the tech plan would keep the template's unit and the player guard
would reject. The override applies only when W5′ and M1 pass, and re-plans the
tech unit from the source.

2d does not cross `0x4D`, so 2d keeps W5 unchanged, adds W5a, and does not need
M1. M1 belongs to the hop that carries Spekkio:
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

- **`0x1AE`: one bit per ambush, none exclusive.** Each bit has its own
  one-time test and set; no script tests one bit to skip another, so any
  subset is reachable (static):
  - `&01`: the `0x030` entrance ambush (obj10);
  - `&02` and `&04`: two river regions of `0x031` (map init);
  - `&08`: the `0x02F` main loop, at x = `0x17`;
  - `&10`: the main loop, at x ≥ `0x32`, y ≥ `0x34`;
  - `&80`: the main loop, at x ≥ `0x10`, y = `0x2C`;
  - `&20` and `&40`: touching objects 1 (`0x29`,`0x32`) and 2 (`0x0C`,`0x10`).

  The native `B7` lacks `&08` and `&40`; both routes skipped those spots.
  They stay nominated until step 0 triggers them.
- **The vortex prompt.** `0x1F0&01` is set only by answering Yes at the vortex
  (`0x1AC` obj3 fn1). Declining it is inferred, not recorded, and no reader of
  `0x1F0&01` was found. 2d therefore pins it to `01` from `0x51` on: a declined
  vortex rejects until step 0 records one (run R3).
- **Mandatory before any `0x4E` world save:** `0x1A2&01` and `0x19C&20` (a
  position trigger covering the Imps' house exit) and `0x199&80`. `0x199&80` is
  set on the gate-arrival branch only.
- **The Truce side at `0x4D`/`0x4E`** (inferred, not played). From the 2300
  A.D. world at `0x4D`, the Bangor Dome gate leads to the End of Time and sets
  `0x0A6&02`. The Guardia Forest pillar then reaches the Truce side of 1000 A.D.
  - **The site differs.** The trace lists the Bangor Dome write of `0x0A6&02`
    (`0x001` obj11 fn1) on DS only; the SNES decoder finds it only in
    `0x072` (Guardia Forest Dead End).
  - **Every native save through `0x5A` holds `0x0A6&02 = 0`.**
  - **What 2d does.** It pins `0x0A6&02 = 00` on every 2d counter, with a
    named ban (section 4). Today such a save fails only on D3′ "0x0A6 bits 0x02
    have no entry".
  - **A Medina entry by door** (not the pillar) also leaves `0x199&80` clear,
    which W11 rejects.
- **0x1F0's other bits stay out.** One DS-only site writes `0x1F0&10` in the
  2300 A.D. Arris Dome script `0x007` obj11 fn0. It is outside this window and
  not admitted.

### Event `0x14C`: the Proto Dome Portal counter

The 2c gate needed amendment A0 because `0x14C` differed. The real lineages
(`s13`, `d16`, the corpus) hold `00`; the aligned 2c lineage holds `10`.

- **Every access, both ROMs, identical.** The decoded sites are script `0x15C`
  (`0x0E3` Proto Dome Portal) object 13 only:
  - fn0: reads it into a local (sprite priority when at least `0x10`);
  - fn1: reads it, and when it is at least `0x10` and `0x14A&01` is clear,
    sets `0x14A&01` and gives item `0xCD`, the Power Tab;
  - fn2: on touch, below `0x10`, increments it and writes it back.
- **No other reader.** A raw scan of every script for its operand forms found
  only these sites, and no undecoded span holds one. The SNES ROM has no
  long-address access to `7F014C`. The engine gaps were closed before S2
  landed (static, scratch tools in
  `local-data/runtime-probe/story-stage2d-s2-trace-20261002/`):
  - **SNES.** A whole-ROM scan finds 21 absolute-form operands `4C 01` (10
    abs, among them the seven above, 8 abs,X and 3 abs,Y) and no long or
    long,X `7F014C`. All but two sit in data or mid-instruction (inferred from
    context, not from full code coverage). The two code hits, `CE:E3DD
    LDA $014C,Y` and `CE:E5D2 STA $014C,X`, are one unrolled word-copy block
    whose only callers (`CD:3640`, `CD:3652`) set Y ≥ `$B900` and X ≥ `$C161`,
    so neither reaches `$7F:014C`. The same scan finds the known `0x1E0` reader
    `C1:F49A`.
  - **DS.** A sweep of ARM9 and every overlay, in ARM and Thumb, tracking
    constants and event-pointer bases, finds 44 candidates at offset `0x14C`
    or `0x374`. None has an event-pointer base and none is a real byte access:
    they are word fields of other structures, stack slots or misdecoded
    bytes. The same scanner finds the known `0x1E0` readers.
  - **Not resolved statically:** computed or indexed accesses, such as bulk
    save, load and new-game copies, or the event pointer passed as an
    argument.
- **Verdict: make `0x14C` template-owned (change S2).**
  - It is never written, and it is ignored by A1/A2, D3′/D5 and the settled
    story record, like `0x1EC`/`0x1EE` in `EXCLUDED_EVENTS`.
  - Bitfield history would be wrong: OR-merging a counter makes values such as
    `10 | 03 = 13`.
  - A stale template count only changes how many more touches the Power Tab
    needs. Its award flag `0x14A&01` stays unlisted, so a leg that collects it
    rejects (D5, `0x14A bits 0x01 have no entry`). This is a named ban, until
    `0x14A&01` is admitted as a pickup.
- **Prototype check.** An anchor whose only difference is `0x14C` (`00` against
  `10`) rejects today with A1 "events differ outside history entries: 0x14C".
  With S2 it passes with W1 only.
- **Separate change.** Like S0, S2 changes verdicts of the gated 1a, 2a, 2b
  and 2c profiles, so it lands and is tested on its own, before 2d.
- **Follow-up for 2c.** S2 would have made amendment A0's corridor walk
  unnecessary, and it lets an `s13`/`d16`-descended save join the aligned 2c
  lineage on `0x14C`. Its other route bits (`0x058&20`, `0x0A4`, chests) still
  differ.

### Locations

- **Heckran Cave exit.** `0x030` (36,28) leads to the world at (85,57) on
  `0x1F0`. The cave field saves' DS copies (680, 448) = (85,56) agree.
- **The vortex.** After Heckran, the vortex is a script
  `ChangeLocation 0x1F0 (55,50)`, as in 2c.
- **No era change.** Both window counters stand on `0x1F0`, and both platforms'
  1000 A.D. world saves already pass the 2c position and copy checks. A
  `0x51` save at (85,57) after a declined vortex (R3) would be the first
  `0x51` save off the vortex tile.

## 4. Stage 2d plan

### Window

| Choice | Decision |
|---|---|
| Extend 2c or a new window | **Extend 2c**, relabelled `2d`. A separate window could not carry a `0x4E → 0x51` hop, because its source would resolve to 2c |
| Pairs | 2c's (`51`,`0x1F0`), (`57`,`0x1F1`), (`5A`,`0x1F1`) plus (`4E`,`0x1F0`) |
| Story masks | 2c's (`0x000`, `0x0A6&01`, `0x0A9&1E`, `0x19A&07`) plus `0x1A3&02` and `0x1F0&01`. `0x1AE` and `0x19A&40` are global history entries |
| DS bytes (W3) | Unchanged: `0x2138 = 07` |
| Keys | No key gain or loss (as 2c) |
| `0x4D` | **Out** on both maps. On `0x1F2` it adds the Proto Dome pillar and an era change for no new boundary. On `0x1F0` it needs the Bangor detour, which sets `0x0A6&02`, and no save holds it |
| Hops `0x4E → 0x57`/`0x5A` | Allowed, because the window is one. Leg C gates `4E → 57` |
| Prerequisite | Change S2 (`0x14C` template-owned) |

### Admitted entries (admission table version 7)

| Entry | Merge | Observed | Window scope | Admission route |
|---|---|---|---|---|
| `0x000` | value | adds `0x4E` | 2b/2d (W2) | `SetStoryline 4E` identical; matched native `4E → 51` on both platforms |
| `0x1F0&01` | bitfield (story) | `00`, `01` | 2d | `0x1AC` obj3 fn1 identical; matched `4E → 51` (an identical transition) |
| `0x1A3&02` | bitfield (story) | `00`, `02` | 2d | `0x1AD` obj0 fn0 identical; matched `4D → 4E` |
| `0x1AE&01/02/04/10/20/80` | bitfield (history), one entry per bit | `00` and the bit | global | One-time ambush sites, identical; matched `4D → 4E` on both |
| `0x1AE&08`, `0x1AE&40` | bitfield (history) | `00` | global | **Nominated**; admitted after step 0's run R1 observes them on both platforms |
| `0x19A&40` | bitfield (history) | `00`, `40` | global | Position trigger in `0x1A5`, identical; matched `4D → 4E` on both. Converted for the first time in Leg A (step 0 skips the hut) |
| `0x199&80`, `0x19C&20`, `0x1A2&01` | | | | **Not admitted.** Set before any `0x4E` world save; constant in the window; pinned by W11 |
| `0x14C` | | | | **Not in the table.** Template-owned by S2 |

### Guards

All 2b and 2c guards carry over. W5 (magic) is unchanged.

| # | Mode | Check | Rejection reason |
|---|---|---|---|
| W2 | both | The window gains (`0x4E`, `0x1F0`) | unchanged |
| W11 | both | **Pins.** At `4E`: `0x199&80`, `0x19C&20` and `0x1A2&01` set; `0x1F0&01 = 00`; `0x1A3&02` is `00` or `02`; 2c bits 0. At `51`/`57`/`5A`: the Medina bits set, `0x1A3&02 = 02`, `0x1F0&01 = 01`, and the 2c pins. At every 2d counter: `0x0A6&02 = 00` | `story bits and counter disagree: …`; for `0x0A6&02`, the Bangor ban below |
| W13 | both | **Magic constant in 2d.** `0x1E0&41 = 41` and `0x0E1&02` set on every 2d save | `magic access and story counter disagree: …` |
| W5a | both | **Named magic difference.** The source's and template's `0x1E0 & 0x7F` differ ([section 2](#how-the-converter-treats-it-today)) | `magic access differs: source …, template …` |
| D3′ | delta | The 2d story masks | `not supported in the 2d window: …` |

- **W13** is a two-way rule. It pins the post-Spekkio state on every save of
  the window, so a synthetic or hand-edited `0x4E` save without magic rejects
  even though W5 holds.
- **Route bans, each with its named reason:**

  | Ban | Guard | Message |
  |---|---|---|
  | A new Spekkio grant during the leg | W5a, W5 | `magic access differs: …` |
  | The Bangor Dome gate used to reach 1000 A.D. | W11 on `0x0A6&02` | `not supported in the 2d window: 1000 A.D. was reached through the Bangor Dome gate (0x0A6&02). Convert a world save made before it, or use a default profile` |
  | Medina entered by door, not the pillar | W11 on `0x199&80` | `not supported in the 2d window: Medina was entered without the End of Time pillar (0x199&80)…` |
  | A declined vortex | W11 on `0x1F0&01` | `not supported in the 2d window: the vortex after Heckran was declined (0x1F0&01)…`, until R3 records one |
  | An ambush bit not yet observed | D5 | `not supported in the 2d window: 0x1AE&08 (never observed)…`, until R1 |
  | The Proto Dome Power Tab | D5 | `not supported in the 2d window: the Proto Dome Power Tab (0x14A&01)…` |
  | The 2c bans | as 2c | the Gold Helm, an inn rest, chest 31 |

- **Synthetic partial crossings,** each rejected:
  - `0x4E` with `0x1F0&01` set;
  - `0x51` with `0x1F0&01` clear (the declined vortex);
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

No key, roster, magic or `0x14C` write.

### Files

| File | Change |
|---|---|
| `story_state.py` (change S2, first) | `EXCLUDED_EVENTS` gains `0x14C`, commented as the Proto Dome Portal touch counter |
| `planners/story_crossing.py` | `WINDOW_2C` → `WINDOW_2D` (stage `"2d"`): the new pair, story masks and pins. W13 in `_pinned_failures`. W5a in `hop_failures` and on anchors. The ban texts for `0x0A6&02`, `0x199&80`, `0x1F0&01`, `0x1AE&08/40` and `0x14A&01`. `WINDOWS = (WINDOW_2B, WINDOW_2D)` |
| `story_report.py` | `StoryStage` adds `"2d"`; `report_stage`'s fallback names `"2d"` |
| `data/story_admission_table.json` | Version 7, stage `2d`: the counter's observed list gains `0x4E`; the new entries above; the method text names `0x14C` as excluded (S2) |
| `story_admission.py` | Docstring: version 7 |
| `core/policies/capability_profiles.py` | Crossing descriptions name the 2d window |
| `data/release_scenarios.json` | Line 822 names "the stage 2c window (Heckran to Zombor)"; rename it for 2d |
| `docs/implementation/operator-guide.md` | The 2c subsection becomes "Stage 2d window: Medina to Zombor", with the bans above |

### Tests

These go in `test_story_crossing.py`, parametrized by format, plus S2's tests in
`test_story_transport.py`.

1. **S2.** The record reads `0x14C` as 0. An anchor whose only difference is
   `0x14C` passes with W1. A return whose leg changed `0x14C` writes nothing
   there. An old sidecar whose ancestor holds a raw `0x14C` yields no delta.
2. **W2.** `0x4E` on `0x1F0` resolves to 2d. `0x4E` on `0x1F2` and `0x4D` on
   either map reject.
3. **Writes.** `4E → 51` writes exactly:
   - from a post-cave ancestor, the counter, `0x1F0&01` and the tuples;
   - from a pre-cave ancestor, also `0x1A3&02` and the changed `0x1AE` bits;
   - when changed, `0x19A&40`.

   No other byte changes.
4. **`4E → 57` in one hop** writes the cave and 2c bits, and L1 holds.
5. **W11, W13 and W5a.** The synthetic partial crossings and every ban above
   reject with their named reason.
6. **Scope.** A 2d return that changes `0x0A4` or `0x150` rejects under D3′.
7. **Unchanged 2b and 2c verdicts.** Every existing crossing test keeps its
   result; only the stage label changes from `2c` to `2d`.
8. **The controls of section 5,** each asserting its full reason set.
9. **Local data** (`test_story_census.py`, skipped when absent). After step 0,
   the aligned `0x4E` pairs anchor with W1 only, and the played legs replay.

## 5. Gameplay gate (2d)

**General rules.** These are the 2c rules: declarations before play, immediate
save and fresh reload after each conversion, `--sidecar-in`, Wait mode, and
returns onto the recorded origin.

**The prototype.** Every control and leg below was first run offline. The
script `proto/proto2d.py` monkeypatches the proposed `WINDOW_2D` and table
version 7 into the current converter in-process (no tracked change), and runs
`ct-convert` on synthetic saves:

- the 2c aligned anchors (`S-Heck-aligned-allslots`, `D-Heck2`), set to
  `0x4E` at (85,57), before or after the cave;
- the leg sources, derived from the anchor outputs.

W13 runs as pins, so its text in the prototype is W11's. W5a and the ban texts
are not prototyped. Their reasons are listed as planned additions.

**Inputs:**

| Label | Path | sha256 (prefix) |
|---|---|---|
| S-EoT | `campaign-denadoro-20260930/snes-agent/s12/frozen/end-of-time-spekkio.srm` | `ea8a722b60f857eb` |
| D-EoT | `campaign-denadoro-20260930/ds-agent/d13/frozen/eot-magic.sav` | `e0717478410f6d2d` |
| S-Cave2 | `story-crossing-2c-20261001/snes-S0c/frozen/heckran-pre2.srm` | `f919bc8e5c6a1917` |
| D-Cave2 | `story-crossing-2c-20261001/ds-D0a/frozen/heckran-pre2.sav` | `8ecce45905fb4ffc` |

### Step 0: native recordings (no conversion; S2 landed)

| Run | Platforms | From | Play | Keeps |
|---|---|---|---|---|
| R1 | both | S-Cave2, D-Cave2 | In `0x02F`, trigger the `&08` spot (x = `0x17`) and touch object 2 (`&40`), short of Heckran's trigger. Walk out by the 2c R1 route to (85,57). World-save | The post-cave pair, with `0x1AE&08/40` observed. Accept on A1/A2 both ways |
| R2 | both | S-EoT, D-EoT | SNES: the 2c A0 route bits (Arris left console `0x0A4` 61→41, Crane Room console `0x058&20`, chests 128–130, 147, 148). With S2, **no corridor walk**. Medina pillar. **Skip Melchior's hut.** World-save before the cave | The pre-cave pair. Accept on A1/A2 both ways, with the cave bits, `0x19A&40` and `0x1F0&01` clear |
| R3 | DS | D-Cave2 | Fight Heckran; **decline** the vortex; walk out; world-save at (85,57) | Whether a decline exists, and the first `0x51` save off the vortex tile. If it exists, relax W11 to allow `0x1F0&01 = 00` at `0x51` in a later change |

If R2's DS route differs in a story byte (A9c held `0x058&40`, the B,B crane
code), stop and record it; the pre-cave legs then wait.

### Leg A: DS plays Melchior's hut, the cave and Heckran

1. **Anchor.** SNES pre-cave → DS onto the DS pre-cave save. Expected: W1
   only (prototype: passes).
2. **DS play.** Melchior's hut (`0x19A&40`), Heckran Cave, the save point (keep
   a copy: N1), Heckran, Yes at the vortex, and a world save at the vortex tile.
3. **Convert.** DS → SNES onto the SNES pre-cave all-slot copy.
   - **Declared writes:** `0x000` 4E→51, `0x19A` +`40`, `0x1A3` 00→02, the
     `0x1AE` bits the leg set (declared from the source after play, before the
     conversion), `0x1F0` 00→01, and the tuples with primary `0x1F0`.
   - Prototype: passes. Nothing else changes.
4. **SNES checks.**
   - The cave: no Heckran, and the cave entrance scene does not replay.
   - Medina: the post-Heckran state.
   - The 2c continuation: Leene Square Telepod → Truce Canyon (`0x54`) still
     works.

### Leg B: SNES plays the cave and Heckran (mirror)

1. **Anchor.** DS pre-cave → SNES (prototype: passes).
2. **SNES play** as in Leg A.
3. **Convert.** SNES → DS, with the DS copies at the vortex tile × 8
   (prototype: passes, the same writes).
4. **DS checks** as in Leg A, plus the DS minimap on the world.

### Leg C: one hop from the pre-cave anchor to `0x57`

From Leg A's pre-cave anchor (a fresh copy), DS plays the cave, Heckran, the
era change and the Jerky chain to `0x57`, and returns in one hop.

- **What it covers.** This one return exercises every admitted 2d entry and the
  2c entries: `0x000` 4E→57, `0x0A6&01`, `0x0A9&1E`, `0x19A&01`, `0x1A3&02`,
  `0x1AE`, `0x1F0&01`, and the tuples across the era change (prototype:
  passes).
- **The 2c era-change checks** follow: position, file-select text, music,
  minimap, the forest and castle, and a re-save diff.

**Continuation.** At the end of each leg: one battle, a world save and a
conversion back, expecting an empty story delta.

### Controls

Each control must exit with status 2 and write no output. The planner collects
every failure, so each row lists the **full reason set** the prototype
reported, plus any planned additions in brackets. A control passes only if
the reasons equal that set.

| # | Control (inputs) | Full expected reasons |
|---|---|---|
| N1 | Field save: the Leg A cave save-point copy, with the anchor sidecar | G3 `source fails the world-save test: primary map 0x031 …; event 0x1CF is 0x80 …; DS 0x2052 …, 0x2054 …, 0x204A is 3, 0x2050 is 2, 0x2129 is 128`; W2 `outside the story-crossing windows: source counter 0x4E on map 0x031`; D3′ `not supported in the 2d window: story events 0x1CF; 0x1CF&80 is a scene byte and is never written`; L1 `planned output counter 0x4E on map 0x031 is not a pair of the 2d window` |
| P1 | Partial cave (played, positive): a pre-cave copy enters `0x030` and the river, leaves, world-saves; convert | Passes; writes `0x1A3&02`, the ambush bits and the tuples |
| N2 | Unobserved ambush (played, only if R1 failed to observe it): a leg that sets `0x1AE&08` | D3′ `not supported in the 2d window: story events 0x1AE; 0x1AE&08 value 0x08 was never observed natively` [+ the ban text] |
| N3 | S0b (`0x4E` on `0x1F2`) as an anchor onto the DS post-cave save | W2 `outside the story-crossing windows: source counter 0x4E on map 0x1F2`; A1 `not a first-hop pair: primary differs` (without S2 also `events differ outside history entries: 0x14C`) |
| N4 | A `0x4D` 2300 A.D. world save (played, the Proto Dome pillar), as an anchor onto the SNES pre-cave save | W2 `… source counter 0x4D on map 0x1F2`; A1 `primary differs; events differ outside history entries: 0x000, 0x199, 0x19C, 0x1A2` (without S2 also `0x14C`); onto a post-cave template, the cave bits too |
| N5 | Spekkio revisit (played): Robo in the party, Spekkio, back, world-save, return | Player guard `Story history requires loss-free player transfer, including play time` (the tech unit is kept by `de1e3d1`); D3′ `not supported in the 2d window: roster, story events 0x1E0, 0x1E2`; D5 `0x1E0 bits 0x08 have no entry; 0x1E2 bits 0x01 have no entry`; W5 `magic access 0x1E0 must agree with the tech plan` [+ W5a]. Without a roster change, the same set minus `roster` |
| N6 | Synthetic: `0x4E` with `0x1F0&01` set | W11 on the source and the planned output: `story bits and counter disagree: source 0x1F0&01 is 0x01 at counter 0x4E, not 0x00` (twice, source and planned output) |
| N7 | Synthetic: `0x4E` with `0x1E0 = 00` | Player guard; W13 on the source and the planned output; D3′ `story events 0x1E0; 0x1E0 bits 0x47 have no entry`; W5 [+ W5a] |
| N8 | Cross-window (unit test only): a 2b ancestor with a 2d source | `crosses story-crossing windows: ancestor 2b, source 2d` |
| N9 | Leg A's return with `snes.story_history_experimental` | D3 `outside stage 1a: counter, story events 0x000, 0x1A3, 0x1F0` (the history entries `0x19A&40` and `0x1AE` are not listed) |
| N10 | Forked template: Leg A's return onto its origin after one extra battle and save | D2 `template differs from the recorded origin (fork)` |
| N11 | The Bangor detour (played if reachable, else synthetic): `0x0A6&02` set, Medina by the pillar | D3′ `not supported in the 2d window: story events 0x0A6; 0x0A6 bits 0x02 have no entry` [+ the Bangor ban]. With a door entry, add W11 `0x199&80` on the source and the planned output |
| N12 | The declined vortex (R3's save, if it exists) as a return source | W11 `source 0x1F0&01 is 0x00 at counter 0x51, not 0x01` and the same on the planned output [+ the decline ban] |
| N13 | Cross-lineage magic (synthetic): an anchor whose SNES side holds `0x1E0 = 4D` onto the DS pre-cave save (`47`) | Player guard; A1 `not a first-hop pair: events differ outside history entries: 0x1E0` [+ W5a] |
| N14 | Melchior differs at the anchor (synthetic): SNES pre-cave without `0x19A&40` onto DS with it | A2 `source and template differ at pickup or flag bits 0x19A&40; if this save returns from the other platform, supply its story sidecar` |

N5 doubles as the played check that W5 still catches a magic change inside a
window. The prototype's logs are in `proto/controls.log` and
`proto/controls2.log`.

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
  - not `0x14C`, which S2 makes template-owned;
  - DS `0x2138` bit 0, by the derivation `0x2138&01 = 0x0A8&40`.
- **Window.** It would merge 2b and 2d into one window, because a hop's saves
  must share a window.
- **Native pairs needed:** world saves at `0x42`, `0x45` and `0x4D` on
  `0x1F2`, on both platforms.

## 8. Risks

1. **The assumption most likely to be wrong:** that the Medina and cave
   bytes vary only in the admitted ways.
   - `0x1AE` is route-dependent ambush history, and two of its bits are unseen
     until R1.
   - The Truce-side detour (`0x0A6&02`) and a declined vortex are inferred,
     and banned until recorded.
   - The pre-cave state rests on one corpus save and the static trace until
     R2 records it.
2. **S2's safety rests on a static reader search.** The script readers are
   exhausted on both ROMs, and the SNES and DS engine scans found no other
   access ([Event `0x14C`](#event-0x14c-the-proto-dome-portal-counter)).
   Computed and indexed accesses remain unresolved.
3. **Step 0's pre-cave replay** depends on the 2c A0 detour working again from
   the End of Time. The DS B,B crane code (`0x058&40`) already split one
   play-on from the native route.
4. **The prototype is not the code.** It runs W13 as pins and lacks W5a and
   the ban texts. The implementation must reproduce its reason sets plus those
   additions.
5. **Decoder coverage.** Producers come from the ct021 decoders. The `0x1AE`
   bit meanings are not decoded beyond their sites.

## 9. What blocks 2d

Met: the gate passed on October 2, 2026
([validation](../implementation/story-crossing-2d-validation.md)).

## Limits

- **Routes.** One native route per platform. Both visited Melchior's hut and
  finished the cave before saving. No native `0x4E` world save exists.
- **Producers.** These come from the ct021 decoders. DS table-indexed accesses
  and undecoded spans were raw-scanned only. The decoders give opcodes
  `DC..DF` (change location) a length of 2; they are 5 bytes on SNES and 6 on
  DS. A patched scratch copy cut the undecodable functions from 43 to 31
  (SNES) and 25 to 8 (DS). The ct021 tools were not changed.
- **Prototype.** The controls ran on synthetic saves derived from the 2c
  aligned anchors, not on played saves. The prototype is scratch code under
  `proto/`, and its reason sets describe today's planner with the 2d window
  patched in.
- **Reachability.** The `0x42`/`0x45` world-map claims are static or inferred
  from the play-on records; no save was made there.
- **Map labels.** These come from the mcred location list and are navigation
  labels.
