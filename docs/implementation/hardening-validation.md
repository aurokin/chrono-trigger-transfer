# Hardening round (M19–M23)

October 24, 2026. [Machine-readable record](../../data/hardening_validation.json).
Briefs and evidence stay under ignored `local-data/runtime-probe/hardening-20261024/`.
After M18 the user asked for more verification, polish, bug fixing and cleanup. Six
agents worked in parallel: a bug hunt, a cleanup branch, a fresh-user dogfood, ROM traces
of the open bytes and two play testers; a seventh applied the dogfood polish on a branch,
and an eighth played DS-only gear through the Blackbird confiscation.

**Converter fixes** (each with a regression test that fails on the old code):

- **Bag order** (`8ba92dc`, dogfood): the campaign DS → SNES writer sorted the bag by
  item ID, so a round trip reshuffled it. It now keeps the DS order.
- **DS Blackbird latch** (`be2d178`, ROM trace): `0x2137` bit 7 is set in the cell
  (script `10D`), cleared after the exterior battle (`113`) and read by the Arena (`29B`).
  It is now cleared outside counters `CF`–`D1`, so a template saved in the cell does not
  pass it on.
- **First-cycle cycle marker** (`0f17c86`, review): the sidecar omitted a first-cycle
  source's all-zero DS-only event region, so a return onto a New Game+ template dropped
  the source's minimap, area registry, Arena and DS-area progress. It is now captured; a
  New Game+ latch in the returning save still wins, since that cycle began on SNES.
- **Platform caps** (`c629a1d`, review): the SNES leaves a doubled Third Eye evade
  uncapped and the DS caps it at 99. Conversion now writes the target menu's derived
  values when the source's stored values match its own menu. Played: 104 → 99 → 104.

- **Blackbird stash after a SNES recovery** (`03c5e28`, play): DS-only gear worn at the
  confiscation and recovered on SNES came back only into the stash, which the game no
  longer reads, so nine pieces vanished. When event `0x0BA` shows the restore happened,
  each piece now also goes to the first free bag entry of its category. The played
  return, re-converted, boots on DS with all nine in the bag.

**User-facing:** campaign reports state the current scope; the operator guide and README
lead with the campaign default and name `*.default` literally; empty-slot refusals say
which platform, role and slot and what to do; reports record input and output paths with
SHA-256; the `.dsv` return has a tested recipe.

**Cleanup:** three test-only helpers and a duplicated helper removed; stale docs
corrected; the eight story-chain reload cases lost on October 17 moved to
`data/archive/`, so the release check is complete (1,040 pass, 0 fail, 0 unavailable).

**No rule needed:** `0x1D1` (route residue), the DS scene local "22" (decimal, the
facing copy a load makes), `0x060` at New Game+ start (played: no effect on the opening),
and #12's secondary location (matches native DS).

**Play:** DS-only bag and worn gear return exactly after DS → SNES → DS and work in
battle; recovery on DS after a round trip returns all 18 worn DS-only pieces; a fresh
first-cycle sidecar onto a New Game+ file restores the minimap and Arena as played; Gold
Earring and Third Eye hold their values both ways and through a level-up.

**Not verified:** equipping the returned stash pieces from the bag in play; the
uncapped Gold Earring bonus; Third Eye's dodge rate in battle; the New Game+ title and
later opening; other operating systems.
