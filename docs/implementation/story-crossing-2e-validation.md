# Story crossing stage 2e: gameplay gate — October 3, 2026

[Evidence guide](evidence-guide.md) · [Stage 2e plan](../research/story-stage2e-plan.md#5-gameplay-gate-2e) · [Operator guide](operator-guide.md#stage-2e-from-the-end-of-time-to-medina) · [Step 0](../../data/story_stage2e_step0.json) · [Stage 3a gate](story-crossing-3a-validation.md) · [Stage 2d gate](story-crossing-2d-validation.md)

Status: the story-crossing profiles were retired on October 17, 2026 and replaced by the
campaign profiles (M7). This record stands as history.

The gate passed for both legs, their continuation hops and their chains to
Heckran, with two amendments and five plan misses. It is the first played
return from the End of Time save point to the 1000 A.D. world map.

- **Leg E.** DS played from the End of Time to Medina and returned `4D → 4E`
  to SNES. SNES then played Heckran Cave and Heckran and returned `4E → 51`
  to DS.
- **Leg F (the risk leg).** SNES played the same `4D → 4E` and returned it to
  DS. DS then played the cave and Heckran and returned `4E → 51` to SNES.

Each field→world return wrote exactly:

- the counter and the three Medina bits;
- the source's three location tuples;
- the save-point latch `0x1CF = 00`;
- on DS, the world copies and the mode bytes `0x204A`/`0x2050`/`0x2129` =
  `5`/`0`/`00`.

Each chain return wrote exactly the four cave and vortex events, the tuples
and, on DS, the copies. Each continuation hop wrote an empty story delta. No
key, roster or tech write occurred outside the transferred player state.

On the receiving platforms:

- every reload stood on the written tile with the "1000 A.D." label and, on
  DS, the 1000 A.D. minimap;
- Medina showed no arrival scene, and the End of Time pillar, save point,
  Gaspar and Spekkio behaved as after the grant;
- magic was cast in battle, and next-tech TP moved;
- the cave replayed no admitted ambush and no Heckran, and the vortex stayed
  usable.

On DS the End of Time locals, `0x2082 = 00` and `0xD58 = 3E` read back as saved
and caused nothing visible. The game's own re-saves made them native again.

All eleven controls rejected with status 2 and wrote no output. Ten matched
the implemented reason set exactly. X2 named the same four guards, but its
world-save test lists more problems, which is a plan miss. No converter code
or write ownership changed.

The [route record](../../data/story_crossing_2e_runtime_validation.json) lists
every hash, step, control, plan miss and failed attempt. All runtime work used
the [runtime harness](runtime-harness.md) from a shell, with ordinary input
only, one emulator at a time.

## Declared before play

The `declarations.log` in the block directory holds the plan's expectations,
written before any session or conversion, and each later amendment, written
before the step it covers.

- **Inputs.** k1-imm and k3-imm (step 0), the sidecar origins a3-imm and
  b3-imm, the K1 and K3 sidecars, the natives S-4E and D-4E, and X1's N11-src,
  A1 sidecar and B7p2, copied read-only with matching hashes.
- **Reason sets.** They come from `_CONTROLS_2E` in the planner tests, dumped
  per target format before the controls ran.
- **Battle Mode.** Wait, carried by the saves.
- **Harness.** Master `23c5bd7`. The block-local `sitecustomize.py` waits up to
  8 s for each RetroArch reply.

## Leg E: DS leaves the End of Time; the return lands on SNES

| Step | Result |
|---|---|
| E1: DS play from k1-imm | The pillar, the Medina arrival, the Imps' exit trigger, then a world save at (85,57) (E-src). Melchior's hut was not entered. E-src differs from k1-imm exactly as D-4E from D-4D |
| E2: return onto a3-imm, K1 sidecar | Writes exactly `0x000` 4D→4E, `0x199` 2E→AE, `0x19C` 00→20, `0x1A2` 00→01, `0x1CF` 80→00 and the tuples (`0x1F0`,85,57,3), (`0x024`,11,12,0), (`0x024`,7,4,1). Slots 2 and 3 are unchanged. Against S-4E: no event difference, equal tuples, and only bag order, `0x5AE`, save count and timer |
| E3: SNES checks | Described below the table |
| E4: the SNES immediate save back onto E-src | Empty delta |
| E5: SNES chain | The cave, Heckran (won on the first attempt) and Yes at the vortex, then a world save at (46,53). The return onto E-src with the E2 sidecar writes exactly `0x000` 4E→51, `0x1A3` 00→02, `0x1AE` 00→B7, `0x1F0` 00→01, the tuples and the copies (368, 424) |
| E6: DS checks | Described below |

**SNES checks (E3).**

- **Load screen.** Slot 1 reads "The Village of Magic", era "Present".
- **Position.** The boot was exact, on (85,57) beside the Heckran mountain,
  with the "1000 A.D." label.
- **Re-save.** The immediate re-save matches S-4E in events and tuples. It
  differs only in bag order, `0x5AE` (template `3E`, native `3C`), save count
  and timer.
- **Medina.** The Imps' house showed no arrival scene. A statue Imp said "Hut!
  Sir Magus". Medina village's first entry plays a camera scene, as on any
  native save, since S-4E's route never entered the village either.
- **The End of Time.** Gaspar's "Hey." call played. The X-menu Save opened on
  the save point and was backed out. Gaspar gave his post-magic talk. Spekkio
  said "Hi! Looking for some practice?". The pillar returned the party to
  Medina with no scene.
- **Battles.** Lightning, Ice and Fire were cast in Spekkio's fight (incident
  below). The chain's first-entry cave ambush ("Death to the Mystics'
  enemies!") was won with magic, and Marle and Lucca learned Antipode.

**DS checks (E6).**

- **Load screen.** Slot 1 reads "Fiendish Folk", era "Present".
- **Position.** The reload stood on (46,53) beside the Coastal Vortex, with
  the "1000 A.D." tag and the 1000 A.D. minimap.
- **Check branch.** Through the Telepod gate, the End of Time and the Medina
  pillar, Medina showed no scene and the counter stayed `0x51`. The cave gave
  no entrance scene and no battle at any admitted spot. Heckran's room was
  crossed with no battle, and "Jump in?" Yes returned the party to the world
  with no story change.
- **Magic.** A Guardia Forest battle was won with magic.

## Leg F: SNES leaves the End of Time; the return lands on DS

| Step | Result |
|---|---|
| F1: SNES play from k3-imm | The same route, then a world save at (85,57) (F-src). It differs from k3-imm exactly as S-4E from S-4D |
| F2: return onto b3-imm, K3 sidecar | Writes the five events, the tuples, the copies (680, 456), `0x204A` 2→5, `0x2050` 0→0 and `0x2129` 80→00, and nothing else. Against D-4E, the residual is exactly prototype PB's: the End of Time locals, `0x2082`, `0x209D`, `0xD58`, Leg B lineage bytes and bookkeeping. The report reads `continuation risky`, not blocked |
| F3: DS checks | Described below the table |
| F4: the DS immediate save back onto F-src | Empty delta |
| F5: DS chain (AF1) | The cave, Heckran (won on the second attempt) and Yes at the vortex, then a world save at (46,53). The return onto F-src writes exactly the four events and the tuples |
| F6: SNES checks | As in Leg E's DS checks, plus a Guardia Forest battle with magic |

**DS checks (F3).**

- **Boot capture.** A capture at boot equals the saved events, locals, tuples
  and techs. The End of Time locals read back as saved. The `0x2082` mirror
  read `00`, where D-4E's boot read `01`.
- **Position.** The reload stood on (85,57), with the "1000 A.D." tag and the
  1000 A.D. minimap.
- **Load screen.** Slot 1 reads "Fiendish Folk", era "Present".
- **Re-saves.** The immediate world re-save already wrote `0x2082 = 01`. After
  a visit to the Medina Portal house, the re-save matched D-4E in `0x2082`,
  `0x209D` and `0xD58`. Locals matched except `0x1FE`. The tertiary tuple
  differs because the house was entered from the world.
- **The End of Time.** Gaspar's "Hey!" call played. A on the save point opened
  the Save screen and was backed out. Gaspar gave his post-magic talk. Spekkio
  said "What do you want? You lookin' for some practice?", and No gave "Any
  time, friends." The pillar returned the party to Medina with no scene.
- **Battle.** The chain's first-entry ambush was won with magic. Next-tech TP
  went 160/150/160 → 158/148/158.

## Amendments

- **AF1.** Leg F's first chain attempt (`ds-F5a`) spent the party's MP in cave
  battles. The bag held no Shelter, and the Medina meal is outside the window
  (plan misses). The chain restarted from the field re-save: Melchior's shop
  sold three Shelters, the cave was replayed, and a Shelter was used at the
  cave save point.
- **AF2.** Declared because leaving the hut might set `0x19A&40`. It did not:
  `0x19A` stayed `00`.

## Controls

Each control exited with status 2 and wrote no output.

| # | Inputs | Verdict |
|---|---|---|
| X1 | Played: N11-src onto B7p2 with the A1 sidecar | Exact: the leave ban |
| X2 | Played: an End of Time save at `0x4E` on the E-src lineage, K1 sidecar onto a3-imm | Plan miss, described below |
| X3 | Synthetic: F-src without `0x199&80` | Exact |
| X4 | Synthetic template: b3-imm with `0x2050 = 2` | Exact |
| X5 | The E2 hop with the stage 1a profile | Exact |
| X6 | Synthetic: E-src at `0x4D` | Exact |
| X7 | Synthetic: E-src with `0x0A6&02` | Exact |
| X8 | Played fork: b3-imm, one Mid-Potion, a save-point save | Exact: "fork" |
| X9 | Unit test | Exact (22 control tests pass) |
| X10 | Synthetic: E-src at `0x57` on (`0x1F1`,31,56) | Exact: the era ban |
| X11 | Synthetic: E5-src with `0x1E0 = 57`, the Leg E chain hop | Exact |

**X2.** It reported the same four reasons as the unit test: the world-save
test, W2, the planned-output pair and the End of Time ban. The played save
holds `0x204A = 3`, `0x2050 = 2` and copies (904, 384), so its world-save test
lists seven problems where the synthetic one lists four.

## Plan misses

- **X2,** as described above.
- **The Medina meal.** The house Imp's "You folks hungry?" Yes sets
  `0x1A2&02`, outside the window, so a leg cannot use it to rest.
- **Medina village.** Its first entry plays a camera scene and sets
  `0x1A2&20`, outside the window. Both legs avoided the village.
- **DS routing.** `route` finds no path into Spekkio's room on DS. Walking up
  the door tile works.
- **DS Shelter.** At the cave save point the Shelter is listed white. A, A
  ("A Button: Use") and a target still use it.

## Failed attempts and incidents

- **Heckran on DS.** `ds-F5c` lost with Heckran at 1018 of 2100: no stance
  message was recognized. The retry `ds-F5d` equipped the bag's Silver Sword
  and Silver Bow and healed earlier, and it won. Its first driver run hit a
  wall-clock timeout mid-battle, and a second run finished the same battle.
- **`ds-F5a`.** The chain was abandoned after its save-point save, as AF1
  describes.
- **Spekkio's fight, twice.** On SNES a down press landed before the cursor
  appeared. On DS, extra A presses reopened the prompt. Both were check
  branches that were never saved. The fights were lost harmlessly and were
  used as magic checks.
- **Battle drivers.** One `bt.py` looped on Lightning with Crono at 1 MP. One
  helper used the Leg E healer column in the Leg F order. I stopped both
  processes, which were my own, and finished each battle by hand or with the
  corrected helper.

## Checks

- **Transport.** [Transport cases](../../data/archive/story_crossing_2e_transport_cases.json)
  holds 6 cases:
  - the two field→world returns;
  - the two continuation hops;
  - the two chain returns.

  Each declares its sidecar. All pass. The two field→world returns declare no
  `ancestry`, because their direct cases are the 3a K1 and K3 cases in another
  manifest.
- **Reloads.** The [reload manifest](../../data/story_crossing_2e_reload_cases.json)
  holds 25 cases, and all [pass](../../data/story_crossing_2e_reload_validation.json).
  - 244 of 266 regions are exact.
  - The 16 DS character regions differ only by the eight triples copied from
    [the stage 2a manifest](../../data/story_crossing_reload_cases.json).
  - Five reloads of save-point saves declare exact per-case location triples.
    One of them, the X2 source, also declares the locals its boot cleared, as
    `story-crossing-2b-ds-A9e` does.
- **Release check.** `release_check` passes: 59 manifests and 910 cases.
- **Catalog test.** `test_scenario_catalog_references_existing_files_and_every_manifest`
  failed until `data/release_scenarios.json` referenced the two new manifests.

## Limits

- **Audio** was never heard. The music check rests on RAM and save bytes.
- **Leg G**, `4D → 51` in one hop, was not run. `4D → 57/5A` stayed banned in the 2e window.
- **Medina NPCs.** The house Imp's ordinary dialogue on SNES was not reached.
- **Local data.** Raw saves, captures and screenshots remain ignored under
  `local-data/runtime-probe/story-crossing-2e-20261003/`.
