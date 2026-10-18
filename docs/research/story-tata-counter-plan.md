# Tata counter tail: Zombor to the Denadoro entrance

[Native controls](../implementation/native-tata-validation.md) · [Admission table](../../src/saveconv/data/story_admission_table.json) · [Story chain](../implementation/story-chain-validation.md)

Retired on October 17, 2026 (M7) with the story-crossing profiles and replaced by
the campaign profiles, which convert its available recorded inputs.

October 8, 2026: the narrow return is implemented for the experimental story-crossing
profiles, under admission table version 11. [Both actual return orders](../implementation/story-tata-transport-validation.md)
pass normal saves/reloads and the three reachable receiving consumers. The original
four-predicate gate was still pending at `086` at retirement.
The existing window and report stage remain `3b`; this extends one return shape rather
than admitting arbitrary saves at counter `5D`.

## Evidence and ownership

Both native US games play the Tata entrance scene at map `091`, including its two
battles, then reach `5D`, exit and make an ordinary 600 A.D. world save. The complete
512-byte event comparison changes only `000:5A → 5D` and the already excluded battle
scratch byte `1EE`. Normal saves and fresh-process reloads pass their declared region
contracts. The selected native checksums are valid; these independent controls are
reference lineages, not a compatible cross-platform anchor pair.

The paired ROM trace identifies script `22`, object 0, function 0. It checks counter
below `5D` and local coordinates X below 15 and Y below 6 before the scene, battles
and counter write (SNES command offset `02A8`, DS `02A7`). These native and static
findings support the bounded ownership below. They do not establish converted play.

| Guard | Required behavior |
|---|---|
| Lineage | Matching story sidecar; exact ancestor `5A`, source `5D`, original template `5A` |
| Save kind | Every record passes the world-save predicate, primary map `1F1` |
| Story delta | Only non-excluded event `000` may change; globally admitted pickups/history do not widen this tail |
| Optional history | Entire bytes `007` and `074` are zero on ancestor, source, template and planned output |
| Existing contracts | Keys, roster/joined mask, magic, story pins, original-template identity and loss-free player transfer remain guarded |
| Planned output | Actual story/crossing writes produce `5D`, a valid world save and all three source location tuples; DS world copies agree |

Unchanged `5D` anchors or returns, reverse progression, skipped/combined steps,
Gauntlet history, chest 50 and later story are refused. Optional-history bytes are
checked even when an identical nonzero value appears in every role. Already held
unrelated history can remain identical in all roles; it cannot change on this hop.

“Counter-only” describes new story ownership. The source's three locations and DS
copies travel with it, as do ordinary player resources, inventory and time through
their existing planners. Native battles consume MP and award EXP, TP and Gold.
StoryRecord ancestry does not store learned-tech membership, so these guards do not
prove that membership unchanged. This change adds no sidecar schema fields.

## Receiving scope amendment and outcome

A scope amendment recorded before converted receiving inputs separates the three
ordinarily reachable checks (`091`, `08A`, western `087`) from the original `086`
predicate below. Native reference branches and both actual return orders complete
those three checks and are stopped. The literal SNES exit/script census found no
ordinary `086` inbound route in the inspected records; dynamic destinations and
decode errors prevent a global impossibility claim. No forced warp closes it.
Eastern `087`, audible playback, later history and exact gameplay replay remain
unverified. See the linked result for immutable ancestry and retained failures.

## Original receiving gate

Use the completed chain's matching SNES `S8s` and DS `H9` immediate `5A` saves.
The existing H9 sidecar binds those story records, and all three SNES template slots
have valid checksums. Preserve inherited names, including the recorded empty Crono
projection and Lucca spaces; do not silently repair the seed.

1. Bind immutable source/template/sidecar, converter revision, ROM/core/frontend
   hashes and exact reload exceptions before inputs. The independent original native
   seeds have historical pickup differences and an invalid SNES template outside the
   selected slot, so they serve only as controls.
2. In the SNES-first family, continue the H9 DS immediate save through the native
   Tata scene and save on the world map. Return onto the original S8s SNES `5A`
   template with the existing H9 sidecar.
3. For the opposite order, create a fresh DS `5A` → SNES `5A` anchor using the
   matching pair, make an immediate ordinary save and reload it in a fresh process.
   Continue from the immutable immediate save through Tata on SNES, then return
   onto the original DS `5A` template with that anchor's actual sidecar.
4. For each `5D` output, compare all three saved location tuples and all declared
   mapped regions before field entry, then make an immediate ordinary world save
   and fresh-process reload. Later map entry regenerates saved history and cannot
   substitute for this check. No new location/event reload exceptions are allowed.
5. On isolated unsaved branches from each qualified output and native reference,
   cross the observed Tata trigger without repeating the scene, talk to the Sandorino
   inn owner without payment/rest, and visit both Zenan Bridge maps separately.
   Bind visible dialogue and read-only song observations to captures. Record any
   incidental battles, actual targets, executed techniques and resource changes.
6. Reconcile ordinary player state, full raw event delta, selected checksum and
   untouched slots around each conversion. Retain failed attempts and stopped
   working hashes; publish acceptance only for completed cases.

The four directly decoded changed predicates are Tata non-repeat, Sandorino Inn
`08A`/script `B7` owner object 14 function 3 (clue `5D → 5E`), and music on Zenan
Bridge `086`/`1D1` and `087`/`1D2` (request `0C → 02`). The decoder census has
errors in 43 SNES and 25 DS spans. Indirect aliases, copied locals, the legacy
counter shadow, dynamic world bytecode and complete engine/control-flow coverage
remain unverified. These four consumers are a bounded gate, not exhaustive closure.

Raw saves, RAM, screenshots, action logs and ROM-derived listings stay under ignored
`local-data/`. Curated native hashes and observations are in the linked native report
and `data/native_tata_*` records. The ignored design/consumer audits retain decoder
provenance; runtime protocol and seed audits live under
`local-data/runtime-probe/tata-transport-20261008/`.
