# Implementation contracts

This page defines the architecture and how to extend it. For completed work and
next priorities, read [project status](../overview/project-status.md) and the
[roadmap](../overview/roadmap.md). The [task board](../../plans/task-board.yaml)
is the completion ledger; dated experiments are in the [evidence guide](evidence-guide.md).

## Module responsibilities

| Layer | Responsibility | Source |
|---|---|---|
| Core | Plans, policy resolution, reports and byte utilities | [core/](../../src/saveconv/core/) |
| Adapters | Parse native formats into a direction-neutral IR, retaining confidence and opaque state | [adapters/](../../src/saveconv/games/chrono_trigger/adapters/) |
| Planners | Produce explicit writes, preserves, assumptions, losses and issues by field group | [planners/](../../src/saveconv/games/chrono_trigger/planners/) |
| Capability profiles | Declare which groups and guarded experiments may own writes | [profiles](../../src/saveconv/core/policies/capability_profiles.py) |
| Writers | Apply resolved plan writes and the selected checksum to the template | [writers/](../../src/saveconv/games/chrono_trigger/writers/) |
| Directions | Orchestrate parsing, planning, policy, writing and reporting | [directions/](../../src/saveconv/games/chrono_trigger/directions/) |

Keep portable meaning in the [canonical IR](../reference/canonical-ir.md), native
layout facts in adapter metadata, and conversion decisions in plans/reports.
A decoded field is not automatically writable. Game-specific mappings belong
under `games/chrono_trigger/`, not in generic byte utilities.

## Invariants

- Patch exactly one selected destination slot. Preserve other slots, unowned
  selected-slot bytes, headers, tails and wrapper metadata.
- Apply only explicit accepted plan writes. Writers do not infer mappings or
  choose policy. Rejection must not leave a partial conversion output.
- Default story, location, keys and party availability remain target-owned.
  Default party writes reorder the same unique active members only.
- Transfer coupled character/tech state coherently. Experimental progression
  and history profiles additionally require their complete player-state plan.
- Ordinary inventory follows the selected profile's policy. Exact ordinary
  counts do not establish portable key/event history.
- Unknown bytes remain unknown. A new fingerprint reference requires evidence;
  a troublesome byte must not be masked merely to admit a fixture.

The [mapping matrix](../overview/mapping-matrix.md),
[inventory contract](inventory-merge-design.md),
[mismatch policy](mismatch-policy.md) and
[round-trip invariants](roundtrip-invariants.md) contain the field-specific rules.

## Promote one supported behavior at a time

1. Define the intended behavior and a bounded acceptance scenario. Record what
   remains outside it and obtain native controls with known ancestry.
2. Establish meanings using producers/consumers and controlled differences.
   Account for coupled keys, events, roster, locations and effective stat caches.
3. Independently review the ownership assumption before implementing a costly
   new boundary. Keep rejected hypotheses and raw evidence locally.
4. Add only the supported map/profile/planner writes. Keep adapters, planners,
   writers and direction orchestration separate; avoid speculative abstractions.
5. Test meaningful mappings, failure paths, checksums and preservation outside
   independently declared allowed regions. Review the operator report too.
6. Perform the relevant native and converted gameplay checks, including normal
   saving, fresh-process reload and actual game-written return ancestry.
7. Publish the achieved scope and limitations, then update status and acceptance
   criteria. A failed runtime step remains failed even if offline checks pass.

The [campaign protocol](../../plans/archive/campaign-transport.md#gate-for-every-new-progression-family)
expands the gameplay gate. The [runtime method](retroarch-runtime-validation.md)
and [reload checker](runtime-reload-validation.md) separate observation from
reproducible byte comparison. Template ranking and parser agreement do not
substitute for these steps.

## Verification and delivery

Follow the [test plan](test-plan.md) for lint, types, complexity, coverage and
installed-package checks. New runtime claims require observed behavior in addition
to tests. Record exact versions, hashes, slots, profiles, ancestry and expected
differences; never reconstruct missing runtime bytes from a save.

Preserve original evidence. Keep saves, ROMs, emulator states, tool binaries and
reference clones under ignored [local-data/](../../local-data/README.md); publish
only curated metadata and non-infringing findings. Refactor where a boundary
obstructs concrete work. Generalized multi-game/plugin architecture remains
outside this project's active scope.
