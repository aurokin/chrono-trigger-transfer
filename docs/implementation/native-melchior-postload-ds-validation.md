# Native DS Melchior post-load consumer

Recorded October 15, 2026. After the qualified [Save34 load](native-melchior-examination-ds-validation.md),
Melchior gives a different response, offers a shop choice, and returns to the
workshop when No is selected. A normal world Save35 survives a separately qualified fresh-process load.
The original strict comparison remains negative on eight recorded character bytes.

## Observed receiving behavior

The party re-entered workshop 028 by ordinary play. Melchior's reply offered to
repair the Masamune when the required material was found, then asked whether to
buy something. This differs from the original examination dialogue. The actual
No highlight was inspected before confirming it; the game returned to the
ordinary workshop without a purchase or repair.

Full-width paired observations retain story 6C, both broken parts once each,
and no repaired sword or Dreamstone. All 512 event bytes, inventory, character
state and resources remain unchanged. The twelve observed regions are exact
between the shop choice and the ordinary field endpoint. Route-related location
and local-byte changes against the original world load are recorded separately.
Locals remain unowned, and the executing VM instruction was not observed.

## Normal world save

The ordinary southern exit returned to world 1F0 at (87,65,1). One slot-1 save
displayed Save complete and raised the count from 34 to 35. The frozen 65536-byte
file has SHA-256 **145276d38b1fdcbdf8f2f63fd883cd24d839533812a81bf0703198ad1a98fee3**
and valid checksum **450561**.

Six file bytes changed against Save34: two checksum bytes, the save count, two
native timer bytes, and one recorded local byte. Both native timer values change
from 21446 to 21488; no timer-unit claim is made here. The header, other two slots
and every byte outside the selected slot remain exact. No other unassigned byte
changed. All seven canonical characters match the live pre-save observation.

The saved character buffer again contains the same eight literal values already
recorded for Save34. The strict saved-versus-live comparison remains negative.
Those bytes have unknown meanings; their recorded behavior grants no converter
write ownership or general exception.

## Fresh-process load

A new process with no parent state loaded the exact frozen Save35 using the
original 13-input, 1960-frame sequence. Its original strict comparison returned
exit 2 on the eight previously predicted character bytes. That failure is kept.
A separate paired observation matches all twelve source-specific region
predictions and all seven canonical characters, with every other byte exact.
No additional field-location cleanup exception was needed. The endpoint image
shows world 1F0; later gameplay after this second reload was not tested.

## Evidence and limits

[The machine-readable record](../../data/native_melchior_postload_ds_validation.json)
binds the completed dialogue and decline scopes, paired observations, independent
file-only reopens, and ordinary saved-file audit. A file-only reopen verifies
recorded evidence; it is separate from loading a game in a new process.

This is one native DS consumer. Converted receiving families, paired transport,
repair, material consumption, audio, later campaign progression and independent
release reproduction remain unverified.
