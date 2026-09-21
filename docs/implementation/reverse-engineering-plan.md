# Reverse-Engineering Plan

> **Historical plan.** The active work order is the
> [implementation plan](implementation-plan.md). Status/MP discovery assumptions
> below were superseded by [runtime mapping corrections](runtime-mapping-corrections.md):
> max/current MP are `+0x0C/+0x0E`, level is `u8 +0x19`, and accuracy/evasion
> offsets are now identified. Retain these older plans as rationale and methods,
> not current mapping authority. EXP remains preserved pending reassessment.

This note turns the current archive, open questions, and tooling into one
concrete reverse-engineering program.

Use [reverse-engineering-scoreboard.md](reverse-engineering-scoreboard.md)
as the live Phase 0 tracker for field-family state, archive usefulness, and the
current controlled-fixture queue.

Use [archive-corpus-summary.md](archive-corpus-summary.md)
as the repo-owned aggregate output for Phase 1 archive tooling passes.

The repo already has scattered evidence, partial field promotion, and stable
inspection tooling. What it does not yet have is a disciplined attempt to close
the remaining semantic gaps with explicit hypotheses, experiment families, and
promotion gates.

## Scope

This plan covers reverse-engineering work for Chrono Trigger save semantics that
still block:

- wider safe SNES -> DS writes
- a minimal DS -> SNES conversion MVP
- stronger bidirectional reporting around preserved, blocked, and lossy fields

It applies to both source formats, but the immediate emphasis is the unresolved
DS side because that is where the remaining semantic gaps cluster today.

## Current Posture

The project already has:

- stable SNES and DS inspection/snapshot workflows
- a normalized local evidence archive under `local-data/agent-ingest/claude-findings/`
- repo-owned validation boundaries for DS status work and DS progress work
- a shipped SNES -> DS converter with explicit preserve-target boundaries

The current problem is not lack of raw data. It is lack of a disciplined
program for turning archive evidence into confirmed semantics or explicit
long-term preserves.

## Goals

1. Close or freeze the remaining high-value DS unknowns with evidence-backed decisions.
2. Distinguish read-safe discoveries from write-safe ownership.
3. Build the evidence needed for a minimal DS -> SNES write surface.
4. Stop treating "more save files" as progress unless they answer a named question.

## Non-Goals

- broad speculative byte hunting without a field family or hypothesis
- widening write ownership directly from uncontrolled public fixtures
- implementing DS -> SNES before the minimum reverse semantics are classified
- treating planning signals like progression bands as direct write ownership

## Source Of Truth

The active reverse-engineering inputs for this plan are:

- `docs/implementation/open-questions-and-experiments.md`
- `docs/implementation/status-block-validation.md`
- `docs/implementation/progress-validation.md`
- `docs/implementation/real-save-validation.md`
- `local-data/README.md`
- `local-data/agent-ingest/claude-findings/archive-usage-plan.md`
- `local-data/agent-ingest/claude-findings/ct-011-ct-012-corpus-matrix.md`
- `local-data/agent-ingest/claude-findings/ct-011-mp-candidate-hunt.md`
- `local-data/agent-ingest/claude-findings/ct-012-story-hotspots.md`
- `local-data/agent-ingest/claude-findings/ds-stat-block-analysis.md`
- `local-data/agent-ingest/claude-findings/ds-location-analysis.md`
- `local-data/agent-ingest/claude-findings/ds-binary-diff-summary.md`

Repo-owned docs remain the shipping truth. The `local-data` archive is evidence,
not contract, until findings are promoted.

## Working Rules

- Start with one named question, not one blob of bytes.
- Exhaust the current archive before asking for new fixtures.
- Promote read-side findings before write-side findings when confidence differs.
- Preserve target bytes when semantics are still ambiguous.
- Record dead-end hypotheses explicitly so the same byte ranges are not re-litigated.
- For reverse-direction work, always classify whether a field is:
  - shared with SNES
  - DS-only
  - unknown-equivalent
  - likely lossy

## Field Buckets

Every open field family should live in exactly one bucket at any given time:

- `confirmed`: offset and semantics are strong enough for repo-owned documentation
- `candidate`: plausible mapping exists, but controlled evidence is still missing
- `unknown`: no candidate is strong enough to guide writes

Those buckets should be tracked per family, not per note.

## Active Streams

## Stream A: DS Status Gaps

Questions:

- Where is current MP in the DS character block?
- Is EXP ever safe to own, or should it be frozen as preserve-target?
- What are bytes `+0x16/+0x17` and `+0x48/+0x49`?

Primary inputs:

- `docs/implementation/status-block-validation.md`
- `local-data/agent-ingest/claude-findings/ct-011-mp-candidate-hunt.md`
- `local-data/agent-ingest/claude-findings/ds-stat-block-analysis.md`
- `local-data/agent-ingest/claude-findings/ct-011-ct-012-corpus-matrix.md`

Expected outputs:

- one explicit MP disposition: confirmed field or no viable candidate
- one explicit EXP disposition: promote, preserve long-term, or require stronger model
- one explicit disposition for the unexplained stat-adjacent bytes

## Stream B: DS Progression Gaps

Questions:

- Can map/location writes ever be separated safely from era/story semantics?
- Is `0x204A` usable as a stable era/world field?
- Where are the story/event-heavy regions that matter for portability?

Primary inputs:

- `docs/implementation/progress-validation.md`
- `local-data/agent-ingest/claude-findings/ds-location-analysis.md`
- `local-data/agent-ingest/claude-findings/ct-012-story-hotspots.md`
- `local-data/agent-ingest/claude-findings/ct-011-ct-012-corpus-matrix.md`
- compare artifacts under `local-data/agent-ingest/claude-findings/saves/`

Expected outputs:

- one explicit era/world disposition
- one narrower story/event hotspot note
- one clear boundary between read-safe progress extraction and write-safe ownership

## Stream C: DS Metadata Hygiene

Questions:

- What are the exact DS name-buffer padding and termination rules?
- What do adjacent metadata bytes near party/resources mean?
- Which bytes are stable metadata versus noise from wrappers, mirrors, or save timing?

Primary inputs:

- `docs/implementation/open-questions-and-experiments.md`
- `local-data/agent-ingest/claude-findings/ds-binary-diff-summary.md`
- controlled save pairs under `local-data/saves/chrono-trigger-ds/`

Expected outputs:

- one verified name-buffer note
- one note on party/resource-adjacent metadata
- fewer "changed but unexplained" bytes in fixture diffs

## Stream D: Reverse Representability

Questions:

- Which DS-only systems can never map directly to SNES?
- Which DS semantics should be `lossy`, `blocked`, or sidecar-backed in reverse mode?
- Which reverse fields are worth implementing first?

Primary inputs:

- `docs/future/ds-to-snes-plan.md`
- `docs/implementation/open-questions-and-experiments.md`
- DS corpus notes describing extra-content or postgame state

Expected outputs:

- one DS -> SNES representability table
- one minimal reverse write set
- one explicit list of DS-only concepts that should stop consuming reverse-engineering time

## Execution Phases

## Phase 0: Archive Triage

Goal:
- turn the current archive into an active scoreboard instead of a pile of notes

Deliverables:

- one maintained question tracker with `confirmed/candidate/unknown`
- one disposition per archive note: active, supporting, or archival-only
- one shortlist of fixtures and compare pairs that still matter
- one repo-owned corpus summary note refreshed from the fixture indexer and DS
  summarizers

Exit criteria:

- every open question points at a current evidence note and one next action

## Phase 1: Archive-Only Hypothesis Testing

Goal:
- answer as much as possible without collecting new fixtures

Method:

1. extract the live hypotheses from the current notes
2. test those hypotheses against the normalized corpus
3. refresh the repo-owned corpus summary from the current archive tooling output
4. record dead ends as explicit negative findings

Exit criteria:

- each stream has either a promoted finding or a precise controlled-fixture request

## Phase 2: Controlled Fixture Families

Goal:
- gather only the smallest set of new fixtures needed to close archive-exhausted questions

Initial fixture families:

- `status-mp`
- `status-exp`
- `progress-map-vs-story`
- `names-padding`
- `party-region-metadata`

Rules:

- change exactly one variable between before and after
- save in the same slot
- preserve raw files, inspect snapshots, and compare artifacts together
- reject contaminated pairs as evidence for ownership

Exit criteria:

- at least one clean pair exists for each unresolved high-priority family

## Phase 3: Promotion

Goal:
- promote findings into repo-owned truth without widening beyond the evidence

Promotion targets:

- `data/confirmed_ds_offsets.json`
- adapter/planner code when read-side extraction is justified
- tests for parse, planner, and byte-preservation behavior
- validation notes under `docs/implementation/`

Exit criteria:

- promoted findings have docs, tests, and machine-readable representation

## Phase 4: Reverse MVP Readiness

Goal:
- define the smallest DS -> SNES surface that can be implemented honestly

Candidate first reverse write set:

- character names
- Epoch name
- gold
- save count
- active party

Everything else must be explicitly classified as `preserve_target`, `blocked`,
or `lossy` before implementation starts.

Exit criteria:

- reverse MVP write set is documented
- required preserved/lossy groups are listed
- remaining unknowns are not on the critical path for the first reverse build

## Experiment Families

## Family F1: `status-mp`

Purpose:
- isolate the DS current-MP field

Method:

1. create a pair where only one character's MP changes
2. hold level, HP, equipment, map, party, and story state steady
3. diff the whole 96-byte block and all remaining non-owned `u16` candidates

Success:

- one field or mirrored pair tracks the MP-only change reproducibly

## Family F2: `status-exp`

Purpose:
- separate EXP from level and other stat churn

Method:

1. capture a before save
2. gain EXP without leveling if possible
3. capture an after save
4. then capture a separate level-up pair

Success:

- EXP candidate movement is distinguishable from level and HP mirrors

## Family F3: `progress-map-vs-story`

Purpose:
- separate location bytes from story/event bytes

Method:

1. save on adjacent maps without advancing story
2. save after exactly one story trigger with map and party held as stable as possible
3. compare the changed ranges across both pairs

Success:

- one narrower hotspot set for map/position versus story/event changes

## Family F4: `names-padding`

Purpose:
- close DS name-buffer write semantics

Method:

1. change one name only
2. test short, exact-length, and shorter-than-before payloads
3. diff the full 16-byte stride

Success:

- payload width, termination behavior, and preserved tail bytes are documented

## Family F5: `party-region-metadata`

Purpose:
- classify bytes adjacent to the confirmed party/resource region

Method:

1. change party only when possible
2. hold timer noise to the smallest possible window
3. compare repeated pairs from the same slot

Success:

- unknown adjacent bytes are narrowed into timer-related, metadata-related, or still unexplained groups

## Promotion Gate

No field graduates from `preserve` to `write` until all of these are true:

1. a candidate offset or mapping exists
2. the behavior is reproduced on a controlled fixture
3. an automated test exists
4. the finding is documented in repo-owned docs

Separate rule:

- a field may graduate from `unknown` to read-side extraction before it is write-safe

## Deliverables By Stream

Every stream should leave behind:

- one repo-owned summary note
- any updated machine-readable offsets or models
- a minimal test delta proving the promoted boundary
- a short "not proven" section listing what still stays preserved

## Definition Of Done

This reverse-engineering program counts as successful when:

- the archive has been exhausted against named questions
- each remaining high-value unknown has either a controlled fixture family or an explicit freeze decision
- progress, status, and metadata gaps have repo-owned disposition notes
- the minimal DS -> SNES MVP surface is documented with honest blocked/lossy handling

At that point, implementation work can start from an evidence-backed reverse
surface instead of from another broad byte-hunting pass.
