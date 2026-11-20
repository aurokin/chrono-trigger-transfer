# Handoff

Updated November 19, 2026. Overwrite each session; keep under 80 lines. Older: [archive/](archive/).

## State

- **1.1.0 is the published release** (tag `v1.1.0`); master is ahead of it and releases as
  **1.2.0**. Round opened Nov 15 (project-completion "1.1.1 round, released as 1.2.0").
  User (Nov 15): no outside consumers, so commands, flags, payload shapes and file names may
  change freely.
- Closed this round: M42 (DS-only gear return, DS-only-area refusal, technique admission, DS
  gate and movie derivation, grouped losses, post-Vortex exports, DS clock cap), M44, M45,
  M46 (settings travel), M47 (one command `ct-convert SOURCE DESTINATION`, restoration file
  `<output>.restoration.json`, one result structure for CLI, `--report` and the browser
  engine, research tools at `python -m saveconv.research_cli`), M48 (18 experimental profiles
  retired; release check is now **944 cases**).
- T0 (`scripts/check.sh`) green at 100% coverage with and without private data; release check
  944/944 complete; leak scan (`scripts/leak_scan.py`) clean at `9c22aeb`.
- Supported: USA SNES, Japanese Super Famicom (`--snes-version japan`), USA/European DS,
  Japanese DS; world and save-point saves through `D6`, New Game+ included; opt-in
  `--unlock-new-game-plus`. Steam is CLI-only (`--steam-exe`, build 11890051, gated).
- **Browser page**: live at <https://chrono-trigger-save-transport.vercel.app> on 1.1.0
  (redeployed Nov 15). The design files on master do NOT work with the new engine API and are
  being replaced (M49). Deploy folder `~/workspace/chrono-trigger-save-transport-deploy`
  (outside git; keep the Vercel project disconnected from Git); steps in
  `docs/implementation/web-page.md`. Deploying needs `with-secret vercel`; a stale session
  needs the user's approval for `secrets-bootstrap`.
- Owner assets (ignored `local-data/roms/chrono-trigger/`, hashes in
  `data/version_assets.json`); the owner's own saves are corpus entries `owner_snes_s1`,
  `owner_ds_s1`.
- Herb (owner's CachyOS box): Steam stays OFFLINE, never restart or sign out; no display,
  KDE or package changes; Steam evidence in `~/workspace/ct-m37/` on herb.
- Orchestration: T3 `delegate_task`. Sol 6.2 high for play (user, Nov 19), Sol for fixes (Terra for very
  simple work), Opus 5.5 high as the only page designer. Agents finish about one stage per
  run: relaunch from their `stop-note.md` in the same worktree (`isolation: shared`).
  Briefs, reports and stop notes: `local-data/runtime-probe/audit-20261115/` (play, fixes)
  and `local-data/runtime-probe/web-20261116/` (page).

## In flight

1. **M49 new page: merged** (`58a433a`, direction B "Two Sides"; design notes and copy table
   in `web/DESIGN.md`, evidence `docs/implementation/m49-page-validation.md`). Lead fixes
   after review (`ec1a230`, `d040256`): preview refusals no longer crash the browser adapter;
   new result fields `output.loadInstruction`, `warnings[].subject`, `nextStep` on failed
   checks; leak scan accepts whole WOFF2 fonts. Follow-up WD9-C (Opus 5.5 high, brief
   `web-20261116/brief-design9c.md`, scratch `design9c/`) uses those fields, shows the assumed
   SNES version as selected and tightens the converted state. On completion: T0, leak scan,
   merge, try the page myself in a browser, then release.
2. **M43 long continuous playthroughs** (`6C` to the ending and a New Game+ save), both in
   Magus's Castle, evidence on their branches and not yet merged:
   - DS: worktree `~/.t3/worktrees/chrono_trigger_transfer/t3-001c4959-25fd2b9fbabf60bf`,
     branch `t3/audit-long-ds-playthrough`, ports 56010–56019, scratch
     `audit-20261115/play-long-ds/`, relay brief `brief-play-long-ds-relay.md`. At `D4` (head `97821cc`; relay 6 running, next session s24).
     (Slash, Flea defeated).
   - SNES: worktree `~/.t3/worktrees/chrono_trigger_transfer/t3-eb735395-8f51252124f3128e`,
     branch `t3/play-long-snes`, ports 56020–56029, scratch `audit-20261115/play-long-snes/`,
     relay brief `brief-play-long-snes-relay.md`. At `BD` (head `2457116`; relay 7 running, next session s22).
   No converter defect found by either so far. These worktrees keep the old command names.
   Owner saves, DS-only return matrix, Sanctum and Vortex play are done and merged.
3. **Release 1.2.0** after M49: `docs/implementation/release-checklist.md` (version bump in
   pyproject, uv.lock, CHANGELOG, the README "1.1.0 is the published release" line, release
   notes; T0; release check 944; leak scan of tree and artifacts; enable, dispatch and
   disable the manual CI; tag; GitHub release with wheel, sdist and SHA256SUMS), then
   rebuild and redeploy the page and run the live checks. Holding the release for the long
   playthroughs is the user's call (offered, not yet answered).
4. M40 (online Steam Cloud, native Windows/Deck imports) waits for the owner's Control work.

## Known gaps to watch

- No full-route native replay with identical inputs for the M18 routes.
- Stored derived stats the source menu would not reproduce are carried as stored.
- DS-only bag order can change on a return trip; Arena flag `2137&02` is not carried; DS byte
  `2167` bit 1 is unresolved; an inherited unfinished Sanctum quest reward is unproved.
- Engine API: Firefox, Safari, phones and screen readers untested for this revision.
- Version guard: name clues only; a renamed party evades it.
- Reports record absolute file paths (user is fine with that for now).
- Branch and worktree pruning is pending.
