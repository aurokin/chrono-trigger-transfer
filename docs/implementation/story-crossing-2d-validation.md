# Story crossing stage 2d: gameplay gate — October 2, 2026

[Evidence guide](evidence-guide.md) · [Stage 2d plan](../research/story-stage2d-plan.md#5-gameplay-gate-2d) · [Operator guide](operator-guide.md#stage-2d-window-medina-to-zombor) · [Stage 2c gate](story-crossing-2c-validation.md) · [Stage 2b gate](story-crossing-2b-validation.md)

Status: the story-crossing profiles were retired on October 17, 2026 and replaced by the
campaign profiles (M7). This record stands as history.

The gate passed for all three legs, P1, the continuation hops and every
reachable control, with three amendments and four plan misses:

- **Step 0.** R1 observed the two unseen ambush bits, `0x1AE&08` and
  `0x1AE&40`, on both platforms. R2 aligned a pre-cave pair. R3 recorded a
  declined vortex on DS.
- **Leg A** played Melchior's hut, Heckran Cave and Heckran on DS, and returned
  `4E → 51` to SNES.
- **Leg B** played the same on SNES, after P1's partial cave, and returned it to
  DS.
- **Leg C** played `4E → 57` on DS, across the era change, and returned it to
  SNES in one hop.

Each return wrote exactly the declared bytes and no key. Each continuation hop
wrote an empty story delta. On both receiving platforms the reload stood on the
written 1000 A.D. or 600 A.D. tile with the right era label, and the cave
replayed no admitted ambush and no Heckran. The vortex stayed usable, and magic
was cast in battle.

Controls N4, N6, N7, N9, N10, N11, N12, N13 and N14 rejected with exactly the
plan's reason set, as implemented. N1, N3 and N5 rejected with a different set,
and each difference is a plan miss. Every control exited with status 2 and
wrote no output. No converter code or write ownership changed.

The [route record](../../data/story_crossing_2d_runtime_validation.json) lists
every hash, step, control, plan miss and failed attempt. All runtime work used
the [runtime harness](runtime-harness.md) from a shell, with ordinary input
only, one emulator at a time.

## Declared before play

The `declarations.log` in the block directory holds the plan's expectations,
written before any session or conversion, and each later amendment, written
before the step it covers.

- **Inputs.** The plan's four saves (S-EoT, D-EoT, S-Cave2, D-Cave2) and S0b,
  copied read-only with matching hashes.
- **Reason sets.** They come from the implemented unit tests. Review finding F1
  moved N9's list and N14's guard.
- **Battle Mode.** Wait. The SNES settings bytes read `80 A0 01`. The DS setting
  is template-owned.
- **Harness.** Master `5e3d582`. A block-local `sitecustomize.py`, copied from
  the 2b gate, waits up to 8 s for each RetroArch reply.

## Step 0

| Run | Route | Result |
|---|---|---|
| R1 | From the Heckran Cave save point, through the river and the `0x02F` loops, to the top-left pocket of `0x02F` | `&08` fires when the leader reaches tile x = `0x17`. `&40` fires when object 2 at (12,16) touches the party. `0x1AE` B7 → BF → FF, with no other change. World saves at (85,57) on both platforms |
| R2 | SNES from S-EoT through the Factory and Arris, then Medina; DS from D-EoT to Medina | S-pre and D-pre stand at (`0x1F0`,85,57,3). They differ only at fair history and the inn tuple. Melchior's hut was not entered |
| R3 | A replay of the 2c native DS Heckran win from D-Cave2, then No at the vortex | A decline exists. The party stays in Heckran's room. A world save at (85,57) holds `0x51` with `0x1F0&01` clear |

**Acceptance.**

- The post-cave anchors pass both ways with W1 only, so R1 is accepted.
- The pre-cave anchors A1 and B1 pass both ways with W1 only.
- LC1, the Leg C anchor, is byte-identical to A1, output and sidecar.

The SNES all-slot templates were made with world-menu saves to slots 2, 3 and
1. Every slot holds the same story record.

**R2 on SNES** crossed the Crane Room twice:

- The upper belt carries the party west, and robots grab it into battles.
- The lower belt runs east to a lift at x = 44.5.
- The party leaves the lower belt by stepping down at x ≈ 35.

The console code was X then A. The route opened chests 128–130, 147 and 148 and
closed the Arris left console. Lab 32 was crossed on foot both ways.

**N4's source** came from a DS branch of D-EoT: the Proto Dome pillar, then a
world save at `0x4D` on `0x1F2`.

## Amendments

- **AM1.** LC1 equals A1, so Leg A's DS lineage is also Leg C's up to the
  `0x51` save. The DS continued from there to `0x57` with no conversion in
  between.
- **AL1.** The A1 anchor carries S-pre's MP, which was 0, 2 and 0. With it, Leg
  A's first cave attempt ended in a game over. The DS party then restored MP
  with field Mid-Ethers and Ethers at the End of Time, reached through the Imps'
  wardrobe, and used a Shelter at the cave save point. The events stayed equal.
- **AL2.** A DS world save on the vortex arrival tile (45,50) always holds
  `0x2050 = 2` and fails the world-save test. Four saves were tried. Leg A's
  source is a world save at (46,53), the tile of `d19` and `D-Heck2`.

N11 was run synthetic, as the plan allows. The detour needs Lab 32 and Lab 16
on foot both ways from a `0x4E` lineage. N12 was played on the A1 lineage. A
branch from Leg A's save-point save replayed the winning Heckran steps
frame-exactly, then answered No.

## Leg A: DS plays the hut, the cave and Heckran

| Step | Result |
|---|---|
| A1: anchor S-pre → D-pre | W1 only, no story write |
| A2: DS play | Described below the table |
| A3: return onto S-pre-all | Writes exactly `0x000` 4E→51, `0x19A` 00→40, `0x1A3` 00→02, `0x1AE` 00→B7, `0x1F0` 00→01 and the three tuples, primary (`0x1F0`,46,53,2). Slots 2 and 3 are unchanged. No key write and no stripped loss |
| A4: SNES checks | Described below |
| K1: one battle, then back onto `legA-51` | Empty delta: tuples and DS copies only |

**DS play (A2).**

1. **Melchior's hut.** `0x19A&40` needs a talk to Melchior first. Script
   `0x1A5` object 8 increments a local, and then standing at y = `0x1D`,
   `0x22` ≤ x < `0x25` sets the bit.
2. **The cave.** The native route set `0x1AE = B7` and `0x1A3&02`: the entrance
   and object-10 ambushes, the two river ambushes and the `0x02F` loop. The
   `&08` and `&40` spots were avoided.
3. **Before Heckran.** A Shelter at the cave save point, then a save-point save,
   kept for N1.
4. **Heckran.** The first attempt was lost. The second, with earlier heals,
   was won.
5. **The vortex.** "Jump in?" Yes leads to the 1000 A.D. world, with
   "Coastal Vortex" and the "1000 A.D." tag.

**SNES checks (A4).**

- **Load screen.** Slot 1 reads "The Village of Magic", era "Present".
- **Position.** The reload stood on (46,53) on the 1000 A.D. world.
- **Magic.** Three Guardia Forest battles were fought with magic. Crono's MP
  went from 20 to 10.
- **Medina.** On a check branch through the Telepod gate, the End of Time and
  the Medina pillar, the counter stayed `0x51`. No arrival scene played.
- **Heckran Cave.** There was no entrance scene, no ambush at any admitted spot
  and no Heckran.
- **The vortex.** "Jump in?" still opens. Yes returns the party to the world
  with no story change.
- **2c continuation.** The Truce Canyon pillar still sets `0x54`.

## Leg B: SNES plays P1, the hut, the cave and Heckran

| Step | Result |
|---|---|
| B1: anchor D-pre → S-pre-all | W1 only |
| P1: the partial cave, returned onto D-pre | Passes. Writes exactly `0x1A3` 00→02, `0x1AE` 00→03, the tuples and the DS copies (680, 456) |
| B2: SNES play | As Leg A. Heckran was won on the first attempt with `heck_snes.py`. The world save on the vortex arrival tile (45,50) passes the test on SNES |
| B3: return onto D-pre | Writes exactly `0x000` 4E→51, `0x19A` 00→40, `0x1A3` 00→02, `0x1AE` 00→B7, `0x1F0` 00→01, the tuples and `0x2052..0x2055` = (360, 400) |
| B4: DS checks | Described below |
| K3: one battle, then back onto `legB-51` | Empty delta |

**DS checks (B4).**

- **Position and minimap.** The reload stood on (45,50), with "Coastal Vortex",
  the "1000 A.D." tag and the 1000 A.D. minimap.
- **Load screen.** Slot 1 reads "Fiendish Folk", era "Present".
- **Magic.** It was cast in a Guardia Forest battle.
- **Medina, cave and vortex.** The same check branch found no scene, no ambush,
  no Heckran and a usable vortex. `0x1AE` stayed B7, and no battle started at any
  step.
- **Immediate re-save.** The game-written re-save on (45,50) holds
  `0x2050 = 2` again, as every native DS save on that tile.

## Leg C: one 4E → 57 conversion

| Step | Result |
|---|---|
| LC1: anchor | Byte-identical to A1 |
| DS play from `legA-51` | Telepod gate, End of Time (`0x0A6&01`), Truce Canyon pillar (`0x54`), the commander, the castle and the cook (`0x0A9` → 1E), the Jerky handed over (`0x57`), the helm (`0x19A&01`), then a world save at (31,56) |
| LC3: return onto S-pre-all | Writes exactly `0x000` 4E→57, `0x0A6` 00→01, `0x0A9` 00→1E, `0x19A` 00→41, `0x1A3` 00→02, `0x1AE` 00→B7, `0x1F0` 00→01 and the tuples, primary (`0x1F1`,31,56,0) |
| K5: one battle, then back onto `legC-57` | Empty delta |

**SNES era-change checks (C4).**

1. **Position.** The reload stood on (31,56) on the 600 A.D. world. Into the
   Zenan Bridge and out east landed on (31,56). The bridge showed its
   post-`0x57` state.
2. **File-select text.** Slot 1 reads "The Hero Appears" and "Middle Ages".
3. **Music.** `$29AE` read 3C after the reload. Audio cannot be heard through
   the harness.
4. **Minimap.** This check applies to DS only.
5. **Forest and castle.** The forest was crossed both ways, and the castle had
   no "Halt!" scene. Walking past x = 42 gave no "Wait!" and no Jerky. The cook
   said "Hey, hey, come on now!!".
6. **Re-save diff.** `0x5AE` is 21 against S-Zenan's 02, and `0x589` is 00 on
   both. `0x5AE` is the last field's song: Truce Canyon here, the Truce Inn in
   S-Zenan.

## Controls

Each control exited with status 2 and wrote no output.

| # | Inputs | Reported reasons | Verdict |
|---|---|---|---|
| N1 | Leg A's cave save-point save, A1 sidecar | G3, W2, D3′ `0x1CF`, L1. The world-save test lists five problems, without "DS 0x2129 is 128" | Plan miss: this field save holds `0x2129 = 0` |
| N2 | — | Not run: R1 observed both bits | — |
| N3 | S0b onto D-post | W2; A1 "primary differs; events differ outside history entries: 0x1AE" | Plan miss, declared at D0: D-post holds FF after R1 |
| N4 | The DS `0x4D` 2300 A.D. save onto S-pre-all | W2; A1 primary and `0x000`, `0x199`, `0x19C`, `0x1A2` | Exact |
| N5 | Played: Robo in the party, Spekkio, back, a world save | Player guard; D3′ "roster, story events 0x0E2"; D5 `0x0E2&01` | Plan miss, described below |
| N5′ | The same, Robo swapped back out | D3′ `0x0E2`; D5 `0x0E2&01` | As N5 |
| N6 | Synthetic: `0x1F0&01` at `0x4E` | W11 on the source and the planned output | Exact |
| N7 | Synthetic: `0x1E0 = 00` | Player guard, W13 twice, D3′, D5, W5, W5a | Exact |
| N8 | — | Unit test only | — |
| N9 | The A3 hop with the stage 1a profile | "outside stage 1a: counter, story events 0x000, 0x19A, 0x1A3, 0x1AE, 0x1F0" | Exact |
| N10 | The A3 hop onto a fork: one field Ether, then a save | "template differs from the recorded origin (fork)" | Exact |
| N11 | Synthetic: `0x0A6&02`, and a door variant | The Bangor ban, D3′ and D5; the door variant adds W11 and the door ban | Exact |
| N12 | Played: the declined vortex on the A1 lineage | W11 twice and the declined-vortex ban | Exact |
| N13 | Synthetic: SNES `0x1E0 = 4D` onto D-pre | Player guard; A1 `0x1E0`; W5a "source 0x4D (Crono, Lucca, Robo)" | Exact |
| N14 | Played template: D-pre plus the hut | A1 "events differ outside history entries: 0x19A" | Exact |

**N5.** On DS, Spekkio told Robo "you aren't alive" and granted nothing:

- `0x1E0` and `0x1E2` did not change;
- the only new bit was `0x0E2&01`.

So W5 and W5a cannot arise from this revisit in play. N7 and N13 still cover
them synthetically, and the unit tests cover them too.

A plain re-save of the origin is not a fork. It keeps the settled hash, and the
A3 hop onto it was accepted. The fork for N10 therefore spent one Ether.

## Plan misses

- **N1, N3 and N5,** as described above.
- **Melchior's hut** needs the talk before the trigger row.
- **The vortex tile.** On DS, no world save on the vortex arrival tile passes
  the world-save test. Both platforms save the arrival as (45,50), not as the
  script's (55,50).
- **The Crane Room.** The belt mechanics and grab battles were not in the plan's
  R2 route.
- **Shelters.** DS refuses a Shelter at the End of Time save point. SNES accepts
  one only exactly on the sparkle.

## Failed attempts and deviations

- **SNES R2.**
  - `snes-R2a` ended in a game over in a Crane Room grab battle. The A-pulse
    fallback was wiped, and its teardown reloaded the slot. Nothing was saved.
  - `snes-R2b` replayed the route and continued with field heals.
- **Leg A on DS.**
  - The cave ended in a game over with no MP, which led to AL1.
  - The first Heckran attempt was lost.
  - Four vortex-tile saves failed the world-save test, which led to AL2.
- **Incidents.**
  - An A press during Gaspar's call answered Yes at a pillar. The party returned
    to Medina with no event change.
  - Stale DS battle records started a battle driver on the world map. It was
    stopped, and no save was made.
- **Refusals and redone checks.**
  - One reload was refused on a busy port, and no directory was created.
  - One conversion was refused because a SNES template needs every slot valid.
  - One load-screen check loaded the game; it was stopped without saving and
    redone.
- **Deviations.**
  - The amendments AM1, AL1 and AL2, N11 run synthetic, and N12 played on a
    replay branch.
  - N10's fork used one Ether instead of a battle.
  - One conversion back per leg.
  - The 2c Truce Canyon continuation was checked on SNES only.
  - Medina's NPC dialogue was not compared.

## Checks

- **Transport.** [Transport cases](../../data/archive/story_crossing_2d_transport_cases.json)
  holds 12 cases:
  - the R1 and leg anchors;
  - the three leg returns;
  - P1's return;
  - three continuation hops.

  Each return declares its sidecar. All pass.
- **Reloads.** The [reload manifest](../../data/story_crossing_2d_reload_cases.json)
  holds 51 cases, and all [pass](../../data/story_crossing_2d_reload_validation.json).
  - 499 of 538 regions are exact.
  - The 28 DS character regions differ only by the eight triples copied from
    [the stage 2a manifest](../../data/story_crossing_reload_cases.json).
  - Eleven reloads of save-point saves declare exact per-case location triples.
- **Release check.** `release_check` passes: 55 manifests and 842 cases.

## Limits

- **Audio** was never heard. The music check rests on RAM and save bytes.
- **Admission.** `0x1AE&08` and `&40` are now observed on both platforms. They
  stayed banned in the 2d window.
- **The declined vortex** is recorded natively on DS. W11 pinned
  `0x1F0&01 = 01` from `0x51` on.
- **Local data.** Raw saves, captures and screenshots remain ignored under
  `local-data/runtime-probe/story-crossing-2d-20261002/`.
