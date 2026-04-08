# Feature Mismatch and Loss Policy

This file defines how the converter should behave when a feature exists in one save format but not the other, or when the same concept exists in both formats but cannot be represented exactly.

This policy is **normative**. The coding agent should implement this behavior rather than handling mismatches ad hoc.

## Goals

The converter should:
- make a reasonable assumption when there is a documented, low-risk default,
- warn the user whenever data will be changed, downgraded, clamped, skipped, or dropped,
- allow the user to choose a value when the mapping is materially ambiguous,
- preserve target-only state when preservation is safer than invention,
- fail loudly in strict mode rather than silently inventing data.

## Core rule

Never silently invent meaning.

A field mismatch must end in one of these explicit outcomes:
1. **lossless_map** — direct semantic transfer,
2. **assumed_default** — safe documented default chosen automatically,
3. **transformed_map** — deterministic but lossy transform such as truncation or clamp,
4. **preserve_target** — keep the target/template value because the source has no safe equivalent,
5. **drop_source** — source meaning has no target equivalent and is omitted,
6. **require_choice** — multiple plausible target values exist and the converter should ask for a decision,
7. **blocked_unknown** — mapping is too poorly understood to act on.

## Mismatch taxonomy

### 1) Target-only feature
The target format has a feature the source does not.

Example:
- SNES → DS where the DS slot contains Arena state or DS-only side-content state.

Preferred rule:
- preserve the target/template value,
- report that the field was preserved because no source equivalent exists,
- optionally allow explicit user override later.

Do **not** zero or reset target-only state unless the user explicitly asked for that policy.

### 2) Source-only feature
The source format has a feature the target does not.

Example:
- future DS → SNES where DS-only Arena progress has no SNES counterpart.

Preferred rule:
- drop the source field,
- emit a warning describing the loss,
- include the source value in the report when practical,
- fail in strict mode.

### 3) One-to-many mapping
One source field could map to several target encodings.

Preferred rule:
- if one choice is clearly documented and low-risk, use `assumed_default` and warn,
- otherwise emit `require_choice`.

### 4) Many-to-one mapping
Several source distinctions collapse into one target concept.

Preferred rule:
- if the collapse is deterministic, use `transformed_map` and warn,
- if the collapse materially changes gameplay and there is no safe default, require choice or skip.

### 5) Range/encoding mismatch
The source value exists in the target but not with the same range or encoding.

Examples:
- value exceeds target max,
- name exceeds target length,
- text encoding cannot preserve every glyph.

Preferred rule:
- clamp/truncate only through an explicit policy path,
- include the original value and written value in the report,
- strict mode should reject these.

### 6) Unknown equivalence
The team suspects two fields correspond, but fixtures do not prove it yet.

Preferred rule:
- classify as `blocked_unknown`,
- do not write,
- keep the issue visible in the plan and report.

## Decision ladder

For every candidate field, planners should follow this order:

1. Can we map it exactly with confirmed semantics?
   - yes → `lossless_map`
2. If not, can we preserve the target/template safely?
   - yes → `preserve_target`
3. If not, is there a documented, low-risk default?
   - yes → `assumed_default`
4. If not, is there a deterministic downgrade such as clamp or truncation that policy allows?
   - yes → `transformed_map`
5. If not, are there multiple plausible values the user could choose between?
   - yes → `require_choice`
6. Otherwise:
   - `drop_source` if the target has no equivalent,
   - `blocked_unknown` if research is insufficient.

## Policy profiles

## `strict`
Use when correctness matters more than convenience.

Rules:
- no assumptions,
- no clamping/truncation/downgrades,
- any dropped source field is an error,
- any required choice without an explicit user decision is an error,
- blocked fields remain blocked.

## `compatible` (recommended default)
Use when the user wants a safe practical conversion.

Rules:
- allow documented low-risk defaults,
- allow preserving target-only values,
- allow deterministic downgrades only when they are narrow and reported,
- require explicit user choice for material ambiguity,
- skip blocked fields with warnings rather than failing the entire conversion.

## `permissive`
Use when the user prefers best-effort output.

Rules:
- allow documented defaults,
- allow downgrades/clamps/truncations with warnings,
- if ambiguity has a documented fallback, choose it and report it,
- otherwise require choice or skip.

## User-choice model

The converter should support two ways to resolve ambiguity:
- **interactive choice** in a human-facing CLI/UI,
- **non-interactive decisions file** for automation, CI, or agent workflows.

If a planner returns `require_choice`, it must include:
- a stable `decision_id`,
- the semantic field path,
- why the value is ambiguous,
- the available options,
- the fallback behavior if no choice is supplied.

### Decision precedence
1. explicit per-run user choice,
2. decisions file / API-provided override,
3. profile fallback,
4. planner default only if the profile explicitly allows assumptions.

## Required report sections

Every conversion run should produce a report with:
- `assumptions` — defaults chosen automatically,
- `losses` — dropped, clamped, truncated, downgraded, or skipped source semantics,
- `preserved_target_features` — target-only state left untouched,
- `decision_requests` — unresolved ambiguities,
- `applied_decisions` — user or policy decisions actually used.

## Required plan sections

The conversion plan should not only say what will be written. It should also say what will **not** be written and why.

Required plan categories:
- `writes`
- `preserve_regions`
- `assumptions`
- `losses`
- `decision_requests`
- `applied_decisions`
- `blocked_field_groups`
- `warnings`

## Chrono Trigger examples

### SNES → DS: DS-only side-content state
- Class: target-only feature
- Default handling: `preserve_target`
- User-visible message: “DS-only side-content state from the template save was preserved because SNES has no equivalent field.”

### DS → SNES: Arena state
- Class: source-only feature
- Default handling: `drop_source`
- User-visible message: “Arena state exists only on DS and will not exist in the SNES output.”

### DS → SNES: name too long for SNES field
- Class: range/encoding mismatch
- Strict: fail
- Compatible: require choice or allow truncation if truncation policy is enabled
- Permissive: truncate with warning

### Any direction: party mapping before roster IDs are fixture-verified
- Class: unknown equivalence
- Handling: `blocked_unknown`
- User-visible message: “Party field mapping is not yet fixture-verified and was not written.”

### Future inventory crosswalk with one ambiguous item mapping
- Class: `require_choice`
- Handling: ask user to choose target item A, target item B, or skip this item.

## Planner contract for mismatches

Every field-group planner must return one of:
- concrete writes,
- preserve decision,
- loss record,
- decision request,
- blocked reason.

It must never return “nothing happened” without explanation.

## Writer contract for mismatches

Writers do not resolve ambiguity.

Writers may only:
- apply writes,
- preserve bytes,
- surface any attempt to apply a plan containing unresolved `require_choice` items in modes that do not allow them.

## Test requirements

At minimum, tests must prove:
- assumptions are reported,
- losses are reported,
- target-only data is preserved when policy says preserve,
- ambiguous mappings produce decision requests,
- strict mode refuses lossy writes,
- compatible/permissive behavior is deterministic and auditable.
