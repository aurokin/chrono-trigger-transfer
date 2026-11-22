# Windows and Steam Cloud verification plan (M40)

Written November 21, 2026, for the day the owner's Windows PC (haste, Windows side) is
free. Nothing here has been run. Times are the lead's estimates, not measurements.
[Milestones](project-completion.md) · [Cloud research](../docs/research/steam-cloud-import.md) ·
[check matrix](../data/steam_cloud_import.json) · [player guide](../docs/implementation/operator-guide.md#steam-cli)

## What is unverified today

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

## Decisions the owner makes first

1. **Hands or remote.** In-game steps on Windows need hands (no input harness exists for
   Windows). File steps can be the owner running one prepared script, or the lead over SSH
   if OpenSSH is enabled on the Windows side. Default: prepared scripts, owner runs them.
2. **Cloud window.** Stage C turns Cloud ON for app 613830 on the real account and puts
   herb's Steam online for that window. Both are forbidden today (herb stays offline while
   the owner's other work runs). Stage C needs an explicit yes on the day.
3. **How much of the Cloud matrix.** Recommended: the short set in Stage C, which answers
   the player's question and closes M40. The full matrix (Stage D) documents the Steam
   client's own conflict rules and adds about a day.
4. **Steam Deck.** Have one or not.

## Risks to settle before the session

- **Game build.** Only build 11890051 is supported. A Windows install downloads the current
  build, and herb going online may update its copy. Before the session: look up the current
  public build of app 613830; keep a copy of herb's pinned executable under ignored
  `local-data/`; set the game to update only on launch. If Windows has a newer build, the
  converter refuses it: record the build and executable hash, do gaps 1 and 2 only, and open
  a separate task to qualify the new build.
- **First contact with the server.** herb's saves changed while offline and the server
  never saw those changes. The first online launch on either machine may download, upload or prompt. Stage C
  step 1 backs up both machines first and treats that first launch as a recorded check, not
  as setup.
- **Real saves.** The account's own Steam saves are the test material's neighbours. Every
  stage starts with a full folder backup and hashes, kept outside the synced folder.
  Converted test saves go into slot 2 only when slot 2 is expendable; otherwise create one.
- **Nothing extra in the save folder.** Every top-level `.bin` there is uploaded. Backups,
  reports and restoration files live elsewhere.

## Preparation without the Windows PC (lead; about half a day)

- [ ] Kit for the owner: a PowerShell script that installs the released wheel into a fresh
      environment, converts a fixed set of saves (owner SNES/DS pair both ways, a New Game+
      pair with its restoration file, a Japanese pair), hashes the outputs and writes one
      JSON report next to the expected hashes from macOS. Paths with spaces and a
      OneDrive-redirected Documents folder are part of the set.
- [ ] Snapshot scripts (PowerShell for Windows, shell for herb): hash every file in the
      game's save folder and copy `remotecache.vdf`, into a dated folder outside the sync
      root.
- [ ] A one-page checklist for the in-game steps (load slot, check party, location, gold
      and play time, play to a save point, save, quit, fresh-load).
- [ ] Questions written in [playthroughs.md](playthroughs.md): `WIN-CLI`, `WIN-PAGE`,
      `WIN-STEAM`, `CLOUD-SHORT` (and `CLOUD-FULL` if chosen), each with its pass rule.
- [ ] Gap 5 (check N4) on herb, offline, as an ordinary delegated run.
- [ ] A CI run for 1.2.2 once GitHub Actions accepts runs again (Linux and Windows).

## The session, in the order that gives the most if time runs short

### Stage A: no Steam (about 45 minutes)

1. Run the kit script. **Pass:** every output hash equals the macOS hash; `ct-convert
   --version` says 1.2.2; refusals print the same sentences.
2. Open the live page in Edge, Chrome and Firefox; convert the owner's pair; compare the
   download hash with the kit's expected hash. Look at the pixel headings at 100% and 150%
   display scale and in a Windows contrast theme. **Pass:** same bytes in all three; text
   readable; slot states still told apart by shape in the contrast theme. Screenshots go in
   the session folder.

### Stage B: Steam on Windows, Cloud OFF (about 1.5 hours)

1. Install the game. **Before the first launch** decide with the lead whether to capture
   the server's set (launch once with Cloud ON, exit, snapshot) or to stay off the server
   (Cloud OFF first). Recommended: stay off; the server baseline belongs to Stage C.
2. Record the build and executable hash; snapshot the save folder; confirm the folder is
   where `[Environment]::GetFolderPath('MyDocuments')` says.
3. If no manual save exists, start a game, save to slots 1 and 2, quit, snapshot.
4. DS → Steam: convert the owner's DS save into slot 2 with `--steam-exe`; install only
   that file; verify its hash. Load it through Load (not Continue), check it against the
   checklist, play to a save point, save to the same slot, quit, fresh-load.
5. Steam → DS: convert that played Steam save back onto the DS save with the restoration
   file; load the result in the DS test core on the Mac.
6. Restore the step-2 snapshot and fresh-load the original slot (recovery rehearsal,
   offline half of check N6).
   **Pass:** both loads show the expected party, place, gold and time; save and
   fresh-reload work; `meta.bin`, `common.bin` and the other slots are byte-identical
   except where the game itself rewrote them; the restored folder equals the snapshot.

### Stage C: Cloud, short set (about 2 to 3 hours; owner approval; herb online)

Game closed on every device; snapshots of both machines first; one machine acts at a time.

1. **Baseline.** Windows: Cloud ON, launch, quit, wait for sync, snapshot. That is the
   server's set as Windows sees it. Record any prompt.
2. **Import, then re-enable** (check N3): Cloud OFF, import the converted save as in
   Stage B, accept it in game, quit. Cloud ON with the game closed. Record whether Steam
   uploads, prompts or downloads, and which bytes are on disk afterwards.
3. **Second device** (check N5): put herb online, launch, quit. Compare every file's hash
   with Windows; load the imported slot on herb, save, quit; back on Windows launch and
   compare again.
4. **Conflict, both directions** (check N3): change the same slot on both machines while
   one is offline; reconnect; once choose the local set, once the server's set, each on an
   expendable baseline.
5. **Recovery** (check N6): after the unwanted side of step 4 won, restore the wanted set
   from the snapshot with Cloud OFF, re-enable, confirm the server ends with exactly that set.
6. Put herb's Steam back offline; restore the owner's real saves on both machines.
   **Pass:** the imported save survives re-enabling Cloud and arrives byte-identical on the
   second device, or the exact condition under which it does not is written down; a wrong
   outcome is recoverable from the snapshot. A prompt is an acceptable outcome if choosing
   the local set works.

### Stage D: full Cloud matrix (optional; about a day)

Checks N1 (seven time, size and content variants, on Windows and on Proton), N2 (added,
stray and deleted files) and the rest of N3, as listed in the check matrix. These describe
the Steam client, not the converter; run them only if Stage C shows behaviour the guide
cannot explain to a player in a few lines.

## What gets written afterwards

- One evidence page and JSON for the session (`docs/implementation/m40-windows-cloud-validation.md`,
  `data/m40_windows_cloud_validation.json`): names, hashes, builds, outcomes; no account
  identifier; no save bytes.
- Check statuses updated in `data/steam_cloud_import.json`; the player guide's Steam
  section and the README's limits rewritten from "unverified" to what was seen.
- M40 ticked in the milestone list if Stages B and C pass; the handoff updated.

## Size at a glance

| Part | Who | Time |
|---|---|---|
| Preparation | lead and agents | about half a day, before the PC is free |
| Stage A | owner runs a script, three browsers | 45 minutes |
| Stage B | owner in game, lead on files | 1.5 hours |
| Stage C | owner in game on Windows, lead on herb | 2 to 3 hours |
| Stage D (optional) | same | about a day |
