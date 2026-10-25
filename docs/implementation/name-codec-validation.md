# Blank names and dialogue safety

[Evidence guide](evidence-guide.md) · [Current project status](../overview/project-status.md)

Normal saves and exact reload comparisons did not catch two dialogue failures.
A native SNES save contained a visually blank Crono name, encoded as five `FF`
glyphs followed by `00`. The old forward conversion wrote an empty DS string;
the old reverse conversion wrote an empty SNES string. Both reloaded exactly,
but their dialogue expansion was unsafe.

On SNES, the pinned US renderer measures at most five name glyphs and enters
substring playback even when that count is zero. Its eight-bit decrement then
underflows. The converted gate dialogue showed stray glyphs and omitted text.
The corrected encoder uses the native `FF FF FF FF FF 00` spelling for canonical
empty names and rejects more than five encoded glyphs. Source decoding also
reads only those five positions, so an old unterminated six-glyph output cannot
expose its unused sixth glyph on DS. Ordinary spaces still
encode as `EF`; the audited dialogue font renders both `EF` and `FF` as blanks.
The corrected gate dialogue now displays the complete line cleanly. The
[SNES evidence record](../../data/snes_name_codec_validation.json) binds the
static routine hashes, failed output and corrected runtime.

On DS, the trial's Chancellor response stopped immediately before a Crono-name
token. The pinned script and English message contain a full response after that
token; a blank box is not the scripted outcome. The captured name was all zero.
This implicates empty-name expansion, although the exact DS engine instruction
path has not been traced.

DS name writes now encode canonical empty as five ASCII spaces plus zero
padding. Name decoding maps entirely ASCII-space names to canonical empty and
preserves spaces in nonblank names. Generic Shift_JIS text encoding is unchanged.
ASCII spaces already occur in a normally rendered converted Lucca name. The
all-space output now passes normal save and fresh reload, the farewell dialogue,
and the complete Chancellor response in courtroom message `94`. The
[DS evidence record](../../data/ds_name_codec_validation.json) includes the
script, font, implementation review and paired failure/corrected screenshots.
This covers those observed dialogue paths, not every renderer or native DS
naming-menu behavior.

Failed runs remain diagnostic evidence. Their matching checksums, reloads and
trial votes do not substitute for visible dialogue acceptance. The corrected
forward output has produced a new ordinary game-written save. Production reverse
conversion from that save is byte-identical across all 8,192 bytes to the
corrected SNES input already in use. Its completed continuation retains the
original load path and time, with explicit later byte-equivalence evidence; it
does not claim a second initial load from the later output path.


## French DS names and the complete field (M32)

USA and EU DS share the French keyboard and renderer: custom codes `8502..8530`
select the 47 accented Latin letters and ligatures recorded in
[the French codec evidence](../../data/ds_french_name_validation.json). These
codes are not Shift_JIS. The name-specific codec maps them at character boundaries,
so a normal Shift_JIS trail byte cannot become the start of an accent code. Generic
text fields keep their existing codec.

The native serializer owns 16 bytes per name. Both English and French entry use
six positions; French default “Chrono” needs 12 bytes. The previous ten-byte read
truncated it to “Chron”. Full-field writes clear obsolete trailing name bytes.
Forward SNES representability policy is unchanged.

SNES retains its five-glyph limit and supported alphabet. A DS name that does not
fit keeps the destination name, reports that loss in plain words, and captures the
original in the restoration file. Campaign conversion permits that explicitly
captured reverse-name fallback; all other player completeness checks remain.
Returning with an unchanged exported name restores the exact DS spelling, including
accents and six-letter names. Changing the name during SNES play keeps that change.
