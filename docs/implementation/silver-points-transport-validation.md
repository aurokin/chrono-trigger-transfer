> Historical record: `chrono_trigger.ds.silver_points_experimental`, `chrono_trigger.snes.silver_points_experimental` was retired on November 15, 2026; the campaign profiles supersede it.

# Silver Points and household transport

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

Status: native cap/spending controls, both direct converted continuations and
actual game-written returns in both platform orders pass for the reviewed references.
The `*.default` profiles preserve both Silver Points and Cat Food; the campaign
profiles (the defaults since October 17, 2026) carry both with the event buffer.

The experimental capability exchanges Silver Points between exact early-fair world
saves. It transfers confirmed player state alongside the balance while retaining
the template's story, location, trial choices and household state. The
[static contract audit](../../data/fair_resources_contract.json) records the
caller and consumer evidence. Static arithmetic and passing unit tests do not
establish that a transferred balance survives entry into a fair attraction.

## Currency boundary

The profiles are `chrono_trigger.ds.silver_points_experimental` and
`chrono_trigger.snes.silver_points_experimental`. Their only additional owned
event byte is `52`, with a strict range of 0 through 200. Source and template must
match reviewed ordinary world-save families at story `08`, world map `1F0`.

A separate whole-slot fingerprint removes the balance in addition to the
established checkpoint normalization. Existing checkpoint and cat/candy
fingerprints remain unchanged. Location history, roster, availability, keys,
DS saved script locals, household bytes and retained opaque metadata remain bound. Unknown
retained state rejects the conversion; a nearby save is not automatically a
member of the accepted family.

The game-written SNES spent saves use secondary location X 25 rather than
24 decimal (`19` rather than `18` hexadecimal) at slot `5FA`.
The normal serializer and world-entry producer identify the
field, and both observed values have exact reviewed references. It stays in the
fingerprint; this is not a general coordinate normalization.

The final DS return retains 180 rather than 190 in the saved exterior balance
cache (local `1B`, slot `05E`). That observed state has its own exact reference.
All 512 saved-local bytes stay bound. Subsequent arbitrary balance/cache
combinations are not automatically accepted.

Both sides must have matching household bytes `53/5D/5E/5F`. Complete confirmed
character, equipment, name, technique, source-exact ordinary inventory, gold,
save-count and play-time writes are required. An error, blocked group or reported
loss rejects the operation. Combining currency transfer with checkpoint
advancement or cat/candy-history writes is rejected. Reports retain the source
and template `54/55` values and explain that trial history stays with the template.

The ordinary world-save restriction matters because attractions cache the
balance in scene locals. Bekkler uses `0D`, Gato `0B`, the fair exterior `1B`, and
the north fair/exchange `21`. For example, changing persistent balance `52` to
200 while a resumed Bekkler scene still holds 40 in `0D` can let a 40-point game
overwrite the balance with zero. Fresh entry must establish the cache from the
transferred balance before spending. Arbitrary field or suspended-scene saves
are outside this contract.

DS serializes its 512-byte scene-local buffer. The inspected SNES normal-save
table does not serialize the live `7F0200` locals; SNES local captures are
transient runtime evidence, not a save-region mapping. The suspended-scene
counterexample must not be presented as proof of saved SNES locals.

## Household dependencies

Cat Food, cat population and prizes remain preserved. They cannot safely become
one independent write group merely because their arithmetic matches:

- Crono's clone can become the Clone/Doppel Doll key. The house interaction
  tests story bits `7C&01` and `14F&01`, clears `5E&01`, and adds SNES key `E2`
  or DS key `5013`.
- The first 80-point prize sets `5D&80`; it does not directly increment count
  `53`. Later fair entry can consume food and change population using randomness.
- Attempted-sale trial replay enters the same fair map. Its initializer has no
  trial-phase exemption from household updates. Actual replay scheduling and
  random-state equivalence remain separate gameplay questions.
- Ending scenes consume the household state alongside other story inputs.
  A positive consumer trace is not an accepted ending continuation.

The caller audit confirms that ordinary entry initializes the reward locals and
leader. The 80-point game requires another **active** party member, not merely a
recruited reserve. First 10- and 40-point prizes set leader-specific flags;
repeats add 2 and 10 Cat Food respectively. Repeat 80-point wins add 25. Each
inspected food award caps at 200. Separate
[native household controls](../../data/fair_household_native_controls.json)
now verify `192 → 200`, an extra successful `200 → 200` award, and separate
normal saves/fresh reloads on both platforms. Those controls keep the cat gate
clear; they do not establish converted household behavior or story dependencies.

Population 16 is arithmetically reachable from count 15, food 200 and random
bytes zero/zero under the modeled ordinary update. This is not proof that a
native random sequence reaches it. The high bit of `5E` and complete effects in
other character houses remain unconfirmed.

## Native controls

The [independent native controls](../../data/fair_resources_native_controls.json)
reach 200 points on both platforms and complete another
successful soda award without increasing the balance. SNES briefly holds 205
in the scene cache while the cap dialogue is pending, then resets it to 200
before storing the result. The settled capture is the acceptance boundary.
Both cap saves pass fresh reload, followed by fresh fair entry and exchange
from 200 to 190 points for 50G. Normal saves of the spent balance also pass fresh
reload. SNES gold changes 450 to 500; DS gold changes 380 to 430. The DS ancestry
includes another Gato battle and paid inn before soda accumulation; the SNES
accepted branch retains its original low HP and 450G.

The SNES target template has all three checksums valid through ordinary saves
in slots 2 and 3; selected slot 1 remains byte-identical to its native cap save.
A mistaken slot-3 reload and an earlier unflushed disk snapshot are explicitly
excluded. The accepted spent save was flushed, parsed as 190, and loaded from
slot 1 in a fresh process.

## Converted controls

Both direct routes use contrasting source/template balances, the public CLI,
`--on-lossy fail`, and no sidecar. An immediate normal save and fresh reload
precede fair entry. The fresh scene then reads the imported balance, exchanges
10 points for 50G, and saves/reloads the result.

| Route | Source / template points | Loaded points / gold | After exchange |
|---|---|---|---|
| SNES → DS | 200 / 190 | 200 / 450G | 190 / 500G |
| DS → SNES | 200 / 190 | 200 / 380G | 190 / 430G |
| Game-written DS → SNES return | 190 / 200 | 190 / 500G | 180 / 550G |
| Game-written SNES → DS return | 190 / 200 | 190 / 430G | 180 / 480G |

Each return uses the actual post-exchange game-written save from its direct
route. Both repeat immediate save/reload, fresh fair entry, spending and another
save/reload on the original platform. Exact ancestry and artifacts are in the
[transport record](../../data/silver_points_transport_validation.json).

The complete 512-byte event diff changes only `52` in each file conversion and
exchange. Trial choices and all four household fields stay with the template.
The [reference model](../../data/silver_points_transport_model.json) binds each
accepted family to its save hashes and independent retained-state audit. No
additional scene-local or opaque normalization was needed for the game-written
forward saves.

The [reload manifest](../../data/fair_resources_reload_cases.json) keeps the eight
previously established DS character-byte differences explicit. Other captured
regions compare exactly, including DS's full 512-byte saved-local buffer. These
bounded exceptions are neither arbitrary masks nor permission to write those
character bytes. The currency package passes 15 captured reload cases: 150
exact regions and six DS character regions with those explicit differences;
see the [checker result](../../data/fair_resources_reload_validation.json).

Reproduce the captured-byte and file checks from the repository root, with the
private fixtures available:

```sh
uv run python -m saveconv.games.chrono_trigger.transport_validation \
  data/silver_points_transport_cases.json \
  --output local-data/silver-points-file-check.json
uv run python -m saveconv.games.chrono_trigger.runtime_validation \
  data/fair_resources_reload_cases.json \
  --output local-data/fair-resources-reload-check.json
```

These commands verify frozen files and captures; they do not replay gameplay.
The built wheel also produces byte-identical conversion outputs when invoked
outside the checkout. A fifth file-only case checks another conversion from the
final DS 180-point save; it has no additional gameplay claim.

## Remaining boundary

Native first/repeat prizes, food capacity and household transitions provide
separate evidence. They do not automatically authorize household writes. Raw
saves, runtime captures and extracted script data stay in ignored
`local-data/runtime-probe/fair-resources-20260928/`; only hashes, provenance and
derived findings belong in the repository.
