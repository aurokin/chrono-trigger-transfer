# Cat and candy history transport

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

Status: bounded acceptance complete for both converted directions and the
actual game-written SNES → DS → SNES round trip. Default profiles preserve fair
history.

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
also with no second grant after reload. The DS theft menu was not captured visually and is qualified
against the script path and measured answer flags. The theft question occurs
before the accusation/replay; denial sets `50&01`, which remains clear. Its
affirmative effect is derived, not a visually recorded selection.

The reverse template is a separate native SNES branch with ordinary saves into
slots two and three. This satisfies the writer's all-slot checksum requirement;
slot one remains byte-identical to the frozen native post-Marle save. No checksum
repair or save editing is part of that preparation.

The native and game-written variants are admitted in both source and target
roles, using four explicit fingerprints. The game-written variants differ from
their native parents only at the two owned event bytes under the unchanged
fingerprint. This does not admit other nearby saves.

Eight source/template combinations pass offline conversion checks. Gameplay
coverage is limited to the routes below; a separate game-written
DS → SNES → DS loop has not been played.

| Route | Immediate normal save/reload | Return gate/world reload | Trial and parcel |
|---|---|---|---|
| Native SNES | Passed | Passed | One guilty, +3 Ether; repeat denied |
| Native DS | Passed | Passed | Three guilty, +1 Ether; repeat denied |
| DS native → converted SNES | Passed | Passed | Three guilty, +1 Ether; repeat denied |
| SNES native → converted DS | Corrected run passed | Passed | One guilty, +3 Ether; no repeat grant after reload |
| Game-written converted DS → SNES | Corrected run passed | Passed | One guilty, +3 Ether; no repeat grant after reload |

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
