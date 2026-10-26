# Steam native controls (October 26, 2026)

**Blocked before game launch; M37/M38 native acceptance remains open.** Herb's
Steam client exposed sign-in, with no accessible library or Offline Mode during
this attempt. This does **not** establish that Chrono Trigger cannot run offline.
[Machine-readable evidence](../../data/steam_native_validation.json) records hashes
and outcomes; private backups, screenshots and reproduction notes are under
`local-data/runtime-probe/pending-20261025/steam-native/` in the main checkout and
`~/workspace/ct-m37/native-20261026/` on herb.

The assigned question was whether Steam Offline Mode could support native save
controls and the experimental bounded writer without disturbing the owner's
Control session on haste. The authorized plan required a new manual save, one
resource change, a second slot, then no-op and owned-edit load/save/fresh-reload
controls. No such control ran, and no payload ownership or support claim changes.

## Observations and reproduction

1. SSH preflight used the prepared `native-herb.sh` with a separate evidence root.
   The installed executable matched pinned SHA-256 `8fe9d75e…`. The entire Proton
   `steamuser` tree was backed up and copied locally before UI work. It contained
   27 previously recorded first-run files, including `steam_autocloud.vdf`, and no
   native slot/meta/common. No Steam userdata app-613830 directory existed, so its
   absent state was recorded rather than creating an empty backup directory.
2. `preflight.png` and `ready.png` showed a persistent Steam loading/sign-in
   window over Chrono Trigger properties; the game's Cloud toggle was OFF. Escape
   and attempted window-close clicks did not expose Offline Mode. Alt-F4 closed
   Steam (`after-close.png` showed “Shutting down Steam…”). No sign-out command,
   password or authentication approval was submitted.
3. Starting the Steam client again, without a game-launch argument, triggered
   its automatic update (`restarted.png`, `restart-ready.png`). It then showed
   the username/password/QR sign-in screen (`restart-status2.png`). The back
   arrow and Escape did not expose an account chooser or offline option
   (`account-state.png`, `offline-unavailable.png`). Runtime work stopped here;
   **Offline Mode was not entered and `steam -applaunch 613830` was not invoked**.
   The cause of the initial loading state/authentication failure is unknown.

## Cleanup and remaining work

No game process, native save or test file existed to quit or remove. The full
post-test prefix archive was copied locally: all 27 regular-file paths, lengths
and SHA-256 hashes match the pre-test backup, with no additions or removals.
App-613830 userdata remains absent. No restore writes were needed. The owned
input daemon exited; no unrelated process or display/KDE/CRT setting was changed.

**Cleanup still owed:** authenticated Steam Online Mode and Chrono Trigger Cloud
ON could not be restored through the sign-in screen. Steam was left there
(`cleanup-signin.png`); Cloud was last observed OFF, as inherited from October 25.
The owner must authenticate on herb before a later operator can complete these
steps in the requested order. The save tree contains no test saves. Haste's
session was not inspected, so its continued operation is unverified.

Unverified: actual native save folder, filename/UI slot identity, gold/time/save
count, meta/common behavior, IR/menu agreement, no-op and bounded-edit acceptance,
save/fresh-reload, all gameplay and offline launch behavior. No conversion code,
CLI/browser/release surface, handoff or milestone status was changed. T0 results
are in the JSON; passing software checks do not establish native acceptance.
