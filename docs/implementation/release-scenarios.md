> Historical record: `cat_candy_experimental`, `cathedral_experimental`, `household_experimental`, `rescue_experimental`, `safe_v1`, `safe_v2`, `silver_points_experimental`, `source_inventory` profiles were retired on November 15, 2026; the campaign profiles supersede them.

# Release scenario catalog

Updated October 17, 2026 (story scenarios retired). This catalog lists the advertised
scope. An independent session reproduced it from the docs alone (M10, CT-024). Version 1.0.0 was released October 26, 2026.

This catalog restates existing evidence: it gathers each scenario's profile,
admitted saves, ownership, losses and evidence in one place. It adds no support.
The machine-readable form is [release_scenarios.json](../../data/release_scenarios.json);
a test keeps its paths and manifest list consistent with `data/`. Exact offsets
and guards remain in the [mapping matrix](../overview/mapping-matrix.md); profile
usage remains in the [operator guide](operator-guide.md).

The GitHub workflow, manual-only since October 17, configures installed-package
checks on macOS and Windows alongside the Linux quality job. Each job builds from
the source distribution, starts the installed CLI outside the checkout, and runs
the existing conversion and sidecar tests against the wheel. The October 11
[completed CI run](../../data/installed_platform_ci_qualification.json) passes
68 installed-package tests on each of Windows Server 2025 x64 and macOS 26
arm64, with Python 3.13.15. Linux passes 3,287 tests and skips 208 checks whose
private save fixtures are absent, with full statement/branch coverage. The local
fixture-backed run passed all 3,495 without skips. These checks do not establish
gameplay.

A subsequent [installed-package identity check](../../data/installed_package_identity_qualification.json)
records each runner's wheel hash and import origin, and verifies all 108 package
payload files against that wheel under an isolated interpreter. It passes on
Linux, macOS and Windows with the same test counts above. The Windows archive
hash differs; each installation is checked against its own built artifact.

The [process-kill qualification](../../data/process_kill_recovery_qualification.json)
also verifies recovery from nine SIGKILL interruptions of synthetic conversions
at completed file-replacement boundaries on macOS. Previous artifacts remain
recoverable by hash, and rerunning preserved inputs into fresh names reproduces
the complete conversion. Interrupted destinations can be absent or incomplete;
this does not establish filesystem power-loss durability or atomic multi-file
writes. Follow the [recovery steps](operator-guide.md#recover-after-an-interrupted-write).

## Declared versions

The evidence covers these files only ([data](../../data/declared_versions.json)). The
converter reads save files and never a ROM; other regions, revisions and emulators are
unverified.

| Item | Version | SHA-256 |
|---|---|---|
| SNES game | Chrono Trigger (USA) | `06d1c2b0…` |
| DS game | Chrono Trigger (USA) (En,Fr) | `46df8e72…` |
| Frontend | RetroArch 1.22.2, built September 27, 2026 | `31936a0b…` |
| DS core | melonDS DS 1.2.0 | `74ba0dcd…` |
| SNES core | Snes9x 1.63 fae2fea | `8ed333ac…` |

The campaign T1/T2 runs (October 16–17) used exactly these files.

## Common preconditions

- Evidence covers the inspected US games only. ROM hashes and emulator builds
  are recorded above and in [runtime harness qualification](../../data/runtime_harness_qualification.json),
  [converted gameplay validation](converted-gameplay-validation.md) and
  [runtime validation](retroarch-runtime-validation.md).
- September 28–29 blocks ran RetroArch 1.22.2 built September 27 (SHA-256
  `31936a0b…`), melonDS DS 1.2.0 (`74ba0dcd…`) and Snes9x 1.63 fae2fea (`8ed333ac…`).
  The catalog's `september_28_to_29_identity` names the local session, process
  and log files behind each value. Those files are ignored local data; the block
  records themselves still omit these values. The Snes9x version was identified
  on October 10 from the pinned binary's `retro_get_system_info` implementation;
  [the identity record](../../data/snes9x_pinned_core_identity.json) binds its
  embedded version to the historical core hash. This is later static evidence;
  the original logs still contain no Snes9x version string. The upstream
  [commit](https://github.com/libretro/snes9x/commit/fae2fea08f74180759ef540ee94259213f503480) and its source
  version construction now corroborate the embedded identifier. The binary
  has not been reproduced from that checkout. The frontend build
  prints no Git line, and some early-arc cat and fair branches ran re-signed
  copies or the older build. Those gaps remain open.
- Slots are 1-based. Inputs are raw `.srm` and `.sav` files; a `.dsv` wrapper is
  supported only as a forward template. Reverse conversion does not detect a
  wrapper; it reads the raw image at the start of the file.
- The selected destination slot must have a valid checksum; other slots stay
  byte-identical whatever their state.
- Under the default campaign profiles, story, locations, keys and party availability
  come from the source. Under `*.default` they come from the template. Real writes can emit bound
  restoration or story sidecars; the report's `sidecar_written` field records
  whether a file was written. Keep those files with their outputs.

## Current choices

Only `chrono_trigger.{ds,snes}.campaign` (carry the playthrough) and
`chrono_trigger.{ds,snes}.default` (keep destination story) remain selectable.
See [M48 retirement](m48-retirement-validation.md) for the unchanged frozen outputs.

## Historical scenario catalog

The table below records prior qualifications. Conservative, source-inventory and
fingerprint-bound profiles in it are retired and cannot be selected. Their active
frozen transport manifests were removed; campaign regression input records remain.

| Scenario | Profiles (forward / reverse) | Admitted saves | Adds beyond the template | Known losses | Evidence |
|---|---|---|---|---|---|
| Default player state | `ds.default` (alias `ds.safe_v2`) / `snes.default` | Any save meeting the preconditions | Names, money, save count, same-member party order, confirmed character fields, coupled techs, whole-second time; forward inventory merges, reverse replaces shared counts | Sub-second time; saturated gold/save count/time; unfit names, unrepresentable equipment/EXP and party changes keep template values; DS-only items; reverse counts above 99 clamp | [Invariants](roundtrip-invariants.md), [reverse limits](reverse-representability.md), [historical gameplay](converted-gameplay-validation.md), [offline cases](../../data/default_profile_transport_cases.json) |
| Source-exact inventory | `ds.source_inventory` / `snes.source_inventory` | Clean raw inventories in both slots | Default surface with an exact ordinary bag, including removals | As default; key differences reported, not moved; uncertain bags reject | [Repeated inventory](repeatable-transport-validation.md) |
| Early-party techs and swords | `source_inventory` profiles | Recorded native early-party saves | Cyclone/Aura/Aura Whirl learning and use, Crono sword exchanges | As source-exact | [Early party](early-party-runtime-validation.md) |
| Permanent strength boost | `source_inventory` profiles | Recorded boosted/unboosted Crono saves | One strength item on low-stat Crono through levels 3/4 | As source-exact | [Strength boost](character-boost-validation.md) |
| Lucca growth and armor exchange | `source_inventory` profiles | Recorded native Lucca-block saves | Crono/Lucca armor exchange and swap back, Lucca level 3 → 4 | As source-exact | [Lucca and armor](lucca-growth-armor-validation.md) |
| Knocked-out member and level 7 | `source_inventory` profiles | Recorded native KO-block saves | A member KO'd at battle end (saved at 1 HP), Crono/Lucca/Marle level 6 → 7 | As source-exact | [KO and growth](ko-growth-validation.md) |
| Power Tab under a Power Glove | `source_inventory` profiles | Recorded native stat-item saves | Unused Power Tab consumed after conversion on Crono wearing the glove; baseline through recomputation and level 6 → 7 | As source-exact | [Stat item](stat-item-validation.md) |
| Six-switch chain at 2300 A.D. | `source_inventory` profiles | The recorded native SNES 2300 A.D. save and its game-written chain saves | Player state through six consecutive switches with play on each leg | As source-exact; events and location revert to each template | [Switch chain](switch-chain-validation.md) |
| DS-first six-switch chain | `source_inventory` profiles | The recorded native DS 2300 A.D. save and its game-written chain saves | Player state through six switches starting on DS; sidecar-restored full-width names | As source-exact; DS-only slot bytes revert at each SNES → DS hop | [DS switch chain](ds-switch-chain-validation.md) |
| Slash use after conversion | `source_inventory` profiles | Recorded native tech-use saves | Learned Slash usable for 2 MP after conversion and return; spent MP retained | As source-exact | [Tech use](tech-use-validation.md) |
| 2300 A.D. arrival | `source_inventory` profiles | Recorded native 2300 A.D. world saves after the prison escape; SNES templates with all three slots valid | Player state across the first future-era continuation | As source-exact; returns revert continuation events and location | [Future arrival](future-arrival-validation.md) |
| Silver Earring HP accessory | `source_inventory` profiles | Recorded native HP-accessory saves | Silver Earring on Crono with effective max HP, current and base HP | As source-exact | [HP accessory](hp-accessory-validation.md) |
| Power Glove accessory exchange | `source_inventory` profiles | Recorded native accessory-block saves | Power Glove moved Crono → Marle → Crono, Bandana/Ribbon returned and taken | As source-exact | [Accessory](accessory-effect-validation.md) |
| Marle growth and first technique | `source_inventory` profiles | Recorded native Marle-block saves | Marle level 5 → 6, Aura and Aura Whirl learning | As source-exact | [Marle growth](marle-growth-validation.md) |
| Cathedral checkpoint | `ds.cathedral_experimental` / `snes.cathedral_experimental` | Recorded SNES pre-organ, post-organ, `post_organ_return`; DS native post-organ and corrected `post_organ_treasure_return`; original pre-Frog destination | Counter `0x15`, organ state, three pickup bits, roster, joined mask, X/Y `(25,35)` | None accepted; coupled losses reject output | [Cathedral](cathedral-checkpoint-validation.md) |
| Rescue checkpoint | `ds.rescue_experimental` / `snes.rescue_experimental` | Recorded post-farewell, pre-Marle `0x1C` sources at `(35,26)`; original pre-Frog targets | Counter `0x1C`, farewell/latch/conveyor/puzzle bits, pickups, roster, joined mask, X/Y | None accepted | [Rescue](rescue-progression-evidence.md) |
| Cat/candy history | `ds.cat_candy_experimental` / `snes.cat_candy_experimental` | Four exact reviewed post-Marle fingerprints, as source and as target | Two cat-history bits and the candy complaint/testimony bits | Whole-second time; DS full-width names return as ASCII unless the bound sidecar restores them; other losses reject | [Cat/candy](cat-candy-transport-validation.md) |
| Fair household | `ds.household_experimental` / `snes.household_experimental` | Six recorded native early-fair world-save families and their immediate game-written saves | Cat count, prize dolls/won cat, clones and Cat Food (events `53/5D/5E/5F`) as one unit | None accepted; failed guards reject output | [Household](household-transport-validation.md) |
| Silver Points | `ds.silver_points_experimental` / `snes.silver_points_experimental` | Reviewed story `08`, map `1F0` world saves; balance 0–200; matching household bytes | Silver Points byte | None accepted | [Currency](silver-points-transport-validation.md) |
| Campaign story | `ds.campaign` / `snes.campaign` (defaults) | World and save-point field saves through `D6` | Whole story buffer, locations, party, keys, Epoch, derived DS bytes, DS-only history on return | SNES save counts above 99 clamp on DS; DS-only items and gear stay off SNES (restored on return) | [Campaign](campaign-differential-validation.md), [Epoch](epoch-state-validation.md), [play](../../data/playthrough_results.json) |

All profile IDs above carry the `chrono_trigger.` prefix. Every experimental
profile also requires complete, loss-free source-exact player state; they cannot
be combined with one another. Scope qualifications in the linked records are
part of each claim. Examples:

- The only default-profile gameplay record is historical and used a manually
  prepared position fixture.
- The strength boost covers low-stat Crono only.
- Lucca's block covers one armor exchange and one level threshold.
- Marle's block covers one level threshold and her first technique.
- The accessory block covers one chest-acquired accessory between two characters.
- The KO block never saves 0 HP: ordinary battles leave a KO'd member at 1 HP.
- A later `0x21` rescue output is not an admitted source.
The rescue 11-case offline report under local data is the checker output of
`repeatable_transport_cases.json`. Its IDs, inputs and expected counts match
that manifest exactly, and the manifest now records each report output hash.
The release check therefore reruns the report byte for byte. Only the copied
conversion plans stay local.

`default_profile_transport_cases.json` runs both default profiles over three
recorded pairs: Lucca native, post-Marle native, and a post-rescue source onto
the pre-Frog template. Expected counts follow the documented rule: forward
merges into the template bag and reverse replaces it. Each output hash was
recorded only after an independent diff was checked against
`confirmed_*_offsets.json`. That diff placed every change in a default-owned
region and left story, location, key items and party membership
template-exact. The reverse default re-sorts the SNES bag, so key items keep
their IDs and counts but not their positions.

Not advertised:

- `ds.safe_v1` was the manual forward default before October 17, 2026. It owns only
  names, resources and party.
- `snes.safe_v1` is a no-write scaffold.
- `snes.report_v1` is the write-free report profile.
- The native SNES Hilt control adds two frozen reload cases; the native DS control
  has its own [record](native-bent-hilt-ds-validation.md). The campaign profiles carry
  the Hilt boundary; M12 question 9 plays it after a conversion.

## Retired scenarios

The story-history and story-crossing profiles behind these scenarios were retired on
October 17, 2026 (milestone M7) and the CLI no longer accepts them. The campaign
profiles `ds.campaign` / `snes.campaign` (the defaults) supersede them: every recorded
input below converts under the campaign profile of its direction
(`tests/games/chrono_trigger/test_campaign_legacy_cases.py`). The rows and qualifications are
kept as history. Their transport manifests moved to `data/archive/`, so the release
check no longer reruns them; their reload manifests check recorded save bytes and still
run. The separate summit and Hero Medal returns were retired with them.

| Scenario | Profiles (forward / reverse) | Admitted saves | Adds beyond the template | Known losses | Evidence |
|---|---|---|---|---|---|
| Story crossing (stage 2a) | `ds.story_crossing_experimental` / `snes.story_crossing_experimental` | World saves in the 2300 A.D. window (counter 33/34/37) returning onto the same original save, bound to a story sidecar | Story counter, Arris Dome and rat-password bits, the Bike Key and location across the Bike Key boundary, plus the stage 1a history | None accepted; out-of-window, regression, fork, partial crossing or foreign sidecar rejects | [Story crossing](story-crossing-validation.md) |
| Story crossing (stage 2b) | `ds.story_crossing_experimental` / `snes.story_crossing_experimental` | A 0x3C world save returning a join from 0x37, bound to a story sidecar, with a recorded roster layout | Robo's join: counter, Proto Dome/Lab 32 bits, roster and joined mask, DS join bits and tech registry | None accepted; unrecorded layouts, partial joins and route bans reject | [Story crossing 2b](story-crossing-2b-validation.md) |
| Story crossing (stage 3b) | `ds.story_crossing_experimental` / `snes.story_crossing_experimental` | An End of Time save-point save at 0x4C (Crono, Marle, Lucca active) returning onto a 2300 A.D. world save at 0x3C, bound to a story sidecar | The Factory and R-Series stretch: the counter, Factory and arrival bits, the opened Factory chests, the source's location and roster, the save-point latch and DS world/mode bytes | None accepted; Factory saves, early End of Time saves, Robo-active rosters and the join or grant in the same conversion reject | [Story crossing 3b](story-crossing-3b-validation.md) |
| Story crossing (stage 2e) | `ds.story_crossing_experimental` / `snes.story_crossing_experimental` | A 1000 A.D. world save at 0x4E or 0x51 returning onto an End of Time save-point origin at 0x4D, bound to a story sidecar | The Medina arrival bits and the move from the End of Time save point to the world map (tuples, DS copies, `0x1CF`, DS mode bytes); the template keeps locals and song | None accepted; leaving with a 0x4C ancestor, reaching 600 A.D. in one hop or an End of Time save after Medina reject | [Story crossing 2e](story-crossing-2e-validation.md) |
| Story crossing (stage 3a) | `ds.story_crossing_experimental` / `snes.story_crossing_experimental` | End of Time save-point saves before and after Spekkio's grant (counter 0x4C/0x4D) onto a target at the same save point, bound to a story sidecar | Spekkio's grant: the counter, `0x0E1&02` and the whole tech unit with magic access; the target keeps every field byte | None accepted; a Robo grant, a won Spekkio fight, a save off the save point or play past the grant reject | [Story crossing 3a](story-crossing-3a-validation.md) |
| Story crossing (stage 2d) | `ds.story_crossing_experimental` / `snes.story_crossing_experimental` | World saves from Medina (counter 0x4E) through Zombor returning onto the same original save, bound to a story sidecar | The Heckran Cave stretch (Melchior's hut, cave entry and ambushes, the vortex) plus the 2c Zenan and Zombor steps across the era change | None accepted; route bans, out-of-window, fork or foreign sidecar reject | [Story crossing 2d](story-crossing-2d-validation.md) |
| Story crossing (stage 2c) | `ds.story_crossing_experimental` / `snes.story_crossing_experimental` | World saves in the Heckran-Zenan-Zombor window (counter 0x51/0x57/0x5A) returning onto the same original save, bound to a story sidecar | Story counter, the Truce Canyon pillar, Jerky chain and Zenan Bridge bits, and location across the 1000 A.D. to 600 A.D. era change | None accepted; route bans, out-of-window, fork or foreign sidecar reject | [Story crossing 2c](story-crossing-2c-validation.md) |
| Story history (stage 1a) | `ds.story_history_experimental` / `snes.story_history_experimental` | A world-save return onto the same original save, bound to a sidecar written by the story-history first hop | Admitted chest bits and Truce Inn NPC flags set on the other platform; no story byte on the first hop | None accepted; any other story change, cleared bit, fork or foreign sidecar rejects | [Story history](story-history-validation.md) |
| Nine-hop story chain through Zombor | `ds.story_crossing_experimental` / `snes.story_crossing_experimental` | One recorded SNES-first family; immutable game-written sources and bound story sidecars at every return | Existing admitted player/story/location units exercised consecutively through `5A` | None accepted in the recorded conversions; existing whole-second time rule applies | [Story chain](story-chain-validation.md) |
| Tata counter tail | `ds.story_crossing_experimental` / `snes.story_crossing_experimental` | Exact sidecar-bound ancestor5A/source5D/originaltemplate5A, all world1F1; entire007/074 zero | Counter000 plus existing coupled player/three-location writes; both actual return orders pass immediate saves/reloads and three reachable consumers | No losses accepted in recorded cases; original086, eastern087, audio and later history remain unverified | [Tata actual returns](story-tata-transport-validation.md) |

Qualifications recorded for these scenarios:

- The nine-hop story chain covers one SNES-first family and adds no write
  ownership. Its H2 chest and H3 battle Cure Beam supplements are discarded
  receiving branches. H5 does not independently prove execution of every queued
  spell or post-wipe restoration. Failed inputs and the nonexact original L2c
  replay remain disclosed in the report.
- The stage 2c window (Heckran to Zombor) refuses its route bans (a skipped
  Gold Helm, an inn rest, Guardia Kitchen chest 31); the fallback is an
  earlier world save or a default profile. Since change S2 a Proto Dome Portal
  corridor count (`0x14C`) that differs between the saves no longer blocks a
  hop: the target keeps its own count.
- Since stage 2d the same window, relabelled 2d, also admits world saves at
  counter `0x4E` (Medina, before or after Heckran Cave). That extension and its
  route bans (the Bangor Dome gate, Medina without the pillar, a declined vortex,
  an unseen ambush, the Proto Dome Power Tab, a magic-access difference) are
  covered by the [2d gate](story-crossing-2d-validation.md), recorded as the
  separate story-crossing-2d scenario.
- The same profiles also implement the stage 3a window: Spekkio's grant at the
  End of Time save point (counter `0x4C` to `0x4D`), the first window of
  save-point saves, which moves the tech unit with the counter. It and its
  route bans (Spekkio's grant or talk with Robo in the party, a won Spekkio
  fight, a save away from the save point, play past the grant) are covered by
  the [3a gate](story-crossing-3a-validation.md), recorded as the
  story-crossing-3a scenario.
- Since stage 2e the 2d and 3a windows are one window, labelled 2e in
  reports, which adds a return from the End of Time save point (counter
  `0x4D`) to a 1000 A.D. world save (`0x4E` or `0x51`): the location, the latch
  `0x1CF` and, on DS, the world mode bytes come from the source's kind. That
  hop and its bans (Spekkio's grant and leaving the End of Time in one
  conversion, reaching 600 A.D. in the same conversion, an End of Time save
  after Medina) passed the [2e gate](story-crossing-2e-validation.md), recorded
  as the story-crossing-2e scenario.
- Since stage 3b the 2300 A.D. window and the 2e window are one window,
  labelled 3b in reports, with story bits judged per band, and the same
  profiles add the arrive hop: a 2300 A.D. world save at `0x3C` returning an
  End of Time save-point source at `0x4C` (the Factory and arrival bits, the
  source's location and End of Time roster, the latch `0x1CF` and, on DS, the
  save point's world copies, mode bytes and `0x2138`) and, on that hop only,
  the Factory chests a native save holds (change S3). Every earlier scenario
  keeps its outputs and its reasons (only the window label changed). The
  [3b gameplay gate](story-crossing-3b-validation.md) passed both return
  directions, chained magic grants and chest non-repeat checks. Its Factory
  B1, early arrival, combined join/grant, world-crossing and Crane Room route
  bans remain enforced. Four amendments, eight plan misses and failed
  attempts stay qualified in that record.
- The same profiles extend the 2300 A.D. window to Robo's join (stage 2b,
  counter `0x3C`): a return from `0x37` carries the roster, the joined mask and,
  on DS, Robo's name-entry and Extras bits. Its
  [gameplay gate](story-crossing-2b-validation.md) passed in both directions.
  It refuses its route bans (entering the
  Factory, a Proto Dome swap between two `0x3C` saves, meeting Johnny without
  racing or winning the race, the Bike Key and the join in one conversion); the
  fallback is an earlier world save or a default profile.

## Excluded boundaries

- Story transport outside the campaign scenario's admitted saves (off-save-point
  field states, counters past `D6`); arbitrary roster, chapter or map writes by any
  other profile.
- Saves that merely share a chapter, map or story counter with an admitted family.
- Repeated switches through an ending.
- Cat Food, cat population, prizes and other household writes outside the
  household profiles' recorded families.
- Character behaviour rests on ROM parity and the corpus state check
  ([M9](character-parity-validation.md)); only the recorded character scenarios were
  played.
- Party membership changes under default profiles.
- New Game+ cycles, alternative endings and DS-exclusive content (DS dungeons, Arena)
  as gameplay. New Game+ saves convert, and DS-only items and history return through the
  sidecar, but none of this was played.
- Restoration beyond bound names, DS gold and time above SNES limits, SNES save counts
  above the DS cap, DS-only items and DS-only history. Sub-second SNES time and other
  losses remain nonrestorable; stale, foreign or changed exports do not receive unconditional
  restoration.
- Non-US versions and arbitrary emulator versions.
- Real batch writes and crash-atomic multi-file writes.
- Other games and platforms, savestates, GUI and plugin architecture.
- Treating offline byte equality, including a passing release check, as
  gameplay certification.

Sources for each boundary are listed in the JSON catalog.

## Reproducing the offline evidence

```sh
uv run python -m saveconv.games.chrono_trigger.release_check \
  --local-data /path/to/checkout/local-data \
  --output local-data/reports/release-check.json
```

The runner reruns every frozen transport and reload manifest in `data/` (not
`data/archive/`) and reports each as `pass`, `fail` or `unavailable`. Missing local payloads are
`unavailable`, not failures. See the
[operator guide](operator-guide.md#release-qualification-summary).

The transport checker verifies the recorded learned-tech, TP, dual-tech and
strength expectations in three transport manifests against decoded output. It
also compares the whole-file output hashes recorded in the default-profile and
repeatable manifests.
Their `ancestry` links are listed under `provenance_case_fields`: the checker
confirms that each names an opposite-direction case but cannot prove the
gameplay route. Any other recorded field appears under `unchecked_case_fields`.
A pass reproduces byte comparisons only; it does not replay gameplay.

## Clean-environment audit

[clean_environment_audit.json](../../data/clean_environment_audit.json) records
the September 30 audit at commit `56ba9c8`. It covers a fresh clone, an
isolated `uv tool install .` and the built wheel in a new venv. Every command
in the README and [operator guide](operator-guide.md) was run against recorded
saves from another checkout's `local-data/`. Each entry gives the source doc
lines, the exit code and whether the documented behavior held. The audit fixed
three mismatches: CLI help that presented auto-selection as the primary
workflow, the claim that reverse conversion rejects `.dsv` input, and two report
field descriptions. It also documented the batch exit status and how catalog
paths resolve. Nothing needed a ROM or emulator. This is macOS arm64 evidence
only and does not cover gameplay.

[linux_wheel_qualification.json](../../data/linux_wheel_qualification.json)
records an October 10 clean wheel install on Linux x86_64 with Python 3.14.8.
The wheel was built from its source distribution at commit `129b3cf`, installed
in a fresh environment outside a source checkout, and imported from that
environment’s `site-packages` with `PYTHONPATH` unset. CLI startup and all six
retained HP-accessory transport cases pass, including their recorded output
hashes and protected-byte checks. The initial login-shell Python 3.11 install
refusal is preserved; the successful check uses an explicit existing Python
3.14 interpreter in a separate environment. This adds a Linux packaging and
offline conversion qualification. The full documented-command audit and
gameplay loading of outputs on Linux remain unverified.
