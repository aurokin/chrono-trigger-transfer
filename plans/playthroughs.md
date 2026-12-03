# Playthrough questions (M11–M15, M18)

Written October 17, 2026. Each row is one T3 question: the source save, the direction,
what to play on the target platform, and the pass rule. Sources are corpus entries
(`data/sample_corpus.json`). Every result is an in-game save, kept under ignored
`local-data/runtime-probe/` and recorded in `data/playthrough_results.json`.

Common pass rule: the scene plays as it does natively (same dialogue branch, fights,
rewards, party and exits), the game saves, and that save converts back with no new loss.
The scenes and counters under "Play until" are expected from the save names and the
corpus; each session records the actual ones.

## M11 Epoch

| Source | Direction | Play | Pass |
|---|---|---|---|
| `srm_epoch_s1` (`AB`, world) | SNES → DS | Board the Epoch, fly to another era and land | The Epoch is where the source left it, flies and lands |
| a DS save past the Epoch | DS → SNES | Same, on SNES | Same; before M11 this is expected to fail on an early template |

## M12 Story continuation

| # | Source (counter) | Direction | Play until | Reads |
|---|---|---|---|---|
| 1 | `fair_check_first` (`08`) | SNES → DS | Through the gate to 600 A.D. (`0C`) | Fair flags, Marle's pendant |
| 2 | `post_lucca` (`12`) | DS → SNES | Queen rescued (`1C`) | Cathedral and castle flags |
| 3 | `post_marle` (`21`) | SNES → DS | Trial verdict (`2D`) | Fair history (the jurors), CT-021 |
| 4 | `prison_after_parcel` (`2D`) | DS → SNES | Escape and the gate to 2300 (`33`) | Prison countdown, Dragon Tank |
| 5 | `arris_pre_guardian` (`34`) | SNES → DS | Guardian beaten, seed obtained (`37`) | Arris Dome state |
| 6 | `robo` (`3C`) | DS → SNES | End of Time reached (`49`) | Factory switches, Robo's join |
| 7 | `eot_magic` (`4D`) | SNES → DS | Spekkio grants magic | Magic gate, tech state |
| 8 | `zenan_pre` (`57`) | DS → SNES | Zombor beaten (`5A`) | Zenan Bridge, Frog's state |
| 9 | `hilt69` (`69`) | SNES → DS | Masamune reforged (`6C`) | Hilt, blade, Melchior |
| 10 | `snes_save39_kino` (`7B`) | SNES → DS | Nizbel beaten (`7E`) | Prehistory, Ayla's join |
| 11 | `enhasa_maguscastle_s1` (`88`) | SNES → DS | Magus fought (`89`) | Castle switches, Frog and Masamune |
| 12 | `enhasa_magickingdom_s1` (`9F`) | SNES → DS | Ocean Palace reached | Zeal flags, Blackbird later |
| 13 | `srm_ocean_palace_s1` (`BD`) | SNES → DS | Crono's death scene (`C6`–`CF`) | Ocean Palace, party loss |
| 14 | `enhasa_thetimeegg_s1` (`D3`) | SNES → DS | Crono revived (`D5`) | Time Egg, Death Peak |
| 15 | `srm_side_quests2_s1` (`D5`) | SNES → DS | One side quest finished | Late side-quest flags |
| 16 | `post_marle` (`21`) | DS → SNES → DS | Trial verdict (`2D`) on DS | Round trip with the sidecar |

## M13 Ending and New Game+

| Source | Direction | Play | Pass |
|---|---|---|---|
| `enhasa_finalbattle_s1` (`D6`) | SNES → DS | Beat Lavos, watch the ending, start New Game+, save | Ending plays; New Game+ save converts back; `0x1FB` matches the native rule |
| `gamefaqs22851_s1` (`D6`, first cycle) | DS → SNES | Same, on SNES | Same |

## M14 DS-only content

| Source | Play | Pass |
|---|---|---|
| A DS save with Arena, Lost Sanctum and Vortex progress, sent DS → SNES → DS | Visit the Arena, Lost Sanctum and Vortex on DS | Monster, training, quests and dungeon progress match the original save |

## M15 Native DS late game

Play the DS version natively from `mel6C` to the final battle, saving at the SNES corpus
points (`6F`, `78`, `7B`, `7E`, `88`, `9F`, `AB`, `BD`, `CF`, `D3`, `D5`, `D6`). Each save
becomes a first-cycle DS corpus entry paired with the SNES save at the same counter.

## M18 Late pairs, converted and played

Written October 23, 2026. Sources are the M15 pairs. DS → SNES converts the native DS
save onto the earliest native SNES template (`fair_pre`); SNES → DS converts the SNES
save onto the native DS save at the same counter. Each end save converts back onto the
original source as template and is compared with the source and the next corpus point.

| # | Source (counter) | Direction | Play until | Reads |
|---|---|---|---|---|
| 1 | DS `7B` | DS → SNES | Nizbel beaten (`7E`) | Prehistory, Ayla, Kino |
| 2 | DS `88` | DS → SNES | Magus fought (`89`) | Castle switches, Frog and Masamune |
| 3 | DS `9F` | DS → SNES | The seal broken (`AB`) | Zeal flags, Mt. Woe |
| 4 | DS `AB` | DS → SNES | Ocean Palace save point (`BD`) | Zeal, Ocean Palace |
| 5 | DS `BD` | DS → SNES | Blackbird cell (`CF`) | Crono's death, party loss |
| 6 | DS `CF` | DS → SNES | Time Egg (`D3`) | Confiscated gear, Blackbird, Epoch wings |
| 7 | DS `D3` | DS → SNES | Crono revived (`D5`) | Time Egg, Death Peak |
| 8 | DS `D5` | DS → SNES | One side quest finished | Late side-quest flags |
| 9 | SNES `CF` | SNES → DS | Time Egg (`D3`) | Same as #6, on DS with a late DS template |
| 10 | SNES `D5` | SNES → DS | One side quest finished | Same as #8, on DS with a late DS template |

T2 alongside: `scripts/campaign_smoke.py` on all twelve pairs (`6F`–`D6`), both
directions, world and field.


## Optional title unlock (October 25)

| Source | Direction | Play | Pass |
|---|---|---|---|
| M13 `c2-snes9-ngplus/input.save` (native finished file) | SNES → DS, `--unlock-new-game-plus` | Boot the title, select New Game+, start from converted slot 1 | Title offers New Game+; new cycle starts and carries the converted stats |
| M13 `c1-ds2/frozen/clear-data.sav` (native finished file) | DS → SNES, `--unlock-new-game-plus` | Same on SNES | Same |
| Same sources and locked templates, flag omitted | Both | Boot title/load menu | New Game+ remains absent |

Sessions, screenshots and output saves belong to
`local-data/runtime-probe/ngplus-unlock-20261025/work/`. No game-memory edits.

## Version-name guard (October 25)

- Question: do Japanese Super Famicom retail and sample ROMs, and Japanese DS,
  write name bytes that establish region or only a different name encoding?
- Start: a blank battery save on each owner-dumped ROM in `data/version_assets.json`.
  Use ports 55860–55869 and sessions under
  `local-data/runtime-probe/versions-20261025/guard/`.
- Play: accept native default names, reach the first world-map save, save normally,
  freeze, and reload when the format permits the harness identity check.
- Pass rule: record the exact name bytes, header/settings and checksum observations;
  compare with the USA corpus and ROM code before using any guard marker. A name
  clue must warn without claiming a proven region. Record abandoned sessions too.

- Result: no universal region marker established. JP retail default-name RAM and
  a sample-ROM-written save demonstrate wrong USA decoding; all three sample
  checksums pass. JP DS native formatted container and static tables establish shared markers.
  Limits and stopped session records: `local-data/runtime-probe/versions-20261025/guard/report.md`.

## European DS and French names (M32, October 25)

- Source: USA native early, mid, late and New Game+ corpus saves; blank USA/EU
  containers for native French naming. Sessions under
  `local-data/runtime-probe/versions-20261025/m32/`, ports 55880–55889.
- Questions: do USA/EU native French names persist all custom accented glyphs and
  six-letter defaults after saving and fresh reload? Do USA/EU cross-loads retain
  campaign state? Does SNES → EU DS → SNES continue the paired story?
- Play: enter names with the native French keyboard; reach a world/save point;
  save and freeze/reload. Seed EU early/mid/late/New Game+ from recorded USA native
  ancestry, walk and save/reload; convert both directions and load/save/reload.
  On converted EU play name-heavy dialogue and visit a DS-only area. The concrete
  SNES source is corpus `eot_magic` (native `s12/frozen/end-of-time-spekkio.srm`);
  the EU title Arena loads that converted slot and its native party dialogue.
  The French native source also makes a DS → SNES → DS restoration-file trip;
  its played return visits Gina at Crono's house for native French dialogue and a
  menu-name check, then saves and freshly reloads all eight full name records.
- Pass: exact name bytes after reload; classified mapped-state differences only;
  no unexplained story, dialogue or save failure; sidecar restores the DS name.

## Japanese DS and native names (M33, October 25)

- Sources: USA native `fair_pre`, `mel6C`, `srm_lavos_s1`, native New Game+;
  Japanese-mode new game and Japanese DS templates qualified from those ancestors.
  Sessions: `local-data/runtime-probe/versions-20261025/m33/`, ports 55890–55899.
- Questions: do USA/JP cross-loads and early/mid/late/New Game+ continuation retain
  mapped state after native save/fresh reload? Where is the language selection
  stored, and do Japanese names survive a DS → USA SNES → JP DS sidecar return?
- Play: load, move, save and freshly reload the native seeds on JP; cross-load
  JP-written output on USA; convert both directions and repeat. Enter a kana name
  natively. On converted JP DS play Japanese dialogue and visit a DS-only area,
  save and reload; inspect Latin names and all eight restored Japanese records.
- Pass: no unexplained mapped-state differences or dialogue/save failure; exact
  restored name records; losses preserve USA SNES target names without transliteration.

- Result: M33 passes its sampled qualification: independent native Japanese opening,
  recorded USA ancestry for English early/mid/late/New Game+, both cross-loads and
  converted directions, Japanese Robo dialogue/party UI and Arena introduction,
  native saves/fresh reloads, and all eight full name records exact after a played
  sidecar return. Boundaries and retained failed attempts: `data/ds_japan_validation.json`.

## M36 — Japanese Super Famicom qualification (October 25, 2026)

Question: does the owner-dumped JP retail SFC load, play, save and freshly reload
USA-native early/mid/late/New Game+ ancestors without changing shared state, and
can its native kana names continue through each DS version? Use only ports
55900–55909 and the pinned cores. Record ancestry before promoting descendants;
include an independent kana-named new game, reciprocal USA cross-load, paired
T1, bidirectional converted T2, dialogue/battle/save/reload and exact name return.
Pass: all owned state matches under the existing enumerated native-load rules,
normal gameplay completes and every returned name byte matches. Preserve every
attempt under `local-data/runtime-probe/versions-20261025/m36/`.

M36 answer: pass. Five native sources / 13 version-declared pairs, 24 final-code
regional T2 cases, reciprocal cross-load and played SFC/DS-origin name returns
pass. The converted SFC return completes Gina dialogue (200G), a Guardia Forest
battle (+6 EXP/+2 TP), normal world save and fresh reload: all captured regions
exact and all 48 original names exact. See `data/snes_japan_validation.json`.

## Steam container controls (M37, October 25)

Pending: the owner suspended Steam launches until the lead releases herb.

- Planned source: new native game on herb, pinned Steam build 11890051; no conversion.
- Question: which slot/meta/common files change on first save, a controlled gold/item
  change, and another slot? Does a freshly launched game accept an unchanged outer
  decrypt/encrypt round trip and a single bounded gold edit in a scratch slot?
- Method: back up the whole save folder (or record its absence) and copy the backup
  locally before launch; disable per-game Cloud temporarily, preserve every snapshot
  and screenshot under `local-data/runtime-probe/versions-20261025/m37/`. Use installed
  input/screenshot tools only; restore original saves and Cloud after clean exit.
- Pass: native load/control/save/fresh-reload, with file hashes and visible values;
  record refusal or repair separately. Container byte checks alone do not pass gameplay.

## WE4 — wrong-version SNES destination (October 25, 2026)

Question: when DS → SNES writes the independent Japanese `kana-opening.srm`
(M36) using `--snes-version usa`, do the names or other sampled state become
wrong on the Japanese ROM in the pinned Snes9x core? Compare the native Japanese
save and the same conversion with `--snes-version japan`; inspect menu names,
make a normal save and fresh reload, and classify captured-state differences.
Use the early native USA DS `fair_pre` source and the Japanese DS `jp_fair_pre`
source separately, ports 55910–55919. Preserve all attempts and results under
`local-data/runtime-probe/web-20261025/engine4/`. Pass for warning-only behavior:
no wrong names or unexplained sampled-state changes. Otherwise refuse the
unreadable destination codec consistently in CLI and browser, with no false
refusals under the corpus's declared codecs.

WE4 answer: warning-only behavior fails. The USA-selected output writes Latin
name bytes that render as unrelated kana on JP SFC; both the USA DS and Japanese
DS early sources reproduce it. Correct Japan selection retains the intended
native Japanese names. The USA/Japan-selected outputs differ only in the 48-byte
name block and slot checksum. All four native/converted cases boot, save and
freshly reload with ten captured regions exact; no other effect was established
by those checks. The shared reverse planner now refuses unreadable destination
names for both CLI and browser, including dry runs and keep-story profiles.
Evidence: `local-data/runtime-probe/web-20261025/engine4/runtime-results.json`,
`pre-guard-conversions.json`, and `corpus-runtime-audit.json`. All eight owned
sessions are stopped and their assigned ports are free.

## M18 native identical-input replay (October 25)

- Question: do M18 #5 (`BD` → `CF`), #6 (`CF` → `D3`), #7 (`D3` → `D5`)
  and #9 (SNES `CF` → DS `D3`) behave alike under identical frame inputs on
  the destination platform, starting from the native paired corpus save and
  the campaign-converted source? Use `srm_ocean_palace_s1`,
  `srm_crono_gone_s1` and `enhasa_thetimeegg_s1` in `data/sample_corpus.json`.
- Method: retain each independent native history; record initial party, bag,
  gold, location and event differences before interpreting replay results.
  Use only harness inputs, captures and ordinary in-game saves. Replay the
  same recorded tokens with the same core/ROM and boot sequence. Start with
  #5, then #6, #7 and #9; compare checkpoints rather than assuming alignment.
  If starting locations, party, RNG or battles prevent a full route replay,
  record the obstruction and use the narrowest comparable gameplay segment.
- Pass rule: compare end-save and RAM story counter, events, party, inventory,
  keys, gold and location against each run's own initial state, classifying
  differences with concrete input provenance. Unknown causes remain unknown;
  a partial segment cannot close the full-route replay gap. Freeze each
  successful in-game save and verify it in a fresh process.
- Evidence: `local-data/runtime-probe/pending-20261025/m18-replay/`, ports
  55920–55929; result `data/m18_native_replay.json` and
  `docs/implementation/m18-native-replay-validation.md`.

## Time Egg divergence root cause (October 25)

Question EGG: why does the M18 #7 identical-input continuation award the Time Egg
only to the DS D3 → SNES conversion? Compare the original native SNES D3 slot,
the native DS `m15-d3-time-egg-pre-award.sav`, and the converted output; decode
the End of Time award branch on both ROMs and watch its state in owned sessions
under `local-data/runtime-probe/pending-20261025/egg/` (ports 55940–55949).
Replay the recorded segment, then isolate candidate causes by changing only
converter-owned save bytes and repairing checksums; never write game memory.
Pass: identify the exact branch and source of each differing predicate, qualify
in-game saves and fresh reloads for the comparable outcomes, and check SNES → DS
if the same predicate applies. A converter defect requires a focused fix and
regression; otherwise document the independent native-history/input divergence.

Answer: [EGG validation](../docs/implementation/time-egg-divergence-validation.md)
and [JSON](../data/time_egg_divergence.json). No converter defect: the party's
Gaspar dialogue changes timed movement and whether the fixed script reaches the
award and save point. Clean roster swaps reverse the result; unmodified native
recovery and both conversion directions retain their first Egg after save/reload.


## TE — Third Eye battle dodge sampling (October 25, 2026)

Question: does Third Eye produce the same observed dodge rate on a converted save
and a native-equivalent control on each platform, and how do SNES and DS compare?
Start from P2's game-written native equipped saves (`gold-owner-snes2/frozen/
caps-equipped.srm` and `gold-owner-ds2/frozen/third-eye.sav`, under
`local-data/runtime-probe/hardening-20261024/p2/`); accessories were equipped through
ordinary menus. Convert through the CLI, never create items in game memory.
Use a repeatable early enemy encounter, match the tested character's base evade,
gear, party and enemy attack class within each native/converted comparison, and
record every eligible attack and dodge, exclusions, sample sizes and 95% Wilson
intervals. Repeated deterministic replays are controls, not independent samples.
Also compare converted stored evade with the destination menu's recalculation in
both directions, including the SNES uncapped / DS 99 cap case. Test a numeric
battle prediction only if the local ROM evidence establishes its hit calculation.
Pass: bounded estimates support native-equivalent behavior without unexplained
state drift; report uncertainty and any platform-native difference explicitly.
Keep every session, capture, game save and failed attempt under
`local-data/runtime-probe/pending-20261025/third-eye/`, ports 55930–55939 only.

TE sampling refinement (before sampled encounters): the late P2 save points have
no automatically reachable ordinary encounter. Keep those attempts for the cap
check; use native `enhasa_maguscastle_s1` (Third Eye already in bag) for a 600 A.D.
forest encounter, equip in the menu and save normally. Also inspect native DS
`gamefaqs22851_s2` (world save, Third Eye already owned) as a second candidate.
Within-platform native controls will be the original game-written equipped source
versus its converter round trip, with identical battle inputs; cross-platform
comparisons use the same source lineage through a one-way conversion.
TE DS source refinement: use the existing USA-native New Game+ world save
`t3-story-20261017/m13/c3-ds/frozen/ngplus-world.sav` (also the P2 native control),
which already owns Third Eye, to reach Guardia Forest without late-game travel.
This avoids mixing EU/JP cross-load descendants into USA battle measurements.

TE primary sample refinement: M13's SNES game-written New Game+ opening
`c2-snes10-ngplus-check/input.save` owns Third Eye and has the same solo level-67
Crono/base evade 33 as the native DS New Game+ control. Its earlier ancestry is
DS → SNES followed by ordinary SNES ending/New Game+ play; label it a native-
equivalent SNES game-written control, never an independent SNES-origin run.
Equip through the menu, save, and sample 100 eligible attacks per primary group
against the same three Hetakes in 1000 A.D. Guardia Forest (0x13). Keep the
independent native SNES level-38 Magic Cave pilot as supplementary evidence; do
not pool its different stats or encounter into the primary estimates.

TE answer: 100 eligible attacks per primary group. DS native and its converted
round trip both dodged 93/100 and matched every attacker, outcome and damage;
SNES game-written control dodged 93/100, DS → SNES converted 94/100. The 95%
Wilson intervals include the ROM's 88.28125% uniform-index reference; they are
descriptive for the deterministic stream, not an equivalence proof. Both menu-cap
checks pass, all four encounters were won/saved/freshly reloaded, and all 15 owned
sessions are stopped. No converter defect demonstrated. An independent full
SNES-origin level-67 control and high-cap battle rates remain untested. Evidence:
`docs/implementation/third-eye-dodge-validation.md`, `data/third_eye_dodge.json`.


## M18 full-route party-matched replay (October 25)

Question M18R2: do #5 (`BD` → `CF`, DS → SNES), #6 (`CF` → `D3`,
DS → SNES), #7 (`D3` → `D5`, DS → SNES) and #9 (`CF` → `D3`, SNES → DS)
complete alike when the destination's native control has the converted party?
Use the paired corpus inputs from M18R, changing only the native control's
nine-byte roster span (report every changed byte) and selected checksum; select
SNES slot 1 with the separately disclosed title byte. Retain independent history,
stats, inventory and RNG. Replay recorded per-frame inputs, synchronize on
observed event/dialogue/battle predicates if required, and record every departure
from a full identical-input route. Include battles, in-game end saves and fresh
reloads; compare counter, all events, roster, bag/keys, gold, location and character
state against each input. Classify inherited and played differences separately;
unknown causes remain unknown. A converter defect requires a concrete reproduction
before a focused fix. Optional #8/#10 follow only after the four primary routes.
Evidence: main checkout's ignored `local-data/runtime-probe/pending-20261025/
m18-replay2/`, ports 55920–55929, `data/m18_full_replay.json` and
`docs/implementation/m18-full-replay-validation.md`. No full-route claim without
its end milestone, qualified in-game save and fresh reload.

M18R2 runtime control: if concurrent window rendering limits throughput, qualify
an isolated `video_vsync = "false"` config while retaining `--start-paused`,
`vrr_runloop_enable = "true"`, fast forward off and the same frontend/core/ROM.
Require exact 1/60/120/600-frame advances, no frames during pause, ordinary-save
boot identity, and a recorded script endpoint matching the qualified profile
before using the changed setting for replay evidence. Record actual config hashes.

M18R2 pacing follow-up: a bounded owned-session launch may test the process-only
`-NSAppSleepDisabled YES` argument. Keep every other qualified setting and tool
hash; adopt only if startup, exact frame advances and saved-state identity pass.
Do not change global macOS preferences or another task's processes.

M18R2 startup recovery: a sampled retry is blocked in macOS's window-restoration
alert before the emulator command port starts. A session-only
`-- -ApplePersistenceIgnoreState YES` launch may be tested to ignore that UI state;
keep the game/tool hashes, fast forward off and exact-frame qualification. No
security protection, global preference or emulator memory state may be changed.

Answer M18R2: [validation](../docs/implementation/m18-full-replay-validation.md) and
[JSON](../data/m18_full_replay.json). All four full routes remain incomplete.
Matched-party prefixes establish the Ocean Palace lobby and Time Egg award;
Blackbird/Death Peak continuations require predicate synchronization and retain
unresolved differences. No converter defect established; no release-gap closure.

## M18 DIV — Blackbird flag and restock selection (October 26)

Question: do #9's different chest-owner IDs (`0C8`, native 5 / converted 2)
explain `0B6` clearing at different gear chests, and do #7's different bag
quantities explain the restock cursor and purchases? Sources are M18R2's #9
initial DS saves and #7 frozen `clone-world.srm` saves. Replay the retained
per-frame scripts after clean selected-slot byte interventions and checksum
repair only. For #9, compare the original native input against `0C8=2` through
second-gear recovery, then save/fresh-load; inspect the DS ROM writers/readers
and the later unmodified native recovery. For #7, exchange only Full Tonic and
Shelter capacity, retaining each save's gold, menu settings, roster and other
history. Pass: the intervention reverses the predicted event/purchase outcome,
with every edit disclosed and game-written saves preserving it after fresh
load. If causality exposes a converter defect, fix it with a focused regression
and release check; otherwise classify the control/input difference. Keep all
attempts under `local-data/runtime-probe/pending-20261025/div/`, use only ports
55920–55929, and stop sessions with the harness.

Answer: [DIV validation](../docs/implementation/m18-divergence-validation.md)
and [evidence](../data/m18_divergence.json). The purchase outcome follows stack
capacity; the Blackbird flag follows the confiscated chest owner. These controls
do not complete the full M18 routes.

## STEAM-N2 — native offline controls and bounded edit (October 26)

Question: can the owner's already-offline Steam client on herb launch Chrono
Trigger and accept an unchanged container round trip and one bounded owned edit?
Source: a new native English game, saved manually to scratch slots with per-game
Cloud OFF; no cross-platform direction. Record the first save, one known resource
change, a second slot, all folder hashes, displayed values and adapter IR. Close
the game before replacement; preserve meta/common and unselected slots. Pass each
probe only after load, displayed-value agreement, native save and fresh reload.
Stop on sign-in/update/online-required prompts; never restart Steam. Preserve
all evidence in `pending-20261025/steam-native2/` and herb's
`~/workspace/ct-m37/native-20261026b/`. Quit, move all test saves to evidence,
restore the backed-up prefix/userdata state, leave Steam offline, and restore
per-game Cloud ON only after no test saves remain (if available offline).

Answer STEAM-N2: [native validation](../docs/implementation/steam-native-validation.md)
and [JSON](../data/steam_native_validation.json). The offline launch, first
400 G save, allowance/600 G resave, second slot, no-op writer and bounded
70 → 69 HP case pass their recorded fresh-process controls. All test saves
were preserved outside the game folder; the original prefix/userdata state
was restored, Cloud returned ON and Steam remained offline. Broader M38/M40
controls and general gold/time/global/integrity semantics remain open.

## STEAM-M38B — bounded families and resource semantics (October 26)

Question: which additional enumerated Steam fields survive native load, displayed
consumption, native save and a fresh-process reload? Use STEAM-N2's native first-cycle
save and, if useful, explicitly labelled archived controls. Observe native purchases,
sales, elapsed time and sequential saves; test high gold/coupled upper bytes only as
declared edited controls. Probe same-byte-length names, recruited party ordering,
native inventory counts/new entries, gear, stats and early tech/TP. Preserve every
attempt, meta/common and unselected files during installation. Steam stays offline,
Cloud ON; stop on sign-in/update/online prompts. Evidence roots: local
`pending-20261025/steam-m38b/`, herb `~/workspace/ct-m37/m38b-20261026/`.
Pass only individually evidenced cases, retain unknown semantics, then exit the
game, move all test state to evidence and hash-verify the pre-test prefix restore.

Answer STEAM-M38B: [validation](../docs/implementation/steam-m38b-validation.md)
and [JSON](../data/steam_m38b_validation.json). Gold and elapsed seconds are
three-byte values; following independent opaque bytes survive native resave.
Selected name, bag count/new gear entry, equipment/effective stat, tech/countdown,
recruited-party and resource writer cases pass load/display/save/fresh-reload.
Native equipment actions recompute effective stats; total-TP semantics remain
unproved. All test state is retained outside the game folder; prefix restoration
is hash-exact, Cloud stays ON and Steam offline. M38 still lacks story transport,
portable item mapping and sidecars; this does not close M38/M39/M40.

## STEAM-M38C — converted Cathedral story consumer (October 26, 2026)

Question: Does the native DS corpus `post_organ` (counter 15, world 1F1 at
25,35; Crono/Lucca/Frog) continue on Steam with its party, gear, inventory,
419 G and open organ passage? Source is `early-arc-20260928/ds-runtime/post-organ-game-saved.sav`
slot 1; target is STEAM-M38B's native-200 slot 2 in its retained existing-slot
folder snapshot. Use the internal experimental DS -> Steam planner, inspect the
load chapter and menus, enter the Cathedral and consume the transferred organ
flag by traversing the already-open passage, return to the world, save normally
and fresh-process reload. Classify every observed/re-saved difference. No state
or game file other than saves and executable-derived cipher tables is read.
Pass requires the actual game-written save and a fresh reload; archive correlation
alone is insufficient. Steam remains offline and Cloud ON. Back up the complete
prefix user tree, preserve all attempts in `pending-20261025/steam-m38c/` and
`~/workspace/ct-m37/m38c-20261026/`, stop the owned game/input daemon and verify
hash-exact prefix restoration. No emulator controls are needed for this question.

Answer STEAM-M38C: [validation](../docs/implementation/steam-m38c-validation.md)
and [JSON](../data/steam_m38c_validation.json). Converted slot 2 loaded with the
source chapter, party, gear/stats, bag and 419 G; the party traversed the open
organ passage, returned to the world, saved and fresh-process reloaded to field
control. Events/player state stayed exact in the native save; travel/time and
unowned runtime changes are classified separately. Prefix restore is hash-exact,
Cloud ON/Steam OFFLINE unchanged. Late/NG+, native field saves, reverse transport,
sidecars and matched native T1 remain unverified; M38 stays open.

## STEAM-M38D — reverse Cathedral and mid-game consumers (October 26, 2026)

Question: Does STEAM-M38C's game-written Cathedral continuation return to DS
onto `post_organ` slot 1 with matching chapter, Crono/Lucca/Frog, gear, bag and
419 G, traverse the transferred open organ passage, save and fresh-reload?
Use melonDS DS through the runtime harness, port 55950, retaining all sessions
under `pending-20261025/steam-m38d/`. Also test DS first-cycle mid-game corpus
world checkpoints on Steam, starting with `tata5D` and `mel6C`, using M38B's
native-200 existing slot 2 template. Inspect party/recruits/resources, consume
a progress-dependent dialogue or access event, then save and fresh-process
reload each admitted checkpoint. Admit no vehicles, NG+ or exclusive history;
unsupported source fields must refuse rather than be guessed. Each new range
requires an actual native continuation. Steam stays OFFLINE and Cloud ON;
back up and hash-restore the entire prefix user tree and preserve unselected
files during installation. Never restart Steam or touch another agent's process.
Record exact DS -> Steam -> DS differences and conservative sidecar returns
separately from played evidence. Pass requires game-written saves and fresh
loads; software checks alone cannot close M38.

Answer STEAM-M38D: [validation](../docs/implementation/steam-m38d-validation.md)
and [JSON](../data/steam_m38d_validation.json). Steam's counter-15 continuation
returns to DS with matching party/gear/bag/gold, traverses the open organ passage,
saves and fresh-loads; raw exit-2 comparisons retain the eight previously qualified
opaque DS cleanup triples. Forward 5D traverses Denadoro without repeating Tata;
6C consumes Melchior's material-request/shop response. Both save/fresh-load with
player state unchanged. The exact café proprietor hotspot remains unqualified.
Sidecars recover unchanged exports exactly; played/resaved exports refuse recovery.
All owned runtimes stop, prefix restoration is hash-exact, Steam stays OFFLINE and
Cloud ON. Paired T1, played-return policy, vehicles and broader late/NG+ scope remain
open, so M38 cannot close.

## STEAM-M39A — natural opening through first End of Time recruits

Question: do unedited first-cycle Steam saves earned from a new game through
Cathedral and End of Time retain displayed state after a fresh-process reload,
and how do they compare with existing DS corpus points at equal counters?
Source: new game begun on herb October 26, resumed live in Truce Canyon after a
provider interruption. No conversion is installed during this natural run.
Freeze opening/fair 08, Cathedral around 15, recruit transitions and End of Time
4C where reached; record party, resources, story counter, hashes and history
limits. Compare adapter/IR fields and run both experimental directions offline.
Pass: native saved state reloads; each comparison residual is classified as
matched state, player variance, DS-only or unknown. Equal counter alone is not a
matched-history claim. Preserve all attempts, restore the pre-test prefix by
hash, stop only owned game/input processes, keep Steam OFFLINE and Cloud ON.

Result: **assigned native stretch completed**, 21 unedited world/save-point
checkpoints freshly loaded on Steam through End of Time `4C`, including Robo
and Factory. All 34,062 paired semantic comparisons are classified: 32,740 matched,
1,064 player variance, 258 unknown. Both directions attempted on every pair:
15 offline plans, 27 expected guard refusals; converted outputs were not played.
Native DS `33` and pure-native `4C` controls freshly reload with explicit raw
exit-2 qualifications (eight and thirteen byte differences respectively).
Prefix restoration is hash-exact in both phases; owned runtimes stopped,
original Steam remains OFFLINE and Cloud ON. Broader M39 remains open.
See [M39A evidence](../docs/implementation/steam-m39a-validation.md) and
[corpus manifest](../data/steam_corpus.json).

## STEAM-NAT — converted outputs and played returns (October 27, 2026)

Question: do at least six admitted M39A conversions, covering both directions
and early counters, load with the source chapter/location, party, equipment,
items and gold, consume a progress-dependent interaction, save normally and
fresh-process reload? Start with paired `opening03`, `lucca12` and `organ15`
in both directions; add other admitted points if a consumer is unsuitable.
The DS opening attempt remained load/menu-only; replace it with `fair08`
DS -> Steam, using the joined-Marle mother/name interaction as its consumer.
For E2's independent-name clause, use M38B's retained, game-written
`native-gear-recomputed` slot 2 (`Crown` primary, `Crono` repeated) as an
explicit stress control: export to DS, save there, return through the played
API and load/save/fresh-reload on Steam. This is derived from M38B's bounded
name/gear edits, not an unedited corpus point. Distinct-name dialogue consumers
remain unqualified unless actually observed.
Sources/templates and their hashes are in `data/steam_corpus.json`; install only
the converted selected slot. Use herb's existing offline Steam client (Cloud ON)
and isolated melonDS DS runtime sessions on ports 55960–55969. Preserve native
controls and all raw comparisons; unknown load normalization is not a pass.

Also answer M38E E1/E2: load the three retained DS played-return outputs
(`post_organ`, `tata5D`, `mel6C`) and the Steam return from native DS play;
inspect names/history, party/resources and relevant story consumers, save and
fresh-load. Where possible, capture a new export, play it on the destination,
return with `capture_played_return`/`restore_played_return`, and load the return
natively. Vehicle/NG+ questions V1/V2/N1/N2 remain open unless naturally reachable
within first-cycle/no-active-vehicle scope; no gate or source-code changes.

Pass requires retained game-written saves, fresh-process reload evidence and
classified differences, including any native repairs. Evidence roots are
`pending-20261025/steam-nat/` locally and `~/workspace/ct-m37/nat-20261027/`
on herb. Back up the complete prefix user tree first; stop only owned processes,
move all test saves to evidence and restore its pre-test hashes. Steam is never
restarted, signed out or switched online; stop on any such prompt.

Answer STEAM-NAT: [validation](../docs/implementation/steam-native-conversions-validation.md)
and [JSON](../data/steam_native_conversions.json). Six admitted M39A outputs
at `03`, `08`, `15`, `1C` play/save/fresh-load in both directions. All four
archived M38E returns save/fresh-load; E1 name bytes remain exact with no lost
history bits. Two new played-return API outputs load natively, and a separate
M38B-derived `Crown`/`Crono` stress return retains independent names after
native save/fresh-load. Raw DS exit-2 comparisons retain the eight known opaque
clears. Native unknown rewrites are classified; no mapped player repair found.
Prefix restoration is hash-exact, all owned runtimes stopped, Steam OFFLINE and
Cloud ON. Nine admitted plans, vehicle/NG+ questions and distinct-name dialogue
semantics remain open; no broader milestone closure or source-code change.

## STEAM-M39B — natural End of Time magic and later campaign

Question: continuing M39A's unedited `eot4c-recruits` manual slot 1, does
native Steam progression through magic `4D` and later reachable campaign
transitions (targets `5D`, `6C`, `88`, `BD`) produce world/save-point saves
that retain displayed state after a fresh process, and how do equal-counter
DS adapter/IR pairs and both experimental conversions behave? Freeze each
transition with hashes, displayed state and fresh-load proof. Classify every
semantic residual; independent histories are not expected to match exactly.
Play at least one admitted output per direction from this stretch if guards
permit. On naturally obtaining the Epoch, record native vehicle fields for
M38E V1/V2 without edits. No source-code or game-memory changes.

Pass: retained native saves and fresh-process field/menu evidence, complete
residual classifications and honest guard/native-load limitations. Back up
herb's prefix user tree before restoring the exact `4C` native save; retain
every attempt, stop only owned game/input processes, move all test saves to
evidence, restore pre-test hashes, leave Steam OFFLINE and Cloud ON. Stop on
any sign-in/update/online prompt. Evidence: `pending-20261025/steam-m39b/`
locally, `~/workspace/ct-m37/m39b-20261027/` on herb.

Answer STEAM-M39B: **partial checkpoint**, two native manual saves freshly
loaded: magic `4D` and Medina world `4E`. All 3,244 comparisons classified
(2,917 matched, 276 player variance, 51 unknown); four direction attempts
refuse under the existing story gate, so no converted output was played.
Cave battles and water/navigation attempts remain exploratory, without a
qualified field save. Resume the exact Medina manual save, not its diagnostic
bookmarks. Herb restored hash-exactly, owned runtimes stopped, original Steam
OFFLINE and Cloud ON. Later campaign, two-direction native converted-output
play and Epoch V1/V2 remain open. See [validation](../docs/implementation/steam-m39b-validation.md)
and [resume/evidence record](../data/steam_m39b_validation.json).


## STEAM-M39C — natural Medina continuation

Question: does the same unedited first-cycle Steam campaign continue from the
qualified Medina world `4E` save through Heckran, Zenan/Frog, Denadoro `5D`,
Magus `6C` and naturally reachable Epoch states? Freeze manual world/save-point
saves at safe opportunities, fresh-load each in a new process, pair with the DS
corpus, compare the enumerated adapter state and attempt both experimental
directions. Where gates admit them, play at least one output each direction,
save and fresh-load. Record V1/V2 only when naturally earned; no save edits.

Source: M39B `snapshots/medina4e-world.tar.gz`, manual `save_00.bin` SHA-256
`2158c81d11ceb0c40caa6eeec9625078d01b94ef2779bb7619140ab312992dfb`.
Pass rule: retained native manual saves with displayed field/menu reload proof;
all residuals classified or explicitly unknown, prior corpus entries unchanged.
Use herb's existing OFFLINE Steam client, Cloud ON. Back up the full prefix
user tree before restoring; stop on sign-in/update/online prompts. At stop move
all test saves to retained evidence, restore baseline hashes, stop only owned
game/input processes. DS ports 55960–55969. Scratch: main-checkout ignored
`local-data/runtime-probe/pending-20261025/steam-m39c/`, herb
`~/workspace/ct-m37/m39c-20261027/`.

## STEAM-CHK — integrated native acceptance (October 27)

Question: do the fourteen ordered checks in `data/steam_integration.json#native_checks`
pass with the integrated experimental converter? Begin with the four regenerated
M38E played returns (same logical hashes), inspect menus/names/resources, traverse
an established consumer, save and load in a fresh process. Then attempt each
remaining checklist row in order, keeping all story/local/cycle guards and recording
missing native acquisition prerequisites separately from failures. Include default
manual-slot selection/common, gear stat recomputation, Arena guard, and observable
vehicle/late/NG+ preconditions. Each newly converted output needs its own native
load, consumer, save and fresh reload before it qualifies.

Evidence: main-checkout ignored `pending-20261025/steam-chk/`, herb
`~/workspace/ct-m37/chk-20261027/`; only DS ports 55960–55969. Full prefix backup
must match `5378581e…ef7ff2f`, Steam remains OFFLINE and Cloud ON; stop on any
sign-in/update/online prompt. Move all test saves into evidence, restore the prefix
hash-exactly and close only owned runtimes. A refusal never authorizes a bypass.

Answer STEAM-CHK: **partial native qualification**. All four regenerated played
returns and both `4D→Medina 4E` directions passed native consumer/save/fresh reload.
The common/default helper incorrectly admitted Resume index 20 for a manual menu;
fixed to `0..19` with a regression test and native mode-1/common-20/default-0 proof.
Copied serializer controls establish zero/missing metadata behavior, `3↔20` file
mapping and native timestamp collapse. Native Padded Vest equip/save/fresh reload
and level/reserve progression remain bounded cases. Remaining checklist consumers
are explicitly partial, not run, or missing admitted native controls; no gates
widened. See [validation](../docs/implementation/steam-native-checks-validation.md)
and [fourteen-row record](../data/steam_native_checks.json). Herb restored to the
original full-prefix hash, Steam stayed OFFLINE/Cloud ON; only owned runtimes used.

## Steam archive controls (STEAM-ARCH, October 27)

- Sources: the 44 archived community Steam saves in
  `local-data/agent-ingest/claude-findings/saves/steam/`, especially
  `23_theguruofwoe`, `25_lavosbeckons`, `26_thenewking`, `27_thetimeegg`,
  `28_thefatedhour`, `29_dreamsend` and X01–X12; DS native late corpus and
  GameFAQs 22851 Arena control. All results are archive-sourced, separate from
  the natural Steam corpus.
- Questions: do parked/winged Epoch states survive native boarding, era travel,
  landing/docking, save and fresh reload? Do candidate late and NG+ transfers
  continue the next story consumer, preserve independent completion counters,
  and save/reload? Does a DS Arena played return preserve records and training?
- Method: herb Steam stays offline with Cloud as found; back up the complete
  prefix user tree first. Candidate late/NG+ admission is diagnostic until both
  native directions pass. Preserve every session/save under
  `local-data/runtime-probe/pending-20261025/steam-arch/` and herb
  `~/workspace/ct-m37/arch-20261027/`; DS ports 55960–55969 only.
- Pass: record all thirteen vehicle fields and cycle markers before/after native
  play and fresh reload, classify repairs and opaque residuals, verify each
  actual consumer. Open only specifically qualified gates; otherwise retain
  refusals. Restore the original prefix with exact hashes and retain all saves.

Answer STEAM-ARCH: **partial qualification; no gates widened**. Conditional D5
Epoch round trips pass native consumers/save/fresh reload; B4 has a DS save-state
gap, later matched fields still refuse locals, and NG+ diagnostics lose independent
markers/counters. Arena recordkeeping needs EOT entry and the training fixture has
additional inventory prerequisites; no training sidecar consumer passed. See the
[validation](../docs/implementation/steam-archive-native-validation.md) and
[derived record](../data/steam_archive_native.json). All owned runtimes are stopped;
herb's complete prefix is hash-restored, with Steam OFFLINE and Cloud ON.

## Steam implementation fixes — STEAM-FIX (October 27)

Question: Why does the STEAM-ARCH B4 `23_theguruofwoe` Steam → DS diagnostic
refuse Save on map `188`, primary `(34,27)`, while native DS
`m15-b4-mtwo-first-save.sav` permits it? Trace the DS loader/scripts, compare
native repairs, then test only the proven planner correction in melonDS DS.
Pass: converted identity verified, normal in-game save advances the selected
slot's save count once, fresh process reloads that frozen save at the expected
map/tile with owned state retained. Native/NG+/late gates remain separate.
Sessions and all failed attempts stay under ignored
`local-data/runtime-probe/pending-20261025/steam-fix/`; ports `55970..55979`.

Answer: the original B4 output saves at `(34,27)` (`96→97`) and fresh-reloads;
the older refusal capture is off-point at `(21,51)`, latch zero. No B4 patch.
Script-proven C3/D6 primary-tile/local normalization also saves (`98→99`) and
fresh-reloads on DS with only the eight known character clears. Late/NG+ gates
remain closed. See `docs/implementation/steam-fix-validation.md` and
`data/steam_fix.json`; no herb or native Arena-return check ran.


## STEAM-M39D — natural Denadoro through later campaign

Question: can the unchanged first-cycle M39C Tata `5D` manual save continue
through Denadoro/Masamune, Frog, Magus's castle, prehistory and the Epoch,
providing native Steam/DS comparisons and played conversions at admitted gates?
Source: M39C `snapshots/tata5d-world-final.tar.gz`, manual SHA-256
`d2173ef23ff55741b81e236d8ea2afc7fa34cac38111e401f6eba9c859a5912b`.
Use normal native input only; freeze manual saves at safe transitions, close the
game and fresh-load each before corpus inclusion. Pair existing native DS points,
enumerate residuals and try both experimental directions without widening gates.
At least one converted output each direction must play/save/fresh-reload where
admitted. Record vehicle state before/after natural Epoch grant and wings if reached.
Preserve all sessions and failed attempts. Herb's existing Steam stays OFFLINE,
Cloud ON; stop on sign-in/update/online prompts. Back up the whole prefix-user
tree first, move all test saves to evidence at the end and restore it hash-exactly.
Private evidence: `pending-20261025/steam-m39d/`, herb
`~/workspace/ct-m37/m39d-20261027/`. DS ports 55960–55969 only.

Answer STEAM-M39D: **partial checkpoint**. Native Denadoro field5D was saved
and freshly loaded; 1,600 semantic comparisons were classified. DS→Steam has an
offline plan; Steam→DS refuses differing unowned field locals. Two Masamune
attempts won the first phase and lost the fused fight. No later qualified save or
converted-output play resulted. Prefix restored hash-exactly; owned runtimes
stopped; original Steam remains OFFLINE/Cloud ON. Exact resume and evidence are
in [the validation record](../data/steam_m39d_validation.json). The later campaign
and vehicle question remains open.

## STEAM-VAL — native qualification of STEAM-FIX (October 27)

Question: do C3/D6 diagnostic conversions in both directions survive the next
consumer, ordinary save and fresh reload; do completed/NG+ conversions offer and
start New Game+ with independent latch/count state retained; can a persisted
first-cycle EOT Arena training record return through native Steam play and a
bound sidecar onto a different monster template; and does the unchanged B4
Steam→DS output save at its actual `(34,27)` point?
Sources: STEAM-FIX `late-matched-matrix.json`, archive `29_dreamsend` and X-series,
and native DS saves identified there. Keep diagnostic guard overrides explicit;
never bypass unknown locals/items to manufacture Arena eligibility. Pass each
gate only after its native consumers, saved bytes and fresh process reloads
succeed. Evidence: ignored `pending-20261025/steam-val/` and herb
`~/workspace/ct-m37/val-20261027/`; DS ports55960–55969. Back up herb prefix first,
keep Steam OFFLINE/Cloud ON, stop on account/update prompts, retain every save,
and restore the pre-test prefix hash-exactly. No release, push or deployment.

Answer STEAM-VAL: **partial qualification; all three gates remain closed**.
C3 teleporter/save/fresh-reload passes both directions; D6 corridor movement and
point save/fresh-reload pass, but its next boss/ending consumer is unverified.
Completed Steam→DS and native NG+ DS→Steam start title New Game+, reach ordinary
world saves and fresh-load with independent latch/ending/generation values;
Steam X01→DS also saves/fresh-loads without the earlier count/latch loss. Complete
reset and second-ending checks remain. First-cycle EOT Arena training persists
and fresh-loads, but unknown locals and seven Arena consumables block stock
export; no sidecar return was manufactured. B4 saves `96→97` at actual `(34,27)`.
No code gate changed. All owned runtimes stopped, herb prefix hash-exactly
restored and original Steam OFFLINE/Cloud ON. See
[validation](../docs/implementation/steam-val-validation.md) and
[derived evidence](../data/steam_val.json).

## STEAM-GATE — bounded gate acceptance (October 27, 2026)

Question: which experimental scopes meet the lead's three M41 acceptance criteria,
using existing native evidence plus the complete available offline corpus sweep?
Reuse STEAM-VAL's C3 and NG+ title/start/save/fresh-reload evidence. For missing
native consumers, start from labelled archive-derived D6, CF and D4/D5 outputs
and their native controls; play the next final-encounter, Blackbird or Death Peak
consumer, then save and fresh-load per direction where the current evidence-backed
planner can produce an output. Do not bypass unowned locals to claim admission.
For Arena, continue STEAM-VAL's saved first-cycle training record, leave EOT to a
world save if that avoids unqualified field locals, export with a bound sidecar,
play/save on offline herb, return onto a different DS monster template, inspect the
record/countdown, save and fresh-reload. Pass requires all three criteria within
an explicitly bounded scope; record refusals and missing consumers as closed.
DS ports 55960–55969; retain every runtime session and restore herb's prefix backup.
Results: `data/steam_gates.json`, `docs/implementation/steam-gates-validation.md`.

## STEAM-WORLD — mid/late world continuation (October 28, 2026)

Question: can the archived Steam saves in `5D–9F`, `A0–C2`, `C4–CE`,
`CF`/Blackbird aftermath, `D0–D3`, `D4–D5` and `D6` reach an ordinary world
save without changing the story counter, and do both conversion directions
continue through a chapter consumer, save and freshly reload? Sources are the
44 labelled M38E archives, available DS corpus world saves and new archive-derived
Steam world saves; prepared STEAM-LOCALS Algetty outputs additionally test the
proved coordinate rebase and script `1F1` object 10 branch. No speculative local
ownership: diagnostic world-counter admission is labelled until all three M41
criteria pass. Per range require all available world inputs' offline counterpart
classification and exact/played bound returns, plus a converted native consumer,
ordinary save and fresh reload per direction. Retain refused/unreachable cases.
Private evidence: `pending-20261025/steam-world/`, herb
`~/workspace/ct-m37/world-20261027/`; DS ports 55960–55969 only. Preserve the
original offline Steam client/Cloud ON and restore the full pre-test prefix by
hash; stop all owned runtimes. Never push, tag, publish or deploy.
C6 follow-up: the converted DS output uses the Zeal/Ocean Palace teleporter; its
bound Steam return may consume Palace map191/script0D9 object9 at(39,33), whose
post-BB dialogue71 says Ocean Palace is complete, then save/fresh-reload on the
world. Paired startup/talk spans and counter>=BB selection must be proved first.
Result: worlds `5D–C2`, `C4–CE` and `D6` qualify; `CF`, `D0–D3` and
`D4–D5` remain closed with explicit reachability/inventory/consumer gaps.
Both C6 ports selected post-BB dialogue `71`; extra DS save `86→87` fresh-loads.
D6 Gaspar `E0`, world saves/fresh reloads and actual bound returns pass both ways.
Algetty prepared consumers pass at the bounded point only. All owned sessions stop;
herb's full prefix restores hash-exactly with Steam still OFFLINE and Cloud ON.
See `data/steam_world.json` and `docs/implementation/steam-world-validation.md`.

## STEAM-LATE2 — Blackbird and final world gaps (October 28, 2026)

Question: do the available CF Blackbird save-point saves and D0–D5 ordinary
world saves meet all three M41 criteria under the lead's Arena loss/sidecar
policy and source-specific dummy-item refusal? Use archive Steam CF/D2/D5 and
native M15 DS CF/D3/D4 inputs, with hashes and lineage in `data/steam_late2.json`.
For D0–D3, play the Last Village Commons post-D2 North Cape clue, exit to the
world, save and fresh-load both converted directions. For D4–D5, play the first
Death Peak helper's tree transformation, retreat, save and fresh-load both ways.
For CF, prove locals and stash/latches before converting; recover confiscated
gear or follow the escape route, save and fresh-load both ways. Diagnostic
counter overrides do not open gates. Preserve all failed attempts and exact plus
played bound returns. Only ports55960–55969; herb offline/Cloud ON, no client
restart or display changes. Restore the entire pre-test prefix by hashes and
retain/copy every test save outside its live folder. Record only derived evidence;
never push, tag, publish or deploy. Lead owns milestone/handoff updates.

## STEAM-E2E — installed CLI acceptance (October 28, 2026)

Question: does a wheel built from master `7b8fb711` support the documented user
journey on offline herb with Cloud ON: DS world saves at 03, 6C and D3, the CF
cell, bounded NG+ and Arena, native Steam play/save/fresh-load, Steam→DS native
play/save/fresh-load, and a bound played return to Steam? Also load the real
SNES→DS→Steam route. Use source hashes and full commands in ignored
`pending-20261025/steam-e2e/`, herb `~/workspace/ct-m37/e2e-20261028/`; DS ports
55960–55969. Consumers: early household/fair interaction, Melchior story dialogue,
Last Village North Cape clue, and Blackbird cell hint/vent or gear recovery.
Pass each stage only after an ordinary save and fresh-process reload; distinguish
CLI refusals from native failures. Retain every session/save and restore the
pre-test full prefix. Record exact documentation fixes without editing the guide.

Answer STEAM-E2E: installed-wheel journeys at 03, 6C, D3, CF and active NG+ save
and freshly reload in Steam and DS; bound played returns export for native Steam
loading. Arena's native Steam leg passes, but its played CLI return refuses while
capturing the next sidecar: the ordinary conversion omits the seven consumables
that restoration just restored (21 differing bytes). The unchanged exact-return
dry-run passes. The documented three-platform route also discovers the unrelated first-hop
sidecar and refuses; a separate intermediate source pathname permits the hop.
Final stage results, refusal reproductions and cleanup: `data/steam_e2e.json` and
`docs/implementation/steam-e2e-validation.md`. No gates or conversion code changed.

## STEAM-E2E-FIX — installed CLI defect rechecks (October 28, 2026)

Question: with a fresh wheel, does the saved-training Arena source export to
Steam, play/save/fresh-load, return through its sidecar to DS, play/save/fresh-load,
and export through the new sidecar for native Steam loading? Do the seven
consumables and frozen training survive the played return? Does SNES → real DS
→ Steam load without moving the intermediate save or removing its adjacent
first-hop sidecar? Can an admitted completed D6 source start title New Game+,
reach an ordinary world save and fresh-load? Use unchanged inputs, retain any
refusal and identify derived completed sources. Steam stays OFFLINE, Cloud ON,
PID98468 alive; no client restart or host settings changes. Evidence roots:
`pending-20261025/e2e-fix/` locally and `~/workspace/ct-m37/e2efix-20261028/` on herb;
DS ports55960–55969. Restore full prefix and separately capture userdata/cache.

Answer STEAM-E2E-FIX: fresh installed wheel passes the Arena Steam save/reload,
played DS return with next sidecar, DS save/reload and played final Steam export/
native load. Seven consumables and the monster match; 346 seconds remaining is
frozen across Steam, then falls to319 after27 native DS seconds. Both raw DS
loads differ only at the established eight character-byte clears. The SNES D3
route retains its intermediate pathname and adjacent sidecar, then loads/saves
natively in Steam. An admitted retained DS completed output derived from native
Steam29 starts title NG+, world-saves and freshly reloads with carried stats;
the original native DS completed locals13/15/255 still refuse. No gate widened.
All76 prefix members and userdata state restored; owned processes/sessions stopped,
Steam still OFFLINE/Cloud ON. Stage limits, commands and proofs:
`data/steam_e2e_fix.json`, `docs/implementation/steam-e2e-fix-validation.md`.

## M43 Real saves and continuous play (November 15, 2026)

Common pass rule applies. Each agent records sessions under
`local-data/runtime-probe/audit-20261115/<name>/` and results in `data/playthrough_results.json`.

| # | Source | Direction | Play | Pass |
|---|---|---|---|---|
| OWNER-1 | `owner_snes_s1` (`D4`) | SNES → DS, onto `owner_ds_s1`'s file and onto the earliest DS template | Load, check party, gear, techs, bag and keys in the menus against the source, fight battles, advance the story at least through Crono's revival (`D5`) and one side quest, save, fresh-reload, convert back | Menus match the source; story continues natively; the return differs from a native SNES continuation only in classified residuals |
| OWNER-2 | `owner_ds_s1` (`15`) | DS → SNES, onto `owner_snes_s1`'s file and onto the earliest SNES template | Same checks; play through the Cathedral and the Queen's rescue to the trial (`2D`), save, fresh-reload, convert back | Same |
| LONG-DS | SNES native `6C` (`hilt69` lineage) | SNES → DS | One continuous DS playthrough of the converted save from `6C` to the final battle and the ending, main story only, saving at each corpus counter; every save converts back | No stall, wrong branch, missing item/key, repeated scene or soft lock anywhere; each save's return has no new loss |
| LONG-SNES | DS native `mel6C` | DS → SNES | The same, on SNES | Same |
| NGPLUS-RETURN | M43 DS New Game+ save (`s49/frozen/checkpoint-ngplus.sav`) returned with the original restoration file onto native SNES `6C` | DS → SNES | Boot slot 1, walk on the world map, open the menu and items, save to slot 1, reload fresh | Boot and reload checks exact; New Game+ opening (1000 A.D., counter `03`); carried levels and EXP; New Game+ starter gear; carried bag; save count advances by one. Passed November 20, 2026 ([record](../docs/implementation/m43-ngplus-return-validation.md)) |
| NGPLUS-EXTRAS | M43 SNES New Game+ save (`play-long-snes/s55/frozen/checkpoint-ngplus.srm`) returned with the original restoration file onto native DS `6C` | SNES → DS | Boot slot 1, walk, open the menu and items, save to slot 1, reload fresh. From the title, open Extras on file 1 and compare Theater, Art Gallery, Music Box and the menu with the DS-played New Game+ save | Boot and reload exact except the eight known character bytes; New Game+ opening with carried levels and bag; Extras show the Wedding Ceremony, the seven sketches and all music; Ending Log, the ending movie and Magus's entry stay `???`. Passed November 21, 2026, before the lead's Dojo-list addition, which was checked by bytes only ([record](../docs/implementation/m43-ngplus-return-validation.md)) |
| DSONLY-1 | `srm_side_quests2_s1` (`D5`) | SNES → DS onto a DS template with no DS-only progress, and onto one with Arena/Sanctum/Vortex progress | Open the Lost Sanctum, play its first quests; enter a Dimensional Vortex if reachable; visit the Arena; save, reload, convert back and forth | DS-only content starts cleanly on the fresh template and continues the template's on the used one, with no corruption; what the report says is kept from the template is what the game shows |

### M42 TECH-VALIDITY-2 (FIX-CORE-2)

Question: do native Enhasa final-battle SNES slot 1 (Ayla count 8/mask 00)
and GameFAQs 18311 DS slot 1 (Frog count 2/mask FF) load, show techniques in
the menu, and retain these values after a normal in-game save and fresh reload?
Use their corpus paths, no conversion or memory edits. Inspect the relevant menu,
return to the save point and save once. Pass establishes tolerance, not native
producibility; ROM learning/menu/battle consumers must separately explain it.
Evidence: `local-data/runtime-probe/audit-20261115/fix-core2/`; ports 56040–56049.

Answer/checkpoint: Enhasa slot 1 retained count8/mask00 through native menu/save;
fresh reload matched all ten regions. Ayla displayed dimmed Kiss only. GameFAQs
18311 boot technique bytes matched; Frog inspection and fresh reload incomplete,
freeze rejected at capped save count99. Strict admission unchanged pending static
writer/consumer audit. See `docs/implementation/m42-validation.md` and JSON.

## M46 player preferences (OPTIONS)

Question: do the owner's native SNES/DS options follow a conversion in both
profiles, and survive a normal save, fresh process and return conversion?
Sources: corpus `owner_snes_s1`, `owner_ds_s1`; native changed preference reference
from the SNES owner session (speed 1, Wait, menu memory on). Ports 56050–56059.
Pass: source speed/message speed, mode and cursor preferences appear on the target
options screen; frozen in-game saves return the owned masks exactly. Preserve
platform-only preferences and verify byte ownership. Evidence and explicit limits:
`docs/implementation/m46-options-validation.md`, `data/m46_options_validation.json`.

### M42 TECH-VALIDITY-3 (FIX-CORE-3)

Extend TECH-VALIDITY-2 to the converted platforms: Enhasa final-battle slots 1
and 3 SNES -> DS, Frog GameFAQs 18311 slot 1 DS -> SNES, and native GameFAQs
18394 bag menus. Do the unusual count/mask bytes survive menu, one battle,
save, fresh reload and return conversion? Pass only the stages actually observed;
keep failed saves/transitions and report gaps. Existing TECH-VALIDITY-2 supplied
the source/native question for the initial menu controls in this continuation.
Scratch `audit-20261115/fix-core3/`; ports 56040–56049. No save/RAM edits.

### M42 DS gate repair (FIX-DSGATES, November 15, 2026)

Convert `srm_side_quests2_s1` (D5) onto `fair_pre` DS with no incoming
restoration file; fly to 600 A.D. (115,28), enter the Lost Sanctum,
observe the native first-visit scene, leave, save outside and fresh-reload.
Control: convert `enhasa_thetimeegg_s1` (D3), whose paired native DS marker
is zero, and check that the same gate remains closed. Ports 56060–56069.

## M40 Windows and Steam Cloud (written November 21, 2026; run December 3, 2026)

`WIN-CLI`, `WIN-PAGE`, `WIN-STEAM` and `CLOUD-SHORT` passed
([record](../docs/implementation/m40-windows-cloud-validation.md)); `STEAM-N4` was not run.

Plan: [windows-verification.md](windows-verification.md); steps and pass rules:
[windows-session.md](windows-session.md). The Windows side is run by an agent with computer
use on the owner's PC; evidence returns to ignored `local-data/runtime-probe/m40-windows/`.

- **WIN-CLI.** Does the released 1.2.2 wheel, installed on Windows, give the same exit
  codes and output bytes as the Mac for the kit's ten cases, in a pipe and in a real
  terminal? Pass: every case `same`; no garbled or failing output in either console.
- **WIN-PAGE.** Does the live page convert the owner's pair to the same bytes in Edge,
  Chrome and Firefox on Windows, and do the pixel headings and the forced-colours view
  hold up? Pass: equal hashes; readable headings; slot states distinct by shape.
- **WIN-STEAM.** Does a DS save converted into a Windows-native Steam slot (Cloud OFF)
  load, play, save and load again after a full restart, and does the played save convert
  back to DS and load in the DS test core? Pass: both loads show the carried gold, play
  time, names and levels; unselected files unchanged except the game's own rewrites; the
  original folder is restored byte for byte.
- **CLOUD-SHORT** (owner's yes on the day; herb online for the window). After that import,
  what does Steam do when Cloud is switched back on, does the save reach herb and return
  byte-identical, what does a conflict offer in each direction, and can a wrong outcome be
  undone from a snapshot? Pass: every outcome recorded with hashes; the wanted set ends on
  the server and on both machines.
- **STEAM-N4** (herb, offline; does not need the Windows PC). Check N4 of
  `data/steam_cloud_import.json`: selected-slot index, missing or zeroed `meta.bin`,
  missing `common.bin`, manual slot 4 as `save_20.bin`, Resume as `save_03.bin`. Pass:
  listing, explicit load, save destination and fresh reload recorded for each variant.
