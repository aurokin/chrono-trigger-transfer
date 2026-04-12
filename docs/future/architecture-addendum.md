# Future-Phase Architecture Addendum

This addendum answers two forward-looking questions:

1. Can the current design grow into **DS → SNES** conversion?
2. Can the codebase grow into **other games** without becoming a monolith?

## Executive answer

### DS → SNES
**Partially yes, but not fully yet.**

The current folder already has good primitives for reverse conversion:
- format adapters,
- a game-level IR,
- explicit patch planning,
- parser/writer separation,
- byte-preservation tests.

However, the current spec is still biased toward **SNES → DS** in these ways:
- the shipping task board and examples still prioritize SNES → DS first,
- the only release gate defined today is the default SNES → DS migration path,
- the scope document explicitly marks reverse conversion as out of scope,
- reverse-direction planners and reports are still future work even though the shared mismatch policy now exists.

So the answer is: **the current design is a strong base, but not yet a complete reverse-conversion spec.**

### Other games
**Yes in spirit, but only if the project introduces one more layer above the current Chrono Trigger modules.**

Right now the spec is intentionally single-game. That is good for delivery speed, but it means multi-game support is not yet formalized.

The safest evolution path is:
- keep the implementation **Chrono Trigger-first**,
- but standardize a small set of **core interfaces** now,
- so future games plug into those interfaces instead of reusing Chrono Trigger internals directly.

## What the current pack already gets right

The existing handoff already supports small, testable, debuggable units in these ways:

1. **Parser and writer are separated.**
   That makes format bugs easier to isolate.
2. **Patch planning is explicit.**
   That makes ownership and byte diffs auditable.
3. **Wrapper handling is isolated.**
   `.dsv` handling is not mixed into raw save logic.
4. **Checksums are isolated.**
   That makes debugging corruption much easier.
5. **Unknown bytes are preserved by default.**
   That is the right discipline for reverse engineering.
6. **Tests are organized by layer.**
   Unit, golden-fixture, byte-diff, and emulator tests are already called out.

Those are all good foundations for future phases.

## What is missing for future phases

To safely support both reverse direction and additional games, add these missing architectural rules.

## Rule A — separate four concerns

Never let one module own more than one of these:

1. **container format**
   - raw SNES SRAM
   - raw DS save
   - DeSmuME wrapper
2. **slot codec**
   - decode a slot into semantic fields
   - encode confirmed fields back into a slot
3. **direction policy**
   - SNES → DS mapping rules
   - DS → SNES mapping rules
4. **game registration**
   - Chrono Trigger today
   - other games later

This is the key step that makes extension manageable.

## Rule B — use a direction-neutral semantic model

The current IR is close, but future phases should treat it as a **semantic save model**, not a source-specific dump.

That means the model should be valid regardless of source:
- parsed from SNES,
- parsed from DS,
- or constructed during a future migration step.

Recommended split:

```text
DecodedSave
  meta
  semantic_fields
  field_confidence
  provenance
  opaque_regions
```

Where:
- `semantic_fields` holds game concepts like names, party, gold, inventory, progress
- `field_confidence` tracks confidence separately from values
- `provenance` says where each field came from
- `opaque_regions` keeps raw blocks that were not decoded

Do **not** make the IR equal to either SNES layout or DS layout.

## Rule C — every direction needs its own planner

A reverse converter must not be implemented by “reusing the forward mapper backwards.”

Instead define:

```text
DirectionPlanner
  build_plan(source_decoded_save, target_container, policy) -> PatchPlan
```

Example planners:
- `chrono_trigger.snes_to_ds.Planner`
- `chrono_trigger.ds_to_snes.Planner`

Each planner owns:
- mismatch-policy classification,
- clamps,
- lossy conversions,
- warnings,
- target-specific exclusions.

## Rule D — model mismatch outcomes explicitly

DS → SNES will inevitably encounter DS-only concepts that have no SNES equivalent.

Every field in a patch plan should be classified as one of:
- `exact`
- `derived`
- `defaulted`
- `preserve_target`
- `lossy`
- `ambiguous`
- `blocked`

Examples:
- character names: usually `derived`
- gold: likely `exact` or `lossy` if clamped
- DS-only extras: `lossy`
- partially mapped stat fields: `blocked`

This prevents silent truncation.

## Rule E — game plugins should be thin

When other games arrive, do **not** create one giant generic RPG model.

Instead define a small core plus per-game plugins.

Recommended layering:

```text
src/
  core/
    bytes/
    diff/
    reports/
    validation/
    interfaces/
  games/
    chrono_trigger/
      formats/
      model/
      directions/
      registry.py
    final_fantasy_iv/
      ...
    dragon_quest_v/
      ...
```

The core should know nothing about Chrono Trigger item IDs, party IDs, or offsets.

The Chrono Trigger plugin should register:
- known formats,
- known wrappers,
- direction planners,
- checksum strategies,
- CLI subcommands.

## Rule F — template patching and blank synthesis are separate modes

For Chrono Trigger DS, template patching is the correct first mode.

Future games or future directions may support two distinct target modes:
- `patch-existing-template`
- `synthesize-new-target-slot`

Do not blur those together.

A writer must declare which modes it supports.

## Recommended repository shape for future phases

```text
save_migrator/
  src/
    core/
      interfaces/
        container_adapter.py
        slot_codec.py
        direction_planner.py
        patch_applier.py
        checksum.py
        wrapper.py
      reports/
        diff_report.py
        validation_report.py
      diff/
        byte_diff.py
      validation/
        guards.py
      errors.py

    games/
      chrono_trigger/
        registry.py
        model/
          decoded_save.py
          field_confidence.py
          patch_plan.py
        formats/
          snes/
            container.py
            slot_codec.py
            checksum.py
            text.py
          ds/
            raw_container.py
            slot_codec.py
            checksum.py
            text.py
          dsv/
            wrapper.py
        directions/
          snes_to_ds/
            planner.py
            policy.py
            applier.py
          ds_to_snes/
            planner.py
            policy.py
            applier.py

      final_fantasy_iv/
        registry.py
        ...

  tests/
    core/
    games/
      chrono_trigger/
        formats/
        directions/
      final_fantasy_iv/
        ...
```

## Small-unit testing guidance

Every module should be testable without emulator boot unless it explicitly belongs to smoke/integration tests.

### Good unit boundaries

- `snes checksum validate/repair`
- `ds slot offset math`
- `dsv unwrap/rewrap`
- `snes name decode`
- `ds text encode`
- `planner loss classification`
- `patch applier owned-byte writes`
- `byte-diff ownership filter`

### Good integration boundaries

- `SNES slot -> semantic model`
- `semantic model + DS template -> patch plan`
- `patch plan + DS container -> output save`

### Good smoke boundaries

- output opens in emulator
- slot loads successfully
- expected values visible in UI

## Debuggability rules

### 1. Produce reports, not just files
Every conversion run should emit a structured report with:
- source format
- target format
- source slot
- target slot
- operator-facing outcome summary
- fields written
- blocked field groups
- lossy fields
- preserved target-only features
- checksum actions
- byte-diff summary

### 2. Make patch plans inspectable
Before writing bytes, the tool should be able to print a plan like:

```json
{
  "writes": [
    {"field": "gold", "target_offset": "slot+0x0D44", "value": 12345, "classification": "exact"}
  ],
  "blocked_field_groups": [
    {"group": "progress", "reason": "lost_sanctum_progress is lossy and not enabled in this profile"}
  ]
}
```

### 3. Isolate absolute-offset math
Do not sprinkle `0x28 + slot * 0x2800 + ...` throughout the codebase.
Use one helper per format.

### 4. Keep field mapping tables out of procedural code
Party ID tables, name slots, item tables, and stat block offsets should live in data or constants modules.

## Migration path from the current spec

The current pack can evolve safely with minimal disruption.

### Phase A — keep scope the same, add abstractions now
Do this immediately:
- keep direction logic under `directions/` rather than a one-off converter module
- define core interfaces
- make reports first-class
- make patch plans serializable

This does **not** require enabling DS → SNES yet.

### Phase B — add reverse skeleton without enabling full reverse conversion
Add:
- `directions/ds_to_snes/planner.py`
- representability/loss enums
- DS semantic decoder coverage for fields already owned
- SNES target writer interface

This can ship as parse-only or dry-run first.

### Phase C — add game registry shell
Add a minimal plugin registry even if Chrono Trigger is the only registered game initially.

That lets the next game land without reorganizing the whole repository.

## Recommendation

For the coding agent, the right instruction is:

> Build Chrono Trigger only, but structure the code around **formats**, **semantic model**, **direction planners**, **patch appliers**, and a **thin game registry**.

That keeps v1 focused while making future phases realistic instead of aspirational.
