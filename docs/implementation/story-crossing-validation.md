# Story crossing stage 2a: gameplay gate — October 1, 2026

[Evidence guide](evidence-guide.md) · [Stage 2a plan](../research/story-stage2-plan.md#gameplay-gate-2a) · [Operator guide](operator-guide.md#experimental-story-crossing-stages-2a-and-2b) · [Stage 1a gate](story-history-validation.md)

Status: the story-crossing profiles were retired on October 17, 2026 and replaced by the
campaign profiles (M7). This record stands as history.

The gate passed with one plan miss about the Arris Dome passages. Both legs played
the counter from `0x33` to `0x37` on one platform and returned it in one
conversion. The other platform read the carried state:

- The Bike Key was in the key items.
- Doan said his line for after the Bike Key, and his first scene did not play again.
- No Guardian battle started.
- The opened chests stayed empty.
- The party stood on the written world tile, and walking into Arris Dome and out
  again landed on the native exit tile.

Each return wrote exactly the declared bytes. It stripped exactly the one Bike
Key loss. The continuation hops wrote an empty story delta. All 13 reachable
controls were rejected with the reasons the plan names, and none wrote an output
file. No converter code or write ownership changed.

The [route record](../../data/story_crossing_runtime_validation.json) lists every
hash, step, control and failed attempt. All runtime work used the
[runtime harness](runtime-harness.md) from a shell, with ordinary input only.

## Declared before play

The `declarations.log` in the block directory holds the plan's expectations,
written before any session or conversion. It also holds each later amendment,
written before the step it covers.

- **Inputs.** The plan's five saves, copied read-only, with matching hashes:
  S-2300, S-2300-all, D-2300, S-Marle-all and D-Marle.
- **Battle Mode.** Wait. The SNES settings bytes read `80 A0 01` in every S-2300-all
  slot. The DS config is template-owned, and an earlier block confirmed WAIT on the
  D-2300 lineage. The DS Config screen was not reopened.
- **Replay.** The Leg B anchor is byte-identical to the stage 1a Leg A anchor. So
  the stage 1a SNES lineage from the anchor to B-ok (chests 109 and 111) was
  replayed frame-exactly with `rt replay`. Both frozen saves equal stage 1a's byte
  for byte.

## Leg A: DS plays 33 → 37, then DS → SNES

| Step | Result |
|---|---|
| Anchor S-2300 → D-2300 | W1 only, no story write. Output events equal D-2300's; the sidecar carries the crossing `profile_id` |
| DS play | Described below the table |
| Return onto S-2300-all with the anchor sidecar | Writes `0x000` 33→37, `0x00E` 00→E0, `0x01B` 00→01, `0x0A4` 00→41 and `0x0EC` 00→61. Also the Bike Key `D5` ×1 at bag index 13 and the three tuples. No other event byte changed, and slots 2 and 3 are unchanged. The stripped loss is exactly `key_item[0x5006]` |
| SNES checks | Described below the table |

**DS play.**

1. Lab 16: chests 109, 110 and 111.
2. Arris Dome: Doan's scene (counter `34`). Walked out for the kept `34` world save.
3. Enertron, then a save-point save (the N9 source).
4. The Guardian. It was won on the second attempt (counter `35`).
5. The food locker scene with the Seed, the memo, and chest 208.
6. The rat, caught on the first chase.
7. Walked out with the Seed for the Seed world save (the N3 source).
8. The right console only, then the Command Central scene (counter `36`).
9. Doan's Bike Key (counter `37`), then a world save at (56,45).

**SNES checks.**

- **Position.** The reload stood at (56,45). Walking into Arris Dome and straight
  out landed on (56,45). The next world save held primary (0x1F2,56,45) and
  secondary (0xD6,49,31,0), the native SNES exit tuple.
- **Key items.** The menu lists "Bike Key : 1".
- **Doan and the Guardian.** Doan's first scene did not play again. Doan said
  "They've got more powerful robots over there…", his line after the Bike Key.
  Walking through the Guardian room started no battle.
- **Chests.** Pressing A on chests 208, 109, 110 and 111 gave no message, and the
  bag and gold were unchanged.
- **Right door.** The right door in 0xD8 is open.
- **Lab 32.** With the Bike Key, A on the jet bike started Johnny's scene. The race
  was not started in this lineage.

## Leg B: SNES plays 33 → 37, then SNES → DS

| Step | Result |
|---|---|
| Anchor D-2300 → S-2300-all | W1 only. Byte-identical to the stage 1a A1 anchor |
| SNES play | Chest 110 on top of the replayed B-ok. Then the same Arris Dome route with **both** consoles. The Guardian was won on the first attempt. World save at (56,45) |
| Return onto D-2300 with the anchor sidecar | Writes `0x000` 33→37, `0x00E` 00→E0, `0x01B` 00→01, `0x0A4` 00→61 and `0x0EC` 00→61. Also `0x5006` ×1 at key entry 2, the tuples, and `0x2052..0x2055` = (448, 360). The stripped loss is exactly `key_item[0xD5]` |
| DS checks | Described below the table |

**DS checks.**

- **Position.** The reload stood at (56,45), with the world copies matching. In and
  out of Arris Dome landed on (56,45). The next world save held secondary
  (0xD6,50,30,0), the native DS exit tuple.
- **Key items.** The Key Items tab lists Jetbike Key.
- **Doan and the Guardian.** Doan's first scene did not play again. Doan said
  "They've got even more powerful robots in that dome…". No Guardian battle started.
- **Chests.** Chests 208, 109, 110 and 111 each said "It's empty!".
- **Lab 32.** Johnny's scene started. His question "Do you shiny axels know how to
  ride?" was answered No, and no event changed.
- **Extras.** `0x20AC` and `0x20AE` equal D-2300's in the output and in the
  game-written saves. This was checked offline; the Extras menu was not opened.

## Continuation

| Hop | Result |
|---|---|
| C1: Leg A's SNES position-check save plus Lab 16 battles and a world save at (33,47). SNES → DS onto the Leg A DS source with the A3 sidecar | Empty story delta: 0 event bytes and no key write. Only the tuples and the world copies (264, 376) change |
| C2: the DS immediate save of the C1 output, with no play. DS → SNES onto the C1 source with the C1 sidecar | Empty story delta |

At every return, the output story record equals the source's except
`0x051`/`0x054`/`0x055` and the inn tuple `0x166..0x16C`. Both continuation
outputs passed the position check with Lab 16 West: in and out landed on (33,47).

## Negative controls

Every control exited with status 2, wrote no output file, and named the
reason.

| # | Source of the control | Reported reason |
|---|---|---|
| N1 | Crossing anchor S-Marle-all onto D-Marle | W2: counter `0x21` and map `0x1F1` for both saves. W3 also fires on the D-Marle template |
| N2 | Played: the continuation lineage, Johnny's race (lost), Proto Dome and Robo (Marle stayed behind), then a world save at (114,51) | W2 counter `0x3C`. D3′ "roster, joined mask, story events 0x148, 0x150, 0x154" |
| N3 | Played: the Seed world save at `0x35` (it is reachable) | W2 "counter 0x35 is not a window value", W10 "holds the Seed", W6 |
| N4 | The kept `34` save with the A1 sidecar, onto the A3 output | D2 fork, plus D7, W6, W8 and W10 |
| N5 | S-2300-all slot 1 with the A3 sidecar | The sidecar does not bind: "timer is 7033, below the exported 9285" |
| N6 | Played: S-2300-all slot 1, ground for 11 battles until every lineage marker reached the export's | The sidecar bound. W2 "story counter fell from 0x37 to 0x33", and W6 (Bike Key missing). D6 and W10 also fire |
| N7 | Synthetic: Leg A's source with `0x2166 \|= 0x08` | W3 only |
| N8 | The A3 pair onto S-2300-all plus one battle and a save | D2 fork, plus W8 |
| N9 | The DS Arris save-point save | G3. W2, W3 and D3′ also fire |
| N10 | Played: Leg A's source plus Lab 16 East chest 112 | D5 "0x00F&01 is nominated only" |
| N11 | The A3 pair with the stage 1a profile | D3 "outside stage 1a: counter, keys, story events 0x000, 0x0A4, 0x0EC" |
| N12 | The B3 pair without a sidecar | A1 "not a first-hop pair" and A2. The anchor's Bike Key loss is not stripped |
| N13 | Synthetic: Leg A's source with the Bike Key entry zeroed | W10 |
| N14 | Not reachable | `test_story_crossing.py::test_magic_access_must_agree_with_the_tech_plan` |

## Plan misses

- **Passages.** The plan expected the left passage closed in Leg A and open in
  Leg B. In play:
  - The right console (`0x0A4&40`) opens the right door in 0xD8.
  - The left console (`0x0A4&20`) **closes** a walkway in 0xD8 between the rafters
    exit and the console area: collision (35–36, 35–38) becomes solid.
  - With both consoles on, the native SNES Leg B save and the converted DS save
    show the same solid band. Pressing the left console again on DS (`61→41`)
    reopened it.
  - The 0xD9 → 0xDC door stays closed in both states.

  The carried bit therefore behaves on DS as natively. The plan's description of
  the passages was wrong.
- **Order inside Arris Dome.** The Guardian comes first, in 0xDB on the way to the
  food locker. The Seed is taken in the food locker scene (counter `35`). Counter
  `36` is set by the Command Central dialogue, not in a Seed room.
- **Lab 32 on SNES.** A stalled battle driver passed Johnny's Yes/No prompt with A
  presses. The race starts only when the bike is mounted, so it was not started.
  Event `0x154` (a 2b byte) still went 00→01 in that check lineage. Nothing was
  converted from that lineage.
- **Secondary tuple.** After the Arris exit, this block's DS saves held
  (0xD6,49,30,0) or (0xD6,50,30,0), depending on the exit column. The SNES saves
  held (0xD6,49,31,0). The secondary is copied unchecked, as planned.

## Checks

- **Transport.** [Transport cases](../../data/archive/story_crossing_transport_cases.json):
  2 anchors, 2 played returns and 2 continuation hops. Each return declares its
  sidecar. All pass, and `expected_output_sha256` equals the played file.
- **Reloads.** The [reload manifest](../../data/story_crossing_reload_cases.json)
  has 35 cases, and all [pass](../../data/story_crossing_reload_validation.json).
  - 350 of 363 regions are exact.
  - The 13 DS character regions differ only by the eight reviewed triples, copied
    from the stage 1a manifest.
  - Reloads of save-point saves are excluded, because their location bytes
    differ by design.
- **Release check.** `release_check` passes: 49 manifests and 651 cases.
- **Catalog test.** `test_scenario_catalog_references_existing_files_and_every_manifest`
  failed until `data/release_scenarios.json` referenced the two new manifests.

## Failed attempts

- **DS Guardian, attempt 1.** Lost: no HP items, and Marle ran out of MP. Stopped
  without saving.
- **DS Guardian, attempt 2.** It replayed attempt 1 identically up to the same KO.
  The driver's revive landed, but its next item selection failed. It was backed out
  by hand and the driver restarted, now with Ether use; the battle was won.
- **DS save after `rt route`.** The DS save run right after `rt route` made no save.
  Its stray inputs walked the party back into Lab 16 East. The save was then made
  step by step.
- **N2, attempt 1.** After the race, chained Mutant battles left the party without
  healing. Holding L+R did not flee in Wait mode. Stopped without saving. The retry
  bought Mid Tonics and Revives at Trann Dome.
- **Abandoned re-check.** A re-check reload (snes-A4f) was abandoned without saving.
- **Route loops.** `rt route` looped between rooms and unreachable world exits.
  Stepwise routes and manual walks were used instead.
- **Interruption.** An API rate limit paused the agent once. The sessions stayed
  paused and were resumed.

## Limits

- **Coverage.** Only the window's own route was played. The Seed save was tested
  on DS only.
- **Thefts.** Lab 16 enemies stole gold in battle on both platforms. This is route
  gameplay; it is not a conversion effect.
- **Local data.** Raw saves, captures and screenshots remain ignored under
  `local-data/runtime-probe/story-crossing-20260930/`.
