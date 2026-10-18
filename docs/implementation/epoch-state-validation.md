# Epoch and Dactyl state (M11)

October 17, 2026. Milestone M11 in [project-completion.md](../../plans/project-completion.md).
Code: [`planners/vehicles.py`](../../src/saveconv/games/chrono_trigger/planners/vehicles.py).
Findings: [epoch_state_findings.json](../../data/epoch_state_findings.json).

## The defect

SNES slot `0x803..0x815` was undecoded and template-owned. Once the campaign carried story
past the Epoch, a late save converted onto an early template kept the template's block:
Epoch flags 0. Nothing repairs the block on load, and only Keeper's Dome and the Epoch's own
cockpit set its presence bit, so the converted save would have no Epoch for the rest of the
game. The same held for SNES → DS.

## The block

Both games save the same WRAM bytes. The SNES loader table `FF:FA7B` copies slot
`0x803..0x804` to `7E:027E` and `0x805..0x815` to `7E:0290..02A0`; the DS serializer
(`0x0202D22C`) writes the same fields into its slot with u16 alignment.

| SNES | DS | Field |
|---|---|---|
| `0x803` / `0x804` | `0x204C` / `0x204D` | World-map vehicle state (0 walking, 2 riding the Epoch, 3 a Dactyl, 4/5 boarding and leaving) and its previous-frame copy |
| — | `0x205E` | Which vehicle states 4/5 refer to; DS only, derived from the state on DS output |
| `0x805` / `0x807` | `0x2060` / `0x2062` | Epoch X/Y, world-map pixels |
| `0x809` | `0x2064` | Epoch flags: present, aboard, wings, time-warp arrival, Black Omen hover and dock, members aboard |
| `0x80A..0x80E` | `0x2066..0x206A` | An unused third record, always 0 |
| `0x80F` / `0x811` | `0x206C` / `0x206E` | Dactyl X/Y (65,000,000 B.C. only) |
| `0x813` | `0x2070` | Dactyl flags: present, aboard, members aboard |
| `0x814` | `0x2072` | Epoch location: the world it is parked on, `0x1D9` docked at the End of Time, or `0x10D0` (matches no location: hidden) |

Coordinates and map ids are the same values on both platforms, so fields copy unchanged.
DS pads `0x2065`, `0x206B` and `0x2071` stay 0. The pre-Epoch DS default X (`0x0270`)
differs from the SNES one (`0x00A0`); nothing reads a vehicle's position or location while
its presence bit is clear, so the planner copies those fields only when the source's vehicle
is present and otherwise leaves the template's.

The wings and "Epoch at the End of Time" story flags are events (`0x0BA&80`, `0x0AB&80`) and
already travel with the event buffer.

## Rule

The block is story state, so the campaign profiles carry it from the source in both
directions; the default profiles keep the template's story and its block together.

## Evidence

- **Static:** both ROMs read (loader, serializer, world-map state machine `C2:309E`, every
  script page that aliases the block); addresses in the findings file.
- **T1:** [`test_campaign_differential.py`](../../tests/games/chrono_trigger/test_campaign_differential.py)
  converts every unpaired corpus save with the Epoch or the Dactyls (SNES `93`–`D6` to DS,
  public DS New Game+ saves `7E`–`D6` to SNES) onto the earliest native template and checks
  the block field by field. Early pairs are unchanged, because both natives hold an absent
  Epoch.
- **Unit:** [`test_vehicles.py`](../../tests/games/chrono_trigger/planners/test_vehicles.py).

- **T3 (played):** [results](../../data/playthrough_results.json), all onto templates from
  before the Epoch:
  - SNES `BB` (no wings) → DS: the Epoch is parked at the source position, its dial warps
    to 600 A.D., and a saved, freshly reloaded game keeps it there. That save → SNES: the
    Epoch is beside the party and warps to 12,000 B.C.
  - SNES `D5` (wings) → DS: the Epoch flies and lands; the saved game → SNES shows it at
    the landing spot, and it flies.
  - DS `D2` (wings) → SNES: the Epoch boards; the story allows no flight yet, and the
    cockpit line that says so plays exactly as in a native DS control run.

## Not verified
- What `7E:028F` holds after a SNES load, for a save made mid-boarding; native SNES saves
  already have this gap.
- The meaning of DS `0x2056..0x205D` and `0x2074..0x2079`, which stay the template's.
