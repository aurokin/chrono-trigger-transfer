# Handoff

Updated October 27, 2026. Overwrite each session; keep under 80 lines. Older: [archive/](archive/).

## State

- **1.0.0 released** (tag `v1.0.0`). Closed: M1–M36, including M29 (manual CI run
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
2. Steam: M37 closed Oct 26 (native controls on herb, Steam offline; no-op and HP edit
   accepted; `docs/implementation/steam-native-validation.md`). M38 part A merged (offline
   adapter, bounded writer, not in the release surface) and part B (gold/time fields, more
   write families accepted natively), C (early DS → Steam played on herb) and D (Steam → DS,
   5D/6C, exact-export sidecar) and E (played-return guards, vehicle map; NG+/vehicles still
   refused) merged. M39A: natural Steam corpus through `4C` (21 saves, DS-paired; herb restored).
   STEAM-UNK explained 228 of 258 unknowns; STEAM-NAT played six converted outputs and
   played returns natively. M39B partial: native 4D/4E; resume from the Medina save
   (`steam-m39b-validation.md`). PRISON2 resolved the last 30 from Steam scripts. Oct 27
   swarm (`docs/research/steam-*.md`) + SW-INT integrated into the experimental converter
   (`steam-integration-validation.md`; 14 ordered herb checks). M39C: natural Steam corpus to
   Tata `5D`, both 5D conversions played (`steam-m39c-validation.md` has resume steps).
   STEAM-CHK/ARCH: 7 more outputs and D5 Epoch round trips pass natively; NG+ needs latch/count
   mapping, late Steam→DS save-disable at B4, late field locals, Arena prerequisites. Herb Steam stays
   offline while Control plays on haste; never restart or sign out the client there.
3. Browser page: design rounds 1–6 and engine rounds 1–4 live (wheel sha256 3ec2ab08…).
   Structured version signals; a DS → SNES destination with names unreadable in the chosen
   `--snes-version` is refused in CLI and browser. Redeploy after any change to src/ or web/.

Oct 25–26 Sol round (briefs `local-data/runtime-probe/pending-20261025/`): CLEAN3, QA-WEB
(fixes via Opus design round 6), M38A, M18R, EGG, TE, M18R2, DIV, RCA, all merged. M18
late routes have matched-party replay checkpoints, no full route; every divergence found
(Time Egg, `0B6`, shop) traced to native-control history, not the converter. Third Eye
dodge 93–94/100 in all four groups. Future identical-input replays must match parties and
pre-confiscation history; the user accepted leaving full-route replay open.

## Known gaps to watch

- No full-route native replay with identical inputs for the M18 routes.
- Stored derived stats the source menu would not reproduce are carried as stored.
- Browser page: physical devices, the Safari app and spoken screen-reader output untested.
- Version guard: name clues only; a renamed party evades it; JP saves not yet produced in play.
- Reports record absolute file paths (user is fine with that for now).
