# Steam step 1 — payload map and feasibility

**M37 update (Oct 25):** the owner authorized runtime table extraction. The
[outer container module](../implementation/steam-container-validation.md) now
reproduces all archived transforms and exact ciphertext round trips; native
controls remain pending herb availability. No payload writer is established.

**Earlier update (Oct 25):** the owner's executable (Steam build 11890051, SHA-256 `8fe9d75e…`, in
`data/version_assets.json`) is now local. With it the existing decrypt script reproduces all
46 archived decryptions byte for byte, so fresh decryption is no longer blocked. The key
handling, writer and test-host decisions below still stand.

2026-10-25. **Research only; no safe Steam writer established.** Outputs remain
in this ignored directory; no tracked edits, staging, commits, pushes, downloads,
game execution or remote access. Reproduction, hashes and qualifications:
[findings](../../data/steam_save_map.json), container checks (local evidence).

1. **Executable/runtime prerequisite.** The lead confirmed the executable is
   absent and prohibited accessing its historical Linux host. Fresh decryption
   with the existing script is blocked; all 44 archived transforms were read
   unchanged. Serializer, integrity, metadata and loading remain unverified.
2. **`common.bin` is not demonstrably decrypted.** The script transforms 32
   bytes and passes its final two through untouched. No semantic/framing anchor
   validates that output. Prior decryption claims were too strong.
3. **Gold/time encoding is unresolved.** Their upper bytes match in 44/44
   files and rise across New Game+ labels. Full-width gold reaches 201,604,164;
   low-24-bit values look plausible. Masking/clamping would be a guess.
4. **The structural map improved.** Character records start at `0x430`, not
   the old `0x433` flag anchor. All 308 character IDs/bounds, 15,268 inventory
   entry shapes and 44 tech count/mask checks pass. Ten byte-length-prefixed
   UTF-8 names place a **nine-byte** roster at `0xB0F`. X12's Epoch adds seven
   logical bytes, shifting every later field.
5. **Length footer identified provisionally.** Meta's last u32le equals its
   447-byte JSON length; five preceding bytes remain unknown. All 44 slots end
   with logical length 7,882 (X12: 7,889), after two/three unknown bytes.
   Padding is a hypothesis; checksum involvement remains open. DS byte-sum
   checksums must not be assumed.

The `0x201` event window beats ±8-byte alignment controls in 33/33 near-counter
DS comparisons. Nonzero-union agreement is 25.9–48.1% between independent plays,
**not paired T1** or proof of all 512 meanings. Extended-script era, reveal and
New Game+ predicates match DS rules in 44/44 files.

**Decisions.** Meta has 21 entries; UI mapping/timestamps remain unproved.
First test replacing an already listed native slot with meta preserved: a
required meta write for every replacement is unproven. New entries likely need
indexing (guess); allow an explicitly owned opt-in write only after schema and
framing proof. Preserve common/global state.
[Archive author](https://steamcommunity.com/sharedfiles/filedetails/?id=2482326379),
[historical import](https://steamcommunity.com/app/613830/discussions/0/1693795812313915015/).

Record an owner executable's SHA-256, size, Steam build/branch/depot manifest and
PE identity. It unlocks fresh decryption comparison, inverse cipher/framing,
serializer/loader/integrity and meta/common tracing; it cannot prove gameplay.
Static key material could technically be embedded; distribution permission is
unresolved. Recommend local extraction from a pinned owner executable, explicitly
changing the saves-only boundary. No key material belongs in reports.

**Proposed import:** close game, finish sync, back up/hash the whole folder,
disable per-game Cloud, close Steam, install into an existing manual slot, then
load/save/fresh-reload with Cloud disabled. Preserve backups before later sync.
This procedure is untested; Valve documents before/after-session sync, not a
universal newest-file-wins rule.
[Steamworks](https://partner.steamgames.com/doc/features/cloud).
Use an owner-prepared Windows/Proton host for T2/T3. CrossOver/Wine is untested;
file checks cannot establish Steam loading. Refuse quicksave/free-field sources
until proved.

**Proposed milestones / guessed person-days:** M36 container/native controls
3–6; M37 adapter/IR/writer/sidecar 4–7; M38 paired corpus/T1 4–8; M39 T2/T3,
extras/import/Cloud 5–10; M40 review/T0/CLI/docs 2–4. **L: 18–35 days**, excluding
input waits/full-corpus replay overruns; automation adds 5–10, browser UX 3–5.
Completion needs the full supported corpus, not just early/mid/late examples.

## Mapping table

Offsets are **decrypted payload-relative**; DS offsets are slot-relative.
`R` is the parsed end of ten names (`0xB0F` normally, `0xB16` in X12);
`δ = R − 0xB0F`. “Candidate” grants no production write ownership.
Character subfield offsets and every qualification are in [findings](../../data/steam_save_map.json).

| DS region / meaning | Steam counterpart / encoding | Evidence and limit |
|---|---|---|
| `28..227` local variables | `001..200`, 512 bytes | Structural candidate; semantics unknown |
| `228..427` events/counter | `201..400`, 512 bytes | Strong candidate; counter `08` fair, `4C` EOT, `93` Unnatural Selection, `D6` Dreams End |
| `27A / 287 / 408` Silver Points / Cat Food / magic | `253 / 260 / 3E1`, u8 | Candidate through shared event alignment |
| `428 / 42E / 434` locations | `401 / 406 / 40B`, u16 map + X/Y/facing bytes | Packed stride 5; location admissibility unknown |
| `45C+i*60` character records | `430+i*58`, seven records | ID, HP/MP, base/current stats, level, EXP/TP, gear, growth and countdown candidates; native control needed |
| `6FC`, 111 weapons | `698`, 111 × 3 | u16le ID + u8 count; no fourth byte |
| `8B8`, 50 armor | `7E5`, 50 × 3 | Same; exact item-name identity untraced |
| `980`, 39 helmets | `87B`, 39 × 3 | Same |
| `A1C`, 59 accessories | `8F0`, 59 × 3 | Same |
| `B08`, 43 consumables | `9A1`, 43 × 3 | Same |
| `BB4`, 45 keys | `A22`, 45 × 3 | Same; retain ordering |
| `C68/C6F/C76/C85` techs | `AA9/AB0/AB7/AC6`, 7/7/15/15 bytes | Counts/popcounts match 44/44; dual/triple semantic masks need proof |
| `C98+i*10` names; `D08` Epoch | `AD6`: ten length-prefixed UTF-8 strings | First seven characters, eighth Epoch, then repeated Crono/Marle; DS name stride `0x10` |
| `D38..D40 / D41` roster/joined | `R..R+8 / R+9`, nine IDs + mask | Native ID/inactive shape throughout archive |
| `D44` gold | `R+0B` (`B1A`); low24 candidate | Full-width encoding unresolved; do not mask/clamp silently |
| `D48` save count | **Unknown** | No confirmed counterpart |
| `D4C / 21E8` time/mirror | `R+0F` (`B1E`) low24 seconds candidate; mirror unknown | Upper byte and subsecond behavior unresolved |
| `D54 / D58 / D5A..D5B` clear count/music/name masks | `R+13 / R+15 / R+17..18` candidates | u16/u16/two bytes; no controlled changes; RNG unknown |
| `D8A..2049` minimap | `B4C+δ..1E0B+δ`, `0x12C0` bytes | All zero 44/44: reserved candidate, not proof of discovery storage |
| `204A / 2050 / 2052..55` mode/flags/world coordinates | `1E0C / 1E12 / 1E13..16`, all +δ | Candidate; world entrance X/Y ×8 correlation |
| `209C..20AB` area registry | `1E56+δ`, 16 bytes | Always DS initializer; no discovery updates observed |
| `20AC..2128` movie/music/Dojo/item/bestiary histories | **No counterpart found** | Apparent omitted 125-byte band; common/global storage unknown |
| `2129..2178` extended script state | `1E66+δ..1EB5+δ`, 80 bytes | Strong index-alignment candidate; NG bit, era `1E75`, reveal `1EA3` agree 44/44 |
| `2133,2139..215A,2167` Sanctum/Vortex state | `1E70,1E76..1E97,1EA4`, all +δ | Candidate via script alignment; individual dungeon consumers untraced |
| Arena script/record | Script placeholders `1E71..74+δ`; record **unknown** | Feature absent per prior evaluation; preserve DS Arena in sidecar; shared Blackbird bit prevents blanket clearing |
| File-global New Game+ title gate | **Unknown** in common/meta | No global unlock write justified |

Unverified: fresh cipher round trip, executable identity, native provenance,
complete event/item semantics, checksum/padding, metadata listing/creation,
common/key files, any import/gameplay/Cloud behavior, CrossOver/Wine, paired T1
and all T2/T3. Scripts and detailed evidence stay here for the lead's review.
