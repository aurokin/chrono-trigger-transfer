# Native DS campaign: Guardia prison to the Denadoro Silver Earring — September 30 – October 1, 2026

[Evidence guide](evidence-guide.md) · [Runtime harness](runtime-harness.md) · [Reload checker](runtime-reload-validation.md) · [SNES campaign](native-campaign-snes.md)

One agent played the US DS ROM on melonDS DS natively, starting from the
prison save after the parcel. It finished at the Silver Earring chest on the
Denadoro North Face (map `0x090`, tile (50,58)). It used ordinary input only,
through the [runtime harness](runtime-harness.md) on port 55396:

- no cheats, savestates, fast forward, or memory or save writes;
- Battle Mode was already Wait on the start save.

Every story boundary and every pre-boss stop was:

1. saved in game;
2. frozen with `rt freeze`;
3. reloaded into a new process with `rt reload`.

The [route record](../../data/native_campaign_ds_runtime_validation.json)
lists every hash, story counter, level, location, reload session, failed
attempt, RAM address and tool. The
[reload manifest](../../data/native_campaign_ds_reload_cases.json) has 15
cases, one per frozen save, each from the first reload of that save. The
[report](../../data/native_campaign_ds_reload_validation.json) passes:

- 137 of 165 regions are exact.
- The 15 character regions keep the eight opaque triples. These are copied
  exactly from the [KO growth manifest](../../data/ko_growth_reload_cases.json).
- 13 regions in eight save-point cases differ, as described under
  [Save-point reload differences](#save-point-reload-differences).

## Boundaries and pre-boss saves

All saves use slot 1. Paths are under
`local-data/runtime-probe/campaign-denadoro-20260930/ds-agent/`. The story
counter is events byte 0. It has the same values as SNES `7F0000`.

| Boundary | Save | Count | Story counter | Party levels | Reload |
|---|---|---|---|---|---|
| Pre-boss: Dragon Tank | `d02/frozen/office.sav` | 15 | `0x2E` | Crono 5, Lucca 5 | d03: save-point differences |
| Pre-boss: Dragon Tank after grinding | `d04/frozen/office-l6.sav` | 16 | `0x2E` | Crono 6, Lucca 6 | d05: save-point differences |
| 1. Prison escape, 2300 world | `d05/frozen/escape-2300.sav` | 17 | `0x33` | Crono 6, Lucca 6, Marle 5 | d06: exact |
| Pre-boss: Guardian | `d06/frozen/arris-pre-guardian.sav` | 18 | `0x34` | 7 / 7 / 6 | d07: save-point differences |
| Pre-boss: Guardian, second try | `d08/frozen/arris-pre-guardian2.sav` | 19 | `0x34` | 7 / 7 / 6 | d09: save-point differences |
| 2. Arris Dome, Bike Key | `d09/frozen/arris-bikekey.sav` | 20 | `0x37` | 8 / 8 / 8 | d10: exact |
| 3. Robo joined | `d10/frozen/robo-joined.sav` | 21 | `0x3C` | Crono 9, Robo 10, Marle 8 | d11: exact |
| Pre-boss: Factory B1 | `d11/frozen/factory-b1.sav` | 22 | `0x3C` | 9 / 10 / 8 | d12: save-point differences |
| Pre-boss: Factory B1 after grinding | `d12/frozen/factory-pre-core.sav` | 23 | `0x3C` | 12 / 13 / 12 | d13: save-point differences |
| 4. R-Series, Spekkio magic | `d13/frozen/eot-magic.sav` | 24 | `0x4D` | Crono 12, Marle 12, Lucca 12 | d14: save-point differences |
| Pre-boss: Heckran | `d16/frozen/heckran-pre.sav` | 25 | `0x4E` | 13 / 12 / 12 | d17: save-point differences |
| 5. Heckran | `d19/frozen/heckran-done.sav` | 26 | `0x51` | 13 / 13 / 12 | d20: exact |
| Pre-boss: Zenan Bridge | `d20/frozen/zenan-pre.sav` | 27 | `0x57` | 13 / 13 / 12 | d21: exact |
| 6. Zenan Bridge and Zombor | `d21/frozen/zombor-done.sav` | 28 | `0x5A` | 13 / 13 / 12 | d22: exact |
| 7. Silver Earring | `d22/frozen/silver-earring.sav` | 29 | `0x5D` | 14 / 14 / 13 | d23: exact |

"Exact" here means every region is exact except the eight character triples.
All boundary saves except boundary 4 were made from the world-map menu.
Boundary 4 was made at the End of Time save point.

The earring changed events byte 7 from `0x00` to `0x04` between the d22
captures `before-earring` and `after-earring`. This is the same bit as on
SNES.

## Save-point reload differences

Every reload of a save made at a save point shows extra differences beyond the
eight character triples, and every world-menu save reloads exactly. The
differences are in the third location tuple. Some cases also differ in script
locals, and one in events.

| Case | Region: offset saved→runtime |
|---|---|
| office | locals 22: 1→0; location_tertiary 2: 10→13, 3: 21→10, 4: 10→0 |
| office-l6 | locals 22: 1→0; location_tertiary 2: 10→13, 3: 21→10, 4: 10→3 |
| arris-pre-guardian | events 463: 128→0; locals 510: 3→0; location_tertiary 2: 50→38, 3: 29→10, 4: 4→1 |
| arris-pre-guardian2 | locals 510: 3→0; location_tertiary 2: 50→38, 3: 29→9, 4: 4→1 |
| factory-b1, factory-pre-core | location_tertiary 3: 17→22 |
| eot-magic (boundary 4) | location_tertiary 2: 31→24, 3: 16→22, 4: 1→2 |
| heckran-pre | location_tertiary 2: 5→22, 3: 48→37 |

The runtime tertiary values are the save-point tile and facing. The saved
bytes keep the entry tuple.

- **Office matches SNES.** The office triples 10,21,10 → 13,10,3 match the
  SNES case `native-campaign-snes-pre-boss-office-l7`, at bytes 12–14 there.
- **No exact precedent.** No reviewed manifest declares these exact DS triples.
  [Early-arc](../../data/early_arc_reload_cases.json) and
  [SNES campaign](../../data/native_campaign_snes_reload_cases.json) cases
  declare save-point tertiary and locals triples of their own.
- **How they are declared.** Each case therefore declares its own exact bytes.
  Its evidence `limits` field says they are fixture-specific observations, not
  normalization rules. No masks are used.
- **Open finding.** These triples are recorded observations, not an accepted
  rule. Events byte 463 in the first Arris reload has no DS precedent. The
  second Arris reload does not repeat it. No converter ownership changes.

## Failed attempts

Each failed or abandoned session was stopped. The next session reloaded the
last frozen save, or the start save for d01.

| Session | Attempt | Outcome |
|---|---|---|
| d01 | Sentry battle on prison R2 at L5 | Lost: the party was wiped. Nothing was frozen |
| d03 | Dragon Tank at L5 | Abandoned with the head at 287 of 600 HP. A heal went into Tech, because the command cursor is per member |
| d07 | Guardian at L7 | Lost: items were spent early, then the revived Bits wiped the party |
| d13 | Spekkio | Extra A presses accepted his optional fight. It was lost harmlessly, with no game over, and magic was kept |
| d14 | Heckran | Lost at 753 of 2,100 HP: a counter hit while Crono attacked physically during the stance |
| d15 | Heckran | Lost at 1,219 of 2,100 HP: the fight triggered before the save point was reached |
| d17 | Heckran | Lost at 935 of 2,100 HP: the stance message widths were uncalibrated |
| d18 | Heckran | Lost at 298 of 2,100 HP: Water II outpaced Marle's Aura |

Heckran was won in d19 by `heck.py`. It reads the counter stance from the
top-screen message width: 207 means on and 151 means off. Marle Auras the low
members, and Crono uses Aura Whirl when someone is low. Zombor was won on the
first try by `zom.py`, using Lightning and Fire on the lower half (slot 3) and
then physical attacks on the upper half (slot 9).

## Exact inputs for the hard spots

### 600 A.D. Jerky chain

- **Cook.** Talk to him in the lower kitchen of `0x07B`, at about (12,29). He
  is the Master of Kitchens, a moving NPC.
- **Leaving the kitchen.** Use the corridor at x = 3 (y 20–28) to reach
  `0x078`. The kitchen staff block the direct path.
- **Jerky.** Walk west through the entrance hall. At x = 42 (y ≈ 53) the cook
  calls "Wait!" and hands over the Jerky.
- **Getting south.** Cross Guardia Forest `0x077` to reach the south, using
  exit (20,47). From the world map the castle is boxed in.

### Zenan Bridge commander (`0x087`)

- **Entry.** Press A at world tile (31,57).
- **Where he stands.** The commander is actor 13 at (56.5,10).
- **Talking.** Stand at (57.9,9.9), face left and press A, then answer Yes.
  Talk again and answer Yes to get the Golden Helm.
- **Getting past.** He blocks the bridge. Walk around him via (57.5,11.5),
  then (57.5,8.8), then (53,8.8).

### Denadoro North Face current (`0x090`)

- **Drop.** Use harness nav (`rt nav`) to (52,20). The current takes the
  leader to about (51.8,31.5).
- **Ride.** Hold left for four 20-frame presses. The leader lands at
  (49.98,49.18), the same landing as SNES.
- **Chest.** Run `rt nav 50 58 --adjacent` to reach (51.5,58.6), then press
  left and A.

## Harness and tool caveats

- **Battle Item menu blank.** In these saves the battle Item list renders
  blank and A does nothing. Healing used Marle's Aura and field-menu items.
  The field Items grid starts at index 0 each time it opens, but the target
  portrait cursor is remembered between uses.
- **`goto.py` leader.** The greedy mover locked onto an enemy actor on
  Denadoro Entrance, where the leader was actor 2. Harness nav was used there.
- **X during fade.** The field menu ignores X during the menu-close fade.
  Wait about 150 frames after closing a menu before opening it again.
- **Tech cursor memory.** The battle tech list cursor is remembered, and up
  does not wrap. The driver presses up seven times, then down to the index.
- **Denadoro current.** `rt nav` reaches the drop tile but does not model the
  current. Holding left after the drop was manual input.
