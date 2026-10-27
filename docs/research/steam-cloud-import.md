# Steam Cloud import procedure — M40 research

October 27, 2026. **Existing-slot offline import is established on herb; online
reconciliation remains unverified. M40 stays open.** This session only read files
on herb; it did not launch Steam/the game, change settings, or contact the account's
Cloud storage. Detailed provenance, reproduction, procedure and check matrix:
[steam_cloud_import.json](../../data/steam_cloud_import.json).
**E** = established (documentation, client files or cited native/code evidence);
**P** = proposed operator precaution; **N** = needs the specified native check.

## What syncs and where

**E — cached app configuration and actual client logs agree:** app `613830` uses
Auto-Cloud root `WinMyDocuments`, path `My Games/Chrono Trigger`, pattern `*.bin`,
Windows platform restriction; quota 10 MiB / 128 files. No recursive flag or root
override is present; nested-directory behavior is untested. Every top-level `.bin`
is eligible, including `meta.bin`, `common.bin`, Resume and stray backup files.
Keep all backups/conversion reports/sidecars outside this folder. `UserDefault.xml`
and `steam_autocloud.vdf` do not match this rule. Valve identifies the latter as a
client-created marker; herb's contains an account ID, not a save list or sync switch.
[Steamworks Cloud](https://partner.steamgames.com/doc/features/cloud#steam-auto-cloud).

**E — Windows root definition; N — native Windows confirmation:** use the actual
Documents known folder, then `My Games\Chrono Trigger`. PowerShell can locate it:
`Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\Chrono Trigger'`.
Do not assume `C:\Users\NAME\Documents` when redirected to OneDrive or another disk.
[Microsoft's folder-location guidance](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_psmodulepath).

**E — herb; N — Steam Deck device confirmation:** use the active library's
`steamapps/compatdata/613830/pfx/drive_c/users/steamuser/Documents/My Games/Chrono Trigger/`.
Herb's library is `~/.local/share/Steam/`; `My Documents` links to `./Documents`.
The client resolves the Windows Cloud rule into that Proton prefix. Deck users
should inspect the actual prefix in Desktop Mode, including alternate libraries
or a custom compatibility-data path; the host's `~/Documents` is not this location.
[Valve Proton FAQ](https://github.com/ValveSoftware/Proton/wiki/Proton-FAQ#how-does-proton-manage-wine-prefixes).

**E — local cache, not a second installation target:**
`<Steam>/userdata/<account-id>/613830/remotecache.vdf` records relative save paths,
root `2`, size, `localtime`, `time`, `remotetime`, SHA-1 and sync/platform state.
Four archived entries match file sizes, mtimes and hashes exactly; remote times
and change number are zero. Live app userdata is now absent after prior cleanup;
this establishes nothing about server contents. Put imports in Documents/the
prefix, never in `userdata/.../remote`; preserve cache files for diagnostics.

**E — timing and conflict limits:** Valve documents session-boundary sync and
possible conflicts after offline play. Herb logs detect SHA mismatches, scan new
matching files and update the local cache even with sync disabled/offline.
“Persisting … to the cloud” followed by failed sync is not upload evidence.
**N:** the client's complete conflict algorithm, timestamp/size fast paths, deletion
handling, and outcomes for newer/older/equal-time offline replacements are unknown.
Neither changing filesystem mtime nor `meta.bin`'s `savedTime` guarantees precedence.
[Valve's conflict guidance](https://help.steampowered.com/en/faqs/view/68d2-35ab-09a9-7678).

## Import on either platform

1. **P/E:** Close Chrono Trigger on every device. Before any reconciliation, copy
   and hash the whole local save folder to a separate backup location. If an online
   baseline is desired, obtain the owner's authorization first, finish sync, and
   back up that resulting folder separately. An offline-only baseline is valid;
   its relationship to the server remains unknown.
2. **P/E:** With the game closed, disable per-game Cloud in Properties → General;
   verify OFF. Offline Mode alone delays synchronization rather than preventing
   future upload. Exit Steam for installation; preserve a copy of app-613830
   userdata if present. These are operator instructions, not actions run on herb.
3. **E/N:** Choose an already populated manual slot. If none exists, create and
   fresh-load one with Cloud OFF, exit, then back up the resulting complete folder.
   UI slots 1/2 are `save_00.bin`/`save_01.bin` (native proof). Code swaps internal
   indices 3/20: manual slot 4 is `save_20.bin`; `save_03.bin` is Resume. Special-slot
   native controls remain open. Use the confirmed first two slots for this recipe.
4. **E/P:** Replace only that slot with the validated encrypted converter output;
   verify its installed SHA-256. Preserve `meta.bin`, `common.bin`, all other files
   and the account marker. Existing-slot native controls needed no metadata edit.
   Meta dates influence “latest”; common holds global unlock/options and an index.
   Menu mode also influences selection, so explicitly select the imported manual
   slot through Load rather than trusting Continue/default selection.
5. **E/N:** Start Steam with per-game Cloud still OFF, load that slot, verify the
   expected party/location/resources, play, save to that same slot, exit the game,
   and fresh-load it. Recheck the save dialog's selected slot. Native saves may
   rewrite meta/common/Resume. Freeze and hash the entire accepted folder outside
   the sync root. This sequence passed sampled Proton imports; each new conversion,
   native Windows and Deck still require their own acceptance check.
6. **P/N — optional online promotion, separate owner approval required:** retain
   Cloud OFF until all eligible `.bin` files are intentional and backed up. Capture
   the server baseline if available. Re-enabling may reconcile immediately. If a
   conflict appears, select the verified local set for upload only when clearly
   identified; otherwise cancel. Do not force a conflict by deleting caches or
   touching timestamps. Confirm successful app-613830 sync and downloaded remote
   hashes before opening another device; if downloads cannot be verified, leave
   promotion unconfirmed. First reconnect and Windows ↔ Proton sync need native proof.

**Recovery (P/N):** stop the game; disable Cloud and exit Steam before restoring.
Retain the failed/imported folder and logs separately, then restore the complete
chosen backup, preserving its companion files; fresh-load with Cloud OFF. Do not
merge conflicting meta/common files, delete the cache to force upload, or restore
a stale cache as a sync command. If online sync already replaced a file, recover
from the external backup; server history recovery is not established. Restoring
the original server set is a separate, approved reconciliation using step 6.

Code/native basis: [serializer](steam-save-serializer.md),
[offline controls](../implementation/steam-native-validation.md).
Pending checks in JSON cover timestamp/size/hash permutations, added/deleted files,
re-enable/reconnect timing, conflict directions, rollback and Windows ↔ Proton/Deck.
Offline missing-meta/common and default-slot controls require no network; all
online checks require the owner to approve an isolated account/session window.
