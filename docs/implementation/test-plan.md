# Test Plan

The converter needs **format tests**, **contract tests**, **byte-preservation tests**, and **future-direction safety tests**.

## Test layers

## 1. Core unit tests

### Checksum / wrapper / diff units
- SNES checksum recomputes correctly
- DS slot checksum recomputes correctly
- `.dsv` unwrap/rewrap is lossless on raw payload
- byte-diff helper reports exact changed regions
- report builder serializes stable structured output

These tests should live under `tests/core/` and have no game-direction knowledge.

## 2. Adapter unit tests

### SNES adapter tests
- parses 0x2000-byte file
- extracts all 3 slots at correct offsets
- validates checksum table
- rewrites checksum table correctly
- decodes names from 6-byte fields
- parses gold/save count/party
- emits direction-neutral Chrono Trigger IR

### DS raw adapter tests
- rejects invalid header marker
- computes slot-local absolute addresses correctly
- reads money/save count/party/name fields correctly
- recomputes the slot checksum correctly
- emits Chrono Trigger IR for confirmed fields

### `.dsv` adapter tests
- detects footer cookie
- unwraps raw save bytes
- re-wraps while preserving the expected raw prefix

## 3. Field-planner contract tests

Each planner should have isolated tests.

### Names planner
- emits writes when source names are present and target profile allows names
- emits preserve/warning when names are blocked

### Resources planner
- gold/save_count mapping can be enabled independently
- unknown DS-only resources do not invent source defaults

### Party planner
- planner refuses to emit writes until roster mapping is verified
- planner emits explicit warning when disabled by profile

### Inventory / characters / progress planners
- planners return blocked/preserve until mappings are confirmed
- planners never emit writes from unknown/provisional data in strict mode

## 4. Golden-fixture tests

Keep a small fixture set in version control, ideally stripped to the smallest lawful samples you can share.

### Suggested fixtures
- `ct_snes_valid.srm`
- `ct_snes_bad_checksum.srm`
- `ct_ds_template_valid.sav`
- `ct_ds_template_valid.dsv`
- `ct_ds_single_field_gold_before_after/`
- `ct_ds_single_field_name_before_after/`

### Golden expectations
For each fixture, check:
- checksum pass/fail
- parsed slot count
- known fields
- wrapper normalization
- generated conversion plan shape

## 5. Byte-diff tests

These are essential.

### Required invariant
After a default migration conversion:
- only owned bytes may differ,
- plus the target slot checksum bytes,
- plus `.dsv` wrapper bytes if the output is wrapped.

### Required byte-diff assertions
- DS header bytes preserved
- non-target slot bytes preserved
- unknown target-slot bytes preserved
- unknown tail bytes preserved
- no writes exist outside the generated conversion plan

## 6. Direction orchestration tests

### SNES → DS pipeline tests
- parse source
- generate plan
- apply plan
- re-parse target
- confirm names/resources/party according to enabled profile

### Reverse-readiness tests
Even before DS → SNES ships, add tests that confirm the architecture is ready:
- direction module can be swapped without changing planner signatures
- target writer contracts are the same across DS and SNES writers
- capability profiles can block or allow field groups consistently

## 7. Roundtrip and invariant tests

### Parser roundtrip
- parse SNES -> reserialize checksum -> parse again
- parse DS raw -> patch no-op -> parse again
- unwrap `.dsv` -> wrap `.dsv` -> unwrap again

### Semantic partial roundtrip
Once reverse work begins, add invariants such as:
- SNES → DS → SNES preserves names/resources for owned fields
- DS → SNES → DS preserves names/resources for owned fields
- disabled field groups remain unchanged in target templates

## 8. Emulator smoke tests

Automated unit tests are not enough.

### Required manual/emulator checks
Open output in at least one emulator and verify:
- file opens,
- slot is visible,
- target slot loads,
- gold is correct,
- party is correct,
- names are correct,
- other slots still load.

### Recommended emulator coverage
- DeSmuME for `.dsv`
- melonDS for raw `.sav`

## 9. Debuggability requirements

Every failed test should help answer one of these quickly:
- Was the parse wrong?
- Was the field planner too aggressive?
- Was the target writer given the wrong offsets?
- Did checksum maintenance touch an unexpected region?

To support that, test helpers should be able to dump:
- parsed canonical IR,
- native/source metadata,
- conversion plan,
- changed byte ranges,
- post-write reparse summary.

## Test report shape

Recommended structured report per run:

```json
{
  "status": "ok",
  "meta": {
    "game": "chrono-trigger",
    "source_format": "snes",
    "source_slot": 1,
    "target_format": "ds-sav",
    "target_slot": 2,
    "target_profile": "chrono_trigger.ds.default"
  },
  "outcome_summary": {
    "transferred": ["names", "resources", "party"],
    "preserved": [],
    "blocked": ["inventory", "progress"],
    "resolution_status": "resolved",
    "continuation_status": "unknown"
  },
  "mapped_fields": ["names", "epoch_name", "gold", "save_count"],
  "issues": [],
  "assumptions": [],
  "losses": [],
  "unresolved_decision_requests": [],
  "applied_decisions": [],
  "preserved_target_features": [],
  "blocked_field_groups": [
    {"group": "inventory", "reason": "crosswalk not verified"},
    {"group": "progress", "reason": "mapping not verified"}
  ],
  "preserved_regions": ["header", "slot0", "slot1", "tail"],
  "warnings": [],
  "byte_diff_summary": {
    "changed_ranges": []
  }
}
```

## Red flags that should fail CI immediately

- checksum algorithm mismatch
- slot-addressing off by one slot
- name write exceeding field length
- `.dsv` wrapper bytes being treated as raw save bytes
- target-slot patch causing non-target bytes to change
- parser silently ignoring malformed inputs
- field planner emitting writes not allowed by the active capability profile
- target writer mutating bytes not named in the conversion plan


## 10. Mismatch-policy tests

Add contract tests around the mismatch layer itself.

### Required cases
- exact mapping produces writes and no decision requests
- defaulted target-only field produces a report entry but no fake source provenance
- lossy mapping emits a warning and can produce sidecar payload
- ambiguous mapping produces a `decision_requests` entry and an interactive prompt bundle can be derived from it
- unattended `default` mode resolves ambiguity according to policy and records the answer source
- strict mode fails on unresolved ambiguity
- `on_lossy=fail` rejects lossy conversion before writes occur
- blocked mapping never emits writes even when a default exists elsewhere

### DS -> SNES future fixtures
When reverse work starts, add fixtures specifically for:
- DS-only content present -> SNES output + sidecar
- long DS names -> SNES shortened name with recorded warning or explicit user choice
- unresolved progress ambiguity -> preflight question or strict failure

### Policy contract tests
- strict mode rejects any plan containing lossy writes, dropped source fields, or unresolved decision requests
- compatible mode preserves target-only fields and reports them
- compatible mode allows documented assumptions but reports them
- permissive mode allows documented downgrades and reports original vs written values

### Decision tests
- ambiguous planners emit stable `decision_id` values
- decisions-file overrides are applied deterministically
- unresolved required choices fail in non-interactive strict mode
- interactive mode can resolve a planner request without changing planner logic

### Loss-reporting tests
- clamped numeric values appear in `losses`
- truncated names appear in `losses`
- DS-only features preserved during SNES → DS appear in `outcome_summary.preserved`
- detailed preserved-item diagnostics still appear in `preserved_target_features`
- DS-only features dropped during DS → SNES appear in `losses`
