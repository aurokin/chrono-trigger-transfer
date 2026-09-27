# Reverse Representability

`ds-to-snes` patches one SNES template slot. The default profile transfers the
supported shared state below; `ds-to-snes-report` remains a separate report-only
workflow. Mapping evidence is in [character validation](character-fidelity-validation.md)
and the [mapping matrix](../overview/mapping-matrix.md).

| State | Reverse behavior |
|---|---|
| Names/Epoch name | Encode in SNES text; report truncation or unsupported text |
| Money/save count | Transfer within destination range; report loss when clamped |
| Silver Points/Cat Food | Shared read mappings; preserve target pending fair/household coupling evidence |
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

A source character with confirmed EXP outside the shared `0..9,999,999` range
is preserved as a whole with an explicit loss, as with unrepresentable equipment.
Absent or unconfirmed individual source fields remain preserved. Inventory
counts above 99 clamp with loss; malformed inventories or a combined result
beyond 256 entries block bag writes.

These are capability and policy boundaries, not a claim that every combination
has been played through. Transferred equipment and stats still coexist with
template story and party-availability state. The [implementation plan](implementation-plan.md)
and [task board](../../plans/task-board.yaml) define remaining acceptance work.
