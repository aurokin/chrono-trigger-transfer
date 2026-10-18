# Story crossing stage 3b: gameplay gate — October 3, 2026

[Evidence guide](evidence-guide.md) · [Stage 3b plan](../research/story-stage3b-plan.md#5-gameplay-gate-3b) · [Operator guide](operator-guide.md#stage-3b-from-robos-join-to-the-end-of-time) · [S0-0](../../data/story_stage3b_s0.json) · [Stage 3a gate](story-crossing-3a-validation.md) · [Stage 2e gate](story-crossing-2e-validation.md)

Status: the story-crossing profiles were retired on October 17, 2026 and replaced by the
campaign profiles (M7). This record stands as history.

The gate passed for S0-1, S0-3 and all three legs, with four amendments and
eight plan misses. It is the first played return from a 2300 A.D. world save
to the End of Time save point. With it, story transport is played from the
2300 A.D. arrival to Zombor.

- **Leg G.** DS played the Factory, and the arrive return landed on SNES.
- **Leg H (the risk leg).** SNES played the Factory, and the return landed on
  DS.
- **Leg I.** Each platform opened Factory chests on its own route, and each
  return carried them to the other platform.

Each arrive return wrote exactly:

- the counter `3C → 4C` and the Factory and arrival bits `0x058&05`,
  `0x05C&20`, `0x0A8&40`, `0x1D0&03`, with `0x150` going to `0C`;
- on Leg I, the opened chests (`0x010` `00 → 0E`, `0x011` `00 → 08`);
- the source's three tuples and roster `00 01 02 82 81 03`, and the latch
  `0x1CF = 80`;
- on DS, the copies (432,192), the mode bytes `2/0/80` and `0x2138` `06 → 07`.

The G and H outputs equal the prototype's QA and QB byte for byte. Each
continuation hop wrote an empty story delta. Each 3a grant chained from an
arrive output wrote only the 3a unit.

On the receiving platforms:

- every reload stood on the save point, with Crono, Marle and Lucca active;
- on Legs G and H, Gaspar gave his post-arrival talk with no Party screen,
  Spekkio gave the pre-grant "do it over" talk, and the pillars stayed shut;
- the grant then ran from every converted save;
- on Legs G and H, Spekkio's fight was lost harmlessly with the member who had
  stayed behind active;
- the Proto Dome pillar led to the 2300 A.D. world map;
- on Leg I, every revisited Factory chest gave no item.

All controls exited with status 2 and wrote no output. Played Y3 is a plan
miss, as described below. No converter code or write ownership changed.

The [route record](../../data/story_crossing_3b_runtime_validation.json) lists
every hash, step, control, plan miss and failed attempt. All runtime work used
the [runtime harness](runtime-harness.md) from a shell, with ordinary input
only, one emulator at a time.

## Declared before play

The `declarations.log` in the block directory holds the plan's expectations,
written before any session or conversion, and each later amendment, written
before the step it covers.

- **Inputs.** D-4C, B7p2, B7p1, the 3a pre-core save, the A6 and B6b origins
  with their sidecars, and, for comparison only, the prototype outputs and
  native s10. Each was copied read-only, and its hash matches the original.
- **Reason sets.** They come from `_CONTROLS_3B` and the Y21 test.
- **Battle Mode.** Wait. The SNES settings bytes read `80 A0 01`.
- **Harness.** Master `7212748`. The block-local `sitecustomize.py` waits up
  to 8 s for each RetroArch reply.

## Step 0

| Run | Result |
|---|---|
| S0-0 | Passed earlier ([findings](../../data/story_stage3b_s0.json)) |
| S0-1 | The SNES output G1 (= QA) boots on the save point. The boot differs only in location bytes 12–14. The immediate re-save changes `0x5AE` from the template's `2D` to the native `3E` and otherwise touches only bookkeeping and the tertiary tuple. Against native B7p2 it differs in `0x1EE`, cursor memory and lineage player state |
| S0-3 | Native Robo-active `0x4C` saves on both platforms. Crono, Marle, Robo saves `00 01 03 82 81 02`. Crono, Lucca, Robo (two swaps) saves `00 02 03 82 81 01`. Each layout's bytes are identical on SNES and DS |
| S0-2 | Optional. No `0x42` world save on either platform: the R-Series drop tile is the Proto Dome entrance |

**S0-3 route.** Each run was a frame-exact `rt replay` of a recorded route to
Gaspar's Party screen, then a fresh choice:

- SNES replayed 2b `snes-B7p2` steps 5–4025 from B7p1;
- DS replayed 3a `ds-R1d` steps 13–2385 from pre-core.

Each replay reached the recorded screen. The rest was played by hand: the
pillar talk, `0x4A`, Gaspar, Spekkio's first talk, and a save at the save
point. A fresh reload followed.

**The Robo-active roster finding.** Robo-active choices save a different
layout at `0x4C`, the same on both platforms. J9 refused all four saves
(played Y5). Native saves exist for both layouts on both platforms. A single
Marle → Robo swap (Crono, Robo, Lucca) was not recorded.

## Amendments

- **G-S01.** One SNES boot of G1 served both S0-1 and Leg G's first check.
- **I-start.** Leg I started at Factory B1 save points of existing 2b
  lineages, not at a fresh `0x3C` world output:
  - SNES from B7p1 (B6b lineage), returning onto the B6b origin;
  - DS from pre-core (A6 lineage), returning onto the A6 origin.

  Every Factory chest lies at or after B1, and neither save holds a chest,
  crane code or console bit.
- **I-replay.** The SNES Leg I route replayed B7p2 steps 5–1413 (to the
  password) before opening chests fresh.
- **H4-save.** One check-only world save on a Medina branch, to read `0x2082`
  as written.

## Leg G: DS played the Factory; the return lands on SNES

| Step | Result |
|---|---|
| G1: D-4C → SNES onto the A6 origin, A6 sidecar | Exit 0, stage `3b`. Exactly the declared writes plus player state. Slots 2 and 3 unchanged |
| G2: SNES boot and checks | See S0-1. The load screen reads "The End of Time", Save # 40 |
| K: the immediate save → DS onto D-4C, G1 sidecar | Empty story delta |
| Chain: grant, save G-4D → DS onto D-4C, G1 sidecar | The 3a writes (`0x000` 4C→4D, `0x0E1` 00→02, the tech unit, the registry). No tuple, local, mode or copy write |

**SNES checks.**

- **Save point.** The reload stood on the sparkle, and the immediate save
  worked there.
- **Gaspar.** "Don't be in such a rush! Before you go, take a peek inside the
  room behind me!"
- **Spekkio.** Without laps: "No cheating! I'm watching!" The counter stayed
  `0x4C`. The Medina pillar gave no prompt.
- **Grant.** Laps, "So! Fortified with magic! Wanna try it out?", No.
- **Fight.** On the reload, his fight was a check branch. Crono cast
  Lightning, Marle Ice and Lucca, the member who stayed behind on the
  template, Fire. The party lost, with no game over.
- **World entry.** The Proto Dome pillar led to the world map at (114,51),
  with the "2300 A.D." label and `0x5AE` `2D`. The world save reloaded exactly.

**DS chain check.** The DS boot of the chain output showed the native
"Old Man: Hey!" box. Spekkio gave the post-grant "practice" talk.

## Leg H: SNES played the Factory; the return lands on DS

| Step | Result |
|---|---|
| H1: B7p2 → DS onto the B6b origin, B6b sidecar | Exit 0. The writes plus copies (432,192), modes `2/0/80`, `0x2138` 06→07 |
| H2: DS boot and checks | Below |
| K: the immediate save → SNES onto B7p2, H1 sidecar | Empty story delta |
| Chain: grant, save H-4D → SNES onto B7p2, H1 sidecar | The 3a writes. The SNES boot gave the "practice" talk |

**DS checks.**

- **Load screen.** "The End of Time": Crono 12, Marle 11, Lucca 12, with Robo
  11 in reserve.
- **Boot.** As in S0-0: the world-residue locals were regenerated before the
  first input.
- **Immediate re-save.** Locals, `0xD58` (`2D → 3E`) and `0x20B6` turned
  native. `0x2082` stayed `05`.
- **Gaspar and Spekkio.** The pre-grant talks, as on SNES. The Medina and
  Proto Dome pillars gave no prompt to two A presses.
- **Extras Dojo.** Cyclone, Wind Slash, Flamethrower and Hypnowave are listed,
  "Techs learned: 12 %". Marle's rows were not captured.
- **Field map change.** After Spekkio's room and the grant, the re-save
  differs from the immediate save only by the grant unit, the door-entry
  tertiary tuple, `0x20B6` and bookkeeping.
- **Fight.** Spekkio's fight was played with Marle, who had stayed behind on
  the template, casting Ice. The party lost and was restored.
- **First world entry.** The Proto Dome pillar led to (114,51), with the
  2300 A.D. minimap. The world save holds copies (912,408), modes `5/0/00`,
  `0x2082 = 05` and `0xD58 = 2D`. These equal the native 2d N4 source
  (`0x4D`, 2300 A.D. world) except for route chests and lineage bytes.
- **Medina branch (check only).** From H-4D through the Medina pillar to the
  1000 A.D. world, the world save wrote `0x2082 = 3C`. The `05` residue is
  rewritten at the next world save. The live mirror `0x0FCC10` kept reading
  `05`, so only saved bytes were trusted.

## Leg I: the Factory with chests

| Chest | Event | Item | Played |
|---|---|---|---|
| 121, `0x0E5` (34,6) | `0x010&02` | Shelter | Both platforms |
| 122, `0x0E6` (27,49) | `0x010&04` | Hammer Arm | Both |
| 123, `0x0E6` (9,47) | `0x010&08` | Titan Vest (DS: Titanium Vest) | Both |
| 131, `0x0EB` (46,21) | `0x011&08` | Plasma Gun | Both |
| 125, `0x0E7` (6,22) | `0x010&20` | — | Not opened: the DS try was carried off by the crane belts |

Not covered by play:

- 128–130, 147 and 148 lie behind the Crane Room console, which is banned;
- 124, 126 and 127 are set by no save.

| Step | Result |
|---|---|
| I-S: SNES from B7p1 | Chests, a B1 save (played Y2), the generator, the R-Series (won first try), Proto Dome, the gate, B on the Party screen, a save at `0x4C` |
| I-S return → DS onto the B6b origin | H1's writes plus `0x010` 00→0E and `0x011` 00→08 |
| I-S on DS | Boot and grant as in Leg H. Through the Proto Dome pillar to the Factory: chests 121, 122 and 123 each said "It's empty!". The inventory capture is byte-identical before and after. A DS B1 save at `0x4D` gave a second played Y2 |
| I-D: DS from pre-core | Chests, a B1 checkpoint, the generator, the R-Series (won first try), and the same path to `0x4C` |
| I-D return → SNES onto the A6 origin | G1's writes plus the same chest bytes |
| I-D on SNES | Grant, pillar, Factory: chests 121, 122 and 123 gave no message and no item. Inventory, events and characters were unchanged |

Chest 131 was not revisited on either platform. After the escape, the shaft
door to the B3 password room stays shut. Its bit and its single Plasma Gun are
checked offline only.

## Controls

Each control exited with status 2 and wrote no output. The full reason lists
are in the route record.

| # | Inputs | Verdict |
|---|---|---|
| Y1, Y2, Y4, Y6, Y7, Y14 | Played files | Exact |
| Y3 | Played A9d | Plan miss, described below |
| Y3s | Played: the SNES save at `0x49` (Y3's twin) | Exact: the `_y3` reasons for a SNES source |
| Y5 | Synthetic, and the four played S0-3 saves | J9 on the source and the planned output. Two played saves also name the player guard |
| Y8, Y10, Y11a, Y11b, Y13, Y15–Y21 | Synthetic | Exact |
| Y12 | The G1 hop with the stage 1a profile | Exact |
| Y2s, Y2d | Played Factory B1 saves (SNES with chests; DS at `0x4D`) | The Factory save ban among the reasons |
| Y9 | Unit tests | Not rerun |
| Y21 played | A DS walk-out at `0x45` | Not playable, described below |

## Plan misses

- **Y3.** The A9d save's Factory chests also reject, because the review scoped
  S3 to the arrive hop. Every planned reason is present.
- **The SNES `0x49` save.** The End of Time save point saves at `0x49` when
  the leader stands on the exact tile, so the B7 refusal was positional. The
  story-crossing planner called `0x49` never observed natively.
- **Two swaps.** The plan's Crono, Lucca, Robo layout needs two Party-screen
  swaps.
- **S0-2.** No `0x42` world save on either platform.
- **Y21.** The `0x45` door scene walks the party up the gate stairs with no
  player control. No walk-out window was found on this route, so the copies
  assumption held where it was tried.
- **Chests 125 and 131.** Chest 125 needs the crane belts. Chest 131 cannot be
  revisited after the escape.
- **Chest messages.** Opened chests are silent on SNES. DS says "It's empty!".
- **The boot "Hey" box.** On a `0x4D` save point, an A press meant to close
  it opens the Save screen on both platforms.

## Failed attempts

- **S0-2 saves.** Both tries entered Proto Dome, and nothing was saved.
- **Chest 125.** The DS branch was grabbed into three crane battles, all won,
  and carried away twice. It was abandoned without a save and reloaded from
  the B1 checkpoint.
- **A DS B1 save.** It did not save at (32.0,22.06); a retry from
  (32.25,22.56) worked.
- **SNES R-Series.** The first `bt.py` run hit its 590 s timeout with one
  enemy at 2 HP. A second run finished the battle.
- **Save menus.** Two save-point A presses opened Save screens, the SNES one
  up to "Erase old save?" for slot 2. Both were backed out, and nothing was
  saved.
- **Party screens.** Stray A presses selected Marle once on DS, which was
  cancelled, and re-opened Gaspar's talk once on SNES. No swap was applied.

## Checks

- **Transport.** [Transport cases](../../data/archive/story_crossing_3b_transport_cases.json)
  holds 8 cases:
  - the four arrive returns;
  - the two continuation hops;
  - the two chain hops.

  Each declares its sidecar, and all pass.
- **Reloads.** The [reload manifest](../../data/story_crossing_3b_reload_cases.json)
  holds 35 cases, and all [pass](../../data/story_crossing_3b_reload_validation.json).
  - 319 of 368 regions are exact.
  - The 18 DS character regions differ only by the eight triples copied from
    [the stage 2a manifest](../../data/story_crossing_reload_cases.json).
  - Twenty-nine reloads of save-point saves declare exact per-case location
    triples. Two DS boots of arrive outputs also declare the locals the boot
    regenerated, following `story-crossing-2b-ds-A9e`.
- **Release check.** `release_check` passes: 61 manifests and 953 cases.
- **Catalog test.** `test_scenario_catalog_references_existing_files_and_every_manifest`
  failed until `data/release_scenarios.json` referenced the two new manifests.

## Limits

- **Audio** was never heard. The song checks rest on save bytes.
- **Robo-active rosters** were recorded but refused by the 3b window.
- **Factory chests** 124–130, 147 and 148 are not covered by play.
- **Leg I** started at Factory B1 saves, not at a fresh `0x3C` world output.
- **Local data.** Raw saves, captures and screenshots remain ignored under
  `local-data/runtime-probe/story-crossing-3b-20261003/`.
