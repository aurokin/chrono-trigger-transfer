# Project status

Updated October 13, 2026. [Documentation index](../INDEX.md) · [Next priorities](roadmap.md)

**Working partial transport; complete playthrough fidelity and independent release
acceptance remain unfinished.** The implementation patches a selected template
slot in either direction. Most progression still comes from the template.

## Implemented capabilities

These are code ownership boundaries, not claims that every possible value or
gameplay interaction has been tested. See the [mapping matrix](mapping-matrix.md)
for offsets and guards, and the [operator guide](../implementation/operator-guide.md)
for exact profile selection.

| State | Default SNES → DS | Default DS → SNES |
|---|---|---|
| Character/Epoch names, money, save count | Transfer with explicit representability/range handling | Same principle; smaller native limits apply |
| Level, EXP/countdowns, HP/MP, growth inputs, stats and shared gear | Confirmed subset transfers | Transfers when representable |
| Learned techniques, TP and magic access | Transfer together with valid state and representable loadouts | Same coupling |
| Ordinary inventory | Merge; destination-only items can remain | Replace shared ordinary counts; preserve target keys/opaque IDs |
| Active party | Reorder the same unique active members only | Same guard |
| Time | Transfer whole seconds; sub-second precision lost | Transfer within SNES range |
| Story, location, keys and party availability | Preserve template | Preserve template |
| Silver Points / Cat Food | Readable; preserve template | Same default policy |

Both `source_inventory` profiles replace shared ordinary bag counts exactly,
including removing consumed items, and reject uncertain raw inventory. They do
not transport key/event history. Experimental profiles add only fingerprint-bound
Cathedral/rescue checkpoints, same-stage cat/candy choices, early-fair Silver
Points, or recorded fair-household families (converted households accepted in play
for those families). Story-crossing profiles also admit the recorded Bike Key,
Robo, Factory/End of Time, magic-grant, Medina, Heckran and Zenan/Zombor boundaries
through counter `5A`. An exact sidecar-backed `5A → 5D` Tata world return is
also implemented with counter-only story scope and zero optional-history bytes;
[both actual return orders](../implementation/story-tata-transport-validation.md)
pass the three reachable receiving checks. The original `086` bridge predicate
remains pending.
None admits arbitrary saves at the same chapter or map.

Lossy real writes now emit a restoration sidecar next to the output. A return
conversion restores a captured value only when the returning slot still holds
the exported value and its play time, save count and EXP have not gone backwards;
otherwise the played value wins and the report says why.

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
| Tata actual returns | Both platform orders carry normally played `5D` state back onto their original `5A` templates; first load, immediate save/fresh reload, Tata non-repeat, free owner clue and western `087` request/ordinary exit pass. Original `086`, audio and later progression remain open. | [Tata transport](../implementation/story-tata-transport-validation.md) |
| Native Tata boundary | Independent SNES and DS scene chains reach `5D` without Gauntlet or chest flags; normal world saves and fresh reloads retain the declared region contracts. The narrow return is implemented; its converted evidence is separately bounded to three reachable consumers. | [Native Tata](../implementation/native-tata-validation.md) |
| Native SNES Melchior examination | Observed `69 → 6C`, ordinary world Save34, checksum and owned-change validation, then a fresh-process reload with ten persisted regions exact; runtime locals compared separately. This is one native SNES route. | [Melchior examination](../implementation/native-melchior-examination-snes-validation.md) |
| Early-party techniques and swords | Cyclone/Aura/Aura Whirl learning/use, native weapon controls, four actual returns, 34 save/reload pairs | [Early party](../implementation/early-party-runtime-validation.md) |
| Sidecar name restoration | DS full-width names survive DS → SNES → DS with a bound sidecar, two DS saves/fresh reloads, stale/wrong-slot sidecars ignored | [Sidecar round trip](../implementation/sidecar-roundtrip-validation.md) |
| Permanent strength and growth | One Crono item, boosted/unboosted native controls, weapon recomputation, levels 3/4, both direct routes and both actual returns, 32 save/reload pairs | [Strength boost](../implementation/character-boost-validation.md) |
| Lucca growth and armor exchange | Purchased spare, Crono/Lucca armor exchange and swap back, Lucca level 3 → 4; native controls, both direct routes and both actual returns, 18 save/reload pairs | [Lucca and armor](../implementation/lucca-growth-armor-validation.md) |
| Knocked-out member and level 7 | Marle KO'd at battle end forfeits EXP/TP and saves at 1 HP; Crono, Lucca and Marle reach level 7; inn revival; native controls, both direct routes and both actual returns, 20 save/reload pairs | [KO and growth](../implementation/ko-growth-validation.md) |
| 2300 A.D. arrival | First converted play past the prison escape: both directions onto the other platform's native 2300 A.D. save, one Lab 16 battle, a Trann Dome purchase and rest, and both actual returns; returns revert continuation events to the template | [Future arrival](../implementation/future-arrival-validation.md) |
| Power Tab under a Power Glove | An unused forest Power Tab carried through conversion and consumed on Crono wearing the glove; accessory recomputation and level 6 → 7; native controls, both direct routes and both actual returns, 22 save/reload pairs | [Stat item](../implementation/stat-item-validation.md) |
| Six-switch chain at 2300 A.D. | Six consecutive conversions of game-written saves, alternating platforms, with battles, growth, purchases and item use on every leg; no player-state drift across any conversion; whole-second time exact | [Switch chain](../implementation/switch-chain-validation.md) |
| DS-first six-switch chain | Six switches starting on DS with play on every leg; the default sidecar restores full-width names on every SNES → DS hop; no player-state drift; DS-only slot bytes revert to the template | [DS switch chain](../implementation/ds-switch-chain-validation.md) |
| Nine-hop story chain | One SNES-first family alternates through Bike Key, Robo, Factory/End of Time, Spekkio, Medina, Heckran, Zenan and Zombor; each continuing input is an immutable normal game-written save, with receiving checks and exact per-case reload comparisons | [Story chain](../implementation/story-chain-validation.md) |
| Story crossing stage 2b | Robo's join carried across platforms in both directions: Robo in the party with the source's level, HP, equipment and stats, Rocket Punch in battle, Cure Beam in the field, DS Dojo entries, no repair scene; swaps and play on through the Factory and the End of Time exchange stay native; 13 controls reject | [Story crossing 2b](../implementation/story-crossing-2b-validation.md) |
| Story crossing stage 3b | The Factory and R-Series stretch from Robo's join to the End of Time carried across platforms in both directions; Spekkio's grant continues from each output, opened Factory chests stay empty with no second item; completes story transport from the 2300 A.D. arrival to Zombor | [Story crossing 3b](../implementation/story-crossing-3b-validation.md) |
| Story crossing stage 2e | End of Time linked to Medina: a lineage converted at the End of Time save point continues on the other platform to Medina and Heckran and returns, in both directions; the DS template's End of Time leftovers load harmlessly and play continues; 11 controls reject | [Story crossing 2e](../implementation/story-crossing-2e-validation.md) |
| Story crossing stage 3a | Spekkio's magic grant carried across platforms at the End of Time save point in both directions: the receiving game lists and casts Lightning, Ice and Fire, Spekkio does not repeat the ceremony, the Medina pillar opens and the DS Dojo lists the new techs; first converted save-point saves; 17 controls reject | [Story crossing 3a](../implementation/story-crossing-3a-validation.md) |
| Story crossing stage 2d | Story progress from Medina (1000 A.D.) through Heckran's Cave to Zenan Bridge: cave entry, ambushes, Melchior's hut and the vortex carried across platforms in three legs; no cave scene, ambush or Heckran replays, magic castable on both sides; every reachable control rejects | [Story crossing 2d](../implementation/story-crossing-2d-validation.md) |
| Story crossing stage 2c | Story progress across the 1000 A.D. to 600 A.D. era change: Heckran to Zenan Bridge to Zombor played on one platform is live on the other (era label, minimap, no Jerky or Zombor replay, Gold Helm, captain lines); Legs A and C pass, a DS-played Zombor step is blocked; 13 controls reject | [Story crossing 2c](../implementation/story-crossing-2c-validation.md) |
| Story crossing stage 2a | First story progress carried across platforms: the Arris Dome/Bike Key stretch played on one platform is live on the other (Bike Key usable, Doan's post-key dialogue, no Guardian replay, chests empty, party on the expected tile) in both directions; 13 controls reject | [Story crossing](../implementation/story-crossing-validation.md) |
| Story history stage 1a | First story bytes carried across a switch: a chest opened and a Truce Inn NPC flag set on the other platform survive the return in both directions; returned chests read as open with no second pickup; ten negative controls reject | [Story history](../implementation/story-history-validation.md) |
| Slash use after conversion | Crono's learned Slash used in battle for 2 MP with 55 (SNES) / 53 (DS) damage on native controls, both direct routes and both actual returns; spent MP survives unhealed reloads | [Tech use](../implementation/tech-use-validation.md) |
| Silver Earring (HP accessory) | Naturally acquired at Denadoro on both platforms; equip, healing, removal clamping, growth while equipped on native controls; both direct routes and both actual returns keep effective max = base + base/4 | [HP accessory](../implementation/hp-accessory-validation.md) |
| Marle Silver Earring, second wearer | Equip/healing/removal/re-equip on both native controls, both direct routes and both actual game-written returns; native Save32 receiving reloads at SNES604 and DS2030 retain healed equipped state | [Marle Silver Earring](../implementation/native-marle-silver-observation.md) |
| Power Glove accessory exchange | Chest-acquired Power Glove moved Crono → Marle → Crono with recomputed power, speed, hit and attack; native controls, both direct routes and both actual returns, 16 save/reload pairs | [Accessory](../implementation/accessory-effect-validation.md) |
| Marle growth and first technique | Marle level 5 → 6 with Aura and Aura Whirl; native controls, both direct routes and both actual returns, 21 save/reload pairs | [Marle growth](../implementation/marle-growth-validation.md) |

The early-party direct SNES Cyclone announcement and the native DS theft menu,
both missing from their original runs, were later captured by frame-exact
re-execution of the recorded inputs. The boost record covers low-stat Crono only; its unboosted controls
intentionally retain the item. Native food-cap results do not authorize Cat Food
writes. Native pairing now shows population growth on both platforms (SNES
count 0 → 1, DS count 1 → 2), with 20 gate-enabled updates matching the
[formula](../implementation/household-native-pairing-validation.md); converted
households are accepted in play for the recorded families only. Both cat/candy actual return orders
are now played. Without a sidecar, native full-width DS names return as ASCII
after DS → SNES → DS; with the bound restoration sidecar they return byte-exactly,
as a played loop confirmed.

## What remains

- **Character behavior (CT-023):** all eleven broad families remain open despite
  completed scenarios. Accessories, other boosts/characters, later growth,
  participant changes, discounted MP and later technique interactions need proof.
  Native campaigns reached Denadoro, and the Silver Earring scenario is complete.
  Other wearers, the Gold Earring and near-cap bases remain open.
- **Retained fair history (CT-021):** population 16, further prize dependencies
  and indirect trial/ending dependencies remain unowned. Accepted household
  families and currency remain bounded by their recorded controls.
- **Campaign transport (CT-011/CT-012):** general key/event/location coupling,
  later recruitment and travel, optional histories and repeated switches through
  an ending remain unproven. First prison-parcel acceptance is not prison escape
  or future-era transport.
  Paired native summit `60` award/save/reload controls and the
  [DS completed-room revisit](../implementation/native-denadoro-summit-ds-consumer-validation.md)
  and [SNES revisit](../implementation/native-denadoro-summit-snes-consumer-validation.md)
  pass. The [separate summit return contract](../research/story-summit-return-contract.md)
  is implemented; converted summit saves and both actual return orders remain
  pending. The October 9 outage ended the unsaved converted ascents; immutable
  Tata source files remain intact and fresh recovery is in progress. The
  [qualified native SNES Hilt control](../implementation/native-bent-hilt-snes-validation.md)
  now passes its `69` award, Save32/fresh reload, Frog no-repeat, ordinary
  world return and Save33/exact fresh reload. Paired
  [native Hero Medal controls](../implementation/native-hero-medal-validation.md)
  pass `60 → 66`, normal saves/reloads and Tata no-repeat. Their
  [separate return contract](../research/story-hero-medal-return-contract.md) is
  implemented experimentally; the converted family remains open. The [native DS Hilt control](../implementation/native-bent-hilt-ds-validation.md)
  now reaches the ordinary `69` award and world Save32 with a source-specific
  fresh reload. The strict eight-byte RAM/file audit and original boot comparison
  remain negative; independent full mapped/all-seven-character reload checks pass.
  DS Frog/receiving consumers and both converted Hilt families remain open.
  The [native SNES Melchior examination](../implementation/native-melchior-examination-snes-validation.md)
  now passes its observed `69 → 6C` path, ordinary world Save34 and fresh-process
  reload of ten persisted regions. Matched DS examination, no-repeat consumers,
  repair/material accounting and converted examination routes remain open.
  The integrated
  [DS world reader](../implementation/ds-world-exit-reader-validation.md) and
  [native flag classification](../implementation/ds-world-mode-read-validation.md)
  add no further story ownership.
- **Independent limited release (CT-024):** advertised scenarios need independent
  reproduction, explicit version/core coverage and usable loss/recovery guidance.
  Packaging and output-safety work are implemented; these do not close the gate.

## Engineering baseline and confidence

The October 11 navigation update also refuses incomplete DS game-object pointers
and locations whose full map/arrival record crosses main RAM. Focused tests prove
refusal before dependent reads and pointer refresh at the exact RAM boundary.
The full suite passes 3,495 tests with zero skips and 100% statement/branch
coverage; lint, type, complexity checks and read-only review pass. A separate
[read-only native DS check](../../data/ds_runtime_pointer_live_validation.json)
also exercises the new capture and navigation readers at one paused world point:
both full twelve-region captures match the independently recorded endpoint,
with zero frame advance or gameplay inputs. Invalid-pointer refusal remains a
software-test result. Active campaign sessions retain their earlier source
revision. A fresh installed wheel also passes all 86 navigation tests outside
the macOS checkout, with the installed reader hash matched to source.

The [October 11 hosted CI run](../../data/installed_platform_ci_qualification.json)
passes 68 installed conversion/sidecar tests each on Windows Server 2025 x64
and macOS 26 arm64 under Python 3.13.15. Linux under Python 3.13.16 passes 3,287
tests with 208 optional private-save checks skipped and full statement/branch
coverage. The [subsequent installed-identity run](../../data/installed_package_identity_qualification.json)
also verifies each platform's isolated import origin and all 108 installed package
files against its own wheel. Each installation matches its built artifact;
cross-platform wheel archive equality is not claimed. These qualify software
on the recorded environments; hosted-runner gameplay and independent release
acceptance remain open.

The October 10 process-recovery follow-up adds a portable abrupt-exit regression
and [nine macOS SIGKILL checks](../../data/process_kill_recovery_qualification.json).
The full suite passes 3,484 tests with zero skips and 100% statement/branch
coverage; lint, type, complexity checks and read-only review pass. The installed
wheel passes 68 conversion/sidecar tests outside the checkout, including the new
regression. Windows was unrun at that point; the later hosted CI result above
supersedes that software limitation. Filesystem power-loss durability and
independent gameplay release acceptance remain unverified.

The isolated October 10 DS capture-reader update rejects object, event and local
spans crossing main RAM before dependent reads, while accepting an exact end at
the RAM boundary. Its full suite passes 3,483 tests with zero skips and 100%
statement/branch coverage; lint, type, complexity checks and read-only review pass.
The active gameplay sessions remain pinned to their earlier source revision;
the later read-only check above qualifies one valid native endpoint separately.

On October 10, after the native DS retained-floor reader and separate Hero Medal
return implementation, 3,478 tests passed with zero skips and 100%
statement/branch coverage. Lint, type and complexity checks passed; the final
implementation-commit review found no actionable issues. An isolated installation
of that committed wheel passed four synthetic CLI cases covering both return
directions, DS raw and DSV-prefix inputs, selected-slot preservation and reports
that explicitly keep gameplay acceptance pending. The forward DSV case preserves
the template footer; reverse conversion still reads the raw prefix without
validating the wrapper. These checks do not establish converted Medal gameplay
or independent release acceptance.
The frozen offline runner also passes 67 manifests and 1,030 cases, with no
unavailable payloads, after adding the two native SNES Hilt reload comparisons.

On October 9, after summit-contract and release-inventory integration, 3,357
tests passed with zero skips and 100% statement/branch coverage. Lint, type and
complexity checks passed; Diffwarden found no actionable integration findings.
The retained local release checks passed 66 manifests and 1,028 cases with no
unavailable payloads. This reproduces the recorded cases on this machine;
converted summit gameplay and independent release acceptance remain open.

On September 29, after the runtime harness was added, 1,501 tests passed with
100% statement/branch coverage; lint, type and complexity checks passed. CI also
builds the distribution and runs the installed CLI outside the checkout. This is
a dated baseline, not a permanently current test count or proof of gameplay
correctness. New gameplay evidence runs through the qualified
[runtime harness](../implementation/runtime-harness.md), which needs no computer use.

On October 7, the resumed chain and runtime fixes passed 2,815 tests with 100%
statement/branch coverage, lint, type and complexity checks. The offline release
runner passed all 63 frozen manifests (1,012 cases). These checks reproduce
declared software and byte contracts; the chain report separately records the
observed gameplay and its limits.

Evidence has distinct roles: tests check code contracts; static traces support
field meanings; offline checks reproduce frozen byte comparisons; played native
and converted routes establish the observed behavior. No one layer substitutes
for the others. The [evidence guide](../implementation/evidence-guide.md) leads
to the detailed records and superseded investigations.

The [task board](../../plans/task-board.yaml) is the task-status ledger. The
[roadmap](roadmap.md) explains priority and completion gates; research proposals
and historical work protocols do not create new conversion ownership.
