> Historical record: `chrono_trigger.ds.cathedral_experimental`, `chrono_trigger.ds.source_inventory`, `chrono_trigger.snes.source_inventory` was retired on November 15, 2026; the campaign profiles supersede it.

# Repeated Ordinary Inventory Transport Validation

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

The recorded US saves now carry earned and purchased ordinary items through a
further SNES → DS → SNES cycle. Normal item use reduced Potion/Tonic quantities,
and a purchased Shelter transferred to SNES, was consumed there, and remained
absent after a normal save and fresh-process reload. Conversion back into an
older DS template containing that Shelter also keeps it absent in the emitted
save. The final DS game loaded the depleted bag, saved normally, and freshly
reloaded with the item still absent. This completes CT-017 for the recorded
ordinary-inventory trajectory.

This is ordinary inventory evidence, not general story transport. The first
forward step uses the guarded Cathedral profile; subsequent steps use
`source_inventory` profiles with template-owned progression. No new battles,
savestates, or manual save patches were used in this iteration. The starting
Revive quantity of two comes from the earlier recorded SNES battle.

## Inputs and runtime

The work took place on September 25, 2026 local time using the recorded US ROMs,
RetroArch 1.22.2, melonDS DS 1.2.0, and Snes9x 1.63 (`fae2fea`). Isolated saves,
logs, reports, and screenshots remain ignored under
`local-data/runtime-probe/repeatable-transport-20260925/`.

The starting source is slot 2 of
`local-data/runtime-probe/story-transport-20260925/roundtrip-return-game-saved.srm`.
It is the unmodified, game-written return save from the
[earlier Cathedral cycle](cathedral-checkpoint-validation.md). The first target
is slot 1 of the original pre-Frog DS `before.sav` fixture.
`chrono_trigger.ds.cathedral_experimental` produced `forward.sav`, which the DS
runtime loaded normally.

The [machine-readable runtime record](../../data/repeatable_transport_validation.json)
contains ten save-state summaries and 29 hashed artifacts. Independently declared
offline cases live in [repeatable_transport_cases.json](../../data/repeatable_transport_cases.json).

## Main observed chain

Counts below refer to the bag; equipped copies are separate. Potion and Tonic
are the DS and SNES labels for the same shared item. Revive is labelled Athenian
Water on DS.

| Stage | Artifact | Potion/Tonic | Revive | Shelter | Observation |
|---|---|---:|---:|---:|---|
| Game-written SNES starting save | `roundtrip-return-game-saved.srm`, slot 2 | 21 | 2 | 0 | Earlier converted return and battle-earned state |
| Cathedral forward conversion | `forward.sav`, slot 1 | 21 | 2 | 0 | Loaded in DS |
| Normal DS Potion use | `ds-potion-used.sav` | 20 | 2 | 0 | Crono HP 44 → 94 |
| DS market purchase and save | `ds-shelter-purchased.sav` | 20 | 2 | 1 | Gold 1,820 → 1,670 |
| Source inventory reverse conversion | `reverse-purchased.srm`, slot 2 | 20 | 2 | 1 | Loaded SNES inventory showed transferred bag |
| Normal SNES Shelter use and save | `snes-shelter-consumed.srm` | 20 | 2 | 0 | Fresh-process gameplay reload retained absence |
| Source inventory forward conversion into older purchased DS template | `forward-consumed.sav`, slot 1 | 20 | 2 | 0 | Loaded DS bag retained depletion |
| Final DS normal save and fresh-process reload | `ds-final-game-saved.sav` | 20 | 2 | 0 | Depletion and restored HP/MP persisted |

In DS, normal Potion use changed Crono HP from 44 to 94 while reducing the bag
from 21 to 20. The party left the Cathedral through its center door; the narrow
south exit requires the center path at X 25. At Truce Market, purchasing one
Shelter increased its count from zero to one and reduced gold by 150. A normal
save produced `ds-shelter-purchased.sav`.

The reverse conversion used that purchased DS save as source and the previous
game-written SNES source as a matched post-organ template, with
`chrono_trigger.snes.source_inventory`. The SNES game loaded Tonic 20, Heal 7,
Revive 2, and Shelter 1, plus Air Gun, Bandana, Power Glove, and the preserved
Pendant. The template determines the SNES return position; the ordinary
inventory profile does not transfer the DS shop location.

Normal Shelter use in SNES restored party HP to 135/101/128. A normal slot-2 save
produced `snes-shelter-consumed.srm`; the depleted entry's ID and count were both
zero. A fresh process loaded the world map, and the inventory showed no Shelter
(screenshot suffix `213129`).

Finally, that consumed SNES save converted with
`chrono_trigger.ds.source_inventory` into the **older purchased DS template**,
which still contained Shelter 1. The emitted `forward-consumed.sav` has no
Shelter. This deliberately checks that a consumed item does not reappear from
the template. The final DS game loaded normally at the preserved Truce position
`(46,41)`, shown in screenshot suffix `213300`. Its inventory (`213313`) showed
Potion 20, Panacea 7, Athenian Water 2, and no Shelter, with party HP 135/101/128
and MP 18/18/17. The SNES source had the Cathedral position `(25,35)`; this
difference demonstrates the ordinary profile retaining target location. The
final DS normal save produced `ds-final-game-saved.sav`, with a valid checksum
and save count 11. A fresh process loaded the world map (`213533`) and inventory
(`213544`), again showing Potion 20, Panacea 7, Athenian Water 2, no Shelter,
HP 135/101/128, and MP 18/18/17. All owned emulator processes were stopped
afterward.

## Separate DS consumption branch

A branch from `ds-shelter-purchased.sav` consumed the Shelter in DS. Its count
fell from one to zero, restoring party HP to 135/101/128 and MP to 18/18/17.
A valid normal save produced `ds-shelter-consumed.sav`; the empty DS entry's ID,
count, and fourth byte were all zero.

A fresh-process DS load screen showed the restored HP and gold. The subsequent
capture during loading was black, so this branch does **not** yet establish a
successful return to gameplay after that reload. The main reverse chain uses
the purchased save, not this consumed branch.

## Offline checks and rejected checkpoint

This block's seven fixture cases passed independently declared ordinary
quantities, input hashes, selected-slot checksum, output size, and
declared-write-only byte changes. The manifest now holds 11 cases: a later
corrected Cathedral treasure return and three rescue cases use the same checks.
Run them from the repository root with the local fixture payloads:

```sh
uv run python -m saveconv.games.chrono_trigger.transport_validation \
  data/repeatable_transport_cases.json \
  --output local-data/runtime-probe/repeatable-transport-20260925/offline-validation.json
```

The module converts in memory and writes the report only. Its checks establish
encoded output and preservation invariants; they do not stand in for gameplay.
See the [operator guide](operator-guide.md#offline-inventory-fixture-validation)
for the manifest contract.

A real CLI attempt to use the shop DS source with the Cathedral profile and the
original pre-Frog SNES template correctly failed its checkpoint-family guard
and created no output. Ordinary counts may vary, but unrelated location and
story state do not become wildcards. The successful reverse step instead used
the ordinary inventory profile and a deliberately chosen post-organ template.

## Current limits

- The separate DS-consumption branch confirms a normal save and reload-menu
  values, but its return to gameplay was not observed.
- This iteration performed item use and a purchase, not another battle. Earlier
  runtime evidence supplies the starting earned Revive.
- Key items and progression remain template-owned under these profiles; the
  campaign profiles (the defaults since October 17, 2026) carry them. The
  corrected Pendant crosswalk does not authorize key/event transfer.
- One repeated ordinary-inventory trajectory does not establish arbitrary
  checkpoint recognition, every item effect, other regions, or a full faithful
  playthrough. See the [inventory contract](inventory-merge-design.md) for the
  strict validation and preserved-byte boundaries.
