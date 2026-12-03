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
- [Story transport design](research/story-transport-design.md) and [DS-only state](research/ds-only-state.md): the inputs to the campaign planner.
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
- [Sample corpus](../data/sample_corpus.json), [campaign evidence map](../data/campaign_progression_map.json) and [character behavior matrix](../data/character_behavior_matrix.json)
- [Local-data boundary](../local-data/README.md) and [fixture provenance](implementation/fixture-provenance.md)

## Planning and evidence

- [Working process](../plans/process.md): evidence tiers, gameplay, hygiene and definition of done. Binding.
- [Completion milestones](../plans/project-completion.md): the checklist that defines done.
- [Handoff](../plans/handoff.md): current state for the next session; dated handoffs live in [plans/archive](../plans/archive/).
- [Task board](../plans/task-board.yaml): per-task decision record (CT-xxx); milestones own status.
- [Playthrough questions](../plans/playthroughs.md) and [results](../data/playthrough_results.json): the reliability phase.
- Release notes: [1.3.0](release-notes-1.3.0.md) (Steam on Windows and Steam Cloud checked on real machines; two path and report fixes),
  [1.2.2](release-notes-1.2.2.md) (the page's "Two Eras" look; the title-screen label needs a readable saved game),
  [1.2.1](release-notes-1.2.1.md) (New Game+ saves keep their restoration file and show a finished game on DS; both long playthroughs complete),
  [1.2.0](release-notes-1.2.0.md) (one command, shared result, new browser page, evidence and known gaps) and
  [1.1.0](release-notes-1.1.0.md) (bounded Steam CLI scope, evidence and remaining limits).
- [Release checklist](implementation/release-checklist.md): the steps for any release, and a dated log of what each release since 1.2.0 ran.
- [Evidence guide](implementation/evidence-guide.md): every validation record, current and historical, grouped by milestone:
  campaign transport and late play (M3–M23), M42–M43 corrections and continuous play, M44–M49 player command and browser page,
  other versions, Steam (M37–M41) and release audits. Evidence pages dated before November 15, 2026 show retired command names;
  use the [player guide](implementation/operator-guide.md) for current commands.
- [Open research questions](implementation/open-questions-and-experiments.md) and [deferred extensions](future/phases-and-architecture.md).
- [Windows and Steam Cloud verification plan](../plans/windows-verification.md) and its [runbook](../plans/windows-session.md): the kit (`scripts/m40_kit.py`, `scripts/steam_snapshot.py`) and the steps an agent followed on the Windows PC on December 3, 2026 ([record](implementation/m40-windows-cloud-validation.md)).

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
