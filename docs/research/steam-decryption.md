# Stream 5: Steam Save Decryption (Deferred)

Chrono Trigger Steam (App ID 613830) stores saves as AES-encrypted `.bin`
files. If we can decrypt them, the 25+ Steam saves already archived become
a third cross-reference corpus alongside SNES and DS. This stream is
deferred and is the lowest-priority research path.

## Why Deferred

- The NDS ROM path (Stream 1) resolves the same DS questions Steam would,
  directly and without requiring a new purchase.
- Decryption requires a legally owned copy of the Steam executable; the
  repo maintainer does not own one yet and should not buy one purely for
  this stream.
- Steam DS-port internals may differ from the native DS binary in ways
  that add noise rather than clarity.

Reopen this stream only if:

- Stream 1 stalls on DS-only questions that Steam might resolve, or
- the project decides to add a Steam converter target.

## Scope (If Reopened)

Decrypt a small set of Steam CT `.bin` saves we already archived, map
their plaintext layout against DS and SNES layouts, and use the three-way
correspondence to corroborate `unknown`/`candidate` fields.

## Inputs (If Reopened)

- Archived Steam saves under
  `local-data/agent-ingest/claude-findings/saves/steam/` (already on disk).
- A purchased Steam CT install (not present today).

## Expected Key Derivation Pattern

The existing tooling-and-references note records the most likely candidate
key scheme:

- AES-256-CBC with PBKDF2 key derivation (SHA-1, 1000 iterations),
- hardcoded password inside the CT Steam executable,
- hardcoded salt inside the CT Steam executable,
- 8-byte header = possible nonce/IV fragment,
- 7,888-byte payload = 493 × 16 bytes, consistent with AES block-aligned
  plaintext.

This is the pattern FF9 Steam uses (see `ff9SaveLib`). CT's file sizes and
structure are consistent with that pattern; consistency is not proof.

## Phase Plan (If Reopened)

1. Legally obtain CT Steam and install locally.
2. Extract strings and binary constants from the CT Steam executable;
   search for AES / SHA1 / PBKDF2 call sites and for hardcoded password
   and salt material.
3. Implement a minimal Python decryptor against one archived `.bin` file.
4. Dump the plaintext layout and compare against the DS layout
   reconstructed from Stream 1.
5. Promote only cross-verified findings, and only through the existing
   promotion gate.

## Non-Goals

- Shipping a Steam save converter.
- Distributing any part of the Steam executable or key material inside
  this repo.
- Running this stream before Stream 1 has exhausted its own DS questions.

## Definition Of Done

- Either Steam saves become an active cross-reference corpus with a
  documented decryption path, or
- the stream is explicitly recorded as "superseded by Stream 1" and left
  inactive.
