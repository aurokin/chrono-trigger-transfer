# Windows session runbook (M40)

For an agent with computer use on the owner's Windows PC. Why and how much:
[plan](windows-verification.md). Written November 21, 2026 and first run on Windows on
December 3, 2026 ([record](../docs/implementation/m40-windows-cloud-validation.md)); the
notes marked *Seen* come from that run.

You verify that Chrono Trigger Save Transport 1.2.2 behaves on Windows as it does on the
lead's Mac, and that a converted save works in the Steam game on Windows. You do not change
the converter. Anything that differs is a finding to write down, not something to fix.

## Rules

1. Work in `C:\ct-m40\` only. It must not be inside Documents, OneDrive or any synced
   folder. Never put a file into the game's save folder except the one slot file a step names:
   Steam Cloud uploads every `.bin` it finds there.
2. Saves, snapshots and the kit are private. Do not upload them anywhere, attach them to
   issues, or commit them. Do not write the Steam account name or ID in any note.
3. Install nothing except `uv` with Python 3.13 (user scope) and, if the owner agrees, the
   game itself. Use the browsers already installed. Change no Windows setting.
4. Steam: do not sign in or out, switch accounts, go offline or online, or change any
   setting, except the per-game Cloud switch at the steps that name it and the offline
   steps of Stage C. Stage C needs the owner's explicit yes in this session; without it,
   stop after Stage B.
5. Stop and report, without choosing anything, if: a Steam Cloud conflict dialog appears
   outside a step that expects one; the executable hash is not the supported one; the game
   shows a damaged or missing save; a command wants to overwrite a file you did not create.
6. The game must be closed whenever a script reads or writes the save folder.

## Kit

The lead builds `m40-kit.zip` with `scripts/m40_kit.py build` (on the Mac it is
`local-data/runtime-probe/m40-kit.zip`) and gives you the file and its SHA-256. It holds:

| File | Use |
|---|---|
| `saveconv-1.2.2-py3-none-any.whl` | the released converter |
| `m40_kit.py` | runs the same conversions as the Mac and compares hashes |
| `steam_snapshot.py` | snapshot, compare, restore the save folder; install one slot |
| `expected.json` | the Mac's exit codes, output hashes and printed text |
| `inputs\` | test saves (private) |
| `windows-session.md`, `windows-verification.md` | this runbook and the plan |

## Setup (PowerShell)

```powershell
mkdir C:\ct-m40; cd C:\ct-m40; mkdir evidence
Get-FileHash .\m40-kit.zip -Algorithm SHA256      # must equal the hash the lead gave
Expand-Archive .\m40-kit.zip .
winget install --id astral-sh.uv -e                # skip if `uv --version` already works
uv venv --python 3.13 venv
uv pip install --python .\venv\Scripts\python.exe .\m40-kit\saveconv-1.2.2-py3-none-any.whl
.\venv\Scripts\ct-convert.exe --version           # ct-convert 1.2.2
```

Record in `evidence\machine.txt`: Windows edition and build (`winver`), display scale, and
the versions of uv, Python and each browser you use.

## Stage A: the command and the page (no Steam)

**A1. Same conversions as the Mac.**

```powershell
.\venv\Scripts\python.exe .\m40-kit\m40_kit.py check --kit .\m40-kit `
  --ct-convert .\venv\Scripts\ct-convert.exe --work .\work-a --out .\evidence\stage-a-cli.json
```

Expected: every line says `same`, except `steam-there-and-back`, which says `NOT COMPARED`
until Stage B gives it the executable (so the exit code is 1 here). `DIFFERENT` is a
finding: the JSON holds both sides. Lines marked "stdout differs" are notes (for example
`\` instead of `/` in a printed path); copy them into your report.

**A2. A real terminal.** The check above captures output through a pipe. Once, by hand in
Windows Terminal, and once in the old console (`cmd.exe`):

```powershell
cd .\work-a\folder-with-kana-and-spaces\*
..\..\..\venv\Scripts\ct-convert.exe "Chrono Trigger (USA).srm" "Chrono Trigger (USA) (En,Fr).sav" --preview
```

Expected: the plan prints with no error and no garbled text. Screenshot both.
*Seen:* `cmd.exe` does not expand the `*` in `cd`; type the folder's name there.

**A3. The page.** In Edge, and in Chrome and Firefox if installed, open
<https://chrono-trigger-save-transport.vercel.app>:

1. The footer says Version 1.2.2.
2. Choose `m40-kit\inputs\owner.srm` and `owner.sav`. The page proposes SNES to DS.
3. Convert, then Download save. `Get-FileHash` of the download must equal
   `page_download.sha256` in `expected.json`.
4. Screenshot the converted page at browser zoom 100% and 150%. Look at the pixel headings:
   say whether they are crisp, soft or broken, and whether any text is clipped.
5. In Edge or Chrome only: DevTools → Rendering → emulate `forced-colors: active`.
   Screenshot. Slot states must still differ by shape (solid or dashed frame, the
   pointer beside the slot that continues), not only by colour.

*Seen:* a browser may ask where to save the download; save it under `C:\ct-m40\work-a\page\`.
An agent that cannot drive one of the browsers by hand may run steps 1 to 5 through that
browser's automation protocol in a fresh profile, and must say so in the report.

**Pass:** A1 as expected, A2 readable, A3 same bytes in every browser tried.

## Stage B: Steam on Windows with Cloud off

**B1. The game.** If Chrono Trigger is not installed, ask the owner before installing.
**Before its first launch on this PC**: Library → Chrono Trigger → Properties → General →
switch off "Keep games saves in the Steam Cloud for Chrono Trigger". Screenshot it off.
If the game has already been launched here with Cloud on, say so in the report and still
switch it off now.
*Seen:* installing shows the publisher's licence agreement, and the first launch runs a
Visual C++ setup step without asking for administrator rights.

**B2. The executable.** Find `Chrono Trigger.exe` under the Steam library
(`steamapps\common\...`) and read `buildid` in `steamapps\appmanifest_613830.acf`.

```powershell
Get-FileHash "<path>\Chrono Trigger.exe" -Algorithm SHA256
```

Supported: build `11890051`, SHA-256
`8fe9d75e4cdc279645c5bc932fc163fd67147255fc0c673ac45bbf0a6d2e00d7`. (On November 21, 2026
the public build was still 11890051.) If it differs, record both values and stop Stage B.
Otherwise run A1 again with `--steam-exe "<path>\Chrono Trigger.exe"`, `--work .\work-b`
and `--out .\evidence\stage-b-cli.json`. Expected: every line `same`, exit code 0.

**B3. The save folder.**

```powershell
.\venv\Scripts\python.exe .\m40-kit\steam_snapshot.py locate
Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\Chrono Trigger'
```

Both must name the same folder; if the script fails, pass the second one as `--folder` to
every later command and report the failure. If the folder has no `save_01.bin` (manual
slot 2), start the game, begin a new game, reach the first place the game lets you save,
save to slot 1 and to slot 2, and quit from the game's menu. Record the keys you used.
*Seen:* `locate` exits 1 until the game has been started once, because the folder does
not exist yet. The opening cannot be skipped. Keys sent by software did not reach the
game, and a connected game controller that reports a held direction pins the cursor;
choosing **Touch Pad/Mouse** under Interface when starting a new game lets every step be
done with clicks (drag with the left button to walk).
If slot 2 holds a save the owner cares about, ask which slot to use instead and adjust the
file name (`save_00.bin` is slot 1, `save_01.bin` slot 2; never use `save_03.bin`).

**B4. Snapshot.**

```powershell
.\venv\Scripts\python.exe .\m40-kit\steam_snapshot.py take --to C:\ct-m40\snapshots --label b-original
```

**B5. Convert DS to this PC's slot 2.**

```powershell
mkdir stage-b\to-steam, stage-b\played
copy .\snapshots\<b-original>\files\save_01.bin .\stage-b\save_01.bin
copy .\m40-kit\inputs\early-ds.sav .\stage-b\ds.sav
cd stage-b
..\venv\Scripts\ct-convert.exe ds.sav save_01.bin --source-slot 1 --destination-slot 2 `
  --steam-exe "<path>\Chrono Trigger.exe" --out to-steam\save_01.bin --report to-steam.json
cd ..
```

If the converter refuses this PC's slot as a destination, keep the exact message, then
repeat with `m40-kit\inputs\herb-steam-slot2.bin` copied as `stage-b\save_01.bin` (a save
made on the owner's Linux machine). That output must hash to the `fwd/save_01.bin` value
of `steam-there-and-back` in `expected.json`. Say in the report which destination was used.

**B6. Install and play.**

```powershell
.\venv\Scripts\python.exe .\m40-kit\steam_snapshot.py install .\stage-b\to-steam\save_01.bin --as save_01.bin
```

Start the game. Choose Load Game and slot 2 yourself; do not use Resume. The DS save that was
carried has gold 419, play time 00:57 and a level 3 leader, with Crono, Lucca and Frog as
its party on the world map. Gold, play time, names and levels must match. For party and
place, write down what the game shows next to what `to-steam.json` says was moved and
kept; a difference there is something to report, not by itself a failure. Then:

1. Open the menu: items, equipment and techniques open without an error.
2. Walk, enter one place, win one battle if one is near.
3. Save to slot 2. Quit the game completely.
4. Start it again, Load slot 2: same party and gold as when you saved, play time later.

Screenshot the load screen, the status screen and the screen after the fresh load.

**B7. Snapshot and the trip back.**

```powershell
.\venv\Scripts\python.exe .\m40-kit\steam_snapshot.py take --to C:\ct-m40\snapshots --label b-played
.\venv\Scripts\python.exe .\m40-kit\steam_snapshot.py compare .\snapshots\<b-original> .\snapshots\<b-played>
copy .\snapshots\<b-played>\files\save_01.bin .\stage-b\played\save_01.bin
cd stage-b
..\venv\Scripts\ct-convert.exe played\save_01.bin ds.sav --source-slot 2 --destination-slot 1 `
  --steam-exe "<path>\Chrono Trigger.exe" --restoration-file to-steam\save_01.bin.restoration.json `
  --out from-steam.sav --report from-steam.json
cd ..
```

Record the comparison (the game may also rewrite `meta.bin`, `common.bin` and the Resume
file `save_03.bin`; any other change is a finding) and the converter's full output. The
lead loads `from-steam.sav` in a DS emulator afterwards.

**B8. Put the original back.**

```powershell
.\venv\Scripts\python.exe .\m40-kit\steam_snapshot.py restore .\snapshots\<b-original> --to C:\ct-m40\snapshots
```

Start the game, Load slot 2: it is the save from before the import. Quit.
*Seen:* the game rewrites `common.bin` on that start even without a save. Run the same
`restore` once more with the game closed; `compare` must then say `same files`.

**Pass:** the imported save loads, plays, saves and loads again in a fresh start; the trip
back converts or refuses with a sentence a player can act on; the original is back.

## Stage C: Steam Cloud, short set (owner's yes required)

Two machines take turns: this PC (WIN) and the owner's Linux machine (HERB, run by the
lead over SSH). Never both at once. Take a snapshot on a machine before and after each of
its turns, with `--cache "<Steam>\userdata\<id>\613830\remotecache.vdf"` when that file
exists, and screenshot the game's Cloud status line in the Steam library each time.

| Step | Machine | Do | Record |
|---|---|---|---|
| C1 | WIN | Cloud on, start the game, quit, wait for the sync to finish | which files arrived or left; any dialog |
| C2 | WIN | Cloud off; import as in B5 and B6; quit; Cloud on with the game closed | upload, download or dialog; the bytes on disk afterwards |
| C3 | HERB | go online, start the game, quit | every file's hash against WIN's last snapshot |
| C4 | HERB | load the imported slot, save, quit; then WIN starts the game and quits | hashes on both sides |
| C5 | both | change slot 2 on both while WIN is offline; reconnect; choose the local set | what the dialog offered; resulting bytes |
| C6 | both | repeat C5 from a fresh baseline and choose the server's set | the same |
| C7 | WIN | Cloud off; restore the wanted snapshot; Cloud on | whether the server ends with exactly that set |
| C8 | both | HERB back offline; restore the owner's own saves on both | final snapshots |

**Pass:** the imported save survives switching Cloud back on and arrives byte-identical on
the other machine, or the exact condition under which it does not is written down; an
unwanted outcome is undone from a snapshot.

*Seen (December 3, 2026):*

- Two machines that have each played without syncing conflict on first contact, over
  `common.bin` and `meta.bin` alone. Expect the Cloud Conflict dialog at C1 and decide
  beforehand which side to keep; bring HERB online only at C3.
- Switching Cloud on moves nothing by itself. A changed folder uploads when the game is
  next started and closed. A machine that is online can receive files with its game closed.
- "While WIN is offline" in C5 and C6 was done with the per-game Cloud switch off, so
  Steam on WIN never restarted. C1 served as the local choice and C5 as the server's.
- C8 as written cannot remove slot files from the server: a slot file missing from a
  restored folder is downloaded again at the next launch. Deleting the test slots while
  the game sat at its title screen, then closing it, did remove them (`Delete OK` in
  Steam's cloud log). The game's `common.bin` and `meta.bin` stay on the server.

Stage D (the full matrix: checks N1, N2 and the rest of N3 in
`data/steam_cloud_import.json`) runs only if the lead asks for it.

## Hand back

Zip `C:\ct-m40\evidence`, `stage-b` and `snapshots` and give the file to the owner for the
lead's Mac (`local-data/runtime-probe/m40-windows/`). It contains private saves: no cloud
drive, no chat upload. Leave `C:\ct-m40\` in place until the lead confirms receipt.

Your final message states, per step: pass, fail or not run; each hash that was compared
and whether it matched; every refusal or error sentence in full; every dialog Steam
showed; the build and executable hash; what you installed or switched; and anything this
runbook got wrong.
