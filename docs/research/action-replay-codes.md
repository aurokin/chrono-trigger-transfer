# Stream 4: Action Replay DS Code Mining

Action Replay codes are ordered (address, value) pokes with documented
in-game effects. For many games, the RAM addresses they target map cleanly
onto the save-file layout because the serialize routine writes the same
struct. If that mapping holds for CT DS, AR code databases give us labelled
addresses we can triangulate back to save offsets.

This stream is the lowest-cost and lowest-yield of the four primary
streams. It is a fallback for story/flag addresses and for cross-checking
Stream 1 findings.

## Scope

Mine public Action Replay DS code databases for Chrono Trigger to map
named in-game effects (story flags, character unlocks, menu state) onto DS
RAM addresses, then triangulate those RAM addresses to DS save offsets via
Stream 1 disassembly.

## Questions This Stream Can Hint At

- Which DS RAM addresses correspond to story/event flags and menu state?
- How do DS RAM addresses map onto SRAM save offsets? (Usually a direct
  memcpy of a struct; that memcpy is what Stream 1 is looking for.)
- Are there labelled "current era" codes that bind `0x204A` semantics?

This stream alone cannot promote a field. It can only hand Stream 1 a
named address to verify in the ARM9 disassembly.

## Inputs

- Kodewerx CT DS code archive (already referenced in
  [tools-and-references.md](/home/auro/code/chrono_trigger_transfer/local-data/agent-ingest/claude-findings/tools-and-references.md)).
- 53lu.com AR code database (same note).
- Any mirror archives of the above that stay reachable offline.

## Required Tooling

- A web browser or `archive.org` for fetching code listings.
- Text-only mining; no emulator or ROM work needed for this stream
  itself — the verification step happens in Stream 1.

## Working Directory

Raw pulls and working notes live under `local-data/rom-analysis/ar-codes/`
(gitignored). Nothing here is committed.

## Phase Plan

### Phase 1: Assemble A Named-Effect Code Set

Goal: collect AR codes with clear, semantic effects and skip pure stat
overrides that add no address-to-meaning information.

Include:
- Story event flag setters (e.g. "set plot point X").
- Era/world changers.
- Key item grants.
- Menu lock/unlock toggles.
- "Character join" and party-composition codes.

Exclude:
- Stat fillers and one-hit-kill codes — those target ephemeral combat
  memory, not save state.
- Codes that require pressing a button combination — they often target UI
  state machines, not persistent state.

Exit criteria:
- A deduplicated list of ~20 codes with named effects saved in
  `local-data/rom-analysis/ar-codes/notes/named-codes.md`.

### Phase 2: Bucket Addresses By RAM Region

Goal: separate codes targeting save-backed state (usually the
`0x02XXXXXX` main-RAM region where the game holds the persistent struct)
from codes targeting UI/engine ephemerals.

Method:
1. Group named codes by address high bits.
2. Identify the region most saturated with story/flag effects.
3. Cross-check that region against the DS slot-local unknown hotspots:
   `0x10AF..0x1163`, `0x13FB..0x15E2`, `0x1818..0x18AB`, `0x204A..0x2138`.

Exit criteria:
- A short note names the RAM region most likely to back persistent save
  state and lists the candidate slot-local offsets.

### Phase 3: Feed Stream 1

Findings from Phase 2 become targeted questions for
[nds-rom-analysis.md](/home/auro/code/chrono_trigger_transfer/docs/research/nds-rom-analysis.md).
"Does the serialize routine copy `0x02XXXXXX` to slot-local `0xYYYY`?" is
a much cheaper Ghidra question than "where does MP live?".

## Risks

- AR codes for DS are not as well catalogued as for GBA. The corpus may
  be small.
- Games routinely hold story state in multiple locations (RAM mirror plus
  SRAM), and only one of them is directly saved. A named AR address may
  point at the mirror, not the persistent copy.
- Address drift across regions (US/EU/JP) is common. Stick to US codes
  since our reference DS corpus is also US.

## Definition Of Done

This stream is complete when:

- named AR codes have been bucketed into save-backed vs ephemeral
  regions,
- the resulting address hints have been forwarded to Stream 1, and
- or the stream has been explicitly marked as evidence-poor for this
  title.
