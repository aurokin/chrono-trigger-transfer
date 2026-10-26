# Other Chrono Trigger versions: can the converter support them?

Status: research only, 2026-10-25. No code or data changed. Effort, viability and value ratings come from the per-family evaluations after a skeptic review. Where the two disagreed, this page takes the more conservative view unless the sources clearly settled the point, and says so. **Guess** marks inference. **Unknown** marks anything nobody has confirmed.

Later October 25: European DS (M32) and Japanese DS (M33) were qualified; see
[declared versions](../../data/declared_versions.json) and
[Japanese DS validation](../implementation/japanese-ds-validation.md). The proposed
work and unknowns below describe the earlier evaluation, not current support.

## 1. Answer

Chrono Trigger shipped in several forms:

- Japanese Super Famicom (1995)
- USA SNES (1995, already supported)
- Japanese PlayStation (1999) and the North American *Final Fantasy Chronicles* disc (2001), later sold as PSone Classics
- Wii Virtual Console (2011: JP, NA, EU)
- Nintendo DS: Japan and USA (2008, USA already supported) and Europe (2009)
- iOS (2011) and Android (2011 Japan / 2012 worldwide)
- Windows/Steam (2018)
- A Japanese i-mode feature-phone port (2011)

The closest candidates are the European DS and the Japanese DS. Every structural marker in the USA DS save is a Japanese Shift_JIS string, so the save code very probably comes from the Japanese build, and the European build is a later localization with the same En/Fr language pair. Both probably use the exact container the converter already reads. The missing piece is evidence, not code: we need a ROM the owner dumped themselves and native saves.

Add them first, European DS and then Japanese DS. Add the Japanese Super Famicom after the Japanese DS so that Japanese players get a same-language path.

Steam has the most player value and easy file access. It is a separate, larger project with a new encrypted multi-file container and policy decisions, so it should be the first "new container" track if the owner wants reach more than low cost. PlayStation and mobile are low-viability for now.

Some routes are already covered because they write a plain 8 KB `.srm` of the USA SNES ROM: flash carts, MiSTer and cart dumpers. That is expected but not yet confirmed with a real sample.

## 2. Version families

| Version family | Releases | Save format and closeness to what we support | How players get saves | Effort | Viability | Player value |
|---|---|---|---|---|---|---|
| **European DS** | *Chrono Trigger (Europe) (En,Fr)*, 2009-02-06 | Probably byte-identical to USA DS (same port and languages, public save editor has no region split). Unconfirmed. No region marker, so the converter accepts EU saves as USA today without a warning. | Emulators (melonDS, DeSmuME `.dsv`, DraStic): easy. Flash carts / TWiLight: easy. Retail cart: DSi/3DS homebrew dump, moderate. | **M** (S only if a ROM diff shows code identical apart from header and text) | High | Moderate. Many EU players already use the USA ROM in emulators, which is covered. Main gain is a verified support statement. |
| **Japanese DS** | クロノ・トリガー NTR-YQUJ, 2008-11-20. A claimed "Ultimate Hits" reissue was not found and probably does not exist (unconfirmed). | Same container very likely (USA save markers are Japanese). New questions: kana names in the 10-byte Shift_JIS fields, and an in-game Japanese/English language switch whose storage location is unknown. | Same as EU DS. The repo's padded R4 dump shows flash-cart padding is a real case. | **M** (L if localization moved event, item or settings fields) | High | Moderate to low alone. Higher as half of a JP SFC ↔ JP DS pair. |
| **Japanese Super Famicom** | SHVC-ACTJ-JPN, 1995-03-11. No retail revision found. Prototype and *Jet Bike Special* builds are out of scope. | Probably the same 8 KB / 3-slot SRAM (same codebase; the TAS shows three checksum-gated slots). Needs a new kana name codec. Checksum, slot size, event buffer and the `0x1FE2` New Game+ gate are not confirmed. A JP `.srm` cannot be told from a USA one. | Emulators, flash carts, MiSTer: easy. Cart dumper: moderate (dead batteries are common). JP Wii VC: hard (see the VC row). | **M–L**. The evaluation said L, the critique M. Kept at L until a trace confirms the USA layout, M after. | Medium | Niche. Japanese players and importers. Best paired with JP DS. |
| **Steam (Windows)** | App 613830, 2018. Patches through 2018; 2022 update raised manual slots to 20. | New container: a Blowfish-like cipher in CBC mode over one file per slot (`save_NN.bin`, 7,888+ byte variable-length payload), a `meta.bin` JSON index with a 9-byte tail, and a 34-byte `common.bin`. Contents are DS-derived. The story counter (event buffer byte 0) at payload `0x201` reproduces across 44 local decrypted saves. The rest of the 512-byte window is unverified. | Plain files under `Documents\My Games\Chrono Trigger` (Proton path on Deck/Linux): easy. Steam Cloud can overwrite imports. Writing a slot back needs a `meta.bin` update. | **L** | Medium | Probably the largest current audience (**guess**, no data). Easy file access. |
| **PlayStation** | SLPS-02430 (JP 1999) and reissues; SLUS-01363 in *FF Chronicles* (NA 2001) and Greatest Hits; PSone Classics 2011 (PS3/PSP/Vita) | New container (PS1 memory-card filesystem plus many wrapper formats). The save payload, any game checksum, the name encoding and the Extras system file are all undocumented. Cheat codes hint that the port keeps the SNES character-block layout but moves other fields. JP saves use 2 blocks and NA 1 block, which hints at different payloads. | Emulators (raw 128 KB cards): easy. MemCard PRO / card readers: moderate. PS3/PSP/Vita: signed containers, hard. | **L** (upper end, XL risk) | Low (lowered from medium by the critique) | Niche. Least-played modern release. |
| **Mobile (iOS/Android)** | iOS 2011; Android 2011 (JP, possibly a separate Square Enix Market build) and 2012; 2.0 update 2018; 2.1.x 2022–23 | Same engine as Steam, but never examined. Android 2.1.5 file names differ (`Chrono_sp_*.dat`). Cipher, key and payload equality with Steam are unknown. The Arena of the Ages is absent (known). | Android: root or a rooted emulator. iOS: backup tools (whether the saves are included is unconfirmed). Cloud sync interferes. Hard for most players. | **XL** standalone (the critique said L; kept at XL until mobile = Steam payload is shown). About L after a Steam track. | Low | Large install base, but only enthusiasts can reach the files. |
| **Wii Virtual Console and hardware routes** | Wii VC JP 2011-04-26, NA 05-16, EU 05-20. No Wii U VC, New 3DS VC, SNES Classic or NSO release found. | NA/EU VC `savedata.bin` is plain SRAM according to two generic tools; no Chrono Trigger sample checked. SD export is an encrypted, console-signed `data.bin`. Flash carts, MiSTer and dumpers write the plain 8 KB `.srm`. Retron 5 wraps SRAM in a header plus zlib. JP VC carries JP SFC SRAM. | Flash carts, MiSTer, dumpers: easy. Wii VC: homebrew or Dolphin to extract; writing back needs SaveGame Manager GX or Dolphin. | **S** (container plumbing; JP VC inherits JP SFC cost) | Medium | Modest. Cart and flash-cart players mostly need documentation. Wii VC owners are few. |
| **i-mode (JP feature phone)** | 2011-04-25, two parts | Rebuilt port; save format unknown and kept on phone storage. | Effectively no path; the service has been wound down. | n/a | Not viable | None in practice |

Format knowledge for the VC row is "partial" for this title. The generic containers are documented, but nobody has examined a Chrono Trigger VC save.

## 3. Recommended order

1. **Version-identity guard and documentation (no new version).** Every candidate in the USA containers (EU DS, JP DS, JP SFC, fan translations and ROM hacks) is accepted today without warning.
   - The SNES adapter does warn on name bytes outside its table (`adapters/snes.py`: "unsupported SNES name bytes rendered as placeholder text").
   - Kana bytes that land on Latin or token entries would still decode silently as wrong letters.
   - Document "USA only, other regions and ROM hacks unverified". Consider a heuristic warning.
   - This costs little and protects players now.
2. **European DS (proposed M32).** Lowest technical risk. It also builds the region-variant process (ROM diff, evidence carried over by hash, version flag policy) that the next steps reuse.
3. **Japanese DS (proposed M33).** Same container. It adds the kana-name and language-switch questions, and it is the base for a Japanese pair.
4. **Japanese Super Famicom.** Do it after JP DS so JP SFC ↔ JP DS is a same-language path. It needs a new kana tile codec and a SNES version flag.
5. **Steam, as a separate track,** if the owner wants the largest audience. It needs owner decisions on key handling and on a `meta.bin` write outside the slot (like the opt-in New Game+ title write). It also needs a non-emulator harness on a macOS host (CrossOver/Wine or a separate machine).
6. **Wii VC `data.bin` read-only adapter**, opportunistically, once a native sample exists.
7. Mobile only after Steam; PlayStation deferred.

The order of steps 2–4 depends on which cart the owner can dump. Whichever ROM arrives first should go first. The two DS steps share most of their method.

### M32 (proposed): European DS ↔ USA SNES

- **Obtain:**
  - An EU DS ROM dumped by the owner into `local-data/roms/`. Record its hash and header game code in `data/declared_versions.json`. "YQUP" is expected but not confirmed.
  - An EU cart save, or emulator saves from that ROM.
- **Confirm by static analysis:**
  - Diff the EU ARM9 and overlays against USA YQUE.
  - If the code is identical apart from header and text, USA evidence records carry over by routine hash. Record that.
  - Otherwise re-trace the parts that changed: the serializer and loader, slot and settings checksums, the settings record (`0x7828`, version `0x000B`, New Game+ byte `0x7859`), item and tech tables, name entry and default names, and the language/default-name reset at slot `0xD5A..0xD5B`.
  - Find where the language comes from: settings record, slot, or DS firmware.
  - Find how French-mode name entry stores accented letters. This gap may already affect USA DS players using French.
- **Policy:**
  - If the layout is identical, declare EU support with no flag.
  - If it differs, add an explicit DS version option and never treat EU as USA silently.
- **Corpus:** native EU DS saves at the `data/sample_corpus.json` points. At minimum: early, mid, late and New Game+, plus one French-mode save and ideally one with accented names. Pair them with the existing USA SNES native saves.
- **T1:** paired differential in both directions, with residual differences classified.
- **T2:** load smoke with the EU ROM in the pinned melonDS core, both directions, across the corpus. Also cross-load a native USA `.sav` on the EU ROM and the reverse, as a cheap structural check.
- **T3:** play name-heavy dialogue, DS-only content and the sidecar, and New Game+.
- **Done when:** the README, mapping matrix and browser-page wording state EU support backed by the records above.

### M33 (proposed): Japanese DS ↔ USA SNES

- **Obtain:** an NTR-YQUJ ROM dumped by the owner, hashed.
- **Confirm by static analysis:**
  - Match the JP serializer, loader, checksums and settings record against the USA addresses in `data/*_evidence.json`.
  - Diff `/eve_save/Evt*.bin` and the event-variable consumers. Diff the item and equipment ID tables and the legacy-ID converter.
  - Find where the language switch is stored. A wrong language/name-mask combination could reset converted names to localized defaults.
  - Map the name-entry character set and maximum length (5 double-byte characters in 10 bytes).
  - Check whether full-width roman names render in Japanese mode. They probably render in English mode, since the build ships English text.
- **Policy:**
  - Region detection: an explicit flag, because the bytes probably cannot tell JP from USA.
  - Kana names going to a USA SNES target: keep today's preserve-target fallback with a recorded loss and sidecar capture (`planners/ds_to_snes.py`), or add a romanization policy.
  - Re-label the `gbatemp_jp` fixture. Its manifest claims "JP and US DS saves share the same file structure". Its full-width English default names (Ｃｒｏｎｏ … Ｅｐｏｃｈ) do not prove it is USA, because the JP build can be played in English, but they do not prove it is JP either. Treat its region as unknown.
- **Corpus:** native JP DS saves at the sample points, including at least one kana-named save, a renamed Epoch, and one save in each language.
- **T1/T2/T3:** as in M32. Add T3 checks of an Epoch-name consumer and of dialogue in both languages.

## 4. Already supported without new work

Expected but not confirmed with a sample:

- FXPak Pro/SD2SNES, Super EverDrive, MiSTer and cart dumpers (Retrode, Sanni/OSCR, Epilogue SN Operator) running or reading the **USA** SNES ROM or cart write raw SRAM sized from the ROM header.
- The local USA ROM header declares 8 KB SRAM. That is exactly the `0x2000` file `adapters/snes.py` requires.
- Older EverDrives write SRAM only on reset to the menu.
- Padded files (for example 32 KB) are rejected by the strict size check.

DS saves from melonDS, DraStic, DeSmuME `.dsv`, R4-style flash carts and 3DS/DSi homebrew dumps of a **USA** cart are read today; the corpus already includes a padded R4 dump.

A bare Wii VC NA/EU `savedata.bin` extracted with Dolphin or homebrew should load as a plain SNES file if it is exactly `0x2000` bytes. That is unconfirmed: no Chrono Trigger sample has been checked, and the VC ROM has not been compared with the cart ROM.

What would confirm all this: one `.srm` from a flash cart and one from a cart dumper reading a real USA cartridge.

## 5. Not viable or deferred

- **i-mode:** a rebuilt port, its save format is unknown, players cannot reach the files, and the service is gone.
- **PlayStation (deferred):** new memory-card container, undocumented payload and checksum, a new text path, the Extras system file, and MIPS tracing. No disc images or saves exist locally. JP and NA block counts differ, so the two may need separate payload work. Smallest audience. The RetroArch-based harness could host a PS1 core, which lowers harness cost slightly.
- **Mobile (deferred until after Steam):** players need root, an emulator or iOS backup tools to reach saves, and cloud sync can undo imports. The key would come from the app binary. Payload equality with Steam is unverified, and platform file names already differ.
- **Writing Wii `data.bin` (out of scope):** re-signing needs keys private to the console, which conflicts with the project's no-secrets rule. If VC support is built, it should be read-only plus raw output for SaveGame Manager GX or Dolphin restore.
- **Wii U, New 3DS, SNES Classic, NSO:** no release found, so there is nothing to support. The EU New 3DS/Wii U lists and the full NSO list were only partly read. SNES Classic would only be a hakchi ROM injection.
- **Fan translations and ROM hacks:** not a goal. They may change item, tech, text or event tables while keeping the USA container, so they belong in the non-support warning.
- **Prototype, *Jet Bike Special* and JP Wii VC:** out of scope, or dependent on JP SFC support.

## 6. Open unknowns and what would settle them

| Unknown | Settled by |
|---|---|
| Whether EU and JP DS layouts, checksums, settings record and item/event semantics match USA | ROM diff and trace of the owner's dumps; native corpus; cross-load tests |
| EU game code; "British English" claim | EU ROM header and text |
| Where the DS language setting lives (JP switch; EU/USA follow firmware?) | Trace, or native saves before and after a language change |
| How French accents and JP kana are stored in DS names | Name-entry saves on each ROM |
| True region of the `gbatemp_jp` fixture | Comparing it with JP ROM behaviour or with JP saves of known origin |
| JP SFC checksum, slot size, name area and glyph table, `0x1FE2` gate, event-buffer usage | Trace of the JP SFC ROM; native JP saves (name entry, New Game+, campaign) |
| Whether Ayla's JP nickname for Crono is stored or derived | Trace or a native save |
| Whether the claimed J/U equip difference matters outside the TAS glitch setup | Trace of the equip tables. Currently looks like a glitch artifact. |
| Steam inner checksum, `meta.bin` tail, `common.bin`, slot listing rules, full payload map | Static trace of a pinned `Chrono Trigger.exe`; controlled native saves; slot-move experiments |
| Mobile cipher, key and payload versus Steam; iOS backup coverage | APK `libchrono.so` analysis; native Android and iOS saves |
| Wii VC ROM identity, `savedata.bin` size, copy protection, title IDs | Owner's NAND dump (record hashes only); one native `data.bin` |
| PS1 payload, checksum, Extras file, JP vs NA differences | Disc images, executable trace, native card corpus |
| Whether the Ultimate Hits JP DS reissue exists; JP PS1 release date (sources disagree) | Publisher or catalogue sources |

**What the owner would need to provide.** All dumps must come from the owner's own copies. The project must not download ROMs or saves.

- **EU DS:** an EU cart, plus a DSi or 3DS with homebrew (or a cart reader) to dump the ROM and save. Time to play native saves at the sample points, including a French-mode run.
- **JP DS:** the same for an NTR-YQUJ cart, a kana-named playthrough, and some Japanese reading ability.
- **JP SFC:** a Super Famicom cart and a dumper, plus a JP-campaign corpus played in the pinned Snes9x core.
- **Confirming the "already supported" routes:** one flash-cart `.srm` and one cart-dumper `.srm` of a USA cart.
- **Steam:** an owned Steam copy pinned by build, a Windows/CrossOver/Proton host for T2/T3, and decisions on key handling and on the `meta.bin` write outside the slot.
- **Wii VC (optional):** a Wii with homebrew and a native Chrono Trigger `data.bin` from it.

## 7. Sources

**Repository**
- `plans/project-completion.md` ("Later: more versions")
- `plans/process.md` (T0–T3)
- `docs/reference/file-format-snes.md`, `docs/reference/file-format-ds.md`
- `data/declared_versions.json`, `data/sample_corpus.json`, `data/story_stage2_admission_evidence.json`
- `src/saveconv/games/chrono_trigger/adapters/snes.py` (strict `0x2000` size check, placeholder-name warning)
- `src/saveconv/games/chrono_trigger/adapters/ds.py`, `planners/ds_to_snes.py`, `planners/names.py`
- `src/saveconv/data/ds_template_catalog.json`
- `local-data/agent-ingest/claude-findings/saves/fixtures.ds.manifest.json` (`gbatemp_jp` claim)
- `docs/research/steam-save-decryption/`, `docs/research/ds-steam-gate-alignment.md`
- `local-data/rom-analysis/steam/scripts/decrypt_steam_save.py`

**Japanese SFC**
- Data Crystal, RAM map: https://datacrystal.tcrf.net/wiki/Chrono_Trigger_(SNES)/RAM_map
- Data Crystal, SNES page: https://datacrystal.tcrf.net/wiki/Chrono_Trigger_(SNES)
- Data Crystal, known dumps: https://datacrystal.tcrf.net/wiki/Chrono_Trigger
- Data Crystal, text table: https://datacrystal.tcrf.net/wiki/Chrono_Trigger_(SNES)/TBL
- TASVideos 2113S: https://tasvideos.org/2113S
- TASVideos forum (returned 503): https://tasvideos.org/Forum/Topics/7364
- Bisqwit, Chronotools: https://bisqwit.iki.fi/source/chronotools.html
- USC Scalar, SNES release history: https://scalar.usc.edu/works/chronicles/history-and-features-of-the-chrono-trigger-snes-release.44
- USC Scalar, Ayla: https://scalar.usc.edu/works/chronicles/media/depiction-of-ayla
- USC Scalar, Jet Bike Special: https://scalar.usc.edu/works/chronicles/media/chrono-trigger-jet-bike-special
- TCRF prototype page (unreadable; served injected content): https://tcrf.net/Proto:Chrono_Trigger
- 4Gamer, JP Wii VC: https://www.4gamer.net/games/000/G000000/20110425005/

**DS (JP and EU)**
- Nintendo Japan product page: https://www.nintendo.co.jp/ds/software/yquj/index.html
- Inside Games: https://www.inside-games.jp/article/2008/07/07/30097.html
- Gigazine: https://www.gigazine.net/news/20080707_chrono_trigger/
- Siliconera: https://www.siliconera.com/?p=15966
- turtle-insect DS save editor: https://github.com/turtle-insect/ChronoTrigger
- TCRF DS page (unreadable; snippets only): https://tcrf.net/Chrono_Trigger_(DS)
- Nintendo World Report, EU date: https://www.nintendoworldreport.com/news/17371/chrono-trigger-european-launch-date-set-for-february-6
- Pure Nintendo: https://purenintendo.com/chrono-trigger-available-across-europe-in-february/
- Planet Emulation, No-Intro EU listing: https://www.planetemu.net/en/rom/nintendo-nintendo-ds-decrypted/chrono-trigger-europe-en-fr
- GameFAQs thread (403; snippet only): https://gamefaqs.gamespot.com/boards/950181-chrono-trigger/47779118
- GBAtemp EU release thread (snippet only): https://gbatemp.net/threads/ds-3351-chrono-trigger-europe.133351/
- Chrono Compendium, translations (snippet only): https://www.chronocompendium.com/Term/Chrono_Trigger_Translations.html
- The JP DS language switch rests on the skeptic's reading of a guidetojapanese.org blog post and a TCRF snippet. No URL was recorded, and the TCRF page could not be read directly.

**PlayStation**
- psx-spx, memory cards: https://psx-spx.consoledev.net/controllersandmemorycards/
- MemcardRex: https://github.com/ShendoXT/memcardrex
- psxmem crate: https://docs.rs/psxmem
- PSX Data Center, NA: https://psxdatacenter.com/games/U/F/SLUS-01360.html
- PSX Data Center, JP: https://psxdatacenter.com/games/J/C/SLPS-02430.html
- PSX Data Center, JP reissue: https://psxdatacenter.com/games/J/C/SCPS-45446.html
- PSX Data Center, PSone Books: https://psxdatacenter.com/games/J/C/SLPS-91446.html
- Almar's Guides, Crono codes: https://almarsguides.com/retro/walkthroughs/ps1/games/finalfantasychronicles/gameshark/chronotrigger/cronocodes/
- Almar's Guides, misc codes: https://almarsguides.com/retro/walkthroughs/PS1/Games/FinalFantasyChronicles/ActionReplay/ChronoTrigger/MiscCodes/
- RPG Site, version comparison: https://www.rpgsite.net/feature/18126-which-is-the-best-version-of-chrono-trigger-in-2025-pc-mobile-snes-ds-and-ps1-compared
- GameFAQs PS1 saves (403; snippet only): https://gamefaqs.gamespot.com/ps/562913-chrono-trigger/saves
- Siliconera, US PSN: https://www.siliconera.com/chrono-trigger-to-travel-to-u-s-playstation-network-next-work/
- USC Scalar, PS1 Extras: https://scalar.usc.edu/works/chronicles/media/chrono-trigger-playstation-extras-mode
- save-editor.com PS1 tools: https://www.save-editor.com/tools/wse_ps1_tools.html

**Steam and mobile**
- PCGamingWiki: https://www.pcgamingwiki.com/wiki/Chrono_Trigger
- Steam save archive guide: https://steamcommunity.com/sharedfiles/filedetails/?id=2482326379
- Steam discussion, save files: https://steamcommunity.com/app/613830/discussions/0/1693795812313915015/
- Steam discussion, cloud overwrites: https://steamcommunity.com/app/613830/discussions/0/1697169163411136432
- Romhacking.net reverse-engineering thread: https://www.romhacking.net/forum/index.php?topic=29583.0
- ChronoMod: https://github.com/jimzrt/ChronoMod
- CTExt: https://github.com/TheRealBiggs/ctext
- ct_nx Switch port: https://github.com/NaGaa95/ct_nx
- Remurin mods: http://remurin.com/ChronoMods/
- CT_Explore changelog: https://rivernyxx.com/projects/files/changelogs/36/CT_Explore%20v1.4.txt
- Chrono Compendium, event command differences: https://www.chronocompendium.com/Term/Event_Command_Differences.html
- iOSGods save claim: https://iosgods.com/topic/39291-chrono-trigger-hack-all-items/
- Nova Crystallis, 2018 update: https://novacrystallis.com/2018/08/chrono-triggers-final-major-update-includes-extras-section-button-mapping/
- Gematsu, 2022 update: https://gematsu.com/2022/03/chrono-trigger-for-pc-and-smartphone-update-to-add-full-screen-support-auto-battle-speed-boost-more-on-march-11
- Gematsu, Steam launch: https://gematsu.com/2018/02/chrono-trigger-now-available-pc-via-steam
- GameFAQs Android save location: https://gamefaqs.gamespot.com/android/643525-chrono-trigger/answers/341491-save-file-location
- GameFAQs Android overwrite issue: https://gamefaqs.gamespot.com/android/643525-chrono-trigger/answers/499815-save-game-files-for-chrono-trigger-on-android-are-not-overwriting-some-help
- App Store listing: https://apps.apple.com/us/app/chrono-trigger-upgrade-ver/id479431697
- Apple TV Gaming Blog: https://theappletvgamingblog.com/2018/02/28/classic-jrpg-chrono-trigger-hits-apple-tv/2/
- Android Police: https://www.androidpolice.com/2018/02/28/chrono-trigger-updated-new-features-bring-date-new-pc-release/
- RPGamer, 2022 update: https://rpgamer.com/2022/03/chrono-trigger-pc-mobile-update-released/
- Square Enix support FAQ: https://support.na.square-enix.com/faqarticle.php?kid=78059&id=391
- iMazing guide: https://imazing.com/guides/how-to-export-backup-and-transfer-ios-apps-data-and-settings
- PC Gamer: https://www.pcgamer.com/modders-take-on-the-quest-to-save-chrono-trigger-on-pc/
- Arena of the Ages absent on mobile: PocketGamer and USC Scalar, cited by the skeptic without URLs

**Virtual Console and hardware**
- Wikipedia, Chrono Trigger: https://en.wikipedia.org/wiki/Chrono_Trigger
- GameSpot: https://gamespot.com/articles/wii-chrono-trigger-firing-off-next-week/1100-6313536/
- Shacknews: https://www.shacknews.com/article/68430/chrono-trigger-coming-to-virtual
- Engadget: https://www.engadget.com/2011-03-25-chrono-trigger-mega-man-x-coming-to-virtual-console-in-japan.html
- Nintendo Life: https://www.nintendolife.com/news/2011/05/chrono_trigger_hits_european_virtual_console_on_friday
- RPG Site, Wii VC RPGs: https://www.rpgsite.net/feature/6952-last-chance-to-buy-a-look-at-rpgs-on-nintendo-wii-virtual-console
- Wikipedia, Wii U VC (NA): https://en.wikipedia.org/wiki/List_of_Virtual_Console_games_for_Wii_U_(North_America)
- Wikipedia, Wii U VC (JP): https://en.wikipedia.org/wiki/List_of_Virtual_Console_games_for_Wii_U_(Japan)
- Wikipedia, 3DS VC (NA): https://en.wikipedia.org/wiki/List_of_Virtual_Console_games_for_Nintendo_3DS_(North_America)
- Wikipedia, 3DS VC (JP): https://en.wikipedia.org/wiki/List_of_Virtual_Console_games_for_Nintendo_3DS_(Japan)
- Wikipedia, SNES Classic: https://en.wikipedia.org/wiki/Super_NES_Classic_Edition
- Wikipedia, NSO games: https://en.wikipedia.org/wiki/List_of_Nintendo_Switch_Online_games
- vcromclaim: https://github.com/Plombo/vcromclaim
- vcromclaim fork, `wiimetadata.py`: https://github.com/JanErikGunnar/vcromclaim/blob/master/wiimetadata.py
- save-file-converter: https://github.com/euan-forrester/save-file-converter
- WiiBrew, savegame files: https://wiibrew.org/wiki/Savegame_Files
- SNESdev wiki, save formats: https://snes.nesdev.org/wiki/Save_file_formats
- ClassicEditionTools: https://github.com/JanErikGunnar/ClassicEditionTools
- Nintendo Support, copying saves to SD: https://en-americas-support.nintendo.com/app/answers/detail/a_id/2720/~/how-to-copy-save-data-to-an-sd-card
- Wii Hacks Guide, save transfer: https://wii.hacks.guide/transfer-saves
- Nintendo Support, Wii Shop closure: https://en-americas-support.nintendo.com/app/answers/detail/a_id/27560
- Stone Age Gamer, FXPak Pro: https://stoneagegamer.com/fxpak-sd2snes-pro-base-all-region.html

**i-mode**
- 4Gamer, Game Watch and Wikipedia, as cited by the skeptic. Only the Wikipedia URL above was recorded.