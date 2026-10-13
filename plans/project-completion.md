# Shared-campaign completion execution ledger

Updated October 13, 2026. [Status](../docs/overview/project-status.md) ·
[Task board](task-board.yaml) · [Campaign protocol](campaign-transport.md)

The completion target is ordinary SNES ↔ DS continuation from the opening
through the shared campaign's ordinary ending, with contrasting optional
histories and repeated switches in both starting orders. Each switch must carry
the played state; destination progression is not a substitute. NG+, alternate
endings and DS-exclusive gameplay require separate acceptance. Other shipping
platforms, other games, GUI and blank-save synthesis remain outside this target.

## Execution order

| Work | Current evidence | Remaining acceptance |
|---|---|---|
| Denadoro summit | Paired native `60` award/world saves, fresh loads and completed-room/sword/wind consumers qualified; separate guarded `5D/60/5D` return implemented | Both actual converted summit saves, return orders, immediate save/reload and receiving consumers; fresh converted ascents remain in progress |
| Hero Medal and Bent Hilt | Paired native `60 → 66` Medal producers, world saves/reloads and Tata non-repeat controls [curated](../docs/implementation/native-hero-medal-validation.md); separate `60/66/60` [contract implemented experimentally](../docs/research/story-hero-medal-return-contract.md); native SNES `66 → 69` award/save/reload/Frog/world-return [qualified](../docs/implementation/native-bent-hilt-snes-validation.md); native DS `69` award and world Save32/source-specific fresh reload qualified with a retained opaque-byte audit failure | Qualify the Medal's actual converted family; DS Frog Save33 with fresh load, remaining paired consumers and exact coupled event/location/item ownership, then both actual converted orders |
| Masamune repair, prehistoric and Magus | Native SNES Melchior examination `69 → 6C`, ordinary world Save34 and ten-region fresh-process reload [qualified](../docs/implementation/native-melchior-examination-snes-validation.md); later packages remain proposed | Matched DS examination and no-repeat consumers; separate repair/material accounting, Ayla/party changes, portals and battle consumers; both directions and contrasts |
| Tyrano, Zeal and Ocean Palace | Proposed packages | Native boundaries, era metadata, vehicle/location transitions, character loss and party availability |
| Recovery and restored travel | Proposed packages | Crono recovery, Epoch modes, recruitment/party contrasts and era/world entry qualification |
| Late quests, Black Omen and ordinary ending | Proposed packages | Optional-history contrasts, treasure upgrades and dependencies, final progression and ending consumers |
| Earlier progression gaps | Rescue and trial/parcel are bounded; later future-window transport is implemented | Identify and qualify the links between opening, rescue, trial/prison/escape and future arrival without using destination history as source progress |
| Character families, CT-023 | Eleven open families with completed bounded scenarios; Marle Silver Earring equip/healing cycles complete on native controls, both direct routes and both actual returns through normal saves/fresh reloads | Work the remaining experiments in the [matrix](../data/character_behavior_matrix.json), including caps, other wearers/characters, learning gates, participant changes, MP modifiers and late gear |
| Fair/household, CT-021 | Recorded currency/cat/prize families accepted; native caps/pairing observations retained | Further prizes, Clone, population 16 and indirect trial/ending consumers |
| Platform differences | Guarded shared fields and restoration sidecars implemented | Explicit DS-only persistence/loss/restoration policy, unknown metadata/name encodings and resource-overflow gameplay acceptance |
| Continuous switch chains | Six player-state switches both starts; nine-hop story chain SNES-first through Zombor | DS-first progression chain, complete campaign chains both starts and independent save families |
| Independent release, CT-024 | Packaging, output safety and archive reproduction implemented; installed Windows/macOS CI checks and nine synthetic process-kill recovery cases pass | Independent advertised gameplay scenarios, other versions/cores, exclusions and remaining recovery qualifications |

Completed narrow experiments must not be repeated simply because older plans
still name them. Newer validation records and the reconciled machine-readable
evidence maps take precedence over historical proposed queues. An experiment
may establish a refusal boundary without closing its parent family.

## Active block: actual summit returns and native Hilt controls

The prospective [native protocol](../docs/research/native-denadoro-summit-plan.md)
stops after the summit's Bent Sword award and the first world save at `60`.
The Hero Medal and Bent Hilt are separate subsequent producers. Source tracing
does not replace an observed native endpoint. Ordinary ascent can set Gauntlet
history even without picking up a chest, so the existing zero-history Tata
counter tail must not be widened to accept summit saves.

The [native DS producer record](../docs/implementation/native-denadoro-summit-ds-validation.md)
separates its completed award/save/reload scope from later revisit inputs.
The [paired SNES producer](../docs/implementation/native-denadoro-summit-snes-validation.md)
also passes one world save and strict ten-region fresh reload. Its physically
external selected-slot checksum is accounted separately from unowned bytes.
The [DS revisit](../docs/implementation/native-denadoro-summit-ds-consumer-validation.md)
passes the completed chamber, former sword area and native wind return; its
premature prompt walking failure remains retained. The
[SNES revisit](../docs/implementation/native-denadoro-summit-snes-consumer-validation.md)
also passes these consumers, with ordinary ascent changes and guard failures
retained.

The DS endpoint has `2050=02`. The integrated
[read classification](../docs/implementation/ds-world-mode-read-validation.md)
accepts exact `00/02`, with a separate fresh probe showing static `02` and
working `00`. Original failures remain historical. This reader adds no new
story ownership. The implemented
[separate summit contract](../docs/research/story-summit-return-contract.md)
requires original matching `5D` sidecars/templates, complete Bent Sword
accounting and actual played `60` converted outputs in both orders. Converted
gameplay acceptance remains open.

The October 9 outage ended all four active emulator processes. Sources, input
copies and working save files remain byte-exact; no summit or Hilt source save
was created by those interrupted runs. Converted DS reached the combined battle
with boss HP 2051/3600 at frame 65407; the last physical attack was pending.
Converted SNES stopped at frame 13604 when all three party records acquired
`1E=10`, before another action. Native DS reached forest candidate `(31,95)`
at 3270 but the native matcher was `FFFF`, so no entrance A was sent. Native
SNES stopped after its strict source-exact boot at 604, before resource use.
Captures are retained observations, not restorable game state or normal saves.

October 10 recovery closes the [native SNES Hilt control](../docs/implementation/native-bent-hilt-snes-validation.md): ordinary `69` award, world Save32, exact ten-region fresh reload, Frog no-repeat, return to `1F1 (31,95)` and a second normal Save33/exact reload. Visual-protocol deviations, earned battle/copyback changes and unexplained native bytes remain explicit. Native DS and both converted summit/Hilt families remain in progress. The October 9 outage observations above are historical, not current runtime positions.

Fresh recovery starts from immutable normal Tata/Medal saves and must qualify
every replay checkpoint. Resolve the SNES status and DS entrance predicates
before dependent actions. Preserve old sessions and their historical revision
bindings. The [October 9 handoff](resume-handoff-20261009.md) identifies the
sources, completed code integration and remaining recovery work.

The [October 11 handoff](resume-handoff-20261011.md) records the resumed
converted ascents and native DS Hilt battle checkpoints. The native SNES
Hilt award and both ordinary save/reload cycles are complete in the
[native control record](../docs/implementation/native-bent-hilt-snes-validation.md).
The [Hero Medal controls](../docs/implementation/native-hero-medal-validation.md)
and [experimental return contract](../docs/research/story-hero-medal-return-contract.md)
are also qualified within their recorded scopes; actual converted Medal and
Hilt gameplay remains open. The scoped Marle Silver Earring second-wearer
cycles are complete in
[the observation record](../docs/implementation/native-marle-silver-observation.md);
its later growth work does not reopen those completed gear/healing cycles.

The [Marle Silver Earring record](../docs/implementation/native-marle-silver-observation.md)
closes both receiving return cycles through native Save32/fresh reload, alongside
both native and direct converted equip/healing cycles. The DS first audit binding
failure remains negative; its later fresh reload2030 repeats no freeze or Save.
Growth, Gold Earring, caps and other wearers remain open. This bounded result
closes no character family and grants no new story ownership.

The [October 11 continuation handoff](resume-handoff-20261011.md) records the
converted ascent/battle and native DS Hilt/Marle preparation checkpoints. These
are retained intermediate observations; actual converted summit returns,
native DS Frog/receiving consumers and Marle growth acceptance remain open.

The [process-kill qualification](../data/process_kill_recovery_qualification.json)
records nine actual SIGKILL cases on synthetic fixtures and a portable abrupt-exit
regression. The current engineering baseline is 3,495 tests without skips; the
earlier installed wheel passed 68 CLI tests outside the checkout. These results qualify software
behavior on the declared macOS environment. The separate
[October 11 hosted CI run](../data/installed_platform_ci_qualification.json)
passes 68 installed-package tests each on Windows and macOS; Linux passes 3,287
tests with 208 private-fixture checks skipped. The [subsequent identity check](../data/installed_package_identity_qualification.json)
verifies isolated import origins and all 108 installed package files on all
three platforms against each runner's own wheel. Actual power-loss recovery
and independent gameplay acceptance remain unverified.

The recovered October11 runs now retain the native SNES Hilt world Save32,
Frog Save33 and exact fresh loads; they must not be replayed as unfinished
producers. Native DS earned the Hilt and cleared its post-battle field transition,
and now passes ordinary world Save32 and its source-specific isolated fresh reload. The strict RAM/file eight-byte audit and original boot comparisonFalse remain negative; independently paired all12/all7 reload checks pass. See the [native DS Hilt record](../docs/implementation/native-bent-hilt-ds-validation.md). Frog Save33 and receiving routes remain open. The scoped
Marle Silver Earring second-wearer direct/return acceptance is complete; natural
growth and eleven broader character families remain open. Converted summit
continuations are still stopped at new native boundaries. The
[October11 handoff](resume-handoff-20261011.md) records current paused checkpoints
and source-qualified next scopes; none certifies a campaign endpoint.

October 13 closes the bounded
[native SNES Melchior examination](../docs/implementation/native-melchior-examination-snes-validation.md):
observed `69 → 6C`, ordinary world Save34, checksum/owned-change validation and a
new-process reload with ten persisted regions exact. The fresh process launched
from the frozen ordinary save. Runtime locals are paired observations, not
serialized save state. The older Save33 preview's 7,751 gold remains a valid
historical observation; Save34 and its reload contain 7,810. This adds no
conversion ownership and does not qualify DS examination, no-repeat, repair or
converted consumers.

## Completion gates

The [October 12 continuation handoff](resume-handoff-20261012.md) records newer
intermediate summit reward/field, native DS Item recipient and SNES gate
checkpoints. The DS summit source readiness context remains unknown; the Item
wait stops on a newly observed injury, and the SNES reward wait stops on a saved
state boundary. These observations establish no new campaign endpoint or
conversion ownership. Original failures and unused inputs remain unchanged.

1. Every new family has matched native producers and reachable consumers,
   declared before/after states, independent expectations and explicit coupling.
2. Implemented plans own only supported writes; target opaque bytes and all
   unselected slots remain exact. Unsupported histories fail visibly.
3. Both direct directions and actual game-written return orders pass immediate
   save/fresh reload and the relevant receiving gameplay. Frozen files, action
   logs, tool/ROM/core hashes, failures and qualifications remain available.
4. Campaign chains use immutable game-written outputs as subsequent inputs;
   both starting orders and optional-history contrasts reach an ordinary ending.
5. Independent release acceptance reproduces the advertised scope on declared
   versions. Software checks and byte equality remain separate from gameplay.

The project stays partial until all applicable gates are met. No percentage or
completion date is inferred from test count or the number of accepted counters.
