# Native SNES festival, Ayla and Kino checkpoints

Recorded October 15, 2026. Ordinary play from the qualified prehistoric Save37
reached story **78**, acquired Dreamstone, lost the Gate Key and recruited Ayla.
Normal world **Save38** passes a strict fresh-process comparison for all ten
mapped saved regions. A later native Kino consumer reaches **7B**, normal
**Save39** and another exact fresh reload. Converted continuation remains open.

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
No later image or gameplay from that fresh Save39 process is accepted yet.

## Evidence and remaining work

[The machine-readable record](../../data/native_prehistory_ayla_snes_validation.json)
binds the original 18 proof references and the separately rehashed Kino, Shelter
and Save39 records. It includes runtime assets, retained failed attempts, full
paired observations, whole-file audits and fresh-load qualifications.
Raw payloads remain ignored under local-data.

Reptite battles, Gate Key recovery, repair, material consumption, the paired
DS checkpoint, both converted prehistoric continuations, audio and independent
release reproduction remain unverified. No profile, mask or planner changes.
