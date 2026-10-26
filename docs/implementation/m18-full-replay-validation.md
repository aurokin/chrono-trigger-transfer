# M18 full-route matched-party replay — incomplete

October 25–26, 2026. [Question](../../plans/playthroughs.md#m18-full-route-party-matched-replay-october-25) ·
[Evidence](../../data/m18_full_replay.json). Scratch:
`local-data/runtime-probe/pending-20261025/m18-replay2/` in the main checkout.

**No full route completed. The release gap remains open.** No converter defect
was established; conversion code is unchanged. All four outputs match fresh
current-CLI conversions byte for byte. Attempts, failures and ordinary saves are
retained; 31 owned sessions are stopped and ports 55920–55929 are free.

| Route | Full-route status | Retained partial result |
|---|---|---|
| #5 DS `BD → CF` | Incomplete | Identical 3,573-frame opening through `C3`; lobby save/fresh load. Later matched battles and Star Sword acquisition; upper Palace unfinished. |
| #6 DS `CF → D3` | Incomplete | Separate cell saves/fresh load at `CF`; later bag recovery in RAM. Second/third gear, gold, bosses and Magus unfinished. |
| #7 DS `D3 → D5` | Incomplete | Identical 15,697 frames through first Egg (`D4`); Clone/Nu-helper world saves and exact fresh reload. Death Peak attempts included defeat; no Spawn/revival endpoint. |
| #9 SNES `CF → D3` | Incomplete | Predicate-synchronized battles, two-gear cell save/fresh load at `CF`. Native later defeated; no escape/Magus endpoint. |

**Controls and limits.** Only each native roster span and selected checksum were
patched: #5 three, #6 six, #7 seven and #9 six actual roster bytes. SNES title byte
`1FE0:02→00` separately selects slot 1 for #5/#6. JSON lists every edit and input
hash. Independent levels, gear, bags, gold and history remain. Parties match at
entry; continuations use explicit battle/position/menu predicates and additional
inputs, so none qualifies as a full identical-input replay. Historical command
timeouts, exact-step overruns, failed navigation and premature “win” labels are
excluded from strict claims. The two identical prefixes have gap-free frame audits.

**Differences.** JSON compares counter, all events, roster/joined, inventory/keys,
gold, locations and characters at partial checkpoints. #5/#6 have no unmatched
new event transition there; #7 Nu helpers likewise retain only inherited event
differences. Native already owned Clone. At restock the same script bought a
native Star Sword (25,000G) and converted 50 Full Tonics plus 20 Shelters (38,000G); extra native
B inputs closed its menu. The selection cause is unresolved. #9 event `0B6`
changes `01→00` only in converted by the two-gear save. Character, equipment and
combat-resource deltas remain explicitly unresolved where causal isolation is
missing. They are **not classified as RNG or converter defects**. Suspected
Blackbird equipment misassignment was not confirmed. CF stashes remain original;
a native run choosing the desired party before confiscation would strengthen that
control without expanding the roster-only patch.

Strict fresh-load checks remain **false** for #5/#6 follower-position rewrites
and #9 character/tertiary-position rewrites, observed in both native and converted
controls. #7 Nu-helper reloads pass every mapped region. These partial loads do
not substitute for the four missing end saves. Optional #8/#10 were not attempted.

Proposed replacement release-gap wording:

> M18 routes #5, #6, #7 and #9 have matched-party native replay checkpoints,
> including the Time Egg award on #7. Full-route native replays through Ocean
> Palace/confiscation, Blackbird/Magus and Death Peak/revival remain unverified;
> continuations required predicate synchronization and include unresolved differences.

T0: ruff, basedpyright and xenon pass; private tests **4,220 passed / 5 skipped**,
absent-private **2,913 / 1,312**, both **100% coverage**, real exit codes 0.
No release check: evidence-only changes.

Follow-up: [DIV](m18-divergence-validation.md) isolates the restock and `0B6`
differences to inventory capacity and confiscation-owner history. The full-route
gap and other qualifications above remain.
