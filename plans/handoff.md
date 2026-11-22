# Handoff

Updated November 21, 2026. Overwrite each session; keep under 80 lines. Older: [archive/](archive/).

## State

- **1.2.2 is the published release** (tag `v1.2.2` at `3385593`, GitHub release with wheel,
  sdist and SHA256SUMS, Nov 21): the page's "Two Eras" look and the title-gate label fix;
  conversions as in 1.2.1 (`v1.2.1` at `79927fa`, CI run 44939637527 on three systems).
  **1.2.2 has no CI run**: runs 44963423636 and 44965878668 stayed queued with no jobs for
  90 minutes (cause unknown, perhaps Actions minutes; user chose to publish on local checks).
  User (Nov 15): no outside consumers, so commands, flags, payload shapes and file names
  may change freely.
- Closed this round: M42 (DS-only gear return, DS-only-area refusal, technique admission, DS
  gate and movie derivation, grouped losses, post-Vortex exports, DS clock cap), M44, M45,
  M46 (settings travel), M47 (one command `ct-convert SOURCE DESTINATION`, restoration file
  `<output>.restoration.json`, one result structure for CLI, `--report` and the browser
  engine, research tools at `python -m saveconv.research_cli`), M48 (18 experimental profiles
  retired; release check is now **944 cases**).
- T0 (`scripts/check.sh`) green at 100% coverage with and without private data; release check
  944/944 complete; leak scan (`scripts/leak_scan.py`) clean at `3385593`.
- Supported: USA SNES, Japanese Super Famicom (`--snes-version japan`), USA/European DS,
  Japanese DS; world and save-point saves through `D6`, New Game+ included; opt-in
  `--unlock-new-game-plus`. Steam is CLI-only (`--steam-exe`, build 11890051, gated).
- **Browser page**: live at <https://chrono-trigger-save-transport.vercel.app> on 1.2.2
  (deployed Nov 21 in the "Two Eras" look, WD12; 14 live files equal the build). Deploy folder
  `~/workspace/chrono-trigger-save-transport-deploy` (outside git; keep the Vercel project
  disconnected from Git); steps in `docs/implementation/web-page.md`. Deploying needs
  `with-secret vercel`; user (Nov 21): the lead may always run `secrets-bootstrap` unasked.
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

1. **Release 1.2.2 is complete** (assets downloaded and verified; wheel installed clean; page
   deployed and driven live in Chromium, Firefox and WebKit with bytes equal to the CLI, for
   the owner's saves and a New Game+ pair with a restoration file written in New Game+; a
   blank `FF` save shows no title-screen label). Check script: `lead-check/run-all.sh` under
   `web-20261116/`. If the queued CI runs start, note the result in the release checklist.
2. **M43 is closed**: both long playthroughs ran `6C` to the ending and a New Game+ save with
   no defect in play. Their New Game+ returns led to 1.2.1: the restoration file follows a
   save into New Game+ (FIX-NGPLUS; user, Nov 21: also a file written during New Game+, on a
   lower clock with EXP not lower; stand-in pair and unit tests only), an SNES New Game+
   source shows a finished game on DS without inventing ending-specific entries
   (FIX-NGPLUS-2), and the page asks for direction and slot when New Game+ is involved
   (WD10). Record: `docs/implementation/m43-ngplus-return-validation.md`.
   Play worktrees (`t3-001c4959…`, `t3-eb735395…`) can be removed; scratch stays in
   `audit-20261115/play-long-{ds,snes}/`.
3. Release steps: `docs/implementation/release-checklist.md` (done for 1.2.2 except CI).
4. M40 (online Steam Cloud, native Windows/Deck imports) waits for the owner's Windows PC.
   Plan `plans/windows-verification.md`, runbook `plans/windows-session.md` (for an agent with
   computer use there), kit built at `local-data/runtime-probe/m40-kit.zip` (rebuild command in
   the plan). Not run on Windows yet. Stage C (Cloud ON, herb online) needs the owner's yes.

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
