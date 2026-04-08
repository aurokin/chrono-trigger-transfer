# Mismatch and Lossiness Policy

This project must treat cross-format differences as a **first-class conversion concern**, not as an afterthought hidden inside one writer.

The operating rule should be:

> **Assume when the mapping is safe and deterministic. Warn when bytes or meaning will be removed or changed. Ask the user when multiple plausible outcomes exist.**

That policy keeps the converter useful for automation while still making lossy cases visible and debuggable.

## Why this matters

Chrono Trigger SNES and Chrono Trigger DS do not expose exactly the same save semantics.

Examples:
- **DS-only content/state** may exist that SNES cannot represent.
- **Name capacity and encoding** differ by platform.
- Some fields are **portable game meaning** while others are **format-native implementation details**.
- Some mappings are **confirmed**, others are only **provisional** or **blocked pending research**.

A safe converter should therefore separate:
- what it knows,
- what it is assuming,
- what it is dropping,
- what it needs the user to decide.

## Required mismatch classes

Every field-group planner should classify each non-trivial mapping into one of these classes.

### 1. Exact
A deterministic and validated mapping exists.

Examples:
- SNES gold -> DS money
- SNES save count -> DS save count

Behavior:
- apply automatically
- record in the conversion plan as `exact`
- no prompt required

### 2. Defaulted
The target has a field/feature the source does not carry, but there is a safe default.

Examples:
- SNES -> DS DS-only extra-content state initialized from a clean DS template
- target-native counters or flags that should stay at template defaults

Behavior:
- apply the default automatically
- record the default source (`template`, `policy_default`, or `derived`)
- surface a note in the conversion report
- do not pretend the source explicitly contained that value

### 3. Derived
A target value does not exist directly in the source, but a deterministic derivation rule exists.

Examples:
- text encoding conversion
- widening an integer field
- region-normalized character IDs once confirmed

Behavior:
- apply automatically
- record the derivation rule in the plan/report
- mark the decision as reversible or non-reversible

### 4. Lossy
The source contains meaning the target cannot represent.

Examples:
- DS -> SNES DS-only extra-content progress
- DS names that exceed SNES capacity if preserving the full text is impossible in-slot

Behavior:
- emit a warning by default
- include the dropped or transformed field in the conversion report
- preserve the raw/unrepresentable data in an optional **sidecar** when possible
- allow strict mode to fail instead of silently proceeding

### 5. Ambiguous
Multiple plausible target values exist and the tool cannot safely infer the intended one.

Examples:
- competing truncation/transliteration strategies for names
- DS-only state that could map to more than one reasonable SNES progress assumption
- any mapping that depends on user intent rather than file facts

Behavior:
- ask the user in interactive mode
- in unattended mode, follow a configured policy: `default`, `fail`, or `profile-defined answer`
- record both the question and the answer in the report

### 6. Blocked
The mapping is not safe enough to perform yet.

Examples:
- provisional field maps not validated by fixtures
- story/progress writes that risk corruption

Behavior:
- do not write the field
- preserve target/template bytes
- surface the blocked reason in the plan/report
- let future research unlock it explicitly

## Resolution order

The planner pipeline should resolve mismatches in this order:

1. **Exact** mappings
2. **Derived** mappings
3. **Defaulted** target-only fields
4. **Ambiguous** mappings -> collect questions or apply configured fallback
5. **Lossy** source-only mappings -> warn and preserve in sidecar when possible
6. **Blocked** mappings -> preserve and report only

This order avoids prompting the user for cases the system can already handle safely.

## Sidecar policy

Lossy conversions should support an optional sidecar file so future reverse work can recover dropped source-only meaning.

Recommended filename pattern:

```text
result.sav
result.saveconv.sidecar.json
```

Recommended sidecar contents:
- source format and slot
- target format and slot
- converter version
- field-group issues marked `lossy`
- raw or structured source-only data that could not be represented in the target
- user answers to ambiguous questions
- fingerprints of the source and output files

### Why the sidecar matters

This is especially valuable for future **DS -> SNES** work:
- the SNES save can remain valid and portable on its own,
- while the sidecar preserves DS-only state for a later **SNES -> DS** re-expansion or audit.

The sidecar must be optional for portability, but the architecture should support it from the start.

## User interaction policy

The converter should expose the same resolution model in both CLI and library form.

### Interactive mode
- show a preflight summary
- show warnings before writing
- ask only for `ambiguous` decisions
- show a final report of defaults, losses, and blocked groups

### Unattended mode
Support explicit policies such as:
- `on_ambiguous = ask | default | fail`
- `on_lossy = warn | fail`
- `sidecar = auto | off | required`

The default unattended behavior should be conservative:
- apply safe defaults
- warn on lossy conversions
- fail only for unresolved ambiguities in strict mode

## Chrono Trigger-specific examples

### SNES -> DS
- **DS-only extra-content state**: classify as `defaulted`; keep clean template values and report that DS-only state was initialized from the template.
- **Names**: usually `derived` (SNES custom-name decode -> DS encoding). If a policy later allows alternate romanization behavior, that branch becomes `ambiguous`.
- **Inventory/equipment before crosswalk completion**: `blocked`.

### DS -> SNES
- **Lost Sanctum / Dimensional Vortex / Arena-related state**: classify as `lossy`; preserve in sidecar and warn that SNES has no in-slot representation.
- **Long DS custom names** into SNES fixed-width name fields: often `ambiguous` or `lossy` depending on policy. Default behavior may truncate with warning, but interactive mode should allow the user to override the shortened name.
- **Unverified story/progress mapping**: `blocked` until safely mapped.

## Required plan/report structures

The conversion plan should carry structured issue records, not only free-text warnings.

Recommended issue shape:

```json
{
  "field_group": "names",
  "field": "characters.Crono",
  "classification": "ambiguous",
  "severity": "warning",
  "source_status": "present",
  "target_status": "representable-with-truncation",
  "default_action": "truncate",
  "user_prompt": {
    "id": "name_crono_shortening",
    "message": "Crono's DS name exceeds SNES capacity. Choose the output name.",
    "choices": ["truncate", "custom"]
  }
}
```

A post-write conversion report should summarize:
- exact/derived/defaulted mappings performed
- ambiguous questions and answers
- lossy fields and whether a sidecar was written
- blocked groups
- byte-diff summary

## Architectural rule

**Mismatch detection belongs in planners, not writers.**

Writers should only apply explicit decisions already present in the conversion plan.
That makes the code easier to unit test and prevents hidden assumptions from being buried inside byte-level patch code.

## Testing requirements

At minimum, add tests for:
- exact mappings proceed with no prompt
- defaulted fields are reported as defaults, not as source-derived values
- lossy conversions emit warnings and optionally write sidecar content
- ambiguous mappings generate a question bundle in interactive mode
- strict mode fails on unresolved ambiguity or configured lossy failure
- blocked mappings never produce writes

## Recommendation for v1

Make this policy mandatory now even if only a subset of fields is writable.

That gives the project a stable way to grow from:
- safe SNES -> DS patching today,
- to DS -> SNES later,
- to additional games after that,
without letting each new format pair invent ad hoc behavior.
