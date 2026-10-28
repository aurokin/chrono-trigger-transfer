# Project status

Updated October 28, 2026. [Documentation index](../INDEX.md) · [Next priorities](roadmap.md) ·
[Milestones](../../plans/project-completion.md)

**Campaign transport is the default and passes the paired differential and load smoke
through `D6`; all milestones M1–M36 are complete.**
The implementation patches a selected template slot in either direction. By default the
campaign profiles carry the source's story, location and party with the player state; the
`*.default` profiles keep the template's.

USA SNES / Japanese Super Famicom, USA/European DS (English/French, revision 0) and Japanese DS
(Japanese/English, revision 0) are validated.
[M32 evidence](../implementation/european-ds-validation.md) records ROM equivalence,
native EU saves and cross-loads, bidirectional differential/load checks and gameplay.
The DS name codec now reads all 16 bytes and native French accents; unrepresentable
reverse names keep the destination spelling and return exactly through the sidecar.
[M33 evidence](../implementation/japanese-ds-validation.md) adds relocated JP
ROM spans, native bilingual corpus, load/play and exact kana/kanji name returns.
[M36](../implementation/japanese-sfc-validation.md) adds Japanese SFC with explicit
version choice, kana names, native corpus/ancestry, cross-loads and bidirectional
DS continuation. Other revisions remain unverified.

## Implemented capabilities

These are code ownership boundaries, not claims that every possible value or
gameplay interaction has been tested. See the [mapping matrix](mapping-matrix.md)
for offsets and guards, and the [operator guide](../implementation/operator-guide.md)
for exact profile selection.

The table describes the `*.default` profiles, which keep the template's story; the
campaign profiles (the defaults) also carry story, location, keys, party availability
and fair resources from the source.

| State | `ds.default` (SNES → DS) | `snes.default` (DS → SNES) |
|---|---|---|
| Character/Epoch names, money, save count | Transfer with explicit representability/range handling | Same principle; smaller native limits apply |
| Level, EXP/countdowns, HP/MP, growth inputs, stats and shared gear | Confirmed subset transfers | Transfers when representable |
| Learned techniques, TP and magic access | Transfer together with valid state and representable loadouts | Same coupling |
| Ordinary inventory | Merge; destination-only items can remain | Replace shared ordinary counts; preserve target keys/opaque IDs |
| Active party | Reorder the same unique active members only | Same guard |
| Time | Transfer whole seconds; sub-second precision lost | Transfer within SNES range |
| Story, location, keys and party availability | Preserve template (campaign: from the source) | Preserve template (campaign: from the source) |
| Silver Points / Cat Food | Readable; preserve template | Same default policy |

Both `source_inventory` profiles replace shared ordinary bag counts exactly,
including removing consumed items, and reject uncertain raw inventory. They do
not transport key/event history. Experimental profiles add only fingerprint-bound
Cathedral/rescue checkpoints, same-stage cat/candy choices, early-fair Silver
Points, or recorded fair-household families (converted households accepted in play
for those families). None admits arbitrary saves at the same chapter or map.

The campaign profiles do: they carry the whole story state of any world or save-point
save, including the Epoch ([record](../implementation/epoch-state-validation.md)), and
pass the T1 [differential](../implementation/campaign-differential-validation.md) on all
34 paired native world saves and all 15 field pairs (51 pairs including two mixed).
All twelve M15 native first-cycle targets through `D6` pass: 473 T1 checks, three
existing skips. D6 adds ROM evidence that `0x2129` bit 7 is field-load route residue;
bit 0 remains the source New Game+ bit. The converter is unchanged
([findings](../implementation/campaign-differential-validation.md#d6-and-m15-completion-october-23)).
Converted outputs pass automated load, save and
reload in both directions at 17 paired points and 15 late public points through `D5`.
M18 adds all twelve native late pairs through `D6`, with 26/26 smoke checks passing
([results](../../data/campaign_smoke_results.json)).
DS-only state follows a stated rule per byte: derived, template-owned, or carried in the
sidecar and restored on return ([record](../implementation/ds-history-validation.md)).

Lossy real writes emit a restoration sidecar next to the output. A return
conversion restores a captured value only when the returning slot still holds
the exported value and its play time, save count and EXP have not gone backwards;
otherwise the played value wins and the report says why.

## Campaign play after conversion

The reliability phase plays the campaign profiles' output on the target platform
([questions](../../plans/playthroughs.md), [results](../../data/playthrough_results.json)).
As of October 23:

| Question | Result |
|---|---|
| M11 Epoch | Passed both ways: the Epoch warps without wings, flies and lands with wings, saves, reloads and converts back; the story-gated cockpit line at `D2` matches a native DS control |
| M12 #3 | Passed: SNES `21` → DS through the trial to the prison; the DS save converts back and matches the native SNES prison save except route event `0x004` |
| M12 (all 16), M13, M14 | Passed: story continuation, ending/New Game+ and DS-only content after a round trip; see the milestone evidence |
| M15 | All twelve native first-cycle DS targets `6F`–`D6` paired; T1 passes; later sessions (`s11`–`s69`) use JIT off. D6 followed the Black Omen final Queen and full Lavos outer shell |
| M18 | All twelve late pairs smoke both ways; ten converted saves play to the next story point, save, reload and convert back; Blackbird gear recovery is exact on both platforms ([record](../implementation/m18-late-play-validation.md)) |

## Completed gameplay blocks

“Complete” below means the stated scenario passed on the inspected US games.
Each evidence report retains source ancestry, versions, native controls, normal
saves, fresh-process reloads and qualifications. It does not mean the whole
feature family or campaign is complete.

| Block | Observed result | Detailed evidence |
|---|---|---|
| Cathedral and pickups | Guarded recruitment/organ transport; original-template return; corrected collection flags and repeat-denial checks | [Cathedral](../implementation/cathedral-checkpoint-validation.md) |
| Repeated ordinary inventory | Earn, purchase, consume to zero, return and reload without resurrecting a consumed item | [Inventory cycle](../implementation/repeatable-transport-validation.md) |
| Rescue and farewell | Both directions pass immediate reload, castle/Marle/battle continuation and Cathedral revisit | [Rescue](../implementation/rescue-progression-evidence.md) |
| Return through time, trial and parcel | Contrasting native histories, both direct conversions, actual returns in both orders; all seven votes, parcel and repeat denial | [Cat/candy](../implementation/cat-candy-transport-validation.md) |
| Silver Points | Native cap 200, extra capped award and spending; both direct conversions and actual returns in both platform orders | [Currency](../implementation/silver-points-transport-validation.md) |
| Converted fair household | Food cap and won cat in both directions; house displays, fair-entry updates, repeat prize, actual returns, 17 save/reload pairs | [Household](../implementation/household-transport-validation.md) |
| Native Cat Food cap | Both platforms reach 200 and retain a further capped prize through separate saves/reloads | [Fair/household](../implementation/fair-history-validation.md) |
| Native Tata boundary | Independent SNES and DS scene chains reach `5D` without Gauntlet or chest flags; normal world saves and fresh reloads retain the declared region contracts. These saves are corpus inputs; the narrow Tata return built on them is retired. | [Native Tata](../implementation/native-tata-validation.md) |
| Native Denadoro, Hero Medal and Bent Hilt | Paired native world saves with fresh reloads at `60` (summit), `66` (Medal) and `69` (Hilt) on both platforms; completed-room and no-repeat consumers. The summit and Medal return contracts built on them were retired on October 17, 2026, superseded by the campaign planner (M4) | [Summit](../implementation/native-denadoro-summit-snes-validation.md), [Medal](../implementation/native-hero-medal-validation.md), [Hilt](../implementation/native-bent-hilt-snes-validation.md) |
| Native SNES Melchior examination | Observed `69 → 6C`, ordinary world Save34, checksum and owned-change validation, then a fresh-process reload with ten persisted regions exact; runtime locals compared separately. This is one native SNES route. | [Melchior examination](../implementation/native-melchior-examination-snes-validation.md) |
| Early-party techniques and swords | Cyclone/Aura/Aura Whirl learning/use, native weapon controls, four actual returns, 34 save/reload pairs | [Early party](../implementation/early-party-runtime-validation.md) |
| Sidecar name restoration | DS full-width names survive DS → SNES → DS with a bound sidecar, two DS saves/fresh reloads, stale/wrong-slot sidecars ignored | [Sidecar round trip](../implementation/sidecar-roundtrip-validation.md) |
| Permanent strength and growth | One Crono item, boosted/unboosted native controls, weapon recomputation, levels 3/4, both direct routes and both actual returns, 32 save/reload pairs | [Strength boost](../implementation/character-boost-validation.md) |
| Lucca growth and armor exchange | Purchased spare, Crono/Lucca armor exchange and swap back, Lucca level 3 → 4; native controls, both direct routes and both actual returns, 18 save/reload pairs | [Lucca and armor](../implementation/lucca-growth-armor-validation.md) |
| Knocked-out member and level 7 | Marle KO'd at battle end forfeits EXP/TP and saves at 1 HP; Crono, Lucca and Marle reach level 7; inn revival; native controls, both direct routes and both actual returns, 20 save/reload pairs | [KO and growth](../implementation/ko-growth-validation.md) |
| 2300 A.D. arrival | First converted play past the prison escape: both directions onto the other platform's native 2300 A.D. save, one Lab 16 battle, a Trann Dome purchase and rest, and both actual returns; under the player-state profiles used then, returns revert continuation events to the template | [Future arrival](../implementation/future-arrival-validation.md) |
| Power Tab under a Power Glove | An unused forest Power Tab carried through conversion and consumed on Crono wearing the glove; accessory recomputation and level 6 → 7; native controls, both direct routes and both actual returns, 22 save/reload pairs | [Stat item](../implementation/stat-item-validation.md) |
| Six-switch chain at 2300 A.D. | Six consecutive conversions of game-written saves, alternating platforms, with battles, growth, purchases and item use on every leg; no player-state drift across any conversion; whole-second time exact | [Switch chain](../implementation/switch-chain-validation.md) |
| DS-first six-switch chain | Six switches starting on DS with play on every leg; the default sidecar restores full-width names on every SNES → DS hop; no player-state drift; DS-only slot bytes revert to the template | [DS switch chain](../implementation/ds-switch-chain-validation.md) |
| Slash use after conversion | Crono's learned Slash used in battle for 2 MP with 55 (SNES) / 53 (DS) damage on native controls, both direct routes and both actual returns; spent MP survives unhealed reloads | [Tech use](../implementation/tech-use-validation.md) |
| Silver Earring (HP accessory) | Naturally acquired at Denadoro on both platforms; equip, healing, removal clamping, growth while equipped on native controls; both direct routes and both actual returns keep effective max = base + base/4 | [HP accessory](../implementation/hp-accessory-validation.md) |
| Marle Silver Earring, second wearer | Equip/healing/removal/re-equip on both native controls, both direct routes and both actual game-written returns; native Save32 receiving reloads at SNES604 and DS2030 retain healed equipped state | [Marle Silver Earring](../implementation/native-marle-silver-observation.md) |
| Power Glove accessory exchange | Chest-acquired Power Glove moved Crono → Marle → Crono with recomputed power, speed, hit and attack; native controls, both direct routes and both actual returns, 16 save/reload pairs | [Accessory](../implementation/accessory-effect-validation.md) |
| Marle growth and first technique | Marle level 5 → 6 with Aura and Aura Whirl; native controls, both direct routes and both actual returns, 21 save/reload pairs | [Marle growth](../implementation/marle-growth-validation.md) |

The early-party direct SNES Cyclone announcement and the native DS theft menu,
both missing from their original runs, were later captured by frame-exact
re-execution of the recorded inputs. The boost record covers low-stat Crono only; its unboosted controls
intentionally retain the item. Native food-cap results do not authorize Cat Food
writes. Native pairing shows population growth on both platforms (SNES
count 0 → 1, DS count 1 → 2), with 20 gate-enabled updates matching the
[formula](../implementation/household-native-pairing-validation.md). Without a sidecar,
native full-width DS names return as ASCII after DS → SNES → DS; with the bound
restoration sidecar they return byte-exactly, as a played loop confirmed.

## Retired story profiles (history)

These blocks were played under the per-step story-history and story-crossing profiles,
retired on October 17, 2026. Every input they were validated on converts under the
campaign profiles (`test_campaign_legacy_cases.py`); the records stand as history.

| Block | Observed result | Detailed evidence |
|---|---|---|
| Tata actual returns | Both platform orders carry normally played `5D` state back onto their original `5A` templates; first load, immediate save/fresh reload, Tata non-repeat, free owner clue and western `087` request/ordinary exit pass. Original `086`, audio and later progression were not played. | [Tata transport](../implementation/story-tata-transport-validation.md) |
| Nine-hop story chain | One SNES-first family alternates through Bike Key, Robo, Factory/End of Time, Spekkio, Medina, Heckran, Zenan and Zombor; each continuing input is an immutable normal game-written save, with receiving checks and exact per-case reload comparisons | [Story chain](../implementation/story-chain-validation.md) |
| Story crossing stage 2b | Robo's join carried across platforms in both directions: Robo in the party with the source's level, HP, equipment and stats, Rocket Punch in battle, Cure Beam in the field, DS Dojo entries, no repair scene; swaps and play on through the Factory and the End of Time exchange stay native; 13 controls reject | [Story crossing 2b](../implementation/story-crossing-2b-validation.md) |
| Story crossing stage 3b | The Factory and R-Series stretch from Robo's join to the End of Time carried across platforms in both directions; Spekkio's grant continues from each output, opened Factory chests stay empty with no second item; completes story transport from the 2300 A.D. arrival to Zombor | [Story crossing 3b](../implementation/story-crossing-3b-validation.md) |
| Story crossing stage 2e | End of Time linked to Medina: a lineage converted at the End of Time save point continues on the other platform to Medina and Heckran and returns, in both directions; the DS template's End of Time leftovers load harmlessly and play continues; 11 controls reject | [Story crossing 2e](../implementation/story-crossing-2e-validation.md) |
| Story crossing stage 3a | Spekkio's magic grant carried across platforms at the End of Time save point in both directions: the receiving game lists and casts Lightning, Ice and Fire, Spekkio does not repeat the ceremony, the Medina pillar opens and the DS Dojo lists the new techs; first converted save-point saves; 17 controls reject | [Story crossing 3a](../implementation/story-crossing-3a-validation.md) |
| Story crossing stage 2d | Story progress from Medina (1000 A.D.) through Heckran's Cave to Zenan Bridge: cave entry, ambushes, Melchior's hut and the vortex carried across platforms in three legs; no cave scene, ambush or Heckran replays, magic castable on both sides; every reachable control rejects | [Story crossing 2d](../implementation/story-crossing-2d-validation.md) |
| Story crossing stage 2c | Story progress across the 1000 A.D. to 600 A.D. era change: Heckran to Zenan Bridge to Zombor played on one platform is live on the other (era label, minimap, no Jerky or Zombor replay, Gold Helm, captain lines); Legs A and C pass, a DS-played Zombor step is blocked; 13 controls reject | [Story crossing 2c](../implementation/story-crossing-2c-validation.md) |
| Story crossing stage 2a | First story progress carried across platforms: the Arris Dome/Bike Key stretch played on one platform is live on the other (Bike Key usable, Doan's post-key dialogue, no Guardian replay, chests empty, party on the expected tile) in both directions; 13 controls reject | [Story crossing](../implementation/story-crossing-validation.md) |
| Story history stage 1a | First story bytes carried across a switch: a chest opened and a Truce Inn NPC flag set on the other platform survive the return in both directions; returned chests read as open with no second pickup; ten negative controls reject | [Story history](../implementation/story-history-validation.md) |

## What remains

All [M1–M36 milestones](../../plans/project-completion.md) are checked; the
Steam milestones M37–M39 and M41 are closed. M40 remains open for online Cloud
reconciliation and native Windows or Steam Deck import. The 1.1.0 CLI candidate
is prepared for the owner's release decision. M12–M14 played
story continuation, the ending and New Game+, and DS-only content after a round
trip. M15 supplies twelve native first-cycle DS late-game pairs through `D6`;
M17's review findings are fixed; M18 smokes the late pairs and plays ten converted
late saves through continuation and return. Publishing a release is the user's call.
The evidence records retain scenario-specific limits and unverified behavior.
M18 routes #5, #6, #7 and #9 have matched-party replay checkpoints, but no complete
native replay with identical inputs. The two replay differences were traced to
native-control history, with byte controls reversing both effects
([record](../implementation/m18-divergence-validation.md)).

## Engineering baseline

The suite requires 100% statement and branch coverage and passes with and without the
private saves (which skip when absent). Ruff, basedpyright and Xenon pass. The GitHub
workflow is manual-only; its October 25 run at `f8c1db8` passed installed-wheel tests on
Linux, macOS and Windows (M29; Windows skips POSIX-only harness tests).
Hypothesis property tests damage saves, `.dsv` wrappers
and file sizes. Process-kill recovery is qualified on synthetic fixtures
([record](../../data/process_kill_recovery_qualification.json)).

Evidence has distinct roles: tests check code contracts, offline checks reproduce
frozen byte comparisons, static traces settle byte meanings, and played routes
establish observed behavior. The [evidence guide](../implementation/evidence-guide.md)
leads to the detailed records.

## Steam CLI in the 1.1.0 candidate

`ds-to-steam` and `steam-to-ds` require the user's own build **11890051**
`Chrono Trigger.exe`, SHA-256
`8fe9d75e4cdc279645c5bc932fc163fd67147255fc0c673ac45bbf0a6d2e00d7`.
The cipher tables are derived in memory; none ship. Unknown executables refuse.
Steam is CLI-only; SNES ↔ Steam uses two conversions through a real DS template.
The browser remains SNES/DS-only, and its deployed 1.0.0 version is unchanged by
this candidate. [Release notes](../release-notes-1.1.0.md) define the full scope.

Admission includes first-cycle `03–21` and sampled
`27/2D/2E/33/34/37/3C/4C/4D/4E/5D/6C`, worlds `5D–C2`, `C4–CE`, `D0–D6`,
the qualified Ocean Palace `C3` point, the idle Blackbird `CF` cell with live
confiscation, bounded New Game+ and saved Arena training. Both saves must satisfy
story, cycle, local-state and vehicle gates; source names, roster, items and stats
must be representable. Arena consumables are reported losses with bound return
restoration. A listed counter does not qualify every save or route.
[World](../implementation/steam-world-validation.md) and
[late](../implementation/steam-late2-validation.md) evidence supersede the older
gate matrix's closed world/CF ranges. Persistent experimental profile IDs remain
for sidecar/report compatibility.

Offline native acceptance on Linux/Proton includes explicit loading, continuation,
ordinary saves, fresh-process reloads and played returns. The
[independent review](../implementation/steam-review-validation.md) fixed output-root,
original-template, name and dry-run checks. The installed
[E2E run](../implementation/steam-e2e-validation.md) found Arena sidecar capture and
cross-pair discovery defects; the [follow-up](../implementation/steam-e2e-fix-validation.md)
fixes both and records fresh native Arena, unchanged-path SNES-hop and completed-source
New Game+ evidence. Earlier refusals remain in their historical records.

The CLI writes fresh outputs and preserves unselected files, meta/common, Resume,
default-slot selection and Cloud metadata. It does not install saves or control
Cloud. Steam remained offline in the native runs, with Cloud enabled; online
reconciliation, native Windows/Deck import, every story route and whole-payload
Steam RAM parity remain unverified. Follow the
[operator procedure](../implementation/operator-guide.md#steam-cli).
