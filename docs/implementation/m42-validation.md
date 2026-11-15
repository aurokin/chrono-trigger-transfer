# M42 core corrections and native validation

Status: fixes validated; two timeboxed research questions remain open below.
Machine evidence, hashes and prior findings:
[data/m42_validation.json](../../data/m42_validation.json). No release freezes changed.

The earlier fixes return re-equipped DS-only gear to the bag (or report capacity
loss), replace a different template's exclusive set on a bound return, support the
USA naming symbols `/ ( ) = - + % #`, group history losses and capture the DS
clear count exactly, including zero. History baselines came from five native
counter-03 saves. Native DS time caps at 99:59:00, below SNES 99:59:59.
Empty legacy sidecars supply no lineage evidence.

## Technique admission

Counts 0–8 and learned-mask bytes transfer independently. Unusual pairs get
“[character]'s technique data is unusual in this save; it is carried as it is”.
Counts beyond eight refuse. An unusual completed count also needs the confirmed
maxed-tech flag: SNES skips learning via this flag; both Enhasa sources carry
`90`. Warnings survive the campaign magic-access re-plan without preservation
errors. Regression tests exercise both writers and unsafe/unconfirmed stop flags.

SNES menu FFF86D and battle C1C9A9 read masks; learning C1F45F indexes by count,
C1F4DF ORs the next bit, C1F51D increments count and sets the maxed flag. C1F23E
skips maxed characters. DS ARM9 02044A34 expands eight mask bits; overlay 3
021263F0 builds battle entries over eight bits; 0212FC08 bounds learning below
eight; 0212FD18 ORs the bit and advances the count. This establishes bounded
consumers, not natural provenance for every unusual pair.

Enhasa slot 1's prior native SNES menu/save/reload retained Ayla 8/00. On DS her
menu opens, a Spekkio practice battle ends, and a normal save/fresh reload/return
retains 8/00. Slot 3 completes Gato, saves on the world map, fresh-reloads and
returns 8/00; Ayla is not joined in this opening New Game+ slot. Native DS Frog's
menu/save/fresh reload retain 2/FF at capped save count 99; changed slot bytes
prove that save. Converted SNES Frog opens its menu and saves 2/FF. Spekkio then
grants magic and advances the count to 3, retaining FF; the post-battle save,
fresh reload and DS return retain played 3/FF. Some full reload comparisons flag
character/event/location differences not fully classified here; only the technique
regions are qualified, with exact matches. Checks use
USA ROMs. Failed attempts and every runtime session remain preserved.

GameFAQs 18394 slot 1's native bag shows no spare weapons, helmets or armor.
All three slots have byte-identical bags, each with 173 malformed-entry errors.
All still refuse; wording explains missing item numbers or quantities outside 1–99.

## Location and order

Only the primary tuple selects the loaded map. SNES C00B86 refreshes secondary;
tertiary consumers C00CB4/C03B85 follow C03AC8/C03B58/C03BB5 transition writers.
Stale secondary/tertiary DS-only maps no longer block shared-map saves. Regressions
cover world and save-point saves. The refusal names Arena of the Ages, Lost
Sanctum and Dimensional Vortex and tells the player to leave and save elsewhere.

Census: all DS corpus slots plus available play-agent freezes; each result and
all three map IDs are in JSON. The native post-Sanctum Crown world save with
`1F1 / 28E / 28E` converts and boots on SNES with every compared region exact.
Inside Arena/Sanctum saves refuse; a separate native Vortex `298` control refuses.
A post-exit Vortex native sample was not supplied.

Public late New Game+ `gamefaqs22851_s1` reproduces 28 changed bag bytes on
DS → SNES → original DS, with identical items/counts. This remains a cosmetic
known difference: safe restoration needs a full category-order capture and merge,
beyond current per-item quantity captures. Timeboxed open questions: `2137&02`
writer/meaning and separate Sanctum/Vortex loss labels; no speculative capture or
label was added. T0: exit 0, both data modes 100% coverage. Release: 1,040/1,040.
