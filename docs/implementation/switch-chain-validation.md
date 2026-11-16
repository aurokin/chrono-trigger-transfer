> Historical record: `source_inventory` profiles were retired on November 15, 2026; the campaign profiles supersede them.

# Switch chain: six consecutive platform switches — September 30, 2026

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This bounded block passed. It is the project's first repeated-switch chain.
Every earlier block made one conversion and one return. Here one save made six
consecutive conversions, alternating platforms:
SNES → DS → SNES → DS → SNES → DS → SNES. Each conversion read the previous
leg's actual game-written, frozen save. Each leg then made a normal save, a
short play segment and a second normal save, on native controls. No player
state drifted across a conversion. Every difference from the declared ledger
came from play itself: battle damage and one wrong growth prediction. No
converter code or write ownership changed. The
[route record](../../data/switch_chain_runtime_validation.json) lists every
leg, hash, drift result and failed attempt. All runtime work used the
[runtime harness](runtime-harness.md) from a shell.

**Assumption.** The request listed six legs as "SNES → DS → SNES → DS → SNES →
DS" and also said every leg starts with a conversion. This block reads the list
as each leg's source platform. The six legs were therefore played on DS, SNES,
DS, SNES, DS and SNES.

## Declared before play

The [static contract](../../data/switch_chain_static_evidence.json) was written
before any conversion. The `declarations.log` in the block directory records
its hash and each leg's declaration.

- **Start and templates.** The start is the native SNES 2300 A.D. world save
  (save count 17), copied from the [2300 A.D. arrival](future-arrival-validation.md)
  block. The DS template is always that block's native DS save. The SNES
  template is its all-slot template, reused unchanged.
- **Conversions.** Each conversion uses `uv run ct-convert` with the
  `source_inventory` profiles and the default `--sidecar auto`. The previous
  frozen save is copied into `conversions/`, and any sidecar is carried beside it.
- **Invariants after every leg.** The ledger covers all seven character records
  (EXP, levels, countdowns, TP, current and maximum HP and MP, baselines, stats,
  attack, defense and equipment). It also covers techniques, names and the Epoch
  name, gold, save count, bag counts and keys. Each conversion must equal the
  previous leg's measured final save. Each leg's expected final is that
  measurement plus the leg's declared segment, recomputed before the segment
  is played.
- **Segments.** Every leg fights the three-Crater and Meat Eater encounter in
  Lab 16 west. That gives +64 EXP and +4 TP to each active member, +48 EXP to
  the joined reserve Frog, +165 G and an Ether. Each leg also makes one purchase
  or item use:

| Leg | Played on | Segment |
|---|---|---|
| 1 | DS | Encounter (Crono learns Slash); buy a Potion |
| 2 | SNES | Encounter; Tonic on Crono |
| 3 | DS | Encounter (Marle 6 → 7, Frog 7 → 8); Potion on Marle |
| 4 | SNES | Encounter (Crono and Lucca 7 → 8); buy a Tonic |
| 5 | DS | Encounter; Ether on Crono |
| 6 | SNES | Encounter; Tonic on Lucca |

  Level-up values come from the ROM growth tables and the
  [Marle-growth rules](marle-growth-validation.md).
- **Time.** The contract compares whole seconds. Each conversion must carry the
  source's seconds exactly. SNES → DS drops the frame counter, and DS → SNES
  writes it as 0. Played increases are recorded, not predicted.
- **Names and sidecars.** The SNES lineage's names (blank Crono, `   ca` Lucca)
  and "Epoch" fit both platforms. No sidecar was therefore expected.
- **Expected losses.**
  - Event byte `0x1EE` and location revert to the template at every conversion.
  - The native SNES bag order is lost.
  - SNES sub-second time is lost.
  - DS reloads show the eight reviewed opaque character bytes.

## Results

- **No transport drift.** Each of the six conversions equals its source in
  every ledger field. Each immediate save equals its conversion, apart from the
  save count, which is one higher. All three SNES legs match their declarations
  exactly.
- **Segment misses (not drift).**
  - Lucca took 17, 16 and 17 HP in the three DS battles. No member took damage
    in the SNES battles.
  - At leg 3, Frog, a joined reserve member, reached level 8 with EXP countdown
    400. The contract predicted 393. The game reset the reserve's countdown to
    the full table value and did not deduct the 7-point overflow. Frog's level,
    EXP, maximum HP and MP, and recomputed stats matched. The 7-point offset was
    then carried exactly through legs 4–6.
- **Growth.**
  - Crono learned Slash on DS.
  - Marle levelled to 7 on DS.
  - Crono and Lucca levelled to 8 on SNES.

  All three level-ups matched the declared EXP countdown, maximum HP and MP,
  stats, attack and defense. Level-ups left current HP and MP unchanged.
- **Names.** All seven names and the Epoch name are identical on all 18 chain
  saves. No conversion captured anything, so no sidecar was written or read.
- **Time.** Whole seconds were exact at every conversion, and the clock never
  went backward. It ran from 7024 s at the start to 7831 s after leg 6. The 12
  played increments sum to the difference. Only 101 dropped SNES frames (about
  1.7 s) were lost, at legs 1, 3 and 5. Immediate saves advanced
  deterministically: 26 s on DS, and 5 s plus 39 frames on SNES.
- **Save count.** It rose from 17 to 29: one per game save, and each conversion
  carried it unchanged.
- **Expected losses as declared.**
  - Bag order changed twice. The DS layout appeared at leg 1, and the template's
    key slots filled in DS order appeared at leg 2. Both orders then held on
    every later leg.
  - Event byte `0x1EE` went from `C1` to `17` on every leg and reverted at every
    conversion.
  - Every conversion restarted the party at (27,55).
- **Determinism.** The leg 1 output and its immediate save are byte-identical
  to the 2300 A.D. arrival block's direct SNES → DS output and immediate save.
- **Checks.** All six conversions pass the offline checker
  ([cases](../../data/switch_chain_transport_cases.json)), byte-exact against
  the played outputs. The [reload manifest](../../data/switch_chain_reload_cases.json)
  has 12 fresh reloads and 6 initial loads. All
  [pass](../../data/switch_chain_reload_validation.json): 180 of 189 regions
  are exact, and 9 DS character regions differ only by the eight reviewed
  triples.

Battle Mode was Wait throughout. On SNES the settings bytes confirm it. On DS a
Config screen check of the leg 5 save confirms it; that session stopped
without saving.

The coordinator merged navigation fixes (`95ccf96`) during leg 3. The diff
touches only `navigation/`, so the converter was unchanged throughout.

## Failed attempts

- Leg 1: the recorded manual walk after `rt nav` left the party blocked;
  `rt nav` to (2,36) worked.
- Legs 2 and 6: the first A press on Tonic in the SNES Item list did not
  register; a second 4-frame press did.
- Leg 4: about five walking patterns did not start the encounter. Replaying
  leg 2's right-walk tokens did. The trigger point is still unknown.
- Leg 5: the encounter began during `rt nav`. The scripted presses that followed
  landed in the Wait-mode battle menu without choosing a command.

## Limits

- This covers one save family and one segment type at the 2300 A.D. arrival.
  The six switches ran in one order, starting on SNES.
- No sidecar was produced. Full-width DS-origin names over several switches
  remain untested.
- Player-state profiles only. Events, location, keys and availability revert
  to the template at every conversion.
- Frog's reserve EXP and countdown rules are observations, not traced code.
  Damage and drop probability are not claimed.
- Raw saves, captures and screenshots remain ignored under `local-data/`.
