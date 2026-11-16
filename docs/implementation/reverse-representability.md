> Historical record: `chrono_trigger.snes.report_v1`, `chrono_trigger.snes.source_inventory` was retired on November 15, 2026; the campaign profiles supersede it.

# Reverse Representability

`ds-to-snes` patches one SNES template slot. This is the contract for
`chrono_trigger.snes.default`; it does not certify every character or campaign
state. Start with the [operator guide](operator-guide.md#preview-and-write) for
commands, [project status](../overview/project-status.md) for demonstrated
behavior, or the [mapping matrix](../overview/mapping-matrix.md) for both directions.

Use `ds-to-snes --dry-run` with the actual destination template to preview these
writes. The separate, template-free `ds-to-snes-report` command defaults to the
narrower `chrono_trigger.snes.report_v1` profile. The SNES writer requires valid
checksums in all three template slots, including slots it will preserve.

## Default field behavior

| State | Reverse behavior |
|---|---|
| Names/Epoch name | Encode in SNES text; preserve each unrepresentable template name and report the lost source text |
| Money/save count | Transfer within destination range; report loss when clamped |
| Silver Points/Cat Food | Shared read mappings; preserve target under the default profile |
| Active party | Reorder only the same unique active members; otherwise preserve and report loss |
| Level, EXP/next-level distance, HP/MP | Transfer confirmed fields; base and effective max HP remain distinct |
| Growth baselines, base/current stats, combat caches | Transfer confirmed fields |
| Equipment | Map shared IDs by category; preserve entire destination character if equipment is unrepresentable |
| Ordinary shared bag items | Replace destination shared ordinary items from DS counts; absent shared items are removed |
| Key items and unknown template item IDs | Preserve with the SNES template's progression |
| DS-only/unmapped bag items | Report loss per item and count |
| Play time | Convert to SNES clock counters; clamp above `99:59:59` with loss |
| TP, learned techs, magic access | Transfer as one confirmed unit when all loadouts are representable; preserve unrelated mask bits |
| Unknown status flags | Preserve destination state |
| Story/events, map, position, era, party availability | Preserve destination state |
| DS-only side-content/resources | Report unsupported/lossy state; no invented SNES equivalent |

## Rejection and preservation boundaries

A source character with confirmed EXP outside the shared `0..9,999,999` range
is preserved as a whole with an explicit loss, as with unrepresentable equipment.
Absent or unconfirmed individual source fields remain preserved. Inventory
counts above 99 clamp with loss; malformed inventories or a combined result
beyond 256 entries block bag writes.

Under the `*.default` profiles, transferred equipment and stats coexist with the
template's story and party-availability state; the campaign profiles carry the
source's. Consult [character validation](character-fidelity-validation.md) for runtime
evidence and the [milestones](../../plans/project-completion.md) for remaining work.

## Explicit profile exceptions

- `chrono_trigger.snes.source_inventory` rejects uncertain inventories instead
  of clamping or dropping entries; ordinary counts must match the source exactly.
- Cathedral and rescue experimental profiles own only their fingerprint-bound
  checkpoint transitions, including coupled roster and pickup state.
- Cat/candy experimental profiles own only their admitted fair-history choices.
- Silver Points experimental profiles transfer balances `0..200` only between
  reviewed early-fair save families with matching household state.

Experimental profiles require their documented coupled player-state transfer. Cat Food and cat
population remain template-owned. See the [operator profile contracts](operator-guide.md#source-exact-ordinary-inventory-profiles)
for exact requirements; no experimental profile provides general story transport.
