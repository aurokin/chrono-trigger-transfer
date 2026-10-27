# Steam M38E — played returns, vehicles and cycle guards

October 26, 2026. **Offline experimental work; M38 remains open.**
[Machine-readable evidence](../../data/steam_m38e_validation.json) records all
44 Steam archives, 82 DS corpus slots, 38 nearby-counter comparisons and four
returns from retained M38C/M38D native continuations. Those comparisons are
independent plays, **not matched Steam/DS pairs or T1**. No game, emulator,
remote host or Steam session ran. Steam remains outside CLI/browser/profiles
and release scenarios. Further hops capture the actually restored name projection. Private snapshots
and the reproducer remain under
`local-data/runtime-probe/pending-20261025/steam-m38e/` in the main checkout.

`steam_played_return` adds a separate schema-v2 capture/return API. It records
both logical slots, cross-checks their digests, reproduces the shared export and
requires reverse format/profile/both-slot identity. Timer, all seven EXP totals,
DS save count when available, and story counter cannot regress. These establish
plausible descent, not authenticated save identity. Changed exports must remain
first-cycle across original/export/return/template; old one-snapshot sidecars
remain exact-only. An unchanged export still restores the entire original slot.
A played return uses the ordinary experimental planner for **played** shared
story/location, roster, characters, gear, inventory, techs, gold and timer.

- DS returns recover each original 16-byte name record only while its Steam
  name still equals the exported name. A changed name wins. Minimap, area
  registry, music, tech/item/bestiary and extras bitsets OR-merge with the
  first-cycle template, following the DS/SNES history rule. Steam play does
  not synthesize new DS discovery/history entries.
- Steam returns recover independent repeated Crono/Marle names only while the
  associated DS primary name remains equal after width normalization and the
  original text fits the target's individual UTF-8 byte length. Otherwise the
  report retains the played value or marks restoration unrepresentable.
- Opaque bytes, locals, resource upper bytes, save count, Arena/training records
  and exclusive progress have **no played restoration rule**; they stay the
  template's. No whole-slot fallback can undo play. Writes and per-field outcomes
  are reviewable; DS checksums refresh and callers install only the selected slot.

The archived Cathedral, `5D` and `6C` Steam continuations return offline with
played shared state intact and original DS glyph bytes restored. Their clocks
advance to **3,708 / 20,451 / 21,887 seconds**. The M38D native DS continuation
returns to Steam at **3,767 seconds**, keeping the native DS save-count advance
as lineage evidence (6 → 7). These returned outputs have **not** been loaded.
Public generated tests cover both exact directions, played changes, history
union, names, unrepresentable lengths, byte preservation and refusal guards.

**Vehicles remain gated.** Packed Steam `1E1F+δ` corresponds provisionally to
DS `205E` (selector); Steam `1E20+δ` starts Epoch X, corresponding to DS `2060`.
The JSON maps all 13 fields, accounting for DS alignment. All 44 selectors follow
state 2 → 2, otherwise 0: 40 zero and four 2. Epoch flags are 00/80/A0/A3;
Dactyl flags 00/80; the unused record is zero throughout. These observations and
DS ROM evidence do not qualify Steam boarding/flight/era consumers. No nonzero
family was widened. A stale nonzero Steam selector now refuses conversion too.

**NG+ remains refused.** Event `1CF&10` and extended-script bit 0 agree in 44/44
archives (12 set). Resource upper bytes agree in 44/44, ranging 0–12, but
`29_dreamsend` holds upper 1 with both NG latches clear; the candidate clear count
is zero throughout. M38B's independent upper values 1/2 survive native saves.
An ending/count relationship is a hypothesis, not a decoded cycle counter.
The guard now also refuses the independent script latch and NG+ DS templates;
any event `1FB` still refuses conservatively, including non-cycle ending bits.
A changed Steam resource upper byte refuses played-return descent.

Required native follow-up: load/save/fresh-reload all four returned outputs;
exercise repeated-name consumers; collect matched first-cycle Epoch grant,
parking/eras, boarding, wings/flight/landing, End of Time docking and Dactyl
controls; then freeze clear/title-unlock/NG+ start/second-cycle controls with
independent upper-byte and gold/time carry checks. JSON questions E1–N2 specify
the controls. No Steam NG+ or nonzero vehicle acceptance is claimed.

T0 exits are all **0**: ruff, basedpyright and xenon; private pytest
**4,305 passed, 5 skipped**; absent-private
**2,998 passed, 1,312 skipped**. Both have **100% line/branch coverage**.
Release check: **1,040 pass, zero fail/unavailable**, passed and complete true;
no frozen-case changes. These checks do not establish native returned-output acceptance.
