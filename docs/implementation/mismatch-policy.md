# Mismatch Policy

This document defines feature mismatch, loss, default and decision handling.
The [operator guide](operator-guide.md) describes command options; the
[mapping matrix](../overview/mapping-matrix.md) defines current field ownership.

## Core Rule

Never silently invent meaning.

Each field-group planner must end every non-trivial mapping in one explicit outcome:

1. `exact`
2. `derived`
3. `preserve_target`
4. `defaulted`
5. `lossy`
6. `ambiguous`
7. `blocked`

## Outcome Rules

### `exact`

- Confirmed semantic mapping.
- Apply automatically.
- Record in the conversion plan with no prompt.

### `derived`

- Deterministic transform with a documented rule.
- Apply automatically.
- Record the derivation rule and whether it is reversible.

### `defaulted`

- Target has a safe documented default and the source has no direct value.
- Apply automatically.
- Record whether the value came from the template, policy, or a deterministic derivation.

### `preserve_target`

- Source has no safe equivalent and preserving target/template bytes is safer than invention.
- Keep target bytes unchanged.
- Report the preserved target-only feature explicitly.

### `lossy`

- Source meaning cannot be represented exactly in the target.
- Warn by default.
- Record losses in the report and recommend a sidecar where appropriate;
  CLI sidecar emission and restoration are not implemented.
- Allow `strict` mode to fail instead of continuing.

### `ambiguous`

- Multiple plausible target values exist.
- Ask in interactive mode.
- In unattended mode, follow explicit policy or fail.
- Record both the question and the final answer.

### `blocked`

- Mapping is insufficiently proven or unsafe.
- Do not write the field.
- Preserve target bytes.
- Surface the blocked reason in both plan and report.

## Decision Ladder

For every candidate field, planners should resolve in this order:

1. `exact`
2. `derived`
3. `preserve_target`
4. `defaulted`
5. `ambiguous`
6. `lossy`
7. `blocked`

Use `preserve_target` before `defaulted` when a target/template value already exists and preservation is safer than invention.

## Policy Profiles

### `strict`

- No undocumented assumptions.
- No clamping, truncation, or downgrade writes.
- Any lossy write is an error.
- Any unresolved ambiguity is an error.
- Blocked fields stay blocked.

### `compatible`

- Recommended default.
- Allow documented low-risk defaults.
- Allow preserving target-only values.
- Allow narrow deterministic downgrades only when fully reported.
- Require explicit user choice for material ambiguity.
- Skip blocked writes with warnings.

### `permissive`

- Allow documented defaults and deterministic downgrades with warnings.
- Use documented fallbacks for ambiguity when the profile explicitly allows it.
- Skip or warn on blocked writes rather than forcing them through.

## Plan Requirements

Every conversion plan must include:

- `writes`
- `preserve_regions`
- `assumptions`
- `losses`
- `decision_requests`
- `applied_decisions`
- `blocked_field_groups`
- `preserved_target_features`
- `warnings`

The plan must say what will not be written and why, not just what will be written.

User-facing interactive prompts may be rendered from `decision_requests`, but `decision_requests` is the normative serialized field.

## Report Requirements

Every conversion report must include:

- source format and slot
- target format and slot
- outcome summary suitable for operator-facing presentation
- low-level diagnostics for exact mapped fields
- low-level diagnostics for preserved target-only features
- assumptions applied automatically
- dropped, clamped, truncated, downgraded, or skipped source semantics
- unresolved decision requests
- applied user or policy decisions

`outcome_summary` is the primary user-facing contract. Arrays such as
`mapped_fields`, `preserved_target_features`, and `blocked_field_groups`
remain normative machine-readable diagnostics that explain the summary.
`sidecar_recommendation` is a machine-readable hint derived from the plan.
It does not mean a sidecar was written; current commands do not emit one.

## Sidecar Policy

The policy model exposes `auto`, `off` and `required`, and a helper can build a
plan-derived manifest. Current CLI commands emit only saves and requested reports,
not sidecar files. A recommendation or `required` setting is not proof of sidecar
creation; unsupported required-sidecar losses can reject execution. Sidecar
emission and restoration remain unfinished; keep original saves.

Recommended filename pattern:

```text
result.sav
result.saveconv.sidecar.json
```

The existing, not yet CLI-wired [manifest builder](../../src/saveconv/core/sidecars/manifest.py) records game,
formats, slots, recommendation, losses, relevant issues, applied decisions and
preserved target features. Keep original saves for the full source state.

## Chrono Trigger Rules

### SNES -> DS

- DS-only extra-content state: `preserve_target` or `defaulted` from a clean template, then report it.
- Names: usually `derived` through encoding conversion.
- Shared ordinary inventory and confirmed equipment/stats: implemented under
  profile-specific rules, with losses and guards rather than guessed mappings.
- General story/location: target-preserved; only recorded experimental profiles
  own their narrow checkpoint/history changes.

### DS -> SNES

- Lost Sanctum, Arena, Dimensional Vortex and other DS-only state: `lossy`;
  a sidecar does not make it representable or restore it later.
- Unrepresentable DS names: preserve each individual target name and report the
  loss. Policy options do not authorize truncation in the name planner.
- Unverified story/progress mapping: `blocked`.

## Working Rule For Agents

- Prefer preserving target bytes over invention.
- Prefer deterministic reporting over silent convenience.
- Prefer blocking an unsafe field over guessing.
