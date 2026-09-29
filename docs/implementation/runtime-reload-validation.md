# Reproducible save-to-runtime checks

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

Run from the repository root:

```sh
uv run python -m saveconv.games.chrono_trigger.runtime_validation \
  data/runtime_reload_cases.json \
  --output local-data/reports/runtime-reloads.json
```

This command reads frozen saves and previously captured runtime regions. It
writes a JSON comparison report, never a save or emulator command. It complements
the offline conversion runner in `transport_validation`; neither command proves
that a new converted save has been played successfully.

## Contract

The [manifest](../../data/runtime_reload_cases.json) follows the
[schema](../../schemas/runtime-reload-cases.schema.json). Paths resolve from the
working directory, slots are one-based, and byte offsets/addresses are integers.
Every case specifies:

- A save path, SHA-256, format and selected slot. The selected checksum must be
  valid; another slot's checksum does not decide this slot's result.
- Nonempty, uniquely named regions with a selected-slot offset, capture RAM
  address, byte length and hashed binary artifact.
- The complete expected list of differences, each with relative offset,
  saved byte and runtime byte. An empty list requires exact equality.

The runner checks full regions. It fails if an artifact is missing, truncated,
changed, outside the selected slot, or differs from the declared expectation.
An expected difference disappearing also fails. RAM addresses document the
original capture; the runner does not independently authenticate those addresses.
Output cannot overwrite the manifest, saves or runtime artifacts, including
symlink/hardlink aliases. Keep reports under ignored `local-data/` paths and
separate from all original evidence.

Region results distinguish `exact`, `observed_differences`, and
`unexpected_differences`. A passing case with observed differences is **not**
reported as raw equality. The report applies only to the regions it names; the
engine does not infer missing regions or certify a whole save.

## Initial regression set

Five existing rescue cases supply 36 captured regions:

| Cases | Captured scope | Expected differences |
|---|---|---|
| DS immediate reload and Cathedral revisit reload | Events, primary/secondary location tuples, roster/joined, inventory, keys, gold, characters and seven names | Each retains eight observed opaque character-byte differences; mapped location tuples require exact equality |
| SNES immediate reload, Marle/battle reload and Cathedral revisit reload | Location, inventory, seven character blocks, roster, joined mask and events | None |

The DS name window excludes Epoch. The SNES captures do not separately cover
gold, names or all tech bytes. DS saved location tuples are not contiguous in
RAM: save `428..42C` maps to runtime object `18..1C`, and save `42E..432`
maps to object `2A..2E`. The first manifest incorrectly compared 24 contiguous
bytes and called 13 resulting differences cache changes. The corrected cases
use hashed five-byte slices at offsets 0 and 18 from the original captures,
following [the serializer trace](../../data/location_static_evidence.json).
The third tuple begins beyond those captures, and padding is unclaimed.
These locations are not continuously updated position sensors. No blanket mask
authorizes new values; retained character differences are fixture-specific.

DS castle and native-control reports contain hashes for some large regions
without their captured bytes. Those reports remain evidence, but are not
reconstructable fixtures for this runner. Never manufacture a RAM capture by
copying the expected save bytes.

## Adding the next experiment

1. Use the isolated runtime procedure in [runtime validation](retroarch-runtime-validation.md).
   Save normally, flush to disk and verify the disk file before stopping the
   process. Reload that file in a new process and reach gameplay before capture.
2. Capture the actual required RAM regions to ignored binary files. For DS
   events, record the live event-pointer resolution instead of assuming a fixed
   event-buffer address. Retain process, game/core and screenshot provenance.
3. Compare all bytes and investigate every difference. Record justified exact
   expectations separately before adding the case; do not generate acceptance
   exceptions automatically from whatever a run produced.
4. Add paths, hashes, mapping evidence and reviewed differences to the manifest.
   Rerun the common checker and link its result to the experiment's gameplay
   report. Future captures should include any additionally relevant gold,
   names, techniques or keys absent from the older regression set.

The older `validate-ds-runtime-crosswalk` command is a separate exploratory
mapping report. Its historical character windows and linear bridge are not a
whole-slot mapping and should not be substituted for these explicit captures.

Native fair controls use the same runner with
[`data/fair_history_reload_cases.json`](../../data/fair_history_reload_cases.json).
Their [results](../../data/fair_history_reload_validation.json) require exact
equality for every included region; excluded character bytes and uncaptured
location history are documented in the [fair-history report](fair-history-validation.md).

The [early campaign cases](../../data/early_arc_reload_cases.json) extend this
method to native campaign checkpoints and separate refusal/sale controls.
The [comparison result](../../data/early_arc_reload_validation.json)
records each case's exact and observed-difference regions. DS character
regions retain eight explicit opaque differences. The native SNES
Headquarters save adds exact event and third-location-cache difference triples;
these observations are specific to that save and do not authorize normalization.
The DS Hall save adds three tertiary-location and two local-variable differences
after fresh initialization; its eight other regions, including techs, are exact.
An encounter respawns after that reload despite the exact event-buffer comparison.
The DS 600 AD case also compares the
entire 512-byte persisted local-variable buffer using its captured live pointer.
Exact reload equality validates persistence at this checkpoint; it does not
assign gameplay meanings or cross-platform write ownership to that buffer.

The bounded Gato controls include normal world saves and fresh reloads; the DS
case also compares the 44-byte tech region exactly. Both cap attempts stopped
after one victory, so these cases do not validate the 200-point boundary.
The return-to-1000-AD world saves pass all ten standard regions on both
platforms; DS additionally retains the eight recorded character differences.

The native SNES pre-parcel save records three changed third-location bytes; its
post-parcel reload has all ten regions exact. DS aligned rescue and immediate
post-Marle world saves each have ten exact regions plus the recorded eight
opaque character differences.

The separate [cat/candy cases](../../data/cat_candy_reload_cases.json) and
[results](../../data/cat_candy_reload_validation.json) track converted ancestry.
They retain immediate game-written reloads separately from later travel and
prison checkpoints. The [gameplay record](cat-candy-transport-validation.md)
reports trial votes and parcel behavior; those outcomes are not established by
the byte-comparison runner.
