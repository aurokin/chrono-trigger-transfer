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
    no failing command, and its doc and behaviour findings are fixed (M10 closed).
  - M4/M5 closed: the derived DS join/era bytes follow their DS ROM writers exactly (all
    58 native DS saves; the game keeps them on save); late T2 8/8 and six native late DS
    sources to SNES 6/6.
- Corpus: 39 pairs, 82 unpaired SNES, 19 public DS slots (`08`–`D6`). The DS world saves
  past `6C` are New Game+, so they do not count for M2/M4.
- T0 green at 100% coverage with and without private data; release check 1016 pass.
- `local-data/runtime-probe/codex-story-chain-20261007` was a dead symlink into a deleted
  Codex task folder. Rebuilt from the Oct 7 archive (`~/Documents/ChronoTrigger-Archives`)
  and copies in `local-data`: 570 of 1001 files. Eight retired story-chain reload cases
  stay unavailable for good; the old symlink is kept as `*.dead-symlink`.
- The review's minor UX items are fixed: inspect shows story and inventory, retired
  profile ids name their replacement, losses default to `warning` (the plan schema
  rejected `null`); the long `.dsv` error was already capped by `error_summary`.
- No emulators running. Master pushed.

## Next, in order

M1–M10 are closed. The reliability phase (M11–M17 in `project-completion.md`) is open;
gameplay limits were lifted (user decision, Oct 17). Questions are in `playthroughs.md`.

1. **M11 Epoch state:** decode SNES `0x803..0x815` and its DS counterpart, carry it, fly
   the Epoch after conversion. Likely a real bug on late DS → SNES conversions.
2. **M12–M14 play:** story continuation (16 points), ending and New Game+, DS-only
   content after a round trip. Agents play, battles included.
3. **M15:** native first-cycle DS run from `6C` to the final battle (agent-played).
4. **M16/M17:** cross-platform tests, package install, fuzzing; independent review.
5. **Later:** more game versions, working from battery saves only.
6. **Release:** the user's call.

## Known gaps to watch

- Late DS bytes rest on the ROM's writers and public New Game+ saves, not first-cycle saves.
- SNES `0x803..0x815` (Epoch state) is undecoded and template-owned.
- DS-only Blackbird stash pieces are covered by synthetic tests only.
- DS-only consumable and key ID ranges have no upper bound; equipment ranges do.
- Gold Earring and Third Eye stat handling is from ROM code only.
- A SNES New Game+ save onto a first-cycle DS template keeps the template's DS cycle
  marker `0x1FB`.
