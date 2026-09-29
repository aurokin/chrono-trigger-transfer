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
