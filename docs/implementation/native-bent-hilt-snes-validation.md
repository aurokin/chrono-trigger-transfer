# Native SNES Bent Hilt control

Updated October 10, 2026. The native SNES control completed the `66 → 69`
Hilt award, one normal world save, a fresh reload, Frog's postaward reply without
a repeat, the ordinary return to world `1F1 (31,95)`, and a second normal save/fresh
reload that preserves the revisit. This closes that
recorded native control. The [native DS control](native-bent-hilt-ds-validation.md)
is recorded separately; the per-step converted Hilt families were superseded by
the campaign profiles (October 17, 2026). No converter ownership is added.

The [machine-readable record](../../data/native_bent_hilt_snes_validation.json)
binds the producer, saved-file audit and separate qualification, reload
comparison, conversation, reward/copyback and world-return reviews. Raw
payloads remain ignored under `local-data/runtime-probe/native-denadoro-summit-20261008/`.
The [frozen reload manifest](../../data/native_bent_hilt_snes_reload_cases.json)
reproduces the ten saved/runtime region comparisons for Save32 and Save33
without operating an emulator. It does not replay their gameplay.

## Award, save and receiving conversation

The closed award at frame 9016 has counter `69`, one Hilt `51`, one Blade `50`
and one Hero Medal `B3`. From the already revealed `66` scene, only the counter
and Hilt entry change among the compared mapped regions. Earlier native scene
flags and woods rewards have separate qualifications.

The [saved-endpoint census](../../data/native_bent_hilt_snes_saved_roles.json)
compares the original Medal `66` world save with Hilt Save32. Its normalized
story differences are `000:66→69`, `0F3:20→30` and `0FF:16→96`; the raw
excluded byte `1EE` also changes `08→9C` and remains unknown. The ordinary
bag changes only by adding one Hilt `51`; Sword `50` and Medal `B3` remain
one each, and roster, joined members and keys hold. Optional-history byte
`007` remains zero, while `074` remains `03`. These saved endpoints include
the reveal and intervening battle processing; they do not isolate the award
handler or admit a transport mask. The paired DS endpoint is in the DS record.

One normal save advances count 31 to 32. Its frozen SHA-256 is
`7de0341d4fd2e26157ed335e532943803de8cc98a025e8268b124717a79a34ea`;
the selected checksum is 54082. All ten compared pre-save regions match the
saved file except the count, and all seven character records match.
Unselected bytes hold; the selected checksum outside the slot is accounted
separately. The raw audit's residual refusal remains preserved. A separate
review qualifies five unknown native changes at `589`, `5AD`, `5AE`, `81C`
and `81D`. Inherited invalid unused-slot checksums remain unchanged.

A new process loads that immutable file with all ten mapped regions exact and
no exceptions. The unsaved Frog revisit closes at frame 7934 after displaying
“Nary a soul remains to mend’eth the Masamune.” All eleven live region buffers
hold across the conversation; no second reward occurs.

## Ordinary return

The subsequent woods battles use initialized native battle resources,
separately from the saved character shadow. The last fight displays 104 XP,
6 TP and 660 gold. Active cache records gain exactly 104 XP and 6 TP; Robo and
Frog gain 78 reserve XP. All three complete 80-byte active records copy back
exactly from the earned native cache; reserve records hold across copyback.

The resulting active HP is `158/116/227`, MP `24/4/0`, EXP
`9014/7982/9002` and TP `383/228/371`; gold is 7751. Event `1EE` changes
`40 → 9C` during copyback. Its meaning remains unknown. Original strict
character/event guard failures are preserved with separate qualifications.

Ordinary southward movement and a neutral exit observation reach standing
world `1F1 (31,95)` at frame 21456. All nine protected buffers, including the
complete earned seven-character buffer, hold across the exit; only location
and locals change. The map-boundary refusal is retained as the endpoint
observation. The revisit and return are subsequently preserved by the second normal save
and fresh reload below.

## Revisit save and reload

Opening the native menu refreshes exactly nine derived character bytes: attack
and effective maximum HP for the three active members. These match the original
Save32 values; the other 551 character bytes and all ten other captured regions
hold. The strict character refusal and a separate qualification remain preserved.
Effective maximum HP is `277/228/265`; earned resources and growth remain intact.

One normal Slot1 save advances count 32 to 33 at frame 21696; a neutral
completion observation reaches frame 21876 with the displayed Save33. The
frozen SHA-256 is
`6d5d8d812120abeee172aa5b93dc47fcb66f075ff7ad7383bfce705b1ffbe074`;
the selected checksum is 45951. All ten mapped regions and all seven character
records match live state. Both other slots and bytes outside the selected slot
are unchanged, except its own checksum. Known timer bytes advance play time
from 05:05:00 to 05:10:39. Native changes at `5AD`, `818` and `819` remain
unknown and are preserved verbatim without granting converter ownership. The
raw residual refusal is retained with a separate native qualification.

A new process loads Save33 at frame 604: all ten mapped regions are exact,
with no exceptions. Its actual image shows the ordinary world return. The
owned parent and reload child are stopped, and both immutable Save32 and
Save33 files remain preserved.

## Limits

Earlier dependent inputs sometimes preceded personal inspection of their
screenshots. A later preview at frame 18772 has a separately recorded ordering
deviation. These do not establish strict end-to-end visual protocol or exact
input replay. A field read also failed before movement because an in-memory
tuple was compared with its JSON list representation; a distinct reader fixed
the comparison, with the original failure and complete matching bytes retained.

Converted orders, their game-written returns and receiving consumers are not
established by this block. It establishes no event
mask, general Hilt transport, original `086` predicate, audio or later campaign
acceptance.
