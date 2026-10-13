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

- [Task board](../plans/task-board.yaml): canonical task status and acceptance criteria.
- [Campaign work plan](../plans/campaign-transport.md): reusable acceptance protocol and work-block links.
- [Completion execution ledger](../plans/project-completion.md): shared-campaign work remaining and the active native summit block.
- [October 12 continuation handoff](../plans/resume-handoff-20261012.md): current summit reward/field, native Hilt Item and SNES gate checkpoints, with original failures and unfinished acceptance retained.
- [Campaign evidence map](../data/campaign_progression_map.json): observed boundaries versus proposed later research.
- [Character behavior matrix](../data/character_behavior_matrix.json): remaining families and measurable experiments.
- [Marle Silver Earring observation](implementation/native-marle-silver-observation.md): native, both direct converted and both actual-return gear/healing cycles complete normal saves and fresh reloads. Growth, Gold Earring, caps and other wearers remain open.
- [Evidence guide](implementation/evidence-guide.md): runtime reports, machine-readable results and completed protocols.
- [Nine-hop story chain](implementation/story-chain-validation.md): the resumed SNES-first progression through Zombor, source ancestry and retained failures.
- [Native Tata controls](implementation/native-tata-validation.md): paired native `5A` → `5D` world saves and exact reload contracts.
- [Native DS Denadoro summit](implementation/native-denadoro-summit-ds-validation.md): ordinary `60` award, one world save and two exact mapped fresh loads; transport remains pending.
- [Native SNES Denadoro summit](implementation/native-denadoro-summit-snes-validation.md): paired native award/save and strict ten-region fresh reload, with checksum-tail accounting.
- [Native DS summit revisit](implementation/native-denadoro-summit-ds-consumer-validation.md): completed chamber and sword-area non-repeat, native wind return and retained prompt-navigation failure.
- [Native SNES summit revisit](implementation/native-denadoro-summit-snes-consumer-validation.md): completed chamber, former sword area and ordinary wind return; ascent changes and guard failures retained.
- [Native SNES Bent Hilt control](implementation/native-bent-hilt-snes-validation.md): award, Save32/fresh reload, Frog no-repeat, ordinary world return and Save33/exact reload; DS/converted work and protocol qualifications remain open.
- [Native DS Bent Hilt control](implementation/native-bent-hilt-ds-validation.md): award, normal world Save32 and source-specific fresh reload; strict failures retained, Frog/Save33 and converted acceptance open.
- [Native SNES Melchior examination](implementation/native-melchior-examination-snes-validation.md): observed `69 → 6C`, ordinary world Save34 and fresh-process reload of ten persisted regions; DS, no-repeat, repair and converted acceptance remain open.
- [Native Hero Medal controls](implementation/native-hero-medal-validation.md): paired `60 → 66` awards, world saves, fresh reloads and Tata no-repeat consumers; converted transport remains open.
- [Separate summit return contract](research/story-summit-return-contract.md): implemented strict sidecar-backed `5D/60/5D` unit; converted gameplay remains pending.
- [Separate Hero Medal return contract](research/story-hero-medal-return-contract.md): implemented exact sidecar-backed `60/66/60` roles and refusal boundaries; converted gameplay remains pending.
- [Post-Hilt boundary candidates](research/post-hilt-boundary-candidates.md): separate examination and repair paths, corrected DS removal-opcode width and remaining native controls; static research only.
- [Converted summit source names](research/converted-summit-source-names.md): exact blank Crono and shortened Lucca ancestry, with bounded recipient-identification requirements.
- [DS world flag read classification](implementation/ds-world-mode-read-validation.md): exact `00/02` reads, fresh static/working observation and unchanged write boundaries.
- [Tata actual returns](implementation/story-tata-transport-validation.md): both orders, immediate saves/reloads and three reachable consumers; original `086` gate remains open.
- [Tata counter-tail plan](research/story-tata-counter-plan.md): ancestry/event guards, original gate and bounded receiving-scope amendment.
- [Live world-exit routing](implementation/live-world-navigation-validation.md): validated native flags, exact selected matcher and stopped SNES/DS world `1F1` checks.
- [Native DS world entries](implementation/ds-world-exit-native-validation.md): original-source `1F0` and `1F2` entrance/return controls, complete native tables and retained walking-model refusal.
- [DS world reader qualification](implementation/ds-world-exit-reader-validation.md): integrated reader with two qualified native entrances and returns; other entrances remain unverified.
- [Runtime harness](implementation/runtime-harness.md): owned emulator sessions for new gameplay evidence, with or without computer use.
- [Native DS walk level](implementation/ds-native-walk-level-validation.md): native retained-level getter, guarded live reads and remaining movement-model limits.
- [Open research questions](implementation/open-questions-and-experiments.md): unresolved meanings and dependencies.
- [Deferred extensions](future/phases-and-architecture.md): work outside the active SNES ↔ DS goal.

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
