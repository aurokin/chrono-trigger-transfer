# Story crossing stage 2b: gameplay gate — October 2, 2026

[Evidence guide](evidence-guide.md) · [Stage 2b plan](../research/story-stage2b-plan.md#9-gameplay-gate-2b) · [Operator guide](operator-guide.md#stage-2b-robos-join) · [Stage 2a gate](story-crossing-validation.md) · [Stage 2c gate](story-crossing-2c-validation.md)

Status: the story-crossing profiles were retired on October 17, 2026 and replaced by the
campaign profiles (M7). This record stands as history.

The gate passed for both legs, every reachable control and both play-ons, with
two amendments and one plan miss in the equipment step:

- **Leg A** played the race on DS, the join on SNES with Lucca staying, and
  wrote the join onto DS.
- **Leg B** played the race on SNES, the join on DS with Marle staying, and
  wrote the join onto SNES.
- **Rosters.** Each game-written join roster equals step 0's layout for its
  platform and choice. Each converted join wrote that roster, and the receiving
  game's later saves kept it.
- **Swaps.** The swap round trips on both receiving platforms equal step 0's
  game-made swaps.
- **Play-on.** Both play-ons reached the End of Time exchange without
  conversion. Their rosters equal the native campaigns' at every save point, and
  the exchange applied every joined member.
- **Equipment step.** Robo's weapon cannot change before the Factory. The armor
  and accessory changes travelled, and SNES recomputed Robo's battle bytes.

Each return wrote exactly the declared bytes and stripped exactly the
membership loss on the two join hops. The continuation hops wrote an empty story
delta. All 13 reachable controls exited with status 2, wrote no output and named
the plan's reason, and P2 passed. No converter code or write ownership changed.

The [route record](../../data/story_crossing_2b_runtime_validation.json) lists
every hash, step, control, plan miss and failed attempt. All runtime work used
the [runtime harness](runtime-harness.md) from a shell, with ordinary input only.
Step 0 was recorded earlier
([native rosters](../../data/story_stage2b_native_rosters.json)).

## Declared before play

The `declarations.log` in the block directory holds the plan's expectations,
written before any session or conversion, and each later amendment, written
before the step it covers.

- **Inputs.** The plan's five saves (S37, D37, N2-source, the C2 origin and the C2
  sidecar), copied read-only with matching hashes, plus the native and step-0
  references.
- **AM1.** The plan names "S37-all" without a path. S37 already holds three
  valid slots, so it served both legs. Every SNES output keeps slots 2 and 3
  unchanged.
- **Battle Mode.** Wait. The SNES settings bytes read `80 A0 01`. The DS setting
  is template-owned and was not reopened.
- **Harness.** Master `701ee8d`. Host load made RetroArch's UDP replies arrive
  after the client's fixed 2 s, so a block-local `sitecustomize.py` waits up to
  8 s for each reply. Commands are still sent once; inputs are unchanged.

## P0: the N2 join, offline

N2-source → DS onto the C2 origin with the C2 sidecar writes exactly:

- `0x000` 37→3C, `0x148` 00→0F, `0x150` 00→05, `0x154` 00→09;
- roster `00 03 02 82 01 80 80 80 80` (equal to DS-M) and joined E8→F8;
- `0xD5A` 17→1F, `0x20AE` 17→1F and registry byte 3 (`0x20BE`) 00→03. Byte 1
  (`0x20BC`) 01→03 comes from Marle's second tech, through the ordinary tech
  plan;
- the tuples (`0x1F2`,114,51) and the copies (912, 408).

The report lists no loss: exactly the membership loss was stripped.

## Leg A: DS race, SNES join with Lucca staying

| Step | Result |
|---|---|
| A1: anchor S37 → D37 | W1 only, no story write. The output differs from D37 only in checksum, save count and timer |
| A2: DS play | A frame-exact replay of step 0's `ds-01` reproduced its Arris save (only checksum, save count and timer differ). A replay of `ds-02` to the end of the lost race, then chest 119 ("Obtained Mid-Potion!") and a world save at (63,35) |
| A3: return onto S37 | Writes exactly `0x00F` 00→80, `0x154` 00→09 and the tuples. Slots 2 and 3 unchanged. No stripped loss |
| A4: SNES checks | Chest 119 gave no message. Walking 0xDF past the bike into 0xE0 started no scene and no race |
| A5: SNES join | Described below the table |
| A6: join onto the A2 save | Writes exactly `0x000` 37→3C, `0x148` 00→0F, `0x150` 00→0E, roster `00 03 01 02 81 80 80 80 80`, joined E8→F8, `0xD5A` and `0x20AE` 17→1F, registry byte 3 00→03, the tuples and copies (912, 408). Exactly the membership loss stripped |
| A7: DS battles, DS → SNES | Empty story delta (tuples only) |
| A8: SNES immediate save, SNES → DS | Empty story delta |

**SNES join (A5).**

1. Ethers and Marle's Aura before the 0xE0 Mutants; a world checkpoint at
   (81,31); a Shelter.
2. Proto Dome battle 1 (`0x150` →04). Battle 2 (`&08`) started only after
   repeated walks into the robot row from (55,33).
3. Robo from below, the repair scene, the name entry ("AAbo", fixed to "Robo"),
   then **Lucca** at "Who will stay behind?" (`0x150` →0E, counter 37→3C).
4. Out to (114,51) without a battle, and a world save.

**Byte comparisons.** The game-written roster is `00 03 01 02 81 80 80 80 80`
with joined F8, equal to SNES-L and to native `d10`. The whole-slot diff against
the A4 immediate save changes only the roster, joined mask, events `0x000`,
`0x148`, `0x150` (and the excluded `0x1EE`), location, player state, song
`0x5AE` and battle cursor `0x821`. Robo's block is unchanged. There are no SNES
join bytes.

**DS join checks (A6).** On the reload of the immediate save:

- **Party.** Crono, Robo (LV10, 235/235, MP 24) and Marle.
- **Robo's status.** Tin Arm, Iron Helm, Titanium Vest, Guardian Bangle; attack
  39, defense 74 and the other stats and EXP equal to the SNES source.
- **Proto Dome.** No battle at either former battle spot, no broken Robo, no
  scene at the platform, and Lucca standing in the room. Out of the dome, the
  party landed on (114,51).
- **Battle.** In 0xE0, Robo cast Rocket Punch on a Mutant (105 → 52 HP); the
  battle was won. Cure Beam, cast from the field Techs menu, healed Crono to
  full.
- **Lab 32.** Walking 0xDF from the east to Johnny and his gang started no scene
  and no race.
- **DS Extras.** The title-screen Dojo, loading slot 1, names entry 025 Rocket
  Punch and 026 Cure Beam. `0xD5A`, `0x20AE` and registry byte 3 were checked
  offline.
- **Swap round trip** (branch). Lucca's swap gave `00 03 02 01 82`; Marle's swap
  back gave `00 03 01 02 81`. These equal step 0's SNES-L-swap and SNES-L-back.

**Play-on on DS (A9, no conversion).** This continued from the A6 immediate
save.

| Save | Counter | Roster | Native |
|---|---|---|---|
| N5 source (world, after entering the Factory) | `3C` | `00 03 01 02 81 80 80 80 80` | — |
| Factory B1 save point | `3C` | the same | `d11`, `d12` (tuples equal `d11`'s) |
| Factory B1 save point after grinding | `3C` | the same | `d12` |
| End of Time save point, after the exchange | `49` | `00 01 02 82 81 03 80 80 80` | `d13` (counter `4D`) |

- **Route.** The Factory with Robo at the consoles, crane-belt grinding to
  13/13/13, and the R-Series won on the first attempt by Crono and Marle. Lucca
  rejoined at Proto Dome, then the gate to the End of Time.
- **Exchange.** Gaspar's Party screen offered Robo, Marle and Lucca (Crono is
  fixed). Four swaps were applied, ending with Crono, Marle and Lucca and Robo in
  reserve. The live roster block kept the old order during the screen, and the
  save wrote the final one.

## Leg B: SNES race, DS join with Marle staying

| Step | Result |
|---|---|
| B1: anchor D37 → S37 | W1 only, no story write |
| B2: SNES play | The replay of step 0's `snes-02` desynced in Lab 16 (a failed attempt); continued by hand. Chest 119, a world save (the P2 source). Johnny's scene without mounting (`0x154` 00→01), a world save (the N6 source). The race, lost (`0x154` →09), a world save at (63,35) |
| B3: return onto D37 | Writes exactly `0x00F` 00→80, `0x154` 00→09, the tuples and copies (504, 280) |
| B3: DS checks | Chest 119 said "It's empty!". Walking past the bike started no scene and no race |
| B4: DS join | Shelter; both Proto Dome battles; Robo; "RoboAA" fixed to "Robo"; **Marle** at the default cursor. World save at (114,51) |
| B5: join onto the B2 save | Writes exactly `0x000` 37→3C, `0x148` 00→0F, `0x150` 00→0D, roster `00 03 02 82 01 80 80 80 80`, joined E8→F8 and the tuples. No DS bytes. Exactly the membership loss stripped. Robo's `0x41..0x4E` stay FF |
| B6: equipment step | Described below the table |

**Byte comparisons.** The DS game-written roster is `00 03 02 82 01 80 80 80 80`
with joined F8, equal to DS-M and to native `s06`.

**SNES join checks (B5).**

- **Party and status.** Crono, Robo (LV10, 235/235, MP 24) and Lucca. Robo has
  Tin Arm, Iron Helm, Titan Vest and Defender, attack/defense 39/74, and the DS
  source's stats and EXP.
- **Proto Dome.** As on DS: no battles, no broken Robo, no scene, Marle in the
  room, and (114,51) after leaving.
- **Techs and first battle.** The field Tech list shows RocketPunch and Cure Beam
  (usable). Cure Beam healed Crono to full. In Robo's first SNES battle (three
  Mutants), he cast Rocket Punch and the battle was won, after one abandoned
  attempt.
- **Swap round trip** (branch, AM2). Marle's swap gave `00 03 01 02 81` and
  Lucca's swap back gave `00 03 02 01 82`, equal to step 0's DS-M-swap and
  DS-M-back. This fills step 0's gap: a SNES swap from the Marle join layout.

**Equipment step (B6).**

1. After the first battle, a world save and SNES → DS: an empty story delta.
2. **Plan miss:** Robo's weapon list was empty. The Tin Arm is his only arm
   before the Factory. Instead, the armor became the Hide Tunic (defense 74 →
   47) and the accessory the Berserker Ring (defense 45, stamina 26). A world
   save and DS → SNES: an empty story delta. The output keeps the template's
   post-battle `0x41..0x4E` bytes.
3. On SNES, Robo's status shows the new equipment, attack 39 and defense 45.
4. In one battle, Robo had no command menu (Berserk) and attacked on his own. The
   battle record held the new equipment, defense 45 and newly computed effect
   bytes. Robo took 7 per Mutant hit.
5. During the battle, the stale bytes stayed in Robo's record. At its end, the
   game wrote the battle's values back, and the next save holds them.

The stale template bytes did not show in this battle. Robo's damage dealt was
not isolated, and no native battle with the same equipment was played.

**Play-on on SNES (B7, no conversion).** This continued from the equipment
check. Robo was re-equipped with the Titan Vest and Defender, as declared.

| Save | Counter | Roster | Native |
|---|---|---|---|
| Factory B1 save point | `3C` | `00 03 02 82 01 80 80 80 80` | `s07`, `s09` |
| End of Time save point, after the exchange | `4C` | `00 01 02 82 81 03 80 80 80` | `s10` (`s12` differs only in counter `4D`) |

- **Route.** The Factory, then the R-Series won at level 11 on the first attempt
  by Crono and Lucca. Marle rejoined at Proto Dome, then the gate to the End of
  Time. The save point refused to save until Gaspar's talks and one Spekkio talk
  (counter `4C`, as in `s10`).
- **Exchange.** "Who'll you replace?" offered Marle and Lucca with Robo in
  reserve; the play-on left it without a swap.
- **Apply check.** A frame-exact replay from the B1 save reached the identical
  screen. Lucca → Robo gave roster `00 01 03 82 81 02`; Marle → Lucca then gave
  `00 02 03 82 81 01`. Nothing was saved.

## Negative controls

Each control exited with status 2, wrote no output and named its reason. Each
also reports the player guard, because the membership loss is stripped only on
an accepted join.

| # | Source | Reported reason |
|---|---|---|
| N1 | Synthetic: the A5 source with joined E8 | J1 on the source and the planned output |
| N1 | Synthetic: the A5 source with `0x150` = 0C | J2 and J3 |
| N1b | Synthetic: the plan's slip roster `00 03 02 82 01 04 80 80 80` | J3 |
| N1b′ | Synthetic: the choice-consistent slip `00 03 01 02 81 04 80 80 80` | J3 |
| N2a | Anchor `s06` onto `d10` | A1: roster, primary, events `0x0A4` and `0x150` |
| N2b | Played: a SNES swap at `0x3C` (Leg B branch), world save | J6 "a party change between two saves at counter 0x3C", plus D3′ roster and J3 on the planned output |
| N3 | Synthetic: the A5 source with counter `0x37` | W11, J1, J2, J3 and D3′ |
| N4 | Unit test | `test_an_unconfirmed_target_party_with_a_robo_gain_still_rejects` passes |
| N5 | Played: the A9 DS lineage entered the Factory (`0x058` 00→04), left, world save | "not supported in the 2b window: entering the Factory (0x058)" |
| N6 | Played: Johnny's scene without the race (Leg B) | "Johnny's race was won or not run (0x154)" |
| N7 | A6 without a sidecar argument | A1 "not a first-hop pair: roster, joined, primary, events" |
| N8 | A6 with the stage 1a profile | D3 "outside stage 1a: counter, roster, joined mask, story events 0x000, 0x148, 0x150" |
| N9 | Unit test | `test_the_bike_key_and_the_join_in_one_return_reject` passes |

**P2** (positive). The Leg B world save holding only chest 119, SNES → DS with
the stage 1a profile and the B1 sidecar, passes. It writes exactly `0x00F`
00→80.

## Plan misses

- **S37-all** had no path (AM1).
- **The weapon** cannot change before the Factory; the equipment step changed
  armor and accessory instead.
- **SNES `0x41..0x4E`.** The battle computes the effect bytes from the equipment
  and writes them back at its end. The stale cache the plan worried about did not
  show in the one battle played.
- **The SNES second Proto Dome wave** started only after repeated walks into the
  robot row. The N2 lineage skipped it the same way.
- **N2b** was played on the Leg B SNES swap branch (AM2). The Leg A SNES lineage
  stood west of Lab 32.
- **N7.** `--sidecar off` is a usage refusal for the story profiles. The control
  ran with no sidecar argument.
- **Name entry.** The A presses that advance dialogue type letters into Robo's
  name on both platforms. They were deleted before START. The SNES name
  terminator `0x5C6` stayed `00` in A5; N2's change followed its retyping.
- **Lab 32 on the SNES side of Leg B** is native there; the converted race state
  was checked in A4 and B3.
- **DS join side effects** `0x20AC` and `0xD6F` stay template-owned (plan risk
  2). Menus, battles, swaps and the Dojo showed no effect.
- **End of Time saves.** The SNES save point refused until counter `4C`, as
  natively. The DS save point accepted a save at counter `49`, but only on exact
  tiles reached with single-frame steps.
- **The SNES X-menu exchange** at counter `4C` only reorders the active members.
  The reserve swap is Gaspar's one-time screen, reached again by replay.

## Failed attempts and deviations

- **SNES replay (B2).** The `snes-02` replay from the B1 output desynced in Lab
  16 West. The cause was not isolated. Play continued by hand.
- **Battle drivers.**
  - A zsh wrapper passed `--aura 2` as one argument, and the `fight.py` fallback
    then chose menu rows blindly. Twice this was won anyway; once (A4) Crono was
    KO'd and the battle was finished with techs.
  - `snes-B5b`: Robo's first SNES battle was abandoned at Robo 11 HP after reply
    timeouts and the same fallback. It was stopped without saving and retried as
    `snes-B5c` from the same frozen save. The fallback was then removed.
- **Timeouts.** A DS world save broke off inside the save menu and was re-run.
- **Refused reload.** One SNES reload was refused (port busy). No session was
  created.
- **N7** first ran with `--sidecar off` (a usage refusal). Its folder is kept.
- **Deviations.** AM1, AM2, the reply-wait patch, `snes-B5c` started with
  `rt new` on the frozen file, and the equipment step without a weapon change.
- **Play-ons.** No fight was lost.
  - SNES: one R-Series driver run started with no menu after stray A presses, and
    was continued.
  - DS: the B3 password and a crane code were entered too early and repeated. One
    driver loop with Robo at 0 MP was stopped.

## Checks

- **Transport.** [Transport cases](../../data/archive/story_crossing_2b_transport_cases.json)
  holds 12 cases:
  - 2 anchors;
  - 4 played returns (2 race hops and 2 join hops);
  - 4 continuation hops, including the equipment step;
  - P0 and P2.

  Each return declares its sidecar. All pass, and `expected_output_sha256`
  equals the played file.
- **Reloads.** The [reload manifest](../../data/story_crossing_2b_reload_cases.json)
  holds 46 cases, and all [pass](../../data/story_crossing_2b_reload_validation.json).
  - 452 of 481 regions are exact.
  - The 21 DS character regions differ only by the eight triples copied from
    [the stage 2a manifest](../../data/story_crossing_reload_cases.json).
  - Seven reloads of save-point saves declare exact per-case location triples,
    as in the native campaigns. One DS End of Time reload also declares five
    locals bytes, which have no native precedent.
- **Release check.** `release_check` passes: 53 manifests and 779 cases.
- **Catalog test.** `test_scenario_catalog_references_existing_files_and_every_manifest`
  failed until `data/release_scenarios.json` referenced the two new manifests.

## Limits

- **One battle** tests the SNES equipment cache, and Robo's damage dealt was
  not isolated.
- **The weapon** side of the equipment step is untested.
- **Audio** was never heard.
- **Local data.** Raw saves, captures and screenshots remain ignored under
  `local-data/runtime-probe/story-crossing-2b-20261002/`.
- **The DS exchange** was not read live: only the save shows its result.
