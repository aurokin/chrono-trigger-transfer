# Documentation

Read only as deep as the question requires. Current status, operating contracts
and dated evidence have separate homes.

## Start here

| I want to… | Read |
|---|---|
| Understand the project or try a plan | [README](../README.md) |
| See what is implemented, played and still open | [Project status](overview/project-status.md) |
| See the milestones and how work is done | [Milestones](../plans/project-completion.md), [process](../plans/process.md) |
| Convert a save or understand a report | [Player guide](implementation/operator-guide.md) |
| Play a converted save in the emulator | [Playthrough guide](implementation/playthrough-guide.md), [runtime harness](implementation/runtime-harness.md) |
| Check an exact field/profile boundary | [Mapping matrix](overview/mapping-matrix.md) |
| Inspect the proof behind a claim | [Evidence guide](implementation/evidence-guide.md) |
| See every evidence-backed scenario and exclusion in one place | [Release scenario catalog](implementation/release-scenarios.md) |

## Build and maintain the converter

- [Browser engine API](implementation/web-page.md): standalone page contract and real examples.
- [Browser engine API proof](implementation/browser-engine-api-validation.md): built Pyodide/CLI byte parity.

- [Scope and goals](overview/scope-and-goals.md): supported inputs and project boundaries.
- [Roadmap](overview/roadmap.md): the strategy behind the milestones.
- [Conversion strategy](overview/conversion-strategy.md): why templates, plans and owned writes are separate.
- [Implementation contracts](implementation/implementation-plan.md): module responsibilities and how to promote a behavior.
- [Test plan](implementation/test-plan.md): required checks, and how software checks differ from played results.
- [Mismatch policy](implementation/mismatch-policy.md): exact, derived, preserved, lost and blocked state.
- [Inventory contract](implementation/inventory-merge-design.md): historical merge design; both shipping modes now use source-exact ordinary counts ([M47](implementation/m47-shape-validation.md)).
- [Partial round-trip invariants](implementation/roundtrip-invariants.md): what round trips promise and lose.
- [Reverse representability](implementation/reverse-representability.md): DS → SNES limits.
- [Template catalog](implementation/template-catalog.md): retired local-selection design, retained as history.
- [Research methods](implementation/reverse-engineering-plan.md) and [evidence scoreboard](implementation/reverse-engineering-scoreboard.md).

## Format and data reference

- [SNES format](reference/file-format-snes.md) and [DS format](reference/file-format-ds.md)
- [Canonical IR](reference/canonical-ir.md), [name encoding](appendices/snes-name-encoding.md), [algorithm/source guide](appendices/pseudocode.md)
- [IR schema](../schemas/chrono-trigger-ir.schema.json), [plan schema](../schemas/conversion-plan.schema.json), [report schema](../schemas/conversion-report.schema.json)
- [Source bibliography](reference/sources.md), [research summary](reference/research-summary.md) and [research guide](research/README.md)
- [Local-data boundary](../local-data/README.md) and [fixture provenance](implementation/fixture-provenance.md)

## Planning and evidence

Evidence pages dated before November 15, 2026 show retired command names.
Use the [player guide](implementation/operator-guide.md) for current commands.

- [M47 command and summary consolidation](implementation/m47-shape-validation.md) (one command, shared summary, final 944-case check).

- [M43 DS-only gear returns, Sanctum access and location refusals](implementation/m43-play-dsonly-validation.md) (partial; DSONLY-1 open).
- [M43 Sanctum quests, Vortex play and export blockers](implementation/m43-play-dsonly-validation.md) (partial; DSONLY-1 open).

- [Working process](../plans/process.md): evidence tiers, gameplay, hygiene and definition of done. Binding.
- [Completion milestones](../plans/project-completion.md): the checklist that defines done.
- [Playthrough questions](../plans/playthroughs.md) and [results](../data/playthrough_results.json): the reliability phase.
- [M43 continuous SNES play](implementation/m43-play-long-snes-validation.md): continuous converted SNES lineage from `6C` through the ending and a New Game+ save; its New Game+ return now shows the finished game's DS Extras ([fixed](implementation/m43-ngplus-return-validation.md#finished-game-extras)).
- [Windows and Steam Cloud verification plan](../plans/windows-verification.md) and its [runbook](../plans/windows-session.md): what M40 still needs, the kit (`scripts/m40_kit.py`, `scripts/steam_snapshot.py`) and the steps for the agent on the Windows PC; session not run yet.
- [Handoff](../plans/handoff.md): current state for the next session; dated handoffs live in [plans/archive](../plans/archive/).
- [Task board](../plans/task-board.yaml): per-task decision record (CT-xxx); milestones own status.
- [Story transport design](research/story-transport-design.md) and [DS-only state](research/ds-only-state.md): the inputs to the campaign planner.
- [Evidence guide](implementation/evidence-guide.md): every validation record, current and historical.
- [Steam cleanup](implementation/cleanup4-validation.md): behavior-preserving refactor, output fingerprints and documentation checks.
- [M17 review fixes](implementation/m17-review-fixes.md): confirmed findings, regressions and reproduction outcomes.
- [M43 LONG-DS](implementation/m43-play-long-ds-validation.md): continuous converted DS lineage from `6C` through the ending and a New Game+ save; its New Game+ return with the original restoration file was refused (fixed below).
- [M43 New Game+ return](implementation/m43-ngplus-return-validation.md): a save that started New Game+ after its conversion returns with its restoration file in both directions; what the new cycle resets is left out by name.
- [M18 late play](implementation/m18-late-play-validation.md): the late pairs smoked and played after conversion.
- [M43 owner saves](implementation/m43-owner-validation.md): initial load/save/reload and round trips; story routes remain open.
- [M43 OWNER-1 continuation](implementation/m43-owner1-validation.md): continuous owner-save play through D5 revival and Cyrus’s reward, inspected menus and classified event residuals.
- [M18 native replay](implementation/m18-native-replay-validation.md): identical-input segments for #5, #6, #7 and #9; full-route replay remains unverified.
- [M18 matched-party full replay](implementation/m18-full-replay-validation.md): all four routes remain incomplete; retained checkpoints, synchronization and unresolved differences.
- [Time Egg divergence](implementation/time-egg-divergence-validation.md): party-controlled Gaspar replay, award predicates, native recovery and both conversion directions.
- [M18 divergence causes](implementation/m18-divergence-validation.md): Blackbird chest ownership and inventory-capacity effects on the restock replay.
- [Hardening round](implementation/hardening-validation.md): M19–M23 fixes, cleanup, polish and play.
- [Optional title New Game+ unlock](implementation/title-unlock-validation.md) — opt-in ownership, source proofs and native/runtime checks.
- [Release readiness](implementation/release-readiness-validation.md): M24–M29 and the 1.0.0 release.
- [1.2.2 release notes](release-notes-1.2.2.md): the page's "Two Eras" look; the title-screen label needs a readable saved game.
- [1.2.1 release notes](release-notes-1.2.1.md): New Game+ saves keep their restoration file and show a finished game on DS; both long playthroughs complete.
- [1.2.0 release notes](release-notes-1.2.0.md): one command, shared result, new browser page, evidence and known gaps.
- [1.1.0 release notes](release-notes-1.1.0.md): bounded Steam CLI scope, evidence and remaining limits.
- [1.1.0 RC audit](implementation/rc-audit-1.1.0-validation.md): installed artifact checks, Steam conversion replay and release qualification.
- [1.0.0 RC audit](implementation/rc-audit-validation.md): isolated wheel installation, artifact contents, metadata and documentation checks.
- [Player CLI and engine signals](implementation/m44-validation.md): detected direction, safe outputs, restoration discovery and corpus messages.
- [Browser QA](implementation/web-page-qa-validation.md): Firefox/WebKit, emulated mobile profiles, drag/drop and accessibility checks; physical devices and spoken output untested.
- [European DS and French names](implementation/european-ds-validation.md): M32 ROM equivalence, codec, native corpus and continuation evidence.
- [Japanese SFC](implementation/japanese-sfc-validation.md): M36 explicit version selection, kana codec, native corpus and continuation.
- [Japanese DS](implementation/japanese-ds-validation.md): M33 relocated ROM evidence, bilingual native corpus and exact Japanese-name returns.
- [Other versions evaluation](research/other-versions-evaluation.md): effort and viability of other Chrono Trigger versions.
- [Steam save format, step 1](research/steam-save-format-step1.md): payload map, container and owner decisions.
- [Steam outer container](implementation/steam-container-validation.md): M37 executable-derived transform and strict framing; historical pre-CLI controls.
- [Steam payload adapter](implementation/steam-adapter-validation.md): M38A provisional IR and bounded writer; historical pre-direction scope.
- [Steam native controls](implementation/steam-native-validation.md): offline native saves, resource control, existing-slot no-op and one bounded HP load/save/fresh-reload case; broader acceptance remains open.
- [Steam M38B controls](implementation/steam-m38b-validation.md): native resource encodings, additional bounded writer cases, stat recomputation and remaining corpus work.
- [Steam M38C continuation](implementation/steam-m38c-validation.md): provisional story/item correspondence and one internal early DS → Steam Cathedral continuation, saved and fresh-loaded on herb.
- [Steam M38D return and scope](implementation/steam-m38d-validation.md): internal reverse transport, sampled mid-game controls and conservative exact-export sidecars; M38 is closed.
- [Steam M38E played returns](implementation/steam-m38e-validation.md): guarded names/history recovery after play, packed vehicle observations and retained NG+ gates; offline only.
- [Steam integrated native checks](implementation/steam-native-checks-validation.md): returned baselines, two-direction 4D continuation, serializer controls, a manual-default fix and explicit remaining native prerequisites; no gates widened.
- [Steam archive native checks](implementation/steam-archive-native-validation.md): bounded D5 Epoch round trips, late field-save and NG+ gaps, Arena controls and explicit gate decisions.
- [Steam implementation fixes](implementation/steam-fix-validation.md): ending/latch mappings, bounded late field normalization, B4 save/reload correction and offline Arena sidecar checks.
- [Steam native qualification](implementation/steam-val-validation.md): both-direction C3/D6 saving, converted NG+ startup, persisted first-cycle Arena training and the remaining closed gates.
- [Steam gate acceptance](implementation/steam-gates-validation.md): bounded C3/NG+/Arena admission, complete available offline sweep, sidecar policy and explicit remaining gates.
- [Steam field locals](implementation/steam-locals-validation.md): bounded coordinate rebases, complete offline refusal catalogue, retained vehicle limits and prepared Algetty consumer checks.
- [Steam world continuation](implementation/steam-world-validation.md): archive-derived world saves, scoped admission, converted consumers, bound returns and herb restoration.
- [Steam late continuation](implementation/steam-late2-validation.md): Last Village world admission, symmetric Arena losses, the complete counter matrix and remaining Blackbird/Death Peak qualification.
- [Independent Steam review](implementation/steam-review-validation.md): output-root guards, original-template admission, symmetric names, dry-run sidecar checks and recorded-output replay.
- [Steam CLI](implementation/steam-cli-validation.md): bounded commands, paths, reports and restoration files.
- [Installed Steam CLI acceptance](implementation/steam-e2e-validation.md): native round trips and the original Arena/sidecar findings.
- [Steam acceptance fixes](implementation/steam-e2e-fix-validation.md): fixed Arena played returns, unchanged-path SNES hops and bounded completed-source New Game+.
- [Steam integration](implementation/steam-integration-validation.md): serializer, IDs, stats, masked ownership and sidecar policy.
- [Steam M39A corpus](implementation/steam-m39a-validation.md): natural opening through End of Time and paired residuals.
- [Steam M39B corpus](implementation/steam-m39b-validation.md): natural magic/Medina checkpoints and paired residuals.
- [Steam M39C corpus](implementation/steam-m39c-validation.md): natural Tata checkpoint and paired controls.
- [Steam M39D corpus](implementation/steam-m39d-validation.md): natural Denadoro save point, mixed pair and incomplete continuation.
- [Steam native conversions](implementation/steam-native-conversions-validation.md): converted early consumers and source-platform returns.
- [Steam prison residuals](implementation/steam-prison-validation.md): initial script-state investigation.
- [Steam prison/Factory scripts](implementation/steam-prison2-validation.md): remaining residual classifications and sampled admission.
- [Steam unknowns](implementation/steam-unknowns-validation.md): native defaults, provisional correspondences and guarded residuals.
- [DS/Steam gate alignment](research/ds-steam-gate-alignment.md): historical roster-mask correlation, superseded by later evidence.
- [Steam Cloud import research](research/steam-cloud-import.md): installation, conflict handling and unverified platforms.
- [Steam early scripts](research/steam-early.md): shared quest consumers and ownership evidence.
- [Steam extras](research/steam-extras.md): Arena, cycles, completion counters and packed vehicles.
- [Steam late scripts](research/steam-late-story.md): campaign consumers and masked script families.
- [Steam serializer](research/steam-save-serializer.md): executable-backed logical storage map.
- [Steam tables](research/steam-tables.md): item, tech and character identity evidence.
- [Historical Steam decryption summary](research/steam-save-decryption/README.md): initial research and later implementation boundary.
- [Historical Steam decryption protocol](research/steam-save-decryption/plan.md): retained restart instructions.
- [Historical Steam decryption blockers](research/steam-save-decryption/blocker-ledger.md): rejected hypotheses and resolved questions.
- [Historical Steam candidate structures](research/steam-save-decryption/candidate-structure-notes.md): initial byte observations.
- [Historical Steam field map](research/steam-save-decryption/initial-field-map.md): provisional container and payload candidates.
- [Historical Steam record tables](research/steam-save-decryption/record-table-notes.md): pre-serializer evidence.
- [M15 late native pairs](../data/m15_corpus_pairs_validation.json): twelve first-cycle
  DS targets through `D6`, paired with SNES saves; the [M18 record](../data/m18_late_play_validation.json)
  covers their subsequent converted smoke and play.
- [Campaign evidence map](../data/campaign_progression_map.json), [sample corpus](../data/sample_corpus.json) and [character behavior matrix](../data/character_behavior_matrix.json).
- [Open research questions](implementation/open-questions-and-experiments.md) and [deferred extensions](future/phases-and-architecture.md).

## Archive

Records of retired features and completed protocols. They are history, not instructions.
Earlier player-state experiments also remain at their stable paths; their template-owned
story observations describe the profiles used then. The [evidence guide](implementation/evidence-guide.md)
distinguishes those records from the current campaign and hardening evidence.

- [Per-scene campaign protocol](../plans/archive/campaign-transport.md) and the completed
  [inventory](../plans/archive/repeatable-transport.md), [rescue](../plans/archive/rescue-transport.md),
  [early-party](../plans/archive/early-party-transport.md) and
  [strength](../plans/archive/character-boost-transport.md) protocols.
- Research for the retired story windows and summit returns:
  [stage 2 prerequisites](archive/story-stage2-prereqs.md),
  [census to Denadoro](archive/story-census-denadoro.md),
  [native summit protocol](archive/native-denadoro-summit-plan.md),
  [post-Hilt candidates](archive/post-hilt-boundary-candidates.md) and
  [summit source names](archive/converted-summit-source-names.md).
- The retired story profiles' validation records and stage plans stay at their paths,
  which code and data cite; the [evidence guide](implementation/evidence-guide.md#retired-story-profiles-history)
  and [research guide](research/README.md) group them.

## Keeping documentation current

[project-completion.md](../plans/project-completion.md) owns status and
[handoff.md](../plans/handoff.md) the current state; the project-status page explains
that status to readers. The mapping matrix and shipped profiles define current write
boundaries. Detailed reports own observations and qualifications; `data/` and
`schemas/` hold machine-readable evidence and contracts.

When a block finishes, update its record, the milestone and the relevant overview.
Move records of retired features to an archive and label superseded research. Do not
repeat an experiment narrative in the README or architecture guide. Preserve stable
evidence paths and immutable snapshots; date test counts and historical claims so
they cannot be mistaken for live results.

- [Third Eye dodge validation](implementation/third-eye-dodge-validation.md).

- [Release checklist](implementation/release-checklist.md).

- [M42 core correction checkpoint](implementation/m42-validation.md): DS-only return
  inventory, map admission, naming symbols, grouped losses, clear-count restoration,
  native technique controls and remaining audit work.

- [M46 player preferences](implementation/m46-options-validation.md): masked shared
  settings transfer, native controls, retained platform preferences and reviewed freeze changes.

- [M42 DS gates](implementation/m42-dsgates-validation.md): Black Omen gate derivation, native controls, release freeze changes and remaining static research.

- [M42 small fixes and corpus census](implementation/m42-small-validation.md): late movies, campaign diagnostics, DS reload padding and full bound returns.

- [M43 owner DS to SNES gameplay continuation](implementation/m43-owner2-validation.md): Cathedral through prison `2D`, all seven trial votes, classified residuals and checkpoint returns.

- [M44 CLI and browser engine signals](implementation/m44-validation.md): engine round 5, structured refusals, losses, kept state and designer wiring.

- [M48 profile retirement](implementation/m48-retirement-validation.md): retained case hashes, identical corpus sweep, removed surfaces and boundaries.
- [M49 browser page](implementation/m49-page-validation.md): Two Sides page (Two Eras surface since WD12), byte parity with the CLI in three browsers, refusals, accessibility and engine problems.

- [M47 final actions and preview-report validation](implementation/final-pass-validation.md)

- [M42 Vortex exits and capped clocks](implementation/m42-vortex-validation.md): ROM latch evidence, admission census, restoration compatibility and played SNES return.
