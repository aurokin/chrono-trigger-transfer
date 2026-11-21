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
2. **M43 long continuous playthroughs: both COMPLETE** (`6C` to the ending and a New Game+
   save on each platform); evidence merged Nov 20–21. No defect in play. Two findings on the
   New Game+ return:
   - A New Game+ save was refused with its original restoration file. FIXED on master
     (FIX-NGPLUS; record `docs/implementation/m43-ngplus-return-validation.md`). Open choice
     for the user: a file written during a New Game+ cycle still refuses after a later cycle.
   - An SNES New Game+ source gave DS Extras, movie bits, Dojo list and clear count no higher
     than the destination's. FIXED on master (FIX-NGPLUS-2 plus the lead's Dojo-list and
     "Moved"-line additions, Nov 21): a New Game+ source proves a finished game; nothing
     ending-specific is invented (Ending Log, ending movies, Magus's entry stay).
   Page follow-up WD10 merged (asks for direction and slot when New Game+ is involved).
   **Master is 1.2.1, prepared and NOT published**: notes `docs/release-notes-1.2.1.md`,
   artifacts in ignored `local-data/runtime-probe/release-1.2.1/dist/`. Waiting for the
   user's go-ahead; then release-checklist steps 6–8 (see its 1.2.1 note).
   Play worktrees (`t3-001c4959…`, `t3-eb735395…`) can be removed; scratch stays in
   `audit-20261115/play-long-{ds,snes}/`. Close M43 in project-completion at release.
3. Release steps: `docs/implementation/release-checklist.md` (all done for 1.2.0).
4. M40 (online Steam Cloud, native Windows/Deck imports) waits for the owner's Control work.

## Known gaps to watch

- No full-route native replay with identical inputs for the M18 routes.
- Stored derived stats the source menu would not reproduce are carried as stored.
- DS-only bag order can change on a return trip; Arena flag `2137&02` is not carried; DS byte
  `2167` bit 1 is unresolved; an inherited unfinished Sanctum quest reward is unproved.
- Page: phones, Safari itself and screen readers untested. Version guard reads names only.
- Reports record absolute file paths (user is fine with that for now).
- Worktrees: 27 merged, clean ones removed Nov 20 (branches kept). Left: the two play
  worktrees, four merged ones with uncommitted files and six with one unmerged commit
  (list in the Nov 20 survey, `/tmp/disk-survey/ct-wt-status.txt`); branch pruning pending.
- Disk (user, Nov 20): 222,252 uncited automatic `screenshots/*.png` deleted from pre-Nov-15
  `local-data/runtime-probe/` folders (list: `deleted-screenshots-20261120.txt` there).
  `m15-native-ds`, `early-arc-20260928` (running emulator binary) and `audit-20261115` were
  left for the running playthrough: prune and compress logs after M43.
