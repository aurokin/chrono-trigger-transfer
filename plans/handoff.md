# Handoff

Updated December 3, 2026. Overwrite each session; keep under 80 lines. Older: [archive/](archive/).

## State

- **1.3.0 is prepared and not published.** Version commit `879e00f` on master: M40 closed,
  two fixes, no conversion change. Local steps 1 to 7 of the
  [release checklist](../docs/implementation/release-checklist.md) are done for it (see its
  release log; CI run 47203991011 passed on three systems). **Left for the owner: tag `v1.3.0` on `879e00f`, the GitHub release, the page
  deploy.** Artifacts built from that commit on koopa:
  `local-data/runtime-probe/release-1.3.0/dist/` (wheel `368e727d…`, sdist `1a00cc41…`,
  `SHA256SUMS`), with `t0.txt`, `release-check.json`, both leak scans and the rebuilt kit.
- **1.2.2 is still the published release** (tag `v1.2.2` at `3385593`) and what the live page
  runs. User (Nov 15): no outside consumers, so commands, flags, payload shapes and file
  names may change freely.
- **M40 closed December 3** on the owner's Windows PC and through Steam Cloud to herb:
  `docs/implementation/m40-windows-cloud-validation.md`. All milestones M1 to M49 are closed.
  Not done: Steam Deck (owner has none), Cloud checks N1 and N4 and most of N2.
- T0 green at 100% coverage with and without private data; release check 944/944 complete;
  leak scan clean, all at `879e00f`. `scripts/check.sh` now also passes on Windows without
  the corpus (coverage gate off there, symlink tests skip without Developer Mode).
- Supported: USA SNES, Japanese Super Famicom (`--snes-version japan`), USA/European DS,
  Japanese DS; world and save-point saves through `D6`, New Game+ included; opt-in
  `--unlock-new-game-plus`. Steam is CLI-only (`--steam-exe`, build 11890051, gated).
- **Browser page**: live at <https://chrono-trigger-save-transport.vercel.app> on 1.2.2.
  Deploy folder `~/workspace/chrono-trigger-save-transport-deploy` on koopa (outside git;
  keep the Vercel project disconnected from Git); steps in `docs/implementation/web-page.md`.
  Deploying needs `with-secret vercel`.
- Machines: koopa (Mac) has the corpus and runs the corpus gates; the Windows PC has none.
  From Windows, `ssh koopa` and `ssh herb.home.arpa` work.
- Herb: Steam stays OFFLINE, never restart or sign out; no display, KDE or package changes.
  It was online for the M40 window only (owner's yes, Dec 3) and is offline again with its
  four original save files.
- Orchestration: T3 `delegate_task`. User (Dec 3): the lead plans and orchestrates; Sol 6.2
  high does the work and anything needing computer use; Opus 5.5 high for taste,
  architecture, design, UX and for leaning out what Sol writes.

## After the M40 session (owner's machines)

- **Steam Cloud, Chrono Trigger.** Before: no files on the server. Now: herb's own
  `common.bin` and `meta.bin` (490 bytes), which herb uploaded by itself on going online.
  The session's test slots were removed from the server. Windows PC: per-game Cloud OFF.
  Herb: per-game Cloud ON, as found.
- **Windows PC.** The game is installed (824 MB, default library; it was not before). Its
  save folder holds two test saves made by the session (slots 1 and 2, a new game outside
  Crono's house) and a Resume save. Uninstall or keep: the owner's call.
- `C:\ct-m40\` on the Windows PC holds the kit, snapshots, screenshots and run reports 1 to
  7 (private). A copy is on koopa under `local-data/runtime-probe/m40-windows/`; the
  Windows folder can be deleted once the owner has no more use for it.
- koopa: the session's scratch worktree and branches are removed, and the main checkout is
  fast-forwarded to master. The command-line comparison tool and its recordings are kept
  in `local-data/runtime-probe/release-1.3.0/cli-baseline/`.

## Known gaps to watch

- No full-route native replay with identical inputs for the M18 routes.
- Stored derived stats the source menu would not reproduce are carried as stored.
- DS-only bag order can change on a return trip; Arena flag `2137&02` is not carried; DS byte
  `2167` bit 1 is unresolved; an inherited unfinished Sanctum quest reward is unproved.
- Page: phones, Safari itself and screen readers untested; a real Windows contrast theme
  untested (forced colours were emulated). Version guard reads names only.
- Windows game input: software keyboard input does not reach the game; agents use its
  Touch Pad/Mouse interface. A controller reporting a held direction pins the cursor.
- Tidying deliberately not done (Opus review, Dec 3): a `steam/` package (about 480 stale
  citations to fix), moving research tooling out of the package, renaming `*_experimental`
  IDs. Possible later: moving sidecar I/O, merging the two write transactions.
- `m40_kit.py check` needs `--ct-convert` as an absolute path or with `.\`: it runs each
  case from its own folder.
- Reports record absolute file paths (user is fine with that for now).
- Worktrees on koopa: the Nov 20 survey's leftovers and branch pruning are still pending.
  On the Windows PC, five clean child worktrees under `C:\Users\auro\.t3\worktrees\` and
  their branches hold work that is already in master.
