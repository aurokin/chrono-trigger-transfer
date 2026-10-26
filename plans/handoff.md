# Handoff

Updated October 25, 2026. Overwrite this file at the end of each session; keep it
under 80 lines. Dated handoffs from before the process change are in
[archive/](archive/).

## State

- **1.0.0 release candidate** on master. Closed: M1–M36, including M29 (manual CI run
  40270190399 green on Linux, macOS and Windows; workflow disabled again). Publishing is the
  user's call; the user chose a release over more game versions once gaps are verified.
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
  Oct 25 with M32/M34/M35 (live check: Chromium and Firefox match CLI bytes). Redeploy steps
  in `docs/implementation/web-page.md`; deploy folder `~/workspace/chrono-trigger-save-transport-deploy`
  (outside git; keep the Vercel project disconnected from Git).
- Owner assets: European DS, Japanese DS, Japanese SFC (and sample ROM), PlayStation FF
  Chronicles images in ignored `local-data/roms/chrono-trigger/` (hashes in
  `data/version_assets.json`, from Pluto via mander); the owner's own USA SNES and DS
  saves are corpus entries `owner_snes_s1`, `owner_ds_s1`.
- T0 green at 100% coverage with and without private data (run with real exit codes);
  release check 1,040 pass, 0 fail, 0 unavailable, complete.
- Herb (owner's CachyOS box) is approved for Linux work and tests: clone at
  `~/code/chrono_trigger_transfer`; Linux T0 passed Oct 25. No Steam game may be launched on
  herb until the owner says so (another agent plays there); emulators and files are fine.
  To restore on herb when Steam is free: Chrono Trigger's per-game Steam Cloud setting
  (turned OFF by the M37 agent before the hold; originally ON). Its first-launch attempt also
  left Visual C++ setup logs and `steam_autocloud.vdf` in the game's Proton prefix; backup in
  `~/workspace/ct-m37/` on herb.
- Orchestration: agents run as GPT-6.1-Sol (high) via T3 `delegate_task`; web design work by
  Claude Opus 5.5 (high) only (user rule). Briefs under `local-data/runtime-probe/*/brief-*.md`.

## Next

1. Browser page: design rounds 1–6 and engine rounds 1–4 merged and deployed (wheel
   sha256 3ec2ab08…; round 6 fixed QA's error-detail, announcer and contrast findings). The page reads structured version signals (no text parsing), nudges a
   wrong-version SNES destination before Convert and offers a one-click version switch. A
   DS → SNES destination whose names the chosen `--snes-version` cannot read is refused in
   CLI and browser (wrong version garbles names in game, confirmed on the JP ROM). Live
   checks: six-flow e2e locally; live Chromium forward/reverse and both JP-SFC flows (source
   and destination) match CLI bytes. Mock-only: DS-name refusal and no-suggestion paths.
   Steam: M37 part A merged (container); native controls on herb
   (`local-data/runtime-probe/versions-20261025/m37/native-herb.sh`, not yet run) wait until
   a Steam game may run there; then M38–M41.
2. Oct 25 Sol round (briefs `local-data/runtime-probe/pending-20261025/`): merged CLEAN3
   (DeSmuME truncated-payload crash in browser inspect fixed; 0 broken links), QA-WEB
   (Firefox/WebKit/mobile/drag-drop/axe: 89 cases, 68 downloads match CLI; 3 page findings
   sent to Opus design round 6, brief `web-20261025/brief-design6.md`), M38A (Steam adapter,
   offline), M18R (identical-input segments for routes 5/6/7/9; no full route, gap open).
   EGG: the route-7 Time Egg divergence is party-dependent Gaspar dialogue, not a converter
   defect (roster swaps reverse it; both directions award one Egg and reload exactly).
   Future identical-input replays must match active parties. TE: Third Eye dodge 93–94/100
   in all four groups (no defect). M18R2: matched-party checkpoints on routes 5/6/7/9, no full route; release
   notes narrowed. DIV: both M18R2 divergences are native-control history (route 9 `0B6`
   = Lucca's confiscation flag, native kept a different stash owner; route 7 full 99-stacks
   change shop inputs), reproduced and reversed with byte controls; no converter defect.
3. Release: the user's call.

## Known gaps to watch

- No full-route native replay with identical inputs for the M18 routes.
- Stored derived stats the source menu would not reproduce are carried as stored.
- Browser page: mobile, the Safari app, screen readers and real drag-and-drop untested.
- Version guard: name clues only; a renamed party evades it; JP saves not yet produced in play.
- Reports record absolute file paths (user is fine with that for now).
