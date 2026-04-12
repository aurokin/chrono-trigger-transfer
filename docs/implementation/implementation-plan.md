# Implementation Plan

This is the recommended work order for the coding agent.

## Repository shape recommendation

```text
saveconv/
  src/
    saveconv/
      core/
        blobs/
          checksums.py
          wrappers.py
          diff.py
        plans/
          conversion_plan.py
          patch_write.py
          report.py
          questions.py
        policies/
          capability_profiles.py
          mapping_policy.py
          mismatch_policy.py
          decisions.py
          resolution_policy.py
        sidecars/
          manifest.py
        validation/
          validators.py
        errors.py
      games/
        chrono_trigger/
          canonical/
            ir.py
            field_groups.py
          adapters/
            snes.py
            ds_raw.py
            ds_dsv.py
          planners/
            names.py
            resources.py
            party.py
            characters.py
            inventory.py
            progress.py
          writers/
            ds_slot_writer.py
            snes_slot_writer.py        # stub now, real work later
          directions/
            snes_to_ds.py
            ds_to_snes.py              # stub now, real work later
          registry.py
      cli.py
  tests/
    core/
    contract/
    games/
      chrono_trigger/
        adapters/
        planners/
        writers/
        directions/
    e2e/
  fixtures/
    chrono_trigger/
```

Use any language you want, but keep the module boundaries equivalent.

## Architectural rules

### Rule A — core vs game vs direction must stay separate
- `core/` owns bytes, diffs, wrappers, checksums, policies, plans, and reports.
- `games/chrono_trigger/adapters/` owns file-format parsing and serialization.
- `games/chrono_trigger/planners/` owns field-level mapping decisions.
- `games/chrono_trigger/writers/` owns target-native writes only.
- `games/chrono_trigger/directions/` only orchestrates the pipeline.

### Rule B — planners are per field group
Do not implement one giant converter function.

Each field group should have a planner that can be:
- unit-tested,
- disabled independently,
- reused by both directions.

### Rule C — target writers may only apply explicit writes
Writers should not infer new mapping decisions.

### Rule D — capability profiles gate write ownership
A target profile should declare which field groups are allowed for that target/version.

Examples:
- `chrono_trigger.ds.default`
- `chrono_trigger.ds.safe_v1`
- `chrono_trigger.snes.safe_v1`

For the current DS inventory expansion path, the merge contract itself is now
documented separately in
[inventory-merge-design.md](/home/auro/code/chrono_trigger_transfer/docs/implementation/inventory-merge-design.md).
That note now describes the planner boundary that the default
`chrono_trigger.ds.default` profile implements for template-aware inventory
writes.

## Work order

## P0 — establish the seams first

### Task P0.0 — repository and interface scaffolding
Implement:
- core conversion-plan model,
- capability-profile model,
- report model,
- adapter/planner/writer contracts,
- registry for Chrono Trigger directions.

This task prevents later reverse or multi-game work from forcing a rewrite.

### Task P0.1 — SNES raw parser
Implement:
- file-size validation,
- slot extraction,
- checksum validation / rewrite,
- name decoding,
- gold/save-count extraction,
- party extraction,
- Chrono Trigger IR emission.

### Task P0.2 — DS raw parser
Implement:
- header-marker validation,
- slot address math,
- slot checksum calculation,
- field accessors for:
  - names,
  - Epoch name,
  - party,
  - money,
  - save count,
- Chrono Trigger IR emission for confirmed fields.

### Task P0.3 — `.dsv` wrapper adapter
Implement:
- footer detection,
- unwrap to raw,
- rewrap from raw.

### Task P0.4 — field planner interfaces
Create one planner module per field group:
- names,
- resources,
- party,
- characters,
- inventory,
- progress.

Each planner should return either:
- explicit writes,
- explicit preserve decision,
- explicit warning / blocked reason.

## P1 — build the patching core

### Task P1.1 — Chrono Trigger canonical IR
Create typed structures for parsed Chrono Trigger meaning and native/source metadata.

### Task P1.2 — Conversion-plan generator
Create a separate planning step that says:
- which target offsets will be written,
- which values will be encoded,
- which warnings apply,
- which mappings are deferred,
- which capability rule allowed each write.

### Task P1.3 — Target-slot patchers
Implement target-native patchers:
- DS slot patcher now,
- SNES slot patcher stub now with the same contract.


### Task P1.3a — mismatch policy and decision engine
Implement:
- representability / loss classes,
- mismatch policy profiles (`strict`, `compatible`, `permissive`),
- decision-request model,
- applied-decision model,
- non-interactive decisions-file loading,
- interactive resolution hook for future human-facing flows.

This task is required so planners can be deterministic and auditable when features exist in one version but not the other.

### Task P1.4 — Target capability profiles
Create explicit profiles for:
- `chrono_trigger.ds.default`
- `chrono_trigger.ds.safe_v1`
- `chrono_trigger.snes.safe_v1` (mostly parse-only / no shipping direction yet)

These profiles are what future reverse work should expand rather than adding ad hoc conditionals.

## P2 — ship the SNES → DS MVP

### Task P2.1 — Enable v1 write set
Turn on:
- names,
- Epoch name,
- money,
- save count,
- party.

### Task P2.2 — CLI
Suggested CLI:

```text
ct-convert snes-to-ds   --snes input.srm   --snes-slot 1   --ds-template template.sav   --ds-slot 2   --out result.sav
```

Suggested optional flags:
- `--input-dsv`
- `--output-dsv`
- `--dry-run`
- `--json-report`
- `--no-party`
- `--no-names`
- `--policy strict|compatible|permissive`
- `--interactive`
- `--decision field_path=value`
- `--decisions-file decisions.json`

### Task P2.3 — Reports
Emit a machine-readable report describing:
- source slot,
- target slot,
- mapped fields,
- preserved fields,
- warnings,
- checksum status,
- wrapper status,
- write ownership by field planner.


The report must also include:
- assumptions applied automatically,
- preserved target-only features,
- source features dropped or downgraded,
- unresolved decision requests,
- explicit decisions supplied by the user or a decisions file.

## P3 — research tooling

### Task P3.1 — Save diff helper
Create a helper that compares two saves and reports:
- changed absolute offsets,
- changed slot-local offsets,
- changed field-group ownership when known.

### Task P3.2 — Controlled-fixture scripts
Create scripts or CLI modes for:
- dumping known fields,
- patching one field,
- recalculating checksums,
- converting `.dsv` ↔ raw,
- producing conversion plans without writing.

## P4 — reverse-ready Chrono Trigger expansion

Do not ship this before fixtures are ready, but make the scaffolding real from day one.

### Task P4.1 — DS → SNES orchestration
Add a second direction module that reuses:
- Chrono Trigger IR,
- field planners,
- reports,
- diff tooling,
- capability profiles.

### Task P4.2 — SNES target write audit
Before enabling reverse conversion, verify which SNES fields can be safely written from DS-confirmed data.

### Task P4.3 — roundtrip invariant tests
Add partial invariants such as:
- SNES → DS → SNES preserves names/resources for owned fields,
- DS → SNES → DS preserves names/resources for owned fields,
- disabled field groups remain unchanged in templates.

## P5 — future multi-game expansion

Only after Chrono Trigger is stable:
- add a game registry entry format,
- lift `core/` to fully game-agnostic utilities,
- add a second game under `games/<other_game>/...`,
- keep each game's native offsets, item dictionaries, and field planners isolated.

## Minimal end-to-end acceptance test

1. Load known-good SNES save.
2. Load known-good DS template.
3. Generate a conversion plan for names + gold + save count.
4. Review the planned writes.
5. Patch target slot.
6. Recompute target slot checksum.
7. Save output.
8. Re-open output with the parser.
9. Confirm target fields match expected values.
10. Confirm all preserved bytes remain identical.

## Nice-to-have but not required for v1

- GUI
- shipping reverse conversion
- shipping multi-game plugin support
- autosourcing item crosswalks from external databases


## Required mismatch-policy components

Add these reusable components at the core layer so future games do not reinvent them:

### `mismatch_policy.py`
Defines the classification vocabulary:
- `exact`
- `derived`
- `defaulted`
- `preserve_target`
- `lossy`
- `ambiguous`
- `blocked`

### `resolution_policy.py`
Defines unattended/interactive behavior such as:
- `on_ambiguous = ask | default | fail`
- `on_lossy = warn | fail`
- `sidecar = auto | off | required`

### `questions.py`
Builds a stable interactive prompt bundle from `decision_requests`.
The direction orchestrator should resolve these questions **before** any writer mutates bytes.

### `sidecars/manifest.py`
Owns the optional sidecar format for lossy or future reverse-friendly conversions.

## Planner contract refinement

A planner should now return a structured result containing:
- `writes`
- `preserve_regions`
- `issues`
- `decision_requests`
- `blocked_field_groups`
- `preserved_target_features`
- `sidecar_payload` (optional)

That contract is what makes ambiguity handling and lossy reporting testable at small-unit scope.
Conversion reports built from those plans should surface `outcome_summary`
first for operator-facing consumers, while retaining the lower-level planner
arrays as machine-readable diagnostics that users only inspect on demand.

## CLI/library requirements

Recommended additional flags:

```text
--on-ambiguous ask|default|fail
--on-lossy warn|fail
--sidecar auto|off|required
--decisions-file decisions.json
```

The library API should expose the same decision points without requiring CLI parsing.
