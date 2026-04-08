# DS to SNES Future-Phase Plan

This file does **not** change the current MVP target. It describes how to add **Chrono Trigger DS → Chrono Trigger SNES** later without redesigning the whole codebase.

## Why reverse conversion needs its own spec

DS → SNES is not just the forward converter run backward.

Reasons:
- the DS version has DS-only content and state,
- the DS layout is only partially mapped,
- some DS values may not fit cleanly into SNES storage or semantics,
- reverse conversion must decide what to drop, clamp, or preserve in a user-visible way.

So reverse conversion needs:
- a direction-specific planner,
- representability rules,
- stricter reporting.

## Reverse-conversion goal

Allow a player to take a **supported subset** of Chrono Trigger DS save state and continue on **Chrono Trigger SNES** using a valid SNES slot.

## Reverse-conversion strategy

Use **DS semantic decode + SNES target patching**.

### Inputs
- DS raw `.sav` or `.dsv`
- source DS slot index
- SNES template or target `.srm`
- target SNES slot index

### Output
- SNES `.srm` with exactly one slot patched and checksums repaired

## Reverse pipeline

### Step 1 — parse DS container
- unwrap `.dsv` if needed
- validate DS container
- extract source slot

### Step 2 — decode DS slot into semantic model
Only decode fields with explicit confidence.

### Step 3 — build SNES write plan
The planner must classify each candidate field:
- `exact`
- `derived`
- `defaulted`
- `preserve_target`
- `lossy`
- `ambiguous`
- `blocked`

### Step 4 — patch exactly one SNES slot
Write only owned fields.

### Step 5 — repair SNES checksum table
Only touch target slot checksum entries.

### Step 6 — produce conversion report
Required in reverse mode because loss is more likely.

## Recommended reverse-mode policy levels

### `strict`
Fail if any requested field is lossy, ambiguous, or blocked.

### `compatible`
Write only `exact`, `derived`, `defaulted`, or `preserve_target` outcomes and skip everything else with warnings.

### `permissive`
Allow clamped or downgraded fields with explicit warnings.

Default recommendation for first reverse phase: `compatible`.

## First fields likely safe for DS → SNES

These are the best initial candidates once DS decode is verified:
- character names
- Epoch name
- gold
- save count
- active party

These mirror the forward MVP and keep the reverse phase narrow.

## Fields likely unsafe in early reverse mode

Do not enable these until proven:
- DS-only extras / Arena / Lost Sanctum / Dimensional Vortex progress
- DS stat blocks beyond clearly verified fields
- precise location / map / coordinates
- story flags not proven equivalent on SNES
- inventory/equipment without a confirmed DS↔SNES crosswalk

## Reverse-mode loss classification examples

| Semantic field | SNES support | Expected class |
|---|---|---|
| Character names | yes | `derived` |
| Epoch name | yes | `derived` |
| Gold | yes | `exact` or `lossy` if clamped |
| Active party | yes | `exact` once roster IDs are verified |
| Arena state | no | `lossy` |
| Lost Sanctum progress | no | `lossy` |
| Unknown DS stat bytes | unknown | `blocked` |
| SNES target-template bytes with no DS equivalent | preserve target bytes | `preserve_target` |

## Reverse-specific acceptance criteria

A reverse build counts as minimally useful when:
1. It parses a DS slot and emits a semantic model.
2. It can dry-run a DS → SNES plan without writing.
3. It can patch names + gold + save count into one SNES slot.
4. It repairs SNES checksums correctly.
5. It emits warnings for every skipped field.
6. It never silently invents SNES values for DS-only concepts.

## Reverse-specific tests

### Unit tests
- DS field decode for supported reverse fields
- SNES name encode
- SNES checksum repair
- reverse loss classifier

### Integration tests
- DS slot -> semantic model
- semantic model -> SNES patch plan
- patch plan -> SNES slot output

### Byte-diff tests
- only target SNES slot bytes change
- only target checksum entries change
- non-target SNES bytes remain unchanged

### Policy tests
- `strict` rejects lossy writes
- `compatible` skips unsupported writes
- `permissive` allows clamped values with warnings

## Required code hooks to add now, before reverse phase begins

To avoid a later refactor, the current Chrono Trigger implementation should add:
- a direction-neutral semantic model,
- a serializable patch-plan type,
- shared mismatch-policy outcome types,
- a game registry shell,
- separate planner/applier modules per direction.

## Recommendation for current implementation

Even though DS → SNES is not in the MVP, the code agent should avoid naming that assumes one-way flow.

Prefer names like:
- `semantic_save`
- `direction_planner`
- `patch_applier`
- `target_container`

Avoid names like:
- `forward_converter`
- `ds_writer` as the main abstraction
- `source_ir` for the only canonical model

That naming discipline will materially reduce future rewrite cost.


## Reverse-phase mismatch policy

Reverse mode will encounter more source-only DS fields than forward mode.

Therefore DS → SNES must use the shared mismatch policy and must be able to:
- drop DS-only source features with explicit warnings,
- require a user decision for materially ambiguous downgrades,
- clamp/truncate only when the active policy allows it,
- preserve target template bytes whenever preservation is safer than invention.
