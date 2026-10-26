# Steam payload adapter (M38A, October 25, 2026)

October 26 M38C follow-up: [early continuation](steam-m38c-validation.md) exposes
provisional canonical story observations and adds a separate internal early-story
planner/writer marker. One converted DS Cathedral save passed traversal, native
save and fresh reload; full item/story semantics and Steam sidecars remain open.
The part A account below retains its original scope.

October 26 M38B follow-up: [resource and writer controls](steam-m38b-validation.md)
establish three-byte little-endian gold/elapsed seconds with independent opaque
upper bytes, now read into IR and bounded-writeable. Selected name, inventory,
equipment, effective-stat, tech/countdown and recruited-party cases pass native
save/fresh-reload. The historical part A account below describes the earlier
implementation; other mappings and cross-platform behavior remain provisional.

October 26 follow-up: [native controls](steam-native-validation.md) pass offline
launch, native resource/slot controls, an existing-slot no-op and one bounded HP
load/save/fresh-reload case. The October 25 findings below retain their original
scope; broader Steam acceptance remains open.

**Offline experimental implementation; native acceptance remains unverified.**
[Evidence and native controls](../../data/steam_adapter_validation.json) record
every field family, offset, confidence, archive hash and DS comparison. No Steam
capability profile is registered, and CLI, browser, conversion directions and
release scenarios do not import these modules. M38 is not closed.

`adapters/steam.py` reads one logical plaintext slot from the separate
`SteamCipher` container. It parses ten length-prefixed UTF-8 names before locating
the nine-member roster and subsequent fields. X12's twelve-byte Epoch name moves
the suffix seven bytes. Unknown record envelopes, character IDs, inconsistent
lengths, invalid UTF-8 and unproved multibyte name-length prefixes are refused.
The caller supplies a zero-based slot label; no filename-to-UI identity is inferred.

The canonical IR contains provisional characters, effective/base/current stats,
growth inputs, gear, TP/techs, names, native inventory, party, resources and primary
location. Every enumerated field carries its offset, width, encoding, evidence and
confidence. **All semantic mappings remain provisional.** Gold, time and save
count remain null, portable item mapping stays disabled, and checksum validity is
unknown. Event and extended-script windows are raw native observations;
`canonical.progress.story_state` remains null. Epoch's name is decoded; vehicle
flight/era/story semantics are unproved. Unknown regions are identified, and the
original payload remains the preservation source.

`writers/steam_payload_writer.py` accepts explicit `ConversionPlan` writes with
the experimental target/profile marker and `steam_payload_experimental` ownership.
Only exact enumerated field/offset/width/encoding matches are allowed: unsigned
storage values or UTF-8 names retaining their individual byte lengths. Overlaps,
explicit preserve conflicts, unresolved decisions and error plans are refused.
Names and their repeated copies are independently addressed; their native consumer
coupling remains unknown. The writer checks storage bounds, not gameplay coherence
between stats, gear and techs. Gold/time/save count, story buffers, identity bytes,
length prefixes, gaps and global state have no write ownership. It accepts/returns
one logical slot, performs no file I/O, and never touches meta, common or other slots.
Re-encryption retains the container's original header and opaque alignment bytes;
no checksum or integrity algorithm is invented.

All **44 archived slots** parse and validate against the existing IR schema.
Rewriting all **1,032** enumerated fields to their decoded values, as well as empty
plans, preserves every logical byte; container re-encryption reproduces every
ciphertext exactly. All 308 character bounds, 15,268 inventory entry shapes and
44 tech count/popcount checks pass. These are structural checks of uncontrolled
archives, not native writer acceptance.

The reader compared 82 checksum-valid DS corpus slots. **38/44** Steam slots have
a DS counter within one step (32 exact); select the best nonzero event agreement,
23.4–61.2%, and retain the full comparison in JSON. Primary maps agree in 22/38.
All 266 character names match after separately reported NFKC width normalization;
Epoch matches 37/38. Exact native strings remain unchanged in IR. Different
levels, equipment, inventory and NG history prevent paired T1 conclusions or
classification of residual differences. Six Steam slots have no nearby DS sample.

M40 must run controls **C1–C10** in the JSON on herb after the lead authorizes
Steam launches: native baseline and existing-slot no-op; bounded HP plus a native
HP control; native stats/EXP/TP/tech/gear changes; inventory and party changes;
ASCII/Unicode/Epoch names and repeated-name consumers; gold/time carries and NG
cycles; world/save-point/era/Epoch/story transitions and matched DS checkpoints;
second-slot/global preservation; then separately designed DS-only sidecars.
Every edit must load, display/consume correctly, save and fresh-reload without
unexplained rejection or repair. Preserve meta/common and all unselected files.
No game, emulator, remote host, Steam setting or import was exercised here.

T0 and release results are recorded in the JSON. Tests use generated public
payloads without an executable plus optional private archive checks. No cipher
material is committed or logged. DS-only sidecars, cross-platform planners,
general variable-length writes, integrity, metadata, import/Cloud and all T1/T2/T3
remain outside this part A implementation.
