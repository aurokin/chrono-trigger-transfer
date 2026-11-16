> Historical record: `source_inventory` profiles were retired on November 15, 2026; the campaign profiles supersede them.

# Future arrival: first converted play past the prison escape — September 30, 2026

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

This bounded campaign-expansion block passed. It is the first converted play
past the prison escape. It starts from a native SNES save and a native DS save,
both on the 2300 A.D. world map outside Bangor Dome with save count 17. The
continuation was one Lab 16 west encounter, a Tonic (DS Potion) bought in Trann
Dome, a rest in the Enertron and a world-map save. It was played on native
controls on both platforms, on both direct conversions and on both actual
game-written returns. Every played checkpoint matches the values declared
before its play. Each converted save also equals its originating save in every
decoded Crono, Marle and Lucca field, gold, techniques and the ordinary bag.
No converter code or write ownership changed. The
[route record](../../data/future_arrival_runtime_validation.json) lists every
checkpoint, hash and failed attempt. All runtime work used the
[runtime harness](runtime-harness.md) from a shell, without computer use.

## Declared before play

The [static contract](../../data/future_arrival_static_evidence.json) records
the boundary, the planner outcomes and the expected values. The
`declarations.log` in the block directory lists each hash and time.

**Boundary.** The two native saves share story counter `33`, world `0x1F2`
tile (27,55), the roster (Crono, Lucca, Marle; joined mask `E8`) and the keys
(Pendant and Gate Key). Seven of 512 event bytes differ. Offsets `0x51`, `0x54`
and `0x55` come from the two runs' different optional histories. Offsets
`0x166`–`0x16C` are set only on the DS. The player state differs too. On SNES,
Crono and Lucca are level 7 and Marle level 6. On DS, Crono and Lucca are level 6
and Marle level 5. Gold, bags and techniques also differ.

**Profile.** Both directions use `source_inventory`. The default forward profile
would merge the DS template's bag into the result, so the converted player
state would not equal the source. No experimental profile admits a 2300 A.D.
save.

| Direction | Template | Planner outcome |
|---|---|---|
| SNES → DS | Native DS save | Plans cleanly under both profiles; no losses or blocked groups |
| DS → SNES | Native SNES save | **Rejected before planning**: slots 2 and 3 were never written, and the SNES writer requires all three checksums valid |
| DS → SNES | All-slot template | Plans cleanly under both profiles; world and position are kept from the template |

The all-slot template came from an isolated session. It booted the native SNES
save and made ordinary world-menu saves to slots 2, 3 and 1. Its slot 1 differs
from the native save only in the save count, the play time and one undecoded
byte (`0x5AD`). Both direct outputs change only player regions: characters,
techniques, names (with the Epoch name), gold, the ordinary bag, save count,
time and the slot checksum. The event
buffer, location, roster and keys stay byte-identical to the template.

**Encounter.** The contract first declared two Octopods and a Meat Eater. The
campaign agents had met that encounter. **Amendment 1** replaced it after the
failed scouting attempt below. The route actually reaches three Craters and a
Meat Eater first. Their rewards come from the ROM tables: SNES `CC5E00` and DS
arm9 `02061B64`. The EXP, gold and TP fields match on all 256 records except the
DS-only dummies. The award is 64 EXP and 4 TP to each member, 165 G, and a
possible Ether.

The scouting attempt had already shown the SNES-origin values. They were
therefore independent predictions only for the direct SNES → DS route and the
return to SNES. The DS-origin values were declared before any DS play:

| Origin | Crono | Marle | Lucca | Gold |
|---|---|---|---|---|
| SNES | 746 EXP (next 174); TP 94; learns Slash, countdown 0 (Lightning is magic-gated) | 578 (66); TP 20 (37) | 734 (186); TP 82 (0) | 5537 |
| DS | 604 (16); TP 69 (24) | **5 → 6**: 463 (188); max HP 120, MP 22; stats 3/9/8/9/7/12/16 | 585 (35); TP 57 (11) | 4594 |

After the Enertron, current HP and MP equal the maximums. **Amendment 2**
declared the returns before either return conversion was written. Each return
must equal its origin's native continued save. After one more purchase, gold is
10 lower and there is one more Tonic or Potion.

## Routes

| Route | Start | Checkpoints (normal save + fresh reload after each) |
|---|---|---|
| Native SNES / native DS | The campaign agents' future-arrival saves (copied) | Continued |
| Direct SNES → DS / DS → SNES | Native source onto the other platform's template | Immediate; continued |
| Actual return to SNES / to DS | Each direct route's game-written continued save onto the origin template | Immediate; further (one more purchase) |

The party walked with `rt route` and `rt nav`. On SNES, a stationary NPC blocks
the Trann Dome junction on the way back from the Enertron, and `rt nav` reports
the room unreachable. A short manual path around the NPC is recorded. Battles
ran from the A-pulse script in Wait mode. Wait was confirmed on both platforms:
from the SNES settings bytes, and from the DS Config screen.

## Results

- **Predictions.** All eight declared checkpoints match
  (`prediction-check.json` in the block directory).
- **Behavior follows the source.** The SNES player state learned Wind Slash on
  the DS. The DS player state levelled Marle to 6 on the SNES, with the declared
  level-6 values.
- **Route comparisons.** Each direct immediate save equals its source. Each
  direct continued save equals the source platform's native continued save.
  Each return equals its source and its origin's native continued save, and
  each further save differs from that save only by the purchase.
- **Template ownership.** Every converted immediate save keeps its template's
  event buffer, location, roster and keys byte for byte. The continuation
  changed one event byte, `0x1EE` (`C1` → `17`), identically on all four played
  continuations. The returns revert it because events are template-owned.
- **Conversions.** All four pass the offline checker
  ([cases](../../data/future_arrival_transport_cases.json)). The checker's
  outputs are byte-identical to the files that were played.
- **Reloads.** The [reload manifest](../../data/future_arrival_reload_cases.json)
  has 10 normal-save/fresh-reload pairs and 6 initial loads, 16 cases in all.
  All [pass](../../data/future_arrival_reload_validation.json): 160 of 168
  regions are exact. The 8 DS character regions differ only by the eight
  reviewed opaque triples.

## Failed attempts

- The declared Octopod encounter was not the one the route reaches.
- On `snes-n1`, a Rat stole a Tonic in Lab 16. That attempt was then used
  only for scouting and was stopped without a save.
- On `snes-n2`, the party could not leave the Enertron room. Navigation
  reported it unreachable while a stationary NPC stood at the junction; the
  party waited more than 8,000 frames. A manual path worked.
- On `snes-d2`, the encounter needed extra walking in the crater clearing to
  start. Its trigger point was not identified.
- On DS, `rt nav` once stopped just after the shop closed; plain presses then
  worked.

## Limits

- This covers one boundary and one short continuation. Arris Dome, Robo, the
  Factory and the End of Time are not covered.
- The profiles carry player state only. The returns drop the continuation's
  event change and put the party back at (27,55).
- Event byte `0x1EE` and the native history bytes are undecoded.
- Only the active trio was exercised. Damage and drop probability are not
  claimed; no member took damage.
- Raw saves, captures, screenshots and tools remain ignored under `local-data/`.
