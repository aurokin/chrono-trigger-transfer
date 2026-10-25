# Handoff

Updated October 25, 2026. Overwrite this file at the end of each session; keep it
under 80 lines. Dated handoffs from before the process change are in
[archive/](archive/).

## State

- **1.0.0 release candidate** on master. Closed: M1–M32, M34, M35; open: M29 (cross-platform
  CI, the GitHub workflow is disabled). Publishing is the
  user's call; the user chose a release over more game versions once gaps are verified.
- Records: `docs/implementation/{release-readiness,hardening,title-unlock,m18-late-play}-validation.md`,
  `docs/implementation/web-page.md`, `docs/research/other-versions-evaluation.md`,
  `docs/release-notes-1.0.0.md`, `CHANGELOG.md`, MIT `LICENSE`.
- Defaults: campaign profiles (`chrono_trigger.{ds,snes}.campaign`); `*.default` keeps the
  template's story. World and save-point saves through `D6`, New Game+ included. Opt-in
  `--unlock-new-game-plus` (M30). Version guard warns on non-USA names (M35).
- Oct 25: SNES bag order (ordinary and key items) returns after SNES → DS → SNES (M34;
  the owner's own save round-trips except sub-second frames and checksum). **European DS
  (YQUP rev 0) supported** (M32, `docs/implementation/european-ds-validation.md`); the DS
  name codec reads the full 16-byte record and the 47 French keyboard codes (fixes USA
  French mode too); names the SNES cannot hold return exactly through the sidecar.
- **Browser page** (M31, `web/`, design by Claude Opus 5.5 high, engine by GPT-6.1-Sol):
  live at <https://chrono-trigger-save-transport.vercel.app> (public, user OK). It still
  serves the build from before M32/M34/M35: the last redeploy failed because the Proton Pass
  session is stale (`with-secret` asks the owner to run `secrets-bootstrap`). Redeploy steps
  in `docs/implementation/web-page.md`; deploy folder `~/workspace/chrono-trigger-save-transport-deploy`
  (outside git; keep the Vercel project disconnected from Git).
- Owner assets: European DS, Japanese DS, Japanese SFC (and sample ROM), PlayStation FF
  Chronicles images in ignored `local-data/roms/chrono-trigger/` (hashes in
  `data/version_assets.json`, from Pluto via mander); the owner's own USA SNES and DS
  saves are corpus entries `owner_snes_s1`, `owner_ds_s1`.
- T0 green at 100% coverage with and without private data (run with real exit codes);
  release check 1,040 pass, 0 fail, 0 unavailable, complete.
- Orchestration: agents run as GPT-6.1-Sol (high) via T3 `delegate_task`; web design work by
  Claude Opus 5.5 (high) only (user rule). Briefs under `local-data/runtime-probe/*/brief-*.md`.

## Next

1. Owner: `secrets-bootstrap` (or approve the lead running it), then redeploy the page.
2. Owner: re-enable the CI workflow for M29.
3. Japanese DS (M33 per the evaluation; ROM local), then Japanese SFC; Steam as a separate track.
4. Release: the user's call.

## Known gaps to watch

- No native replay with identical inputs for the M18 routes; Third Eye dodge rate unsampled.
- Stored derived stats the source menu would not reproduce are carried as stored.
- Browser page: mobile, the Safari app, screen readers and real drag-and-drop untested.
- Version guard: name clues only; a renamed party evades it; JP saves not yet produced in play.
- Reports record absolute file paths (user is fine with that for now).
