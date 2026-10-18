# Story crossing stage 3a: gameplay gate — October 3, 2026

[Evidence guide](evidence-guide.md) · [Stage 3 plan](../research/story-stage3-plan.md#4-gameplay-gate-3a) · [Operator guide](operator-guide.md#stage-3a-spekkios-grant-at-the-end-of-time) · [DS probe](../../data/story_stage3_ds_probe.json) · [Stage 2d gate](story-crossing-2d-validation.md)

Status: the story-crossing profiles were retired on October 17, 2026 and replaced by the
campaign profiles (M7). This record stands as history.

The gate passed for step 0, both legs and both continuation hops, with three
amendments and seven plan misses. It is the first converted play of a
save-point save and of a cross-platform magic grant.

- **Step 0.** R1 replayed B7's Factory route on DS from A9b. The new End of
  Time save D-4C anchors with B7p2 both ways with W1 only. R2 recorded the
  native grant on both platforms (S-4D, D-4D).
- **Leg A.** DS played Spekkio and returned `4C → 4D` to SNES.
- **Leg B.** SNES played Spekkio with the active party reordered and returned
  it to DS.

Each return wrote exactly the counter, `0x0E1&02` and the tech unit, and on DS
the Extras tech list. No location, field byte, DS mode byte, world copy or
local was written, and `0x20B6` kept the template's value. Each continuation
hop wrote an empty story delta. On both receiving platforms:

- the reload stood on the save point;
- the Tech menu listed Lightning, Ice and Fire;
- Spekkio gave the post-grant "practice" talk, not the ceremony;
- all three spells were cast in his fight, which was then lost;
- the Medina pillar opened and Medina set `0x4E`;
- one battle moved next-tech TP.

On DS, the Extras Dojo listed the new techs, and the reordered party's locals
were native.

All 17 controls exited with status 2 and wrote no output. Fourteen rejected
with exactly the expected reason set. N1 and N3 rejected with a different set,
and both are plan misses. N12 added only the usual first-hop sidecar hint. No
converter code or write ownership changed.

The [route record](../../data/story_crossing_3a_runtime_validation.json) lists
every hash, step, control, plan miss and failed attempt. All runtime work used
the [runtime harness](runtime-harness.md) from a shell, with ordinary input
only, one emulator at a time.

## Declared before play

The `declarations.log` in the block directory holds the plan's expectations,
written before any session or conversion, and each later amendment, written
before the step it covers.

- **Inputs.** B7p2, B7p1, A9b and the probe's D-4C′ and D-4D′, copied
  read-only with matching hashes.
- **Reason sets.** They come from `_CONTROLS_3A` and the N0 test.
- **Battle Mode.** Wait. The SNES settings bytes read `80 A0 01`. The DS
  setting is template-owned.
- **Harness.** Master `c3f146d`. A block-local `sitecustomize.py`, copied from
  the 2b gate, waits up to 8 s for each RetroArch reply.

## Step 0

**Why R1 starts at A9b.** D-4C′ differs from B7p2 in Factory chests
(`0x010`, `0x011`, `0x013`) and crane codes (`0x058` 65 against 05). No
player can undo these at the End of Time. A9b is the probe lineage's ancestor,
and it differs from B7p1 only in fair history, the inn tuple and `0x150`.

| Run | Route | Result |
|---|---|---|
| R1 | DS from A9b: hatch console, Robo console, password, crane-belt grinding, generator, R-Series, Proto Dome, gate, Gaspar, bucket, Gaspar, door, Spekkio's first talk | D-4C at `0x4C`, roster `00 01 02 82 81 03`. Its events differ from B7p2 only in fair history and the inn tuple. Both anchors pass with W1 only and no write |
| R1-cp | A world save at `0x42` | Not made, as described below. The route bytes at `0x42` equal B7p2's |
| R2 | Laps, talk, No, a save at the save point, on both platforms | D-4D and S-4D. Each changes exactly the unit of `s10 → s12`. D-4D also sets `0x20B6` bit `0x20`, as the probe found |
| R3 | — | Not run. It is optional, so N3 and N14 ran synthetic |

**R1 route details.**

- **No chests or codes.** No chest was opened and no crane code was entered.
  The Data Core computer was not used.
- **Grinding.** Factory field enemies do not respawn. Levels came from the
  `0xE7` crane-belt grabs, which chain in rounds of three or four battles.
  The party reached level 13.
- **Leaving `0xE7`.** The party boarded the lower belt with `ride2.py`, which
  steps back whenever a robot ahead comes within 2.6 tiles.
- **R-Series.** It was won on the first attempt with Cyclone and Aura.
- **Exchange.** Gaspar's Party screen showed Crono, Marle and Lucca active.
  B left it without a swap.

**R1-cp.** The world-menu save at (54,24) failed. X was ignored during the
post-arrival lock, and the sequence's A entered Proto Dome. The route bytes
were then read from a live capture at `0x42`: `0x010`, `0x011` and `0x013`
are `00`, `0x058` is `05`, `0x05C` is `20`, `0x0A4` is `41`, `0x1D0` is `03` and
`0x14A` is `00`, all equal to B7p2.

## Amendments

- **R1-start.** R1 started from A9b, the probe lineage's ancestor, as
  explained under Step 0.
- **R1-cp.** The checkpoint was a live capture, not a save.
- **AB1.** Leg B used the order Crono, Lucca, Marle, not Lucca, Crono, Marle.
  On SNES at `0x4C`, the X-menu Exchange keeps Crono in position 1. That order
  was set on both platforms before the anchor.

## Leg A: DS plays Spekkio

| Step | Result |
|---|---|
| A1: anchor B7p2 → D-4C | W1 only and no write. Byte-identical to the R1 anchor |
| A2: DS play | An immediate save-point save, a reload, then laps, the talk, No, and a save at (24.875,22.25). The diff is the unit, bookkeeping and `0x20B6` |
| A3: return onto B7p2 | Writes `0x000` 4C→4D and `0x0E1` 00→02. The tech unit writes `0x1E0` 00→47, counts 3, masks `E0` and next-tech TP 160/150/160, and total TP stays the origin's. The bag order changes as in any round trip. Slots 2 and 3 are unchanged, and there is no location write |
| A3 against S-4D | Equal in events, techs and tuples. Only the bag order and bookkeeping differ |
| K1: the SNES immediate save back onto legA-4D | Empty delta |

**SNES checks (A4).**

- **Boot.** The reload stood on the save point. Only location bytes 12–14
  differed from the save. An "OLD MAN: Hey." box appears at boot, and native
  S-4D shows the same box.
- **Tech menu.** Crono lists Lightning, Marle lists Ice and Lucca lists Fire.
  Spincut, Cure and Napalm are greyed as the next techs.
- **Spekkio.** He said "Hi! Looking for some practice?", the post-grant
  revisit.
- **His fight.** Lightning, Ice and Fire were each cast, and MP fell by 2
  each. L+R did not run. The party lost and was restored, with no game over.
  After the fight, `0x1EC` is `01`, `0x0E1` is still `02` and no prize bit was
  set.
- **Medina.** "Go to Medina Village 1000 A.D.?" Yes, and the counter went
  4D→4E in the arrival scene.
- **TP.** The Heckran Cave entrance ambush was won with magic, and Marle and
  Lucca learned Antipode. Next-tech TP went 160/150/160 → 158/148/158.

## Leg B: SNES plays Spekkio with a reordered party

| Step | Result |
|---|---|
| Reorder | B7p2-r and D-4C-r hold roster `00 02 01 82 81 03`. On the DS template, locals `0x024`/`0x026` read 2/1 |
| B1: anchor D-4C-r → B7p2-r | W1 only and no write |
| B2: SNES play | An immediate save, then laps, the talk, No, and a save. The roster stays reordered |
| B3: return onto D-4C-r | Writes `0x000` 4C→4D and `0x0E1` 00→02. The tech unit and registry bytes `0x20BB..0x20BD` 03→07 move too. Nothing else changes: no tuple, local, mode byte or copy, and `0x20B6` stays `1D` |
| K3: the DS immediate save back onto legB-4D | Empty delta |

**DS checks (B4).**

- **Boot.** The reload stood on the save point. The live locals read
  `0x024`/`0x026` = 2/1, the reordered party. An "Old Man: Hey!" box appears,
  and native D-4D shows the same box.
- **Tech menu.** Crono lists Lightning, Lucca lists Fire and Marle lists Ice.
- **Spekkio.** He said "What do you want? You lookin' for some practice?"
- **His fight.** All three spells hit (117, 139 and 150). The party lost, with
  no game over.
- **Medina.** Yes at the pillar, and the counter went 4D→4E.
- **TP.** The entrance ambush was won with magic. Next-tech TP went
  160/150/160 → 158/148/158.
- **Extras Dojo.** Entries 003 Lightning, 011 Ice and 019 Fire are listed.

**The reverse risk.** Both templates were pre-grant saves that received a
grant. Nothing broke on either platform:

- Spekkio treated the party as already taught.
- The fight, the pillars, the save point and Gaspar behaved as on the native
  `0x4D` saves.

## Controls

Each control exited with status 2 and wrote no output.

| # | Inputs | Verdict |
|---|---|---|
| N0 | Real `s12` onto `d13` | Exact |
| N1 | The 2d DS Heckran Cave save, A1 sidecar | Plan miss: the sidecar lineage check rejects it first, because its save count of 33 is below the exported 42 |
| N2 | Synthetic: legA-4D on (24,23) | Exact |
| N3 | Synthetic: `0x1E0 = 4D`, `0x0E2&01`, Marle reverted | Every reason except G2 Marle. Plan miss: B7p2's Marle already holds count 2 and mask `C0` |
| N4 | Synthetic: `0x0E1 = 06` | Exact |
| N5 | Synthetic: the grant at `0x4C` | Exact |
| N6 | Synthetic: `0x4D` with no grant | Exact |
| N7 | Synthetic: `0x1E0 = 45` | Exact |
| N8 | Played files S-4D onto D-4C | Exact |
| N9 | The A3 hop with the stage 1a profile | Exact. The world-save test lists 6 problems on the source and 2 on the template |
| N10 | B7p2 plus one field Ether and a save | Exact: "fork" |
| N11 | Played: legA-4D to Medina, then a world save at `0x4E` | Exact |
| N12 | Real `s07` onto `d11` | Exact, plus the first-hop sidecar hint |
| N13 | Synthetic template `0x2138 = 06` | Exact |
| N14 | Synthetic: a `4D → 4D` return with `0x0E2&01` | Exact |
| N15 | Synthetic template `0x2050 = 2` | Exact |
| N16 | Synthetic: Crono total TP +10 | Exact |

## Plan misses

- **The party order** Lucca, Crono, Marle cannot be set on SNES (AB1).
- **N1 and N3,** as described above.
- **R1-cp.** A world save right after the R-Series drop is not possible with
  the standard tokens.
- **Grinding.** Factory enemies do not respawn. The crane-belt grabs chain into
  new rounds, and leaving `0xE7` needs a belt ride that keeps a gap to the
  robots.
- **The "Hey" box.** Every `0x4D` End of Time save shows Gaspar's box at boot
  on both platforms, natively too. On DS, an A press on the save point opens
  the Save screen.
- **Audio.** The save-point sound cannot be checked through the harness.

## Failed attempts and deviations

- **`ds-R1a`.** A crane-belt grab battle at levels 10–11 wiped the party, and
  the game ended at the Load screen. Nothing was saved. The retry `ds-R1b`
  replayed the route to the password frame-exactly. It then healed with Cure
  Beam in the field and with Aura below 130 HP.
- **`ds-R1c`.** One Cyclone target selection failed, and the battle was
  finished with plain attacks. A timed-out wrapper left a battle driver
  running, and it won its battle. Two belt boardings were grabbed into extra
  rounds, all won.
- **Menus.** A presses on the save point opened save screens three times
  (`snes-N10a`, `ds-B4b`, and the SNES "Erase old save?" prompt). Each was
  backed out with nothing saved. The DS title menu once opened Load Game.
- **Deviations.**
  - The amendments.
  - R3 was not run.
  - The N10 fork used an Ether.
  - One conversion back per leg.

## Checks

- **Transport.** [Transport cases](../../data/archive/story_crossing_3a_transport_cases.json)
  holds 8 cases:
  - the two R1 anchors;
  - the two leg anchors;
  - the two returns;
  - K1 and K3.

  Each return declares its sidecar. All pass.
- **Reloads.** The [reload manifest](../../data/story_crossing_3a_reload_cases.json)
  holds 29 cases, and all [pass](../../data/story_crossing_3a_reload_validation.json).
  - 264 of 307 regions are exact.
  - The 17 DS character regions differ only by the eight triples copied from
    [the stage 2a manifest](../../data/story_crossing_reload_cases.json).
  - Twenty-six reloads of save-point saves declare exact per-case location
    triples. No locals difference occurred.
- **Release check.** `release_check` passes: 57 manifests and 879 cases.
- **Catalog test.** `test_scenario_catalog_references_existing_files_and_every_manifest`
  failed until `data/release_scenarios.json` referenced the two new manifests.

## Limits

- **Audio** was never heard.
- **Robo's grant** (R3) is unplayed. N3 and N14 are synthetic.
- **N1's reason set** rests on the unit test alone.
- **Local data.** Raw saves, captures and screenshots remain ignored under
  `local-data/runtime-probe/story-crossing-3a-20261003/`.
