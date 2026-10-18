# Repeatable early-game transport milestone

**Completed historical protocol — September 25, 2026.** The
[result report](../../docs/implementation/repeatable-transport-validation.md) defines
the accepted routes and exclusions. Use the [current roadmap](../../docs/overview/roadmap.md)
for new work; the sequence and test counts below belong to this block.

Started September 25, 2026. The acceptance target is repeated SNES ↔ DS
conversion after normal gameplay changes to shared ordinary inventory, with
source counts preserved and all unowned bytes accounted for. This is broader
than the first Cathedral round trip, but is not general story transport.

## Work sequence

1. Establish raw inventory validity and audit the remaining checkpoint deltas.
   Keep key-item identity uncertainty and secondary locations explicit.
2. Add opt-in source-authoritative ordinary inventory profiles in both directions.
   Remove absent shared target items, retain template keys, reject unsupported,
   malformed, duplicate, or lossy ordinary inventory, and preserve opaque bytes.
3. Couple the Cathedral profiles to successful ordinary inventory transport.
   Exclude only validated ordinary inventory from recognition; retain ordered
   key state and all unrelated event/location/opaque state. Add independently
   observed checkpoint variants rather than guessing at new location meanings.
4. Test both round-trip directions, spare equipment, consumed/absent items,
   malformed inputs, preservation boundaries, and error reports. Build a
   reproducible local-fixture runner for hashes, plans, writes, and invariants.
5. Validate new conversions in the isolated emulators with earned and consumed
   items, normal saving, fresh-process reloads, and another return conversion.
   Record unobserved behavior separately from static and parser checks.
6. Consolidate current contracts/roadmap, run required checks, commit and push.

## Decisions and acceptance boundaries

- Default profiles retain their current policies.
- Source-authoritative means shared ordinary bag quantities; equipment remains
  separately owned and no equipped copy is subtracted from the bag.
- Key items remain template-owned with reported differences. Unknown key mapping
  is not permission to change story prerequisites.
- A failed strict inventory or checkpoint guard prevents an output save.
- Saved RNG and secondary-location bytes must not become wildcarded merely to
  admit a fixture. Semantic evidence or an exact observed reference is required.
- Raw saves, ROMs, screenshots, and binaries remain ignored local data.

## Findings during execution

- Direct DS legacy-item conversion and both ROM name tables corrected the old
  crosswalk: BD..CF are ordinary consumables, D0..E7 are keys. The five barter
  materials are template-owned keys; D6 and DS5007 both mean Pendant.
- The latest SNES save also varied saved RNG and a secondary-location coordinate.
  Only independently traced RNG was normalized; the secondary tuple uses an
  exact observed return reference.
- Strict inventory and checkpoint unit tests, four-hop all-item round trips,
  and the offline fixture runner pass. Runtime acceptance is complete for the
  recorded US saves; see the [validation record](../../docs/implementation/repeatable-transport-validation.md).
- DS Potion use and a normal game save confirm count 21 → 20. Apparent Cathedral
  confinement was navigation: align with its center door and walk south through
  the narrow clearing exit before heading east. Ordinary road traversal works.
- A normal DS shop purchase adds one Shelter and spends 150G. Both DS and SNES
  consume the final Shelter and save an empty ID/count pair. The purchased bag
  returns to SNES, depletion survives a fresh-process reload, and a final DS
  return removes the older template's Shelter. The final DS normal save and
  fresh-process gameplay reload retain all expected quantities and healed HP/MP.
- Seven hashed offline cases pass expected-count, checksum, and byte-boundary
  checks. The shop save correctly fails the Cathedral checkpoint guard; ordinary
  inventory profiles preserve the matched templates' story and return positions.
- All 1,018 tests pass with 100% statement/branch coverage; Ruff and basedpyright
  pass. Isolated emulator processes are stopped. No raw payload is staged.

## Subsequent work

The proposed second story-transition family became the completed
[rescue block](rescue-transport.md), including the remaining CT-014 invariants.
Later early-party and strength blocks added selected learning and growth
acceptance. General story transport and key-item migration remain open; their
current priorities are tracked outside this historical protocol.
