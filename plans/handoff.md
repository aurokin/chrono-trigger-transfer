# Handoff

Updated December 3, 2026. Overwrite each session; keep under 80 lines. Older: [archive/](archive/).

## State

- **1.3.0 is the published release** (tag `v1.3.0` at `879e00f`, GitHub release with wheel,
  sdist and SHA256SUMS, Dec 3; CI run 47203991011 on three systems): M40 closed, a refused
  Steam conversion writes its `--report`, stricter output paths on Windows; conversions as
  in 1.2.2. Release evidence on koopa: `local-data/runtime-probe/release-1.3.0/` (T0 log,
  release check, leak scans, `dist/`, the rebuilt kit, the live-page downloads and the
  command-line comparison tool with its recordings).
  User (Nov 15): no outside consumers, so commands, flags, payload shapes and file names
  may change freely.
- **The default branch is `main`** (renamed from `master` on Dec 3 at the owner's request;
  `master` is deleted on GitHub). Older records still say master.
- **M40 closed December 3** on the owner's Windows PC and through Steam Cloud to herb:
  `docs/implementation/m40-windows-cloud-validation.md`. All milestones M1 to M49 are closed.
  Not done: Steam Deck (owner has none), Cloud checks N1 and N4 and most of N2.
- T0 green at 100% coverage with and without private data; release check 944/944 complete;
  leak scan clean, all at `879e00f`. `scripts/check.sh` also passes on Windows without the
  corpus (coverage gate off there; symlink tests skip without Developer Mode).
- Supported: USA SNES, Japanese Super Famicom (`--snes-version japan`), USA/European DS,
  Japanese DS; world and save-point saves through `D6`, New Game+ included; opt-in
  `--unlock-new-game-plus`. Steam is CLI-only (`--steam-exe`, build 11890051, gated).
- **Browser page**: live at <https://chrono-trigger-save-transport.vercel.app> on 1.3.0
  (deployed Dec 3 from the tag; 14 live files equal the build; the owner's pair converted
  in Chromium, Firefox and WebKit to the command's bytes). Deploy folder
  `~/workspace/chrono-trigger-save-transport-deploy` on koopa (outside git; keep the Vercel
  project disconnected from Git); steps in `docs/implementation/web-page.md`. Deploying:
  `secrets-bootstrap`, then `with-secret vercel -- vercel deploy` there (pass-cli on koopa;
  the owner said to use it, Dec 3).
- Machines: koopa (Mac) has the corpus and runs the corpus gates; the Windows PC has none.
  From Windows, `ssh koopa` and `ssh herb.home.arpa` work. In zsh over SSH never name a
  loop variable `path`: it is tied to `PATH`.
- Herb: Steam stays OFFLINE, never restart or sign out; no display, KDE or package changes.
  It was online for the M40 window only (owner's yes, Dec 3) and is offline again with its
  four original save files.
- Orchestration: T3 `delegate_task`. User (Dec 3): the lead plans and orchestrates; Sol 6.2
  high does the work and anything needing computer use; Opus 5.5 high for taste,
  architecture, design, UX and for leaning out what Sol writes. Each delegate run starts
  with no memory: quote the owner's approval verbatim in the brief or the child asks.

## After the M40 session (owner's machines)

- **Steam Cloud, Chrono Trigger.** Before: no files on the server. Now: herb's own
  `common.bin` and `meta.bin` (490 bytes), which herb uploaded by itself on going online.
  The session's test slots were removed from the server. Herb: per-game Cloud ON, as found.
- **Windows PC.** The game was installed for the session and is uninstalled again; its
  save folder is removed. The folder `C:\ct-m40` (kit, snapshots, screenshots, reports;
  private) is still there: the lead's tools refuse to delete a folder at the drive root,
  so the owner deletes it. Everything in it is on koopa under
  `local-data/runtime-probe/m40-windows/`. Steam's own cache folder for the game under
  `userdata` was left alone.
- koopa and the Windows PC: the session's scratch worktrees and branches are removed.

## Known gaps to watch

- No full-route native replay with identical inputs for the M18 routes.
- Stored derived stats the source menu would not reproduce are carried as stored.
- DS-only bag order can change on a return trip; Arena flag `2137&02` is not carried; DS byte
  `2167` bit 1 is unresolved; an inherited unfinished Sanctum quest reward is unproved.
- Page: phones, Safari itself and screen readers untested; a real Windows contrast theme
  untested (forced colours were emulated). Version guard reads names only. The New Game+
  page case was not repeated for 1.3.0 (its inputs were temporary files).
- Windows game input: software keyboard input does not reach the game; agents use its
  Touch Pad/Mouse interface. A controller reporting a held direction pins the cursor.
- Tidying deliberately not done (Opus review, Dec 3): a `steam/` package (about 480 stale
  citations to fix), moving research tooling out of the package, renaming `*_experimental`
  IDs. Possible later: moving sidecar I/O, merging the two write transactions.
- `m40_kit.py check` needs `--ct-convert` as an absolute path or with `.\`: it runs each
  case from its own folder.
- Reports record absolute file paths (user is fine with that for now).
- Worktrees on koopa: the Nov 20 survey's leftovers and branch pruning are still pending.
- GitHub: two CI runs queued since Nov 21 (44963423636, 44965878668) never started and
  cannot be cancelled; four old `codex/*` branches remain on the remote.
