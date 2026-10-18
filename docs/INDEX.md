# Documentation

Read only as deep as the question requires. Current status, operating contracts
and dated evidence have separate homes.

## Start here

| I want to… | Read |
|---|---|
| Understand the project or try a plan | [README](../README.md) |
| See what is implemented, played and still open | [Project status](overview/project-status.md) |
| Understand the next priorities and completion gates | [Roadmap](overview/roadmap.md) |
| Convert a save or understand a report | [Operator guide](implementation/operator-guide.md) |
| Check an exact field/profile boundary | [Mapping matrix](overview/mapping-matrix.md) |
| Inspect the proof behind a claim | [Evidence guide](implementation/evidence-guide.md) |
| See every evidence-backed scenario and exclusion in one place | [Release scenario catalog](implementation/release-scenarios.md) |

## Build and maintain the converter

- [Scope and goals](overview/scope-and-goals.md): supported inputs and project boundaries.
- [Conversion strategy](overview/conversion-strategy.md): why templates, plans and owned writes are separate.
- [Implementation contracts](implementation/implementation-plan.md): module responsibilities and the field-promotion workflow.
- [Test plan](implementation/test-plan.md): required checks and the distinction between software and gameplay acceptance.
- [Mismatch policy](implementation/mismatch-policy.md): exact, derived, preserved, lost and blocked state.
- [Inventory contract](implementation/inventory-merge-design.md): default merge versus exact ordinary counts.
- [Partial round-trip invariants](implementation/roundtrip-invariants.md): what round trips promise and lose.
- [Reverse representability](implementation/reverse-representability.md): DS → SNES limits.
- [Template catalog](implementation/template-catalog.md): local selection, confidence and missing payloads.

## Format and data reference

- [SNES format](reference/file-format-snes.md) and [DS format](reference/file-format-ds.md)
- [Canonical IR](reference/canonical-ir.md), [name encoding](appendices/snes-name-encoding.md), [algorithm/source guide](appendices/pseudocode.md)
- [IR schema](../schemas/chrono-trigger-ir.schema.json), [plan schema](../schemas/conversion-plan.schema.json), [report schema](../schemas/conversion-report.schema.json)
- [Source bibliography](reference/sources.md) and [research guide](research/README.md)
- [Local-data boundary](../local-data/README.md) and [fixture provenance](implementation/fixture-provenance.md)

## Planning and evidence

- [Working process](../plans/process.md): validation tiers, budgets and definition of done. Read before any runtime work.
- [Completion milestones](../plans/project-completion.md): the checklist that defines done.
- [Handoff](../plans/handoff.md): current state for the next session; dated handoffs live in [plans/archive](../plans/archive/).
- [Task board](../plans/task-board.yaml): task status and release gates.
- [Story transport design](research/story-transport-design.md) and [DS-only state](research/ds-only-state.md): the inputs to the campaign planner.
- [Evidence guide](implementation/evidence-guide.md): every validation record, including the native Tata, Denadoro, Hero Medal, Bent Hilt, Melchior and prehistory controls.
- [Story chain](implementation/story-chain-validation.md) and [Tata returns](implementation/story-tata-transport-validation.md): the latest accepted story transport.
- [Campaign evidence map](../data/campaign_progression_map.json) and [character behavior matrix](../data/character_behavior_matrix.json).
- [Runtime harness](implementation/runtime-harness.md): owned emulator sessions for T2/T3 work.
- [Campaign work plan](../plans/archive/campaign-transport.md): the superseded per-scene protocol, kept for the records that cite it.
- [Open research questions](implementation/open-questions-and-experiments.md) and [deferred extensions](future/phases-and-architecture.md).

## Keeping documentation current

The task board owns task status; the project-status page explains that status to
readers. The roadmap owns priority. The mapping matrix and shipped profiles define
current write boundaries. Detailed reports own observations and qualifications;
`data/` and `schemas/` hold machine-readable evidence and contracts.

When a block finishes, update its report, task status and relevant overview.
Keep completed protocols and superseded research explicitly labeled. Do not
repeat an experiment narrative in the README or architecture guide. Preserve
stable evidence paths and immutable snapshots; date test counts and historical
claims so they cannot be mistaken for live results.
