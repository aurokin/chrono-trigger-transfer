> Historical record: `source_inventory` profiles were retired on November 15, 2026; the campaign profiles supersede them.

# Partial round-trip invariants

These are the CT-014 software contracts for the player-state fields. They describe
decoded state and declared loss, not whole-save equality. Both directions patch a
selected template slot. The rows on key items and party describe the `*.default` and
`source_inventory` profiles; the campaign profiles (the defaults) carry keys, roster
and story from the source ([mapping matrix](../overview/mapping-matrix.md#experimental-campaign-story)).

The executable acceptance cases are in
[`test_roundtrip.py`](../../tests/games/chrono_trigger/directions/test_roundtrip.py),
with name guard cases in
[`test_forward_name_guards.py`](../../tests/games/chrono_trigger/planners/test_forward_name_guards.py)
and
[`test_reverse_name_guards.py`](../../tests/games/chrono_trigger/planners/test_reverse_name_guards.py).

| Field | SNES → DS → SNES | DS → SNES → DS |
| --- | --- | --- |
| Names | Supported names fitting both encodings retain decoded text. Capacity is five SNES glyphs plus a terminator and ten Shift_JIS bytes; these are not interchangeable limits. | Supported text retains decoded text. Full-width ASCII and ideographic spaces become their narrow equivalents, with an explicit assumption. |
| Unrepresentable names | Preserve the individual DS template name and report source and retained text as a loss. The return trip therefore carries the retained name. | Preserve the individual SNES template name with an explicit loss. No truncation or transliteration of unsupported glyphs is attempted. |
| Gold | Values through `0xFFFFFF` survive unchanged. | Values above `0xFFFFFF` saturate at that storage limit, with an explicit loss; the return trip retains the saturated value. |
| Save count | Values through 99 survive unchanged. Larger values clamp to 99 on DS with an explicit loss; a bound sidecar restores them on return. | Values above 255 saturate at 255, with an explicit loss. |
| Timer | Whole seconds through 99:59:59 survive. SNES frame precision is lost on the first hop and is reset to zero on return, with assumptions describing the loss. | Seconds through 359999 survive. Larger values saturate at 359999, with an explicit loss. Both DS timer fields receive the same seconds on return. |
| Ordinary inventory under `source_inventory` | Shared item quantities survive repeated trips exactly, including removal of absent source items; equipped copies are not subtracted. | The same invariant applies, provided raw validation accepts both bags. DS-only or uncertain entries reject the conversion. |
| Story key items | Each destination retains its own template key bytes and locations. | The same template ownership applies; differing source keys are reported rather than moved between stories. |
| Party | Defaults reorder only the same active members at the template's active positions; inactive identities and holes remain unchanged. | The same restriction applies; membership and availability remain template-owned. |
| Confirmed character and tech fields | Representable owned state survives the tested round trip; unsafe equipment or inconsistent tech state remains guarded. | Reverse planners own only the confirmed representable subset. This does not imply preservation of DS-only character state. |

The rows above describe trips without a restoration sidecar. With a sidecar
from the first hop, the return trip restores the source name, gold, save count
or time for each field whose returning value still equals the exported value,
provided the return profile writes that field and the returning save has not
lowered any recorded lineage marker. This covers DS full-width names,
names either platform could not hold, and DS gold, save count and time above
SNES limits. A field changed in play keeps the played value.
[`test_sidecar_roundtrip.py`](../../tests/games/chrono_trigger/directions/test_sidecar_roundtrip.py)
exercises both starting platforms, per-field played-change precedence and
restored fields that are not captured again; the
[operator guide](operator-guide.md#restoration-sidecars) states the binding rules.

The ordinary inventory test covers every shared ordinary ID with varied quantities,
four consecutive transfers starting on either platform, and higher-count templates.
Every output becomes the next input. Assertions inspect decoded output and actual
key bytes, so a template merge cannot masquerade as source-exact transport. Default
forward inventory still uses its compatibility merge policy and does **not** promise
this exact-bag invariant.

Default-profile capability tests disable each of names, resources, progress,
characters, inventory, and party independently. They verify that the disabled
canonical group retains the template values while the enabled groups transfer
distinct source values. They also compare every byte outside declared writes and
the selected checksum. Strict inventory profiles deliberately require inventory
ownership; disabling inventory on such a profile is a configuration error.

Party tests additionally exercise native departure `[00,02,84]`, all supported
inactive IDs `80..86`, inactive holes, and repeated inactive identities. They
compare output bytes outside active positions and the selected checksum. Sparse
targets need raw positions consistent with decoded active order; missing or
inconsistent metadata preserves the whole target party. IDs `87..FF` remain
unknown. The encoding is supported by independent
[SNES rescue](../../data/snes_rescue_scene_evidence.json),
[SNES roster](../../data/story_roster_static_evidence.json), and
[DS](../../data/ds_rescue_scene_evidence.json) producer/consumer research.
[Rescue validation](rescue-progression-evidence.md) additionally records native
departure save/reload on both platforms, including duplicate inactive Frog entries.

The name boundary tests include a valid SNES name containing four ellipsis glyphs:
it expands to twelve ASCII periods and cannot fit the DS name field. Planning now
reports preservation rather than declaring an exact write that later fails in the
writer. A coupled Cathedral checkpoint refuses advancement when any required name
must be preserved or lost.

## Limits of this evidence

- Resource bounds above are serialized field capacities, not newly established
  gameplay limits. Synthetic boundary tests do not prove that the games display
  or retain unusually large values during play.
- The name invariant concerns decoded text. Alternate SNES glyph encodings and
  trailing padding need not survive as identical bytes.
- These tests do not recover sub-second time, DS-only items, unavailable party
  members, or source story state. Overflowing elapsed time returns only through
  a bound sidecar. Sidecar restoration of full-width DS names passed a played
  DS → SNES → DS loop ([sidecar round trip](sidecar-roundtrip-validation.md)); other
  captured fields are unit-tested only. Silver Points and Cat
  Food remain outside the default resource contract; separate guarded
  [Silver Points profiles](silver-points-transport-validation.md) have bounded
  runtime acceptance.
- Unit tests do not establish arbitrary cross-version or cross-region behavior.
  Recorded emulator acceptance remains separately documented in
  [character fidelity](character-fidelity-validation.md),
  [Cathedral checkpoint validation](cathedral-checkpoint-validation.md), and
  [repeated inventory transport](repeatable-transport-validation.md).

CT-014 can be assessed as complete for these explicitly partial invariants. General
faithful transport and further progression checkpoints require independent evidence.
