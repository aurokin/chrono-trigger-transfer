# Sources

This register preserves external source IDs used by the original research and
format references. Availability and download observations describe acquisition
at that time; external links were not revalidated in the documentation refresh.
See the [research summary](research-summary.md) for current conclusions and the
[research index](../research/README.md) for newer ROM and runtime evidence.

Public availability does not authorize redistribution. Raw saves, cloned
references and binary inputs remain ignored under `local-data/`. Editor labels
are corroboration, not authority over later controlled findings.

| ID | Tier | Source | Why it matters | URL |
|---|---|---|---|---|
| SRC-01 | official | Nintendo UK — Chrono Trigger (Nintendo DS) | Official version context. Confirms DS remake, new dungeon, DS Wireless Play, touch/classic mode. | https://www.nintendo.com/en-gb/Games/Nintendo-DS/Chrono-Trigger-270297.html |
| SRC-02 | official | Square Enix — Chrono Trigger | Official franchise/product page for version context. | https://www.square-enix-games.com/games/chrono-trigger |
| SRC-03 | community-technical | Data Crystal — Chrono Trigger (SNES) | SNES technical metadata including SRAM size. | https://datacrystal.tcrf.net/wiki/Chrono_Trigger_%28SNES%29 |
| SRC-04 | community-technical | Data Crystal — Chrono Trigger (SNES)/RAM map | Most complete public map found for SNES SRAM slot structure and confirmed offsets. | https://datacrystal.tcrf.net/wiki/Chrono_Trigger_%28SNES%29/RAM_map |
| SRC-05 | community-technical | Data Crystal — Chrono Trigger (SNES)/TBL | SNES text table used to decode save-slot names. | https://datacrystal.tcrf.net/wiki/Chrono_Trigger_%28SNES%29/TBL |
| SRC-06 | open-source-tooling | mcred/chrono-trigger-save-editor — Editor.go | Open-source SNES save editor confirming 3 slots of 0xA00 and checksum generation logic. | https://github.com/mcred/chrono-trigger-save-editor/blob/master/internal/app/Editor.go |
| SRC-07 | open-source-tooling | turtle-insect/ChronoTrigger — SaveData.cs | Open-source DS save editor exposing DS format marker, slot base, slot stride, and slot checksum rule. | https://github.com/turtle-insect/ChronoTrigger/blob/main/ChronoTrigger/SaveData.cs |
| SRC-08 | open-source-tooling | turtle-insect/ChronoTrigger — General.cs | Confirms DS local offsets for money, save count, party, Silver Points, Cat Food, and Epoch name. | https://github.com/turtle-insect/ChronoTrigger/blob/main/ChronoTrigger/General.cs |
| SRC-09 | open-source-tooling | turtle-insect/ChronoTrigger — ViewModel.cs | Confirms DS local ranges for item categories and per-character name/status block strides. | https://github.com/turtle-insect/ChronoTrigger/blob/main/ChronoTrigger/ViewModel.cs |
| SRC-10 | open-source-tooling | turtle-insect/ChronoTrigger — MainWindow.xaml | Confirms the current DS editor exposes exactly three visible save slots. | https://github.com/turtle-insect/ChronoTrigger/blob/main/ChronoTrigger/MainWindow.xaml |
| SRC-11 | open-source-tooling | turtle-insect/ChronoTrigger — PartyIDConverter.cs | Confirms DS party empty-slot sentinel handling (0x80 -> empty UI selection). | https://github.com/turtle-insect/ChronoTrigger/blob/main/ChronoTrigger/PartyIDConverter.cs |
| SRC-12 | open-source-tooling | turtle-insect/ChronoTrigger — Item.cs | Historical editor uses 4-byte entries and u16 counts; direct ROM consumers supersede count width with u8 at +2, leaving +3 opaque. | https://github.com/turtle-insect/ChronoTrigger/blob/main/ChronoTrigger/Item.cs |
| SRC-13 | emulator-doc | DeSmuME dsv.txt | Confirms .dsv is raw save data with a footer; the raw game data starts at offset 0x0000. | https://github.com/TASEmulators/desmume/blob/master/desmume/doc/dsv.txt |
| SRC-14 | community-guide | GameFAQs — Chrono Trigger Arena of the Ages Guide | Useful gameplay-context source showing Arena is treated as its own entity and save interactions can differ from normal game state. | https://gamefaqs.gamespot.com/ds/950181-chrono-trigger/faqs/54975 |
| SRC-15 | community-research | Chrono Compendium — Event Command Differences | Snippet indicates DS/Steam versions added a separate block for new variables/event flags beyond original memory assignment space. | https://www.chronocompendium.com/Term/Event_Command_Differences.html |
| SRC-16 | open-source-tooling | turtle-insect/ChronoTrigger — Character.cs | Confirms DS character-name fields are read as 10-byte Shift_JIS text strings. | https://github.com/turtle-insect/ChronoTrigger/blob/main/ChronoTrigger/Character.cs |
| SRC-17 | open-source-tooling | codergal6502/EpochEditor | Independent modern SNES SRAM editor that corroborates slot size, checksum storage/behavior, party offsets, save count, gold, and the `0x80` empty-party sentinel. | https://github.com/codergal6502/EpochEditor |
| SRC-18 | open-source-tooling | j-tai/dsv2sav — dsv2sav.py | Independent `.dsv` converter corroborating that DeSmuME `DSV` is raw save data plus footer and that `DSV ⇔ SAV` is wrapper removal/addition. | https://github.com/j-tai/dsv2sav/blob/master/dsv2sav.py |
| SRC-19 | public-fixture-archive | RetroMaggedon — Chrono Trigger (Super Nintendo) Save Files | Public SNES save archive with downloadable `.srm` fixtures. Directly downloadable from the page and useful as raw-SNES regression inputs after local validation. | https://retromaggedon.com/index.php/chrono-trigger-snes-save-files/ |
| SRC-20 | public-fixture-archive | FantasyAnime — Chrono Trigger - My SRM Game Saves | Public SNES save archive with many labeled `.srm` fixtures. Directly downloadable from the page and useful as raw-SNES regression inputs after local validation. | https://fantasyanime.com/squaresoft/ctsaves-srm.htm |
| SRC-21 | public-fixture-archive | Zophar — Chrono Trigger Savestates | Public Chrono Trigger download archive with usable raw `.srm` saves on the save list page. Directly downloadable save links are exposed for the list entries. Useful as raw-SNES fixture source and negative cases. | https://www.zophar.net/savestates/snes/chrono-trigger.html |
| SRC-22 | public-fixture-archive | GameFAQs — Chrono Trigger DS save-game page | Public DS save-game listing that exposes `.dst` and `.duc` save entries. Local ingestion has now yielded extracted raw DS fixtures from several of those Action Replay containers, so this source is confirmed as a reusable public DS corpus rather than only a candidate listing. | https://gamefaqs.gamespot.com/ds/950181-chrono-trigger/saves |
| SRC-23 | public-fixture-archive | The Tech Game — Chrono Trigger DS (J) R4 Save | Public DS save listing / archived download candidate. The page redirected during crawl, so direct downloadability is unconfirmed. Useful as a candidate DS sample corpus if a mirrored download can be recovered. | https://www.thetechgame.com/Downloads/id%3D67023/chrono-trigger-ds-j-r4-save.html |
| SRC-24 | public-fixture-archive | Deth Guild — Chrono Trigger DS `.sav` | Historically downloaded 65,536-byte Chrono Trigger DS raw `.sav` fixture, validated locally as `ds-raw` and retained as an exploration input with provenance. | http://www.dethguild.com/wp-content/uploads/files/misc_games/saves_DS/CHRONO%20TRIGGER%20SQUARE%20ENIX_01.sav |
| SRC-25 | public-fixture-archive | Reddit / Google Drive Chrono Trigger save share | Publicly shared 65,536-byte battery save reachable without sign-in. Downloaded locally and validated as `ds-raw`; useful as a public single-populated-slot DS fixture with custom names. | https://drive.google.com/file/d/17fUixfyTI9gUn52EmLLXJ0pEaO8Gj0JF/view?usp=sharing |
