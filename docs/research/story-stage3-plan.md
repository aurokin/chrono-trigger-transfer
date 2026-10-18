# Story transport stage 3: save-point saves and the Spekkio hop

[Research index](README.md) · [Evidence data](../../data/story_stage3_admission_evidence.json) · [Stage 2d plan](story-stage2d-plan.md) · [Stage 2c plan](story-stage2c-plan.md) · [Magic access](magic-access-default-risk.md) · [Stage 2 prerequisites](../archive/story-stage2-prereqs.md) · [Design](story-transport-design.md#stages)

Retired on October 17, 2026 (M7): the story-crossing profiles of stage 3a were
replaced by the campaign profiles, which convert every available recorded input.

Status: feasibility study and plan, October 2, 2026. Offline only. No emulator
was run, no tracked source changed and no write ownership changed. It follows
the [stage 2c](story-stage2c-plan.md) and [stage 2d](story-stage2d-plan.md)
plans in structure, evidence standard and guard style.

Implementation, October 2, 2026: the stage 3a code of
[section 3](#3-stage-3a-plan) is implemented, with admission table version 8.
The Spekkio unit lives in `planners/spekkio_unit.py`, keyed on the grant; the
tech plan's preservation reasons are a typed code. The controls of
[section 4](#4-gameplay-gate-3a) except N0 and N12 run as synthetic unit tests
with their full reason sets; N0, the native End of Time saves and the probe's
D-4C′ plus the 3a writes (equal to D-4D′ outside bookkeeping and `0x20B6`) run
on local data. So do whole-output checks on both platforms: the return onto
D-4C′ equals D-4D′, and a return onto the native SNES `s10` (the campaign's
same-lineage grant at the same tile) equals `s12`, apart from bookkeeping,
`0x20B6` and the ordinary round trip's bag order and name padding. Both SNES
legs are synthetic (route bits aligned, the grant copied in), as in the
prototype; no native SNES pair on the A9/B7 lineage exists yet. One reason differs from the N1 row: as L1′ specifies, the output
check names the template's map (`… counter 0x4E on map 0x1D0 …`), not the
source's. Step 0 and the gameplay gate later passed ([validation](../implementation/story-crossing-3a-validation.md)).

- **Save scans** read every SNES and DS slot under `local-data/` with the
  repository's adapters and `story_state` (913 distinct slots, 148 not world
  saves).
- **Script traces** use the ct021 decoders under
  `local-data/runtime-probe/ct021-household-static-20260930/` and the 2d
  listings of scripts `0x11B` (End of Time) and `0x11C` (Spekkio).
- **Reload evidence** is every declared difference in `data/*reload_cases.json`.
- **The prototype** patches the proposed window into the current converter
  in-process and runs `ct-convert` on synthetic saves.
- **Scratch tools** are in
  `local-data/runtime-probe/story-stage3-plan-20261002/` (ignored).

Revision after review, October 2, 2026:

- **DS probe first.** The gate now opens with a DS-only probe (P0) from A9d.
  It records a native DS `0x4C` save and a native DS grant on one lineage,
  diffs their field bytes, and boots a native `0x4C` save with the 3a writes
  applied. The prototype's Leg B cannot test the DS field-state risk, because
  its D-4C is `d13` with the grant reverted
  ([section 4](#4-gameplay-gate-3a)).
- **Exact grant.** O1 now uses a typed tech-preservation code and checks the
  exact grant: the expected member set from the active party, and an exact
  tech and TP delta against the origin. It rejects if anything is still
  preserved after the re-emit ([section 2](#the-spekkio-unit-and-its-two-way-rules)).
  The prototype was re-run with it, and a new control N16 covers the delta.
- **Step 0 R1** runs only after P0 passes, with a checkpoint save. The Proto
  Dome choice difference was checked.
- **Reuse in 2e.** W5′, M1 and O1 are keyed on the Spekkio boundary, not on
  window 3a, and the window-merge rule for 2e is decided
  ([section 3](#reuse-in-2e-and-the-window-merge-rule)).
- **Smaller additions.** A planned next-tech TP check, a party-order probe,
  and grant values written as member sets.

## Answers first

- **Field-save model verdict.** A converted save-point save loads safely
  **when the template stands at the same save point** and keeps every field
  byte: the location tuples, the scene events, the DS mode bytes, the DS world
  copies and the DS locals. Every one of those bytes is either rewritten on
  load, re-derived every frame by the save-point and map scripts, or native to
  that save point already:
  - **Tertiary tuple.** On every recorded save-point reload, 54 of 54 cases on
    both platforms, the game replaces the saved tertiary `(x, y, facing)` with
    the saved primary. Nothing reads the saved value.
  - **`0x1CF&80`.** This is the save-point object's "standing on me" latch,
    identical on both ROMs (`0x11B` object 13). It is set when the leader
    steps onto the sparkle tile and cleared when the leader steps off. It
    cleared at boot in exactly the two reloads whose saved primary was one
    tile off the save point.
  - **DS locals.** They are the running map scripts' variables. At a save
    point they hold the save-point object's `GetPcCoords`/`GetPcFacing`
    results (locals `0x012`/`0x014`/`0x016`) and, at the End of Time, the
    active party IDs (`0x022..0x026`). Every declared locals difference on
    reload is a non-zero residue that reads 0 at boot.
  - **DS mode bytes and copies.** These are per map: `0x204A = 2` and
    `0x2050 = 0` at the End of Time, `3`/`2` at other field saves. The copies
    `0x2052..0x2055` hold the last world tile. The SNES has no counterpart, so
    only a DS template can supply them.

  Converted field saves already load this way: five converter-written SNES
  save-point outputs pass reload manifests, and the magic-access probe booted
  three more (P1, P2, P3).

  Moving a field location across platforms stays unsafe:
  - a field-to-world or cross-save-point hop would need DS locals, mode bytes
    and copies that a SNES source cannot supply;
  - the Arris secondary-Y anomaly (a world-map secondary) is still
    unexplained.

  **Stage 3 should therefore admit same-save-point hops only.**
- **The Spekkio hop is the smallest step, as stage 3a.**
  - **Shape.** The ancestor and template stand at `0x4C` at the End of Time
    save point `0x1D0` (24,22). The source stands at `0x4D`, at the same
    point.
  - **Writes.** The counter and `0x0E1&02` travel by the event delta. The tech
    plan carries magic access `0x1E0`, the tech counts, the masks and the TP,
    re-planned from the source under a narrow override of `de1e3d1`. The
    override applies only when the source differs from the origin by exactly
    the grant to its active party. Nothing else is written: no location, no
    scene byte, no DS byte.
  - **Prototype.** It passes both directions, and all 16 controls reject.
    Leg B's equality with the native DS save is by construction, so it says
    nothing about DS field state; the DS probe P0 covers that.
- **The Spekkio unit.** The grant script is identical on both ROMs
  (`0x11C` function (9,3)). For each active member whose bit is clear it does
  the following:
  - **Crono:** sets `0x1E0&01|40`;
  - **Marle, Lucca and Frog:** set the member's bit;
  - **those four:** set the tech count to 3, OR `E0` into the single mask and
    set the next-tech TP (`0xA0`, or `0x96` for Marle);
  - **Robo:** sets `0x1E0&08` and `0x0E2&01`, with no tech change.

  It then sets the counter `0x4D` (guarded by `IfStorylineLt 0x4D`) and, after
  the fight prompt, `0x0E1&02`.

  **Correction:** the 2d plan's `0x1E2&01`/`0x1E2&07` is event `0x0E2`; the
  2d gate's N5 recorded `0x0E2&01`. MP does not change and no DS-only byte
  changes.
- **DS `0x2138`.** Its bit 0 is set by the End of Time script's first
  instruction (`45 00 0F`) on every entry. `0x0A8&40` follows at Gaspar's
  first talk. In stage 3a every record stands at the End of Time at `0x4C` or
  more, so the DS template already holds `07`:
  - W3 pins `07` on DS records;
  - a new pin holds `0x0A8&40` on every record;
  - nothing is written.

  The write rule (OR `01` into the DS template when the merged events hold
  `0x0A8&40`) is specified here for the hop that crosses the End of Time
  arrival (2e).
- **No existing native pair can anchor 3a.** Today's End of Time saves are:
  - SNES `0x4C` saves `s10` and B7p2;
  - SNES `0x4D` save `s12`;
  - DS `0x49` save A9d;
  - DS `0x4D` save `d13`.

  No DS `0x4C` save exists. Every SNES/DS pair differs in pickup or route
  bits (Factory chests, the Crane Room and Arris consoles), which no player can
  undo inside the End of Time.
- **Native saves needed.**
  - **First, the DS probe P0** (from A9d, `0x49`, the same save-point tile).
    It plays `0x4A`/`0x4B` (both needed: Spekkio's door opens only from
    `0x4B`), enters Spekkio's room and saves (D-4C′), then plays the grant and
    saves (D-4D′). These give the first native DS same-lineage grant and the
    DS field-state check.
  - **Then D-4C** (required for the legs): a DS `0x4C` End of Time save on
    B7p2's route, played from the 2b gate's DS Factory save A9b. A9b differs
    from B7p1 only in fair/inn history and the Proto Dome choice, which both
    lineages clear to `0x0C` by the End of Time. B7p2 is already an
    all-slot-valid SNES `0x4C` save.
  - **S-4D and D-4D** (native controls): Spekkio played natively from B7p2
    and D-4C.
  - **Optional:** a DS grant with Robo active.
- **Risks.**
  1. Most likely wrong: that the End of Time's DS field state (locals, mode
     bytes, copies) is fully native in a `0x4C` template once the story says
     `0x4D`.
  2. The `de1e3d1` override must not leak beyond the exact grant. It is now
     tied to a typed reason and an exact tech delta.
  3. A 3a lineage cannot continue into the 2d window, because a hop's saves
     share one window. 3a proves the field model; it does not by itself give
     continuity past the End of Time.

## 1. The field-save model

### Save-point pairs examined

Each pair was diffed in every byte the world-save test excludes, plus the
whole event buffer. The full rows are in the
[evidence data](../../data/story_stage3_admission_evidence.json) (`field_pairs`).

| Pair | Counter | Kind | Scene events that differ | Tuples that differ | Other events | DS mode / copies / locals |
|---|---|---|---|---|---|---|
| HQ, early arc | `15` | SNES/DS | `0x1EE` | primary y 40/41, secondary y | fair, inn | `3/2/80`; locals hold the primary tile |
| Pre-Yakra | `15` | SNES/DS | `0x0F3&08`, `0x1EE` | primary facing | route history | `3/2/80` |
| Prison, after the parcel | `2D` | SNES/DS | `0x197` 02/03, `0x1EE` | primary/tertiary facing | fair, inn | `3/2/80` |
| Office | `2E` | SNES/DS ×2 | none | none | fair, inn, prison (one pair) | `3/2/80` |
| Arris Dome | `34` | SNES/DS | none | primary facing, **secondary y 46/0** | fair, inn | `3/2/80` |
| Factory B1 | `3C` | SNES/DS ×2 | `0x1EE` | campaign pair: secondary and tertiary (route); 2b pair: none | chests, `0x058`, `0x05C`, `0x0A4`, `0x150`, fair, inn (route) | `3/2/80`; copies (115,36) |
| End of Time | `4D` | SNES/DS | `0x1EC`, `0x1EE` | primary facing only | chests, `0x058`, `0x0A4`, fair, inn | `2/0/80`; copies (54,24) |
| End of Time | `4C`/`49` | SNES/DS | none | secondary and tertiary (before/after Spekkio's room) | counter, chests, `0x058`, fair, inn | `2/0/80` |
| Heckran Cave | `4E` | SNES/DS ×2 | `0x1EE` | primary facing (one pair) | route history | `3/2/80`; copies (85,56) |
| Same platform: s07/s09, d11/d12, s13/S0c, d16/D0a, D0a/N1, d06/d08, d02/d04 | various | — | `0x14C`, `0x1EE` | primary facing or tile | route history | N1 holds `0x2129 = 00` (after a Shelter) |
| **SNES `s10 → s12` (Spekkio)** | `4C → 4D` | same lineage | none | **none** | `0x000`, `0x0E1`, `0x1E0` only | — |
| DS A9d → `d13` | `49 → 4D` | different lineages | `0x1EC`, `0x1EE` | secondary and tertiary | counter, `0x0E1`, `0x1E0`, route chests, `0x058` | `2/0/80` both |

Field-against-world pairs on one lineage (Heckran Cave save point against the
R1 walk-out at (85,57), Factory B1 against the DS 2300 A.D. world after
leaving, End of Time against the `0x4D` 2300 A.D. world) change exactly the
scene byte `0x1CF&80`, the three tuples, the DS mode bytes, the DS copies and
the locals; single pairs also change DS `0xD42` or `0xD58` (not decoded).

### Classification

| Byte(s) | What it is | Class | Owner in a same-save-point hop |
|---|---|---|---|
| Primary map, x, y | Where the party stands | **Must match** across ancestor, source and template | Template |
| Primary facing | Route (1/2 at the End of Time across lineages) | Regenerated in play; not compared | Template |
| Secondary tuple | Last exit (Spekkio's room `0x1D1` (5,15,0) on both platforms at `0x4C`/`0x4D`) | Restored as saved by the loader; consumer not traced | Template |
| Tertiary tuple | Entry tuple of the current map | **Regenerated on load** (`:= primary`, 54/54 reloads) | Template (either is safe) |
| `0x1CF&80` | Save-point "standing on me" latch (`0x11B` obj13 on both ROMs; the same tile-compare, test, set and clear shape at 31 SNES and 50 DS script sites) | Regenerated by the save-point object | Template; never written |
| `0x1ED` | Song latch (written in 85/89 scripts, read by the Spekkio grant for music) | Scene | Template; 0 on every End of Time save |
| `0x197` | Prison countdown | Scene | Template; 0 at the End of Time |
| `0x0F3&08` | Royal Guard hall latch | Scene | Template |
| `0x1EC`, `0x1EE`, `0x14C` | Excluded (S0, S2) | Excluded | Template |
| DS locals `0x28..0x227` | Map-script variables: save-point `GetPcCoords` (`0x012`/`0x014`), `GetPcFacing` (`0x016`), active-party IDs (`0x022..0x026` at the End of Time), residue | Regenerated by running scripts; residue cleared on load (every declared locals difference is non-zero → 0) | Template |
| DS `0x204A`, `0x2050` | Per-map mode (`2`/`0` at the End of Time, `3`/`2` at other save points, `5`/`0` on the world) | **Must match the save point** (template); meaning not decoded | Template |
| DS `0x2129` | Mode byte; bit 7 at most field saves; `00` after a Shelter (N1) and at two prison saves; `01`/`81` in corpus saves | Unknown | Template |
| DS `0x2052..0x2055` | Last world tile (End of Time (54,24), Heckran (85,56), Factory (115,36)) | Unknown consumer; no SNES counterpart | Template |
| DS `0x2138` | Era-reached bits; bit 0 set on every End of Time entry | **Must match** (W3 pin `07`) | Template |
| Counter, `0x0E1&02`, `0x1E0` and the tech unit | Spekkio's grant | **Must transport** | Source |
| Everything else in the story record | Story and history | Must match (A1/A2 on anchors, D3′/D5 on returns) | Template, or admitted delta |

### Why same-save-point only

- **What the template supplies.** Every field byte above is either rewritten
  on load or re-derived by the save-point and map scripts from the position,
  facing and party. A template that stands at the same save point therefore
  supplies a native set of them.
- **Facing.** The output keeps the template's facing, which the template's
  locals already match.
- **What the evidence shows.** Every recorded converted save-point save loaded
  normally, and so did every booted one. The converters wrote no location
  there:
  - SNES `cat-candy` prison (2 cases);
  - `hp-accessory` Denadoro (3);
  - probes P1 (SNES End of Time), P2 (DS Factory B1) and P3 (DS End of Time).
- **What a location move would need.** Writing a field location from the
  other platform would need the DS locals, mode bytes and copies for a place
  the template never stood. A SNES source has no copies to give. The Arris
  secondary-Y difference (SNES 46, DS 0, DS copies (56,44)) shows that the two
  platforms can store different return data. **Verdict: reject every field hop
  whose saves do not share one save point.**
- **The secondary-Y question.** It does not arise in 3a: the secondary is a
  field map with identical tuples on both platforms. It stays open for save
  points whose secondary is a world map, and it matters only to a hop that
  moves the location.

## 2. The Spekkio hop

### The End of Time save-point test (replaces the world-save test in 3a)

This test applies to records of a field window, on crossing profiles only.
Stage 1a and the default profiles keep the world-save test.

| # | Check | Observed on |
|---|---|---|
| G3′a | Primary map `0x1D0` and tile (24,22); the facing is free | The save-point object's tile on both ROMs; all 7 distinct native, gate and probe End of Time slots; all 14 late corpus End of Time slots |
| G3′b | `0x1CF = 80`, `0x1ED = 00`, `0x197 = 00` | All End of Time saves at `0x49..0x4D` |
| G3′c | DS: `0x204A = 2`, `0x2050 = 0`, `0x2129` ∈ {`00`, `80`} | A9d, `d13`, P3; `00` from the N1 Shelter case |
| W2 | (counter, primary map) is a window pair: (`4C`, `0x1D0`), (`4D`, `0x1D0`) | — |
| W3 | DS script block holds the window value: `0x2138 = 07`, `0x2166 = 07`, others 0, `0x2129` exempt as above; `0x43A`/`0x43B = 0` | A9d, `d13` |
| W14 | Pins at both counters: `0x0A8&40 = 40`, `0x150&0F = 0C`. Magic pins (W13's subject): at `4C`, `0x1E0&7F = 00` and `0x0E1&02 = 00`; at `4D`, `0x1E0&41 = 41` and `0x0E1&02 = 02` | `s10`, B7p2, `s12`, `d13`; static |
| A1′ | Anchor join: the primary is compared on map, x and y; the facing is template-owned. The same rule applies to the return check "template location differs from the ancestor" | Prototype finding: without it Leg A rejects on facing 1 against 2 |

### The Spekkio unit and its two-way rules

| Rule | Statement | Basis |
|---|---|---|
| U1 | Counter `< 0x4D` ⇔ `0x1E0&7F = 0` ⇔ `0x0E1&02 = 0` (W14 at `4C`) | Grant sets all three together; 611 recorded reload saves agree ([magic access](magic-access-default-risk.md)) |
| U2 | Counter `≥ 0x4D` ⇒ `0x1E0&41 = 41` and `0x0E1&02` (W13/W14) | Crono is always active at the End of Time; (9,3) sets `01|40` |
| M1 | For Crono, Marle, Lucca and Frog: tech count ≥ 3 ⇔ the member's bit | The grant forces count 3 with the bit; the battle learn gate (SNES `C1:F49A`, DS `ldrb [r0,#0x1e0]`) stalls the third tech without it |
| M2 | `0x1E0&08` (Robo) ⇒ `0x0E2&01` | (9,3) sets both; a revisit (8,3) sets `0x0E2&01` alone. 3a bans both (unobserved natively), so M2 is recorded for later |
| G1 | **The exact grant.** The expected `0x1E0&7F` is `0x40 \| bits(active ∩ {Crono, Marle, Lucca, Frog})`, with Crono active and Robo not active. The active set is source roster positions 0–2 | (9,3) grants exactly the active members; Crono is always in the End of Time party |
| G2 | **The exact delta.** Every source tech byte (counts, single, dual and triple masks) and every total and next-tech TP equals the origin's (the template), except for each granted member: count `c ≤ 2 → 3`, single mask `m → m \| E0`, next-tech TP → `0xA0` (Marle `0x96`) | `s10 → s12`: Marle went from count 1 and mask `80` to 3 and `E0`, so the rule is `c ≤ 2`, not `2 → 3`. Totals and duals did not change |
| W5′ | Replaces W5 **only** on a return that crosses the Spekkio boundary (ancestor `< 0x4D ≤` source): ancestor and template `0x1E0&7F = 0`; G1 and G2 on the source against the origin; the source's `0x1E0&7F` is an admitted value; the planned tech write is `(source & 7F) \| (template & 80)` | — |
| M3 | On the planned output: each granted member's next-tech TP write equals the grant value, and its count write is 3 | Defensive. G2 already implies it for the source, and M3 checks what is actually written |

**Interaction with `de1e3d1` (override O1).**

- **What happens today.** The ordinary tech plan sees a source holding the
  grant {Crono, Marle, Lucca} (`0x1E0` `47`) against a template with none
  (`00`). It keeps the template's whole unit, with the
  reason "Tech state retained because magic access differs from the target's
  story", and the player guard rejects.
- **Why matching the reason string was weak.**
  - `_preservation_reason` is an if/elif chain, so "the only reason" filters
    nothing: the first reason that fires masks the rest.
  - The TP-confirmation check in `emit_tech_state` runs only when no reason
    fired, so the magic reason hides it.
  - The string has already drifted from the
    [magic-access proposal's](magic-access-default-risk.md#recommendation)
    wording.
- **Typed reason code.** `techs.py` returns a typed code
  (`TechPreservation`, a `Literal` or enum: `loadout`, `source_unconfirmed`,
  `target_missing`, `target_unconfirmed`, `invalid`, `magic_access`,
  `tp_unconfirmed`) together with the message. It records the code on the
  preserved feature. O1 matches the code `magic_access`, never the text.
- **When O1 runs.** It runs before the player guard, and only when all of the
  following hold:
  - the ancestor, source and template all resolve to one window that contains
    the Spekkio boundary;
  - the ancestor is below `0x4D` and the source at or above it (in 3a:
    `0x4C → 0x4D`);
  - W5′ passes, including G1 and G2 against the origin's tech IR;
  - the plan's tech preservation code is `magic_access`.
- **The re-plan.** O1 strips the `magic_access` losses, preserved feature and
  issue. It re-emits the tech unit from the source with only the magic-access
  branch disabled, so the TP-confirmation and validity checks now run. Then it
  re-derives the DS registry.
- **After the re-emit.** If the re-emit still preserves anything, or reports
  a loss or issue, the hop is rejected:
  `Spekkio's grant must move as one unit: the tech plan still keeps the target's techs: <reason>`.
  O1 never falls back to a partial write.
- **When O1 does not apply.** The preservation stands, so the player guard,
  W5 and W5a reject together. Prototype controls N1, N3, N5, N7, N11 and N16
  show this.
- **Effect on other paths.** O1 never runs on default profiles, stage 1a, any
  anchor, or any hop that does not cross `0x4D`. The 2b and 2d windows lie
  wholly on one side of the boundary.
- **Battles between the anchor and the return.** None are possible at the End
  of Time before the grant. After it, only Spekkio's fight is. A lost fight
  that changed TP would fail G2 (fail-closed; whether it changes TP is
  unrecorded).
- **Who writes `0x1E0`.** The tech plan is its only writer. The event delta
  skips index `0x1E0` (W5′ asserts the value it would have written).

### DS `0x2138`

- **Producers (both traced).**
  - DS script `0x11B` function (0,1) begins `45 00 0F`, a set-bit of DS block
    byte `0x0F`, which is `0x2138` bit 0. It runs on every End of Time entry.
    The SNES table sends this opcode to the invalid-opcode halt.
  - `0x0A8&40` is set in `0x11B` object 28 function 1 (Gaspar's first talk),
    together with `SetStoryline 0x49`, at identical sites on both ROMs.
  - No script clears either bit.
- **Rule.** `0x2138&01 = 0x0A8&40` on every DS slot read, except in a save
  made at `0x48` before Gaspar's talk (inferred, unobserved).
- **Stage 3a:**
  - W3 pins `0x2138 = 07` on DS records;
  - W14 pins `0x0A8&40` on every record;
  - no write in either direction.
- **2e (specified, not proposed now):**
  - SNES → DS writes `template | 01` when the merged events hold `0x0A8&40`
    and the DS template lacks the bit;
  - DS → SNES writes nothing.

### Admitted entries (admission table version 8)

| Entry | Merge | Observed | Window scope | Producers (both ROMs, identical) | Admission route |
|---|---|---|---|---|---|
| `0x000` | value | adds `0x4C`, `0x4D` | 3a (W2) | `SetStoryline 0x4C` in `0x11C` (0,4..7), Spekkio's room; `SetStoryline 0x4D` in `0x11C` (9,3), after `IfStorylineLt 0x4D` | Native SNES step `s10 → s12` at one save point; the DS shows the same unit (A9d → `d13`) |
| `0x0E1&02` | bitfield (story) | `00`, `02` | 3a | `0x11C` (9,3) and the (8,3) revisit, after the fight prompt; read by (8,3) | As above |
| `0x1E0&7F` | value (story), **written by the tech plan only** | `00`, `47` | 3a | `0x11C` (9,3) per active member; read by the battle learn gate and the menu | As above; `47` is the only played grant (Crono, Marle, Lucca) |
| `0x0E2&01` | bitfield (story) | `00`, `01` | — | `0x11C` (9,3) with Robo active, and (8,3) | **Nominated** (DS revisit N5 only). Named ban |
| `0x0E1&FC` | — | — | — | Spekkio fight prizes (9,4..9) | **Not listed**. Named ban |
| `0x1CF`, `0x1ED`, `0x197` | — | — | — | — | Scene, `never`; pinned by G3′b |

In this plan, grant values are named as member sets, and the hex byte follows
in parentheses. The grants {Crono, Marle, Robo} (`0x1E0` `4B`) and
{Crono, Lucca, Robo} (`4D`) are reachable but not played. They reject as
unobserved values with the Robo ban; G1 also rejects any Robo-active grant.

## 3. Stage 3a plan

### Window

| Choice | Decision |
|---|---|
| New window or extension | **New field window `WINDOW_3A`** (stage `"3a"`), the first with `field` set (save point `0x1D0`, tile (24,22), DS modes `2`/`0`) |
| Pairs | (`4C`, `0x1D0`), (`4D`, `0x1D0`) |
| Story masks (D3′) | `0x000`, `0x0E1&02`, `0x1E0&7F` |
| DS bytes (W3) | `_ds_bytes(0x07)`, with `0x2129` exempt in field windows |
| Keys, roster, joined mask | Unchanged (no gain; D3′ and W6 as in 2d) |
| `0x49..0x4B` | **Out.** They add only the counter (A9d against B7p2), but no native SNES or aligned DS save holds them. A later extension needs one step-0 save each |
| Hops | `4C → 4D` (the grant), `4C → 4C` and `4D → 4D` (empty or history-only), anchors at `4C` or `4D` |
| Continuity | A 3a lineage cannot hop into 2d (W2: "crosses story-crossing windows: ancestor 3a, source 2d", control N11). Continuity across the End of Time needs 2e (next subsection) |

### Guards

All 2b/2d guards carry over unchanged in their windows. For 3a:

| # | Mode | Check | Rejection reason |
|---|---|---|---|
| G3′ | both | Save-point test on records of a field window (crossing profiles) | `source fails the save-point test: …` |
| A1′ | anchor | The primary is compared without the facing in a field window | — |
| W3 | both | As in 2d, `0x2129` exempt | `template DS-only script block differs from the 3a window value at 0x2138` |
| W14 | both | The pins above, on records and on the planned output (with the output's `0x1E0` read from the tech plan's write) | `magic access and story counter disagree: …` / `story bits and counter disagree: …` |
| W5′ (G1, G2) | delta | On a hop that crosses `0x4D` only | `Spekkio's grant must move as one unit: source magic access {…} is not the grant to the active party {…}` / `…: techs or TP differ from the origin beyond the grant: …` / `…: the tech plan keeps the template's magic access` |
| M1 | delta | On the planned output (counts from the tech writes, or the template) | `magic access 0x1E0 does not match the tech counts: …` |
| M3 | delta | On the planned output: granted members' next-tech TP and count writes | [`Spekkio's grant must move as one unit: planned next-tech TP for Marle is …, not 150`] (not prototyped) |
| O1 | delta | The override, keyed on the `magic_access` code, only when W5′ passes; rejects if anything stays preserved after the re-emit | `…: the tech plan still keeps the target's techs: …` |
| W5a | both | Unchanged, but silent when O1 applied | as 2d |
| L1′ | delta | The output's counter on the template's map is a pair (the same map here) | as 2d |
| D3′, D5 | delta | 3a masks; bans below | `not supported in the 3a window: …` |

**Route bans:**

| Ban | Guard | Message |
|---|---|---|
| Robo active at the grant, or a Robo talk (`0x1E0&08`, `0x0E2&01`) | D5 | `not supported in the 3a window: Spekkio's grant or talk with Robo in the party (0x1E0&08, 0x0E2&01). Use a default profile, which keeps the target's story and techs` |
| A won Spekkio fight (`0x0E1&04..80`) | D5 | `not supported in the 3a window: a won Spekkio fight (0x0E1&FC). Convert a save made before the fight, or use a default profile` |
| A save away from the End of Time save point | G3′, W2 | the save-point test or "outside the story-crossing windows" |
| Play past `0x4D` | W2 | `crosses story-crossing windows: ancestor 3a, source 2d` |

A lost Spekkio fight sets only `0x1EC`, which is excluded, so it is allowed.

### Reuse in 2e and the window-merge rule

Decided now, so that the override is written once:

- **Keyed on the boundary.** W5′, G1, G2, M1, M3 and O1 are properties of a
  hop that crosses the Spekkio boundary (`ancestor < 0x4D ≤ source`, all
  records in one window). They do not belong to window 3a. The code lives in
  one `spekkio_unit` module section that takes `(hop, source IR, origin IR,
  plan)` and knows nothing about the window's pairs.
- **The merge rule for 2e.** A window lists pairs, and each pair has a kind:
  world, or a save point (map, tile, DS mode values). 2e is a single window
  formed by merging 2b, 3a and 2d with the Factory, R-Series and End of Time
  arrival entries. 3a's pairs become save-point pairs of that window, so 3a's
  code is 2e's code with fewer pairs.
- **Location ownership per hop, by the kinds of the three records:**
  - all three on one save point: template-owned (3a);
  - all three on world pairs: source-owned, with DS copies (2b/2d);
  - mixed: rejected.
- **The mixed case is the real continuity unlock.** A field template with a
  world source is what a 3a user needs to reach Medina. It is **not
  decided**. A candidate rule writes:
  - the tuples;
  - DS copies = primary × 8;
  - DS `0x204A`/`0x2050`/`0x2129` = `5`/`0`/`00`;
  - `0x1CF = 00`;

  and leaves the locals as residue, as 15 of 16 DS world saves already hold.
  It needs its own gate: a booted conversion of a world source onto a field
  template.

### Writes

- **Events:**
  - the counter, by value;
  - `0x0E1&02`, by `(template & ~c) | (source & c)`;
  - no write at `0x1E0`.
- **The tech unit**, by the ordinary tech plan under O1:
  - counts, single, dual and triple masks;
  - `0x1E0 = (source & 7F) | (template & 80)`;
  - total and next-tech TP.
- **The DS tech registry**, by `apply_tech_registry`.
- **Nothing else:**
  - no location, DS copy, mode byte, local or scene write;
  - no `0x2138` write;
  - no key, roster or joined-mask write;
  - `crossing_plan` skips `_location_writes` in field windows and keeps the
    template-location notes.

### Files

| File | Change |
|---|---|
| `story_state.py` | `SavePoint` (map, tile, DS mode values) and `save_point_problems(record, point)`; `SAVE_POINT_EVENTS` (`0x1CF = 80`, `0x1ED = 0`, `0x197 = 0`) |
| `planners/story_crossing.py` | `Window.field: SavePoint \| None`; `Window.magic` keyed by counter (2d maps every counter to W13); `WINDOW_3A`; `WINDOWS = (WINDOW_2B, WINDOW_2D, WINDOW_3A)`; W3's `0x2129` exemption; the primary compare without facing for field windows in `return_failures`; a boundary-keyed Spekkio unit (W5′ with G1/G2, M1, M3, `spekkio_tech_plan` O1); W5a silent after O1; `crossing_plan(…, window)` skips location writes in field windows; `stage_warning` for 3a; `ROBO_BAN`, `FIGHT_BAN` |
| `planners/story_history.py` | `apply_story_history(…, source: ChronoTriggerIr)`; `_record_failures(…, crossing)` uses the save-point test for field-window records; the anchor's primary compare; O1 before the player guard; `_delta_plan` skips `0x1E0` in field windows and counts the writes after the skip |
| `planners/techs.py` | A typed `TechPreservation` code returned with each reason and carried on the preserved feature; `emit_tech_state(…, magic_follows_story: bool = False)`, which skips only the `magic_access` branch, so the later checks (TP confirmation) still run |
| `directions/snes_to_ds.py`, `directions/ds_to_snes.py` | Pass the source IR to `apply_story_history` |
| `story_report.py` | `StoryStage` adds `"3a"`; the `world_save` section reports the save-point test for field-window records (the prototype still printed world-save failures in the report while the plan accepted) |
| `schemas/conversion-report.schema.json` | The stage enum adds `"3a"` |
| `src/saveconv/data/story_admission_table.json` | Version 8: the entries above; the method names the tech plan as `0x1E0`'s writer |
| `story_admission.py` | Docstring: version 8 |
| `core/policies/capability_profiles.py`, `docs/implementation/operator-guide.md`, `docs/overview/mapping-matrix.md` | Name the 3a window and its bans |

### Tests

1. **G3′.** The save-point test passes `s10`, `s12`, `d13` and B7p2, and
   fails the off-tile, `0x1CF = 00` and DS `0x2050 = 2` variants. Stage 1a and
   the default profiles still use the world-save test (N9).
2. **A1′.** An anchor whose primaries differ only in facing passes. A
   different tile rejects.
3. **Writes.** `4C → 4D` writes exactly the counter, `0x0E1` and the tech
   unit, with no location, DS copy or `0x1E0` event write. The output equals
   the native `0x4D` save in events and tuples.
4. **O1 scope.** O1 does not run on a 2d hop, on stage 1a, on an anchor, on a
   `4C → 4C` hop, on any code other than `magic_access`, or when G1 or G2
   fails. When the re-emit still preserves (for example, unconfirmed TP), the
   hop rejects. For each member, a one-byte change outside the grant delta
   rejects: count, single mask, dual mask, triple mask, total TP or next-tech
   TP.
5. **M3.** A planned next-tech TP that differs from the grant value rejects,
   tested by forcing the tech write.
6. **Every control below** asserts its full reason set.
7. **Unchanged verdicts.** Every existing 2b/2d crossing test keeps its
   result.
8. **Local data** (skipped when absent). After step 0, B7p2 and D-4C anchor
   with W1 only.

## 4. Gameplay gate (3a)

**General rules.** These are the 2d rules: declarations before play, an
immediate save and a fresh reload after each conversion, `--sidecar-in`, Wait
mode, and returns onto the recorded origin.

**The prototype.**

- **The patch.** `proto/proto3a.py` patches the window, the table, G3′, A1′,
  W14, W5′ (with G1 and G2), M1, O1 and the 3a write rules into today's
  converter in-process. O1 there matches the reason string, because today's
  code has no typed code. M3 is not prototyped.
- **Inputs.** The synthetic pairs come from `s10`/`s12` and `d13`, with
  history aligned at `0x011`, `0x013`, `0x058` and `0x0A4`:
  - S-4C-all `7b355ea5`;
  - S-4D-all `2abab576`;
  - D-4C `a9929198`;
  - D-4D `a85ae134`.
- **Positive legs.** Both pass:
  - Leg A (DS source `77ad868e` onto S-4C-all) gives an output (`de524e49`)
    equal to S-4D-all in events and tuples;
  - Leg B (SNES source `920caa2f` onto D-4C) gives an output (`eb9d703d`)
    equal to D-4D in events, tuples, DS locals, mode bytes and copies.
- **What the legs cannot show.** D-4C is `d13`, a native `0x4D` save, with
  the grant reverted. Its locals, copies and mode bytes are therefore already
  in their `0x4D` state, so Leg B's equality with D-4D holds by construction
  and tests nothing about DS field state. That is what the DS probe P0 is for.
- **Other passes.** The continuation hops (K1, K2) and an anchor at `0x4D`
  pass with empty story deltas.
- **Logs.** They are in `proto/controls.log`.

### P0: the DS field-state probe (first action; DS only)

This step comes first because it tests the assumption most likely to be wrong
on native saves. It needs no aligned pair: A9d (`b57a0000`, `0x49`, standing
on (24,22)) is enough.

**Steps from A9d to `0x4C` (static trace, identical on both ROMs).**

- **`0x4A`.** Script `0x11B` objects 9 or 24 (function 1 or 2) set
  `SetStoryline 0x4A` when the counter is `0x49`.
- **`0x4B`.** Gaspar (object 28 function 1) sets `SetStoryline 0x4B` when the
  counter is `0x4A`.
- **The door.** Object 25 (functions 2–5) opens the way to Spekkio's room
  (`CopyTiles2`) only when the counter is at least `0x4B`. Below that it shows
  a text.
- **`0x4C`.** Entering Spekkio's room sets it (`0x11C` functions (0,4..7)).
- **No other bits.** The only other event writes in these functions sit in
  branches for counter `0xCB` and above (`0x0D8`, `0x0AB`). B7p2 against A9d
  confirms that `0x49 → 0x4C` changes no event except the counter.

So `0x4A` and `0x4B` **do need play**: talk to the object, then to Gaspar,
then use the door.

| Step | Play or edit | Keeps and checks |
|---|---|---|
| P0a | From A9d: reach `0x4A`, then `0x4B`, enter Spekkio's room, walk out, save at the save point | **D-4C′.** Diff against A9d. Expected: the counter only in events; the secondary becomes `0x1D1` (5,15,0); the tertiary and locals change as on any re-entry. Any other event byte stops P0 |
| P0b | From D-4C′: laps, talk, No to the fight, save at the save point | **D-4D′**, the first native DS grant on one lineage. The field diff D-4C′ → D-4D′ must hold no field byte: no tuple, local, `0x204A`/`0x2050`/`0x2129`, copy or `0x1CF`, `0x1ED` or `0x197` change. Events and techs must match the SNES `s10 → s12` unit |
| P0c | Edit D-4C′ with exactly the 3a writes: counter `4D`, `0x0E1&02`, and the tech unit and registry copied from D-4D′. Boot it | Run Leg A's checks on DS: the reload stands on the save point with no sparkle sound; the Tech menu shows magic; Spekkio gives the post-grant talk; a cast in his fight (lose or flee); the Medina pillar opens; one battle moves next-tech TP. Diff its reload manifest against D-4D′'s. **If any check fails, stop: the field model is wrong for 3a** |
| P0d | Edit D-4C′: reorder roster positions 0–2 (for example Lucca, Crono, Marle) and leave the locals stale. Boot | Read locals `0x022..0x026`. Expected: they refill to the new order on load. This matters to 2e, which writes rosters; 3a keeps the template's roster with its own locals |

### Step 0: native recordings (no conversion; after P0 passes)

| Run | Platforms | From | Play | Keeps |
|---|---|---|---|---|
| R1 | DS | A9b (2b gate, Factory B1, `ffe0b650`) | Follow B7's route: no Factory chest, no Crane Room console or B,B code, the Robo console, the B3 password, the generator, the R-Series, the Proto Dome rejoin, the gate, Gaspar, `0x4A`/`0x4B`, then Spekkio's room (`0x4C`). Walk out, choose Crono, Marle and Lucca, and save at the save point | **D-4C.** Accept when B7p2 (`fdf891dc`, all slots valid) and D-4C anchor both ways with W1 only (prototype: passes). If a story byte differs, stop and record it |
| R1-cp | DS (inside R1) | — | A **checkpoint world save** on `0x1F2` right after the R-Series drop at (54,24), counter `0x42` | Diff the route bytes against B7p2's values, which do not change from `0x42` to `0x4C`: `0x010`/`0x011`/`0x013 = 00`, `0x058 = 05`, `0x05C`, `0x0A4 = 41`, `0x1D0&03 = 03`, `0x14A&01 = 0`. A mismatch stops R1 before the End of Time, where nothing can be undone |
| R2 | both | B7p2, D-4C (copies) | Laps, talk, answer No to the fight, save at the save point | **S-4D, D-4D**: native counterparts for the leg outputs and the `0x4D` anchor |
| R3 (optional) | DS | D-4C (copy) | Swap Robo in for Marle; laps; grant; save | The grant {Crono, Lucca, Robo} (`0x1E0` `4D`) and `0x0E2&01` natively; N3 played |

**The Proto Dome choice.** A9b holds `0x150 = 0E` and B7p1 holds `0D`.
`0x150&03` is an admitted story **value** entry, not history, so it would
block an anchor if it persisted. It does not persist: the Proto Dome entry at
`0x42` and the `0x45` scene clear `&03`, and both play-ons on these very
lineages hold `0x0C` at the End of Time (B7p2 and A9d), with identical rosters
(`00 01 02 82 81 03`). W14 pins `0x150&0F = 0C` on every 3a record.

**Party order.** A source whose active order differs from the ancestor's
rejects under D3′ (`roster`) in every crossing window, including 3a. The gate
therefore runs **Leg B with a reordered active party** (Lucca, Crono, Marle)
set on both platforms **before** the Leg B anchor. This checks that the anchor,
G1 (a member set) and the DS locals all follow the template's own order.

### Leg A: DS plays Spekkio

1. **Anchor.** B7p2 → DS onto D-4C. Expected: W1 only.
2. **DS play.** Laps, talk, No at the fight, then a save at the save point.
3. **Convert.** DS → SNES onto B7p2 (all slots).
   - **Declared writes:**
     - `0x000` 4C→4D and `0x0E1` 00→02;
     - the tech unit: the grant {Crono, Marle, Lucca} (`0x1E0` 00→47),
       C/M/L counts →3, single masks `|E0`, next-tech TP 160/150/160, and TP
       totals equal to the origin's (G2);
     - nothing else: slots 2 and 3 unchanged, no location write.
   - Compare with S-4D (R2), modulo history, save count, timer and facing.
4. **SNES checks.**
   - The reload stands on the save point. The save-point sound does not
     replay.
   - The Tech menu lists Lightning, Ice and Fire.
   - Spekkio gives the post-grant talk, not the ceremony. Accept his fight,
     cast magic, then lose or flee: a win sets `0x0E1&04+`.
   - The Medina pillar opens (needs `0x4D`), and Medina's arrival sets `0x4E`.
   - One battle in Medina or the cave reduces next-tech TP.

### Leg B: SNES plays Spekkio (mirror)

1. **Anchor.** D-4C → SNES onto B7p2, with the active party reordered to
   Lucca, Crono, Marle on both platforms before the anchor.
2. **SNES play** as in Leg A.
3. **Convert.** SNES → DS onto D-4C. The same writes, plus the DS registry
   bits. Compare with D-4D.
4. **DS checks** as in Leg A, plus the Extras Dojo tech list, which is
   cosmetic.

**Continuation.** After each leg, make one more save at the save point and
convert back with the leg's sidecar. Expected: an empty story delta (prototype
K1/K2: pass).

### Controls

Each control must exit with status 2 and write no output. The rows list the
**full reason set** the prototype reported. Texts in brackets are planned
differences of the implementation.

| # | Control (inputs) | Full expected reasons |
|---|---|---|
| N0 | Native unaligned pair: `s12` → `d13` as an anchor (real files) | A1 `events differ outside history entries: 0x058, 0x0A4`; `template holds pickups the source lacks: 0x011&01, 0x011&02, 0x011&04, 0x013&08, 0x013&10`; A2 `source and template differ at pickup or flag bits 0x011&07, 0x013&18…` |
| N1 | Field save at another save point: the 2d gate's DS Heckran Cave save (`7f1466f3`) returned with the Leg A anchor sidecar | Player guard; world-save test (6 problems); W2 `outside the story-crossing windows: source counter 0x4E on map 0x031`; W5a; D3′ `story events 0x199, 0x19A, 0x19C, 0x1A2, 0x1A3, 0x1AE`; D5 `0x199 bits 0x80`, `0x19C bits 0x20`, `0x1A2 bits 0x01 have no entry`; W5; L1 `planned output counter 0x4E on map 0x031 is not a pair of the 3a window` |
| N2 | Synthetic: the Leg A source standing on (24,23) | G3′ `source fails the save-point test: primary 0x1D0 (24,23) is not the End of Time save point 0x1D0 (24,22)` |
| N3 | Robo's bit at the grant (synthetic, roster unchanged; R3 played if run): {Crono, Lucca, Robo} (`0x1E0` `4D`) with `0x0E2&01` | Player guard; W5a; D3′ `story events 0x0E2`; the Robo ban; D5 `0x1E0&7F value 0x4D was never observed natively`; W14 on the planned output; G1 `source magic access {Crono, Lucca, Robo} is not the grant to the active party {Crono, Marle, Lucca}`; G2 `techs or TP differ from the origin beyond the grant: Marle`; W5′ `the tech plan keeps the template's magic access` |
| N4 | Won Spekkio fight (synthetic): `0x0E1 = 06` | D3′ `story events 0x0E1`; D5 `0x0E1 bits 0x04 have no entry`; the fight ban |
| N5 | Magic without the counter (synthetic): source at `0x4C` with {Crono, Marle, Lucca} (`0x1E0` `47`) and counts 3 | Player guard; W14 `magic access and story counter disagree: source 0x1E0&7F is 0x47 at counter 0x4C, not 0x00`; W5a; W5 |
| N6 | Counter without magic (synthetic, as the probe's P3): source `0x4D`, `0x0E1&02`, no grant (`0x1E0` `00`) | W14 on the source and on the planned output (`0x1E0&41 is 0x00 at counter 0x4D, not 0x41`); G1 `source magic access none is not the grant to the active party {Crono, Marle, Lucca}` |
| N7 | Marle's bit missing (synthetic): {Crono, Lucca} (`0x1E0` `45`), Marle count 3 | Player guard; W5a; D5 `0x1E0&7F value 0x45 was never observed natively`; W14 on the planned output; G1 `source magic access {Crono, Lucca} is not the grant to the active party {Crono, Marle, Lucca}`; G2 `… beyond the grant: Marle`; W5′ `the tech plan keeps the template's magic access` |
| N8 | Cross-lineage anchor (synthetic): S-4D onto D-4C | Player guard; W5a; A1 `events differ outside history entries: 0x000, 0x0E1, 0x1E0` |
| N9 | Leg A's return with `snes.story_history_experimental` | Player guard; world-save test on the source (6 problems) and the template (2); D3 `outside stage 1a: counter, story events 0x000, 0x0E1, 0x1E0` |
| N10 | Forked origin: B7p2 after one item use and a save | D2 `template differs from the recorded origin (fork)` |
| N11 | Past `0x4D`: Leg A's DS continued to Medina and world-saved at `0x4E` (played; synthetic in the prototype), with the anchor sidecar | Player guard; W2 `crosses story-crossing windows: ancestor 3a, source 2d`; W5a; D5 `0x199`, `0x19C`, `0x1A2` and `0x1CF&80 is a scene byte and is never written`; W5 |
| N12 | Factory B1 field pair: `s07` → `d11` (real files) | Player guard; world-save test on both; W2 on both; A1 `roster differs; primary differs; events differ outside history entries: 0x058, 0x05C, 0x0A4, 0x150`; A2 `0x010&0E` |
| N13 | DS template without the End of Time bit (synthetic `0x2138 = 06`) as an anchor target | W3 `template DS-only script block differs from the 3a window value at 0x2138` |
| N14 | Robo talk after the grant (played if R3 runs; 2d's N5 recorded it on DS): a `4D → 4D` return with `0x0E2&01` | D3′ `story events 0x0E2`; the Robo ban |
| N15 | DS template with `0x2050 = 2` (synthetic) | G3′ `template fails the save-point test: DS 0x2050 is 2, not 0` |
| N16 | A battle after the anchor (synthetic): the Leg A source with Crono's total TP +10 | Player guard; W5a; W14 on the planned output; G2 `techs or TP differ from the origin beyond the grant: Crono`; W5′ `the tech plan keeps the template's magic access` |

Not a control: Leg A's source with `snes.default` passes and keeps the
template's techs and story, with six tech losses reported (the `de1e3d1`
behavior).

## 5. Risks

1. **The assumption most likely to be wrong** is that a `0x4C` template's End
   of Time field state is native for a `0x4D` story.
   - **What supports it.** The locals, mode bytes, copies and tuples are equal
     between A9d (`0x49`) and `d13` (`0x4D`) apart from route residue and
     party-derived locals.
   - **What is unproven.** No converted `0x4D` End of Time save has been
     reloaded and played. P0c tests exactly this on native DS saves before
     any leg.
   - **The counter-dependent scripts.** Gaspar, the pillars and the Spekkio
     revisit all read the counter on load. Their behavior is the gate's check.
2. **O1's scope.** The override is the first story write that unlocks tech
   ownership. It is keyed on a typed code and the exact grant delta (G1, G2),
   and it rejects anything still preserved. A battle between the anchor and
   the return (including Spekkio's fight, if it moves TP) therefore blocks the
   hop: safe, but strict. Test 4 and N16 cover this.
3. **Robo's grant and the other parties.** Only {Crono, Marle, Lucca} was
   played. {Crono, Marle, Robo}, {Crono, Lucca, Robo} and `0x0E2&01` are
   banned until R3 records them.
4. **Unknown DS bytes kept from the template.** These are `0x2129` (meaning
   unknown), `0x2050` (also `2` on one world tile) and the copies (consumer not
   traced). They are safe only while the template stands at the same save
   point.
5. **Continuity.** 3a cannot chain into 2d. Even inside a merged 2e window,
   a 3a user reaches Medina only through the mixed field-template,
   world-source rule, which is still undecided. 3a's value is the field
   model and the boundary-keyed Spekkio unit that 2e reuses.
6. **Party order.** Any reorder between the ancestor and the source rejects
   (D3′ `roster`) in every crossing window. That is safe but unfriendly, and
   it is not addressed here.
7. **The prototype is not the code.** It ran on synthetic saves, and some
   texts are its own (W14's magic subject, the bans).

## 6. What blocks 3a

Met: P0 ran on October 2 (below) and the gate passed on October 3, 2026
([validation](../implementation/story-crossing-3a-validation.md)).

**A larger alternative.** The 2d gate's step 0 now holds `0x4D` world saves on
`0x1F2` on both platforms:
- SNES R2b `factory-done` and R2c `arris-done`;
- the DS N4 source.

A world-save Spekkio crossing (2e: `0x42`/`0x45` world → `0x4D` world) would
need no field machinery. It does need pre-Spekkio world saves at `0x42`/`0x45`,
which do not exist, and it carries the whole Factory, R-Series and End of Time
arrival delta. 3a stays the smaller step.

## Corrections to earlier records

- **Robo's Spekkio bit.** The [stage 2d plan](story-stage2d-plan.md) names
  `0x1E2&01` (and `0x1E2&07` in M1). The decoders give event `0x0E2`: the
  `0x80` flag in the opcode selects `0x1xx`, and it is clear here. The 2d
  gate's N5 recorded `0x0E2&01`.
- **SNES End of Time facing.** The
  [SNES campaign record](../implementation/native-campaign-snes.md#save-point-location-bytes)
  says byte 14 is equal "(`0x02`)" in the two End of Time reloads. Both saves
  hold facing `0x01`, and the runtime equals it.

## Limits

- **Synthetic controls.** Every control and leg ran on synthetic saves derived
  from `s10`, `s12` and `d13`, with history aligned by edits. None was played.
- **Native step.** One same-lineage native step (SNES `s10 → s12`). The DS
  unit is inferred from two lineages (A9d, `d13`) plus the identical scripts,
  until P0b records it.
- **Leg B's synthetic DS template** is a reverted `0x4D` save, so the
  prototype cannot speak to DS field state.
- **Producers** come from the ct021 decoders, which were not changed.
  Computed and engine accesses to `0x1CF`, `0x204A`, `0x2050` and `0x2129` were
  not traced.
- **Reload evidence** is boot captures. No converted End of Time save was
  played past boot except in the default-profile probe.
- **Map labels** come from the mcred location list and are navigation labels.


## DS probe result (October 2)

The gate's first action passed
([findings](../../data/story_stage3_ds_probe.json)). A native DS lineage from A9d
made a save-point save before the grant (D-4C′, counter `0x4C`, set by Spekkio's
first talk rather than by entering his room) and after it (D-4D′). Across the
grant no field byte changed: locals, mode bytes, world copies, all three tuples,
`0x1CF`/`0x1ED`/`0x197` and `0x2138` are identical, and both reloads regenerated
the tertiary tuple the same way native `d13` did. The differences are exactly the
3a writes (counter, `0x0E1&02`, `0x1E0`, tech counts, single masks, next-tech TP,
DS registry) plus checksum, save count and play time. One unplanned DS-only byte
changed: `0x20B6` (music-request history) `1D → 3D`. It is play history, not field
state ([DS-only state](ds-only-state.md)); a 3a output keeps the template's value,
which is a reported DS-only loss rather than a correctness risk.
