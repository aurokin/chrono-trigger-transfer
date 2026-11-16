# Handoff

Updated November 15, 2026. Overwrite each session; keep under 80 lines. Older: [archive/](archive/).

## State

- **1.1.0 released** (tag `v1.1.0`, Steam CLI); 1.0.0 before it. Closed: M1–M36, including M29 (manual CI run
  40270190399 green on Linux, macOS and Windows; workflow disabled again). Further
  publishing (e.g. a package index) is the user's call.
- Records: `docs/implementation/{release-readiness,hardening,title-unlock,m18-late-play}-validation.md`,
  `docs/implementation/web-page.md`, `docs/research/other-versions-evaluation.md`,
  `docs/release-notes-1.0.0.md`, `CHANGELOG.md`, MIT `LICENSE`.
- Defaults: campaign profiles (`chrono_trigger.{ds,snes}.campaign`); `*.default` keeps the
  template's story. World and save-point saves through `D6`, New Game+ included. Opt-in
  `--unlock-new-game-plus` (M30). Version guard warns on non-USA names (M35) and refuses unreadable SNES destination names.
- Oct 25: SNES bag order (ordinary and key items) returns after SNES → DS → SNES (M34;
  the owner's own save round-trips except sub-second frames and checksum). **European DS
  (YQUP rev 0) supported** (M32, `docs/implementation/european-ds-validation.md`); the DS
  name codec reads the full 16-byte record and the 47 French keyboard codes (fixes USA
  French mode too); names the SNES cannot hold return exactly through the sidecar.
  **Japanese Super Famicom supported** (M36, `--snes-version japan`; saves cannot say
  which). **Japanese DS (YQUJ rev 0) supported** (M33, `docs/implementation/japanese-ds-validation.md`):
  Japanese names keep the SNES target's names with a reported loss and return exactly;
  the JP build restores language per slot (`0x2208`, template-owned).
- **Browser page** (M31, `web/`, design by Claude Opus 5.5 high, engine by GPT-6.1-Sol):
  live at <https://chrono-trigger-save-transport.vercel.app> (public, user OK), redeployed
  Nov 15 with 1.1.0 (live check: Chromium and Firefox match CLI bytes). Redeploy steps
  in `docs/implementation/web-page.md`; deploy folder `~/workspace/chrono-trigger-save-transport-deploy`
  (outside git; keep the Vercel project disconnected from Git).
- Owner assets: European DS, Japanese DS, Japanese SFC (and sample ROM), PlayStation FF
  Chronicles images in ignored `local-data/roms/chrono-trigger/` (hashes in
  `data/version_assets.json`, from Pluto via mander); the owner's own USA SNES and DS
  saves are corpus entries `owner_snes_s1`, `owner_ds_s1`.
- T0 green at 100% coverage with and without private data (run with real exit codes);
  release check 1,040 pass, 0 fail, 0 unavailable, complete.
- Herb (owner's CachyOS box) is approved for Linux work and tests: clone at
  `~/code/chrono_trigger_transfer`; Linux T0 passed Oct 25. Oct 26: herb is free; Control runs
  on haste under the same Steam account, so Steam on herb stays in offline mode (owner set
  it; never restart or sign out the client). CT Cloud is ON; pre-test prefix backup
  (archive SHA-256 5378581e…) and all Steam evidence are in `~/workspace/ct-m37/` on herb.
- Orchestration: Sol 6.1 high agents via T3 `delegate_task`; web design by Opus 5.5 high only.
  Briefs: `local-data/runtime-probe/*/brief-*.md`.

## Next

1. **1.0.0 released Oct 26** (user approved): tag `v1.0.0` on `9ff9a70`, GitHub release with
   wheel and sdist (private repo; no package index upload). CI green on all platforms (run
   40390046434); release check 1,040/1,040; RCA found no blockers. Live page = same code.
2. Steam (experimental, not in CLI/browser): M37 closed; M38 parts A–E and the Oct 27 swarm
   integration merged (`steam-integration-validation.md`); natural corpus to Tata `5D`
   (`steam-m39c-validation.md` has resume steps); converted outputs, played returns and D5 Epoch
   round trips pass natively (`steam-{native-conversions,native-checks,archive-native}-validation.md`).
   Oct 27: gate criteria set (project-completion M41); C3, bounded NG+ and Arena opened
   (`steam-gates-validation.md`); `ds-to-steam`/`steam-to-ds` in the CLI (`steam-cli-validation.md`,
   unreleased; not in the browser). Story 03–D6 open (world saves; C3/CF points; NG+, Arena;
   `steam-late2-validation.md`). M38, M39, M41 closed. Open: M40 online Cloud/Windows/Deck
   import (after the owner's Control work). **1.1.0 released Oct 28**: tag `v1.1.0` on
   `e8bcdbb` (CI 40722714690 green on `7b2969f`; later commits docs only), GitHub release with
   wheel/sdist. Page redeployed Nov 15 with 1.1.0 (wheel f0663de5…; footer 1.1.0); live checks
   pass (forward/reverse and Japanese SFC flows match CLI bytes).
3. Browser page: design rounds 1–7 and engine rounds 1–4 live.
   Structured version signals; a DS → SNES destination with names unreadable in the chosen
   `--snes-version` is refused in CLI and browser. Redeploy after any change to src/ or web/.

**Round opened Nov 15, in flight; releases as 1.2.0** (project-completion M42–M48; briefs,
reports, stop notes in `local-data/runtime-probe/audit-20261115/`; T3 `delegate_task`, Sol 6.1
high for play and fixes, Opus 5.5 high for page design). User (Nov 15): no outside consumers, so
commands, flags, report/payload shapes and file names may change freely. Merged: M45, M46
(settings travel), M42 (gear return verified in game, DS-only area refusal, tech admission, DS
gate and movie derivation, grouped losses), M44 CLI (`convert`, `--force`), design round 8.
Running: ENGINE5 (page payload fixes); play relays, each relaunched from its stop-note.md in the
same worktree: PLAY-LONG-DS (at 7E) and PLAY-LONG-SNES (6C → ending), PLAY-OWNER-1 (owner SNES
save on DS), PLAY-DSONLY-4. Next: M47 shape cleanup, M48 profile retirement, design round 9,
then release per `docs/implementation/release-checklist.md`. Page is live on 1.1.0 until then.

## Known gaps to watch

- No full-route native replay with identical inputs for the M18 routes.
- Stored derived stats the source menu would not reproduce are carried as stored.
- Browser page: physical devices, the Safari app and spoken screen-reader output untested.
- Version guard: name clues only; a renamed party evades it; JP saves not yet produced in play.
- Reports record absolute file paths (user is fine with that for now).
