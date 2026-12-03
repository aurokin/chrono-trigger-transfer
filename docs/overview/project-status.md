# Project status

Updated December 3, 2026. [Index](../INDEX.md) · [Milestones](../../plans/project-completion.md)

The project has **one player command**, `ct-convert SOURCE DESTINATION [options]`,
for SNES ↔ DS and bounded DS ↔ Steam (with the owner's pinned executable).
Version **1.3.0** (Steam on Windows and Steam Cloud checked on real machines, two path
and report fixes; conversions as in 1.2.2) was released December 3, 2026 (tag `v1.3.0`)
and is what the live page runs. The browser page was rebuilt from scratch on
the new engine API in M49 ([record](../implementation/m49-page-validation.md)).

M1–M49 are closed. M40 closed December 3, 2026: a converted save was imported into the
Steam game on a Windows PC and followed through Steam Cloud to a second machine
([record](../implementation/m40-windows-cloud-validation.md)). Steam Deck is unverified.
The lead maintains the [milestone checklist](../../plans/project-completion.md).

## Conversion behavior

| State | Carry the whole playthrough (default) | Keep the destination's story |
|---|---|---|
| Shared story, location, keys, available party | Source | Destination |
| Names, characters, resources, supported gear, time | Source, with reported limits | Same |
| Ordinary inventory | Source-exact counts, consumed items absent | Same in both directions |
| Active party | Source roster | Only reorder the same active members |
| Techniques, TP, magic access | Source with story and loadout guards | Coupled transfer only when compatible with retained story/loadouts |
| Silver Points, Cat Food | Source story | Destination story |
| Battle/message preferences | Source | Source |
| Button layout and platform-only settings | Destination | Destination |
| Other slots and unowned bytes | Destination | Destination |

These are write boundaries, not proof of every gameplay interaction. Internally
these are the campaign and `*.default` profiles; the player chooses the second
mode with `--keep-destination-story`. Retired experiments are no longer shipping
choices. [Ownership details](mapping-matrix.md) · [Player guide](../implementation/operator-guide.md).

SNES/DS covers world-map and save-point saves through `D6`, including New Game+
playthrough state. Title-screen unlock is separately opt-in with completion proof.
M42 fixes DS-only gear return, area admission, technique safety, DS gate/movie
derivation and clear-count restoration. M46 carries shared preferences; M47
unifies the CLI/report/browser summary and makes keep-story ordinary inventory
source-exact; M48 removes superseded profiles.

Restoration files (`<output>.restoration.json`) preserve supported values the
other platform cannot hold. Played values take precedence. DS-only items and
progress return under the documented binding/merge rules; sub-second SNES time
is not restored. Campaign saves inside DS-only areas refuse with a leave-and-save
instruction. [DS-only return evidence](../implementation/m43-play-dsonly-validation.md).

## Evidence and remaining limits

[M47](../implementation/m47-shape-validation.md) records the final **944-case**
release check, all passing with none unavailable, and the 212-entry corpus sweep:
209 conversions, three known malformed bags refused, no checked return-state
mismatches. These offline checks do not establish successful in-game continuation.

Native paired differential evidence covers 51 pairs through `D6` (including two
mixed world/field pairs). Automated load/save/reload and targeted play cover
story consumers, vehicles, ending/New Game+, DS-only returns and native late
checkpoints. See [campaign differential](../implementation/campaign-differential-validation.md),
[M18 late play](../implementation/m18-late-play-validation.md),
[owner saves](../implementation/m43-owner-validation.md) and the
[playthrough results](../../data/playthrough_results.json).
Long continuous converted runs remain in progress, as do full-route native
replays with identical inputs for the historical M18 routes. Stored stats the
source menu would not reproduce are carried as stored.

Validated versions: USA SNES, Japanese Super Famicom, USA/European DS and Japanese
DS, at the [declared revisions/cores](../../data/declared_versions.json).
[European/French](../implementation/european-ds-validation.md),
[Japanese DS](../implementation/japanese-ds-validation.md) and
[Japanese SFC](../implementation/japanese-sfc-validation.md) records state native
and static evidence. Save name encoding only suggests region; renamed parties
can defeat clues. Real hardware, other emulators and other revisions are unverified.
Windows evidence is CI plus one session on a real PC (the command, the page in
Edge, Chrome and Firefox, and one Steam import). Physical browser devices, the
Safari app and spoken screen-reader output remain untested.

Steam is CLI-only, pinned to build 11890051, bounded by gates on both saves.
Sampled offline Proton imports/play have evidence, as do one native Windows import
and its trip through Steam Cloud; Steam Deck and Steam's rules for resolving
differences without a dialog are unverified. See the
[gate matrix](../implementation/steam-gates-validation.md),
[late scope](../implementation/steam-late2-validation.md) and
[independent review](../implementation/steam-review-validation.md).
SNES ↔ Steam requires two real DS hops and does not guarantee restoration across
all three platforms.
