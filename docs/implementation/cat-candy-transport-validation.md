> Historical record: `chrono_trigger.ds.cat_candy_experimental`, `chrono_trigger.snes.cat_candy_experimental` was retired on November 15, 2026; the campaign profiles supersede it.

# Cat and candy history transport

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

Status: bounded acceptance complete for both converted directions and both
actual game-written round-trip orders, SNES → DS → SNES and DS → SNES → DS.
The `*.default` profiles preserve fair history; the campaign profiles (the
defaults since October 17, 2026) carry it with the event buffer.

The experiment exchanges two choices between exact native post-Marle saves at
600 AD world `(35,26)`. It does not advance the story or move the party to another
checkpoint. Source character state, names, ordinary inventory, gold, save count
and play time accompany the choices through the existing planners. Silver
Points and Cat Food remain target-owned. The
[ownership model](../../data/cat_candy_transport_model.json) and
[conversion record](../../data/cat_candy_transport_validation.json) retain the
exact references, byte comparisons and validation limits.

## Ownership and rejection

| Event | Owned bits | Meaning |
|---|---|---|
| `54` | `03` | Returned-cat and absent-cat history, together |
| `55` | `30` | Candy-wait complaint and its testimony-flow latch, together |

Each destination byte is `(target & ~mask) | (source & mask)`. Other bits in those
bytes stay intact. Reports name these exceptions to story preservation.

The opt-in profiles are `chrono_trigger.ds.cat_candy_experimental` and
`chrono_trigger.snes.cat_candy_experimental`. They require the existing whole-slot
fingerprint, without additional normalization. The reviewed native references and their exact game-written swapped-history
variants bind story `21`, world `(35,26)`, roster and availability, Pendant quantity one,
location history, household state, trial phases and opaque metadata. An unknown
reference rejects the whole conversion. Changing a trial answer, tally, replay
phase, special-route selector, parcel flag, household gate, key, unrelated fair
bit or opaque byte cannot be repaired by this capability.

The profiles require source-exact ordinary inventory and complete confirmed
character, equipment, name, tech, gold, save-count and play-time writes. Reported
losses reject the operation, including DS time above the SNES limit. Existing
whole-second timer conversion remains derived: SNES sub-second precision does
not carry into DS. Unknown character metadata and DS-specific systems remain
preserved. Combining this capability with Cathedral or rescue advancement is
rejected.

## Native controls

[Matched before/after Marle controls](../../data/native_marle_checkpoint_audit.json)
separate recovery from later travel. Both games change only the counter in the
full event buffer. DS additionally changes three saved script-local bytes and a
music-request-history byte; those remain bound, not normalized.

The SNES native history has `54=0D,55=84`; DS has `54=0E,55=B4`.
The [native trial record](../../data/native_trial_controls.json) records literal
choices, all seven individual votes, actual inventory deltas, normal saves and
fresh-process reloads. SNES confirms one guilty vote and three Ether, with no
second grant after reload. DS confirms three guilty votes and one Ether,
also with no second grant after reload. The original DS run did not capture
the theft menu. The selection was derived from the script path and the measured
answer flags: the question precedes the accusation/replay, and denial sets
`50&01`, which remained clear. A later frame-exact re-execution of the native
DS inputs captured the menu ("Have you ever stolen anything?"), the highlighted
"I have." choice and the response "See! He admits it." See
`ds_theft_menu_replay` in the native trial record.

The reverse template is a separate native SNES branch with ordinary saves into
slots two and three. This satisfies the writer's all-slot checksum requirement;
slot one remains byte-identical to the frozen native post-Marle save. No checksum
repair or save editing is part of that preparation.

The native and game-written variants are admitted in both source and target
roles, using four explicit fingerprints. The game-written variants differ from
their native parents only at the two owned event bytes under the unchanged
fingerprint. This does not admit other nearby saves.

Eight source/template combinations pass offline conversion checks. Gameplay
coverage is limited to the routes below.

| Route | Immediate normal save/reload | Return gate/world reload | Trial and parcel |
|---|---|---|---|
| Native SNES | Passed | Passed | One guilty, +3 Ether; repeat denied |
| Native DS | Passed | Passed | Three guilty, +1 Ether; repeat denied |
| DS native → converted SNES | Passed | Passed | Three guilty, +1 Ether; repeat denied |
| SNES native → converted DS | Corrected run passed | Passed | One guilty, +3 Ether; no repeat grant after reload |
| Game-written converted DS → SNES | Corrected run passed | Passed | One guilty, +3 Ether; no repeat grant after reload |
| Game-written converted SNES → DS | Passed | Passed | Three guilty, +1 Ether; no repeat grant after reload |

The rejected runs passed byte-level reload checks. Their
[blank-name failures](name-codec-validation.md) require corrected forward output
and a new game-written reverse source; the historical captures remain diagnostic
evidence. The corrected DS game-written save now produces exactly the same full
SNES output bytes as the corrected SNES run already underway. That route keeps
its original load provenance and records the later byte equivalence explicitly;
both corrected routes complete trial and parcel checks. The corrected DS output
retains three Ether after normal save/fresh reload, and repeat interaction gives
no second award. Rejected earlier runs remain explicitly excluded from acceptance.

## Completed converted acceptance

Both directions complete immediate normal save and fresh-process reload before
travel, return through the gate to 1000 AD, all seven trial votes and the first
prison parcel. The observed contrast is one guilty vote/three Ether for DS
receiving SNES history, and three guilty votes/one Ether for SNES receiving DS
history. The actual game-written round trip restores one guilty vote/three Ether
on SNES. Recorded inventory deltas establish quantities independently of message
text; keys and other ordinary items remain unchanged across each award. Fresh
reloads retain the reward, and repeat attempts produce no second grant.

The SNES repeat approach is one pixel closer than its successful approach, on
the same side and facing. It produces no interaction, not a literal denial
message. The DS repeat uses the same input approach. Capture-specific location
and DS character/local differences remain explicit in the reload manifest; no
new normalization follows.

The game-written forward result is independently evaluated as a reverse source.
Any further exact reference still needs its own retained-byte comparison and
acceptance; a native reference does not automatically admit converted ancestry.

These checks establish only the recorded US save families and these routes.
They do not establish every fair choice, Silver Point or Cat Food capacity,
native household behavior, general treasure history, arbitrary post-Marle saves,
regional equivalence, or complete campaign transport.

## DS → SNES → DS return — September 29, 2026

The source is the actual SNES save written by the game in the direct
DS-native → SNES route. It was converted back into the native DS post-Marle
template with the public CLI. The output is byte-identical to the frozen offline
case `cat-candy-snes-to-ds-game-written-source-native-template`.

Before play, the output's characters, events, location, keys, gold and techs
equal the native DS save, including `54=0E,55=B4`. The declared expectation was
therefore native DS behavior: three guilty votes, one Ether and no repeat grant.
The remaining differences are save count, play time, one inventory entry moved
into an earlier empty position, and names. Native full-width DS names such as
`Ｃｒｏｎｏ` return as ASCII `Crono`. This follows the documented
[round-trip invariant](roundtrip-invariants.md): DS → SNES narrows full-width
ASCII, and the narrowed names render normally in the observed DS menus. That run
used no sidecar, so the full-width bytes were not restored. A later played loop
with a bound sidecar restored them byte-exactly; see the
[sidecar round trip](sidecar-roundtrip-validation.md).

The route replayed the native DS inputs frame-exactly through the
[runtime harness](runtime-harness.md), using the native title/load inputs. At
all 38 native capture points it compared location, events, gold, characters,
keys and roster. All matched: the forest escape, gate, 1000 A.D. arrival, castle,
every trial question and answer, all seven votes, the verdict, prison, parcel
award, after-parcel reload and repeat approach. The trial tally was three
guilty. The parcel set `19B` to `80` and added exactly one Ether (`4004`), shown
as "Obtained Ether!". After a fresh reload, the repeat approach produced no
message and no inventory change. The only event change was the save-point latch
`1CF 80→00`, as in the earlier routes.

Each checkpoint was a normal game save, confirmed as a save-count advance
(13 through 16), and reloaded in a fresh process. Every frozen checkpoint differs
from the matching native DS save only in names, the moved inventory entry, save
count, play time and checksum. The
[reload cases](../../data/cat_candy_ds_return_reload_cases.json) take their
expected differences from the reviewed DS cases at the same boundaries; all five
[pass](../../data/cat_candy_ds_return_reload_validation.json). The route record,
including failed attempts, is `ds_return_roundtrip` in the
[conversion record](../../data/cat_candy_transport_validation.json).

This shows that the returned save behaves like native DS on this route. It does
not admit other post-Marle saves or show that every route behaves identically.

## Reproducing file and reload checks

With the hash-matched local payloads present, run from the repository root:

```sh
uv run python -m saveconv.games.chrono_trigger.transport_validation \
  data/cat_candy_transport_cases.json --output local-data/cat-candy-conversion-report.json
uv run python -m saveconv.games.chrono_trigger.runtime_validation \
  data/cat_candy_reload_cases.json --output local-data/cat-candy-reload-report.json
```

The first runner independently checks declared byte changes, the selected
checksum, output size and expected ordinary inventory counts. The second checks
saved bytes against frozen runtime captures with explicit differences. Neither
runner operates an emulator or establishes gameplay acceptance on its own.
