# M40: Windows and Steam Cloud

December 3, 2026, on the owner's Windows 11 PC ("WIN") and Linux machine ("HERB", Proton),
with the released 1.2.2 wheel from the [kit](../../plans/windows-verification.md) and Steam
build 11890051 (executable SHA-256 `8fe9d75e…00d7`) on both. Agents with computer use
followed the [runbook](../../plans/windows-session.md); nobody played by hand.
[Machine record](../../data/m40_windows_cloud_validation.json) has every hash, dialog and
deviation. Saves, snapshots, screenshots and Steam logs are private, under
`local-data/runtime-probe/m40-windows/` on the lead's Mac.

**Result: M40 closes.** A converted save loads, plays, saves and reloads in the Steam game
on Windows, converts back, survives Steam Cloud being switched on again and reaches a
second machine byte for byte. Steam Deck was not tested.

## The command and the page on Windows

- All ten kit conversions gave the Mac's exit codes, output hashes and text. The only
  difference is `\` for `/` in a printed path.
- Windows Terminal and the old console both print the plan and kana names correctly.
- In Edge 158, Chrome and Firefox 146 the page shows version 1.2.2, proposes SNES slot 1 →
  DS slot 1 for the owner's pair, and downloads the same file (`573c6d9b…049a`). Pixel
  headings are crisp at 100% and 150%. Edge and Firefox logged no page error and no failed
  request. Edge and Chrome were driven by hand; Firefox and the forced-colours check ran
  through the browsers' automation protocols. Slot states stay distinct by shape under
  emulated forced colours; a real Windows contrast theme was not tried.

## Steam on Windows, Cloud off

The converter took this PC's own slot 2 as the destination for the early DS save. In the
game, Load Game → slot 2 showed A Vanished Princess, 419 G, 00:57, Crono Lv 3, Lucca Lv 2
and Frog Lv 5 outside Manolia Cathedral, with the expected items, gear and techniques.
The agent entered the cathedral, saved, quit and loaded again in a fresh start (00:59).
Only slot 2, `common.bin`, `meta.bin` and the Resume file changed. The trip back exited 0
with nine values restored, and the returned DS save loads in melonDS DS at the same place
with the same party; its eight differing character bytes are the same eight the original
DS save shows after a load. The original folder was restored byte for byte.

## Steam Cloud

| Step | What happened |
|---|---|
| First contact | HERB had never synced. Going online uploaded its `common.bin` and `meta.bin` at once. Switching Cloud on for WIN then showed **File conflict**, and the launch a **Cloud Conflict** dialog (Cloud Save or Local Save; a choice is required to launch). Local Save uploaded WIN's five `.bin` files. |
| Import, then Cloud on | With Cloud off the import was installed, loaded and re-saved. Cloud on showed **Out of sync** and moved nothing until the game was started and closed; then slot 2, `common.bin` and `meta.bin` went up. No dialog. The bytes on disk never changed. |
| Arrival | HERB downloaded all five files at its next launch; every hash matched WIN. The save loaded there with the same party and gold. |
| Round trip | HERB re-saved; WIN received the three changed files with its game closed. Hashes matched. |
| Both changed | WIN saved with Cloud off, HERB saved and uploaded, WIN switched Cloud on: the same dialog. Cloud Save replaced WIN's three differing files with HERB's. |
| Recovery | Cloud off, restore the wanted snapshot, Cloud on, start and close the game: the server and then HERB held exactly that set. |
| Removing slots | Restoring a folder without the slot files does not remove them from the server: Steam downloads them again at the next launch. Deleting them while the game was running did: Steam logged `Delete OK` for each at exit. |

The conflict dialog names only two dates. It does not say which files differ, and the
first one was caused by bookkeeping files alone.

## Limits

- One build, one save, one account, two machines. Steam's rules for which side wins
  without a dialog were not mapped (check N1, most of N2), nor were the save-list details
  (N4).
- Where the runbook says "offline", WIN used the per-game Cloud switch; Steam on WIN was
  never restarted or taken offline. A separate second conflict from a fresh baseline (C6)
  was not run.
- Software keyboard input did not reach the game on Windows; the agents used the game's
  Touch Pad/Mouse interface. A game controller that reported a held direction had to be
  disconnected first.
- The server held nothing for this game before the session. It ends with HERB's own
  `common.bin` and `meta.bin` (490 bytes), which HERB uploads by itself whenever it goes
  online; the three test slot files were removed. Both save folders are byte for byte as
  they were, the switch is off on WIN and HERB is offline again.
