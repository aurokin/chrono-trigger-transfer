# Reproducible save-to-runtime checks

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

Five existing rescue cases supply 34 captured regions:

| Cases | Captured scope | Expected differences |
|---|---|---|
| DS immediate reload and Cathedral revisit reload | Events, location cache, roster/joined, inventory, keys, gold, characters and seven names | Each has eight opaque character-byte and thirteen location-cache differences, copied from the previously reviewed per-case comparisons |
| SNES immediate reload, Marle/battle reload and Cathedral revisit reload | Location, inventory, seven character blocks, roster, joined mask and events | None |

The DS name window excludes Epoch. The SNES captures do not separately cover
gold, names or all tech bytes. The DS location cache is not a continuously
updated world-position sensor. No blanket mask authorizes a new value at an
exception offset. The expected triples belong to their exact save/capture pair.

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
