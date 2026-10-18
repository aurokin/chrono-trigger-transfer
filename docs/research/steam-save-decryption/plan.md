# Steam Research Restart Protocol — Deferred

This replaces the obsolete autonomous execution queue. No Steam work is
scheduled by this document. Use the [research summary](README.md) for completed
findings and the [project roadmap](../../overview/roadmap.md) for active work.

## Known starting point

The archived 44-slot corpus decrypts using the recorded executable-derived
outer transform. `meta.bin` and `common.bin` also decrypt. Repeating the initial
decryption hunt is unnecessary unless the input executable or format changes.
The [blocker ledger](blocker-ledger.md) records unresolved semantics and the
absence of a controlled live save set during that pass.

## First useful restart

If Steam research is selected again:

1. Re-establish the actual installation and save-folder paths on the current
   host. The earlier `/home/auro/...` Proton paths are historical observations.
2. Record executable identity and acquire one ordinary, unmodified live save
   set. Snapshot and hash every emitted file, including shared metadata.
3. Check whether `key.save_%02d` is emitted and which files change on a second
   save or a save to another slot.
4. Reproduce outer decryption with the pinned inputs before comparing structures.
5. Test whether the `7 * 0x58` table and `0x0B10` packed region occur in the live
   payload, accounting for localized or different-length names.

Keep all payloads and experimental scripts under ignored `local-data/`. A
missing live save is a prerequisite for these semantic tests, not a reason to
continue unbounded archive mining.

## Questions and discriminating tests

| Question | Next evidence |
|---|---|
| Are slot files self-contained? | Compare every file in a controlled two-save set, including `common.bin` and `meta.bin` |
| What does `key.save_%02d` do? | Observe its creation and changes, then bind the executable read/write path |
| What are metadata tails and integrity rules? | Compare clean metadata and slot edits; trace serializer and validation consumers |
| Is the stepped table character data? | Change one visible character value and verify record identity and field width |
| Does the packed region hold party/recruitment state? | Separate party-order changes from a recruitment event |
| Are text offsets fixed or variable? | Compare controlled name lengths and localized payloads |
| Can an edited save load and resave safely? | Establish integrity/container ownership first, then test a bounded edit with independent expected values |

Existing local helpers named in the findings notes can be reused if available;
they are not shipped CLI commands. Preserve failed hypotheses with their exact
inputs so a later pass does not repeat them.

## Promotion boundary

Corroboration can inform SNES/DS mappings only after independent verification.
Steam read/write support is later work under
[more versions](../../../plans/project-completion.md#later-more-versions). It requires
complete container/integrity ownership, focused tests and gameplay evidence.
A decryptable file or similar byte pattern is insufficient.
