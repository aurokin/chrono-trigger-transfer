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

## DS-only progress (restored exactly)

Progress in DS-only content goes up and down, so it is replaced instead of ORed, again only
within one New Game+ cycle (the New Game+ start resets the Arena and clears the script
block). A region the source never used is not captured, so a DS destination keeps its own,
as it keeps its own DS-only items.

| Region | Slot bytes | Notes |
|---|---|---|
| Arena of the Ages monster | `0x217C..0x21E7`, `0x21EC..0x21EF` | Species, form, state, wins and losses, nine stat records, training item, abilities, pending prize, training start and end, status message. `0x21E8` is the play-time mirror the converter already writes |
| Arena script bytes | `0x2134..0x2136`, `0x2137&0C` | Egg choice or form, Arena flags, rank, once-flags |
| DS-only areas | `0x2133`, `0x2139..0x215A`, `0x2167` | Stage counter, and flags and counters on the DS-only maps (probably the Lost Sanctum and the Dimensional Vortex) |

Arena training start and end count play-time seconds, so they move by the play time spent
on SNES (the output's timer minus the captured one). The script block's other bytes are
unused, scratch or derived (`0x2138`, `0x2166`, and the Blackbird stash `0x216D..0x2178`)
and keep their current rules. `0x2056..0x205D` mirrors a world-map struct that only
scripted warps change; nothing reads it after load, so it stays the template's.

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

- **Arena round trip:** the GameFAQs DS save `22851` slot 1 holds a monster mid-training
  (start 113747, end 114347, play time 113770). Sent to SNES and back onto `18490` slot 3
  (same cycle, no monster), every Arena and DS-area byte equals the source's, the training
  times included.
- **How the regions were found:** a static analysis of the DS serializer, the Arena code
  (overlay 13, map `0x29B`) and every DS script (a decoder that aligns 99.8% of script
  bytes), checked against 736 distinct DS slots and 350 emulator parent → child pairs.

## Not covered

- None of the DS-only content was played after a round trip.
- The meaning of individual Lost Sanctum and Vortex bytes is not decoded; they are restored
  as a unit.
- `0x2137` bit 7 (Blackbird confiscation active) stays the template's; the DS game set it
  itself on load in both Blackbird smoke sessions.
- The cycle marker is inferred from the engine's writes; no save crosses an ending.
