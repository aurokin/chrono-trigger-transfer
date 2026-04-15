# Steam Save Decryption Research

This subfolder replaces the old single-file deferred note with an active
research track for Chrono Trigger Steam save analysis.

The goal is twofold:

- add Steam saves as a third cross-reference corpus beside SNES and DS, and
- keep future Steam-target conversion support scaffolded without changing the
  current shipping default.

## Why Active Now

- A legal local Steam install now exists at
  [Chrono Trigger.exe](/home/auro/.var/app/com.valvesoftware.Steam/.local/share/Steam/steamapps/common/Chrono%20Trigger/Chrono%20Trigger.exe).
- The executable exposes Steam save-related strings:
  `save_%02d.bin`, `key.save_%02d`, `common.bin`, and `meta.bin`.
- Public community discussion shows recurring save-loss / cloud-sync pain, but
  no widely trusted Chrono Trigger Steam save editor or public save decryptor.
- A local reference checkout now exists at
  [local-data/references/ChronoMod](/home/auro/code/chrono_trigger_transfer/local-data/references/ChronoMod),
  and it already contains a binary-derived crypto implementation for Steam
  asset files in
  [ChronoCrypto.cpp](/home/auro/code/chrono_trigger_transfer/local-data/references/ChronoMod/ChronoCrypto.cpp).

## Current Evidence Snapshot

- The Steam build is a 32-bit Windows PE with save/cloud-save symbols in the
  main executable.
- Import inspection did not reveal obvious Windows crypto APIs such as
  `Crypt32` or `BCrypt`, which suggests the save layer may use custom or
  statically linked crypto.
- `ChronoMod` derives a key from constants embedded in the Chrono Trigger
  executable and applies an 8-byte-header chained block transform over
  encrypted asset payloads. That does not prove the save layer uses the same
  routine, but it is the strongest concrete local precedent so far.
- The modding community clearly reversed resource/archive protection early,
  while save-format knowledge appears shallow and fragmented.

## Scope

This stream covers:

- local Steam save-path discovery and first-save acquisition
- static analysis of save/load code paths in the Steam executable
- controlled diffing of Steam save files under minimal gameplay changes
- decryption, integrity, and serialization hypothesis testing
- layout comparison against DS and SNES once any plaintext or structured layer
  is recovered

## Non-Goals

- changing the shipping SNES -> DS default path
- treating Steam findings as repo-owned truth without the normal promotion gate
- shipping a Steam converter before the format is understood
- distributing the Steam executable or any copyrighted binary payloads

## Working Assumptions

- Steam save artifacts probably live together as one folder-level save set,
  not as isolated slot files only.
- `key.save_%02d` may be per-slot integrity metadata, per-slot crypto
  material, or both.
- The Steam layer may reuse DS-derived logical data even if the outer container
  is custom.
- Similar Square Enix PC ports from the same era may offer reusable patterns,
  but not necessarily identical keys or file layouts.

## Deliverables

- a documented Steam save-file inventory and path map
- a controlled-diff corpus for one or more Steam slots
- an explicit statement on whether the save layer is encrypted, checksummed,
  both, or neither
- either a recovered plaintext/structured layout or a narrow blocker note with
  the next best attack path
- promotion candidates for DS/SNES corroboration only after cross-verification

## Relationship To The Rest Of The Repo

This stream is still research, not contract. Findings stay under
[docs/research/](/home/auro/code/chrono_trigger_transfer/docs/research) until
they are corroborated and promoted through the existing implementation/data
gate.

The active work plan for this stream lives in
[plan.md](/home/auro/code/chrono_trigger_transfer/docs/research/steam-save-decryption/plan.md).
