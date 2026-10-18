# Permanent strength boost validation — September 29, 2026

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This bounded CT-023 block passed: one ordinarily acquired Power Tab / Strength
Capsule on Crono survives weapon recomputation, growth through levels 3 and 4,
both direct conversions and both actual game-written return trips. The 32
normal-save/fresh-reload pairs passed with the fixed DS exceptions described
below. No converter code or write ownership changed. The
[plan](../../plans/archive/character-boost-transport.md) bounds the four-hour block;
[static evidence](../../data/character_boost_static_evidence.json) fixes the
expectations before consumption. The [runtime evidence map](../../data/character_boost_runtime_validation.json)
separates file checks, native controls, route checkpoints and independent reviews.
Broader character behavior was later closed on ROM parity and T1
(M9, [character parity](character-parity-validation.md)).

## What the item must preserve

Both games store a permanent strength growth input separately from unequipped
strength, effective strength and attack. The low-stat item effect increments
that permanent input by one. Subsequent growth recomputes strength from the input
and the level; weapon changes separately recompute attack.

| Meaning | SNES character offset | DS character offset |
|---|---|---|
| Permanent strength baseline | `+2F` | `+3E` |
| Unequipped strength | `+0B` | `+12` |
| Effective strength | `+36` | `+44` |
| Derived attack | `+3D` | `+4B` |

Both inspected growth tables give Crono a strength rate of 140/100 per level
after the first. With no strength-bonus equipment and values below the cap:

`strength = baseline + floor(140 × (level − 1) / 100)`

The selected ordinary swords have weapon powers 3 and 7. Crono's normal
menu/save attack is `floor((5 × weapon power + 12 × effective strength) / 9)`.
A retained one-point strength boost therefore need not raise attack by exactly
one. The equipped speed accessory has no strength bonus.

| Level | Unboosted baseline | Boosted baseline | Unboosted strength | Boosted strength | Sword 02 attack, unboosted / boosted |
|---|---|---|---|---|---|
| 2 | 5 | 6 | 6 | 7 | 11 / 13 |
| 3 | 5 | 6 | 7 | 8 | 13 / 14 |
| 4 | 5 | 6 | 9 | 10 | 15 / 17 |

These are predeclared static expectations, not runtime results by themselves.
The SNES item-use gate checks unequipped strength, while DS checks effective
strength. This experiment stays below both gates and does not establish cap
or strength-accessory equivalence.

## Control and transport design

Each platform begins from its own independently played native history. Ordinary
acquisition and any incidental preparation battles, healing or shop transactions
are recorded before the pre-use baseline. The two platforms' histories and EXP
need not be identical.

Boosted and unboosted native siblings branch from exactly the same pre-use save.
The boosted sibling consumes one item on Crono; the unboosted sibling retains it.
Both exchange swords `02 → 01 → 02` and cross levels `2 → 3 → 4`. Compare
permanent inputs and full stat records at matching level and loadout. Record
battle settlement separately from later menu recomputation and normal saving.

Each direct conversion uses the native boosted post-consumption, pre-growth
save as source and the other platform's native pre-use save as template. Strict
source-exact inventory must remove the template's still-present item. Conversion
checks separately enforce selected-slot checksum, declared writes, complete
Crono/Lucca decoded-field parity, mapped gear and techniques, retained target
events, unchanged inputs, other slots and unowned bytes.

Immediate normal-save/fresh-reload acceptance precedes converted equipment and
growth actions. Compare each played direct endpoint against its originating
native level-3 control at the same loadout; unrelated destination-native stats
are not the numerical oracle. Current HP/MP, EXP/TP and reward ledgers retain
their own comparisons rather than being silently included in stat equality.

Each return uses the actual game-written direct endpoint and its original
native pre-use template. Repeat immediate save/reload, item-absence checks,
weapon recomputation, growth `3 → 4` and a final normal save/reload. Compare the
result against the originating native level-4 control. This second threshold
was adopted within the planned optional extension before the return routes.

## Native controls

Both ordinary item uses consumed exactly one item and changed only Crono's
permanent strength baseline, base strength, effective strength and attack in
the isolated capture. Both boosted branches retained baseline 6 and both
unboosted branches retained baseline 5 through the sword exchanges and
normal-save/fresh-reload checkpoints at levels 3 and 4. All three level rows
above were observed in the native menu/save checkpoints. The native controls
have 18 normal-save/fresh-reload pairs; initial loads of existing sibling
sources are separate provenance.

At each matched level and loadout, the independent SNES and DS boosted saves
agree on Crono's full decoded stats and HP/MP maxima. Their EXP, TP, current
HP/MP and combat histories are recorded separately.

The native SNES boosted route earned nine sets of 10 EXP, 3 TP, 74G and one
Tonic; DS earned ten such reward sets. Crono's starting EXP differed, so their
level-4 endpoints are EXP138 and139 respectively. Ordinary healing remains in
each route's inventory ledger. One DS healing input selected Crono instead of
Lucca; the HP guard stopped before the next battle and ordinary menu input
corrected the target. That consumed Potion and the original failed navigation
attempt remain evidence rather than being discarded.

SNES battle settlement and menu recomputation expose different phases. Crono's
`[base strength, baseline, effective strength, attack]` was `[8,6,7,9]` at the
level-3 settlement and `[8,6,8,14]` after menu recomputation; level 4 was
`[10,6,8,10]` then `[10,6,10,17]`. The generic capture's transient battle-tail
words labeled `effective_max_hp` are not accepted as actual HP maxima.
Comparisons use the separately captured menu/save boundary. Incidental Lucca
technique progression is retained as raw evidence, without a new tech-use claim.

## Conversion checks

All four [frozen conversion cases](../../data/character_boost_transport_cases.json)
pass the public CLI with source-exact inventory, `--on-lossy fail` and
`--sidecar off`. Both direct inputs are native post-consumption level-2 saves;
both return inputs are the actual game-written level-3 direct endpoints.
Each output retains the source's consumed-item absence and matches complete
decoded Crono/Lucca fields, mapped equipment and shared technique state.

Each conversion preserves all 512 destination event bytes, unchanged input
files, other slots and unowned bytes, with a valid selected-slot checksum and
only declared writes. Runtime progression after loading is measured separately.
The SNES template's initially unused slots were populated by ordinary saves on
an isolated copy because that writer validates all three slots. The original
native source remains unchanged. DS validates the selected slot; its unused
slots were retained.

All four gameplay routes are complete and independently reviewed:

| Route | Ordinary wins | Crono EXP | Level | Strength / sword02 attack after growth |
|---|---|---|---|---|
| Native SNES → played DS | 2 | 48 → 68 | 2 → 3 | 8 / 14 |
| Native DS → played SNES | 3 | 39 → 69 | 2 → 3 | 8 / 14 |
| Actual played DS → SNES return | 7 | 68 → 138 | 3 → 4 | 10 / 17 |
| Actual played SNES → DS return | 7 | 69 → 139 | 3 → 4 | 10 / 17 |

All retained permanent baseline 6 and zero boost items through immediate
normal-save/reload, sword recomputation and measured growth. The saved level-3
and level-4 stats, maxima and mapped equipment match the respective originating
native boosted control. SNES saves and reloads the restored sword02 loadout after its
cycle; DS separately saves and reloads both sword01 and sword02 endpoints.

At the final SNES return boundary, all 560 saved character bytes and all 44
technique bytes equal the original native boosted level-4 control. The DS
return's 672 character bytes differ from its native control only in current
Crono/Lucca HP; the 44 technique bytes match exactly. These are comparisons of
specific saved boundaries, not acceptance of every character's behavior.
Ordinary healing and damage remain in the separate route ledgers.

The [reload map](../../data/character_boost_reload_cases.json) contains 18 native
control pairs, seven direct-route pairs and seven return pairs: 14 SNES and 18
DS pairs overall. Its 338 region comparisons yield 320 exact matches and 18 DS
character comparisons with exactly the eight independently established
disk/live byte differences. No new exception or normalization was added.
Eight initial loads of existing sources remain separately indexed provenance.

With the ignored local evidence present, reproduce the captured-byte checks:

```sh
uv run python -m saveconv.games.chrono_trigger.runtime_validation \
  data/character_boost_reload_cases.json \
  --output local-data/runtime-probe/character-boost-recheck.json
```

All owned emulator and sleep-prevention processes were stopped. Repository
lint, strict type checking, complexity checks and 1,454 tests passed, with 100%
coverage. Those checks are separate from the recorded gameplay evidence.

## Evidence limits

- One low-stat strength item on Crono does not validate other stat items,
  characters, accessories, caps or all future growth.
- Matching parsed fields does not prove an action occurred. Ordinary-input,
  capture, game-written-save and fresh-process provenance establish the route.
- Exact damage, enemy behavior and current HP equality are not inferred from
  matching strength and equipment.
- Native sword cycles were originally recorded at level 2. A later native
  level-3 cycle on both platforms equips sword01 (attack 12, as the frozen
  formula predicts) and restores sword02 with normal saves and fresh reloads.
  After the restore, all character bytes equal the original level-3 save. See
  `native_level3_sword01_cycle` in the runtime evidence map.
- Player-state profiles preserve destination progression, location, party
  availability, keys and event history. No new ownership follows from this block.
- Raw saves, ROMs, screenshots, captures and tools remain ignored in `local-data/`.
