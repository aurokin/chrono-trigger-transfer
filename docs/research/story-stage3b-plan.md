# Story transport stage 3b: from Robo's join to the End of Time save point

[Research index](README.md) · [Evidence data](../../data/story_stage3b_admission_evidence.json) · [Stage 2e plan](story-stage2e-plan.md) · [Stage 3 plan](story-stage3-plan.md) · [Stage 2b plan](story-stage2b-plan.md) · [2b gate](../implementation/story-crossing-2b-validation.md) · [3a gate](../implementation/story-crossing-3a-validation.md) · [2e gate](../implementation/story-crossing-2e-validation.md)

Status: implemented (7212748); the gameplay gate passed on October 3, 2026
([validation](../implementation/story-crossing-3b-validation.md)). The plan text below
was written offline: No emulator was run,
no tracked source changed and no write ownership changed. It follows the
[stage 2e](story-stage2e-plan.md) and [stage 3](story-stage3-plan.md) plans in
structure, evidence standard and guard style. Methods:

- **Save scan.** Every distinct readable slot under `local-data/`, read with the
  repository's adapters and `story_state`.
- **Live captures.** The event buffers the 2b play-ons (A9, B7), the 3a R1 route
  and the DS probe captured between the Factory and Spekkio.
- **Native diffs.** Same-lineage pairs of a `0x3C` 2300 A.D. world save and a
  `0x4C` End of Time save-point save, diffed across the whole slot.
- **Script traces.** The 2d listings of scripts `0x29`, `0x15B`, `0x11B` and
  `0x11C` and its event-site table (ct021 decoders, both ROMs).
- **The prototype.** A scratch patch puts the proposed rule into today's
  converter in-process. It runs `ct-convert` on played and synthetic saves and
  re-runs all 56 recorded story-crossing transport cases and all 81 replayable
  recorded gate controls.
- **Scratch tools.** They live in
  `local-data/runtime-probe/story-stage3b-plan-20261003/` (ignored).

Revision after review, October 3, 2026:

- **Gate order.** S0-0, a DS boot of the prototype's SNES → DS output, now runs
  before any merge code. The 2e evidence (274 of 274 world boots restore the
  saved locals) is about world boots and says nothing for this field boot. A
  fallback that writes the fully determined native End of Time locals (F1),
  plus the two song bytes (F2), is planned in case S0-0 fails. S0-0's re-save
  is compared with QB itself, not with D-4C.
- **Story masks per band.** The plain union let a hop at `0x4E`–`0x5A` carry
  an Arris Dome console toggle (`0x0A4&61`, `0x0EC&61`). 2300 A.D. is
  revisitable after the grant: the 2d step-0 SNES saves toggled `0x0A4&20` at
  `0x4D`, and the 2c detour saved there at `0x4E`. D3′ now uses the 2300 A.D.
  masks on hops that end at or below `0x3C`, the 2e masks on hops that start
  at `0x4C` or later, and the union only across the gap. The prototype shows
  the hole (Y19 passes under the union) and its fix.
- **Every played control replayed.** All 81 replayable gate controls of 2a,
  2b, 2c, 2d, 2e and 3a were replayed offline with and without the patch, and
  their full reason sets were diffed (section 4). The first run differed on
  two. Magic is now pinned off at every counter below `0x4D`, and the Bike Key
  gain is allowed only on hops that end at or below `0x3C`. After those fixes
  all 81 match.
- **S3 joins 3b.** The Factory chests (121–131, 147, 148) are admitted as
  pickups, and Leg I is required. Native `0x4C` saves with Robo active at
  Gaspar's Party screen are now required step-0 recordings: the End of Time
  layout comes from four agent saves, not from a game rule.
- **The strip.** Check X restated: exactness comes from J5 and D2 (the template
  is the ancestor's party and the recorded origin) plus J9 (the source's
  layout). New test Y20/Y20b: a template whose Proto Dome choice differs from
  the ancestor's.
- **Residue named.** The SNES bytes QA keeps from the template are listed
  before S0-1. The copies constant is recorded as an assumption, and L2′ rejects
  a DS source whose copies show a walk-out.

## Answers first

- **Census headline.** Ten counter steps lie between Robo's join and Spekkio
  (`3C → 3F → 40 → 42 → 45 → 48 → 49 → 4A → 4B → 4C`), but saves exist at only
  two places on both platforms:
  - the Factory B1 save point at `0x3C`;
  - the End of Time save point at `0x4C`.

  The only other save in the gap is one DS End of Time save at `0x49` (A9d).
  There is no world save from the Factory to the End of Time on either
  platform. The 3a gate's attempt at `0x42` failed (input lock, then the A
  press entered Proto Dome). SNES refused an End of Time save before `0x4C` in
  the B7 play-on.
- **The delta is small and identical.** Three same-lineage pairs (SNES
  B6c → B7p2, SNES `s06 → s10`, DS A6a → D-4C) change exactly the same events
  from the `0x3C` world save to the `0x4C` save-point save:
  - `0x000` `3C → 4C`;
  - `0x058&05` `00 → 05` (Factory entered, Robo console);
  - `0x05C&20` (B1 hatch);
  - `0x1D0&03` (password, Power Core);
  - `0x150&03` → `00` (Proto Dome at `0x42`);
  - `0x0A8&40` (Gaspar's first talk);
  - `0x1CF` `00 → 80` (the save-point latch);
  - plus route chests (campaign only).

  Every producer is identical on both ROMs. On all four agent `0x4C` saves the
  roster is `00 01 02 82 81 03`, on both platforms. Keys and the joined mask do
  not change.
- **DS-only bytes.**
  - `0x2138` `06 → 07` at the End of Time arrival (`= 0x0A8&40` on every slot).
  - Mode bytes `5/0/00` (world) → `2/0/80` (End of Time).
  - World copies → `(432,192)`, the R-Series drop (54,24), on every native DS
    End of Time save.
  - Locals follow one fixed rule on every native `0x4C`/`0x4D` save: the tile,
    the facing and the three active IDs, all else 0.
- **Design: one window, masks per band.** `WINDOW_2B` merges into `WINDOW_2E`
  as one window, labelled `3b`.
  - **Why not a new window.** The hop's ancestor (`0x3C` world) and source
    (`0x4C` End of Time) are already pairs of 2b and 2e. Overlapping windows
    make `window_of` ambiguous. A bridge between windows would add a second
    continuity rule beside W2.
  - **Masks per band.** D3′ keeps each old window's masks on its own hops. Only
    the gap-crossing hop sees the union.
  - **The new hop shape is "arrive" (world → field):** ancestor and template on
    the 2300 A.D. world at `0x3C`, source on the End of Time save point at
    `0x4C`. It is the reverse of 2e's leave hop. Its location is
    source-owned, and the output becomes a save-point save.
  - **What stays out:**
    - Factory B1 saves (a second save point on a counter that already has a
      world pair);
    - world saves at `0x42`/`0x45` (no natives, and not where players save);
    - End of Time saves at `0x48`–`0x4B` (no SNES save; DS only).

    Each gets a named ban.
- **Prototype.** Both played arrive hops pass:
  - DS D-4C → SNES onto the 2b A6 origin;
  - SNES B7p2 → DS onto the 2b B6b origin.

  They write exactly the declared bytes, and a variant with chests 121–123
  carries the chests. Continuations write an empty delta, and the 3a grant
  chains on from either output. All 56 recorded transport cases stay
  byte-identical, and 23 controls reject. All 81 replayable gate controls of
  2a–3a give the same full reason set with and without the patch.
- **Riskiest part.** A SNES → DS arrive output boots on DS at the End of Time
  save point with the 2300 A.D. world template's field residue:
  - locals with no save-point coordinates or party IDs;
  - `0x2082 = 05` (native End of Time `00`);
  - `0xD58` world value (native `3E`);
  - written copies `(432,192)`.

  No field boot with world residue has run. The 2e boots tested the opposite
  case (world boots), so they do not cover it. S0-0 runs it first. Fallback F1
  writes the determined locals, and F2 adds `0x2082 = 00` and `0xD58 = 3E`.
- **Native saves needed.**
  - **Required before the legs (S0-3).** A native `0x4C` End of Time save on
    each platform with Robo active, chosen at Gaspar's Party screen: one with
    Crono, Marle and Robo, one with Crono, Lucca and Robo. Until they exist, J9
    admits only the Crono, Marle and Lucca layout.
  - **Required for Leg I.** A Factory route that opens the Factory chests on
    each platform (a fresh lineage from a `0x3C` world save).
  - **Not needed.** Legs G and H reuse played saves on 2b lineages: D-4C (3a
    R1) descends from the DS A6 immediate save, and B7p2 (2b play-on B7) from
    the SNES B6c save. Their origins and sidecars exist.
  - **Optional.** `0x42`/`0x45` world saves, for a later extension; a SNES End
    of Time save attempt at `0x49`–`0x4B`.

## 1. Census of the gap

Hashes and the full tables are in the
[evidence data](../../data/story_stage3b_admission_evidence.json) (`census`).

### Saves and captures per counter

| Counter | Event | SNES | DS | Kind and map |
|---|---|---|---|---|
| `3C` | Robo joined | `s06`, N2, SNES-L, 2b gate saves | `d10`, DS-M, 2b gate saves | World `0x1F2` (2b window) |
| `3C` | Factory entered (`0x058&04`) | — | N5 source (A9a) | World `0x1F2`, FACTORY_BAN |
| `3C` | Factory B1 | `s07`, `s09`, B7p1 | `d11`, `d12`, A9b, A9c, R1 pw-done, pre-core | Field `0x0E5` (32,22); DS modes `3/2/80`, copies (115,36) |
| `3F` | Generator | — | capture `gen1` (`0x0EB`) | None. The R-Series trigger stands between the Power Core and the exit (inferred) |
| `40` | R-Series | captures (B7p2, `s10`) | captures (R1, A9d, `d13`, `0x0E6`) | None |
| `42` | R-Series won; drop at (54,24) | — | capture `cp42` (inside Proto Dome) | World reachable; no save (R1-cp failed) |
| `45` | Proto Dome door scene | — | capture `gate-45` (`0x0E3` (24,11)) | World reachable by walking out (inferred) |
| `48` | End of Time arrival | — | captures `eot-arrival`, `exch-*` | None |
| `49` | Gaspar's first talk | Refused in B7 | A9d (`b57a0000`) | Field `0x1D0` (24,22), DS only |
| `4A`, `4B` | Bucket; Gaspar again | — | probe captures | None |
| `4C` | Spekkio's first talk | `s10`, B7p2 | D-4C (R1), D-4C′ | Field `0x1D0` (24,22) (2e window) |

**The SNES refusal is unexplained.** The save-point object (`0x11B` object 13)
is byte-identical on both ROMs and has no counter test. The DS saved at `0x49`
only on exact tiles reached with single-frame steps. The B7 refusal may be the
same tile problem. It is recorded as observed, not as a rule.

### Transitions and producers (identical on both ROMs)

| Step | Changes | Producer |
|---|---|---|
| Factory entrance | `0x058&04` | `0x027` (`0x0E4`) obj8 fn1 |
| B1 hatch | `0x05C&20` | `0x028` (`0x0E5`) obj12 fn1 |
| Robo console | `0x058&01` | `0x029` (`0x0E6`) obj17 fn1 |
| B3 password | `0x1D0&01` | `0x075` (`0x0EB`) obj14 fn3 |
| Generator, `3C → 3F` | counter (direct write); `0x1D0&02`; `0x1ED` transient | `0x075` obj1 fn3 |
| R-Series, `3F → 40 → 42` | `SetStoryline 40` (obj6 fn6); `SetStoryline 42` in the map init after the battle; `AddPartyMember 03`, drop to (`0x1F2`,54,24) (obj4/obj5 fn10..13) | `0x029` |
| Proto Dome at `0x42` | `0x150&03 → 00`; Robo and the stay-behind member out, Marle and Lucca in (static) | `0x15B` fn (0,0), `IfStoryline == 42` |
| Door scene, `42 → 45` | `0x150&03` cleared again, `SetStoryline 45`, to the Proto Dome Portal | `0x15B` obj8 fn6..9 |
| Gate, `45 → 48` | counter; DS `0x2138 \|= 01` (DS-only opcode); `0x0A8&3F`, `0x0A6&B0` cleared (already 0) | `0x11B` obj14 fn0 and fn (0,1) |
| Gaspar, `48 → 49` | `0x0A8&40`, counter; the Party screen | `0x11B` obj28 fn1 |
| `49 → 4C` | counter only | `0x11B`, `0x11C` (stage 3 plan) |

- **Not observed.** Both R-Series drop functions also decode a
  `SetEventBit 0x1F0&80` on both ROMs. No save or capture holds it, so it stays
  unlisted and rejects.
- **Chains.** The live chains (DS R1, DS A9, SNES B7) show each step in the
  order above. They are listed in the evidence data under `lineage_chains`.
- **Route history.** The DS A9 route also set:
  - Factory chests (`0x010` `2E`, `0x011` `0F`, `0x013` `18`);
  - the Crane Room console `0x058&20`;
  - a crane code `0x058&40`.

### Roster

| Point | Layout | Evidence |
|---|---|---|
| `0x3C` | Join layouts (Marle stays `00 03 02 82 01`, Lucca stays `00 03 01 02 81`, swap variants) | 2b step 0 |
| `0x42` Proto Dome entry | Active Crono, Marle and Lucca; Robo to reserve | Static only (the DS live roster block does not follow party changes) |
| `0x48`/`0x49` Party screen | The player's choice; the save writes the final order | 2b play-ons |
| `0x4C` | `00 01 02 82 81 03 80 80 80` | Every native `0x4C`/`0x4D` save on both platforms; the X-menu reorder keeps the reserve |

- **The `0x4C` layout is an observation, not a rule.** It comes from four
  agent-played `0x4C` saves (`s10`, B7p2, D-4C, D-4C′) and their `0x4D`
  descendants, all of which kept or restored Crono, Marle and Lucca at
  Gaspar's Party screen.
- **Robo-active variants** (`00 01 03 82 81 02`, `00 02 03 82 81 01`) were
  seen only in SNES WRAM on the Party screen and never saved at `0x4C`. Later
  `0x4E`+ saves hold Robo-active rosters with the reserve `82 81` plus the member
  left out, so the family is likely, but each layout needs a native `0x4C` save
  (step 0, S0-3).
- **Joined mask** stays `F8`. **Keys** do not change.

### DS-only bytes

| Byte | World `0x3C` | Factory B1 | End of Time | Note |
|---|---|---|---|---|
| `0x2138` | `06` | `06` | `07` | Bit 0 set at every End of Time entry; `= 0x0A8&40` on every slot |
| `0x204A/0x2050/0x2129` | `5/0/00` | `3/2/80` | `2/0/80` | The 2e X2 save (End of Time after Medina) holds `3/2` |
| Copies `0x2052..0x2055` | Primary × 8 | (115,36) × 8 | (54,24) × 8 = (432,192) | The last world entry: the R-Series drop |
| Locals | World residue | B1 save-point state | `0x012/0x014` = (24,22), `0x016` = facing, `0x022/0x024/0x026` = active IDs; every other local 0 | Fully determined: identical rule on all nine local native DS End of Time saves at `0x4C`/`0x4D` (A9d at `0x49` also holds Party-screen residue). Statically, `0x11B` object 0 recomputes them each frame (`GetPcCoords`, `GetPcFacing`, `ReadAbs8 7E2980..82`); no boot has shown it |
| `0xD5A`, `0x20AE` | `1F` | `1F` | `1F` | Unchanged after the join |
| `0x2082` / `0xD58` | `05` / world value | `05` / — | `00` / `3E` | Song bytes; the DS selector reads `0xD58` only when `0x1ED` is set (0 at every save) |
| Minimap, `0x209D`, `0x20B6`, bestiary, cursor | — | — | — | History or scene; template-owned in every stage so far |

### The `0x058&18` Factory map-init risk

- **Producers.** The Factory objects set `0x058&08`/`&10` just before a
  `ChangeLocation`:
  - `0x027` (9,1)/(10,1);
  - `0x028` (8,1);
  - `0x029` (16,1);
  - `0x02A` (8,1);
  - `0x075` (9,1).

  The destination's map init (0,0) clears them, again in `0x027`, `0x028`,
  `0x029`, `0x02A` and `0x075`. The scripts are identical on both ROMs.
  `0x05C&0F` (Crane Room toggles) works the same way.
- **No save holds them.** All 418 distinct local slots at counters `0x33..0x5A`
  hold `0x058&18 = 00` and `0x05C&0F = 00`. No save can be made mid-transition:
  saves happen on the world map or a save point.
- **Verdict.** The risk the 2a/2b plans named does not arise at either end of
  an arrive hop. 3b lists both masks as scene bytes (`never`), and the pins
  hold them at `00`.

## 2. Design

### The hop

| Kinds (ancestor, source, template) | Hop | Location | Stage |
|---|---|---|---|
| world, world, world | 2a/2b `33..3C`; 2d `4E..5A` | Source-owned | 2b, 2d |
| field, field, field | `4C → 4C/4D`, `4D → 4D` | Template-owned | 3a |
| field, world, field | `4D → 4E/51` (leave) | Source-owned + latch `00` + DS world modes | 2e |
| **world, field, world** | **`3C → 4C` (arrive)** | **Source-owned + latch `80` + DS save-point modes, copies, `0x2138`** | **3b** |

Only `ancestor = 0x3C` (world) and `source = 0x4C` (End of Time) are admitted.
Everything else that crosses the End of Time gets a named ban (section 3).

### Factory B1, the `0x42`/`0x45` world saves, and `0x48`–`0x4B`

| Candidate | Decision | Why |
|---|---|---|
| Factory B1 save point (`0x3C`, `0x0E5`) | **Out** (named ban); later extension 3c | Counter `0x3C` already has a world pair, and `pairs` maps one counter to one map. It needs a second save point with its own DS modes (`3/2/80`) and copies (115,36). The B1 → End of Time step is a cross-save-point hop that the stage 3 model rejects. Natives exist (A9b → D-4C, B7p1 → B7p2), so 3c is a code and gate question, not a recording one |
| World `0x42` (54,24), `0x45` | **Out** (optional extension) | No native save on either platform; R1-cp failed. They split the delta (Factory and R-Series, then Proto Dome and the End of Time) but the End of Time step is still an arrive hop. Players save at B1 or at the End of Time, not here |
| End of Time `0x48`–`0x4B` | **Out** (named ban) | No SNES save (refused in B7); the only DS save (A9d, `0x49`) has no SNES counterpart. 3a already left them out |

### Window

| Choice | Decision |
|---|---|
| Merge | `WINDOW_3B` (stage `"3b"`) replaces `WINDOW_2B` and `WINDOW_2E`. `WINDOWS = (WINDOW_3B,)` |
| Pairs | `33`, `34`, `37`, `3C` on `0x1F2`; `4C`, `4D` on `0x1D0`; `4E`, `51` on `0x1F0`; `57`, `5A` on `0x1F1`. Still one counter, one kind |
| Story masks (D3′) | **Per band.** A hop whose source is at or below `0x3C` uses 2b's masks. A hop whose ancestor is at `0x4C` or later uses 2e's. Only a hop that crosses the gap uses the union: 2b's ∪ 2e's ∪ `0x058&05`, `0x05C&20`, `0x0A8&40`, `0x1D0&03`, and the AK bans restrict that to the arrive hop |
| Why per band, not pins | The Arris console bits cannot be pinned. At `0x4C`–`0x5A`, `0x0A4&20` is `00` or `20` by route (41 on 249 local slots, 61 on 7). The 2300 A.D. map is revisitable after the grant through the Proto Dome pillar: 2d step-0 SNES R2b → R2c changed `0x0A4` `61 → 41` at `0x4D`, and the 2c S0b detour saved there at `0x4E`. Today's 2e rejects such a change (D3′), and per-band masks keep that |
| DS block (W3′) | Per counter: `0x2138 = 06` below `0x48`, `07` from it; `0x2166 = 07`; others 0; `0x2129` exempt on save-point records |
| Pins (W11′) | **`33..3C`:** 2b's pins; Factory and End of Time bits clear (`0x058&05 = 00` with FACTORY_BAN, `0x05C&20`, `0x0A8&40`, `0x1D0&03`); every 2e story mask clear; scene toggles `0x058&18`, `0x05C&0F` clear. **`4C..5A`:** 2e's pins; `0x058&05 = 05`, `0x05C&20 = 20`, `0x0A8&40 = 40`, `0x1D0&03 = 03`, `0x148 = 0F`, `0x150&0F = 0C`, `0x154 = 09`; toggles clear. Every local slot in each band holds these values |
| Magic (W13′) | 2e's pins at `4C..5A`; `0x1E0&7F = 00` and `0x0E1&02 = 00` at every counter below `0x4D`, pair or not (new; 2b relied on W5, and pinning only the pairs changed 2a N3's reasons at `0x35`) |
| Keys | The Bike Key gain per band: allowed only on hops that end at or below `0x3C` (a window-wide gain changed 2c N3b's key text). W10 still pins the key to counter ≥ `0x37` |
| `tech_owns_magic` | True for every hop (the window spans `0x4D`), so 2b hops also read `0x1E0` from the tech plan. W5 still applies; the new magic pins compensate |
| Party rules | J1–J3 on records at counters ≤ `0x3C` (keyed on the counter, not on `window is WINDOW_2B`); J9 on the arrive hop |

## 3. Plan

### Admission table version 10

| Entry | Merge | Class | Admission | Observed | Producer (identical) |
|---|---|---|---|---|---|
| `0x058&05` | value | story | admitted | `00`, `04`, `05` | `0x027` obj8 fn1 (`&04`), `0x029` obj17 fn1 (`&01`). Replaces nominated `0x058&25` |
| `0x058&20` | bitfield | story | nominated | `00`, `20` | `0x02A` obj9 fn1 (Crane Room console, DS route only). Named ban |
| `0x058&18` | value | scene | never | `00` | Map-init toggles (section 1) |
| `0x058&40` | — | — | unlisted | — | Crane code (DS A9 route). Named ban |
| `0x05C&20` | bitfield | story | admitted | `00`, `20` | `0x028` obj12 fn1 |
| `0x05C&0F` | value | scene | never | `00` | Crane Room toggles |
| `0x0A8&40` | bitfield | story | admitted | `00`, `40` | `0x11B` obj28 fn1, with `SetStoryline 49` |
| `0x1D0&01`, `0x1D0&02` | bitfield | story | admitted | `00`, the mask | `0x075` obj14 fn3, obj1 fn3 |
| **S3:** chests 121–131 (`0x010&FE`, `0x011&0F`), 147–148 (`0x013&18`) | bitfield | pickup | admitted | `00`, the mask | The chest rule, proven on both ROMs for all 249 shared chest records ([stage 1 evidence](../../data/story_stage1_admission_evidence.json)). These are the Factory maps `0x0E5`–`0x0EB` and the Data Core `0x103`. Set natively on both platforms: 121–123. DS only: 125, 128–131, 147, 148. Never set: 124, 126, 127. Leg I is the gameplay acceptance. Pickups are global, so stage 1a and every window carry them too, as with S1 |
| Other 2300 A.D. chests (120 Lab 32, 132–134 Sewer Access, 139–146 Geno Dome) | — | pickup | nominated (unchanged) | — | Not on the Factory route |

The counter values `0x3C` and `0x4C` are already admitted. Route evidence: the
three same-lineage native pairs (section 1).

### Writes on an arrive return (both directions)

| Owner | Writes |
|---|---|
| Event delta | `0x000` `3C → 4C`, `0x058` `00 → 05`, `0x05C` `00 → 20`, `0x0A8` `00 → 40`, `0x150` `0D/0E → 0C`, `0x1D0` `00 → 03`, any admitted pickup or history bits, the Factory chests of S3 a native save holds (121–123, 125, 128–131, 147, 148; this hop only, see the implementation note below), and the Arris Dome console and rat-password bits `0x0A4&61`/`0x0EC&61` when the leg changed them on a 2300 A.D. revisit before the Factory (2300 A.D. band masks; not pinned after the Factory). Never `0x1CF` or `0x1E0` |
| Crossing (location) | The source's three tuples; `0x1CF = 80` (location-owned on this shape, only for `00 → 80`) |
| Crossing (party) | The source's roster (a recorded End of Time layout). Joined stays `F8`. Exactly one membership loss is stripped |
| Crossing (DS output) | Copies `(432,192)` (the save point's recorded world entry); `0x204A/0x2050/0x2129 = 2/0/80`; `0x2138 = template \| 01` |
| Fallback F1 (DS output, only if S0-0 fails) | Locals `0x28..0x227`: all 0 except `0x012 = 24`, `0x014 = 22`, `0x016` = the source's primary facing, `0x022/0x024/0x026` = roster positions 0–2. The rule holds on every native `0x4C`/`0x4D` DS save |
| Fallback F2 (with F1, if S0-0 shows the song) | DS `0x2082 = 00`, `0xD58 = 3E`; on SNES output, `0x5AE = 3E` if S0-1 shows the song |
| Template-owned | DS locals (unless F1), `0x2082`/`0xD58`/SNES `0x5AE` (unless F2), minimap, `0x209D`, `0x20B6`, bestiary, battle cursor, `0x14C`, `0xD5A`/`0x20AE` (unchanged), `0x20AC`/`0xD6F` |

### Guards

All 2b, 2e and 3a guards carry over in `WINDOW_3B`. New or changed:

| # | Mode | Check | Rejection reason |
|---|---|---|---|
| D3′ | delta | Masks per band (above). On arrive, the roster is judged by J9, not D3′. The joined mask still is | `not supported in the 3b window: story events …` |
| W3′ | both | DS block per counter (`0x2138` 06/07) | `template DS-only script block differs from the 3b window value at 0x2138` |
| W11′, W13′ | both | The per-band pins above | `story bits and counter disagree: …` / `magic access and story counter disagree: …`; `0x058&05` at `0x3C` names FACTORY_BAN |
| AK | delta | Arrive with ancestor ≠ `0x3C` | `not supported in the 3b window: Robo's join and the End of Time in one conversion. Convert a 2300 A.D. world save made after the join (counter 0x3C) first, or use a default profile` |
| AK | delta | Arrive with source ≠ `0x4C` | `…: reaching the End of Time and Spekkio's grant in one conversion. Convert a save made at the End of Time save point before the grant (counter 0x4C) first, or use a default profile` |
| AK | delta | World ancestor below `0x48` with a world source from `0x48` on | `…: crossing the End of Time on the world map in one conversion. Convert a save made at the End of Time save point first, or use a default profile` |
| AK | delta | Source on the End of Time map at `0x48`–`0x4B` | `…: a save at the End of Time before Spekkio's first talk (counter 0x48 to 0x4B). Talk to Spekkio, save at the save point, then convert, or use a default profile` |
| AK | delta | Source on a Factory map (`0x0E4..0x0EB`) | `…: a save inside the Factory (the B1 save point). Convert a save made at the End of Time save point, or use a default profile` |
| L1′ | delta | Location kept only when source **and** template stand on the save point; otherwise the source's | as 2e |
| J5, J7′ | delta | On arrive: the template's party (roster, joined) equals the ancestor's; a party preserve feature other than the membership reason rejects | `template party differs from the ancestor` / `party plan preserved the target: …` |
| J9 | delta | On arrive: the source roster and the planned output roster are a recorded End of Time layout, and joined is `F8`. Admitted layouts: Crono, Marle and Lucca active in any order with reserve `82 81 03 80 80 80`, plus each Robo-active layout that S0-3 records natively on both platforms | `roster is not a recorded End of Time layout for <platform>: …` |
| X | delta | Strip exactly one `MEMBERSHIP_REASON` loss whose values are the source's and template's active names | (unstripped, the player guard rejects) |
| R1′ | delta | Each newly active member has a full guarded character write set (assertion, as the 2b join) | — |
| L2′ | delta | The template slot with the plan's story and crossing writes passes the End of Time save-point test and holds the source's tuples and roster. On DS output it also holds copies `(432,192)` and `0x2138 = 07`. A DS source must itself hold copies `(432,192)` | `planned output fails the save-point test: …` / `planned output DS world copies are not the End of Time's recorded entry (432, 192)` / `source DS world copies are not the End of Time's recorded entry (432, 192): the party left Proto Dome for the world map after 0x45 (a gate round trip before 0x4C)` |
| Bans | delta | `0x058&20` (nominated) and `0x058&40` (unlisted) | `…: the Factory Crane Room console or a crane code (0x058&60). Use a default profile, which keeps the target's story` |

**Why the strip is exact.** Check X compares the loss with the source's and
template's active names. After J9 that comparison adds nothing on its own: J9
fixes the source's members, so "set(source) = set(template) − Robo + the
stay-behind member" holds whenever the template is a recorded join layout. The
exactness comes from three guards that run first:

- J5: the template's roster and joined mask are the ancestor's;
- D2: the template is the recorded origin;
- J3 and J9: the template is a recorded join layout, and the source a recorded
  End of Time layout.

Check X then only ensures that the stripped loss is the party planner's
membership loss for exactly these two rosters. Test Y20/Y20b covers a template
whose Proto Dome choice differs from the ancestor's: it rejects before any
strip (D2, D7 on `0x150`, the `0x0C` pin on the output, and J3 or J5).

**Two-way rules in 3b:**

- Factory bits ⇔ counter band (W11′: clear at `≤ 3C`, set at `≥ 4C`).
- `0x0A8&40` ⇔ counter `≥ 0x49` ⇔ DS `0x2138&01` (W11′ and W3′; `0x48` is not
  a pair).
- `0x150&03 ∈ {01, 02}` ⇔ counter `0x3C` (J2 at `≤ 3C`, pin `0x0C` at `≥ 4C`).
- Joined `F8` ⇔ counter `≥ 0x3C` (J1, J9).
- Roster layout per band (J3, J9).
- Kind ⇔ field bytes on every record (G3′, the world-save test) and on the
  output (L2, L2′).
- Magic ⇔ counter (W13′).

**The copies assumption.** `(432,192)` is the native value when the party goes
from the R-Series drop through Proto Dome and the gate without stepping onto
the world map again. Between `0x45` and the gate a player can walk out of the
Proto Dome Portal and back in. The copies then hold that exit tile. From `0x48`
to `0x4C` every pillar is shut, so no other round trip exists.

- **DS source.** L2′ rejects the walk-out route.
- **SNES source.** The route cannot be detected, so the constant is written.
  The copies' consumer is untraced. The played 2e X2 End of Time save booted
  with non-native copies (904,384).

### Code plan

**Order.** S0-0 runs, and is decided, before any of this code is written
(section 7).

| File | Change |
|---|---|
| `story_state.py` | `SavePoint.world_entry` (End of Time: (54,24)). Reorder the `END_OF_TIME` 0x2129 values to `(0x80, 0x00)` so the first allowed value is the native write value. With F1: `SavePoint.native_locals(facing, active)` |
| `planners/story_crossing.py` | `WINDOW_3B` replaces `WINDOW_2B`/`WINDOW_2E`; `Window.stage` adds `"3b"`. `story_masks` keyed by band, with `masks_for(ancestor, source)`. `ds_bytes` keyed by counter. Per-band pins and magic pins. J1–J3 and `is_join_hop` keyed on counters. `arrives_at_save_point`/`_arrive`. `location_owned_events` covers `00 → 80` on arrive. `scope_failure` takes the band masks and leaves the arrive roster to J9. `return_failures`: L1′ by both kinds and the five AK bans. `join_failures`: J5, J7′, J9 on arrive. `accepted_exchange`, `without_exchange_loss`, `exchange_plan` (roster write, R1′). `crossing_plan`: arrive writes (and F1/F2 if decided). `arrive_failures` (L2′, with the DS-source copies check). Ban texts; `_NOMINATED_BANS[(0x058, 0x20)]`, `_CHANGE_BANS[(0x058, 0x40)]`; `stage_warning` for `"3b"` |
| `planners/story_history.py` | `_return_plan` strips the exchange loss before the player guard, then calls `exchange_plan` and L2′ after `crossing_plan` (beside the join path) |
| `story_report.py`, `schemas/conversion-report.schema.json` | `StoryStage` adds `"3b"` (keep `"2b"`/`"2e"` for stored reports); `report_stage` falls back to `"3b"` |
| `src/saveconv/data/story_admission_table.json`, `story_admission.py` | Version 10 (entries above, S3 included) |
| `core/policies/capability_profiles.py`, `docs/implementation/operator-guide.md`, `docs/overview/mapping-matrix.md`, `AGENTS.md`, `data/release_scenarios.json` | Name the 3b window, the arrive hop, S3 and the bans |

### Tests

1. **Arrive writes, both platforms.** Exactly the events, tuples, latch and
   roster, and on DS the copies, modes and `0x2138`. A whole-slot diff against
   the template shows nothing else (QA, QB). With Factory chests, the chest
   bits as well (PC).
2. **Masks per band.** A `4E → 51` hop with an Arris toggle still rejects (Y19),
   and so does every played 2e/2d/2c/3a control (section 4).
3. **Exchange strip.** Exactly one loss. The five 2b strip negatives are
   reworded for the exchange: an unconfirmed target, unknown positions, a
   `party.py` preserve, mismatched values, a gold loss. A template whose Proto
   Dome choice differs from the ancestor's rejects (Y20, Y20b).
4. **L2′.** The latch write removed; the copies write removed; a DS source
   with walk-out copies (Y21).
5. **Each control below**, with its full reason set.
6. **Merge effects.** The prototype's unit-test run (section 4) finds 11
   parametrized tests in 7 functions that change for structural reasons. Each
   gets a revised expectation:
   - cross-window tests that now reject inside one window;
   - `tech_owns_magic` for 2b hops;
   - the End of Time pin census (2b bits sit at post-join values there);
   - report-stage labels;
   - the L2 latch test.

   The 2c/2d/2e/3a synthetic fixtures also need the Factory and Proto Dome bits
   set, which every real slot in that band holds. Labels change from `2b`/`2e`
   to `3b`.
7. **Local data** (skipped when absent): the 56 transport cases unchanged; QA,
   QB, PC, KA, KB, CA and CB pass; the played-control replay matches section 4.

## 4. Prototype

`proto/proto3b.py` patches the merged window into today's converter, together
with:

- the per-band masks;
- table v10 with S3;
- the arrive shape and its writes, with the F1/F2 fallback behind a switch;
- J9, the exchange strip, L2′ and the AK bans.

Inputs and reason texts are in the evidence data (`prototype`).

**Today** (unpatched), QA and QB reject with exactly:

- the player guard (the membership loss);
- W2 `crosses story-crossing windows: ancestor 2b, source 2e`;
- D5 on `0x058&25`, `0x05C&20` (nominated), `0x0A8`, `0x1D0` (no entry) and
  `0x1CF` (scene).

| Run | Inputs | Result |
|---|---|---|
| Regression | 56 cases of `data/story_crossing*_transport_cases.json` | 56/56 byte-identical, with and without the patch |
| QA (DS → SNES) | Played D-4C onto the A6 origin (`0x3C` (114,51), Lucca stayed), A6 sidecar | Passes, stage `3b`. Writes the six events, the tuples, `0x1CF` `00 → 80` and the roster `00 01 02 82 81 03`. Against native B7p2: the residue named under S0-1 and lineage player state |
| QB (SNES → DS) | Played B7p2 onto the B6b origin (`0x3C` (81,31), Marle stayed), B6b sidecar | Passes. Adds the copies (432,192), `0x204A` 5 → 2, `0x2050` 0, `0x2129` 00 → 80 and `0x2138` 06 → 07. Against the template: exactly those plus player state. Against native D-4C: locals, `0x2082`, `0xD58`, minimap, music history, bestiary, cursor, lineage |
| QB-F1F2 | QB with the fallback | Against D-4C, the locals, `0x2082` and `0xD58` become equal. Left over: minimap, music history, bestiary, cursor, lineage |
| PC | B7p2 with chests 121–123 (synthetic), as QB | Passes; also writes `0x010` `00 → 0E` (S3) |
| KA, KB | Each output back onto its source with its new sidecar | Empty story delta |
| CA, CB | The 3a grant (synthetic unit) on each output, back onto the leg origin | Pass: `0x000` 4C → 4D, `0x0E1` 00 → 02, the tech unit |
| L2′-neg | QA/QB without the latch write; QB without the copies | `planned output fails the save-point test: event 0x1CF is 0x00, not 0x80`; `planned output DS world copies are not the End of Time's recorded entry (432, 192)` |
| Union hole | Y19 with the plain union of masks | **Passes** (would carry an Arris toggle on a 2e hop). With per-band masks: rejects, as today |
| Played-control replay | All 81 replayable recorded gate controls (2a 13, 2b 11, 2c 14, 2d 16, 2e 10, 3a 17; inputs reconstructed in `proto/played_controls.json` and checked against the recorded errors), run with today's converter and with the patch | **81/81 identical full reason sets** (window labels normalized). The first run found two differences, both fixed in the prototype: 2a N3 gained magic pins at the non-pair counter `0x35`, so magic is now pinned off at every counter below `0x4D`; 2c N3b's key text gained "plus one Bike Key", so the Bike Key gain is now allowed only on hops that end at or below `0x3C`. The 2b N1–N8 played files also match the 2b gate's recorded reasons |

### Controls (full reason sets)

Each control exits with status 2 and writes no output.

| # | Inputs | Reasons |
|---|---|---|
| Y1 | Played: 2b N5 source (Factory entered, world `0x3C`), A6 sidecar | FACTORY_BAN; D3′ `story events 0x058` (today's 2b N5 set) |
| Y2 | Played: A9b (Factory B1 save point) | World-save test (7 problems); W2 `0x3C on map 0x0E5`; D3′ `0x058, 0x1CF` (2300 A.D. band masks); D5 scene `0x1CF`; L1; FACTORY_BAN (planned output); the Factory save ban |
| Y3 | Played: A9d (DS End of Time `0x49`, A9 route) | Player guard; world-save test (6 problems); W2 `0x49 on map 0x1D0`; D3′ roster, `0x058`, `0x1CF`; D5 `0x000` value `0x49` unobserved and `0x058` bits `0x40` no entry; the detour ban; scene `0x1CF`; L1; the early End of Time ban. Its Factory chests no longer reject (S3) |
| Y4 | Played: legA-4D (`0x4D`, grant played) | Player guard; W5a; W5′ (tech plan keeps the template's magic); W13 on the output; the grant ban; G2 |
| Y5 | Synthetic: D-4C with Robo active (`00 01 03 82 81 02`) | J9 on the source and the planned output (until S0-3 records it) |
| Y6 | Played: D-4C onto S37 with the 2b A1 sidecar (ancestor `0x37`) | D3′ joined mask; the join-and-End-of-Time ban; J9 joined on the output |
| Y7 | Played: N11-src (Medina world `0x4E`) | Player guard; W5a; D3′ roster; W5′; W13 on the output; the world crossing ban; G2 |
| Y8 | Synthetic: B7p2 without `0x0A8&40` | W11′ on the source and the output |
| Y9 | Unit test; prototype L2′-neg | L2′ |
| Y10 | Synthetic: B7p2 with chest 132 (Sewer Access, not Factory) | D3′ `0x011`; nominated `0x011&10` |
| Y11 | Synthetic: D-4C with `0x058&40` / `0x058&20` | D3′ `0x058`; (`0x058` bits `0x40` no entry;) the detour ban |
| Y12 | QA with the stage 1a profile | Player guard; world-save test; D3 `outside stage 1a: counter, roster, primary map, story events 0x000, 0x058, 0x05C, 0x0A8, 0x150, 0x1CF, 0x1D0`; scene `0x1CF` |
| Y13 | Synthetic fork of the B6b origin | D2 fork |
| Y14 | B7p2 as template with the A6 sidecar | D2 fork; D7 `0x000&70, 0x058&05, 0x05C&20, 0x0A8&40, 0x150&02, 0x1D0&03`; template location differs |
| Y15 | B6b origin with `0x2138 = 07` | W3′; D2 fork |
| Y16 | Synthetic: D-4C with the Power Tab | D3′ `0x14A`; no entry; Power Tab ban |
| Y17 | Synthetic: B7p2 with `0x150&03 = 01` | W11′ on the source and the output |
| Y18 | Synthetic: D-4C with `0x058&08` | W11′ ×2; D3′ `0x058`; scene `0x058&18` |
| Y19 | Synthetic: the 2e Leg E chain source E5-src (`0x51`) with `0x0A4` `41 → 61`, onto E-src with the E2 sidecar | D3′ `story events 0x0A4` (as today) |
| Y20 | D-4C onto the A6 origin with `0x150 = 0D` (Proto Dome choice differs from the ancestor) | Player guard; J3 on the template; D2 fork; D7 `0x150&02`; W11′ on the output (`0x150&0F` is `0x0D`) |
| Y20b | As Y20, with the template roster also set to the Marle-stays layout | Player guard; D2 fork; D7 `0x150&02`; W11′ on the output; J5 |
| Y21 | Synthetic: D-4C with walk-out copies (912,408) | L2′ (DS source copies) |

## 5. Gameplay gate (3b)

**General rules.** These are the 2e rules:

- declarations before play;
- an immediate save and a fresh reload after each conversion;
- `--sidecar-in`, and returns onto the recorded origin;
- Wait mode;
- one emulator at a time.

### Step 0

| Run | Platform | Play | Expected |
|---|---|---|---|
| **S0-0 (first, before any merge code)** | DS | Boot the prototype output QB, and the F1 and F1+F2 variants, against a native D-4C baseline boot. Capture locals, location, `0x2082`, `0xD58` and the live song at boot. Then: stand on the sparkle, where A opens Save, and back out; talk to Gaspar; enter Spekkio's room and hear the pre-grant talk; check the pillars stay shut. Make a save-point save and reload it | The reload stands on (24,22). The locals read the save-point coordinates and party IDs after the first frames. **The re-save is diffed against QB itself**: the bytes the game rewrote show what the template-owned residue became. **Decision:** if plain QB passes, no fallback. If only F1 or F1+F2 passes, that variant becomes the arrive write set, and the code plan adds it. If none passes, stop: the arrive rule is wrong on DS |
| S0-1 | SNES | Boot QA (and QA with F2's `0x5AE = 3E` if S0-0 needed F2) | QA keeps these template bytes against native B7p2. **Song:** `0x5AE` (`2D`, native `3E`). **Bookkeeping:** `0x59C` (save count), `0x5AD` (RNG). **Battle cursor memory:** `0x819`, `0x825`, `0x832`, `0x833`. **Excluded scene byte:** `0x1EE`. **Lineage player state.** The same checks as S0-0; the re-save is diffed against QA |
| **S0-3 (required)** | both | From B7p2 / D-4C's lineages, replayed to Gaspar's Party screen: choose Crono, Marle, Robo; reach `0x4C`; save on the save point. Repeat with Crono, Lucca, Robo | Native Robo-active `0x4C` rosters on both platforms. J9 admits a layout only if both platforms recorded the same bytes |
| S0-2 (optional) | both | From a `0x3C` world save: the Factory, R-Series, a world save at `0x42` after the input lock ends, Proto Dome, a world save at `0x45` | Native `0x42`/`0x45` rosters and pins for a later extension |

### Leg G: DS played the Factory; the arrive return lands on SNES

1. **Convert** D-4C → SNES onto the A6 origin with the A6 sidecar (QA).
   Declared writes as in section 3; slots 2 and 3 unchanged.
2. **SNES checks.**
   - The load screen.
   - The reload stands on the save point, and the save point works.
   - Gaspar's post-arrival talk (no arrival scene, no Party screen).
   - Spekkio's grant ceremony runs.
   - The pillars open only after the grant.
   - A battle with Lucca, who stayed behind on the template and is now active.
   - The immediate re-save diffs against QA (expected: the S0-1 residue only).
3. **K.** The immediate save back onto D-4C with the QA sidecar: an empty delta.
4. **Chain.** SNES plays the grant and saves at the save point. Convert SNES →
   DS onto D-4C with the QA sidecar (the 3a hop on a 3b lineage). DS checks as
   in 3a Leg B.

### Leg H: SNES played the Factory; the arrive return lands on DS (the risk leg)

1. **Convert** B7p2 → DS onto the B6b origin with the B6b sidecar (QB, with the
   variant S0-0 chose). Declared as in section 3. Template-owned and declared in
   the reload manifest: the world locals (unless F1), `0x2082` and `0xD58`
   (unless F2), and the minimap.
2. **DS checks.** Those of S0-0, plus:
   - a battle with Marle, who stayed behind on the template;
   - the Extras Dojo list;
   - after one field map change, a re-save: which template-owned bytes turned
     native.
3. **K** and **chain** mirror Leg G (DS plays the grant; convert DS → SNES onto
   B7p2 with the QB sidecar).

### Leg I: the Factory with chests (required, S3)

1. From a fresh `0x3C` world output on each platform, play the Factory and open
   every reachable Factory chest (121–131, 147, 148, as the route allows).
   Avoid the Crane Room console and crane codes.
2. Reach the End of Time and save at `0x4C`.
3. Convert back onto the origin. The declared writes add the opened chest
   bits.
4. On the receiving platform, revisit at least chests 121–123 (B1 and the
   Security Center) after a pillar trip at `0x4D`. Expected: "It's empty!" or
   no message, and no item. Chests not reachable again are checked offline
   only.

### Controls

Y1–Y21 as in section 4. Y1, Y2, Y3, Y4, Y6, Y7 and Y14 are already played
files. During the legs, also play:

- an End of Time save at `0x49` on SNES (expected to be refused; if it saves,
  record it as Y3's SNES twin);
- a Factory B1 save on the receiving platform (Y2 again);
- on DS, a walk-out from the Proto Dome Portal at `0x45` and back before the
  gate, then an End of Time save at `0x4C` (Y21 played).

## 6. Risks

1. **The assumption most likely to be wrong:** that a DS End of Time
   save-point boot tolerates a 2300 A.D. world template's field residue:
   - world locals;
   - `0x2082 = 05`;
   - `0xD58`;
   - copies written as a constant.

   **Support:**
   - Static: `0x11B` object 0 recomputes the coordinate, facing and party-ID
     locals each frame.
   - Field boots cleared stray residue in every declared case (the 2b A9e and
     2e X2 End of Time boots).
   - The DS song selector reads `0xD58` only when `0x1ED` is set (0 at every
     save).

   **Against:** the 2e evidence (world boots restore locals verbatim) is the
   opposite case and supports nothing here. No field boot with world residue
   has run. S0-0 decides, and F1/F2 are the fallback.
2. **The copies constant** assumes no walk-out between `0x45` and the gate.
   L2′ catches it for DS sources only.
3. **The End of Time layouts** rest on four agent saves. A Robo-active layout
   is admitted only after S0-3 records it natively on both platforms.
4. **The merge relabels gated windows again** (`2b`/`2e` → `3b`) and thins the
   magic guards on 2b hops (`tech_owns_magic`). The per-band masks, key gain
   and magic pins keep all 81 replayed controls' reason sets (section 4).
5. **S3 admits chests** that no SNES save has set (125, 128–131, 147, 148), and
   three that no save has set (124, 126, 127). The basis is the chest rule
   proven on both ROMs, and Leg I is the acceptance.
6. **The `0x42` roster change is static only.** It does not affect 3b, which
   carries the source's saved `0x4C` roster.
7. **The prototype is not the code.** Its strip and J9 are simplified, and the
   arrive writes bypass `crossing_plan`.

## 7. What blocks 3b, in order

1. **S0-0** (the DS boot of QB, F1 and F1+F2 against D-4C), before any merge
   code. Its result fixes the arrive write set.
2. **The code and tests of section 3**, with the decided variant, after review.
3. **S0-1, then S0-3** (Robo-active natives).
4. **Legs G, H and I** with their K and chain hops, and the controls.

## Limits

- **Native pairs.** Three same-lineage world → End of Time pairs (two SNES,
  one DS). The DS pair spans two gate blocks (2b A9 into 3a R1).
- **Prototype inputs.** QA and QB are played on both ends. Their receiving-side
  comparisons use other lineages, because no lineage holds an End of Time save
  on both platforms. PC, Y5, Y8, Y10–Y11, Y13, Y15–Y21 are synthetic.
- **Static traces.** These come from the 2d listings; nothing new was decoded.
  The `0x42` roster change, the `0x45` walk-out and the per-frame locals
  refresh are static or inferred.
- **The SNES `0x49` refusal** is a single observation.
- **Map labels** come from the mcred location list and are navigation labels.


## S0-0 result (October 3)

S0-0 passed ([findings](../../data/story_stage3b_s0.json)). The plain prototype
output QB booted on DS on the End of Time save point (24,22) and matched native
D-4C in every check: the hub screen and minimap, the save point, Gaspar's and
Spekkio's pre-grant talk (counter stays `0x4C`), the party (Crono, Marle and Lucca
active, Robo in reserve) and a clean save-point save, freeze and reload. The
game had already rewritten the 2300 A.D. world-residue locals to native values in
the boot capture, before any input, and the re-save also rewrote `0xD58`. Supplying
native locals (variant 2) or also `0x2082`/`0xD58` (variant 3) changed nothing,
so neither fallback F1 nor F2 is needed. `0x2082 = 05` survives a save-point
re-save (native 00) with no visible effect; the first world-map entry, which
rewrote this byte in the 2e step 0, belongs to Leg H. Variants 2 and 3 were
synthetic diagnostic files, not converter outputs.

## Implementation note (October 3, after review)

- **S3 is scoped to the arrive hop.** Admitting the Factory chests in the table would have
  made them global pickups, so stage 1a, the 2300 A.D. band (a Factory chest before the
  Factory bits is no native state), the End of Time save point and the 2e hop would have
  carried them. The table keeps every Factory chest nominated; the 3b window admits 121–123,
  125, 128–131, 147 and 148 on the arrive hop only, set-only. 124, 126 and 127, set by no
  save, stay refused until a native or gate save shows them set.
- **Arris Dome bits on the arrive hop.** The union masks also carry `0x0A4&61` and
  `0x0EC&61`. They stay: the 2300 A.D. map is open between Robo's join and the Factory, the
  2b gate played these admitted bits on 2300 A.D. hops, and from `0x4C` on `0x0A4&20` varies
  by route (41 on 249 local slots, 61 on 7), so no pin applies. They are listed in the write
  table above.
