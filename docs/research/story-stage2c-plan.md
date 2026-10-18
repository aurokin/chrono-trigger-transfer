# Story transport stage 2c: Heckran to Zombor, across the era change

[Research index](README.md) · [Evidence data](../../data/story_stage2c_admission_evidence.json) · [Stage 2a plan](story-stage2-plan.md) · [Denadoro census](../archive/story-census-denadoro.md) · [Stage 2 prerequisites](../archive/story-stage2-prereqs.md) · [Design](story-transport-design.md#stages)

Retired on October 17, 2026 (M7): the story-crossing profiles of stage 2c were
replaced by the campaign profiles, which convert every available recorded input.

Status: research and plan, October 1, 2026, revised after the plan review.
Offline only. No emulator was run, no tracked source changed and no write
ownership changed. It follows the [stage 2a plan](story-stage2-plan.md) in
structure, evidence standard and guard style.

- **Script traces** use the ct021 decoders under
  `local-data/runtime-probe/ct021-household-static-20260930/`.
- **Whole-slot simulations** run the current converter (`source_inventory`
  profiles) on the native saves, then apply the proposed crossing writes.
- **DS engine traces** (the world struct, `0x2082` and the song choice) were
  made by a delegated static trace of the DS ROM. They were not run.
- **Scratch tools and the evidence builder** are in
  `local-data/runtime-probe/story-stage2c-plan-20261001/` (ignored).

## Answers first

- **Window.** World saves at three counters, each pinned to one world map:
  - `0x51`, Heckran defeated, on the 1000 A.D. map `0x1F0`;
  - `0x57`, the Zenan Bridge before the boss, on the 600 A.D. map `0x1F1`;
  - `0x5A`, Zombor defeated, on `0x1F1`.

  `0x54`, the 600 A.D. arrival, is set inside the window but no native save
  holds it, so it stays out, as `0x35`/`0x36` did in 2a.
- **What 2c admits.** Only these masks, all bitfields except the counter:
  - the counter `0x000`, which gains the values `51`, `57` and `5A`;
  - `0x0A6&01`, the Truce Canyon pillar;
  - `0x0A9&1E`, the Jerky chain;
  - `0x19A&01`, the Gold Helm reward;
  - `0x19A&06`, the bridge battles.

  The non-event writes are the 2a ones: the three location tuples and the DS
  world copies. 2c writes no key, roster or joined mask.
- **Story masks are scoped per window.** A window may change only its own story
  masks:
  - 2a: the counter, `0x0A4`, `0x0EC`;
  - 2c: the counter, `0x0A6`, `0x0A9`, `0x19A`.

  Pickup and history entries stay global, as in 1a.
- **Producers.** Every site of the admitted masks, every `SetStoryline` from
  `0x4E` to `0x5D` and every counter reader that separates `51`, `57` and `5A`
  is identical on both ROMs. The only DS-only reader in range,
  `GetStoryline` in the End of Time script, is a decoder artifact: both ROMs
  hold the same bytes there.
- **Guards.** The 2a guards become per-window. W2 resolves every save of a hop
  to one window by its (counter, map) pair, so a hop that crosses between 2a
  and 2c, or leaves both windows, rejects. A new rule, W11, pins the story bits
  to each 2c counter on every save and on the planned output. Another new rule,
  L1, requires the planned output's counter and map to form a window pair; it
  has its own unit test.
- **The era change.** On a 1000 A.D. → 600 A.D. return, the only owned DS bytes
  outside the event buffer are the world copies, the primary tile times 8 on
  both eras. These bytes stay with the template:
  - **Discovery history.** The minimap and the area registry only gain bits.
  - **Transient scene state.** The DS locals differ between any two native
    600 A.D. saves.
  - **Battle settings.** SNES `0x589` / DS `0xD42` hold the battle-start
    settings.
  - **The current song.** SNES `0x5AE`, DS `0xD58` and DS `0x2082`. The world
    song selector overwrites the stale world song before the first compare
    (inferred; [section 1](#era-change-and-location)).

  Every era-change hop runs first in its leg. The gate checks it on screen,
  stopping on any failure, and diffs those bytes against native 600 A.D.
  values after a native re-save.
- **`51 → 5A` in one conversion** has its own gated hop (Leg C).
- **Event `0x1EC`: exclude it, like `0x1EE`, in a separate change S0 that lands
  before 2c.** It is never written, never compared and never a reason to
  reject.
  - **Readers.** No script writes it. Every reader on both ROMs reads it after
    a battle that has just rewritten it. The readers are ten sites in eight
    shared scripts, one DS-only script, and three SNES engine paths. The engine
    paths are confirmed statically; the readers in `0xCC` and `0xD5` are
    inferred.
  - **Why separate.** S0 changes stage-1a verdicts.
  - **Gate.** S0 has its own required control P1. A RAM watch during one lost
    DS battle confirms the DS writer.
- **Users see the route bans.** These states are reachable but rejected in the
  2c window:
  - a skipped Gold Helm;
  - an inn rest;
  - Guardia Kitchen chest 31.

  The stage warning and the operator guide name them. A "nominated only"
  rejection reads "not supported in this window", with the fallback.
- **Code.** Extend `story_crossing` to a window list inside the same
  `story_crossing_experimental` profiles. Admission table version 4.
- **The native pairs cannot anchor the gate.** The Heckran pair differs in
  route story bits and Factory chests, and the two saves stand on different
  tiles. The gate therefore starts with reachability checks and an alignment
  replay on SNES only. The replay starts from `s13` (Heckran Cave, `0x4E`) if
  the party can walk out to the Medina portal, otherwise from `s12` (End of
  Time).
- **What blocks 2c:**
  - the 2a gameplay gate, which is in progress;
  - change S0 and its gate;
  - the code in [section 2](#2-implementation-plan);
  - step 0 of the gate.

## 1. Evidence

Hashes, sites, readers, simulations and per-save values are in the
[evidence data](../../data/story_stage2c_admission_evidence.json).

### Boundaries

All saves are slot 1 under
`local-data/runtime-probe/campaign-denadoro-20260930/`. Every one is a world
save that passes the world-save test.

| Boundary | Counter | SNES | DS |
|---|---|---|---|
| Heckran defeated | `51` | `s15` (0x1F0, 44,50,2) | `d19` (0x1F0, 46,53,2) |
| Zenan Bridge, pre-boss | `57` | `s16` (0x1F1, 31,57,2) | `d20` (0x1F1, 33,57,0) |
| Zombor defeated | `5A` | `s17` (0x1F1, 52,74,3) | `d21` (0x1F1, 31,65,1) |

These are constant on every window save of both platforms:

- the roster, the joined mask `F8` and the keys (Bike Key, Gate Key, Pendant);
- magic access `0x1E0 = 47`;
- the DS-only block (`0x2138 = 07`, `0x2166 = 07`, and the rest 0), with
  `0x43A`/`0x43B` at 0;
- the DS join bytes and SNES `0x803..0x815`;
- the DS world mode bytes `0x204A = 5` and `0x2050 = 0`, on both eras.

Native steps, net of `0x1EE`:

| Step | Both platforms | SNES only | DS only |
|---|---|---|---|
| `51 → 57` | `0x000` 51→57, `0x0A6` 00→01, `0x0A9` 00→1E, `0x19A` 40→41 | Inn tuple `0x166..0x16C` (rested at an inn) | `0x004&80`, chest 31 (Guardia Kitchen) |
| `57 → 5A` | `0x000` 57→5A, `0x19A` 41→47 | none | none |

### Producers, limited to admitted masks

Every site of each mask was compared on both ROMs by kind, bits, script and
object function.

| Mask | Sites (SNES / DS) | Writers | Readers |
|---|---|---|---|
| `0x0A6&01` | 5 / 5, identical | Telepod Exhibit `0x1C` obj25 fn1 (map `0x008`); Truce Canyon Portal `0x14E` obj1 fn7 (`0x071`) | End of Time `0x11B` ×3 (the Truce Canyon pillar) |
| `0x0A9&1E` | 43 / 43, identical | `0xF0` obj15 fn0 (`&10`) and obj16 fn0 (`&02`), throne room `0x078`; `0xF3` obj10 fn1 (`&08`), kitchen `0x07B`; `0x1D1`/`0x1D2` obj13 fn1 (`&04`), Zenan Bridge | Castle and bridge scripts only |
| `0x19A&07` | 32 / 32, identical | `0x1D1`/`0x1D2` obj13 fn1 (`&01`) and obj1 fn0 (`&04`, `&02`) | Bridge scripts only |
| `SetStoryline 0x4E..0x5D` | identical | `0x51` in `0x1AC` (Heckran); `0x54` in `0x14E` obj0 fn0 (portal arrival); `0x57` in `0x1D1`/`0x1D2` obj21 fn3; `0x5A` in obj1 fn0; `0x5D` in `0x22` (Denadoro Entrance) | |

**Undecoded spans.** The involved SNES scripts have undecoded spans in
`0x1C`, `0x11B` and `0x14E`; on the DS, only `0x126` has one. A raw scan of
these spans found:

- no set, clear or test of an admitted mask;
- `5a 5a` in `0x1C` and `0x59`: operand bytes. The DS decodes the same
  functions as `SetEventBit 0x05A&01` and as `DrawGeometry` operands;
- `5a 54` in `0x14E`: the real portal `SetStoryline`, which the DS decodes too.

**The static structure behind the two-way rules:**

- **The Jerky chain.**
  - The captain's first talk sets `0x0A9&04`. The cook sets `&08` only after
    `&04`, at counter `0x54` or more.
  - The throne-room trigger (leader at x = 42) grants the Jerky (SNES `0xDB`,
    DS `0x500C`) and sets `&10` only after `&08`.
  - The captain's give branch needs `&10` and a counter below `0x57`. On
    Yes, it removes the Jerky and sets the counter to `0x57`.
- **`0x0A9&02` is mandatory.** It is the throne-room scene, and is settled
  statically except for one inferred step.
  - **What the code does.** Throne-room object 16 has a function-0 loop,
    which runs every frame after its startup `Return`. At counter `0x54` or
    more, with `&02` clear, the loop plays textbox `0x93` and sets `&02`. No
    startup branch removes the object.
  - **Why that makes `&02` mandatory.** The Jerky trigger is object 15 in the
    same map, so any `&10` follows a throne-room visit at `0x54` or more. That
    visit sets `&02`. The inferred step is that the loop runs on map entry,
    before the leader can reach x = 42.
- **The Gold Helm.** `0x19A&01` is offered only while `0x57 ≤ counter < 0x5A`,
  and it is optional. A public-corpus slot at `0xD6` holds `&06` without `&01`.
- **The bridge.** obj1 fn0 sets the counter to `0x5A` *before* the fights.
  It then sets `&04` and `&02` as the bridge sections are won, and then starts
  Zombor. A `0x5A` save with `&06` incomplete would be mid-sequence.
- **The Jerky is never held at a window save.** Natively it is held only by a
  late corpus slot (`0xD6`), from a later source.
- **Before 2c.** No native or corpus save holds the new masks below counter
  `0x51`, so they never change inside 2a.

### Story counter readers

These are the readers whose outcome differs among `51`, `57` and `5A`, plus
every `GetStoryline`. The operators come from the SNES `IfEventMem` table at
`C06467`.

| Readers | Maps | Both ROMs |
|---|---|---|
| `IfStorylineLt 0x54` ×62 in `0xF0`–`0xF4` | Guardia Castle 600 A.D. `0x078`–`0x07C` | identical |
| `IfStorylineLt 0x54` ×4 in `0x150` | `0x073` | identical |
| `IfEventMem 0x000 <= 0x51` ×8 in `0x74` | Guardia Forest 600 A.D. `0x077` | identical |
| `IfStorylineLt 0x54/0x57/0x5A` ×1/×5/×9 in `0x1D1` and `0x1D2` | Zenan Bridge `0x086`/`0x087` | identical |
| `IfEventMem 0x000` vs `0x54` in `0x8`, `0x9` | Ending Selector (unreachable) | identical |
| `GetStoryline` in `0x14E`, `0x15B`, `0x169`, `0x16B`, `0x16C`, `0x16E`, `0x172`, `0x17E`, `0x192`, `0x193` | various | identical |
| DS `GetStoryline` in `0x11B` obj33 fn1 | End of Time | **Decoder artifact.** The bytes `ac 55 c1 8b` stand at the same place on both ROMs. The SNES span is undecoded, and the DS decoder parses `55` as an opcode |

The gate checks the castle, Guardia Forest and bridge branches.

### Whole-slot simulations

Each simulation:

1. converts the native source with `source_inventory` onto the other
   platform's earlier save (SNES templates as all-slot copies);
2. applies the proposed writes: the admitted masks with the value merge, the
   three tuples and the DS world copies;
3. diffs every slot byte against the native counterpart.

| Case | Story differences left | Other differences |
|---|---|---|
| SNES `s17` → DS onto `d19` (51→5A), vs `d21` | `0x004&80` (DS route chest) | <ul><li>Template-owned: DS locals, music `0xD58`, `0x2082`, minimap, area and item registries, bestiary, battle cursor, battle settings `0xD42`.</li><li>Player state.</li></ul> |
| DS `d21` → SNES onto `s15` (51→5A), vs `s17` | Inn tuple (SNES route) | <ul><li>Template-owned: song `0x5AE`, battle settings `0x589`, RNG, battle cursor.</li><li>Player state.</li></ul> |
| `s16` → DS onto `d19` (51→57), vs `d20` | `0x004&80` | As above |
| `d20` → SNES onto `s15` (51→57), vs `s16` | Inn tuple | As above |
| `s17` → DS onto `d20` (57→5A), vs `d21` | none | Template-owned and player state |
| `d21` → SNES onto `s16` (57→5A), vs `s17` | none | RNG, battle cursor, player state |

Notes:

- Every written byte (the counter, `0x0A6`, `0x0A9`, `0x19A`, the tuples
  across the `0x1F0 → 0x1F1` change, and the DS copies) leaves no story
  difference.
- **No difference is left unclassified.**
  - **SNES `0x589` = RAM `7E2989`**, `EventCommandD8Settings`. The
    `StartBattle` event command writes it from its operand (`C03A95`), field
    code clears it (`C00C5E`), and only battle code and the battle-return path
    read it. It is `93` after Heckran and `00` elsewhere.
  - **DS `0xD42`** is the same byte (`93` at `d19`).
  - **DS `0x2082`** is described [below](#era-change-and-location).
- **The real converter would reject both native `51 → 57` and `51 → 5A`
  legs.** The SNES leg changed the inn tuple, and the DS leg opened chest 31.
  Both are nominated, so D5 rejects them, and D4 also rejects the diverged
  Factory chests. Only `57 → 5A` is clean natively.

### Era change and location

- **Exits.** The SNES exit table sends the party from the Zenan Bridge east end
  to (31,56) on `0x1F1`, and from the west end to (31,65). `d21` stands exactly
  at the west exit, with secondary (`0x087`,0,9,3). Heckran Cave has no exit
  record: the vortex is a script `ChangeLocation 0x1F0` (55,50) on both ROMs.
- **The world map follows the written tuple.** The primary map ID is written
  from the source, so the era comes from the source. All three tuples are
  copied whole, so no tuple mixes eras.
- **DS world copies.** `0x2052..0x2055` = primary X×8, Y×8 on every 1000 A.D.
  and 600 A.D. world save (`d19`–`d22`). This is derived from the written
  primary, exactly as in 2a.
- **The DS world struct** (`0x204A..0x209B`) is a 0x52-byte copy of RAM
  `0x020FCBD8`, made by serializer call `0x0202CE5C`. Between `d19` and
  `d20`/`d21`/`d22`, it differs only in:
  - the copies;
  - **`0x2082`, the world-map current-song byte** (struct offset `+0x38`).
    Its only reader is the music controller `0x0211054C`. On a mismatch with
    the region song, the controller fades out and plays the region song.
    - **Song choice before the compare.** The mode runner loads the struct
      into world RAM `$02AE` (`0x0202EC34`), then starts the engine. In
      every world script found, the song selector runs before the music
      controller is spawned. The selector is `0x0210FF30`, the same as SNES
      `C2:2F0F`, called through script op `34 0F 2F`. The controller is
      routine `0x2F94`, spawned by op `35 94 2F`. All seven SNES pairs keep
      this order. One more spawn, at `C3C8DA`, has no selector before it.
    - **Consequence (inferred).** The selector overwrites the stale value with
      the region song before the first compare, so the right song plays with
      no fade. Not confirmed:
      - the branches between the two ops, because the scripts are compressed;
      - that the DS scripts hold the same bytes;
      - the `C3C8DA` case.
    - **The field song.** When event `0x1ED` is set, both paths use the field
      song `$29AE` (DS `0xD58`, SNES `0x5AE`). `0x1ED` is 0 at every world
      save, so those bytes do not choose the world song.

  The other struct bytes, including `0x2056..0x205D`, are equal on these saves.
- **The template-owned era-adjacent bytes, compared offline on the native
  600 A.D. saves `d20`, `d21` and `d22`:**

  | Region | `d20` vs `d21` | `d21` vs `d22` | `d19` → `d20` | What a stale 1000 A.D. value means |
  |---|---|---|---|---|
  | Minimap `0xD8A..0x2049` | equal | +26 bytes (Denadoro) | +3 bytes | Discovery bits that only grow. The output lacks the bits for areas first seen on the source leg, a cosmetic fog |
  | Area registry `0x209C..0x20AB` | equal | `0x209F` 07→8F | `0x209F` 03→07 | The same: one area bit per newly entered area |
  | DS locals `0x28..0x227` | 18 bytes differ | 17 differ | 5 differ | Transient scene state. No era-constant value exists, and native saves already disagree with each other. Not traced |
  | Music `0xD58` / SNES `0x5AE` | differ | differ | differ | Current song. The DS selector uses `0xD58` when event `0x1ED` is set; `0x1ED` is 0 at every world save |

  "Equal across `d20`–`d22`" holds only for the minimap and area registry
  between `d20` and `d21`. So 2c cannot reduce these bytes to "the 600 A.D.
  value". The gate compares them with the native values after a native re-save
  on the converted lineage.
- **Secondary readers.** As in 2a, only DS map-number checks (`0x81`, `0x198`,
  `0x1B7`, `0x1F0`–`0x1F8`) read the secondary before the next field entry.
  Window saves hold `0x02F`, `0x074`, `0x087` and `0x08B`.
- **DS-only bits.** `0x2138 = 07` and `0x2166 = 07` are constant through the
  window, so 2c needs no DS-only derivation.
- **File-select location text.** The DS summary readers (`0x02146E38` and
  two more) read:
  - the primary map at `0x428`;
  - the counter `0x228`;
  - names, characters, `0x41E`, `0xD7F` and `0x2166`.

  None of them reads the world struct. The text is inferred to come from the
  primary map, which the crossing writes. SNES is not traced. The gate reads
  the text on both platforms after each era-change hop.

### Event `0x1EC` (last battle lost)

- **Writers.**
  - No script writer exists on either ROM, in decoded or raw-scanned spans.
  - The SNES battle code writes it at the end of `Battle_Main`: `C1813F`
    stores `01` (lost) and `C1817A` stores `00`.
  - **The DS battle writer is not traced.** P1 checks it at runtime.
- **Script readers.**
  - **After a battle in the same function.** Shared scripts `0x6F` (Gato's
    Exhibit), `0xFD`, `0x11C` (Spekkio), `0x11E` ×2, `0x126` and `0x12A`, and
    DS-only `0x250`, each read it right after a `StartBattle`.
  - **In a sibling function.** `0xCC` ×2 and `0xD5` read it in a sibling
    function of a map whose script starts its own battle. These are
    12,000 B.C. Zeal Palace maps; the chaining was not followed.
- **SNES engine readers.** All three run after `Battle_Main` has rewritten the
  byte:
  - `Field_ResumeFromHandoff` (`C00289`), called only after `JSL Battle_Main`
    (`C018A7`);
  - `Field_RestoreObjsAfterBattle` (`C0072E`), inside that path;
  - `Field_RestoreMusicState_Entry` (`C01BF2`), called from the battle module
    (`CD043E`).
- **Decision: exclude it, like `0x1EE`.**
  - **Why not write it.** The saved value is already template-owned under
    every non-story profile, and every consumer reads a fresh value.
    Transporting it would write one platform's battle state into the other
    with the DS writer untraced.
  - **Why not compare it.** Comparing it rejects any return whose leg lost an
    optional battle.
- **Old sidecars stay usable.** `differing_events` skips `EXCLUDED_EVENTS`, so
  sidecars written before the change, whose ancestors hold a raw `0x1EC`, still
  work.

## 2. Implementation plan

### Change S0: exclude `0x1EC` (separate, lands before 2c)

S0 changes the verdicts of the gameplay-validated stage-1a profiles: a 1a
return whose leg lost an optional battle passes instead of rejecting. It
therefore lands and is gated on its own, before 2c.

| File | Change |
|---|---|
| `story_state.py` | `EXCLUDED_EVENTS = frozenset((0x1EC, 0x1EE))`, commented as battle status and scratch |
| `data/story_admission_table.json` | The method text names `0x1EC` as excluded. The version is unchanged |
| `test_story_transport.py`, `test_story_history.py` | Tests listed below |

**S0 tests:**

- The record reads `0x1EC` as 0.
- A 1a return whose source holds `0x1EC = 01` passes and writes nothing at
  `0x1EC`.
- An old sidecar whose ancestor holds a raw `0x1EC = 01` yields no delta
  there.
- A 2a crossing return with `0x1EC = 01` passes.

**The S0 gate is control P1** (required; [section 3](#3-gameplay-gate-2c)).

### Admitted entries (admission table version 4)

| Entry | Merge | Observed | Window scope | Admission route |
|---|---|---|---|---|
| `0x000` (mask `0xFF`) | value | 33, 34, 37, **51, 57, 5A** | both (W2 limits each window's values) | `SetStoryline` producers identical on both ROMs, and matched native steps |
| `0x0A6&01` | bitfield | 00, 01 | 2c | 5 identical sites; matched `51 → 57` |
| `0x0A9&1E` | bitfield | 00, 1E | 2c | 43 identical sites; matched. One entry, so a partial chain fails D5 as `value_not_observed` |
| `0x19A&01` | bitfield | 00, 01 | 2c | Gold Helm, identical; matched |
| `0x19A&06` | bitfield | 00, 06 | 2c | Bridge sequence, identical; matched `57 → 5A` (an identical transition on both platforms) |
| `0x0A4&01/20/40`, `0x0EC&01/20/40` | as in v3 | | 2a | Unchanged |
| `0x004&80` (chest 31) | | | | **Stays nominated** with the other 1b chests |
| Inn tuple `0x166..0x16C` | | | | **Stays nominated** (value-unit merge deferred to 1b) |

**Window scope.** Story-class admitted entries carry the windows that may
change them. The table holds the admission and its evidence. The window list
in `story_crossing.py` holds each window's story masks; this keeps the table
format unchanged. So:

- a 2a return that changes `0x0A6`, `0x0A9` or `0x19A` rejects under D3′;
- a 2c return that changes `0x0A4` or `0x0EC`, for example after an Arris
  detour, rejects too;
- pickup and history entries stay global.

### Profile: extend `story_crossing`, no new profile

The same `chrono_trigger.{ds,snes}.story_crossing_experimental` profiles gain
the 2c window. Reasons:

- **Ownership is unchanged.** 2c writes the same field families as 2a
  (counter, admitted events, tuples, DS copies) and fewer of them (no key).
- **A new profile would add nothing safe.** It would duplicate the D0 suffix
  list, the CLI rules and the report plumbing.
- **Windows isolate the behaviour.** A hop that mixes windows rejects, and
  each window's story masks are its own, so every 2a test keeps its result.

Conditions:

- **Order.** Land it after the 2a gate passes and after S0.
- **Report stage.** Crossing profiles report stage `"2c"`, and the stage
  warning names the hop's window.

### Guards

All 2a guards carry over: G1–G3, A1/A2/W1, D0–D7, W4, W5 and W8. These change
or are new:

| # | Mode | Check | Rejection reason |
|---|---|---|---|
| W2 | both | **Window list.** The ancestor (delta), source and template each resolve by (counter, primary map) to a window: 2a {`33`,`34`,`37`}×`0x1F2`; 2c `51`×`0x1F0`, `57`×`0x1F1`, `5A`×`0x1F1`. All resolve to the **same** window. The source counter is not below the ancestor's | `outside the story-crossing windows: … counter 0x54 on map 0x1F1`; `crosses story-crossing windows: ancestor 2a, source 2c`; `story counter fell from 0x… to 0x…` |
| W3 | both | **DS-only bytes, per window.** `0x2138` = `06` (2a) or `07` (2c); `0x2166 = 07`; the rest of `0x2129..0x2178` 0 (`0x2129` falls under W4); `0x43A`/`0x43B` = 0 | `DS-only script block differs from the 2c window value at 0x…` |
| D3′ | delta | **Scope, per window.** Changed event bits lie in the hop window's story masks or in global pickup and history entries. The roster and joined mask equal the ancestor's | `not supported in the 2c window: story events 0x0A4` |
| W6 | delta | **Keys, per window.** Template keys equal the ancestor's. The source adds the window's key gain: 2a at most one Bike Key; 2c none. Loss stripping runs only for 2a | `key change not admitted: …` |
| W10 | both | **Keys and counter.** The Bike Key is held exactly when the counter is at least `0x37`. The Seed and the Jerky (`0x500C`/`0xDB`) are never held. Applies to the ancestor, source, template and planned output | `Bike Key and story counter disagree: …`; `source holds the Jerky` |
| W11 | both | **2c pinned bits.** `51` → `0x0A6&01 = 00`, `0x0A9&1E = 00`, `0x19A&07 = 00`. `57` → `01`, `1E`, `01`. `5A` → `01`, `1E`, `07`. Applies to the ancestor, source, template and planned output (merged events) | `story bits and counter disagree: source 0x19A&07 is 0x04 at counter 0x5A, not 0x07` |
| L1 | delta | **Era rule on the output.** The planned output's merged counter and the written (source) primary map form a pair of the hop window. W2, D2 and W8 already make it redundant along an honest lineage. L1 is the last check before the write, and it fires alone when the template's counter differs from an unchanged ancestor's | `planned output counter 0x57 on map 0x1F0 is not a pair of the 2c window` |

**Era rules, in one place:**

- **W2.** Each save's map follows its counter.
- **W8.** The template still stands where the ancestor stood.
- **Whole tuples.** The location write copies all three tuples, map IDs
  included, from the source.
- **L1.** The output's counter and map agree.
- **Derived copies.** The DS copies are derived from the written primary.
- **Template-owned.** The DS mode bytes stay with the template, which W4 and
  G3 make a world save on either era (5/0). Discovery history, locals, battle
  settings and song bytes also stay template-owned. The gate measures them.

**Strictness and user-facing messages.** W11 pins only observed tuples. These
reachable states reject; they are the 2c **route bans**:

| Ban | Rejected by | Message (crossing profiles) |
|---|---|---|
| Gold Helm skipped (talked to the captain, declined the helm or left) | W11 | `not supported in the 2c window: the Gold Helm was not taken (0x19A&01). Take the helm from the Zenan Bridge captain before saving, or convert with a default profile (story stays with the target)` |
| Inn rest during the leg | D5 on `0x166..0x16C` | `not supported in the 2c window: an inn rest (0x166). Convert a world save made before the rest, or use a default profile` |
| Guardia Kitchen chest 31 opened | D5 on `0x004&80` | `not supported in the 2c window: chest 31 (0x004&80). Convert a world save made before opening it, or use a default profile` |
| Any other nominated change | D5 | `not supported in the 2c window: 0x…&… (nominated only). …` with the same fallback |

- **Message mapping.** On a crossing profile, every D5 `nominated only` reason
  is rephrased as `not supported in the <window> window`, with the fallback. A
  short table in `story_crossing.py` names the three bans; other entries use
  the generic text.
- **Stage warning.** A successful 2c return carries a warning that lists the
  three bans.
- **Relaxing.** Partial bridge states stay rejected. Relaxing W11 for
  `0x19A&01` needs the played control N13.
- The six native window saves pass W2, W3, W10, W11 and the world-save test.
  No other native or public-corpus slot falls in the 2c window.

**Proposed operator-guide text**, a new subsection after "Experimental story
crossing (stage 2a)":

> ### Stage 2c window: Heckran to Zombor
>
> The same profiles also carry the 2c window, between world saves at counter
> `0x51` (1000 A.D. map, after Heckran), `0x57` (600 A.D. map, at the Zenan
> Bridge after the Jerky) and `0x5A` (600 A.D. map, after Zombor). A return
> writes the counter, the Truce Canyon pillar bit `0x0A6&01`, the Jerky chain
> `0x0A9&1E`, the Zenan Bridge bits `0x19A&07` and the location, which moves
> the party between eras. No key moves.
>
> Not supported in this window (the conversion is refused):
>
> - leaving the Zenan Bridge captain without taking the Gold Helm;
> - resting at an inn during the played leg;
> - opening the Guardia Kitchen chest (chest 31);
> - saving at counter `0x54` (between the 600 A.D. arrival and the Jerky
>   handover), or while holding the Jerky;
> - mixing a save from the 2300 A.D. window with one from this window.
>
> Fallback: convert a world save made before the unsupported action, or use a
> default profile, which keeps the target's story and location.
>
> Era-adjacent bytes stay with the target save: the current song, the DS
> minimap and area list, DS script locals and battle settings. Expect the
> world music to fade to the right track, and the DS minimap to lack areas
> first visited on the other platform.

### Writes

These are unchanged from 2a:

- events `(template & ~c) | (source & c)` with `c = ancestor ^ source`;
- the 15 tuple bytes from the source;
- on DS output, `0x2052..0x2055` = primary X×8, Y×8;
- bookkeeping.

2c has no key write and strips no loss.

### Files (2c)

| File | Change |
|---|---|
| `planners/story_crossing.py` | <ul><li>A `Window` NamedTuple (stage; counter → map; story masks; DS bytes; key gain; pinned bits) and `WINDOWS` (2a, 2c).</li><li>`window_of(record)`.</li><li>W2 resolves one window for the hop; D3′, W3, W6 and W10 read it; new W11 and L1.</li><li>`NEVER_HELD = (SEED, JERKY)`.</li><li>Key gain and loss stripping only when the window has one.</li><li>A ban table and the `not supported in the … window` message mapping.</li><li>`stage_warning(event_bytes, window)`, which lists the bans for 2c.</li></ul> |
| `planners/story_history.py` | Pass the hop window to the stage warning, and route D5 reasons through the crossing message mapping on crossing profiles |
| `story_report.py` | `StoryStage` adds `"2c"`; `story_stage` returns `"2c"` for crossing profiles |
| `story_admission.py` | Docstring: version 4 |
| `data/story_admission_table.json` | Version 4, stage `2c`, as above |
| `core/policies/capability_profiles.py` | The crossing descriptions name both windows |
| `directions/snes_to_ds.py`, `ds_to_snes.py` | Docstrings only |

### Tests (2c)

These go in `test_story_crossing.py`, parametrized by format. A `_window_2c`
helper builds 2c saves.

1. **W2.**
   - Each of the ancestor, source and template is rejected at `0x54`, `0x4E`
     and `0x5D`.
   - `0x51` on `0x1F1` and `0x57` on `0x1F0` are rejected.
   - A regression from `5A` to `57` is rejected.
2. **Cross-window, exact reason.**
   - **The pinned case.** A synthetic hop whose only defect is mixing windows
     must reject with exactly one reason, `crosses story-crossing windows:
     ancestor 2a, source 2c`. The ancestor is a 2a `0x37` save; the source is
     the same save moved to `0x51` on `0x1F0` with the 2c DS block; the
     template equals the ancestor.
   - **Also rejected:** a 2c ancestor with a 2a source, and a 2a template
     under a 2c anchor.
3. **Window scope.**
   - A 2a return (`33 → 37`) that also sets `0x0A6&01`, `0x0A9&1E` or
     `0x19A&01` rejects under D3′ (`not supported in the 2a window`).
   - A 2c return that toggles `0x0A4&40` rejects likewise.
4. **W3.** A 2c save holding `0x2138 = 06` rejects, and so does a 2a save
   holding `07`.
5. **Writes.** `51 → 57`, `57 → 5A` and `51 → 5A` each write exactly:
   - the counter, `0x0A6`, `0x0A9` and `0x19A`;
   - three tuples, with the map going `0x1F0 → 0x1F1`;
   - on DS, the copies.

   They write no key, strip no loss, and leave every other byte unchanged.
6. **W6 in 2c.** Any key change rejects: a second Bike Key, the Jerky, or a
   lost Gate Key.
7. **W10.** These reject:
   - the Jerky at `0x51` or `0x57`;
   - the Bike Key missing at `0x51`;
   - the Seed.
8. **W11 synthetic partial crossings.** Each rejects:
   - `0x57` without `0x0A9&10`, which also fails D5;
   - `0x57` with `0x0A6&01` clear;
   - `0x5A` with `0x19A&06 = 04`;
   - `0x57` with `0x19A&01` clear, with the Gold Helm ban message;
   - a counter-only `51 → 57`;
   - `0x51` holding `0x19A&06`;
   - the same rules on the template and the ancestor.
9. **L1, direct.** The ancestor and source are both at `0x51` (`0x1F0`, no
   counter change), and the template is at `0x57`. The planned output would be
   `0x57` on `0x1F0`, so L1 rejects. The test asserts the L1 reason; D2 and W8
   also fire.
10. **Messages.**
    - An inn-tuple change and a chest-31 change on a crossing profile reject
      with the `not supported in the 2c window` text and the fallback.
    - The 1a profile keeps its `nominated only` text.
    - A successful 2c return's warning lists the three bans.
11. **Unchanged 2a behaviour.** All 2a tests keep their verdicts; only the
    message texts change. The table test checks the version-4 admitted set,
    and the report stage is `"2c"`.
12. **Local data** (`test_story_census.py`, skipped when absent).
    - **Native 2c returns reject with their route reasons:**
      - `s16`/`s17` sources with an `s15` ancestor reject on the inn tuple;
      - `d20`/`d21` with a `d19` ancestor reject on chest 31;
      - the native anchors reject on A1 (primary, `0x058`, `0x0A4`).
    - **After the gate,** its aligned anchor pair and legs replay offline.

**Docs to update with the code:**

- `docs/overview/mapping-matrix.md`;
- `docs/implementation/operator-guide.md` (the text above);
- the design's stage table;
- the `AGENTS.md` project-state line;
- `plans/task-board.yaml`.

## 3. Gameplay gate (2c)

**General rules.** These are the 2a rules:

- Declare every expected write in `declarations.log` before play.
- After each conversion, make an immediate save and a fresh reload with no
  movement. The boot check and the reload manifest must pass.
- Pass the sidecar with `--sidecar-in`. Battle Mode is Wait.
- Each return goes onto that platform's recorded origin.
- **Route bans during legs.** Do not rest at an inn, do not open chest 31, and
  take the Gold Helm. Those bans are controls N9, N10 and N13.
- **Era-change hops run first in each leg.** If an era-change hop fails a
  check, stop the leg and record the failure. Do not continue to `57 → 5A`.

**Inputs** (`campaign-denadoro-20260930/`):

| Label | Path | sha256 (prefix) |
|---|---|---|
| S-HeckPre | `snes-agent/s13/frozen/heckran-pre.srm` | `5cb77cd34c09bb78` |
| S-EoT | `snes-agent/s12/frozen/end-of-time-spekkio.srm` | `ea8a722b60f857eb` |
| S-Heck | `snes-agent/s15/frozen/heckran-done.srm` | `ec9484568ca2c75c` |
| D-Heck | `ds-agent/d19/frozen/heckran-done.sav` | `b52abf4df1ee37b0` |
| D-HeckPre (N1) | `ds-agent/d16/frozen/heckran-pre.sav` | `c82e52080c240221` |
| D-Zenan, D-Zombor (era reference values) | `ds-agent/d20/frozen/zenan-pre.sav`, `ds-agent/d21/frozen/zombor-done.sav` | `cf04a1f847d9ece5`, `543e28216277fbec` |
| S-Zenan, S-Zombor (era reference values) | `snes-agent/s16/frozen/zenan-pre.srm`, `snes-agent/s17/frozen/zombor-done.srm` | `1f8b40b2cfbe7533`, `d1f03bbd2e4cfc7d` |

### Step 0: reachability, then an aligned Heckran anchor (SNES replay)

`s15` and `d19` do not join:

- the primary tiles differ ((44,50) against (46,53));
- the SNES opened the Arris left console (`0x0A4&20`);
- the DS ran the Crane Room console (`0x058&20`) and chests 128–130 and
  147–148.

Chests cannot be closed, so the SNES must catch up.

**Why not start from `s15` (`0x51`).** After the vortex, the party is on the
Truce side of 1000 A.D. The only gate there is the Leene Square Telepod, and
its 600 A.D. arrival sets `0x54`. That breaks the `0x51` anchor (inferred from
the route).

**Why `s13` (`0x4E`) is preferred.** It is the Heckran Cave save point, after
the Medina scenes, so starting there avoids replaying them. The exit table
gives a path out:

1. Underground River `0x031` exit (39,35) → Cave Entrance `0x030`;
2. `0x030` exit (36,28) → the world at (85,57) on the Medina side;
3. on to the Imps' house `0x024` wardrobe, the End of Time gate, which needs
   counter `0x4D` or more.

The water currents of `0x031` are not in the exit table. `s12` (End of Time,
`0x4D`) is the fallback. It reaches the 2300 A.D. pillar directly but replays
Medina.

**R1 and R2 results (October 1, live reachability probe, no saves made;
`local-data/runtime-probe/story-stage2c-reach-20261001/`).** Both pass, so step 0
starts from `s13`.

- R1: two eastward currents in `0x031` block plain and `nav` input but not a
  held-B dash: dash left under the ledge from (20,58.5) to (13,57.9), then left
  and up to the stairs near x=6 (5.5,48.7). The rest is `nav`/`route` with no
  battles: `0x031` (3,48) → `0x02F` → `0x031` (17,60) → bridge (39,36) →
  `0x030` → world (85,57) → world exit (112,48) → `0x024` (12,10).
- Correction: the End of Time gate is not a world "Medina Portal" but the
  wardrobe in the Imps' house `0x024`: stand at (7,6), face up, press A. It
  lands on `0x1D0` (14,8) with the counter still `0x4E`.
- R2: the Proto Dome pillar (13.3,10.25, facing up, A then Yes) reaches `0x0E3`;
  `route` goes through `0x0E2` and the world to the Factory entrance `0x0E4`
  (10,24). The right elevator still works after the Factory story without Robo
  (stand at (15,7), push up, A) and reaches the Crane Room `0x0E7` (46.5,6.19)
  with `0x058` = 05 and `0x0A4` = 61. The Arris console toggle, the Crane Room
  console, the chests and the Heckran rematch were not tested.

**First gate actions (reachability, before any declared hop):**

1. **R1.** From a copy of `s13`, walk from the save point to the `0x031` exit
   at (39,35), and on to the End of Time wardrobe in `0x024`. Passed on October 1
   (see above).
2. **R2.** Through the End of Time 2300 A.D. pillar, reach the Factory
   entrance (`0x0E4`), and enter as far as the Crane Room (`0x0E7`). Passed
   on October 1 (see above).

**Alignment replay**, from `s13` or `s12` as R1 decided:

1. Go to 2300 A.D. through the End of Time.
2. At Arris Dome, toggle the left console closed (`0x0A4` 61→41).
3. In the Factory, run the Crane Room console (`0x058&20`) and open chests 128,
   129, 130, 147 and 148. Open no other chest.
4. Return through the End of Time and the Medina pillar to Heckran Cave (and
   through Medina if starting from `s12`, as natively). Defeat Heckran.
5. After the vortex, walk to (46,53), face as in `d19` (facing 2), and
   world-save. This is S-Heck-aligned. Make an all-slot copy for DS → SNES.
6. **Accept the save only if:**
   - `ct-convert` reports A1/A2 passing against `d19` in both directions;
   - the events equal `d19`'s except the nominated fair history and the inn
     tuple;
   - `0x058&18` is clear.

   Offline, `s15` patched with these bytes joins `d19` both ways.

**Long fallback** (if R2 fails): both platforms replay one route from the
2300 A.D. arrival (`s03`/`d05`, which join).

**Era-change checks, after every era-change hop** (the `51 → 57` and
`51 → 5A` hops; the reload is on 600 A.D.). These run in order and stop on the
first failure:

1. **Position.**
   - On reload, the party stands at the written primary tile on the 600 A.D.
     map (RAM and screenshot). On DS, `0x2052..0x2055` match the tile.
   - Walk into the Zenan Bridge and out. The party must land on (31,56) at
     the east end or (31,65) at the west end.
2. **File-select location text.** Open the load screen on both platforms. The
   converted slot must name the 600 A.D. location, not the 1000 A.D. one.
3. **World music.** Record the track on reload, and whether it fades.
4. **DS minimap.** Open it on the world map and in the first field. It must
   show the 600 A.D. map. Record which areas are fogged.
5. **One non-Zenan 600 A.D. map.** Enter Guardia Forest (`0x077`), which holds
   the `<= 0x51` readers, and walk to the castle:
   - no 1000 A.D. scene or NPC state;
   - castle state as after the Jerky.

   Leave, and world-save.
6. **Native re-save diff.** Diff that game-written save against the native
   600 A.D. reference of the same platform (S-Zenan or D-Zenan; S-Zombor or
   D-Zombor after Leg C). Compare:
   - SNES `0x5AE`, `0x589`;
   - DS `0xD58`, `0x2082`, `0xD42`, the minimap, the area registry and the
     locals.

   A byte that differs must be explained as route, discovery history or
   transient state. An unexplained difference fails the hop.

**Leg A: DS plays `51 → 57` (the era change, first), then SNES plays
`57 → 5A`.**

1. **Anchor.** S-Heck-aligned → DS onto D-Heck with the DS crossing profile.
   Expect no story write and the W1 warning.
2. **DS play** (on the anchor output). In order:
   1. Leene Square Telepod Exhibit, then Truce Canyon (`0x54`).
   2. At the Zenan Bridge, the first talk with the captain (`&04`).
   3. At Guardia Castle, the throne room (`&02`), the cook (`&08`), then the
      x = 42 trigger, which hands over the Jerky (`&10`).
   4. Back at the bridge, give the Jerky and answer Yes (`0x57`). Talk again
      and answer Yes (Gold Helm, `0x19A&01`).
   5. Exit east, and world-save at (31,56).

   **Keep copies:**
   - a world save just after the Truce Canyon arrival (`0x54`, N3);
   - a world save holding the Jerky (N3b);
   - a world save at `0x57` before the helm (N13).
3. **Convert.** DS → SNES onto S-Heck-aligned-all.
   - **Declared writes:**
     - `0x000` 51→57;
     - `0x0A6` 00→01;
     - `0x0A9` 00→1E;
     - `0x19A` 40→41;
     - the three tuples, with primary (`0x1F1`,31,56).

     Nothing else in the event buffer changes. There is no key write and no
     stripped loss. The warning lists the three bans.
4. **SNES checks.**
   - The era-change checks 1–6 pass. Stop the leg on any failure.
   - At the castle: the cook gives nothing, and the x = 42 trigger grants no
     second Jerky. The key items hold no Jerky, and the bag holds the Gold
     Helm (`source_inventory`).
   - At the bridge: the captain gives the post-Jerky line and the
     helm-already-given line (`4D`), with no Jerky prompt.
5. **SNES play.** Cross the bridge: the skeleton fights and Zombor. Exit west,
   and world-save at (31,65).
6. **Convert.** SNES → DS onto the DS game-written `0x57` save, the recorded
   origin.
   - **Declared writes:**
     - `0x000` 57→5A;
     - `0x19A` 41→47;
     - the tuples;
     - `0x2052..0x2055` = (248, 520).
7. **DS checks.**
   - The position check passes.
   - Entering from the west, the bridge crosses with no fight and no Zombor.
     This exercises the `IfStorylineLt 0x5A` readers.

**Leg B: SNES plays `51 → 57` (the era change, first), then DS plays
`57 → 5A`.** This mirrors Leg A:

1. **Anchor.** D-Heck → SNES onto S-Heck-aligned-all.
2. **SNES play.** The same route, with the same copies kept.
3. **Convert.** SNES → DS onto D-Heck. The declared writes include
   `0x2052..0x2055` = (248, 448). This is the era change written onto DS.
4. **DS checks.** The era-change checks 1–6, then the castle and bridge checks.
   Stop on any failure.
5. **DS play.** `57 → 5A`.
6. **Convert.** DS → SNES onto the SNES game-written `0x57` save. Then the SNES
   checks.

**Leg C: one `51 → 5A` conversion (the era change and both boundaries in one
hop).**

1. **Anchor.** S-Heck-aligned → DS onto D-Heck, as a fresh anchor in its own
   folder.
2. **DS play.** `51 → 57 → 5A` in one go, with the same route and bans. Exit
   west, and world-save at (31,65).
3. **Convert.** DS → SNES onto S-Heck-aligned-all.
   - **Declared writes:**
     - `0x000` 51→5A;
     - `0x0A6` 00→01;
     - `0x0A9` 00→1E;
     - `0x19A` 40→47;
     - the tuples.
4. **SNES checks.** The era-change checks 1–6, with S-Zombor as the reference.
   Then the castle, captain and bridge checks.

Until Leg C passes, `51 → 5A` counts as ungated even if Legs A and B pass.

**Continuation.** At the end of each leg:

1. Fight one battle, world-save, and convert back. Expect an empty story delta.
2. Convert again with no play. Expect an empty delta.

At every hop, the output's story record must equal the source's, except the
lineage-owned fair history and the inn tuple.

### P1: the S0 control (required)

S0 lands first with its unit tests. Its played control needs an optional
battle that can be lost at a world-save boundary, and the first such place in
the gate is the End of Time from 600 A.D. So P1 runs inside the 2c gate, on a
copy of Leg A's DS lineage, after Leg A step 3 passes.

1. **Start.** Take a copy of Leg A's DS game-written `0x57` source, the save
   just before step 3's conversion. Travel through the Truce Canyon Portal to
   the End of Time.
2. **Watch DS RAM.** The events base is the pointer at `0x020708D4` (see the
   [DS campaign record](../../data/native_campaign_ds_runtime_validation.json)).
   Watch base + `0x1EC`, and record its value before the fight.
3. **Lose the fight.** Accept Spekkio's optional fight, and lose it. The watch
   must show `01`, which confirms that the DS battle code writes the byte.
4. **Save with the flag still set.** Return to Truce Canyon, exit to 600 A.D.
   without another battle, and world-save at `0x57`.
   - The slot must hold `0x1EC = 01`.
   - If a battle is forced, the watch shows `00`. Record it, and retry with
     fewer encounters.
5. **Convert.** DS → SNES onto S-Heck-aligned-all with the anchor sidecar
   (the Leg A step 3 inputs, with this source). The declarations are those of
   Leg A step 3.
   - It must pass.
   - Nothing is written at `0x1EC`, and the output keeps the template's `00`.
   - Without S0, the same conversion rejects on `0x1EC` (unit-tested).
6. **Win one battle.** Fight and win one DS battle with the watch on. It must
   show `00`.

### Negative controls (2c)

Each control must exit with status 2, write no output, and name exactly the
expected reason. The crossing-profile message is shown where S0's mapping
applies.

| # | Control | Inputs | Expected |
|---|---|---|---|
| N1 | Window before / field save | Crossing anchor S-HeckPre onto D-HeckPre (`0x4E`, save point) | G3, W2 |
| N2 | Window after (played) | From a leg's `0x5A` save, enter Denadoro Entrance (which sets `0x5D`), exit, world-save, convert | W2 `counter 0x5D` |
| N3 | Inside-window counter (played) | The kept `0x54` save, and the Jerky-held copy, with the anchor sidecar | W2 `0x54`; W10 `holds the Jerky` |
| N4 | Older save onto an updated template | Leg A's DS `0x57` source again, with the anchor sidecar, onto the SNES game-written `0x57` save that already descends from the return | D2 fork (W8 and D7 may join) |
| N5 | Counter regression, lineage | S-Heck-aligned slot 1 (older markers), SNES → DS with Leg A's DS → SNES return sidecar | C2 |
| N6 | Partial bridge (synthetic) | A leg's DS `0x5A` source with `0x19A` set to `45`, re-checksummed | W11 |
| N7 | DS-only block (synthetic) | A leg's DS source with `0x2138 = 06` | W3 |
| N8 | Forked template | A return onto its origin after one extra battle and save | D2 |
| N9 | Chest 31 (played) | A copy: open chest 31 in the Guardia Kitchen, world-save, convert | `not supported in the 2c window: chest 31 (0x004&80)` |
| N10 | Inn rest (played) | A copy: rest at the Truce Inn, world-save, convert | `not supported in the 2c window: an inn rest (0x166)` |
| N11 | 1a profile on a crossing | Leg A's return with `snes.story_history_experimental` | D3 `outside stage 1a` |
| N12 | Lost sidecar | Leg B's return without `--sidecar-in` | A1 |
| N13 | Helm skipped (played) | The kept `0x57` save before the helm | `not supported in the 2c window: the Gold Helm was not taken` (W11) |
| N14 | Cross-window | **Unit test 2 only.** A played version depends on lineage binding: C2 may refuse first, or D2, W8 and D3′ join the W2 reason. So it cannot pin one reason. It is dropped | `crosses story-crossing windows: ancestor 2a, source 2c` (unit test 2, sole reason) |

## 4. Risks

1. **The era changes while the template's era-adjacent bytes stay.** This is
   the assumption most likely to be wrong: that nothing era-specific outside
   the tuples and the world copies is consumed on load.
   - **What the traces show.** `0x2082` is traced to music only, and the song
     selector runs first in every world script found (inferred). The DS file
     select reads the written primary map. The minimap and area registry are
     discovery history.
   - **Not traced.** The DS locals, and the SNES file-select text source.
   - **Mitigation.** The era-change checks and the re-save diff run first in
     every leg and stop it on failure.
2. **Step 0.** It assumes:
   - the `0x031` currents let the party walk out (R1);
   - the Factory can be re-entered (R2);
   - the Arris left console still toggles;
   - the SNES wins Heckran again.

   R1 and R2 are tested first. If the Factory is closed, the fallback is long.
3. **Strict pinned bits.** The route bans narrow real use, and both native
   `51 → 57` legs would be rejected as they were played. The messages name the
   ban and the fallback.
4. **`0x1EC`.** The DS writer is checked only by P1's RAM watch. The two
   sibling-function readers are inferred.
5. **Decoder coverage.** Undecoded SNES spans in `0x1C`, `0x11B` and `0x14E`
   were raw-scanned only. The `&02` argument relies on object-loop semantics.

## 5. What blocks 2c

Met: change S0 and the code landed and the gate passed on October 1, 2026, with
one half-leg blocked at Zombor ([validation](../implementation/story-crossing-2c-validation.md)).
