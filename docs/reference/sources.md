# Sources

These are the sources this folder was built from.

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
| SRC-12 | open-source-tooling | turtle-insect/ChronoTrigger — Item.cs | Confirms each DS inventory entry is 4 bytes: u16 ID + u16 count, with count clamped to 99. | https://github.com/turtle-insect/ChronoTrigger/blob/main/ChronoTrigger/Item.cs |
| SRC-13 | emulator-doc | DeSmuME dsv.txt | Confirms .dsv is raw save data with a footer; the raw game data starts at offset 0x0000. | https://github.com/TASEmulators/desmume/blob/master/desmume/doc/dsv.txt |
| SRC-14 | community-guide | GameFAQs — Chrono Trigger Arena of the Ages Guide | Useful gameplay-context source showing Arena is treated as its own entity and save interactions can differ from normal game state. | https://gamefaqs.gamespot.com/ds/950181-chrono-trigger/faqs/54975 |
| SRC-15 | community-research | Chrono Compendium — Event Command Differences | Snippet indicates DS/Steam versions added a separate block for new variables/event flags beyond original memory assignment space. | https://www.chronocompendium.com/Term/Event_Command_Differences.html |
| SRC-16 | open-source-tooling | turtle-insect/ChronoTrigger — Character.cs | Confirms DS character-name fields are read as 10-byte Shift_JIS text strings. | https://github.com/turtle-insect/ChronoTrigger/blob/main/ChronoTrigger/Character.cs |
| SRC-17 | open-source-tooling | codergal6502/EpochEditor | Independent modern SNES SRAM editor that corroborates slot size, checksum storage/behavior, party offsets, save count, gold, and the `0x80` empty-party sentinel. | https://github.com/codergal6502/EpochEditor |
| SRC-18 | open-source-tooling | j-tai/dsv2sav — dsv2sav.py | Independent `.dsv` converter corroborating that DeSmuME `DSV` is raw save data plus footer and that `DSV ⇔ SAV` is wrapper removal/addition. | https://github.com/j-tai/dsv2sav/blob/master/dsv2sav.py |
