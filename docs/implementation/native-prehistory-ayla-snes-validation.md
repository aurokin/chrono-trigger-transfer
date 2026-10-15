# Native SNES festival and Ayla checkpoint

Recorded October 15, 2026. Ordinary play from the qualified prehistoric Save37
reached story **78**, acquired Dreamstone, lost the Gate Key and recruited Ayla.
One normal world **Save38** passes a strict fresh-process comparison for all ten
mapped saved regions. This is a native control; converted continuation is open.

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
exception. Its owned image shows the prehistoric world. No gameplay beyond that
fresh-load image is accepted here.

## Evidence and remaining work

[The machine-readable record](../../data/native_prehistory_ayla_snes_validation.json)
binds 18 rehashed proof references, the original runtime assets, retained failed
attempts, full paired observations, whole-file audit and fresh-load qualification.
Raw payloads remain ignored under local-data.

Reptite continuation, Gate Key recovery, repair, material consumption, the paired
DS checkpoint, both converted prehistoric continuations, audio and independent
release reproduction remain unverified. No profile, mask or planner changes.
