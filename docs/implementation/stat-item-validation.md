> Historical record: `source_inventory` profiles were retired on November 15, 2026; the campaign profiles supersede them.

# Power Tab consumed under a Power Glove — September 30, 2026

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This bounded CT-023 block passed. Crono picked up the 600 A.D. Guardia Forest
Power Tab (DS: Strength Capsule) and used it while wearing the Power Glove.
He then swapped the glove for the Bandana, grew from level 6 to 7 and put the
glove back on. This was played on native controls on both platforms. Both
direct conversions carried the unused item, and each converted game consumed
it. Both actual game-written returns then repeated the glove swap. All 22
played checkpoints match the values declared before play. Each also equals its
originating checkpoint in all decoded Crono/Marle/Lucca fields, gold,
techniques and ordinary bag, except current HP/MP. No converter code or write
ownership changed. The
[route record](../../data/stat_item_runtime_validation.json) lists every
checkpoint, hash, action diff and failed attempt. All runtime work used the
[runtime harness](runtime-harness.md) from a shell, without computer use.

## Declared before play

The [static contract](../../data/stat_item_static_evidence.json) was written
from the ROMs and the start saves before any input in this block. The start
saves were the [accessory block's](accessory-effect-validation.md) native back
saves: story counter 21, and Crono at level 6 wearing the Power Glove, with the
Bandana in the bag.

**Which item.** No chest holds a stat tab before maps 0x13C–0x145, which come
much later in the story. A byte scan of every SNES location event script and every DS
`Atel` script for the item-grant opcode (`CA` with Power, Magic or Speed Tab)
found 85 SNES and 99 DS hits. The reviewed early ones are:

| Map, object | Item | Gate | Reachable now |
|---|---|---|---|
| 0x77 (600 A.D. Guardia Forest), 63 at (37,36) | Power Tab | event `1D3&08` unset | Yes; unopened on both platforms |
| 0x77, 62 at (47,5) | Speed Tab | story counter ≥ A5 | No (counter 21) |
| 0x13 (1000 A.D. Guardia Forest), 41 at (46,33) | Power Tab | event `1D3&04` unset | Only by crossing the time gate, which advances the story; not attempted |
| 0x78 (600 A.D. castle entrance), 15 | Power Tab (scripted gift) | event `A9&08` set | No |

Every other hit is in a region entered later in the story. Those were not
traced one by one. So the block uses another copy of the earlier
[strength block's](character-boost-validation.md) item. The new coverage is
consumption under a strength accessory, consumption inside converted games and
the 6 → 7 threshold. The DS and SNES scripts for the chosen pickup have the
same structure: place the object, hide it once `1D3&08` is set, and otherwise
set the bit and grant one item.

**Effect and cap gate.** All 36 code and table spans of the earlier strength
contract re-hash identically from the same binaries. The two platforms check
different values before allowing the item:

- **SNES** (`C2B28E`) compares Crono's unequipped base power with 99.
  `C2B2FC` then raises base power by one, and `C2B303` raises the permanent
  baseline by one when it is below 99. Equipment and attack are then
  recomputed.
- **DS** (overlay 12) compares effective power, which includes equipment, with
  99. `0202B3D4` raises the baseline, and base power is then rebuilt from the
  baseline and the level.

With the glove on, the SNES check read 12 and the DS check read 14, and both
allowed the item. The two checks give different answers only at base power 97
or 98, so this block does not test caps.

**Expected values.** Base power is baseline + floor(140 × (level − 1) / 100).
Crono's attack is floor((5 × 7 + 12 × power) / 9) with the Iron Blade.

| Checkpoint | Accessory | Baseline / base / effective power | Speed | Attack | Unboosted power / attack |
|---|---|---|---|---|---|
| Acquired (Power Tab ×1) | Power Glove | 5 / 12 / 14 | 12 | 22 | — |
| Used (Power Tab ×0) | Power Glove | 6 / 13 / 15 | 12 | 23 | 14 / 22 |
| Bandana | Bandana | 6 / 13 / 13 | 13 | 21 | 12 / 19 |
| Growth (level 7) | Bandana | 6 / 14 / 14 | 13 | 22 | 13 / 21 |
| Glove | Power Glove | 6 / 14 / 16 | 12 | 25 | 15 / 23 |

At level 7, the contract also fixes Crono's HP/MP maxima (148/20), his other
stats and defense 25. The KO block's rules and simulator predict level, EXP,
countdown, TP and gold after each growth battle.

**Amendment before the DS growth battles.** On the DS pickup walk the party
met one forest battle. The contract had declared such battles as recorded, not
predicted. Its no-battle DS schedule of six growth battles no longer applied.
After the DS acquired save, and before any DS growth battle, the declared
simulator was re-run from the observed state. It gave five battles, and five
were played. The SNES schedule of four battles was unchanged.

## Routes

| Route | Start | Checkpoints (normal save + fresh reload after each) |
|---|---|---|
| Native SNES / native DS | Accessory-block back saves | Acquired; used; Bandana; growth; glove |
| Direct SNES → DS / DS → SNES | Native acquired save converted into the other platform's native acquired save | Immediate; used (item consumed in the converted game); Bandana; growth, after the origin's number of battles |
| Actual return to SNES / to DS | Each direct route's game-written growth save converted back into its origin's acquired save | Immediate; glove |

The SNES writer needs all three template slots to be valid. An isolated
session booted the native SNES acquired save and made ordinary saves to slots
2, 3 and 1. Its slot 1 differs from the source save only in the save count and
play time. The DS template is the native DS acquired save. Every template
already had `1D3&08` set, so no conversion could make the pickup available
again. The `source_inventory` profile does not write that bit.

## Results

- **Predictions.** All 22 checkpoints match the contract and the DS amendment
  (`prediction-check.json` in the block directory).
- **The item.** Each of the four uses was captured just before and just after
  the confirming press, two natively and one in each converted game. Each
  changed only Crono's base power, baseline, effective power (+1 each) and
  attack (22 → 23), and removed the single item. The SNES status screen then
  read PWR 15, and the DS item screen read Strength 14 → 15 with Stock 0.
- **Recomputation and growth.** Every glove swap changed only the accessory,
  effective power, speed, attack and the two bag entries. The baseline stayed
  6 through every swap, save, reload, conversion and level-up. Crono reached
  level 7 after battle 4 on SNES-origin routes and battle 5 on DS-origin
  routes, with base power 14. In the KO block's native level-7 saves (same
  lineage, no Power Tab), Crono has 13.
- **Route comparisons.** Each direct route's four saves equal the source
  platform's native saves at the same stage. Each return's immediate save
  equals its source, and its glove save equals the origin's native glove save.
  Byte by byte, the glove saves' character records differ only in Marle's
  current HP.
- **Conversions.** All four pass the offline checker
  ([cases](../../data/stat_item_transport_cases.json)). Each case pins the
  output SHA-256 of the file that was played, and a strength contract for
  Crono. For the direct cases, source and template both hold baseline 5 and one
  item. For the returns, a baseline-6, no-item source goes over a baseline-5,
  one-item template.
- **Reloads.** The [reload manifest](../../data/stat_item_reload_cases.json)
  has 22 normal-save/fresh-reload pairs and 6 initial loads, 28 cases in all.
  All [pass](../../data/stat_item_reload_validation.json): 280 of 294 regions
  are exact. The 14 DS character regions differ only by the eight reviewed
  opaque triples, copied from the KO block's manifest.

## Failed attempts

- Native SNES, first used save: three B presses after the item use left the
  main menu open. The world-menu save inputs then ran inside the menu, no
  save was made, and `rt freeze` refused it. Two more B presses closed the
  menu, and the save succeeded.
- Native DS: the first `rt nav` toward the pickup stopped when a forest battle
  began. The battle was fought with ordinary A presses, and `rt nav` then
  reached the pickup. This led to the schedule amendment above.

## Limits

- One Power Tab, from the same pickup as the earlier block, on Crono only.
  Magic Tab, Speed Tab and other target characters remain open. No other stat
  item is reachable at story counter 21.
- Caps are not tested. The SNES and DS checks disagree only at base power
  97/98 with a strength accessory.
- One threshold (6 → 7). Battle damage from the added power is not measured.
- Player-state profiles preserve destination progression, location, keys and
  events. No new ownership follows from this block.
- Raw saves, captures, screenshots and helpers remain ignored under `local-data/`.
