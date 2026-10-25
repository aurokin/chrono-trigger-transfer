# Handoff

Updated October 25, 2026. Overwrite this file at the end of each session; keep it
under 80 lines. Dated handoffs from before the process change are in
[archive/](archive/).

## State

- **1.0.0 release candidate** on master (`ct-convert --version`). M1–M31 are closed
  except M29 (cross-platform CI run), which waits on the user. Publishing is the user's
  call; the user chose a release over more game versions once every gap is verified.
- Oct 25 additions: the opt-in `--unlock-new-game-plus` title unlock (M30,
  `docs/implementation/title-unlock-validation.md`) and a static browser page (M31,
  `web/`, `scripts/build_web.py`, `docs/implementation/web-page.md`): the tested wheel
  runs in the browser via Pyodide in a module worker; outputs match the CLI byte for
  byte. All web design work is by Claude Opus 5.5 (high), per the user; engine by
  GPT-6.1-Sol. Design spec `web/DESIGN.md`; contract under
  `local-data/runtime-probe/web-20261025/contract*.md`.
- Records: `docs/implementation/release-readiness-validation.md`
  (`data/release_readiness.json`), `hardening-validation.md`
  (`data/hardening_validation.json`), M18 `m18-late-play-validation.md`; release notes
  `docs/release-notes-1.0.0.md`; `CHANGELOG.md`; MIT `LICENSE`.
- Defaults are the campaign profiles (`chrono_trigger.{ds,snes}.campaign`); `*.default`
  keeps the template's story. World saves and save-point field saves through `D6`,
  New Game+ included.
- Oct 24–25 converter fixes, each with a failing-before regression test: campaign DS →
  SNES keeps the DS bag order (`8ba92dc`); DS `0x2137` bit 7 Blackbird latch cleared
  outside `CF`–`D1` (`be2d178`); first-cycle sidecar captures its `00` cycle marker
  (`0f17c86`); each platform's own derived stats at the caps (`c629a1d`); DS-only
  Blackbird stash pieces recovered on SNES return to the DS bag (`03c5e28`), only when
  the gear was still confiscated at export (`5af6b36`, release review).
- Played after those fixes: DS-only gear through the Blackbird both ways and equipped
  from the bag; Gold Earring (capped and uncapped) and Third Eye both ways; slots 2 and
  3 from the file menu; a SNES New Game+ opening on DS to the first save point.
- T0 green at 100% coverage with and without private data; run T0 with real exit codes
  (a `| tail` pipe hid a coverage failure for four commits on Oct 24). Release check:
  98 frozen campaign cases, 1,040 pass, 0 fail, 0 unavailable, complete.
- Orchestration: agents run as GPT-6.1-Sol (high) via T3 `delegate_task` (user's choice;
  on "model at capacity" retry or relaunch on the same model). Briefs live with the
  evidence (`local-data/runtime-probe/*/brief-*.md`). Agents write only under their own
  `local-data` dirs or their own worktree branch; the lead reviews, re-checks, fixes,
  records and commits.
- Optional title unlock implemented on `t3/ngplus-unlock-probe` for lead review;
  no push, tag or publication. `--unlock-new-game-plus` owns only the declared
  title byte and DS settings checksum, gated by source completion proofs. No proof
  returns a warning/report without writing a save or sidecar. Defaults unchanged.
  Native before/after reproduction and both title/start controls pass; see
  `docs/implementation/title-unlock-validation.md` and `data/title_unlock_validation.json`.
- Owned emulator sessions stopped; all assigned ports are free. Both new-cycle world
  saves were frozen and freshly reloaded (DS reports its eight known opaque bytes).

## Next

1. **M29:** the GitHub CI workflow is disabled (not only manual); the user re-enables it
   (or allows `gh workflow enable ci.yml`), then run it once on master: Linux, macOS,
   Windows.
2. **Release:** the user's call (tag, build, publish). The page is live on Vercel
   (user's host): <https://chrono-trigger-save-transport.vercel.app>, project
   `chrono-trigger-save-transport`; redeploy steps in `docs/implementation/web-page.md`
   (token via `with-secret vercel`). The repository stays private; outside links in
   `web/assets/site-links.js` are empty.
3. **Lead review:** integrate the optional title unlock branch after reviewing
   `local-data/runtime-probe/ngplus-unlock-20261025/work/report.md`.
4. **Later:** more game versions (battery saves only).

## Known gaps to watch

- No native replay with identical inputs for the M18 routes.
- Third Eye dodge rate not sampled (battle rebuilds evade on both platforms).
- A stored derived stat the source menu would not reproduce is carried as stored; a DS
  battle reads stored max HP and defense (edited or unusual saves only).
- The converted New Game+ file's attract sequence differs from a finished file's;
  cause not isolated (other file-level settings still stay the template's).
- Reports record absolute file paths; the user is fine with that for now.
- Browser page: live site passes headless Chromium, Firefox and WebKit; mobile, the
  Safari app, screen readers by ear and real drag-and-drop untested; ~530 MB memory.
  Keep the Vercel project disconnected from Git (a Git build of the repo root 404s).
- Experimental profile recommendations (keep most; two retirement candidates) are in
  `local-data/runtime-probe/release-20261024/cleanup/report.md`; nothing removed.
