> Historical record: `source_inventory` profiles were retired on November 15, 2026; the campaign profiles supersede them.

# Marle Silver Earring observation — October 11, 2026

[Evidence guide](evidence-guide.md) · [Character behavior matrix](../../data/character_behavior_matrix.json)

Marle's second-wearer Silver Earring experiment completes both native controls,
both direct converted cycles and both actual game-written return orders,
including gear, healing, normal saves and fresh-process reloads. The DS receiving
Save32/fresh reload at2030 closes the last receiving checkpoint. The original
freeze-after audit failure remains negative; no freeze or save was replayed.
Growth under the accessory, Gold Earring, caps and other wearers were not played.

The native source is slot1 of `snes-native-start.srm`, SHA-256
`1be3030e52cc2da7c88500c0f921fa99c8b8d38e69cae1deee5ce9ec02f36c42`.
It matches the earlier native Denadoro campaign source and contains one naturally
acquired Silver Earring. Marle is level14 with base/current HP214 and Ribbon.
The frozen preflight predicts effective HP267, unchanged current HP, Hit11 and
Attack20 after replacing Ribbon with Silver Earring.

At frame974 the actual chooser selected Silver Earring. ONE ordinary A4 ended
at978 with these measured results:

| Field | Before | After |
|---|---:|---:|
| Current HP | 214 | 214 |
| Base maximum HP | 214 | 214 |
| Effective maximum HP | 214 | 267 |
| Accessory | Ribbon `96` | Silver Earring `A0` |
| Hit | 13 | 11 |
| Attack | 22 | 20 |

Only five bytes of the complete560-byte character block changed, all in
Marle's record. The other555 bytes and eight other mapped nonlocal regions
held exactly. The512-byte bag changed only at21,22,277,278: Silver's slot21
and quantity were cleared, and Ribbon was added at previously empty22 with
quantity1. Counts summed across the bag and all seven equipped accessories
are conserved; the other508 bag bytes held.

The original bag prediction expected Ribbon to replace Silver in slot21.
That guard failed and remains negative. No scheduled next input ran under that
failed scope. A distinct ONE NONE30 scope used the actual978 state and held
all eleven captured regions at1008. This independently observed settlement
does not relabel the earlier guard as passed. Raw observations, actual images,
negative closure and source hashes are bound in the matrix.

Earlier single confirmations on Mid Tonic and Tonic left no visible recipient
selector and consumed nothing. A distinct second confirmation on the same
Tonic row opened the selector at2168; ordinary navigation selected Marle at2202.
These later observations supersede the earlier item-eligibility hypothesis.
They do not establish an executed instruction path or physical-input cause.

The first Tonic confirmation at2206 changed HP214→264 while stock remained21.
The prediction that HP and stock would change together failed and remains
negative; its scheduled next input did not run. A separately qualified passive
60 frames reached2266 with HP264 and stock20. The second Tonic reached HP267
and, after its separately observed render, stock19 at2330. Across both uses,
only two character HP bytes and one bag quantity byte changed; base HP214,
MP and the eight other mapped nonlocal regions held.

Ordinary equipment confirmation restored Ribbon at2682: current/effective HP
clamped267→214, Hit11→13 and Attack20→22. Exactly seven character bytes and
four bag bytes changed; the other553 character and508 bag bytes held. The
separate passive observation at2712 held that result. Re-equipping Silver at2784
retained current HP214, restored effective HP267, Hit11 and Attack20, with the
original five-character/four-bag exchange. At2814 the complete character block
matched the first settled equip; inventory differed only by the two used Tonics.

The normal save menu wrote Save #30 at3094; its rendered panel was observed
at3274 before flushing the owned save. The frozen8192-byte file has SHA-256
`7ad8fbeedf4874432062b56d0907fc9f6cbe16ead852c29b343ee632ad564f43`.
All ten mapped regions matched RAM exactly, its selected checksum was valid,
and the other two slots were unchanged. A distinct fresh process loaded that
file through the title menu and reached the ordinary mountain field at604.
All ten mapped regions again matched exactly, including all560 character and
512 inventory bytes. Marle retained HP214/267, base214, MP38, Silver Earring,
Hit11 and Attack20; Tonic stock remained19. No location exception was used.

The fresh process's initial frame-zero screenshot produced no PNG. That failed
attempt remains recorded. A distinct, previously qualified neutral startup
render preceded the title/load inputs; no screenshot retry or input replay was
used. The menu-cycle and save/reload closures are bound separately in the matrix.

The runtime used the existing owned SNES harness, full paused raw doubles and
separate actual-image review before dependent inputs. The pinned Snes9x core
identity is recorded separately. There were no RAM writes, save states,
converter writes or new profile ownership in this observation. Growth under
the accessory, Gold Earring, near-cap bases and other wearers remain open. Raw game
payloads and runtime logs remain under ignored `local-data/`.

## Native DS cycle and save/reload

The native DS source is slot1 of `ds-native-start.sav`, SHA-256
`113674422326f741fde00cebd4af41c5f533a0dc624ab3199e8cb2054dfdd6d8`.
A distinct source qualification at2030 followed actual title/load interaction
and reached the 600 A.D. world map. All eleven mapped regions matched the source
except exactly the eight opaque character bytes cleared in the earlier native
load of this same source. The strict byte comparison remains negative; its
eight differences were individually matched, and all seven decoded characters
independently equal the source. The additional180-byte key buffer matches the
earlier native load exactly. No general character-byte mask was introduced.

The actual Marle chooser at2440 selected Silver Earring, displaying the predicted
maximum HP214→267, Accuracy13→11 and Attack10→9. One A8 equipped it at2448;
the separately observed NONE30 settled at2478. Current HP188, base maximum214
and MP27/38 stayed unchanged. Exactly five bytes in Marle's96-byte record changed
in the full672-byte block. The full1388-byte inventory changed only at804: the
Silver record `0C300100` became Ribbon `02300100`, preserving count1 and the
opaque fourth byte. The other ten captured regions held exactly. This matches
the declared derived-stat rule and conserves bag-plus-equipped accessories.

The original title macro stopped at an unknown black screen1170. A separate
menu phase also preserves a view-order deviation at1605; its remaining inputs
were unrun. Neither scope was relabeled passed. A new current-state source
qualification at2030 preceded this equipment trial. Their closures, raw equip
observations and personally reviewed images are bound in the matrix.

One ordinary Mid Potion confirmation at2812, followed by a separate NONE60
observation at2872, restored Marle188→267 and reduced stock13→12. Only the two
current-HP bytes and inventory quantity byte1062 changed; base HP214, MP27/38
and the other ten captured regions held. Ribbon removal at3276 and its separate
settlement at3306 clamped current/effective HP267→214, restored Hit13 and
Attack10, and changed seven character bytes plus the same accessory bag byte804.
Re-equipping Silver at3382, settled3412, retained current HP214 and restored
maximum267, Hit11 and Attack9. Its five-character/one-bag exchange matches the
first equip. Bag-plus-equipped accessory quantities remain conserved.

| Native DS endpoint | Current/effective HP | Hit | Attack | Mid Potion stock |
|---|---:|---:|---:|---:|
| Loaded source2030, Ribbon | 188/214 | 13 | 10 | 13 |
| Silver settled2478 | 188/267 | 11 | 9 | 13 |
| Mid Potion settled2872 | 267/267 | 11 | 9 | 12 |
| Ribbon settled3306 | 214/214 | 13 | 10 | 12 |
| Silver settled3412 | 214/267 | 11 | 9 | 12 |
| Save30/fresh reload2030 | 214/267 | 11 | 9 | 12 |

The native slot1 save was confirmed once at3716 and showed “Save complete” at3836.
The frozen65536-byte Save30 file has SHA-256
`1aaac81dd4dc20ac372acb9fa53528d18b0a602b8034e651d06a80b6040aa6db`.
Its selected checksum is valid and the other two slots are byte-exact to the
source. Ten mapped regions match RAM exactly; the character region differs
only at the same eight opaque offsets recorded on the original source load.
Normal saving preserves those original file bytes. The strict eleven-region
file/RAM comparison therefore remains negative, with all eight differences
individually retained; no general mask was introduced.

After the parent stopped, a fresh process loaded Save30 through ordinary title
and slot1 controls. The 600 A.D. world map at2030 shows Marle214/267, MP27/38.
All twelve captured RAM regions match the native menu endpoint3412 exactly,
including all672 character,1388 inventory and180 key bytes. All seven characters
independently decoded from RAM equal Save30; its input, working copy and frozen
file are byte-exact. No location exception or field input was used.

A menu-entry helper's before guard failed because its protocol had not been
prepared, but the next command erroneously sent A8. That sequencing failure
remains a separate negative at3552. The resulting raw double and actual image
were retained; a distinct fixed3552 read-only source/state qualification
preceded the later render and save phases. It was not relabeled passed.

This DS result covers the native cycle and save/reload only. Both direct
converted cycles and actual return loads are recorded below. Receiving-return
healing, Save/fresh reload and DS return gear remain unverified. This adds no
converter writes or capability ownership.

## Direct conversions and ordinary loads

Both native Save30 endpoints were converted with the existing `source_inventory`
profiles into the opposite native target checkpoint. Offline validation confirms
all seven canonical characters, with crosswalked equipment, source ordinary bag
counts and gold. All changed bytes are covered by explicit plan writes or the
selected-slot checksum; key items and unowned bytes remain target-owned.

The native SNES Save30 has invalid checksums in its empty other slots and was
rejected as a reverse target template. That refusal remains recorded. A separate
composed template keeps slot1 and its checksum byte-exact to native Save30;
slots2/3 and their checksums come from the earlier game-written all-slot template.
This composition is an offline fixture, not a newly game-written full file.
The conversion changes only the selected target slot and its checksum.

The direct SNES-to-DS file has SHA-256
`551385f884e511ea0bfd93bc955fff20d73e82c7ba6cb7d37e7da8832a34b0c3`.
A fresh process loaded it through the ordinary title/slot1 menu to the 600 A.D.
world map at2030. Marle retained HP214/267, base214, MP38/38, Silver Earring,
Hit11 and Attack20. All seven independently decoded live characters equal the
converted file. Ten mapped regions match exactly; the character region retains
only the same eight individually enumerated opaque differences as the native
DS source. Its180-byte key buffer matches the native target reload exactly.
No location exception was used. Input and working files remain byte-exact to
conversion output. The converter does not transport the source mountain location
or its story state under this profile.

An invalid CLI verb was rejected by argument parsing before any runtime input.
The empty output is preserved, and a distinct fresh frame-zero raw qualification
preceded the correct ordinary `press` command; no runtime input was replayed.

The direct DS-to-SNES file has SHA-256
`c8614c018577828cdad0d56e3437377e5a91b68377bbc544080a5ebf46a47bcf`.
A fresh process loaded it through the ordinary title/slot1 menu to the mountain
field at604. All ten mapped regions match the converted file exactly, including
all560 character and512 inventory bytes; all seven independently decoded
characters equal the output. Marle retained HP214/267, base214, MP27/38, Silver
Earring, Hit11 and Attack9, with7344G. No location exception was used. The
sidecar captures the eight normalized full-width names for the later actual
SNES game-written return. Its converted equipment/heal/save/reload cycle and
both actual return loads are recorded below. The matrix binds each scoped
qualification.

## Converted SNES-to-DS cycle and Save31 reload

The converted DS file started with Marle214/267, MP38/38 and Mid Potion stock26.
Ordinary menu navigation selected Marle at2386. One A8, followed by a separately
observed NONE60, restored HP267 and reduced stock to25 at2454. The complete672-byte
character block changed only at her two current-HP bytes; inventory changed only
at quantity1042, and the other ten captured regions held exactly. The converted
bag record is1040, distinct from the native DS control's1060. A preflight that
used the native record failed before input and remains negative.

Ribbon confirmation at2798, settled2828, clamped current/effective HP267→214,
restored Hit13 and Attack22, and exchanged exactly one accessory with the bag.
Silver confirmation at2904, settled2934, retained current HP214 and restored
maximum267, Hit11 and Attack20. All672 character bytes then matched the original
converted load. The only net1388-byte inventory difference was Mid Potion26→25;
the other eleven complete RAM regions and all three root pointers were unchanged.
The off-by-one input-count and stale-prefix preflight failures remain recorded;
neither sent its scheduled cancellation. A distinct read-only prefix qualification
preceded the later menu phase.

One normal selected-slot save confirmation at3238 showed “Save complete” at3358.
The frozen65536-byte Save31 has SHA-256
`d1a08a6dc149bf09ebc168ef335b26468c68b79543c3dd25bd8a07ee7f51a32d`.
Its selected checksum is valid, both other slots are unchanged, and the whole
file differs from the direct output at only six bytes: checksum, the one item
quantity, save count and recorded time. A fresh process loaded this game-written
file through ordinary title/slot1 controls to the600 A.D. world map at2030.
All twelve captured RAM regions match endpoint2934 exactly; all seven decoded
characters equal Save31. Ten mapped RAM/file regions match exactly, while the
character comparison retains only the same eight individually enumerated opaque
differences from the native DS source. Its strict eleven-region comparison remains
negative; no mask, location exception or converter ownership was added.

The metadata serializer's first comparison attempt left a partial JSON artifact;
it is preserved and qualified by a separate valid comparison. The final reload
closure binds802 current artifacts with no mismatch and separately identifies
four historical mutable references. It does not treat an earlier working-file or
journal hash as the current post-save state. Growth and other accessories remain
open. The reverse converted cycle and both actual return loads are recorded
below; the SNES receiving cycle is complete, while DS receiving gear/healing/
Save/fresh reload remain unverified.

## Converted DS-to-SNES cycle and Save31 reload

The converted SNES cycle reached 1796 after one Mid Tonic restored Marle 214→267,
Ribbon clamped current/effective HP to 214, and Silver restored maximum 267 with
current HP 214. Hit 11→13→11 and Attack 9→10→9 match the native DS origin. All 560
character bytes returned to the initial converted load; the only net bag change
was Mid Tonic 12→11 at quantity 273.

The one confirmation from 1158 wrote HP before the quantity changed. The paired
stock prediction failed at 1192 and remains negative; a distinct NONE60 observed
stock 11 at 1252. Preflight refusals and the original quantity refusal are retained.
No second healing confirmation or input replay was used.

Normal Save31 froze the 8192-byte file with SHA-256
`f48d6f855760ae560cf8f917dc7b709349d4e6b13eda0e6dab29826004d66a38`.
All ten source-backed RAM/file regions matched exactly, the selected checksum
was valid, and both other slots held. A fresh ordinary load at 604 matched all
eleven captured RAM regions to endpoint 2286, including locals, and all seven
decoded characters to Save31. No location exception was used.

## Actual game-written returns: loads and SNES receiving cycle

The frozen DS Save31 `d1a08a6d…` returned to the composed SNES target `21c5813f…`;
the frozen SNES Save31 `f48d6f85…` returned to native DS target `1aaac81d…`.
The static preflight binds both sources, targets, selected checksums and untouched
other slots. It independently matches all seven characters to the native origins
and preserves target story, location, availability and key items. The DS name
sidecar restores the original full-width names; no name repair was performed.

The returned SNES file loaded ordinarily at 604: all ten mapped regions match
the file, all seven decoded characters equal the native SNES origin, and Mid
Tonic stock 25 carries the converted DS use. The returned DS file loaded at 2030
to the 600 A.D. world: all twelve paused RAM pairs are stable, all seven decoded
characters equal the file and native DS origin, full 112-byte names equal that
origin, and Mid Potion stock 11 carries the converted SNES use. Its strict
eleven-region RAM/file comparison remains false with only the exact original
eight opaque triples; no general mask or normalization was introduced. The
bootstrap stdout-name alias is byte-exact to one completed input, not a replay.

The returned SNES gear consumer then confirmed Ribbon once from 906→910,
settled at 940, and Silver once from 1008→1012, settled at 1042. Current HP214
and MP38/38 stayed fixed; maximum267→214→267, Hit11→13→11 and Attack20→22→20
match the origin. All560 character and512 bag bytes returned exactly to load604;
the other nine nonlocal regions held. Ribbon changed five exact Marle bytes
and four bag bytes, exchanging slots12/22. The immutable donor prose says
seven character bytes, but current HP already equaled base214, so the observed
and predeclared guard uses five. That qualification and the offline curator's
pre-output dictionary-shape failure are retained; neither required input replay.

The receiving SNES restoration then confirmed once at 1718→1722: Marle HP214→267,
while Mid Tonic stock25 still held. A separate NONE90 to1812 observed stock24.
Only character offsets83/84 and bag quantity271 changed; every other character/
inventory byte and eight other nonlocal regions held. No second confirmation
or input replay was used.

Normal Save32 at2302 froze8192 bytes with SHA-256
`bae4a98152de092c0231a2e87807966cb199c9d37167fce4a1933412f21decb6`.
All ten RAM/file regions matched; all three checksums were valid and both other
slots/checksums held. The fresh process on55428 used five ordinary title/load
inputs to604. All eleven RAM regions matched saved endpoint2302, all seven
independently decoded characters matched Save32, and names/input/working bytes
were exact. Marle retained267/267, base214, MP38/38, Hit11, Attack20 and Silver;
Mid Tonic stock24 was saved and reloaded. Earlier closure prose saying Save or
fresh reload was unrun remains time-qualified; the later reload closes that scope.

The returned DS gear cycle restored Silver at2704, with currentHP214 and
MP27/38 fixed, effective maximum214→267, Hit13→11 and Attack10→9. Its full672
character and1388 inventory buffers returned to the pre-removal point. One
Mid Potion then settled at3078: HP214→267 and stock11→10, changing only character
offsets106/107 and inventory1042; the other ten regions and three roots held.

The game reported Save complete at3558. One standard normal flush/freeze wrote
65536 bytes with SHA-256
`b07e33bb1d9fa9457fa51fa7f331835217e64a841ca3987f0bf2ab1a2e1de973`.
The selected count is32 and its stored/computed checksum is450299. Eight whole-file
bytes changed: checksum, healed HP, item quantity, count and the low bytes of two
matching timers. Both other menu-Empty slots and all other unowned bytes held.
The Empty slots retain their original native headers and zero bodies; their
literal placeholder checksums are not valid played-save checksums.

The first freeze-after audit stopped because its builder had reintroduced the
writer-owned working file into immutable pre-save bindings. That negative and
all raw observations remain retained. Independent offline checks using the
original native-file validator match all eleven slot-backed regions, retaining
only the exact original eight opaque character triples, and match all seven
decoded RAM characters to the native Save32. Marle267/267, base214, MP27/38,
Hit11, Attack9, Silver and Mid Potion10 are saved. The full112-byte names held.
A separate identity audit checks2,890 reference occurrences, explicitly retaining
four historical references to the same now-written working file. Every other
identity holds. This does not turn the failed runtime audit into PASS; no save
operation or gameplay input was repeated.

## DS receiving fresh-process reload

A distinct V7 continuation re-read the paused3558 state and the already-written
native Save32, then stopped the owned parent normally. Its working file remained
byte-exact to the frozen65536-byte `b07e33bb…` file. A fresh process on port55429
used that file with a null runtime parent and independently bound preparation,
configuration and process identities. No additional freeze, save or healing
operation occurred. V6 remained unrun after its stale-predecessor finding.

Fourteen separate ordinary title/load inputs reached2030. Every input used its
own fresh predecessor, full raw paused pair, sole actual image and separate
personal inspection before the next input. All30 paused pairs qualified. At2030,
all12 RAM regions, three roots and bases exactly matched saved3558, including
keys180, locations and locals. All eleven slot-backed comparisons matched the
native Save32 except the original exact eight opaque character triples; strict
whole-buffer equality remains false. All seven independently decoded characters
and the full112-byte names matched. Marle retained267/267, base214, MP27/38,
Hit11, Attack9 and Silver `300C`; Mid Potion stock remained10. The final image
shows the ordinary600 A.D. world map.

The closure SHA-256 is
`48f044e0b7e32682d1c047f4316222966b6c35f6316318923ffdefc94b984beb`.
Independent root checks rehashed2,227 referenced files, repeated the original
native-file/loaded-state predicates, checked all30 paused pairs and all14 input
terminals, and separately inspected the final actual image. The original runtime
negative and offline curation failures remain retained with their qualifications.
This completes the bounded native, direct and actual-return equip/healing cycles;
it does not establish growth, battle effects or general story continuation.

The matrix binds immutable paths, full hashes and byte sizes for these closures
and the static preflight. Growth, Gold Earring, near-cap bases and other wearers
were not played here, and this block added no default progression or write
ownership. M9 later closed the character families on ROM parity and corpus checks
([character parity](character-parity-validation.md), October 17, 2026).
