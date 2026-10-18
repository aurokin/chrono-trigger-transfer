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

M1–M11 and M16 are closed; gameplay limits were lifted (user decision, Oct 17). M11 fixed a
real defect: the Epoch/Dactyl block was template-owned and is now carried. Play method:
`docs/implementation/playthrough-guide.md`; results: `data/playthrough_results.json`.

1. **Paused (Oct 18, user request).** Results: `data/playthrough_results.json`; each question's
   `result.json` under `local-data/runtime-probe/t3-story-20261017/<q>/` has resume steps.
   - M12 passed: #1, #2, #3, #5, #7–#10, #16. Paused: #4 (reload `p04/snes office-l6`, then
     the Dragon Tank), #6 (no save in reach; replay the session, ~3.5 h). Not resumed after
     the session limit: #11/#12 and #13–#15; their emulator sessions are left paused
     (p11/ds2, p12/snes-native, p12/ds2, p13/ds2, p15/ds).
   - M13: case 1 beat Lavos on DS and saved clear data; the DS writes `0x1FB`=45 at that save
     (update ds-history docs after case 3). Case 2 lost; case 3 not started.
   - M14: passed apart from the Vortex dungeons. M15: frozen 6F, 78, 7B; resume from
     `m15-7B` (Nizbel needs full MP; notes in `m15-native-ds/progress.json`).
   - Open finding: SNES -> DS -> SNES turns Lucca's leading name bytes FF into EF (#7).
   - Play-tool notes: DS party battle HP at 0x119A83 (stride 0x80); `play.py fight` can
     keep pressing after a battle ends.
2. **M15 follow-up:** add the native DS late saves to the corpus as pairs; extend T1.
3. **M17:** an independent adversarial review after M12–M15.
4. **Later:** more game versions, working from battery saves only.
5. **Release:** the user's call.

## Known gaps to watch

- Late DS bytes rest on the ROM's writers and public New Game+ saves, not first-cycle saves.
- DS-only Blackbird stash pieces are covered by synthetic tests only.
- DS-only consumable and key ID ranges have no upper bound; equipment ranges do.
- Gold Earring and Third Eye stat handling is from ROM code only.
- A SNES New Game+ save onto a first-cycle DS template keeps the template's DS cycle
  marker `0x1FB`.
