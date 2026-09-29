# DS / Steam Gate Alignment — Historical Correlation

This note records the first cross-version alignment between the DS late-band
candidates and the decrypted Steam archive. Its coarse-gate interpretation is
superseded on DS: `0x0D41` upper seven bits are the joined-character mask, with
bounded ownership in checkpoint profiles. See
[progress validation](../implementation/progress-validation.md). Steam
`0x0B18` remains provisional; correlation does not establish matching semantics.

The post-load capture proposed below was subsequently completed in the
[DS RAM crosswalk](ds-runtime-ram-crosswalk.md). Money, character, inventory
and name regions had exact-copy evidence; extras/unlock regions did not.
The retained tables describe the earlier archive, not the active roadmap.

It is research evidence, not a write contract. The current shipping policy is
unchanged: preserve these bytes unless a planner and capability profile
explicitly own a write.

## Inputs

- DS fixture manifest under `local-data/agent-ingest/claude-findings/saves/`
- Decrypted Steam archive under `local-data/rom-analysis/steam/decrypted/archive/`
- Existing DS ROM/static notes:
  - [nds-rom-analysis.md](nds-rom-analysis.md)
  - [action-replay-codes.md](action-replay-codes.md)
- Local-only generated reports:
  - `local-data/reports/reverse-engineering/gate-and-late-segments.md`
  - `local-data/reports/reverse-engineering/composite-gate-groups.md`

The local reports are ignored because they are generated from local save and
ROM-derived artifacts. This tracked note carries only sanitized conclusions.

## Cross-Version Gate Candidate

The strongest new lead is the relationship between:

- DS slot-local `0x0D41`
- Steam decrypted slot offset `0x0B18`, low byte of the packed word

Observed DS `0x0D41` values across the valid local DS slots:

| Value | Count |
|---:|---:|
| `0x80` | 1 |
| `0xC0` | 1 |
| `0xE8` | 1 |
| `0xF8` | 4 |
| `0xFC` | 9 |
| `0xFE` | 9 |

Observed Steam `0x0B18` low-byte values across the decrypted archive:

| Value | Count |
|---:|---:|
| `0x02` | 1 |
| `0xC0` | 2 |
| `0xE0` | 1 |
| `0xE8` | 6 |
| `0xF8` | 9 |
| `0xFC` | 20 |
| `0xFE` | 5 |

Shared values:

- `0xC0`
- `0xE8`
- `0xF8`
- `0xFC`
- `0xFE`

Current interpretation:

- the values are too aligned to ignore
- the shared ladder is consistent with a mask-like gate family
- this is still not a one-to-one field mapping between DS and Steam layouts
- DS `0x0D41` should be treated as a coarse progression/menu/roster gate
  candidate, not a standalone story field

## Why the archive correlation did not authorize writes

Steam `0x0B18` behaves like a story-order ladder in the named archive, but the
surrounding Steam region changes more often:

- `0x0B18` changes in only a small number of story transitions
- vector bytes at `0x0B10..0x0B17` change more often
- packed words at `0x0B1A..0x0B25` change even more often

On the DS side, `0x0D41` is entangled with:

- adjacent byte `0x0D5C`
- adjacent byte `0x0D70`
- map / era candidates
- template or completion family
- the late block rooted at `0x2056`

That makes `0x0D41` useful for template selection and runtime probing, but not
safe for synthesis or source-driven writes.

## DS Late Block Segmentation

Existing overlay recovery already split the inferred
`slot+0x2056..0x20D2` region into seven segments:

| Segment | Slot-local range | Size | Current read |
|---|---:|---:|---|
| selector pair A | `0x2056..0x2057` | 2 | coarse family selector |
| selector pair B | `0x2058..0x205B` | 4 | coarse family selector |
| lead block | `0x205C..0x2064` | 9 | mixed front-loaded state |
| middle block | `0x2065..0x2073` | 15 | intermediate extras state |
| middle block | `0x2074..0x209F` | 44 | fine-grained extras / ending churn |
| bridge | `0x20A0..0x20A2` | 3 | sparse bridge state |
| bestiary side | `0x20A3..0x20D2` | 48 | bestiary / monster-album side candidate |

The local fingerprint pass sharpened which segments carry coarse versus fine
state:

| Segment | Distinct fingerprints across valid DS slots |
|---|---:|
| `0x2056..0x2057` | 4 |
| `0x2058..0x205B` | 4 |
| `0x205C..0x2064` | 16 |
| `0x2065..0x2073` | 12 |
| `0x2074..0x209F` | 23 |
| `0x20A0..0x20A2` | 10 |
| `0x20A3..0x20D2` | 15 |

Current interpretation:

- the first two segments are plausible template-family features
- `0x2074..0x209F` carries the highest fine-grained variation
- the final `0x20A3..0x20D2` segment remains the strongest bestiary-side
  candidate because it lines up with the AR-labeled monster-album anchor under
  the provisional RAM-to-slot bridge

## Static-Analysis Tie-In

The current provisional RAM-to-slot bridge remains:

| RAM anchor | Provisional DS slot-local candidate | Current read |
|---:|---:|---|
| `0x020731F9` | `0x0D41` | coarse gate byte |
| `0x0207450E` | `0x2056` | late extras / bestiary block root |
| `0x020745C8` | `0x2110` | saturated unlock-bit byte |

The bridge is intentionally narrow. Do not extend it yet to neighboring
`0x02073219` or `0x0207321C`, because existing overlay work shows those bytes
behaving like mutable menu/control state rather than stable slot payload.

## Historical follow-up proposal (subsequently performed)

The proposed next step was a runtime RAM capture after a real slot load:

- `0x020731F9`
- `0x0207450E..0x0207458A`
- `0x020745C8`

Those readings should be compared against:

- `slot+0x0D41`
- `slot+0x2056..0x20D2`
- `slot+0x2110`

The recommendation at that time was:

- use `0x0D41` and the early `0x2056` segment fingerprints as template
  selection signals only
- preserve the full `0x2056..0x20D2` block from the chosen DS template
- keep `0x2110` as a read-only unlock-bit candidate
