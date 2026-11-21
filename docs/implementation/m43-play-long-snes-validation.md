# M43 LONG-SNES: continuous play to the ending and New Game+

November 15–21, 2026. **Complete: relay6 qualified `9F`, `AB`, `BD`; relay8 `CF`, `D3`, `D5`; relay10 `D6`; relay11 beat Lavos, watched the ending and qualified the New Game+ world save. One converter finding on the New Game+ return (DS Extras bytes).**
[Question](../../plans/playthroughs.md#m43-real-saves-and-continuous-play-november-15-2026) ·
[Evidence](../../data/m43_play_long_snes_validation.json) ·
[Playthrough index](../../data/playthrough_results.json).

At `8e33727aaea6939a7a8f6455a621fe34f6e33090`, the campaign CLI converted native DS
`mel6C` slot1 onto earliest SNES `fair_pre` slot1. This lineage was exported once;
later sessions reload played saves. Returned DS files never advance it. Raw
sessions, inputs, captures and saves remain under ignored
`local-data/runtime-probe/audit-20261115/play-long-snes/`.

## Played and checked

Earlier relays qualified `6F/78/7B/7E/88` and defeated Slash, Flea and Ozzie at `89`.
Relay6 defeated Magus, completed Laruba/Dactyl/Ayla recruitment, NizbelII and
Azala/BlackTyranno, then reached `9F`. Played Zeal, charged the pendant, took Golem's
expected nonfatal plot loss and the exile at `AB`. Continued through Krawlie, the Epoch,
Algetty, Mud Beasts (Imp escaped), all seven MtWoe formations and Gaia. Played
Melchior's rescue, collapse, Schala's abduction and Ruby Knife at `BB`, returned to Zeal,
defeated Dalton and entered Ocean Palace at `BD`. Every boss has a native save/freeze
at the first available safe point. Relay6 had no GameOver or reload retry.

| Checkpoint/save | SHA-256 | Fresh SNES reload | Return to original DS |
|---|---|---|---|
|9F/52|`d94f07fea9f7201fcd3269e0ec19f17d02a39d3da95bbf1a7258510d0bb83855`|Ten exact|Exit0/losses[]|
|AB/53|`f03d9605d1e40acc193cf54f516a32bb28080280eb47d9443966f1cade90ff20`|Ten exact|Exit0/losses[]|
|BD/59|`f5a74bb24e134250d69bfa9834ba9f502e7e5116452595db2af0a0b1b5fdf0f3`|Nine exact; native entry copy|Exit0/losses[]|

All returns explicitly use the original DS6C template and export sidecar.
Unselected SNES/DS slots 2/3 remain exact. **BD's raw reload remains false**: only
tertiary XY `8,11` becomes primary `10,23`, exactly the retained M18 native BD control.
The other nine regions are exact. Earlier `7E/89` native reload exceptions remain
recorded in JSON; raw reports were not rewritten.

## Differences and player variance

At `9F/AB`, ten native-DS event residuals retain the source-history, optional castle
chest/prison/trap, template and route classifications. BD adds only the retained
native fair detour `052/05E` and omitted Rubble `1A5`; raw `14C` uses its known platform
category. All eleven transported AB→BD event changes match native progression.
The secondary `100` location matches native SNES; bench order and barter drops are
ordinary player history. Other public-reference event differences match the
closer same-counter native DS saves. No unexplained residual or demonstrated
converter defect was found. The CLI's unknown continuation status and three
template-owned obligations `14C/1EC/1EE` are unchanged from `AB`.

Magus used 3 Revives; Mud Beasts required one Lucca revival. A wrong-window pixel
parser caused two MtWoe KOs. Gaia required 4 Revives, 14 Mid Tonics, and 7 Ethers after
controller waiting/healing delays; all three survived its finish. Dalton used
no items and caused no KOs. Incorrect tech selections, initialization/late-wave
messages and interrupted-step transients are retained as controller evidence.
The Epoch naming slip was corrected through the native keyboard; shared names
match after DS character-width normalization. No RAM/save edits or emulator states.

Relay6 ended with Crono/Marle/Ayla level 27 at BD save 59.

## Relay7 and relay8: Ocean Palace to `D5`

Relay7 (cancelled mid-run, uncommitted) played the Ocean Palace from BD to the
pre-Twins save point at `C6` (saves 60–62). Relay8 resumed relay7's live session
mid Golem Twins fight, then played: Twins (`C9`, save 63), the scripted Lavos loss,
Crono's death, the Last Village and Dalton's capture (`CF`, save 64); the Blackbird
escape with all five native recoveries, the fleeing Golem Boss, Dalton Plus and the
flight (`D2`, save 65); North Cape with the fight refused and Magus joining (`D3`,
save 66); the Black Omen's rise (`D4`), Gaspar's Time Egg, the Clone, Keeper's Dome,
Death Peak and its three Lavos Spawns, and Crono's revival (`D5`, save 73).

| Checkpoint/save | SHA-256 | Fresh SNES reload | Return to original DS |
|---|---|---|---|
|CF/64|`5ee5c4d4e2f3d69f824686c00bb7072e916a7e6e049a13d402cfb145ea7b205c`|Nine exact; tertiary location normalized|Exit0/losses[]|
|D3/66|`359b1845b6cfa9560e1cb31011f9af34cc406880e18598d924b189111b61e49f`|Ten exact|Exit0/losses[]|
|D5/73|`bdf727b339de3c8a25631f665c926925d36b9af6bb3b0faacba11a43fb06c35d`|Nine exact; tertiary location normalized|Exit0/losses[]|

The CF and D5 reload exceptions are the first save after a scripted arrival: the
tertiary location keeps the arrival tuple and the engine normalizes it on load.
M18 q05 (CF) and q07 (D5) recorded the same pattern. Each played save was compared
with the native M15 DS save at the same counter. New differences are all classified
(JSON): Ocean Palace chest 230 and the skipped Red Scout encounter; this player's gear
and gold in the confiscation escrow; Blackbird conveyor and guard/Turret encounter
flags; the skipped optional Death Peak chest and the DS-only `1FB` marker (both as in
M18 q07); silver points and Bekkler doll history; bench order and facing. The
`BD` residuals carry over unchanged. No unexplained difference or converter defect.

This lineage had no Crono doll: native M15 won it at the fair before Crono died.
Relay8 won 17 Gato fights for silver points and played Bekkler's 40-point Clone
game; the winning run answered all 22 poses with ordinary inputs, reading the
clone's pose and the answer state from RAM (read only). Three failed attempts cost
30000 G, and two slips started the 10-point show. Two Lavos Spawn attempts ended in
GameOver from operator helper faults: an Attack confirmed on the shell, then a
menu parser forced to the wrong window position. Each was replayed from the last
in-game save in a fresh process. Magus's naming screen took four stray A presses;
the name was retyped. No RAM/save edits or emulator states.

Party at D5: Crono/Ayla/Robo active (as native), levels 30–38; gold 10084.

Relay9 (no new checkpoint): resumed save 73 without reconversion. The party (levels
30–38) wiped at Mega Mutant, the first Black Omen boss, so relay9 levelled with 18
Geno Dome conveyor passes (Robo must lead at the entrance console on every pass)
to levels 50–55, and bought gear from the Last Village Nu and supplies in Truce and at
the Omen's 13B Nu. It then cleared the 12000 BC Black Omen from the entrance to the
map 145 save point: Mega Mutant, the statue pairs that take damage only from Ice,
the 13F statue battle, Giga Mutant and the upper-145 statue battle (likely Terra
Mutant), after which the 145 save point became usable. Latest safety save: save 100
at 145 (`7ca1233b…`), counter still `D5`. Eleven Game Overs: two from strength
(Mega Mutant, a conveyor wave), the rest from operator and helper faults (unattended
battles after a helper exit or a timeout, field-menu presses landing on the title
screen's Continue/New Game). Each was replayed from an in-game save; no RAM/save
edits or emulator states. Nothing in play looked wrong between `D5` and save 100;
no converter finding.

## Relay10: Black Omen to `D6` inside Lavos

Relay10 resumed save 100 without reconversion. It beat Elder Lavos Spawn (head only)
and the five 1C2 guards and saved at 1C2 (101/102, Magus/Marle/Crono, levels 50–55).
The SNES menu offers no reserve exchange outside the End of Time. The Zeal chain took
five attempts from save 102. Area spells on the final Queen hit her hands, which
answer with Life Shaver/MP Buster. The fifth attempt won: Queen 1, Mammon Machine,
then the final Queen, attacked on the head only. The counter became `D6` on the 6B
re-entry, as natively. The party then cleared Lavos shell modes 1–10 and reached the
1DA save point (save 103). A fresh load of that save normalized the tertiary location
from the entry tuple to the save tile, as native M15 s68 did. The resave at the same
point (104) is the `D6` checkpoint.

| Checkpoint | SHA-256 | Fresh SNES reload | Return to original DS |
| --- | --- | --- | --- |
| `D6` save104 (1DA 11,60) | `e1583645…d79b` | all ten regions exact | exit 0; one lossy warning: save count 104 → 99 (DS cap) |

Compared with native M15 DS `D6` (same Omen route), locations are equal and nothing is
unexplained. Two Black Omen difference groups were already set at the pre-Zeal save 102
and were 0 at `D5`, so SNES play wrote them, not the converter. `072/073/13F/14E` are
route flags whose played bits are a subset of the public native SNES `D6` save.
`166/168/16A` equal the public SNES values exactly; both DS lineages differ there
(platform value). Also: `01A.80`, the 1C2 chest, was opened only natively (player
variance), and `1A5` gained `C0` in both, with the old `01` difference unchanged. The
save-count clamp is the documented DS limit; native M15 `D6` also stops at 99.

Relay10 then restocked: 1DA time gate → End of Time → Epoch → Last Village Nu. The Nu's
shop `0x09` lists gear first, then Mid Ether 2000, Full Tonic 700 and Revive 200.
Medina charges humans about 90× normal prices. The party returned by the End of Time
bucket and the shell mouth (saves 105–107). Inner Lavos fell three times. The Lavos
Core (center 10000, left 2000 healer, right 30000) beat the party five times within
7–18 actions; single hits reached ~860 and party-wide hits ~400–950. Robo replaced
Marle, and 30 Barriers and a spare Star Sword were sold for an Aeon Suit, two Aeon
Helms and supplies (saves 108/109). Survival improved, but the best damage dealt was
~2600 of 42000. The latest save is 109 at 1DA.
Operator slips, one line each: stray A presses re-entered the Medina pillar; a Bronze
Bow was sold by mistake; a menu was left open during a scripted walk (no change). No
RAM/save edits or emulator states. No converter finding.

Relay11 (saves 110 and New Game+ 1). The SNES Core records use the DS layout
(`0x5E2D + slot×0x80`): the right part's defence `+0x3E` reads `FF` and magic defence
`+0x3C` `64`, both drop to `7F`/`32` when the left part dies and stay low for a while after
it revives. A relay controller (`tools/boss_r11.py --core`) used Crono's Confuse and plain
attacks on the left part and Luminaire/Dark Matter on the right only in that window. Robo
went back to reserve for Marle (Haste, Life 2); 44 spare Shields paid for Aeon Suit/Helm on
Marle (defence 108→148), an Aeon Helm on Magus, 35 Mid Ethers and 30 Full Tonics (save
110 at 1DA). The Core fell on the sixth relay11 attempt (Magus 55/Marle 50/Crono 53).
The ending at Guardia and the night fair ran through the credits to "The End"; the only
SRAM change was the title gate `0x1FE2` `00→FF`. New Game+ from slot 1 reset gold to
200 (+200 from Mom), moved worn gear to the bag and restarted the save count at 1, as the
native evidence in [New Game+ return](m43-ngplus-return-validation.md) describes. The
world save outside Crono's house (`1F0` 55,35, counter `03`) was frozen with a relay copy
of the harness freeze that accepts the restarted count (SHA-256 `066cf8be…`); its fresh
reload was exact in all ten regions.

| Return of the New Game+ save | Exit | Result |
|---|---|---|
| Worktree `d70e3d6`, original sidecar | 2 | refused: timer 134 below exported 21446 (fixed on master) |
| Worktree, no sidecar (control) | 0 | no losses; shared identity exact except equipment-id encoding and DS-only `0x1FB` |
| Master `95a57e2`, original restoration file | 0 | no losses; 9 restored (7 names, Epoch name, Extras byte), 4 left out by the new cycle (minimap, area registry, Arena, DS-only events) |

**Finding (master, New Game+ return).** DS Extras/movie bytes `0x20AC..0x20AF` come back
as `08 00 1F 00`. This lineage's own `D6` return wrote `F8 00 7F 00`, and real DS play of
the same route (LONG-DS) holds `FA 03 7F 80` after the ending and keeps it through New
Game+. The bytes are derived from the current cycle's joins and counters, which New Game+
restarts, and the restoration file only holds the `6C` values. The DS clear count
`0xD54` also returns 0 (DS: 1). Repro: `ct-convert s55/frozen/checkpoint-ngplus.srm
native-hilt6C-world34.sav --restoration-file converted.srm.saveconv.sidecar.json`.
(Fixed November 21, 2026: the return now holds `F8 03 3F 80 7F 00`, the full music list and clear count 1; see [finished-game Extras](m43-ngplus-return-validation.md#finished-game-extras).)
`--unlock-new-game-plus` changes only `0x7859` and its settings checksum.
Operator slips: an A batch typed "AAAAA" over Lucca's New Game+ name entry (deleted and
re-entered "Lucca" before saving); one attempt was launched while the previous fight was
still running (the reload was refused; no effect).

Returned-DS gameplay, identical-input native replay, a native SNES New Game+ save for
comparison and hardware/other emulators remain unverified.
