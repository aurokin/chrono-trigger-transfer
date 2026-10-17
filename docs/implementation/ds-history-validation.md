# DS-only history across a SNES leg (M8)

October 17, 2026. Milestone M8 in [project-completion.md](../../plans/project-completion.md).
Code: [`planners/ds_history.py`](../../src/saveconv/games/chrono_trigger/planners/ds_history.py).
Background: [DS-only state research](../research/ds-only-state.md).

## Rule

The DS keeps history the SNES save has no room for. Until now a DS → SNES → DS trip reset it
to the return template's. Now:

- **DS → SNES** captures the source's bytes of each region in the restoration sidecar
  (`canonical.ds_history.<region>`), under every profile.
- **SNES → DS** ORs the captured bits into the output when the sidecar binds (same game,
  platforms, exported slot and lineage) and the profile owns `ds_history` (every DS profile).
  A bit the template or the plan already holds stays; no bit is ever cleared.

| Region | Slot range | Merge |
|---|---|---|
| Minimap discovery | `0xD8A..0x2049` | OR, same New Game+ cycle only |
| Visited-area registry | `0x209C..0x20AB` | OR, same cycle only |
| Extras unlocks, movies (incl. the derived join bytes `0x20AC`/`0x20AE`) | `0x20AC..0x20B1` | OR |
| Music-request history | `0x20B2..0x20BA` | OR |
| Tech-list registry | `0x20BB..0x20C9` | OR into the derived registry |
| Item registry | `0x20CA..0x20F5` | OR |
| Endings seen, Extras mask | `0x20F6..0x20F8` | OR |
| Bestiary | `0x20F9..0x2128` | OR |
| DS-only event bits (DS dungeon chests `0x021..0x02B`, `0x1FA&09`, `0x1FB`) | events | OR |

## Why OR is safe

A static scan of the DS ROM found every writer to these regions. In play each one only sets
bits: one-bit setters of the form `(x & ~m) | m`, the bestiary's fixed-mask ORs, and the
minimap's record ORs. The music history is filled with `FF` at the ending, which also only
adds bits. Loading and saving copy the regions unchanged, and no save copies another
save's regions.

The exception is a new cycle: the New Game+ start (ARM9 `0x02029C28`) and the ending's full
init clear the minimap and reset the area registry. The other regions are saved and restored
around that init, so they carry over. Event `0x1FB` takes `0x45` at that point, so the minimap
and area registry merge only when the captured save and the template agree on `0x1FB & 0x45`.

Empirical check: in 332 parent → child pairs from emulator sessions (the slot a session
loaded and the slot the game wrote back), no region lost a bit; every region except the
endings bytes gained some.

## Evidence

- **Unit and direction tests:**
  - [`test_ds_history.py`](../../tests/games/chrono_trigger/planners/test_ds_history.py)
    covers capture, merge into the template and into planned writes, and the cycle guard.
  - [`test_sidecar_roundtrip.py`](../../tests/games/chrono_trigger/directions/test_sidecar_roundtrip.py)
    sends a bestiary bit through a serialized sidecar and back.
- **Public save round trip:** the GameFAQs DS save `18486` (a New Game+ cycle save) went to
  SNES and back onto a first-cycle native DS template at `6C`. Every region except the
  minimap and area registry equals the original ORed with the template. The minimap and area
  registry stayed the template's, as the cycle rule requires. Onto a same-cycle template
  (GameFAQs `18484` slot 1, also New Game+), the minimap and area registry merged: 642 and 23
  bits came back.

## Not covered

- Arena of the Ages state is not located; it stays template-owned.
- The DS script block `0x212A..0x2178` past counter `A2` keeps the template's content.
- The cycle marker is inferred from the engine's writes; no save crosses an ending.
