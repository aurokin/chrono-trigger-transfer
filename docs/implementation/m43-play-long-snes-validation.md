# M43 LONG-SNES: continuous play through `BD`

November 15–16, 2026. **Incomplete; relay6 qualified `9F`, `AB`, and `BD`.**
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
at the first available safe point. No GameOver or reload retry advanced this run.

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

Final party: Crono/Marle/Ayla level 27, full HP 478/412/486 and MP 60/64/56.
Stock: 17 Ethers, 56 Mid Tonics, 10 Revives, 9 Shelters; gold 8634. All owned
runtimes are stopped and port 56020 is free. T0 results are in JSON.

CF/D3/D5/D6, Lavos, ending/credits, New Game+, returned-DS gameplay, identical-input
native replay of the full lineage and hardware/other emulators remain unverified.
LONG-SNES/M43 remains open. Scratch `stop-note.md` gives the exact resume command
from save 59 into unused `s21`.
