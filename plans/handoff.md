# Handoff

Updated October 17, 2026. Overwrite this file at the end of each session; keep it
under 80 lines. Dated handoffs from before the process change are in
[archive/](archive/).

## State

- Defaults are the campaign profiles (`chrono_trigger.{ds,snes}.campaign`); `*.default`
  keeps the template's story. World saves and save-point field saves through `D6`,
  New Game+ world saves included.
- Done this session:
  - M8 DS-only items: left off SNES, with gear unequipped and stats recomputed from ROM
    formulas, and restored from the sidecar. Template gear that gets displaced moves to
    the DS bag. Blackbird stash pieces are covered.
  - M8 DS-only history: minimap, registries, Extras bits and DS-only events travel in
    the sidecar and OR-merge back, with a cycle guard.
  - M9 closed on ROM parity plus `test_character_invariants.py` (179 corpus saves); the
    tech flags byte is now carried.
  - Declared versions (`data/declared_versions.json`).
- Corpus: 39 pairs, 82 unpaired SNES, 19 public DS slots (`08`–`D6`). The DS world saves
  past `6C` are New Game+, so they do not count for M2/M4.
- T0 green at 100% coverage with and without private data; release check 1005 pass.
- No emulators running. Master pushed.

## Next, in order

1. **M4/M5 blocker:** no first-cycle native DS world saves past `6C` exist publicly. Either
   static ROM proof of the derived DS join/era bytes (setters of `0xD5A`, `0x2138`,
   `0x2166`), or native DS play by the user. Decision needed.
2. **M8 remainder:** Arena of the Ages state and the DS script block `0x212A..0x216C`.
3. **M10:** act on the independent reproduction's findings; then the release decision.

## Known gaps to watch

- Late DS-only bytes are checked against public field saves, not native world saves.
- SNES `0x803..0x815` (Epoch state) is undecoded and template-owned.
- DS-only Blackbird stash pieces are covered by synthetic tests only.
- DS-only consumable and key ID ranges have no upper bound; equipment ranges do.
- Gold Earring and Third Eye stat handling is from ROM code only.
- A SNES New Game+ save onto a first-cycle DS template keeps the template's DS cycle
  marker `0x1FB`.
