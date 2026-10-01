# Native SNES campaign: Guardia prison to the Denadoro Silver Earring — September 30 – October 1, 2026

[Evidence guide](evidence-guide.md) · [Runtime harness](runtime-harness.md) · [Reload checker](runtime-reload-validation.md)

One agent played the US SNES ROM natively from the Supervisor's Office save
(save count 15, Crono and Lucca at level 6) to the Silver Earring chest on the
Denadoro North Face (map `0x090`, tile (50,58)). It used ordinary input only,
through the [runtime harness](runtime-harness.md) on port 55397:

- no cheats, savestates, fast forward, or memory or save writes;
- Battle Mode was already Wait on the start save.

Every story boundary and every pre-boss stop was:

1. saved in game;
2. frozen with `rt freeze`;
3. reloaded into a new process with `rt reload`.

The [route record](../../data/native_campaign_snes_runtime_validation.json)
lists every hash, story counter, level, location, reload session, failed
attempt, RAM address and tool. The
[reload manifest](../../data/native_campaign_snes_reload_cases.json) has 14
cases. The [report](../../data/native_campaign_snes_reload_validation.json)
passes, and 131 of 140 regions are exact. The remaining nine are location
regions, covered under [Save-point location bytes](#save-point-location-bytes).

## Boundaries and pre-boss saves

All saves use slot 1. Paths are under
`local-data/runtime-probe/campaign-denadoro-20260930/snes-agent/`.

| Boundary | Save | Count | Story counter `7F0000` | Party levels | Reload |
|---|---|---|---|---|---|
| Pre-boss: Dragon Tank | `s02/frozen/office-l7.srm` | 16 | `0x2E` | Crono 7, Lucca 7 | s03: location bytes 12–14 differ |
| 1. Prison escape, 2300 world | `s03/frozen/future-arrival.srm` | 17 | `0x33` | Crono 7, Lucca 7, Marle 6 | s04: exact |
| Pre-boss: Guardian | `s04/frozen/arris-pre-guardian.srm` | 18 | `0x34` | 7 / 7 / 7 | s05: location bytes 12–14 differ |
| 2. Arris Dome, Bike Key | `s05/frozen/arris-bikekey.srm` | 19 | `0x37` | 9 / 8 / 9 | s06: location bytes 12–14 differ |
| 3. Robo joined | `s06/frozen/robo-joined.srm` | 20 | `0x3C` | Crono 9, Robo 10, Lucca 9 | s07: exact |
| Pre-boss: Factory B1 | `s07/frozen/factory-b1.srm` | 21 | `0x3C` | 10 / 11 / 10 | s08: location bytes 12–14 differ |
| Pre-boss: Factory B1 after grinding | `s09/frozen/factory-b1-l13.srm` | 22 | `0x3C` | 13 / 13 / 13 | s10: location bytes 12–14 differ |
| Superseded: no magic yet | `s10/frozen/end-of-time-magic.srm` | 23 | `0x4C` | 13 / 12 / 13 | s11: location bytes 12–13 differ |
| 4. R-Series, Spekkio magic | `s12/frozen/end-of-time-spekkio.srm` | 24 | `0x4D` | Crono 13, Marle 12, Lucca 13 | s13: location bytes 12–13 differ |
| Pre-boss: Heckran | `s13/frozen/heckran-pre.srm` | 25 | `0x4E` | 14 / 13 / 14 | s14: location bytes 12–14 differ |
| 5. Heckran | `s15/frozen/heckran-done.srm` | 26 | `0x51` | 14 / 13 / 14 | s16: exact |
| Pre-boss: Zenan Bridge | `s16/frozen/zenan-pre.srm` | 27 | `0x57` | 14 / 13 / 14 | s17: exact |
| 6. Zenan Bridge and Zombor | `s17/frozen/zombor-done.srm` | 28 | `0x5A` | 14 / 14 / 14 | s18: exact |
| 7. Silver Earring | `s19/frozen/silver-earring.srm` | 29 | `0x5D` | 15 / 14 / 15 | s20: location bytes 12–14 differ |

The goal save was made at the Denadoro West Face save point (`0x095`). The
earring is item `0xA0` in the inventory. Events byte 7 changed
`0x00 → 0x04` between the s19 captures `before-earring` and
`after-earring`. That is chest index 50, the bit recorded in the route plan.

## Save-point location bytes

The location region differs in bytes 12–14, the third location tuple, in every
reload of a save made at a save point. Saves made from the world menu reload
exactly. The runtime values are the save-point tile and facing. For example,
Arris saves 50,29,4 and reloads 38,9,2; the save point is (38,9). The saved
bytes keep the entry tuple.

The manifest declares these differences as exact per-case triples. It follows
the precedent in [early-arc reloads](../../data/early_arc_reload_cases.json),
case `early-arc-native-snes-hq-arrival`: a Cathedral save-point save whose
reload differs in location bytes 12–14. That control notes that "the exact
triples remain fixture-specific observations, not normalization rules".

- **Open finding.** These triples are recorded observations, not an accepted
  rule. The [story-history gate](story-history-validation.md) excluded its
  save-point reload instead of declaring it. No converter ownership changes.
- **Byte 14 equal.** In the two End of Time cases, byte 14 is equal (`0x02`),
  so only bytes 12–13 are declared.

## Failed attempts

Each failed or abandoned session was stopped. The next session reloaded the
last frozen save.

| Session | Attempt | Outcome |
|---|---|---|
| s01 | Lode Sword detour | Abandoned: the `0x047` cell gates are barred |
| s01 | Dragon Tank at L6 | Lost: Mid Tonics ran out, and the menu-row detection was miscalibrated |
| s08 | R-Series at L11 | Lost: only Crono and Lucca could fight, because the first answer at Proto Dome left Marle behind. Reloaded, then ground to L13 |
| s11 | Spekkio | Magic was missing because the laps weren't done. After the laps, an extra A press accepted Spekkio's optional fight, and the party was wiped |
| s14 | Heckran | Lost with Heckran at 67 of 2,100 HP: the heal threshold was too low |
| s18 | Denadoro Lower East Face | Abandoned: target and heal loops spent every Mid Tonic and Revive. The party fled |

## Exact inputs for the hard spots

### Arris rafters rat (`0x0DD`)

- **What to catch.** The rat has to be caught while it is running. A parked
  rat is hidden and ignores A.
- **Approach.** Enter from the bottom, from `0x0D8`. That wakes rat B (slot 26).
- **Chase.** Re-plan every 2 frames. Hold the direction with B (dash), and tap
  A on alternate frames. This catches it on row 20, where it slows down.
  The tool is `chase3.py`.
- **Result.** "Got it!" sets `7F00EC` bit `0x40`.

### Arris console (`0x0D8`)

- **Which console.** Use the right-hand console. Stand at tile (41,37) and face
  up.
- **Input.** Hold L+R, tap A, then keep holding L+R for a few frames:
  `l+r:20 l+r+a:4 l+r:30`.
- **Result.** The right door opens and `7F00A4` bit `0x40` is set. The left
  console toggles a different door.

### Factory

- **B1 hatch.** Press A on the console at (28.5,5) from y < 6.75.
- **B2 Robo console.** Face up from (22,46) with Robo in the party. Robo walks
  to the console, and a five-enemy battle follows. This sets `7F0058` bit 0.
- **B3 wall.** The wall at x = 46 opens when B3 is next loaded.
- **B3 password.**
  1. Stand at (44.5,22.2), face up and press A.
  2. Wait for the "Enter password" text, then press A to close it.
  3. Tap X, A, B, Y for 2–3 frames each, at least 30 frames apart. Each step
     sets `7F0212`, `7F0214`, `7F0216` or `7F0218` to 1. The tool is `pw.py`.
  4. Success sets `7F01D0` bit 0.
- **Generator.** The switch is at (51.5,9). Face it from below.

### Spekkio laps (`0x1D1`)

- **Checkpoints.** Walk clockwise through five exact points in leader
  coordinates:
  - S (5.5,14);
  - A (1.5,13);
  - B (5.5,4);
  - C (13.5,8);
  - D (9.5,16).
- **Count.** The order is S, then A-B-C-D-S three times. Counters
  `7F0212`–`7F021A` track the checkpoints, and `7F021C` reaches 3 after the
  third lap.
- **Talk.** Face Spekkio and press A. Talking early resets the counters.
- **Fight prompt.** Answer the "try it out?" prompt with No: press down, then A.
- **Result.** The story counter becomes `0x4D`.

### End of Time pillars (`0x1D0`)

- **How to enter.** Stand on one exact tile, press A, and choose Yes.
- **Tiles used.**
  - Medina is at (14,8). It needs story counter ≥ `0x4D`.
  - Truce Canyon is at (12,7). It needs `7F00A6` bit 0, which the Leene telepod
    gate sets.

### 600 A.D. Jerky chain

- **Cook.** He is a moving NPC, slot 20 in `0x07B`. `talk.py` follows him.
- **Jerky.** It is handed over when the leader reaches column x = 42 in throne
  room `0x078`.
- **Knight Captain.** Answering Yes sets story counter `0x57`. Talking to him
  again gives the Gold Helm.

## Harness limits hit

- **Water currents.** `rt nav` and `rt route` don't model them, and the paths
  through the Heckran underground river and the Denadoro falls needed manual
  dashed input.
- **Denadoro falls.** Walking into the North Face pool rides the main fall to
  about (50,49). From there the earring was reached on foot.
- **Stale battle records.** `7E5E2D` battle records stay populated after a
  battle ends. HP-based in-battle checks can then misfire, and a battle could be
  reported as "no-menu" after it had already been won.
- **Battle menus.** In Wait mode, time still runs while the command list is
  open. It stops inside the Item and Tech lists. The battle item list keeps its
  scroll position between openings, so the driver scrolls to the top first.
