# Story transport stage 2b: Robo's join in the 2300 A.D. window

[Research index](README.md) · [Evidence data](../../data/story_stage2b_admission_evidence.json) · [Stage 2a plan](story-stage2-plan.md) · [Stage 2c plan](story-stage2c-plan.md) · [Denadoro census](../archive/story-census-denadoro.md) · [Stage 2a gate](../implementation/story-crossing-validation.md)

Retired on October 17, 2026 (M7): the story-crossing profiles of stage 2b were
replaced by the campaign profiles, which convert every available recorded input.

Status: research and plan, October 1, 2026, revised after the plan review.
Offline only. No emulator was run, no tracked source changed and no write
ownership changed. It follows the [stage 2a plan](story-stage2-plan.md) and
the [stage 2c plan](story-stage2c-plan.md) in structure, evidence standard
and guard style.

- **Script traces** use the ct021 decoders under
  `local-data/runtime-probe/ct021-household-static-20260930/`.
- **Plans** are `ct-convert --dry-run` runs of the current converter
  (`source_inventory` profiles) on native and gate saves.
- **Scratch tools** are in
  `local-data/runtime-probe/story-stage2b-plan-20261001/` (ignored).

## Answers first

- **Window.**
  - **Extend the 2a window** with the counter `0x3C` on the world map
    `0x1F2`, labelled `2b`. A separate window cannot carry the join, because
    the join hop's ancestor stands at `0x37`.
  - **Join hops start at `0x37`** (new rule W12).
  - **The Factory stays out.** Every Factory save on both platforms is a
    field save, and no world save exists between Factory progress and the End
    of Time.
- **The cross-platform roster is unsettled offline.** Every save in
  `local-data` with a Proto Dome choice is either SNES with Marle staying or
  DS with Lucca staying, so no layout can be compared across platforms for
  the same choice. The plan therefore never copies roster bytes across
  platforms:
  - the source's roster must equal a **native layout observed for its
    choice** on its own platform, apart from active order;
  - the output gets the **target platform's observed layout** for that
    choice, with the source's active order. This follows the checkpoint
    planner's pinned rosters.
  - **The gate's first action** records the two missing layouts (DS with
    Marle staying, SNES with Lucca staying) and byte-compares them with the
    other platform's. Until they are recorded, joins into those layouts
    reject.
- **What 2b admits** (admission table version 5):
  - the counter value `0x3C`;
  - `0x148&0F` (value);
  - `0x150&03` (value, the choice);
  - `0x150&04` and `0x150&08` (bitfields, two Proto Dome battles; N2 skipped
    one);
  - `0x154&0F` (value, `00` or `09`);
  - on the join hop only: the pinned roster, the joined mask `E8 → F8`, and
    on DS output `0xD5A |= 08`, `0x20AE |= 08` and a re-derived tech
    registry.
  - **Chest 119** waits for a separate change, S1, because admitting it
    would also widen the stage-1a profiles.
- **The DS join bytes follow the traced routines**, each adding only Robo's
  bit. They no longer use the `rev(joined)` observation, which 20 checkpoint
  and transport outputs in `local-data` already break.
- **SNES has no join bytes.** A whole-slot diff across the played N2 join
  (one lineage, two world saves) changes nothing outside the known regions.
- **Loss stripping.** Only on an accepted join hop, exactly one
  `canonical.party.active` loss is stripped: the membership reason, with
  values equal to the source and template active lists, for Robo in and the
  stay-behind member out. J7 rejects `party.py`'s preserve paths. The
  reverse planner blocks instead, so the player guard rejects those.
- **Character records.** Robo's record is unchanged by the native join on
  both platforms, and all 36 guarded fields are written from the source. A
  one-line assertion ties the roster write to that.
- **Gate:**
  - **step 0**, the two missing join layouts;
  - **P0**, an offline replay of the already played N2 join;
  - two alternating chains from an aligned `0x37` pair;
  - swap and swap-back diffs on the receiving platform;
  - an unconverted play-on through the Factory to the End of Time party
    change;
  - a DS equipment change that tests SNES `0x41..0x4E`;
  - controls.

## 1. Evidence

Per-save values, sites, plans and hashes are in the
[evidence data](../../data/story_stage2b_admission_evidence.json).

### Saves

| Save | Counter | Type | Roster / joined | `0x148` `0x150` `0x154` `0x00F` |
|---|---|---|---|---|
| SNES `s05` (native Bike Key) | `37` | field `0x0D6` | `00 02 01 81 82 80 80 80 80` / `E8` | `00 00 00 00` |
| DS `d09` (native Bike Key) | `37` | world (56,45) | the same | `00 00 00 00` |
| SNES `s06` (native Robo, Marle stayed) | `3C` | world (114,52) | `00 03 02 82 01 80 80 80 80` / `F8` | `0F 0D 09 80` |
| DS `d10` (native Robo, Lucca stayed) | `3C` | world (114,51) | `00 03 01 02 81 80 80 80 80` / `F8` | `0F 0E 09 80` |
| SNES N2-source (2a gate control, Marle stayed) | `3C` | world (114,51) | `00 03 02 82 01 80 80 80 80` / `F8` | `0F 05 09 00` |
| SNES `s07`/`s09`, DS `d11`/`d12` (Factory) | `3C` | field `0x0E5` | as `s06` / `d10` | Factory bits set |

- **Constant on every `0x37`/`0x3C` save:**
  - the keys (Bike Key, Gate Key, Pendant);
  - `0x1E0 = 0`;
  - the DS-only block (`0x2138 = 06`, `0x2166 = 07`, `0x216B = 0`, the rest
    0);
  - `0x43A`/`0x43B = 0`.
- **Roster layouts observed.** The pre-join roster is
  `00 02 01 81 82 80 80 80 80` on both platforms.
  - **Marle stayed:** SNES only (`s06`, `s07`, `s09`, N2), reserve
    `82 01 80 80 80 80`.
  - **Lucca stayed:** DS only (`d10`–`d12`), reserve `02 81 80 80 80 80`.
  - **A scan of every readable slot in `local-data`** finds no other layout,
    so the same-choice cross-platform comparison needs play.
  - **The join script** is `AddPartyMember 03` then the kept member, and the
    sites are identical on both ROMs. Whether the SNES and DS add routines
    place the displaced member identically was not settled. A by-hand model
    of the SNES routine's documented behaviour did not reproduce either
    observed layout, so it is not relied on.
- **N2-source is a game-written join on a converted lineage.** It descends
  from the 2a gate's C2 return. Against the C2 sidecar's ancestor, it changes
  exactly `0x000` 37→3C, `0x148` 00→0F, `0x150` 00→05, `0x154` 00→09, the
  roster and the joined mask, with no key change. The only loss in its
  ordinary plan onto the DS C2 origin is the party membership loss.

### SNES has no join bytes

Diffing N2-pre (`0x37` world save) against N2-source (`0x3C` world save, same
lineage) over the whole slot gives these changes:

- **Story:** the roster, the joined mask, events `0x000`, `0x148`, `0x150`
  and `0x154` (plus the excluded `0x1EE`), and the location.
- **Player state:** the characters, one inventory byte, the gold, time, save
  count and RNG.
- **Robo's name terminator** `0x5C6`, rewritten by his name entry and owned
  by the names planner.

**Nothing changes** in `0x45C..0x57F`, `0x589..0x59B`, `0x59D..0x5AC`,
`0x5EA..0x5F2`, `0x602`, `0x803..0x815`, the battle cursor or the tail. A
diff of the gate's Leg A join (S37 against the step-5 world save) repeats
this check on a declared play.

### Producers (both ROMs)

Every site of `0x148` (27), `0x150` (26) and `0x154` (26), and the
`SetStoryline 0x3C` site, is identical on both ROMs (the traces are in the
[2a evidence](../../data/story_stage2_admission_evidence.json)).

- **The join** (`0x15B` obj8 fn5):
  1. `OpenNameEntry C8 C3` (character 3; SNES `0xD4E`, DS `0xD85`);
  2. the choice: set `0x150&01` (Marle stays) or `&02` (Lucca stays);
  3. `AddPartyMember 03` plus the kept member;
  4. `SetStoryline 3C`.

  This answers the open 2b item 4 for the name entry.
- **The swap.** After the join, the stay-behind member waits in Proto Dome
  (obj2 fn1 for Marle, obj3 fn1 for Lucca). Talking to them offers a swap,
  which flips `0x150&03`, exchanges the two members and reloads the map. It
  is identical on both ROMs.
- **`0x150&04` and `&08`** are set right after the battles started by obj15
  and obj19. The map init removes those enemies once the bit is set.
- **`0x154`** (`0x159` obj8 fn1):
  - meeting Johnny sets `&01`;
  - mounting the bike sets `&02`, `&04` and `&08`, then plays
    `Mode7Scene FF 09` (the race);
  - later map inits clear `&02` and `&04`.

  Observed values: `09` after a lost race; `01` was seen in the 2a gate but
  never saved; a won race's value is unobserved.
- **`0x150&03` clears** at the Proto Dome map init when the counter is
  `0x42`. This is inferred from the comparison operand. Robo stays joined
  through it.

### Robo's character record

| Check | SNES | DS |
|---|---|---|
| Robo's block, native pre-join vs post-join | identical (0 of `0x50`) | identical (0 of `0x60`) |
| Robo fields the ordinary plan writes from the source | all 36 guarded fields | all 36 |
| Robo bytes not written, template vs native counterpart | equal | equal |
| Robo's techs before the join | count 2, mask `C0` | the same |

**SNES bytes `0x41..0x4E`** of a character block are `FF` until that
character's first battle, and the planner does not write them. On a
DS → SNES join they stay `FF`, the native pre-battle state. On later
DS → SNES hops they keep the SNES template's values while the equipment may
have changed on DS. That holds for every character today, so the gate tests
it with Robo.

### DS join bytes, from the traced routines

| Byte | Producer (static DS trace) | 2b rule (DS output of a join hop) |
|---|---|---|
| `0xD5A..0xD5B` | Setter `0x0202A994`, called only from the name-entry screen. It sets bit *c* (plus 8/9 for Crono/Marle). The join opens Robo's name entry (`C8 C3`) | `0xD5A \|= 0x08` |
| `0x20AE` | Join routine `0x0202A70C` → `0x0202DC5C(game, char)`. Bit 3 for Robo is observed (`d09 → d10`); the char-to-bit mapping is inferred | `0x20AE \|= 0x08` |
| `0xD6F`, `0x20AC`, item registry | name-entry scratch; movie bits (race); the join routine's equipped items | template-owned |
| Tech registry | the join routine and tech learning | drop and re-derive with joined `F8` (byte 3 gains `03`, equal to native `d10`) |

- **Why per-member, not `rev(joined)`.** The census rule
  `0x20AE = rev(joined)` holds on native saves only. 20 converter outputs in
  `local-data` (for example `repeatable-transport-20260925`) hold joined
  `E8` with `0xD5A = 0x20AE = 07`. Frog's bit `0x10` is missing because the
  checkpoint planner writes `canonical.party.joined_mask = E8` without the
  DS bytes. Late public saves hold `0x20AE = 7F` from the Extras paths.
- **A DS save that went through the checkpoint profile.** 2b ORs only
  Robo's `0x08` into both bytes. Frog's missing bits stay missing (not
  repaired, not rejected), because no 2b rule reads these bytes. The effect
  (Frog's name resets on a language change; Extras) predates 2b and belongs
  to a checkpoint fix.
- **Field names** follow the checkpoint planner:
  - `canonical.party.roster[i]`;
  - `canonical.party.joined_mask`;
  - `canonical.party.ds_name_entry_mask`;
  - `canonical.party.ds_extras_unlock[0]`.

### Factory

- **No world save.** All four Factory saves are field saves at `0x0E5`.
  Neither campaign has a world save between the Factory and the End of Time.
- **Factory bits stay nominated.** Entering the Factory sets `0x058&04` at
  its entrance map, so a later world save rejects (route ban).
- **To admit it:** native world-save pairs at `0x3C` after Factory progress.

## 2. Window

| Choice | Decision |
|---|---|
| Extend 2a or a new window | **Extend.** The join hop's ancestor is at `0x37`. Overlapping windows would make `window_of` ambiguous |
| Pairs | `0x33`, `0x34`, `0x37`, `0x3C` on `0x1F2`, labelled `2b`. 2a verdicts are unchanged |
| W12 | A source at `0x3C` with its ancestor below it needs the ancestor at `0x37` |
| Factory | **Excluded** |
| Story masks | `0x000`, `0x0A4&61`, `0x0EC&61`, `0x148&0F`, `0x150&0F`, `0x154&0F` |

## 3. Admitted entries (admission table version 5)

| Entry | Merge | Observed | Route |
|---|---|---|---|
| `0x000` | value | adds `0x3C` | `SetStoryline 3C`, identical; matched `37 → 3C` on both platforms |
| `0x148&0F` | value | `00`, `0F` | 27 identical sites; matched |
| `0x150&03` | value | `00`, `01`, `02` | Choice and swap sites, identical; moves only with the pinned roster |
| `0x150&04`, `0x150&08` | bitfield (story) | `00` and the mask | Battle sites, identical; `&08` skipped by N2 |
| `0x154&0F` | value | `00`, `09` | 26 identical sites; matched. `01` and a won race reject |
| `0x00F&80` (chest 119) | bitfield (pickup) | `00`, `80` | **Change S1**, separate (it widens 1a), with control P2 |
| Factory bits | | | **Stay nominated** |

## 4. Guards

All 2a and 2c guards carry over: G1–G3, A1/A2/W1, D0–D7, W2–W6, W8, W10, W11
and L1. D3′ still compares the whole roster on hops without a join. Today it
rejects even a same-member reorder in the 2a window
(`story_crossing.scope_failure`). Relaxing that is a separate decision.

| # | Mode | Check | Rejection reason |
|---|---|---|---|
| W2 | both | The 2300 A.D. window gains (`0x3C`, `0x1F2`) | unchanged |
| W11 | both | `33`/`34`/`37`: `0x148&0F = 00`. `3C`: `0x148&0F = 0F`, `0x154&0F = 09` | `not supported in the 2b window: Johnny's race was won or not run (0x154)…` |
| W12 | delta | Join hops start at `0x37` | `not supported in the 2b window: the Bike Key and Robo's join in one conversion…` |
| J1 | both | In the window, joined `F8` ⇔ counter `0x3C`, otherwise `E8` | `joined mask and story counter disagree: …` |
| J2 | both | `0x150&03` ∈ {`01`, `02`} ⇔ counter `0x3C`; never `03` | `party choice and story counter disagree: …` |
| J3 | both | **Pinned layout.** Positions 0–2 are a permutation of the layout's active set; positions 3–8 equal the layout's reserve. Layouts: `pre-join` (below `0x3C`, every platform); (`0x3C`, choice), only where natively observed; per the step-0 results the layouts are platform-independent and include the swap variants | `roster is not a recorded layout for <platform> <choice>: …` |
| J5 | delta | Template roster and joined mask equal the ancestor's | `template party differs from the ancestor` |
| J6 | delta | Reserve positions 3–8 and the joined mask change only on a join hop | `not supported in the 2b window: a party change at counter 0x3C (a Proto Dome swap)…` |
| J7 | delta | On a join hop, a `canonical.party.active` preserve feature with any reason other than the membership reason rejects | `party plan preserved the target: <reason>` |
| J8 | delta | On a join hop, the target platform has a recorded layout for the source's choice | `no recorded <target> roster for <choice>; the join cannot be written yet` |

J1–J3 apply to the ancestor, source, template and planned output.

**Layout table.** `story_crossing.py` holds it, in the checkpoint planner's
style (literal pinned tuples):

| Layout | Status |
|---|---|
| pre-join | `00 02 01` / `81 82 80 80 80 80` |
| SNES Marle stayed | `00 03 02` / `82 01 80 80 80 80` |
| DS Lucca stayed | `00 03 01` / `02 81 80 80 80 80` |
| DS Marle stayed, SNES Lucca stayed | gate step 0 |

- **The constructed slip is rejected.** Source roster
  `00 03 02 82 01 04 80 80 80` (a live Frog in the reserve) fails J3, because
  its positions 3–8 are not the recorded reserve.
- **Synthetic partial joins**, each rejected:
  - `F8` at `0x37` (J1);
  - `0x3C` with `E8` (J1);
  - `F8` with `0x150&03 = 0` (J2);
  - `0x150&03 = 03` (J2);
  - Marle active with `0x150&03 = 01` (J3);
  - `0x3C` without Robo active (J3);
  - a counter-only `37 → 3C` (J1, J3, W11);
  - the Frog slip (J3).
- **Route bans:**
  - entering the Factory;
  - a Proto Dome swap after the join;
  - Johnny met without racing;
  - a won race;
  - chest 119 before S1;
  - the Bike Key and the join in one conversion.

## 5. Exact party-loss stripping

The stripping lives in `story_crossing.py`, beside the Bike Key strip.
`player_transfer_failure` is called unchanged, on a copy of the plan without
the stripped loss. `party_state.py` gains constants for its three reason
texts, with no behaviour change.

A loss is stripped only on an accepted join hop (delta mode; ancestor `0x37`,
source `0x3C`; W12 and J1–J8 pass), and only when all of the following hold:

| Property | Required value |
|---|---|
| `field` | `canonical.party.active` |
| `class_` | `lossy` |
| `reason` | `MEMBERSHIP_REASON` (exact text) |
| `source_value` | The names of the source record's active roster IDs, in order |
| `written_value` | The names of the template record's active roster IDs, in order |
| `severity` | `None` |
| Membership | set(source) = set(template) − {member named by `0x150&03`} ∪ {Robo} |

**Never stripped:**

- the unconfirmed-target reason;
- the unknown-positions reason;
- mismatched values;
- any loss on an anchor, or on a `37 → 37` or `3C → 3C` hop;
- every non-party loss.

**Which planner needs J7.**
- `party.py` (SNES → DS) answers an unconfirmed source, more than three
  members or an unmapped name with an info-level preserve and no loss. The
  player guard alone would pass that, so J7 rejects it.
- The reverse planner (`ds_to_snes.py`, DS → SNES) returns a `blocked_plan`
  for the same cases, which the player guard already rejects.

**Bookkeeping.** The party's preserve issue and feature are replaced by a
crossing note.

**Required tests:**

1. An unconfirmed target party plus a valid Robo gain still rejects.
2. Unknown target positions plus a Robo gain reject.
3. Each `party.py` preserve reason plus a Robo gain rejects (J7); each
   reverse-planner block rejects through the player guard.
4. A membership loss whose values do not match the records rejects.
5. A valid join plus a gold loss rejects.
6. A Robo gain on an anchor rejects.
7. A valid join strips exactly one loss.

## 6. Character records

- **Robo's record is valid in every window source.** It is initialised at
  new game and unchanged by the join.
- **It is transferred.** The player guard already requires all 36 guarded
  fields, for all seven characters, with no character loss or preserve.
- **No stale template record.** The only stale bytes are SNES `0x41..0x4E`
  (section 1), which the gate tests.
- **The guard** is one assertion before the roster write: every newly active
  member has a full `canonical.characters.<name>` write set in the plan.

## 7. Writes on a join hop

Other hops write as in 2a.

1. **Events.**
   - `(template & ~c) | (source & c)` for `0x000`, `0x148`, `0x150` and
     `0x154`;
   - chest 119 with S1.
2. **Roster.** `canonical.party.roster[0..8]`: the **target platform's**
   recorded layout for the source's choice, with positions 0–2 in the
   source's active order. Planner `story_crossing`. Assert that the party
   planner wrote nothing.
3. **Joined mask.** `canonical.party.joined_mask = F8`.
4. **DS output only.**
   - `0xD5A |= 0x08`;
   - `0x20AE |= 0x08`;
   - re-run `apply_tech_registry`, changed as follows:
     - it drops its own earlier `canonical.techs.ds_tech_registry[*]` writes
       before deriving, so it is idempotent;
     - it asserts that any write touching `0xD41` is the single 1-byte
       joined write.
5. **Location and DS world copies.** As in 2a; Proto Dome's exit is
   (114,51), so the copies are (912, 408).
6. **Bookkeeping.** The stripped loss, the notes, and the stage-2b warning
   with the bans.

## 8. Files and tests

| File | Change |
|---|---|
| `planners/story_crossing.py` | <ul><li>Window `0x3C`, masks, W11 pins and `stage = "2b"`.</li><li>W12, J1–J8 and the layout table.</li><li>The join-loss strip.</li><li>The roster, joined and DS-byte writes, and the record assertion.</li><li>Ban texts.</li></ul> |
| `planners/party_state.py` | Reason constants only |
| `planners/story_history.py` | Calls the join strip next to the Bike Key strip |
| `planners/tech_registry.py` | Idempotent re-run and the joined-write assertion |
| `story_report.py` | `StoryStage` adds `"2b"` |
| `data/story_admission_table.json` | Version 5 (S1 separately) |
| `core/policies/capability_profiles.py` | The descriptions name the join |

**Tests** go in `test_story_crossing.py`, parametrized by format, plus
`test_tech_registry.py`:

1. W2 and W12.
2. J1–J3 on each partial join and on the Frog slip.
3. J5/J6:
   - a template roster that differs from the ancestor's;
   - a `3C → 3C` swap rejects;
   - a `3C → 3C` active reorder is judged by D3′, unchanged.
4. J8: a SNES Marle join onto DS rejects until the DS Marle layout is
   recorded.
5. Section 5 tests 1–7.
6. **Writes.**
   - Exact events, the target-layout roster, joined, the DS bytes `0x08` and
     the registry byte 3 `+03`, with the writers accepting the plan.
   - On a template with `0xD5A = 0x20AE = 07` (checkpoint-style), the output
     is `0F`/`0F`.
7. `apply_tech_registry` run twice equals once. A multi-byte write over
   `0xD41` raises.
8. **Merges.** `0x150 = 05` passes. `0x154 = 01` at `0x37` and `0B` at
   `0x3C` reject.
9. 2a and 2c verdicts unchanged; texts name `2b`.
10. **Local data:**
    - N2 replays (once step 0 has recorded the DS Marle layout);
    - the anchor `s06 → d10` rejects;
    - Robo's unwritten bytes are equal across the native join;
    - the SNES join diff finds no join bytes.
11. **S1:** a 1a return carrying chest 119 passes.

## 9. Gameplay gate (2b)

**General rules** (as in 2a):

- declare every write before play;
- make an immediate save and a fresh reload after each conversion;
- pass `--sidecar-in`;
- use Wait mode;
- each return goes onto the recorded origin.

**After each join hop**, the position check: walk into Proto Dome and out,
and land on (114,51).

**Inputs** (`local-data/runtime-probe/story-crossing-20260930/`):

| Label | Path | sha256 (prefix) |
|---|---|---|
| S37 | `snes-C2d/frozen/pos-check.srm` (`0x37`, (33,47)) | `1a65567ab0d86887` |
| D37 | `ds-C2b/frozen/pos-check.sav` (`0x37`, (33,47)) | `7c87772850944146` |
| N2-source / C2 origin / C2 sidecar | `snes-N2a/frozen/N2-source.srm`; `ds-C2a/frozen/immediate.sav`; `conversions/C2/C2-return.srm.saveconv.sidecar.json` | `ecbe2ea4774d3340`, `dfee3897b61f81e8`, `39903fe0d9dbc5f2` |

S37 and D37 pass a crossing anchor in both directions today (W1 only).

### Step 0 (first action, no conversion): the missing layouts

1. **DS-M.** On a copy of D37, play the Lab 32 race and Proto Dome, choose
   **Marle** to stay, and world-save at (114,51). **SNES-L** mirrors it on a
   copy of S37 with **Lucca** staying.
2. **Byte-compare the rosters:** DS-M against `s06` and N2 (SNES Marle);
   SNES-L against `d10` (DS Lucca).
   - **If both match,** the layouts are platform-independent. The table
     gains the two layouts, and the gate continues.
   - **If either differs,** record it. The target-layout write still makes
     the join correct per platform, but the plan's equivalence claim is
     dropped, and the swap checks below become required.
3. **Game-made swaps.** On DS-M and SNES-L, swap at Proto Dome, world-save,
   swap back and world-save again. Record the four rosters as swap
   references.

**P0 (offline, after step 0).** Convert N2-source → DS onto the C2 origin
with the C2 sidecar.

- **Declared:**
  - events `0x000` 37→3C, `0x148` 00→0F, `0x150` 00→05, `0x154` 00→09;
  - the DS Marle layout from step 0, joined `F8`;
  - tuples and copies (912, 408);
  - `0xD5A` 17→1F, `0x20AE` 17→1F, registry byte 3 `+03`.
- **Stripped:** exactly the membership loss.

### Join checks, on the platform that receives a converted join

- **Party.**
  - The menu lists Crono, Robo and the kept member.
  - Robo's status shows the source's level, HP and equipment.
  - One battle: Robo attacks, and Rocket Punch and Cure Beam are usable. On
    SNES this is Robo's first battle there, with his `0x41..0x4E` at `FF`.
- **Proto Dome.**
  - No repair scene.
  - Won battles are absent.
  - **Swap round trip:** accept the swap, world-save, swap back,
    world-save. Both rosters must equal step 0's game-made swaps on that
    platform.
- **Lab 32:** no forced race.
- **DS Extras:** the title-screen tech list names Robo's two techs.
  `0xD5A`/`0x20AE` are checked offline.
- **Roster bytes after the join hop.** The game-written save equals the
  step-0 layout for that platform and choice.

### Leg A (DS race, SNES join with Lucca staying)

1. Anchor S37 → DS onto D37.
2. **DS plays:** chest 119, meet Johnny, race and lose. World-save at
   `0x37`.
3. **Convert DS → SNES onto S37.** Declared: `0x154` 00→09, `0x00F` 00→80
   (S1), tuples.
4. SNES checks: chest 119 empty, no forced race.
5. **SNES plays the join** (both battles, Lucca stays). World-save at
   (114,51) without a battle. Byte-compare its roster with SNES-L, and diff
   the slot against the step-4 save for join bytes, which should show none.
6. **Convert SNES → DS onto the DS step-2 save.**
   - Declared:
     - `0x000` 37→3C, `0x148` →0F, `0x150` →0E;
     - the DS Lucca layout (`d10`), joined `F8`;
     - the DS bytes, registry and tuples.
   - Stripped: the membership loss.
   - DS join checks.
7. **DS:** one battle with Rocket Punch, world-save, convert DS → SNES. An
   empty story delta.
8. **SNES, no play:** convert SNES → DS. An empty delta.
9. **Play-on on DS (no conversion):** from step 6's DS lineage, play the
   Factory, the R-Series, the `0x42` Proto Dome rejoin and the End of Time
   party exchange.
   - At each world or save-point save, the roster must equal the native DS
     campaign's at the same point (`d11`/`d12`, `d13`).
   - The End of Time exchange must offer and apply every joined member.

### Leg B (SNES race, DS join with Marle staying)

1. Anchor D37 → SNES onto S37-all.
2. SNES plays the race and chest 119; convert SNES → DS.
3. DS plays the join with Marle staying. Compare its roster with DS-M.
   Convert DS → SNES: the SNES Marle layout (`s06`), joined `F8`, no DS
   bytes. SNES join checks, including Robo's first SNES battle.
4. **Equipment step (`0x41..0x4E`).**
   1. After that SNES battle, world-save and convert SNES → DS.
   2. On DS, change Robo's weapon and armor, then world-save and convert
      DS → SNES.
   3. On SNES, check Robo's status attack and defense against the source.
      Then fight one battle and check his damage dealt and taken against
      the new equipment.
5. **Play-on on SNES (no conversion)** through the Factory to the End of
   Time exchange. Compare with `s07`/`s09` and `s12`.

At every hop, the output story record equals the source's, except the
lineage-owned history and the inn tuple.

### Controls

Each must exit with status 2, write nothing, and name its reason.

| # | Control | Inputs | Expected |
|---|---|---|---|
| N1 | Partial join (synthetic) | Leg A step-6 source with joined reset to `E8`; another with `0x150` reset to `0C` | J1/J3; J2 |
| N1b | Reserve slip (synthetic) | Leg A step-6 source with roster `00 03 02 82 01 04 80 80 80` | J3 |
| N2a | Mismatched choice, two lineages | Crossing anchor `s06` → DS onto `d10` (offline) | A1: roster, `0x150`, primary |
| N2b | Mismatched choice, played swap | After Leg A step 8, a SNES swap at Proto Dome, world-save, convert | J6 |
| N3 | Join without `0x3C` (synthetic) | Leg A step-6 source with the counter reset to `0x37` | J1, J2, J3, W11 |
| N4 | Unconfirmed target party | Unit test | player guard |
| N5 | Factory (played) | From Leg A's DS lineage: enter the Factory, leave, world-save, convert | Factory ban |
| N6 | Johnny met, no race (played) | A Leg B copy at `0x37` | `0x154` ban |
| N7 | Lost sidecar | Leg A step 6 without `--sidecar-in` | A1; no strip |
| N8 | 1a profile on the join | Leg A step 6 | D3 `outside stage 1a` |
| N9 | Bike Key and join in one hop | Unit test | W12 |
| P2 | S1 on 1a (positive) | A 1a hop at `0x37` carrying only chest 119 | passes |

## 10. Risks

1. **Roster layouts.** The assumption most likely to be wrong is that a
   recorded layout per (platform, choice) is the whole story. It assumes the
   game's later roster scripts (swap, `0x42` rejoin, End of Time exchange)
   behave on a converted roster as on a native one. The swap round trip and
   the play-on test exactly this.
2. **DS join-routine side effects left template-owned:** the item registry,
   `0x20AC&08` and `0xD6F`. Also inherited checkpoint gaps in
   `0xD5A`/`0x20AE` (Frog).
3. **Route bans** narrow real use.
4. **SNES `0x41..0x4E`** keeps template values. The equipment step tests
   whether that matters.
5. **Decoder-only readings:** the swap, battles, race, the `0x42`
   threshold, and the inferred `0x20AE` bit mapping.

## 11. What stays blocked

Step 0 recorded both layouts (below) and the gate passed on October 2, 2026
([validation](../implementation/story-crossing-2b-validation.md)). The Factory and the
End of Time crossing came later in stages 3b and 2e; multi-boundary joins, a won
race and `0x154 = 01` stayed outside the window until the retirement.


## Gate step 0 results (October 1)

Recorded natively in `local-data/runtime-probe/story-stage2b-step0-20261001/`
(findings: [`data/story_stage2b_native_rosters.json`](../../data/story_stage2b_native_rosters.json)).

- **Same-choice rosters are byte-identical across platforms.** Marle staying:
  `00 03 02 82 01 80 80 80 80` on DS (`DS-M`), equal to SNES `s06` and N2.
  Lucca staying: `00 03 01 02 81 80 80 80 80` on SNES (`SNES-L`), equal to DS
  `d10`. The joined mask is `F8` everywhere, and Robo's record does not change
  during the join on either platform.
- **Join bytes.** `SNES-L` differs from the N2 source only in the roster and
  `0x150` (`05 → 06`); there are no SNES join bytes. On DS, `0xD5A` and `0x20AE`
  went `17 → 1F`, as predicted.
- **Swaps are path-dependent.** From `02 81` a swap gives `01 82` on both
  platforms, but the Marle-staying reserve is `82 01` after the join and `01 82`
  after a swap. J3's recorded layouts must therefore include the swap variants:
  for each choice, every reserve order observed natively (join or swap) is
  admitted, and nothing else.
- **Consequence for the design.** Because same-choice layouts are identical, the
  output can take the source's roster for a recorded layout instead of the
  target platform's own recording; J8 still rejects layouts not yet recorded.

## Implementation notes (October 1)

- **Swaps.** Because J3 admits both Marle-staying reserve orders, a join hop
  whose source swapped (and swapped back) before saving is accepted and carries
  that recorded roster. J6 rejects only a party change between two `0x3C` saves.
- **Pins below the join.** At `0x33`/`0x34` W11 pins `0x148`, `0x150&0C` and
  `0x154` to `00`; at `0x37` `0x154` may also be `09` (a lost race), and
  `0x148` and `0x150&0C` stay `00`.
- **Won race (unverified).** "A won race rejects" assumes a won race never
  leaves `0x154&0F` at `09`. A won race's value is unobserved; if it were `09`,
  it would pass as a lost race.
