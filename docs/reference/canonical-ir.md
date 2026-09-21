# Canonical IR

This project should use a **direction-neutral Chrono Trigger internal representation (IR)** between native format adapters and conversion logic.

The IR is not meant to be “every possible Chrono Trigger field.” It is meant to:
- separate parsing from writing,
- separate game meaning from file-layout meaning,
- support **SNES → DS** and **DS → SNES**,
- keep partial conversion possible,
- preserve native opaque bytes when needed.

`max_hp` is the effective maximum including equipment; `base_max_hp` is the
growth input before equipment effects. `next_level_exp` is a remaining countdown,
not an absolute EXP threshold. `stats.baseline_*` fields preserve level-growth
inputs separately from base/current stats. See
[character validation](../implementation/character-fidelity-validation.md).

Characters also expose `total_tp` and `next_tech_tp` (remaining TP to the next
tech). `canonical.techs` contains `counts[7]`, `single_masks[7]`, `dual_masks[15]`,
`triple_masks[15]`, and `magic_access_mask`. Native opaque mask bits may be
present in parsed values; planners merge only confirmed shared bits into the
target. Tech state and all seven characters' TP transfer as one guarded unit
under character ownership, requiring confirmed valid source/target state and
representable loadouts. This coupling prevents tech/accessory mismatches.

`canonical.party.active` describes the three active slots. It does not authorize
changing joined/reserve membership: planners only reorder the same unique active
members. Other membership changes preserve the target and report loss.


## Design rules

### 1) Unknown is a valid state
A field may be:
- known and decoded,
- known but intentionally not mapped,
- unknown / opaque.

Do not force unknown fields into fake defaults.

### 2) Canonical and native data must be distinct
A save parser should expose two different things:
- **canonical meaning** that can survive across formats,
- **native/source-specific facts** that are useful for debugging, auditing, or later research.

Example:
- `canonical.resources.gold = 12345`
- `native.source.offsets.gold = [0x0ABC, 0x0ABD]`

### 3) Patch intent should be separate from decoded data
The parsed Chrono Trigger IR can contain fields the target writer still does not own yet.

Example:
- the SNES adapter may decode inventory,
- while a legacy conservative profile may intentionally ignore inventory, the
  shipping default migration path now carries the broader integrated write
  surface.

### 4) Field planners should work by field group
Do not let one large converter own everything.

Preferred field groups:
- names
- resources
- party
- characters
- inventory
- progress

Each group should be independently plannable, testable, and disable-able.

## Recommended IR shape

```json
{
  "meta": {
    "game": "chrono-trigger",
    "source": {
      "format": "snes-raw",
      "slot": 0,
      "region": null
    },
    "parser_version": "v2",
    "checksum_valid": true,
    "warnings": []
  },
  "canonical": {
    "names": {
      "characters": {
        "Crono": "Crono",
        "Marle": "Marle",
        "Lucca": "Lucca",
        "Robo": "Robo",
        "Frog": "Frog",
        "Ayla": "Ayla",
        "Magus": "Magus"
      },
      "epoch": "Epoch"
    },
    "resources": {
      "gold": 12345,
      "save_count": 17,
      "silver_points": null,
      "cat_food": null
    },
    "party": {
      "active": ["Crono", "Marle", "Lucca"]
    },
    "characters": {
      "Crono": {
        "level": 12,
        "exp": 34567,
        "current_hp": 222,
        "max_hp": 222,
        "base_max_hp": 222,
        "next_level_exp": 180,
        "current_mp": 18,
        "max_mp": 24
      }
    },
    "inventory": {
      "native_items": [],
      "canonical_items": [],
      "mapping_ready": false
    },
    "progress": {
      "timer": null,
      "world": null,
      "position": null,
      "story_state": null
    }
  },
  "native": {
    "source": {
      "format_specific": {},
      "offsets": {},
      "raw_checksum": {}
    },
    "target_templates": {}
  },
  "confidence": {
    "canonical.resources.gold": "confirmed",
    "canonical.party.active": "confirmed",
    "canonical.inventory": "unknown"
  },
  "opaque": {
    "notes": [],
    "unknown_regions": []
  }
}
```

## Required top-level sections

### `meta`
Required:
- `game`
- `source.format`
- `source.slot`
- `parser_version`

Recommended:
- `source.region`
- `warnings`
- `checksum_valid`

### `canonical`
This is the portable Chrono Trigger meaning.

The converter should read from this section when building a cross-format plan.

### `native`
This is where parser-specific and template-specific facts belong.

Examples:
- native SNES slot offsets,
- raw slot bytes for debugging,
- native DS slot-local unknown ranges,
- region/version fingerprints.

Do not smuggle portable game semantics into `native`.

### `confidence`
Use a path-based map for confidence so reverse work can reuse the same signals.

Allowed values:
- `confirmed`
- `provisional`
- `unknown`

### `opaque`
Store warnings, unmapped bytes info, and notes produced during conversion planning.

## Why this IR matters

It enables these modes cleanly:

### Mode A — parse only
Read a native save and show structured Chrono Trigger data.

### Mode B — safe patch
Read source IR, then patch only confirmed target fields.

### Mode C — reverse conversion
Read DS IR, then patch only confirmed SNES fields through a second target writer.

### Mode D — future full conversion
Once event/state/stat mappings exist, the writer can own more of the target slot without redesigning everything.


## Relation to mismatch handling

The IR should remain a parsed-description structure, not a bag of ad hoc conversion decisions.

That means:
- parsed game meaning lives in `canonical`,
- native/source details live in `native`,
- parser confidence lives in `confidence`,
- conversion-time mismatch decisions belong in the **conversion plan/report**, not in the IR itself.

However, the IR should expose enough structure for planners to make those decisions, including:
- source details that may later become `lossy` or `blocked` outcomes in `native` or `canonical`,
- parser warnings in `meta.warnings`,
- opaque notes that may later be copied into a sidecar for lossy reverse conversions.

Do not mutate the IR to say “the user chose truncation” or “this field was dropped.” Those are plan/report facts.

## Writer contract

A target writer should accept:
- the parsed target template,
- the source Chrono Trigger IR,
- an explicit conversion plan,
- a target capability profile.

Example:

```text
build_patch_plan(source_ir, target_profile, policy) -> ConversionPlan
apply_patch_plan(target_blob, target_slot, conversion_plan) -> output_blob
```

That is better than letting the writer silently decide what to map.

## Reverse-readiness rule

Nothing in the IR should assume the source is always SNES.

Bad examples:
- `raw_snes_items`
- `snes_only_progress`

Good examples:
- `native.source.items`
- `canonical.progress`
- `native.source.format`
