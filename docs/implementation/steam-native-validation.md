# Steam native controls (October 26, 2026)

**The assigned offline controls and one bounded HP edit pass.** The owner-prepared
Steam Offline Mode on herb launched Chrono Trigger without an authentication or
other-session prompt. Existing-slot no-op and current-HP edits loaded, saved and
fresh-loaded in separate game processes. This establishes these early first-cycle
cases only; broader M38/M40 acceptance and Steam support remain open. No conversion
code, CLI/browser/release surface, handoff or milestone status changed.
[Machine-readable evidence](../../data/steam_native_validation.json).

Evidence is retained in the main checkout's ignored
local-data/runtime-probe/pending-20261025/steam-native2/ and herb's
~/workspace/ct-m37/native-20261026b/. The earlier sign-in-blocked attempt remains
untouched under steam-native/; its tracked record is preserved at commit
5afe7571c35814d107849b445cf7aa2a7c603cde.

## Native controls and acceptance

- Preflight confirmed Offline Mode and per-game Cloud OFF by screenshot. The pinned
  executable matched SHA-256 8fe9d75e…. The complete prefix user tree was backed
  up and copied locally before UI work; app-613830 userdata was absent.
- The real save folder is
  ~/.local/share/Steam/steamapps/compatdata/613830/pfx/drive_c/users/steamuser/Documents/My Games/Chrono Trigger/.
  Title startup created meta/common and UserDefault.xml. Manual UI slot 1 wrote
  save_00.bin; slot 2 added save_01.bin, preserving slot 1. An additional
  save_03.bin appeared without a manual selection; its Resume/automatic identity
  was not proved. Every folder snapshot records every file's size and hash.
- The first world save, “The Millennial Fair,” showed 400 G and 00h07. Mother's
  allowance awarded 200 G; the same slot then showed 600 G and 00h09. Both frozen
  native controls fresh-loaded to field control. Crono's level 1, 70/70 HP, 8/8 MP,
  EXP, equipment and displayed stats match adapter candidates; consumables and
  native bag quantities are empty. Screenshots and values are enumerated in JSON.
- Slot 2's empty experimental writer plan plus decrypt/re-encrypt reproduced the
  ciphertext exactly (a0952d19…). Installing that file changed no folder bytes.
  It loaded to field control, saved normally and fresh-loaded at 70/70 HP, 600 G.
- With the game closed, the bounded writer changed only Crono's current HP at
  logical 0x436 (u16le, 70 → 69, max 70), retaining header/alignment. Only
  save_01.bin changed. The load list and field menu showed 69/70 HP; a native
  save and fresh-process reload retained it (hp69-fresh-menu-verified.png).
  Meta, common and all other files were preserved during installation; the
  unselected manual save and save_03.bin stayed exact through the probe.
  No rejection or HP repair was observed. No native battle/heal control ran.

Gold at 0xB1A reads 400 → 600 and timer at 0xB1E reads 448 → 584 seconds
in these first-cycle saves; displayed minutes agree. These remain candidate
encodings: upper bytes/NG coupling, carries, pause behavior and save count are
unresolved, and IR gold/time remain null. No ownership was promoted.

Existing listed-slot replacements required no meta/common edits in these cases.
Normal game saves rewrote both. Meta's prior timestamp becoming "1" on a later
save is a native observation, not converter behavior. Common's 42-byte container
still has unverified framing/semantics. New-slot import and global state remain open.

## Cleanup and limits

The game exited; all test files and app userdata were moved into retained evidence
and copied locally. The restored prefix has the original 27 regular files with
exact hashes, paths, types, permissions and symlink targets; app userdata is absent.
Only the original steam_autocloud.vdf remains in the save folder. Cloud was then
restored ON while Steam stayed OFFLINE, confirmed by cleanup-final-cloud-on.png.
The same Steam client PID remained throughout; only the owned input daemon stopped.
Haste and actual Cloud server state were not independently inspected.

T0 exits are all zero: ruff, basedpyright, xenon; private pytest **4,220 passed,
5 skipped**, absent-private **2,913 passed, 1,312 skipped**, both **100% line/branch
coverage**. No release check was needed because conversion code did not change.
Unverified: other writer families, native HP causality, late/NG+ play, names,
paired DS/cross-platform behavior, sidecars, general integrity and online import/sync.
