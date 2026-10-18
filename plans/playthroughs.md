# Playthrough questions (M11–M15)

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
