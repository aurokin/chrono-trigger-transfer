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
  - M8 closed: DS-only history (minimap, registries, Extras bits, DS-only events) travels
    in the sidecar and OR-merges back; the Arena monster and DS-only area progress are
    restored exactly; both cycle-guarded. Every DS-only byte has a stated rule.
  - M9 closed on ROM parity plus `test_character_invariants.py` (179 corpus saves); the
    tech flags byte is now carried.
  - Declared versions (`data/declared_versions.json`); an independent reproduction found
    no failing command, and its doc and behaviour findings are fixed.
- Corpus: 39 pairs, 82 unpaired SNES, 19 public DS slots (`08`–`D6`). The DS world saves
  past `6C` are New Game+, so they do not count for M2/M4.
- T0 green at 100% coverage with and without private data; release check 1005 pass.
- No emulators running. Master pushed.

## Next, in order

1. **M4/M5:** no first-cycle native DS world saves past `6C` exist publicly. A static
   proof of the derived DS join/era bytes (`0xD5A 0xD5B 0x20AC 0x20AE 0x2138 0x2166`) was
   running at handoff; replace counter bands with its exact predicates, or ask the user
   for native DS play.
2. **M10:** release decision once M2/M4/M5 are settled.
3. `local-data/runtime-probe/codex-story-chain-20261007` is a dead symlink (19 release
   cases unavailable); the user may be able to restore it.

## Known gaps to watch

- Late DS-only bytes are checked against public field saves, not native world saves.
- SNES `0x803..0x815` (Epoch state) is undecoded and template-owned.
- DS-only Blackbird stash pieces are covered by synthetic tests only.
- DS-only consumable and key ID ranges have no upper bound; equipment ranges do.
- Gold Earring and Third Eye stat handling is from ROM code only.
- A SNES New Game+ save onto a first-cycle DS template keeps the template's DS cycle
  marker `0x1FB`.
