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
- [October 15 continuation checkpoint](../plans/resume-handoff-20261015.md): current closed runtime frontiers, retained failures and the next acceptance work.
- [Completion execution ledger](../plans/project-completion.md): shared-campaign work remaining and the active native summit block.
- [Campaign evidence map](../data/campaign_progression_map.json): observed boundaries versus proposed later research.
- [Character behavior matrix](../data/character_behavior_matrix.json): remaining families and measurable experiments.
- [Evidence guide](implementation/evidence-guide.md): runtime reports, machine-readable results and completed protocols.
- [Nine-hop story chain](implementation/story-chain-validation.md): the resumed SNES-first progression through Zombor, source ancestry and retained failures.
- [Native Tata controls](implementation/native-tata-validation.md): paired native `5A` → `5D` world saves and exact reload contracts.
- [Native DS Denadoro summit](implementation/native-denadoro-summit-ds-validation.md): ordinary `60` award, one world save and two exact mapped fresh loads; transport remains pending.
- [Native SNES Denadoro summit](implementation/native-denadoro-summit-snes-validation.md): paired native award/save and strict ten-region fresh reload, with checksum-tail accounting.
- [Native DS summit revisit](implementation/native-denadoro-summit-ds-consumer-validation.md): completed chamber and sword-area non-repeat, native wind return and retained prompt-navigation failure.
- [Native SNES summit revisit](implementation/native-denadoro-summit-snes-consumer-validation.md): completed chamber, former sword area and ordinary wind return; ascent changes and guard failures retained.
- [Native DS Hilt postvisit Save33](implementation/native-hilt-postvisit-ds-validation.md): ordinary selected-slot save and source-specific fresh reload, with the strict eight-byte character negative retained; Frog dialogue and converted families remain unqualified.
- [Native DS Melchior examination](implementation/native-melchior-examination-ds-validation.md): story 69 to 6C, normal Save34 and source-specific fresh reload; strict cleanup failure retained and post-load consumer pending.
- [Native DS post-load Melchior](implementation/native-melchior-postload-ds-validation.md): different response, declined shop, normal Save35 and source-specific fresh load; strict character-byte negative retained.
- [Native SNES festival and Ayla](implementation/native-prehistory-ayla-snes-validation.md): Dreamstone, Gate Key loss, recruitment, ordinary world Save38 and strict ten-region fresh load; converted continuation remains open.
- [Separate summit return contract](research/story-summit-return-contract.md): implemented strict sidecar-backed `5D/60/5D` unit; converted gameplay remains pending.
- [DS world flag read classification](implementation/ds-world-mode-read-validation.md): exact `00/02` reads, fresh static/working observation and unchanged write boundaries.
- [Tata actual returns](implementation/story-tata-transport-validation.md): both orders, immediate saves/reloads and three reachable consumers; original `086` gate remains open.
- [Tata counter-tail plan](research/story-tata-counter-plan.md): ancestry/event guards, original gate and bounded receiving-scope amendment.
- [Live world-exit routing](implementation/live-world-navigation-validation.md): validated native flags, exact selected matcher and stopped SNES/DS world `1F1` checks.
- [Native DS world entries](implementation/ds-world-exit-native-validation.md): original-source `1F0` and `1F2` entrance/return controls, complete native tables and retained walking-model refusal.
- [DS world reader qualification](implementation/ds-world-exit-reader-validation.md): integrated reader with two qualified native entrances and returns; other entrances remain unverified.
- [Runtime harness](implementation/runtime-harness.md): owned emulator sessions for new gameplay evidence, with or without computer use.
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
