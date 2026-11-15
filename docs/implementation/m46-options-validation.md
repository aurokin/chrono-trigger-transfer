# M46 options transfer (November 15, 2026)

The default and campaign SNES/DS planners now carry battle speed, battle-message
speed, Active/Wait, menu cursor memory, battle/tech cursor memory and window
background. The SNES and DS Boolean enums differ; copying the packed bytes is
incorrect. Preferences are independent of story ownership. Plans name the source
preferences and separately list destination-owned settings.

The USA DS serializer at `0202CDC8–0202CDD4` passes slot `D7E` and game-object
`+880` to `0202CFFC`; that function copies 12 bytes. `020708D0` points to the live
preferences. The earlier `D5C–D7D` block is **menu state**, not these preferences:
`0202D178` serializes it independently. DS option getters/setters are in overlay
12 at `02138248–02138760`. SNES `C292F4–C293A7` unpacks/packs `2990–2992`, saved
at slot `590–592`; its config row table is `C2C4F9`. See the format references and
[data record](../../data/m46_options_validation.json) for masks and frozen cases.

The provided owner SNES file (`bc320e60…`) actually stores `C4 A0 01`: speeds 5/5,
Active, menu memory off. The brief's speeds 1/1 and menu memory on describe a
different state. Native controller changes produced `B0 A0 01` (speed 1, message
5, Wait, menu memory on); normal save count 112, frozen and freshly loaded. No
save or RAM edits were used to create this native reference.

Runtime evidence is retained under `local-data/runtime-probe/audit-20261115/options/`.
Both original owner conversions, native controls, a changed native reference,
played saves, fresh reloads and return conversions are retained there. Exact
session/screenshot identities and results are in the data record. Boot identity
comparisons include known load-normalized character/location bytes and are not
blanket gameplay passes.

Button assignments remain destination-owned because the action sets differ;
no custom assignment translation is claimed. Gauge/status-bar presentation also
remains destination-owned pending a proved visual equivalence. SNES stereo/mono
and its extra battle-speed toggle have no demonstrated DS option counterpart.
DS screen/control mode, shortcuts, help, movies, language and menu state remain
from the selected destination. Restoration files do not override these current
platform preferences: the SNES trip could not express a user's later DS choices.
These exclusions are reported, not silently copied.

The release freezes intentionally change: the data record lists every case,
old/new hash and changed offset. Each old hash was reproduced with only the
options hook disabled; differences were restricted to the declared masks and the
selected checksum. Input evidence and other slots are immutable. These updated
expectations require lead review. CLI summary wording is owned by the lead:
`cli_player._kept_line` still says “its game settings” and needs to distinguish
shared source preferences from destination-only settings.
