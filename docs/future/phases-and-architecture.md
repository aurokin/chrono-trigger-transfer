# Future Phases and Architecture

This document answers two future-facing requirements explicitly:

1. **Can we add Chrono Trigger DS → SNES later without a rewrite?**
2. **Can we add other games later while keeping the code small, testable, and debuggable?**

The answer should be **yes**, but only if the implementation obeys a few structural rules from the start.

## The key idea

Treat a conversion as five separate stages:

```text
native source bytes
  -> source adapter
  -> Chrono Trigger canonical IR
  -> field planners under a target capability profile
  -> explicit conversion plan
  -> target writer + checksum/wrapper maintenance
  -> native target bytes
```

That pipeline is what makes both future phases manageable.

## How this supports DS → SNES later

### What should stay the same
These parts should be reusable across directions:
- core checksum/diff/report code,
- conversion-plan model,
- Chrono Trigger canonical IR,
- field-planner interfaces,
- most field-planner implementations,
- test harness and fixtures.

### What changes by direction
These parts are direction-specific:
- source adapter,
- target writer,
- target capability profile,
- target-native encoding details,
- field planners only where target semantics differ.

### Practical implication
Do **not** write `snes_to_ds.py` as a monolith that directly reads bytes and writes bytes.

Instead, make `snes_to_ds.py` a thin orchestrator so `ds_to_snes.py` can later look almost identical except for the adapters and writer it selects.

## How this supports other games later

A second game should not reuse Chrono Trigger's offsets or dictionaries.

What it **can** reuse:
- blob readers/wrappers/checksum helpers when format-independent,
- conversion-plan data model,
- capability profiles machinery,
- diff and report tooling,
- CLI plumbing,
- test harness patterns.

What it **must not** reuse blindly:
- Chrono Trigger item IDs,
- Chrono Trigger field names unless the game model really matches,
- Chrono Trigger parser assumptions,
- Chrono Trigger target writers.

## Recommended extension boundary

Use a hierarchy like this:

```text
saveconv.core                  # reusable infrastructure
saveconv.games.chrono_trigger  # all CT-specific code
saveconv.games.<other_game>    # future game-specific code
```

Inside a game package, keep the same sub-boundaries:
- `adapters/`
- `canonical/`
- `planners/`
- `writers/`
- `directions/`

That way “add another game” means “add another sibling package,” not “add more conditionals inside Chrono Trigger files.”

## Small testable units

The minimum unit that should be directly testable is not “the whole converter.”

It should be things like:
- decode one name field,
- compute one checksum,
- map one gold field,
- generate one field-group plan,
- apply one write range,
- block one unsupported field group under one profile.

If a function is too large to answer one clear yes/no question in a test, it is probably too large.

## Recommended contracts

### Adapter contract
Input:
- native bytes
- slot index

Output:
- canonical IR
- native/source metadata
- validation result

### Planner contract
Input:
- canonical IR
- target capability profile
- mapping policy

Output:
- explicit writes or block/preserve decision
- warnings
- provenance

### Writer contract
Input:
- target template bytes
- target slot index
- explicit conversion plan

Output:
- updated bytes
- checksum/wrapper maintenance summary

### Report contract
Every run should be able to emit:
- what was parsed,
- what was written,
- what was preserved,
- why blocked fields stayed blocked.

## Capability profiles are the lever

Capability profiles are what let the same codebase grow safely.

Examples:
- `chrono_trigger.ds.default`
- legacy `chrono_trigger.ds.safe_v1`
- `chrono_trigger.snes.safe_v1`
- `chrono_trigger.snes.progress_v2`

A profile should answer questions like:
- Are names writable?
- Is party writable?
- Is inventory writable?
- Are provisional fields allowed?
- Should unmapped fields fail or warn?

This is much safer than scattering `if target == 'ds'` throughout the code.

## Debuggability requirements

A coding agent should not have to guess which layer failed.

For every conversion, the tooling should make it easy to inspect:
- parsed canonical IR,
- source-native facts,
- selected target profile,
- field-group planner outputs,
- final conversion plan,
- actual changed byte ranges,
- reparse-after-write summary.

## Recommended future-phase sequence

### Phase 1
Ship safe Chrono Trigger SNES → DS.

### Phase 2
Stabilize planners, reports, diff tooling, and fixture coverage.

### Phase 3
Add Chrono Trigger DS → SNES using the same IR/planner/report pipeline.

### Phase 4
Only after Chrono Trigger works both ways, add a second game package.

That order matters. It proves the architecture on the same game before asking it to handle a second game's semantics.

## Anti-patterns to avoid

- one giant `convert()` function that parses, maps, and writes directly
- target writers that silently decide what fields to map
- mixing CLI parsing with field-planning logic
- storing generic code under `chrono_trigger/` because it was convenient
- adding another game by inserting conditionals into Chrono Trigger modules
- treating unknown fields as zero or empty rather than unknown

## Bottom line

The current project can be made ready for both **DS → SNES** and **future games**, but only if the implementation is built around:
- a direction-neutral Chrono Trigger IR,
- explicit field planners,
- explicit conversion plans,
- target capability profiles,
- strict separation of core infrastructure from game-specific logic.


## Shared mismatch machinery across future phases

Future phases should not re-implement mismatch handling per direction or per game.

The following should live in `core/` and be reused everywhere:
- representability/loss enums,
- mismatch policy profiles,
- decision-request and applied-decision models,
- report serialization for assumptions/losses/preserved-target features.

That keeps Chrono Trigger SNES → DS, future Chrono Trigger DS → SNES, and later other games aligned on the same user-visible behavior.
