# Native SNES festival, Ayla and Kino checkpoints

Recorded October 15, 2026. Ordinary play from the qualified prehistoric Save37
reached story **78**, acquired Dreamstone, lost the Gate Key and recruited Ayla.
Normal world **Save38** passes a strict fresh-process comparison for all ten
mapped saved regions. A later native Kino consumer reaches **7B**, normal
**Save39** and another exact fresh reload. Its forest battle consumer now has
normal **Save40** and an exact fresh reload. A fresh Save40 consumer clears a
second forest battle and the southern exit, with normal **Save41** and another
strict fresh reload. Converted continuation was not part of this block; these
saves later joined the [sample corpus](../../data/sample_corpus.json) (M2).

## Observed story and party changes

The night gathering on map 118 needed Marle's second conversation after her
dance before Ayla offered the red-rock challenge. Bounded ordinary A-button
pulses stopped when the sampled race activity flag cleared. The actual result
dialogue states that the player won.

Full-width paired observations on daytime map 117 then show story **72**.
Inventory ID **D7** (Gate Key) became **DC** (Dreamstone), with quantity one
held at that position. Every other inventory byte held. Character records,
gold, roster, joined state, names, techs and save count also held. Subsequent
waking dialogue reported the theft and moved the party to Chief's Hut 113 at
story **75**.

The attempted hut exits stopped at the doorway. Paired collision and object
observations distinguish the passable exit tiles from a solid object whose
position matches the original story script. Two slow Ayla interaction attempts
also failed. A later source-matched interaction-latch observation guided two
closely spaced ordinary A presses; Ayla then woke and spoke. These negative
attempts remain in the evidence. No memory writes or emulator states were used.

The subsequent special dialog was an actual party selector, correcting the
earlier naming-screen hypothesis. Its default active party was Crono, Ayla and
Marle. B closed the selector without a replacement. After the remaining dialogue,
ordinary movement reached world **1F3, (60,63,1)**. Full paired observations show
story **78**, roster **000501028103808080** and joined byte **FC** (previously F8).
Relative to Save37, the only event changes are **000:6F→78**, **160:00→03** and
**1DF:80→84**. These observations grant no converter write ownership.

Character records, gold, names and techs remain byte-exact from Save37. The blank
Crono name and shortened Lucca name were already in that input. Their origins
were not established or repaired by this block.

## Ordinary save and fresh load

The original route reported world arrival before its first image had finished
fading from black. Saving waited for a recognized world image and the full paired
endpoint. Slot 1 then displayed **Save #38**, titled **Footsteps! Follow!**.
Across the live save operation, the counter changes 37→38 and the other ten
observed regions, including unsaved locals, hold exactly.

The frozen 8192-byte file has SHA-256
**961d9b7b45c7af6b67572251df52b14e49f63ab6b4329fe5da9226a7d72cc1e2**
and valid selected checksum **6585**. Twenty-six file bytes changed from Save37:
24 inside slot 1 and its two external checksum bytes at 1FF0/1FF1. Slots 2 and 3
are byte-exact; their existing empty-slot checksum state is unchanged. Clock
counters decode from 19536 to 19822 seconds. Auxiliary changes at **589:12→00**
and **5AD:15→17** remain unowned. All ten mapped saved regions match the
post-save live capture exactly.

A distinct process, qualified before its first boot input, loaded only these
frozen bytes. The unchanged six-input, 604-frame boot and eleven full-width
reads returned exit 0: all ten mapped saved regions are exact, with no cleanup
exception. Its owned image shows the prehistoric world. The Kino continuation
below now qualifies a separate post-load consumer.

## Kino consumer and Save39

After the fresh Save38 load, one ordinary world Shelter restores the active
party and changes stock 3→2. Paired source fields show Crono 292 HP/40 MP,
Ayla 335/38 and Marle 242/42. The first A only opened the party panel; a separate
confirmation consumed the item. No other saved family changed during the rest.

The native-enabled forest entrance leads to map 11A. Ordinary movement starts
Kino's scene. The original event has the 5A7B story setter; full paired
observations confirm 78→7B, with the other 511 event bytes and every non-location
saved family held against the rested state. Inventory still contains Dreamstone
and lacks the Gate Key. The scene does not recover the stolen belongings.

An initial closed textbox was an interim transition. The attempted walk did not
move the party, and another actual Ayla line appeared. That failed completion
interpretation is retained and corrected. After the remaining dialogue, Kino
and the other scene actors disappear/merge. Full saved regions hold; local
byte 1FE changes 00→03 and remains unowned. A separate ordinary walk then exits
north to world 1F3 (68,88,4), verifying actual field control.

One normal slot-1 Save39 has SHA-256
**7d7934b7b2ead7f9980fb1f26b5d36cfa5ccd1de5e85e465d0d02e765b32ffbc**
and valid selected checksum **27372**. Twenty-five file bytes change from
Save38: 23 in slot 1 and the selected external checksum at 1FF0/1FF1. The other
two slots remain byte-exact. This includes the earlier Shelter effects, story
7B, location, clock and an unowned auxiliary change at 5AE:0B→04. The full saved
regions match the live pair; only save count changes across the actual save.
A new process, qualified before boot, restores all ten mapped saved regions
exactly using the original six-input/604-frame load, without an exception.
The fresh Save39 forest consumer below is separately qualified.

## Forest consumer and Save40

The fresh Save39 process re-enters map 11A and wins one ordinary forest battle.
Actual selectors identify Gold Eaglet and later Red Eaglet. The final reward
screens report **126 EXP / 4 TP / one Feather**. All three active members survive.
Marle casts one Aura on herself: **130→242 HP**, **42→41 MP**. Enemy numeric HP
and slots remain unknown; ordinary commands use the actual named selector.
An earlier battle window retains a timing-protocol negative. Later command scopes
were declared separately; the victory, paired state and persistence checks are
recorded independently.

Full paired postbattle observations retain story **7B**, gold **7810**, roster,
joined state, names and tech flags. The only inventory change is **D3 ×1**
(the awarded Feather). Event **1EE:0F→0A** remains unowned. Character differences
are retained as raw evidence; unexplained working bytes gain no canonical meaning
or converter ownership. A separate ordinary walk exits north to world **1F3
(68,88)**, verifying postbattle field control.

One normal slot-1 Save40 has SHA-256
**a78786b8ee4c48bfd7af1de3aa697ec43df465e6d1c74a69f83f1e7fae582471**
and valid selected checksum **43080**. Seventy-three file bytes change from
Save39: 71 in slot 1 and only its external checksum at 1FF0/1FF1. The other two
slots and their checksum entries are byte-exact. All ten saved regions match the
post-save live pair. Active HP/MP are **Crono 237/40, Ayla 294/38, Marle 213/41**.
No pre-save world pair was taken, so this does not claim that only the save count
changed across the save operation.

A distinct process, qualified before its first boot input, loads only the frozen
Save40 bytes. The original six-input/604-frame boot and eleven full-width reads
pass the strict comparison for all ten saved regions, without exceptions. Its
owned image shows the prehistoric world. The separately bounded consumer below
now verifies later gameplay from that fresh load.

## Southern forest consumer and Save41

The fresh Save40 process clears a second forest battle. Actual named selectors
identify Kilwala and Winged Ape; enemy numeric HP and record slots remain unknown.
Eight ordinary physical attacks and one Marle Aura are committed. Aura restores
Ayla **138→335 HP** and debits Marle **41→40 MP**; Marle's own command menu returns
before any repeat would be eligible. All three party members survive. The reward
panels report **165 EXP / 4 TP / one Petal / one Fang**.

Paired observations at frame 8152 agree across all eleven full-width regions.
The active members gain 165 EXP / 4 TP; reserve Lucca, Robo and Frog gain 123 EXP each.
Petal D0 increases 4→5 and Fang D1 increases 0→1. Story **7B**, gold **7810**, roster,
joined state, names and tech bytes hold against the fresh Save40 baseline.
Event **1EE:0A→60** is the only changed event byte and remains unowned. Unexplained
character bytes and runtime locals gain no transport interpretation.

Two earlier southward walks stopped and remain negative. A new postbattle walk
uses the unchanged navigator and takes the southern exit to world **1F3** at
**(68,95,1)**. Its first image is black; a separate neutral wait renders the world,
and separate left/right taps verify ordinary directional control. Another full
paired capture confirms that the non-location saved regions held across that
world return. Unsaved local changes remain runtime-only evidence.

One normal slot-1 Save41 has SHA-256
**b5b89bb21e3fae630496fbbd78d45eb7816451017e7313af64d90c7899f6a5c8**
and valid selected checksum **33845**. Forty-three file bytes change from Save40:
41 inside slot 1 and only the selected checksum bytes at 1FF0/1FF1. The other two
slots and their checksum entries are unchanged. All ten saved regions match the
post-save live pair. Active HP/MP are **Crono 237/40, Ayla 229/38, Marle 213/40**.

The pre-save world pair also bounds the menu/save interval. In addition to
count 40→41, nine raw character bytes change at region offsets 03D/03F/040,
08D/08F/090 and 1CD/1CF/1D0. Their interpretation and cause remain unknown; this
record grants no ownership or effective-stat meaning to them. The other nine
captured regions hold.

A distinct process is qualified before its first boot input and loads only the
frozen Save41 bytes. The original six-input/604-frame boot and eleven full-width
reads pass the strict ten-region comparison with **no cleanup exception**. Its
owned image shows the Forest Maze world entrance. The separately qualified cave
consumer below now establishes gameplay after that fresh load; Gate Key recovery
and repair remain open.

## Fresh Save41 cave consumer

Ordinary play from the strict fresh Save41 process reaches cave map **11B**,
then takes the original navigated exit into **11C**. The entrance evidence retains
two negatives: an initial unmatched world-entry attempt emitted no A, and the
next guarded entrance attempt hit its finite cap after one matched A. A separate
neutral render and full paired capture establish 11B (6,7,5). Only ten location
bytes differ from Save41; all nine other saved regions hold exactly.

In 11C, six bounded neutral observations show no mound in the current camera.
A later, separately declared observation shows a new mound. Full paired locals
agree with the source interaction coordinates (26,17); this compatibility alone
does not establish script invocation. The first A from a farther-north position
produces no transition and remains negative. A new original three-input approach
reaches (26.562,17.059). One new A interaction produces black, and a separate
neutral render shows a lower cave room with the party and a blue creature.

At frame **4001**, two original eleven-region captures agree byte-for-byte.
Their current primary tuple is **11D (20,35,1)**, consistent with the source fall
branch. Story **7B**, inventory, characters, roster, joined state, events, gold,
names, techs and count **41** remain exact against frozen Save41; only ten
location bytes differ. Runtime locals remain unowned. The file-only audit retains
its initial incorrect unchanged-journal assertion and separately verifies exactly
the two original capture records, with zero input or image during the pair.

The receiving map name and post-arrival control are unverified. No normal save
after the fall, Gate Key recovery, repair, material consumption or converted
prehistoric acceptance is claimed. All new scopes are closed, unused allowances
retired, and the final paired record independently reopened.

## Evidence and remaining work

[The machine-readable record](../../data/native_prehistory_ayla_snes_validation.json)
binds the original 18 proof references and the separately rehashed Kino, Shelter
and Save39/40/41 records. It includes runtime assets, retained failed attempts, full
paired observations, whole-file audits and fresh-load qualifications.
Raw payloads remain ignored under local-data.

Reptite Lair continuation, Gate Key recovery, repair, material consumption, the paired
DS checkpoint, both converted prehistoric continuations, audio and independent
release reproduction remain unverified. No profile, mask or planner changes.
