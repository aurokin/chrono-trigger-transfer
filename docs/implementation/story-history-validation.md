> Historical record: `chrono_trigger.ds.source_inventory` was retired on November 15, 2026; the campaign profiles supersede it.

# Story history stage 1a: gameplay gate — September 30, 2026

[Evidence guide](evidence-guide.md) · [Stage 1a plan](../research/story-stage1-plan.md#3-gameplay-gate-the-entry-to-1b-and-stage-2) · [Operator guide](operator-guide.md#experimental-story-history-stage-1a)

Status: the story-history profiles were retired on October 17, 2026 and replaced by the
campaign profiles (M7). This record stands as history.

The gate passed. It ran both legs and all ten negative controls. Every
admitted bit that was set by ordinary play on one platform arrived on the other
platform, and the game read it there:

- Opened chests stayed open. Pressing A on them gave no second item.
- A Truce Inn NPC spoke the line that follows a first talk.

The return conversions wrote exactly the played bits and nothing else. Every
control was rejected with the reason the plan names, and no control wrote an
output file. No converter code or write ownership changed. The
[route record](../../data/story_history_runtime_validation.json) lists every
hash, step, control and failed attempt. All runtime work used the
[runtime harness](runtime-harness.md) from a shell, with ordinary input only.

## Declared before play

The `declarations.log` in the block directory holds the plan's expectations,
written before any session started. It also holds each later amendment, written
before the step it covers.

- **Inputs.** These are the plan's five saves, copied read-only with matching
  hashes: S-Marle, D-Marle, S-2300, D-2300 and S-1000.
- **SNES templates.** The SNES writer needs all three slots valid. Each SNES
  input therefore got an all-slot template, built with ordinary world-menu saves
  to slots 2, 3 and 1, without moving. In each template, every slot's settled
  hash equals the input's. The S-2300 template is byte-identical to the
  [2300 A.D. arrival](future-arrival-validation.md) block's template.
- **Battle Mode.** Wait throughout:
  - The SNES settings bytes read `80 A0 01`.
  - The DS Config screen showed WAIT on the D-Marle lineage.
  - The D-2300 lineage was checked by the 2300 A.D. arrival block.

## Leg B: SNES → DS → SNES (NPC flag and chest 28)

| Step | Result |
|---|---|
| Anchor S-Marle → D-Marle, `ds.story_history_experimental` | Warning W1. The report lists no story writes. Output events equal D-Marle's. The sidecar carries the `profile_id` |
| DS play | Talked once to obj16 (22,26). It said the DS form of the first-talk line: "Oh, praise be! They found Queen Leene…". 0x144 became `08` at once. Chest 28 gave "Obtained Power Glove!". No inn rest. World save |
| Return onto the S-Marle template, `snes.story_history_experimental`, `--sidecar-in` | The delta was admissible and the fork check passed. It wrote `0x004` 00→10 and `0x144` 00→28. No other event byte changed. Slots 2 and 3 are unchanged. Power Glove ×1 |
| SNES checks | Described below the table. The checked save's events equal the immediate save's |

**Declaration miss.** The plan declared `0x144` 00→08. The DS game also set
`0x144&20` after the obj16 talk, so the byte became `28`. The traced producer is
obj16 fn3, and `28` matches the older native DS family. Both bits are admitted.
The return's declaration was amended before the conversion ran.

**In-game confirmation on SNES:**

- **NPC dialogue.** obj16's first talk said "The Queen has been through a
  lot! She's babbling about the oddest thing." Natively, this line comes only
  after a first "What a relief!" talk.
- **No second pickup.** Chest 28 is drawn open. In the native control the same
  chest is drawn closed (`chest28-open-zoom.png`, `chest28-closed-zoom.png`).
  Pressing A from below gave no message. The bag, gold and events were the same
  before and after. The bag holds one Power Glove; Crono, Marle and Lucca equip
  none. Frog's unjoined default record also holds one, and it is unchanged from
  every input.
- **Control miss.** The plan expected obj17 to say "What a relief!…". It said
  "Everyone was worried!…" instead and did not set `&04`.
  - A native control (S-Marle template, `0x144=0`, stopped without saving)
    showed that obj17's first talk is "What a relief!…".
  - That talk sets `&04` and then `&20`.
  - obj17's second talk is "The Queen has been through a lot!".

  So obj17 also reads the carried flags, and the plan's control assumption was
  wrong. Also, with `&20` carried, obj19 stood at (19.5,27) instead of its
  native (14.5,30). That is consistent with the traced obj19 fn0 read.

## Leg A: DS → SNES → DS (Lab 16 chests 109 and 111)

| Step | Result |
|---|---|
| Anchor D-2300 → S-2300 template | W1. The report lists no story writes, and the SNES keeps its own `0x051`/`0x054`/`0x055` and inn bytes. The output is byte-identical to the [DS switch chain](ds-switch-chain-validation.md) block's leg 1 `source_inventory` output |
| SNES play | "Got 1 Lode Sword!" (109), one battle, then "Got 1 Berserker!" (111). Chest 110 was left closed and Arris Dome was not entered. The world save B-ok differs from the immediate save only at `0x00E` 00→A0 |
| Return onto D-2300 with the sidecar | It wrote `0x00E` 00→A0 only. Location (27,55) comes from the template |
| DS checks | Chests 109 and 111 said "It's empty!", and the captures before and after are equal. Chest 110 said "Obtained Silver Bow!" (the DS name; it crosswalks to SNES `0x13` Lode Bow) and set `0x00E` to E0. A second A on it said "It's empty!". Lode Sword, Lode Bow and Berserker ×1 each |

The plan defines no separate mirror of Leg B. Leg A is the DS-origin
direction.

## Negative controls

Every control exited with status 2, wrote no output file, and named the
reason.

| # | Source of the control | Reported reason |
|---|---|---|
| N1 | S-Marle template plus one forest battle and a world save | D2 fork |
| N2 | The S-1000 template | D2 fork. The player-state guard also rejects, because the active party differs |
| N3 | D-Marle plus chest 28, saved at (35,26) | A2 at `0x004&10` and A1 "template holds pickups the source lacks: 0x004&10". A1 also reports "primary differs", see below |
| N4 | Fallback: a save at the Arris Dome save point after Doan | G3: map `0x0D6` and event `0x1CF`. It also gives D3 (counter) and D5 (`0x000`, scene `0x1CF`) |
| N5a | `--sidecar-in` set to the Leg A sidecar | "sidecar describes a snes-raw export, not a ds-raw source" |
| N5b | The same file placed as the discovered sidecar | C2 "story_history needs the located sidecar to bind…" |
| N6 | Sidecar from a `source_inventory` hop | D0 "…not written by a story_history hop (profile chrono_trigger.ds.source_inventory)" |
| N7 | B-ok plus Lab 16 East chest 112 ("Got 1 Ether!") | D5 "0x00F&01 is nominated only" |
| N8 | B-ok plus the Doan scene (`0x000` 33→34) and a world save | D3 counter, D5 `0x000&3F` |
| N9 | The Leg B return with no sidecar | A1 "primary differs", A2 `0x004&10`, `0x144&28` |
| N10 | Cannot be reached natively | `test_story_history.py::test_cleared_admitted_bit_rejects_in_both_modes` |

Notes on three controls:

- **N3.** The DS world-menu save recorded facing 0 whether the party walked
  into (35,26) downward or upward. D-Marle's facing 1 could not be reproduced,
  so A1 adds "primary differs".
- **N4.** The preferred variant needs a save point reachable without a story
  change. None is known in 600 A.D., or in 2300 A.D. before Arris Dome.
- **N6.** A plain `source_inventory` hop writes no sidecar; its output is
  byte-equal to the Leg B anchor's. The live sidecar came from rerunning that
  hop over a stale sidecar file, which a default profile replaces.

## Checks

- **Transport.** [Transport cases](../../data/archive/story_history_transport_cases.json):
  2 anchors and 2 returns. Each return declares its anchor sidecar. All pass,
  and `expected_output_sha256` equals the played file. The checker does not run
  the CLI's mandatory-sidecar rules (C1–C3). N5b, N6 and N9 cover those rules
  live.
- **Reloads.** The [reload manifest](../../data/story_history_reload_cases.json)
  has 27 cases, and all [pass](../../data/story_history_reload_validation.json).
  270 of 279 regions are exact. The 9 DS character regions differ only by the
  eight reviewed triples, copied from the switch-chain manifest. The N4
  save-point reload is excluded: its location region differs in bytes 12–14,
  the secondary tuple, as the campaign recorded for save-point saves.
- **Release check.** `release_check` passes: 43 manifests and 537 cases.
- **Catalog test.** `test_scenario_catalog_references_existing_files_and_every_manifest`
  failed until `data/release_scenarios.json` referenced the two new manifests.

## Failed attempts

- **B2 save.** The DS save ran right after `rt route` returned, and the game
  made no save; `rt freeze` refused it. The save was then made step by step.
- **Lab 16 West encounter.** On every replay from B-ok, it took two `fight.py`
  runs: the first ran 200 A pulses without an award.
- **N3 retry.** The second save still recorded facing 0.
- **N8, attempts 1–3.** Each was stopped without saving.
  1. After each win, `rt nav` and `rt route` read a stale leader slot and walked
     back into the respawning encounter. The sixth battle KO'd Crono and Lucca.
  2. `rt route` took the party back through the same encounter.
  3. Shadows KO'd Crono, and holding L+R did not flee in Wait mode.

  Attempt 4 followed N7's path and succeeded.
- **Plan expectations.** The obj17 control expectation and the `0x144` 00→08
  declaration both missed (see Leg B).
- **Interruption.** An API rate limit paused the agent during N7. The sessions
  stayed paused and were resumed.

## Limits

- **Coverage.** The gate exercised only chests 28, 109, 110, 111 and 112 and
  the `0x144` bits `&08`, `&20` and `&04`. The other admitted chests (9, 24,
  30, 208, 235 and 246) were not played.
- **Return shape.** Both returns went onto the original save. Neither return
  was chained further.
- **Unexplained.** In the native control, obj16 did not answer after obj17's
  talk. This is unexplained.
- **Local data.** Raw saves, captures and screenshots remain ignored under
  `local-data/runtime-probe/story-history-20260930/`.
