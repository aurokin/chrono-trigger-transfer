# Handoff

Updated November 19, 2026. Overwrite each session; keep under 80 lines. Older: [archive/](archive/).

## State

- **1.2.0 is the published release** (tag `v1.2.0` at `9ea4c84`, GitHub release with wheel,
  sdist and SHA256SUMS, Nov 19). Round opened Nov 15 (project-completion "1.1.1 round,
  released as 1.2.0"). User (Nov 15): no outside consumers, so commands, flags, payload
  shapes and file names may change freely. User (Nov 19): if the long playthroughs find
  something, it goes into another release.
- Closed this round: M42 (DS-only gear return, DS-only-area refusal, technique admission, DS
  gate and movie derivation, grouped losses, post-Vortex exports, DS clock cap), M44, M45,
  M46 (settings travel), M47 (one command `ct-convert SOURCE DESTINATION`, restoration file
  `<output>.restoration.json`, one result structure for CLI, `--report` and the browser
  engine, research tools at `python -m saveconv.research_cli`), M48 (18 experimental profiles
  retired; release check is now **944 cases**).
- T0 (`scripts/check.sh`) green at 100% coverage with and without private data; release check
  944/944 complete; leak scan (`scripts/leak_scan.py`) clean at `9ea4c84`.
- Supported: USA SNES, Japanese Super Famicom (`--snes-version japan`), USA/European DS,
  Japanese DS; world and save-point saves through `D6`, New Game+ included; opt-in
  `--unlock-new-game-plus`. Steam is CLI-only (`--steam-exe`, build 11890051, gated).
- **Browser page**: live at <https://chrono-trigger-save-transport.vercel.app> on 1.2.0
  (M49 page, direction B "Two Sides"; deployed Nov 20). Deploy folder
  `~/workspace/chrono-trigger-save-transport-deploy` (outside git; keep the Vercel project
  disconnected from Git); steps in `docs/implementation/web-page.md`. Deploying needs
  `with-secret vercel`; user (Nov 20) allowed the lead to run `secrets-bootstrap` that time.
- Owner assets (ignored `local-data/roms/chrono-trigger/`, hashes in
  `data/version_assets.json`); the owner's own saves are corpus entries `owner_snes_s1`,
  `owner_ds_s1`.
- Herb (owner's CachyOS box): Steam stays OFFLINE, never restart or sign out; no display,
  KDE or package changes; Steam evidence in `~/workspace/ct-m37/` on herb.
- Orchestration: T3 `delegate_task`. User (Nov 19): all subagents on Opus 5.5 high (play included; Terra for very
  simple work), Opus 5.5 high as the only page designer. Agents finish about one stage per
  run: relaunch from their `stop-note.md` in the same worktree (`isolation: shared`).
  Briefs, reports and stop notes: `local-data/runtime-probe/audit-20261115/` (play, fixes)
  and `local-data/runtime-probe/web-20261116/` (page).

## In flight

1. **Release 1.2.0 is complete.** Manual CI run 44686290383 passed on Linux, macOS and
   Windows at `9ea4c84`; workflow disabled again. Published assets were downloaded, hashes
   checked (wheel 26313203…, sdist 668e717c…), the wheel installed and the owner's saves
   converted. Page deployed Nov 20: every live file equals the build, the manifest pins
   the release wheel, and the lead drove the live page with the owner's saves in Chromium,
   Firefox and WebKit (downloads byte-identical to the CLI, no console errors, requests
   only to the site and the pinned CDN).
2. **M43 long continuous playthroughs** (`6C` to the ending and a New Game+ save), evidence
   on their branches and not yet merged:
   - DS: worktree `~/.t3/worktrees/chrono_trigger_transfer/t3-001c4959-25fd2b9fbabf60bf`,
     branch `t3/audit-long-ds-playthrough`, ports 56010–56019, scratch
     `audit-20261115/play-long-ds/`, relay brief `brief-play-long-ds-relay.md`. COMPLETE (ending, New Game+ save); evidence merged Nov 20.
   - SNES: worktree `~/.t3/worktrees/chrono_trigger_transfer/t3-eb735395-8f51252124f3128e`,
     branch `t3/play-long-snes`, ports 56020–56029, scratch `audit-20261115/play-long-snes/`,
     relay brief `brief-play-long-snes-relay.md`. Still `D5` (head `70756e9`; save 100 mid Black Omen, levels 50–55); relay 10 on Opus running.
   Finding (DS run): a New Game+ save was refused with its original restoration file. FIXED
   on master (FIX-NGPLUS merged Nov 20, changelog "Unreleased"; record
   `docs/implementation/m43-ngplus-return-validation.md`). NOT released: wait for the SNES run's
   New Game+ save (a real DS-origin case), re-check, then prepare 1.2.1 and ask the user.
   Open choice for the user: a file written during a New Game+ cycle still refuses after a later cycle. User (Nov 20): let both run to the ending, no cap. These worktrees keep the old command names.
   Owner saves, DS-only return matrix, Sanctum and Vortex play are done and merged.
3. Release steps: `docs/implementation/release-checklist.md` (all done for 1.2.0).
4. M40 (online Steam Cloud, native Windows/Deck imports) waits for the owner's Control work.

## Known gaps to watch

- No full-route native replay with identical inputs for the M18 routes.
- Stored derived stats the source menu would not reproduce are carried as stored.
- DS-only bag order can change on a return trip; Arena flag `2137&02` is not carried; DS byte
  `2167` bit 1 is unresolved; an inherited unfinished Sanctum quest reward is unproved.
- Engine API: Firefox, Safari, phones and screen readers untested for this revision.
- Version guard: name clues only; a renamed party evades it.
- Reports record absolute file paths (user is fine with that for now).
- Worktrees: 27 merged, clean ones removed Nov 20 (branches kept). Left: the two play
  worktrees, four merged ones with uncommitted files and six with one unmerged commit
  (list in the Nov 20 survey, `/tmp/disk-survey/ct-wt-status.txt`); branch pruning pending.
- Disk (user, Nov 20: clean old unused screenshots): 222,252 automatic `screenshots/*.png`
  cited by no tracked file, note or small result JSON were deleted from pre-Nov-15
  `local-data/runtime-probe/` folders (7.7 GB; list in `deleted-screenshots-20261120.txt`
  there). Saves, logs and named shots kept. `m15-native-ds` (4.3 GB of images) and
  `audit-20261115` (3.6 GB) were left for the running playthroughs: prune after M43.
