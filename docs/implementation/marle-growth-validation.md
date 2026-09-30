# Marle growth and first technique — September 30, 2026

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This bounded CT-023 block passed. Marle grew from level 5 to 6 and learned her
first technique, Aura, together with Aura Whirl. This was played on native
controls on both platforms, on both direct conversions and on both actual
game-written returns. Every played checkpoint equals its originating checkpoint
in all decoded Crono/Marle/Lucca fields, gold, techniques and ordinary bag,
except current HP/MP. Every checkpoint also matches the values declared before
play. No converter code or write ownership changed. The
[route record](../../data/marle_growth_runtime_validation.json) lists every
checkpoint, hash and failed attempt. All runtime work used the
[runtime harness](runtime-harness.md) from a shell, without computer use.

## Declared before play

The [static contract](../../data/marle_growth_static_evidence.json) was written
from the SNES ROM before any battle. The HP, MP, stat-growth and EXP tables are
byte-identical in the decoded DS `arm9`. The technique TP table is byte-identical
in decoded DS overlay 3. Two rules decide the thresholds:

- **Level.** The game compares each battle's EXP award with the saved countdown,
  not with total EXP. On level-up it reloads the countdown from the EXP table and
  deducts the remainder. Marle's saved EXP plus countdown was 422 on SNES and 431
  on DS, not the table's 400, so the two platforms needed different awards.
- **Technique.** A learning battle leaves the countdown at the next requirement
  minus the overflow. The loop then subtracts the full award a second time unless
  the next technique is magic. Magic is not yet granted here, so a magic next
  technique leaves the countdown at 0.

Marle at level 6 was declared to have max HP 120 and max MP 22. Her declared base
stats were power 3, stamina 9, speed 8, hit 9, evade 7, magic 12 and magic
defense 16, with defense 17. These use the stat-growth column order corrected in
the [Lucca block](lucca-growth-armor-validation.md).

**Amendment before play.** The first plan used the recorded south-forest
encounter and the Truce Inn. The native SNES party could not find the forest's
field path from the castle side. One Roly Rider encounter on the way was fled,
with no reward. Before any checkpoint save or scheduled battle, the contract was
amended to use the three-Roly-Rider encounter by the north entrance, at world
(35,30). ROM rewards give 15 EXP and 6 TP per member, 120 G and no item per battle.
Healing uses Marle's Aura from the field menu, which changes only current HP/MP.
All counts below come from the amended contract.

| Origin schedule | Aura (Marle TP 13, countdown 41) | Marle level 6 | Other declared thresholds |
|---|---|---|---|
| SNES (countdown 95) | Battle 2 | Battle 7, countdown 210 | Lucca's second technique at 4, Crono's at 7 |
| DS (countdown 160) | Battle 2 | Battle 11, countdown 215 | Crono level 6 at 3, Lucca level 6 at 4, second techniques for Lucca at 6, Crono at 8, Marle at 9 |

## Routes

| Route | Start | Checkpoints (normal save + fresh reload after each) |
|---|---|---|
| Native SNES / native DS | Post-Marle world saves, then walked to (35,30) after pre-checkpoint Tonic/Potion use | Prebattle; aura; (DS: mid after 6); growth; post (one more battle) |
| Direct SNES → DS / DS → SNES | Native prebattle converted into the other platform's prebattle template | Immediate; aura; (DS origin: mid); growth |
| Actual return to SNES / to DS | Each direct route's game-written growth save converted back | Immediate; post (the origin schedule's next battle) |

The SNES writer needs all three template slots valid. The template was built
from the native SNES prebattle save in an isolated session. It made ordinary
saves to slots 2, 3 and 1, so slot 1 stays the default load slot. The DS
template is the native DS prebattle save.

Every battle took 35–46 attack pulses and awarded exactly the declared rewards.
No member was knocked out.

## Results

- **Predictions.** All 16 aura, mid, growth, return-immediate and post
  checkpoints match the amended contract. The checked values are levels, EXP,
  both countdowns, TP, technique counts, gold deltas and Marle's level-6 values
  ([check](../../data/marle_growth_runtime_validation.json)). The DS-origin Crono
  and Lucca level-6 values also match. No declared value failed.
- **Aura.** Every route learned Aura and Aura Whirl in battle 2 with countdown
  41. This confirms the double subtraction on a learning battle.
- **Route comparisons.** Each direct route's aura, mid and growth saves equal the
  source platform's native saves. Each return's post save equals its original
  platform's native post save, as do immediate saves with their sources. SNES
  equipment and bag IDs are compared through the repository crosswalk. The two
  native histories are independent and differ in EXP, TP, gold and bag.
- **Conversions.** All four pass the offline checker
  ([cases](../../data/marle_growth_transport_cases.json)), including Crono/Marle
  technique state and the Aura Whirl bit on the returns. The checker's outputs are
  byte-identical to the files that were played.
- **Reloads.** The [reload manifest](../../data/marle_growth_reload_cases.json)
  has 21 normal-save/fresh-reload pairs and 6 initial loads, 27 cases in all. All
  [pass](../../data/marle_growth_reload_validation.json): 270 of 284 regions are
  exact. The 14 DS character regions differ only by the eight reviewed opaque
  triples.

## Failed attempts

- The south plan was abandoned before play, as described above.
- In one native DS session, the fixed exit inputs were blocked after battle 2.
  The chained save inputs then opened the Party menu inside the forest. The party
  order stayed unchanged, and `rt freeze` refused because no save was made. The
  session was abandoned and the prebattle save was reloaded. The exit became
  closed-loop and saves became map-guarded. The replacement run reproduced the
  same pulse counts, HP and rewards.
- The first SNES template session stopped without a `SAVE_FILES` flush, so its
  saves were lost. The template was rebuilt with a flush.

## Limits

- One Marle level threshold and her first technique. Later levels and techniques
  remain open, as do other encounters and knocked-out members.
- Current HP/MP after battle and field healing differ by route and are not
  compared.
- Player-state profiles preserve destination progression, location, keys and
  events. No new ownership follows from this block.
- Raw saves, captures, screenshots and tools remain ignored under `local-data/`.
