# Lucca growth and two-character armor exchange — September 29, 2026

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This bounded CT-023 block passed. Crono and Lucca exchanged armor, Lucca grew
from level 3 to 4, and Crono and Lucca then exchanged the armor back. This was
played on native controls on both platforms, on both direct conversions and on
both actual game-written returns. Every played checkpoint equals its originating
native checkpoint in all decoded Crono/Lucca fields, mapped equipment, gold,
techniques and ordinary bag, except current HP/MP. No converter code or write
ownership changed. The [route record](../../data/lucca_growth_armor_runtime_validation.json)
lists every checkpoint, hash and failed attempt. All runtime work used the
[runtime harness](runtime-harness.md) from a shell, without computer use.

## Declared before play

The [static contract](../../data/lucca_growth_armor_static_evidence.json) was
written from the SNES ROM tables before any equipment or battle action. The
HP, MP, stat-growth and EXP tables are byte-identical in the decoded DS `arm9`.
Defense is stamina plus armor defense plus helmet defense. Both platforms' saved
values fit this rule: Crono 12 + 5 + 3 = 20 and Lucca 7 + 10 + 3 = 20.

| Checkpoint | Crono defense | Lucca defense | Bag armor |
|---|---|---|---|
| After exchange (Lucca level 3) | 25 (Karate Gi) | 15 (Hide Tunic) | Karate Gi ×1 |
| After growth (Lucca level 4) | 25 | 16 | Karate Gi ×1 |
| After swap back | 20 (Hide Tunic) | 21 (Karate Gi) | Karate Gi ×1 |

Lucca at level 4 was declared to have max HP 101 and max MP 18, with the next
level at 240 total EXP.

Armor slots cannot be emptied, and neither native bag held a spare armor.
Before any exchange, the contract was amended to buy one Karate Gi ("Padded
Vest" on DS) for 300 G at the 600 A.D. Market. Both purchases added exactly
that item and cost 300 G.

One declaration failed. From Lucca's level-3 stats, the disassembly's
stat-growth columns were ambiguous. The declared choice predicted evade +1 at
level 4; the native DS level-up gave hit +1 instead. The correct column order is
power, stamina, speed, hit, evade, magic, magic defense. It reproduces the saved
stats of Crono, Marle, Frog, Ayla and Lucca at both levels. The failure and
correction are recorded in the contract, and later routes are compared against
the native results.

## Routes

| Route | Start | Actions (normal save + fresh reload after each) |
|---|---|---|
| Native DS / native SNES | Strength block's level-4 native saves | Buy spare → pre-exchange save; exchange; one forest battle; swap back |
| Direct SNES → DS / DS → SNES | Native pre-exchange save converted into the other platform's native pre-exchange template | Immediate save; exchange; one forest battle |
| Actual return to SNES / to DS | Each direct route's game-written growth save converted into its original platform's native pre-exchange template | Immediate save; swap back |

Every exchange and swap-back gave the declared defenses and bag counts, with
totals conserved (Karate Gi 2, Hide Tunic 1). Every growth checkpoint gave Lucca
level 4, max HP 101 and max MP 18. Her base stats were power 2, stamina 8,
speed 6, magic 11, hit 9, evade 7 and magic defense 12. Each battle awarded
+10 EXP per character, +74 G and one Tonic.

At SNES battle settlement, the effective stats and Crono's attack still showed
the pre-battle phase. Opening the menu recomputed them, and the saved values
are the recomputed ones. This matches the strength block's observation.

## Comparisons

Each direct route's exchange and growth saves equal the source platform's
native exchange and growth saves. Each return's swap-back save equals its
original platform's native swap-back save, including EXP, gold and Tonic counts.
Equipment is compared through the repository crosswalk. The two native histories
are independent: they differ in EXP, TP, gold and Tonics, but not in stats or
equipment.

All four conversions pass the offline checker
([cases](../../data/lucca_growth_armor_transport_cases.json)). Only declared bytes
change, the selected checksum is valid, and ordinary counts are exact. The
checker outputs are byte-identical to the files that were played.

The [reload manifest](../../data/lucca_growth_armor_reload_cases.json) has 18
normal-save/fresh-reload pairs and 6 initial loads, 24 cases in all. All
[pass](../../data/lucca_growth_armor_reload_validation.json): 240 of 252 regions
are exact. The 12 DS character regions differ only by the eight reviewed
opaque triples.

## Limits

- One exchange of two early armors between two characters. Accessories,
  helmets, weapons, other characters and equipment with special effects remain
  open.
- One level threshold for Lucca. Later thresholds, other characters and
  technique thresholds remain open.
- Current HP/MP after battle differ by route and are not compared.
- Player-state profiles preserve destination progression, location, keys and
  events. No new ownership follows from this block.
- Raw saves, captures, screenshots and tools remain ignored under `local-data/`.
