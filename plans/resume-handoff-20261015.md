# October 15 continuation checkpoint

Checkpoints and observations through 03:46 UTC on October 15 (October 14 in Denver).
The project remains a partial transport. No campaign, character-family or
independent-release gate closed during this checkpoint round.

## Later gameplay observations: 03:46 UTC

The full checkpoint below remains historical. These subsequent closed operations
do not describe later inputs; consult the current local action journals before
continuing a session.

- Native DS Hilt continuation D used one Mid-Potion on Lucca. Two complete
  saved-layout observations, each containing twelve matching pairs, establish
  HP **84 → 235/235**, Mid-Potion stock **9 → 8**, and MP unchanged at **2/38**.
  Every other saved byte held, including the observed locals. The owned image
  separately shows Lucca selected, 235/235 HP, 2/38 MP and stock 8. Operation 274
  closed at frame 17705 / input count 618; both inputs / 124 frames were spent
  and the allowance retired. MP recovery, woods continuation and Save33/fresh
  reload remain open. Independent local proof:
  `root-D17705-heal274-independent-reopen-v1.json`, SHA-256
  `387075fc65528ee7c998575c0e0d7cee40830627171fc9f4adaede9e28505363`
  (16616 bytes), under the summit audit directory.
- Converted SNES ascent B reached a visible Free Lancer battle after one
  NONE240 observation. The strict post-input collector correctly stopped on its
  first, unpaired location read: primary saved tuple `093 (33,24,11)` became
  `093 (43,15,1)`. It did not read the remaining post-input state or live X/Y.
  Preserve that negative result; it is not a measured movement delta or complete
  state comparison. The sole owned image shows battle UI and full party HP.
  Operation 275 closed at frame 23287 / input count 541; its one-input,
  240-frame allowance is spent and retired. Independent local proof:
  `root-B23287-observe275-root-reopen-v1.json`, SHA-256
  `6995e6ef91d0c664b62d3727c16e38ac6840afb8584ab2e03ca4db36387f1b6c`
  (9021 bytes). A subsequent, separate read-only acquisition returned all eleven
  saved-layout pairs and six header pairs at the same frame. It confirms the
  new saved location and one changed local byte; the other nine families held.
  Header X/Y and map masks read zero during battle and have no current field
  navigation interpretation. This later acquisition does not change the original
  strict collector's failure. Battle resolution, summit award, save/reload and
  returns remain open.
- Converted DS ascent A reached readable Attack/Tech/Item cards. A separate
  read-only observation returned ten reads with matching context, readiness and
  queue windows. Its fixed-slot readiness interpretation corrects the earlier
  invalid `index < count` assumption. Queue bits do not prove that an item took
  effect, and the saved inventory mirror need not equal the native battle bag
  before copy-back. No further item debit or attack is justified by those
  observations alone; Crono 80 HP and Lucca 88 HP remain below the attack floor.
  A subsequent Up4 completed at frame 29107 / input count 661 with all twelve
  saved-layout regions held, but its image still showed Attack highlighted.
  The intended Item highlight was not observed; handling remains unresolved.

These are ordinary gameplay observations. They add no converter write ownership
and close no summit, Hilt transport, campaign or independent-release gate.

## Latest checkpoint: 02:45 UTC

The latest complete local record is
`local-data/runtime-probe/marle-silver-earring-20261010/continuation-handoff-20261015-0244-closed-v75.json`,
SHA-256 `4b70951bb5fa571d8e6d70a360820bbbb834de788ecc908b3292c6eb498a2f7d`
(432798 bytes). Its writer verified 1122 referenced files and exact closed
journals. All native scopes are stopped and no tool handles remain pending.
Check subsequent local records before input.

| Lineage | Closed frame / input count | New observation | Remaining boundary |
|---|---|---|---|
| A | 28983 / 659 | Fourteen read-only queries returned seven matching pairs: two code signatures and a manager/vtable-header bracket. The signatures match source overlays 0/3; the header matches the source's `cField` type | These are source-compatible candidates, without current-PC, initialization, battle-phase, control or readiness proof. Earlier null-pointer results remain unpaired negatives; the attack floor remains unchanged |
| B | 22915 / 537 | Up112 completed, but the position check failed: paired X/Y were `2B80/10E2`, versus predicted `2B80/0AFF`. All ten persistent families held; local byte `00E:12→10`. One owned image shows the cliff path without dialogue or battle UI | The following NONE1 was never emitted; its one-input, one-frame allowance is retired. The mismatch's cause, current control, further route and summit acceptance remain unresolved |
| D | 17323 / 608 | A released read-only menu observation confirmed cursor 6, scroll 0, selection flag 0 and Mid-Potion ×9. A later preparation-test isolation failure caused an unissued saved-layout read, detailed below | No recipient, item-use, input, frame advance or image occurred during that failure. Lucca remains at the prior observed 84 HP / 2 MP; recipient opening and healing remain open |
| T | 1572 / 29 | Parked; unchanged journal | Field control, broader no-repeat acceptance, paired DS examination and repair remain unverified |
| M | 12159 / 225 | Parked; unchanged journal | Remaining growth/accessory experiments |

B's preceding route sampler read 170 bounded spans, 280 bytes total, as 85
immediate matching pairs on five planes. Every sampled byte matched the ROM
default. The later actual-position mismatch remains a failed prediction;
retained plane data does not establish lifetime, actor collision, control or
arrival. No cause is inferred from the stopped image.

Operation 261's focused model test patched the parent client but left Python
child-process creation unrestricted. A test invocation spawned the real reader
against the live, unchanged DS specification. It performed 30 logical / 32
physical reads and two paused status calls at frame 17323. The recorded twelve
saved-layout pairs matched the prior observation. It sent zero inputs, advanced
zero frames and produced zero images or journal events.

The focused driver failed with actual outer exit 1; its reader child returned 0.
Those outcomes are retained separately. No standalone BEFORE outer receipt was
invented. The whole preparation's zero-native claim is false. Operation 261 is
permanently unreleasable, all four unrequested inputs / 129 frames are retired,
and the extra read is not adopted as new current authority. Independent file
review confirmed the unchanged journal and preserved the prior 248/253 basis.

Replacement preparation must deny unexpected Python child processes and socket
creation before model execution, with explicit exceptions only for the exact
read-only source/process checks. A regression must demonstrate that the escaped
child route is blocked before process creation or network access. No replacement
input is released at this checkpoint.

Remaining proposals are A's fixed-marker read-only observation, D's corrected
recipient-opener preparation and B's source-only position diagnosis. Historical
operation identifiers 256–259 are retained and must not be reused. No converter
write ownership or broad gameplay gate changed.

## Earlier checkpoint: 02:04 UTC

The latest complete local record is
`local-data/runtime-probe/marle-silver-earring-20261010/continuation-handoff-20261015-0202-closed-v72.json`,
SHA-256 `74a7953c9d4450e25494474df037a16e4d77ee2e172d5d978f7db5a2252d349f`
(419420 bytes). Closure completed at 02:04 UTC; the filename retains the start
time of checkpoint preparation. Its writer verified 1094 referenced files and
exact closed journals. All covered native scopes are stopped, their allowances
are permanently retired, and no tool handles were pending at this checkpoint.
Check subsequent local closures before input.

| Lineage | Closed frame / input count | New observation | Remaining boundary |
|---|---|---|---|
| A | 28983 / 659 | One NONE120 observation produced twelve matching saved-layout pairs and an image with HP/MP panels. Two separate read-only probes, at frames 28863 and 28983, each stopped at the first unpaired null pointer | The pointer's current owner and lifetime, battle phase and action readiness remain unresolved. Crono 80 HP and Lucca 88 HP remain below the current attack floor of 100 |
| B | 22803 / 536 | Up64 then NONE1 moved paired Y from `15FF` to `11FF`; map `093`, slot `02`, X `2B80`, floor `01` and masks `3F1F` held. Both episodes closed positively and retired their two-input, 65-frame allowance | Current cell is `(43,17)`. The next route, ladder/control acceptance, award, save/reload and actual returns remain unverified |
| D | 17323 / 608 | Three Down4/NONE1 pairs visibly moved the Inventory/Consumables highlight to Mid-Potion ×9. All twelve saved-layout regions stayed unchanged; the six-input, 15-frame allowance is retired | No recipient or item-use input occurred. Lucca remains 84 HP / 2 MP. Menu identity and selection state require their own bounded observation before use |
| T | 1572 / 29 | Parked at the recorded post-load conversation and purchase-prompt dismissal | Field control, broader no-repeat acceptance, paired DS examination and repair remain unverified |
| M | 12159 / 225 | Parked; unchanged journal | Remaining growth/accessory experiments |

A's NONE120 changed local byte `1FC:03→00` and primary-location bytes
`2:17→14`, `3:0E→0A`, `4:00→02`; primary RAW became `9600140A02`.
The other ten regions held. These are retained runtime observations under an
ANY-matching-pair post-input contract, without new location semantics or write
ownership. The earlier 14-read source snapshot belongs to frame 28863 and was
not refreshed by either null-pointer result. Each null result used one four-byte
read and one status call; its seven unused reads were retired. Neither result
qualified a pointer pair, dependent windows, battle absence or readiness.

Review also found that local experiment helpers could stop correctly on a
changed source, reader or process but fail to close the interrupted record.
Separate metadata closure paths now retain the actual failed stage and partial
evidence, mark source qualification unknown, and retire unused authority without
additional native calls. Focused models cover persistent drift, failed or orphaned
steps, and malformed logs. Requested frames remain separate from confirmed
emulator progress; unknown counts are not reported as zero. These helper changes
do not expand converter ownership or close a gameplay gate.

The next local proposals are read-only menu identity checks, source-derived
ascent routing, and reassessment of the unresolved summit pointer. They remain
unissued at this checkpoint. Historical operation 256 is retained; do not reuse
its identifier.

## Earlier checkpoint: 01:08 UTC

The later complete local record is
`local-data/runtime-probe/marle-silver-earring-20261010/continuation-handoff-20261015-0108-closed-v69.json`,
SHA-256 `677f2df8bb0e3430944f1e477afa39d6abd509e36b0dd78d5e055078f9ae565f`
(321249 bytes). Its writer verified 1046 referenced files and exact closed
journals. All covered operations completed and their input budgets were retired.
New source-only designs remain unissued. These records preserve evidence, not
restorable emulator state; consult subsequent local closures before any input.

| Lineage | Closed frame / input count | New observation | Remaining boundary |
|---|---|---|---|
| A | 28863 / 658 | A zero-frame probe returned 14 matching reads, 62 bytes and two paused statuses. Game flags, the request DWORD and WORD8 were zero | Battle phase, cache, readiness and field control remain unknown. Crono 80 HP and Lucca 88 HP remain below the current battle floor of 100 |
| B | 22738 / 534 | Up16 then NONE1 moved the paired field Y from `16FF` to `15FF`; map `093`, slot `02`, X `2B80`, floor `01` and masks `3F1F` held. Ten persistent saved families held; runtime locals changed | Current cell is `(43,21)`, at the northern edge of the retained strip. Further map-plane sampling is prepared; ladder acceptance, award, save/reload and returns remain open |
| D | 17308 / 602 | A4 then NONE120 opened the readable Inventory/Consumables page with Athenian Water highlighted. All twelve saved families held | No recipient, confirmation, consumption or healing. Lucca remains 84 HP / 2 MP; nine Mid Potions and two Mid Ethers remain available |
| T | 1572 / 29 | Down4 visibly selected No at Melchior's purchase prompt; A4 then NONE120 dismissed the prompt. All eleven saved families held | This records the post-load conversation and visual dismissal. Field control, broader no-repeat acceptance, paired DS examination and repair remain unverified |
| M | 12159 / 225 | Parked; unchanged journal | Remaining growth/accessory experiments |

The A read-only probe's first wrapper imported an older reader. Its model setup
had substituted the selected reader and masked that startup mismatch. Root review
caught the error before release or native execution. The unrun packet and earlier
model results remain retained with their startup qualification withdrawn. The
corrected packet pins the actual reader before import and checks it again after
import; eighteen reader controls and eight startup/pipeline cases passed before
the actual observation. No attack or confirmation was sent under that probe.

The earlier checkpoint below remains a historical snapshot. Its statements about
unreadable menus and incomplete prompt rendering are superseded only by the
specific later observations above. None establishes new converter ownership.

## Resume from the closed evidence

The earlier complete local checkpoint is
`local-data/runtime-probe/marle-silver-earring-20261010/continuation-handoff-20261015-0020-closed-v66.json`,
SHA-256 `52b2ac312e06ff861d25e2bf7872ea9a0f338eeb869fb873bf09a9055a113f63`
(226852 bytes). Its writer verified 951 referenced files and exact closed action
journals. This is a dated checkpoint, not a claim that the processes remain alive
or that later actions have not occurred. Check newer local records before input.

Main remained clean at `2af3dddeeb2af940ffe4ea13ec465de42cda0a77`.
The active runtime sessions retain their original source, module, save, process
and configuration bindings. Do not rebind those records to another revision.
All operations covered by this checkpoint completed; no owned tool handles were
pending. This does not prove core callbacks settled, an ordinary save occurred,
or unsaved progress can survive a process exit or outage.

| Lineage | Closed frame / input count | Observed boundary | Still unverified |
|---|---|---|---|
| A: converted DS summit ascent | 28711 / 656 | Paired full-width reads of all twelve saved-layout families; saved primary location `096 (23,14,0)`; owned image shows an open mountain clearing and field HUD | Field control, summit award, Save53, fresh reload and actual return |
| B: converted SNES summit ascent | 22711 / 529 | Saved-layout/header observation followed by 25 matching pairs of five-byte map-plane rows; no input or journal change in either observation | Ladder/control acceptance, summit award, ordinary save/reload and actual return |
| D: native DS Hilt continuation | 17058 / 598 | One X4 probe, all twelve observed families unchanged; forest/minimap/icons/party HUD visible | X acceptance, readable menu, healing, woods continuation and Save33 reload |
| T: native SNES Melchior continuation | 1200 / 23 | One physical A4 probe, all eleven observed families unchanged; Melchior red-stone/repair text still rendering, no choices visible | Dialogue completion, no-repeat consumer, paired DS examination and repair progression |
| M: native DS Marle lineage | 12159 / 225 | Parked; unchanged journal | Natural next-level and remaining accessory-family experiments |

Counts are journal input counts, not gameplay-completion measures. B and T have
eleven total saved-layout families; A and D have twelve. Locals are observations
of runtime scratch state and do not acquire converter write ownership.

## Retain failures and limits

A's preceding Up20 completed at frame 28591, but its strict primary-location check
failed before the remaining post-input domains were read. No following screenshot
was attempted under that scope. The failed seal and original partial result are
retained. A separate, zero-input fresh snapshot subsequently established matching
full-width RAW pairs. It did not turn the original failed probe into a pass.
The next NONE120 observation changed only four local bytes; the other eleven
families matched that fresh snapshot. Its image establishes a visible clearing,
not a source-verified scene handler or reward endpoint.

T's first launch wrapper used a missing recipe key and stopped before launching
the selected child or contacting the emulator. The failed outer receipts remain
archived. The corrected wrapper ran the unconsumed scope. The independent reopen
checks the archival files separately; their former path labels are not aliases
for current evidence.

B's read-only map snapshot contains 125 distinct bytes, read twice in immediate
five-byte row pairs: source columns 41–45, rows 21–25, on P1/P2/P3/exit/chest planes.
The source-defined column 43 strip supports an empirical Up candidate. Retained
plane bytes do not prove buffer lifetime after an input, current control or an
accepted ladder transition. No object count was inferred from work byte 12000.

D's input trace supports the physical X mapping through the installed core. A
readable menu has not yet appeared. Historical menus needed additional neutral
frames after X; that supports an observation probe, not a claim of acceptance.
Lucca remains at 84 HP / 2 MP and the observed item stock and gold are unchanged.

## Next work

1. Consult newer local closures, then finish the bounded rendering/observation
   probes and inspect their owned screenshots. Avoid choosing menu options or
   repeating dialogue responses from an unverified scene.
2. Continue both converted summit ascents. Obtain ordinary game-written summit
   saves and fresh-process reloads, then both actual return orders and their
   receiving consumers before calling the separate summit contract accepted.
3. Finish native Hilt/examination consumers, healing and ordinary save/reload
   boundaries. Curate the Medal/Hilt family and qualify the corresponding actual
   converted saves in both orders before widening story transport.
4. Continue the remaining campaign packages, character families, fair history,
   both starting-order campaign chains and independent release acceptance in
   [the completion ledger](project-completion.md). Their gates remain open.

## Isolated software work

[Draft PR 3](https://github.com/aurokin/chrono_trigger_transfer/pull/3), commit
`9cf9e4b4a502927f27ee913f1ff7490f7f483533`, prevents field navigation dry-runs
from emitting neutral inputs while waiting for objects or route initialization.
It lives in a separate worktree and has not changed the runtime checkout.

Its local validation passed 3156 tests with 208 private-fixture skips and full
statement/branch coverage of the exercised source. Lint, type, complexity,
formatting and diff checks passed. CI also passed package build/install and CLI
checks outside the checkout. These checks cover the software change; the new
source was not exercised against a live emulator in these pinned sessions.

All raw saves, ROMs, states, binaries and local runtime evidence remain ignored.
Only derived findings and provenance belong in the repository.
