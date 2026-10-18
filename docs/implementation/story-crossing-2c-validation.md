# Story crossing stage 2c: gameplay gate — October 1, 2026

[Evidence guide](evidence-guide.md) · [Stage 2c plan](../research/story-stage2c-plan.md#3-gameplay-gate-2c) · [Operator guide](operator-guide.md#stage-2d-window-medina-to-zombor) · [Stage 2a gate](story-crossing-validation.md)

Status: the story-crossing profiles were retired on October 17, 2026 and replaced by the
campaign profiles (M7). This record stands as history.

The gate passed for Legs A and C and for every reachable control, with two
amendments and one blocked half-leg:

- **Step 0** needed an amendment: no SNES detour can join the native DS save
  `d19`, so both platforms were brought to a new aligned pair.
- **Leg A** played the era change on DS (`51 → 57`), returned it to SNES, then
  played `57 → 5A` on SNES and returned it to DS.
- **Leg C** returned `51 → 5A` in one conversion.
- **Leg B** returned the era change onto DS and passed every era check there.
  Its DS `57 → 5A` play was blocked at Zombor after six attempts.
- **P1** confirmed the DS battle writer of `0x1EC` both ways. Its played
  conversion with `0x1EC = 01` was not reachable by ordinary play.

Each return wrote exactly the declared bytes and no key. All era-change checks
passed on the platform that received the era change. The continuation hops wrote
an empty story delta. All 13 reachable controls exited with status 2, wrote no
output and named the plan's reason. No converter code or write ownership
changed.

The [route record](../../data/story_crossing_2c_runtime_validation.json) lists
every hash, step, control, plan miss and failed attempt. All runtime work used the
[runtime harness](runtime-harness.md) from a shell, with ordinary input only.

## Declared before play

The `declarations.log` in the block directory holds the plan's expectations,
written before any session or conversion, and each later amendment, written
before the step it covers.

- **Inputs.** The plan's nine saves, copied read-only, with matching hashes.
- **Battle Mode.** Wait. The SNES settings bytes read `80 A0 01`. The DS setting
  is template-owned and was not reopened.
- **Harness.** Master moved from `3d81646` to `0d6660a` (step-start rows) and
  `3d1b2a0` (a session may only drive its own process) during the block.

## Step 0: the aligned Heckran pair (amended)

The plan's join against `d19` is unreachable. Every walk through the Proto Dome
Portal corridor (`0xE3`) after the story scene increments event `0x14C`:

- script `0x15c` object 13 counts touches, saturating at `0x10`;
- the 2300 A.D. pillar lands in that room, so every route to the Factory and
  Arris Dome crosses it;
- `d19` holds `00`, and `0x14C` is not a history entry, so A1 rejects.

A second opinion recommended amendment A0 over the long fallback, whose
condition (R2 failing) did not hold. **A0:** both platforms saturate `0x14C` at
`0x10`, and a native DS replay from `d16` becomes the DS anchor `D-Heck2`.

| Platform | Route | Result |
|---|---|---|
| SNES | R1/R2 replay to the Crane Room. Chests 128 and 129 (`0xE9`). The crane console (letters X, A: `0x058&20`). Chest 130 (`0xEA`), chests 147 and 148 (`0x103`). Lab 32 on foot to Arris Dome, left console (`0x0A4` 61→41), and back. Corridor to `0x14C = 10`. End of Time, Medina, the river reversed by hand. Heckran won on the second attempt | `S-Heck-aligned`: (`0x1F0`,46,53,2), save count 28 |
| DS | From `d16`: the river, the wardrobe, the End of Time, the Proto Dome pillar, the corridor to `0x14C = 10`, back. Heckran won on the first attempt | `D-Heck2`: (`0x1F0`,46,53,2), save count 27 |

**Acceptance:**

- `S-Heck-aligned` and `D-Heck2` differ only at `0x051`/`0x054`/`0x055` and
  `0x166..0x16C`.
- `D-Heck2` differs from `d19` only at `0x14C` (`10` against `00`).
- `0x058` is `25` on both, so `&18` is clear.
- The crossing anchors pass both ways with W1 only.

`S-Heck-aligned-all` was made with world-menu saves to slots 2, 3 and 1.

**Heckran on SNES** needed a stance-aware driver (`heck_snes.py`). It reads the
top message: "Go ahead! Try and attack...!" starts the counter stance, and
"Brief counterattack break." ends it.

## Leg A: DS plays 51 → 57, then SNES plays 57 → 5A

| Step | Result |
|---|---|
| Anchor `S-Heck-aligned` → `D-Heck2` | W1 only. Output events equal `D-Heck2`'s |
| DS play | Described below the table |
| A3: return onto `S-Heck-aligned-all` | Writes `0x000` 51→57, `0x0A6` 00→01, `0x0A9` 00→1E, `0x19A` 40→41 and the three tuples, primary (`0x1F1`,31,56). Slots 2 and 3 are unchanged. No key write and no stripped loss. The stage warning lists the three bans |
| A4: SNES checks | All era-change checks pass. Described below |
| A5: SNES play | Ozzie's waves, then Zombor, then the west exit to (31,65) |
| A6: return onto the DS `0x57` save | Writes `0x000` 57→5A, `0x19A` 41→47, the tuples and `0x2052..0x2055` = (248, 520) |
| A7: DS checks | The party stood on (31,65). Crossing the bridge from the west started no battle and no Zombor |

**DS play.**

1. The Telepod Exhibit gate (A facing the gate) leads to the End of Time, where
   `0x0A6&01` is set.
2. The Truce Canyon pillar sets `0x54` on arrival. A world save was kept (N3).
3. The commander's first talk set `&04`.
4. The castle entry scene set `&02`, the chef's dialogue `&08`, and the x = 42
   "Wait!" scene gave the Jerky. `&10` was set on leaving the castle. A world save
   holding the Jerky was kept.
5. "Give him the food?" Yes removed the Jerky. The next talk played the
   commander's scene and set `0x57`.
6. "Might you lend your blade…?" No, then a world save before the helm (N13).
7. "Might you lend your blade…?" Yes (`0x19A&01`), the east exit, and a world
   save at (31,56).

**SNES era-change checks (A4).**

1. **Position.** The reload stood on (31,56) on the 600 A.D. world. In and out of
   the bridge landed on (31,56).
2. **File-select text.** The SNES slot reads "The Hero Appears" and
   "Middle Ages". The DS source reads the same.
3. **Music.** SNES RAM `$29AE` stayed `43` after the reload. Audio cannot be
   heard through the harness.
4. **DS minimap.** This check applies to the DS output only.
5. **Forest and castle.** Guardia Forest was walked through, and the castle had
   no "Halt!" scene.
6. **Re-save diff.** `0x5AE`/`0x589` read `43/93` until a field was visited and
   `45/00` after it. That equals the native SNES `0x57` save made after leaving
   the bridge. `S-Zenan`'s `02/00` follows its Truce Inn visit, since `0x5AE` is
   the last field's song.

**Castle and captain.**

- The chef said only "Hey, hey, come on now!!".
- Walking past x = 42 gave no "Wait!" and no Jerky.
- The key items hold no Jerky, and the bag holds the Gold Helm.
- The captain said his line after the helm: "Magus's troops are highly
  trained…". There was no Jerky prompt.

## Leg B: SNES plays 51 → 57; DS 57 → 5A blocked

| Step | Result |
|---|---|
| Anchor `D-Heck2` → `S-Heck-aligned-all` | W1 only |
| SNES play | The same route. A pre-helm copy was not kept: the A presses that closed the captain's text accepted the helm |
| B3: return onto `D-Heck2` | Writes `0x000` 51→57, `0x0A6`, `0x0A9`, `0x19A` and the tuples, plus `0x2052..0x2055` = (248, 448). This is the era change written onto DS |
| B4: DS checks | All era-change checks pass. Described below |
| B5: DS `57 → 5A` | **Blocked at Zombor.** Described below |
| B6 and continuation | Not run |

**DS era-change checks (B4).**

1. **Position.** The reload stood on (31,56), and the world copies matched. In
   and out of the bridge landed on (31,56).
2. **File-select text.** The DS slot reads "The Hero Appears" and
   "Middle Ages". The SNES source reads the same.
3. **Music.** The world-struct copy in RAM kept the template's `1E` after the
   reload. The immediate game-written save holds `0x2082 = 02`, the native
   600 A.D. value, so the live song byte had been replaced.
4. **Minimap.** It shows the 600 A.D. continent on the world map, the Zenan
   Bridge in the first field, and the forest in the forest.
5. **Forest, castle and captain.** No "Halt!" scene, no second Jerky, no Jerky in
   the key items. The captain said his line after the helm. The DS chef check
   was not completed: the attempts reached other kitchen NPCs.
6. **Re-save diff.** The era-check save holds `0xD58 45`, `0x2082 02`,
   `0xD42 00` and area registry `0x209F 07`. These equal `D-Zenan` and the
   native DS `0x57` save. The minimap differs in 15 bytes from `D-Zenan` and in 2
   from the native save, which is discovery history. The locals differ at `0x28`
   and `0x3E`, which is transient.

**Zombor (B5).** Six attempts on the `D-Heck2` lineage all failed:

- `zom.py` twice. A deterministic replay reproduced the first loss exactly.
- `zom2.py`, which held the lower half back until everyone was healthy.
- A `zom3.py` run, abandoned because the DS battle Item list is blank.
- A scripted crossing that was wiped in the second wave.
- `zom.py` again with the Golden Helm equipped.

The party's levels and equipment match the native DS winner. Its win was not
reproduced.

## Leg C: one 51 → 5A conversion

**Amendment A1.** `LC1-anchor.sav` and its sidecar are byte-identical to A1's.
Leg A's DS play to the `0x57` save is therefore also the first half of the
Leg C lineage. A fresh branch then crossed the bridge, with no conversion in
between.

| Step | Result |
|---|---|
| LC2: DS play | Field Aura and Ethers. The waves and Ozzie, then Zombor won with `zom.py`. A world save at (31,65) |
| LC3: return onto `S-Heck-aligned-all` | Writes exactly `0x000` 51→5A, `0x0A6` 00→01, `0x0A9` 00→1E, `0x19A` 40→47 and the tuples, primary (`0x1F1`,31,65) |
| C4: SNES checks | Described below |

**SNES checks (C4).** These use `S-Zombor` as the reference.

- **Position.** The reload stood on (31,65). In and out from the west landed on
  (31,65).
- **File-select text.** It reads "Middle Ages" on both platforms.
- **Bridge.** Crossing west to east started no battle and no Zombor.
- **Captain.** He said his line after Zombor: "Thanks to Sir [Crono], we held
  the bridge!…".
- **Forest and castle.** As in Leg A.
- **Re-save diff.** `0x5AE`/`0x589` read `0C/00`, and `S-Zombor` reads `02/00`.
  The song byte follows the route; `0x589` was cleared as natively.

## Continuation

| Hop | Result |
|---|---|
| K1: Leg A's DS lineage after two canyon battles, DS → SNES onto the A5 source | Empty delta: 0 event bytes, tuples only |
| K2: immediate save of K1, SNES → DS | Empty delta |
| K5: Leg C's SNES lineage after one canyon battle, SNES → DS onto the LC2 source | Empty delta |
| K6: immediate save of K5, DS → SNES | Empty delta |

At every hop, the output story record equals the source's except
`0x051`/`0x054`/`0x055` and the inn tuple.

## P1: the S0 control

The watch was the DS events base plus `0x1EC`, on a copy of Leg A's DS `0x57`
source.

| Moment | Value |
|---|---|
| Before Spekkio | `00` |
| Spekkio's fight, accepted and lost by idling | `01` |
| The next battle, an escaped canyon ambush | `00` |
| A won canyon battle, before and after | `00` |

The DS battle code writes the byte at runtime, as the plan inferred. Step 4 could
not be played: the only gate back to 600 A.D. leads through Truce Canyon, whose
walk to the exit forces an ambush, and any battle rewrites `00`. The resulting
`0x57` world save (`0x1EC = 00`) converted and passed as an ordinary return. The
S0 exclusion stays covered by its unit tests.

## Negative controls

Each control exited with status 2, wrote no output and named the reason.

| # | Source | Reported reason |
|---|---|---|
| N1 | Crossing anchor S-HeckPre onto D-HeckPre | G3 world-save test; W2 "counter 0x4E on map 0x031" |
| N2 | Played: the Leg A SNES `0x5A` save, the Denadoro Entrance Tata scene (`0x5D`), a world save | W2 "counter 0x5D on map 0x1F1" (D5 and L1 join) |
| N3 | Played: the DS `0x54` world save | W2 "counter 0x54 on map 0x1F1" |
| N3b | Played: the DS world save holding the Jerky | W2, W10 "source holds the Jerky", W6 |
| N4 | The DS `0x57` source with the A1 sidecar onto a SNES `0x57` save that descends from A3 | D2 fork, plus D7 and W8 |
| N5 | S-Heck-aligned with the A3 sidecar | C2 "timer is 17653, below the exported 18502" |
| N6 | Synthetic: a DS `0x5A` save with `0x19A = 45` | W11 "0x19A&07 is 0x05 at counter 0x5A" (D5, D6) |
| N7 | Synthetic: `0x2138 = 06` | W3 only |
| N8 | The K1 pair onto the A5 source plus one battle and a save | D2 fork, plus W8 |
| N9 | Played: chest 31 opened on SNES | "not supported in the 2c window: chest 31 (0x004&80)" |
| N10 | Played: a Truce Inn rest on SNES | "not supported in the 2c window: an inn rest (0x166)" |
| N11 | The A3 pair with the stage 1a profile | D3 "outside stage 1a" |
| N12 | The B3 pair without a sidecar | A1 "not a first-hop pair" |
| N13 | Played: the DS `0x57` save before the helm | "not supported in the 2c window: the Gold Helm was not taken" (sole reason) |
| N14 | Dropped by the plan | `test_story_crossing.py` unit test 2 |

## Plan misses

- **Step 0.** No detour can join `d19`, because of the `0x14C` corridor counter
  (amendment A0). The route also met:
  - conveyor rooms with Proto 3 grab battles, whose `0x05C` bits are transient;
  - the crane console's letter codes (X, A sets `0x058&20`; B, B would set
    `&40`);
  - a Medina Market that refuses to sell at this point.
- **Jerky chain order.** The telepod gate leads to the End of Time, where
  `0x0A6&01` is set. `&10` is set when leaving the castle. `0x57` is set on the
  talk after "Give him the food? Yes".
- **Bridge order.** `0x5A` is set when Zombor appears, after the Deceased waves
  and Ozzie, not before the fights. The values at the save boundaries match
  W11's pins.
- **P1 step 4** is unreachable by ordinary play.

## Failed attempts and deviations

- **S0a.** Abandoned after the crane B, B code set `0x058&40`. It continued as
  unsaved scouting.
- **S0b.** The R1 replay itself bumped `0x14C`. This led to A0.
- **Heckran (SNES).** The first attempt was lost.
- **Saves and routes.**
  - A world save right after an arrival made no save.
  - An SNES route loop had to be stopped.
  - The first N2 session was stopped without saving.
- **Port incident.** `ds-B4c` was left running when `ds-P1a` launched. The launch
  was refused, but chained commands drove `ds-B4c`'s game. No save happened, and
  neither session is used after that point. Harness `3d1b2a0` now refuses this.
- **Deleted directory.** The directory of a refused reload, `ds-B5a`'s first
  attempt, was deleted. This broke the preservation rule. It is disclosed in the
  log.
- **Leg B Zombor.** Six attempts, as above.
- **Folder collision.** The continuation and the Leg C anchor shared
  `conversions/C1`. The files were moved to `K1`, and the anchor was re-run into
  `LC1`, byte-identical.
- **Deviations.** A0, A1, Leg B incomplete, and P1 without its played `01`
  conversion.

## Checks

- **Transport.** [Transport cases](../../data/archive/story_crossing_2c_transport_cases.json)
  holds 12 cases:
  - 3 anchors;
  - 4 played returns;
  - P1's return;
  - 4 continuation hops.

  Each return declares its sidecar. All pass.
- **Reloads.** The [reload manifest](../../data/story_crossing_2c_reload_cases.json)
  holds 58 cases, and all [pass](../../data/story_crossing_2c_reload_validation.json).
  - 574 of 609 regions are exact.
  - The 29 DS character regions differ only by the eight triples copied from
    [the stage 2a manifest](../../data/story_crossing_reload_cases.json).
  - Six reloads of save-point saves declare exact per-case location triples, as
    in the [native SNES campaign](../../data/native_campaign_snes_reload_cases.json).
- **Release check.** `release_check` passes: 51 manifests and 721 cases.

## Limits

- **Leg B is incomplete.** DS `57 → 5A` and the DS → SNES return of it were not
  played. Leg A covers `57 → 5A` played on SNES and returned to DS. Leg C covers
  a DS-played `5A` returned to SNES in one hop.
- **Audio** was never heard. The music check rests on RAM and save bytes.
- **The DS chef check** in B4 was not completed.
- **Local data.** Raw saves, captures and screenshots remain ignored under
  `local-data/runtime-probe/story-crossing-2c-20261001/`.
