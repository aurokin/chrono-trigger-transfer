# Optional title New Game+ unlock

October 25, 2026. [Operator contract](operator-guide.md#optional-title-new-game-unlock) ·
[Record](../../data/title_unlock_validation.json) ·
[Native ROM/save evidence](../../data/ngplus_title_evidence.json).

`--unlock-new-game-plus` enables `title_unlock` ownership for one conversion.
The planner accepts the source file's native title gate (DS settings must be
structurally and checksum valid), selected-slot `1CF&10`, or DS `1FB&45 == 45`.
It records every proof; without proof it warns and converts without the unlock. Already
nonzero destination gates keep their bytes. No profile enables the group.
Writers accept only the declared absolute gate byte: SNES `1FE2=FF`, DS `7859=01`.
The DS writer validates settings type, length and u16 version, then refreshes its
checksum only when the gate changes. All other file writes refuse.

T0 covers each proof, invalid settings, all-cycle-bit matching, selected-slot
scope, writer whitelists, mixed address spaces, overlap rejection, preservation
checks, both CLI directions and auto-selection, dry runs, no-proof output
suppression (including existing saves/sidecars), already unlocked gates, `.dsv`
wrapper preservation and schema validation. Coverage is 100% with and without
private data. Native M13 tests reproduce the entire finished DS file from its
locked copy and the entire SNES completion file from its pre-Lavos SRAM; SNES
completion changes only `1FE2`, outside every slot checksum. The frozen release
check remains 1,040 pass, zero fail, zero unavailable, complete.

T3 uses M13's finished SNES `c2-snes9-ngplus/input.save` onto its locked DS template,
and finished DS `c1-ds2/frozen/clear-data.sav` onto locked `c2-snes8/input.save`.
Each title/load screen offers New Game+ only with the flag. Both converted slots
start New Game+ through the native menu and enter the opening. Captures show
`1CF=10`, DS `1FB=45`, and every character's level, max HP and max MP equal to the
converted slot. Control conversions without the flag retain the locked title.
Sessions, screenshots, captures and logs are under ignored
`local-data/runtime-probe/ngplus-unlock-20261025/work/`; the JSON record links them.
Only assigned ports `55850..55859` are used; sessions are retained and stopped.
SNES New Game+ resets the save counter to 1. The original SNES session's freeze thus
refused its old-cycle baseline (expected 64); a fresh session from the game-written
save supplied the new baseline, and its second normal save was frozen and reloaded
with all ten mapped SNES regions exact. The DS game also saved and its frozen save
was freshly loaded; the comparator returns 2 for the eight documented opaque
character offsets `7,26,27,94,95,103,122,123`. Identity, all other regions and the
checked stats are exact; the raw comparator failure remains in the record.

Limits: this check does not replay a whole new campaign or another ending, qualify
another game revision, or settle the previously observed attract-sequence difference.
The frozen release check verifies default conversion bytes, not gameplay.
