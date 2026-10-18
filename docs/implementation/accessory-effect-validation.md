# Power Glove exchange between Crono and Marle — September 30, 2026

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This bounded CT-023 block passed. One Power Glove (power +2) moved from Crono
to Marle and back. This was played on native controls on both platforms, on
both direct conversions and on both actual game-written returns. Every played
checkpoint equals its originating checkpoint in all decoded Crono/Marle/Lucca
fields, current HP/MP included, and in gold, techniques, ordinary bag and the
chest bit. Every checkpoint also matches the values declared before play. No
converter code or write ownership changed. The
[route record](../../data/accessory_effect_runtime_validation.json) lists every
checkpoint, hash and failed attempt. All runtime work used the
[runtime harness](runtime-harness.md) from a shell, without computer use.

## Declared before play

The [static contract](../../data/accessory_effect_static_evidence.json) was
written from the SNES ROM before any play.

**No accessory is sold.** The request asked for a purchasable accessory. None
of the 24 SNES shop lists (pointer table `CC2C6D`) contains an accessory ID.
The 600 A.D. Market list is the one the [Lucca block](lucca-growth-armor-validation.md)
bought from. The DS shop lists were not decoded. They could not make an item
purchasable on both platforms.

**Choice.** The contract therefore uses the nearest obtainable accessory: the
Power Glove (SNES `97`, DS `3003`) in the 600 A.D. Truce Canyon chest (map
`0x70`, tile (17, 15), chest index 28). The chest records match on both
platforms, and the chest was unopened in both starting saves. No shop sells it.
Its SNES item record has a price field of 2. The DS price field is unknown.

**Effect tables.** The 40 accessory effect records (`CC052C`) are
byte-identical in the decoded DS `arm9` at `02060024`. The stat-boost records
0–21 (`CC29D7`) are byte-identical at `0205FB94`; the Power Glove uses record 3
(`80 02`, power +2). Both platforms' equipment code applies the same mask
order and caps. Both also compute attack the same way:

- Crono: floor((5 × weapon power + 12 × power) / 9).
- Marle: floor(2 × (weapon power + hit) / 3).

So the glove raises Crono's attack but not Marle's. Marle's attack falls
instead, because she gives up the Ribbon's hit +2.

The starting saves were the Marle block's native post saves. Crono wore a
Bandana (speed +1) and Marle a Ribbon (hit +2).

| Checkpoint | Crono power / speed / attack | Marle power / hit / attack | Bag |
|---|---|---|---|
| Acquired | 12 / 13 / 19 | 3 / 11 / 9 | Power Glove ×1 |
| Equipped on Crono | 14 / 12 / 22 | 3 / 11 / 9 | Bandana ×1 |
| Moved to Marle | 12 / 13 / 19 | 5 / 9 / 8 | Ribbon ×1 |
| Moved back | 14 / 12 / 22 | 3 / 11 / 9 | Bandana ×1 |

The Power Glove, Bandana and Ribbon each total one across bag and equipment.
Base stats, levels, EXP, TP, HP/MP and defense do not change.

## Routes

| Route | Start | Checkpoints (normal save + fresh reload after each) |
|---|---|---|
| Native SNES / native DS | Marle block post saves; chest opened | Acquired; Crono; Marle; back |
| Direct SNES → DS / DS → SNES | Native Crono save converted into the other platform's Crono template | Immediate; Marle |
| Actual return to SNES / to DS | Each direct route's game-written Marle save converted back | Immediate; back |

The SNES writer needs all three template slots to be valid. The SNES template
was built from the native SNES Crono save in an isolated session. That session
made ordinary saves to slots 2, 3 and 1. The DS template is the native DS
Crono save.

`rt route` walked the party through Guardia Forest to Truce Canyon. The rope
ladder is not modelled, so the party climbed it with plain up presses. It then
used `rt nav --adjacent` to reach the chest. The native SNES party fought one
Green Imp / Roly Rider encounter on the canyon floor, earning +9 EXP each,
+64 G and a Tonic. Before that, Marle's field Aura restored only current HP.
The DS canyon enemies did not engage.

## Results

- **Predictions.** All 16 checkpoints match every declared value
  (`prediction-check.json` in the block directory).
- **Visible effect.** The equipment screens show the same values on both
  platforms. On SNES they read PWR 14, SPD 12 and attack 22 for Crono, then
  PWR 5, HIT 9 and attack 8 for Marle. On DS they read Strength, Speed,
  Accuracy and Attack with the same numbers. The record lists the screenshots.
- **Route comparisons.** Each direct route's immediate and Marle saves equal
  the source platform's native Crono and Marle saves. Each return's back save
  equals its original platform's native back save, and each immediate save
  equals its source. SNES IDs are compared through the repository crosswalk.
  The two native histories are independent: they differ in EXP, TP, gold, HP
  and bag, but not in equipment or equipped stats.
- **Conversions.** All four pass the offline checker
  ([cases](../../data/accessory_effect_transport_cases.json)). The checker's
  outputs are byte-identical to the files that were played.
- **Reloads.** The [reload manifest](../../data/accessory_effect_reload_cases.json)
  has 16 normal-save/fresh-reload pairs and 6 initial loads, 22 cases in all.
  All [pass](../../data/accessory_effect_reload_validation.json): 220 of 231
  regions are exact. The 11 DS character regions differ only by the eight
  reviewed opaque triples.
- **Events.** Opening the chest set event byte 4, mask `10`, on both
  platforms. SNES event byte `1EE` also changed from `51` to `44` during the
  canyon visit. That byte is not decoded, and the DS did not change it. No
  equip action changed any event byte.

## Failed attempts

- The request's premise failed before play: no accessory is sold.
- The first native SNES world save ran the recorded save inputs as soon as
  `rt route` returned, and the game made no save. `rt freeze` refused it. A
  capture showed the bag, gold, HP and MP unchanged. The save was then made
  step by step, and the recorded SNES save inputs gained a lead-in wait.
- On the DS canyon floor, the field HUD was mistaken for a battle. The battle
  script's 200 A presses found no battle and changed no HP, MP, gold, bag or
  event byte.
- `rt route --tile` and `rt nav` reported the chest as unreachable from the
  canyon floor until the ladder had been climbed by hand.

## Limits

- One accessory with one stat effect (power +2), moved between two characters.
  Lucca, other accessories, stat caps and earrings were not played here; M9 later
  closed those families on ROM parity and T1 ([character parity](character-parity-validation.md)).
- Battle use of the added power is not measured.
- The accessory comes from a chest. No purchase path exists.
- Player-state profiles preserve destination progression, location, keys and
  events. No new ownership follows from this block.
- Raw saves, captures, screenshots and tools remain ignored under `local-data/`.
