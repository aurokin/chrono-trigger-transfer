# Windows and Steam Cloud verification plan (M40)

Written November 21, 2026, for the day the owner's Windows PC (haste, Windows side) is
free. **The session ran on December 3, 2026: Stages A, B and C passed and M40 is closed**
([record](../docs/implementation/m40-windows-cloud-validation.md)). The rest of this page
is the plan as written, with what happened noted. Times are the lead's estimates, not
measurements. The steps are in the [runbook](windows-session.md), which an agent with
computer use on that PC follows (owner, Nov 21).
[Milestones](project-completion.md) · [Cloud research](../docs/research/steam-cloud-import.md) ·
[check matrix](../data/steam_cloud_import.json) · [player guide](../docs/implementation/operator-guide.md#steam-cli)

## What was unverified on November 21

Gaps 1 to 4 were answered on December 3. Gap 5 was not run. Gap 6 stays: the owner has no
Steam Deck.

| # | Gap | Evidence today | Needs |
|---|---|---|---|
| 1 | The command on a real Windows machine | CI on `windows-latest` only; 1.2.2 has no CI run at all | Windows PC, no Steam |
| 2 | The browser page on Windows browsers | Chromium, Firefox, WebKit on macOS | Windows PC, no Steam |
| 3 | A converted save imported into Steam on native Windows | Proton on herb, offline, six played conversions | Windows PC with the game, Cloud OFF |
| 4 | Steam Cloud after an import: re-enable, conflict, transfer to a second device, recovery | Nothing run; client logs and Valve documents only | Windows PC and herb both online, owner approval |
| 5 | Save-list details: `meta.bin`/`common.bin` variants, manual slot 4, Resume (check N4) | Not run | herb offline only; **does not need the Windows PC** |
| 6 | Steam Deck | Nothing | A Deck, if the owner has one; otherwise it stays documented as unverified |

M40 closes on gaps 3 and 4: its remaining line is "an online Cloud import/conflict check and
a Windows or Steam Deck import". Gaps 1, 2 and 5 are not M40 but need the same machine or
the same session, so they ride along.

## Decisions

1. **Who runs it (decided Nov 21).** An agent with computer use on the Windows PC runs
   Stages A and B and the Windows half of Stage C from the runbook. The lead runs herb's
   half of Stage C over SSH and loads the returned DS save in the DS test core.
2. **Cloud window (owner: yes, Dec 3).** Stage C turns Cloud ON for app 613830 on the real
   account and puts herb's Steam online for that window, with the state before logged so
   it can be put back. Outside such a window both stay forbidden.
3. **How much of the Cloud matrix (the short set was run).** Stage C answers the player's
   question and closes M40. Stage D documents the Steam client's own conflict rules and
   adds about a day; it was not run.
4. **Steam Deck (owner, Dec 3: has none).** It stays documented as unverified.

## Risks

- **Game build.** Only build 11890051 is supported. On November 21, 2026 the public build
  of app 613830 was still 11890051 (third-party mirror of Steam's app data, not the Steam
  client), so a fresh Windows install should get the supported one. The runbook checks the
  executable hash before any Steam step and stops if it differs; that would become a
  separate task to qualify the new build. A copy of herb's executable is under ignored
  `local-data/roms/chrono-trigger/steam-pc/`.
- **First contact with the server.** herb's saves changed while offline and the server
  never saw those changes. The first online launch on either machine may download, upload
  or prompt. Stage C snapshots both machines first and records that launch as a check.
- **Real saves.** Every stage starts with a snapshot of the whole save folder, kept outside
  it. Converted test saves go into slot 2 only when slot 2 is expendable.
- **Nothing extra in the save folder.** Every top-level `.bin` there is uploaded. The
  snapshot tool refuses a snapshot root inside the save folder.
- **Untested tooling.** Both scripts ran only on macOS. The Windows lookup of the Documents
  folder in `steam_snapshot.py` has never executed; the runbook cross-checks it and has a
  `--folder` fallback.

## Preparation

- [x] Check kit, `scripts/m40_kit.py` (Nov 21): ten cases (version; the owner's pair both
      ways and back with its restoration file; preview; a folder name with kana and a
      space; a New Game+ save with a restoration file written in New Game+; two refusals;
      kana names; DS to Steam and back). `build` records the Mac's exit codes, output
      hashes and text with the released 1.2.2 wheel; `check` compares on the other machine.
      Checked on the Mac from a second folder: all ten the same.
- [x] Snapshot tool, `scripts/steam_snapshot.py` (Nov 21): locate, take, compare, restore,
      install one slot. Tested on synthetic folders only.
- [x] Runbook with the in-game checklist: [windows-session.md](windows-session.md).
- [x] Questions in [playthroughs.md](playthroughs.md): `WIN-CLI`, `WIN-PAGE`, `WIN-STEAM`,
      `CLOUD-SHORT`, `STEAM-N4`.
- [x] Kit built on koopa (Nov 21): `local-data/runtime-probe/m40-kit.zip`. It holds private
      saves, so it is not in git. Rebuild it if the scripts, the runbook or the release
      change: `uv run python scripts/m40_kit.py build --kit
      local-data/runtime-probe/m40-kit --work <empty folder> --wheel <released wheel>
      --ct-convert <ct-convert installed from that wheel> --steam-exe <pinned executable>
      --local-data local-data`. It writes `m40-kit.zip` beside the folder and prints its hash.
- [x] `m40-kit.zip` copied to the Windows PC as `C:\ct-m40\m40-kit.zip` and its hash
      checked against koopa's (Dec 3; the lead did it over SSH).
- [ ] Gap 5 (check N4) on herb, offline, as an ordinary delegated run.
- [x] A CI run once GitHub Actions accepts runs again: see the
      [release log](../docs/implementation/release-checklist.md#release-log).

## The session

Order chosen so that a short window still yields the most. Steps, commands and pass rules
are in the [runbook](windows-session.md).

| Stage | What | Needs | Time |
|---|---|---|---|
| A | The kit's ten cases against the Mac's hashes; a real terminal; the live page in Edge, Chrome and Firefox with the pixel headings at two zoom levels and forced colours | no Steam | 45 minutes |
| B | Executable hash; snapshot; DS to this PC's slot 2; load, play, save, fresh-load; trip back to DS; restore the original | the game, Cloud OFF | 1.5 hours |
| C | Server baseline; import then Cloud ON; transfer to herb and back; one conflict each way; recovery | owner's yes; herb online | 2 to 3 hours |
| D | Full matrix: checks N1, N2 and the rest of N3 | only if C leaves questions | about a day |

## What gets written afterwards

- One evidence page and JSON for the session (`docs/implementation/m40-windows-cloud-validation.md`,
  `data/m40_windows_cloud_validation.json`): names, hashes, builds, outcomes; no account
  identifier; no save bytes.
- Check statuses updated in `data/steam_cloud_import.json`; the player guide's Steam
  section and the README's limits rewritten from "unverified" to what was seen.
- M40 ticked in the milestone list if Stages B and C pass; the handoff updated.

All three were done on December 3, 2026.
