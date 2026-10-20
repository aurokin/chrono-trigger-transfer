# Implementation contracts

This page defines the architecture and how to extend it. For completed work and
next priorities, read [project status](../overview/project-status.md) and the
[milestones](../../plans/project-completion.md); dated experiments are in the
[evidence guide](evidence-guide.md).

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

The direction APIs `build_plan_from_bytes` and `execute_conversion` share the same
planning pipeline, including campaign guards, restoration and displaced gear.
Reverse campaign planning requires `target_bytes` and `target_slot`; IR-only
campaign planning requires native source/template slot buffers and refuses when
they are absent. Source-only reverse reports remain available for player profiles.

## Invariants

- Patch exactly one selected destination slot. Preserve other slots, unowned
  selected-slot bytes, headers, tails and wrapper metadata.
- Apply only explicit accepted plan writes. Writers do not infer mappings or
  choose policy. Rejection must not leave a partial conversion output.
- Story, location, keys and party availability move as a whole only under the
  campaign profiles (the defaults); the other experimental profiles own narrow
  recorded checkpoints. Under the `*.default` profiles they stay with the target,
  and party writes reorder the same unique active members only.
- Transfer coupled character/tech state coherently. Story-carrying profiles
  additionally require their complete player-state plan.
- Ordinary inventory follows the selected profile's policy. Exact ordinary
  counts do not establish portable key/event history.
- Unknown bytes remain unknown. A new fingerprint reference requires evidence;
  a troublesome byte must not be masked merely to admit a fixture.

The [mapping matrix](../overview/mapping-matrix.md),
[inventory contract](inventory-merge-design.md),
[mismatch policy](mismatch-policy.md) and
[round-trip invariants](roundtrip-invariants.md) contain the field-specific rules.

## Promote one supported behavior at a time

1. State the intended behavior and the question that would show it works, with
   what stays outside it.
2. Establish meanings from both ROMs (writers and readers) and native saves.
   Account for coupled keys, events, roster, locations and effective stat caches.
3. Add only the supported map/profile/planner writes. Keep adapters, planners,
   writers and direction orchestration separate; avoid speculative abstractions.
4. Test meaningful mappings, failure paths, checksums and preservation outside
   independently declared allowed regions (T0). Check the corpus differential and
   load smoke (T1/T2) and review the operator report.
5. Play the behavior where it affects play (T3): normal saving, fresh-process
   reload and, for repeated transport, actual game-written returns.
6. Publish the achieved scope and limits, then update status. A failed runtime
   step remains failed even if offline checks pass.

The [process](../../plans/process.md) defines the tiers; the
[playthrough guide](playthrough-guide.md) and [runtime harness](runtime-harness.md)
cover play, and the [reload checker](runtime-reload-validation.md) reproduces byte
comparisons offline. Template ranking and parser agreement do not substitute for
these steps.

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
