# Reverse-engineering notes

One file per subsystem. Every finding says how far it is proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely. Promote it to verified before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise. `python -X utf8 tools/recon_check.py`
re-proves the structural claims against the dump.

| File | Covers | State |
|---|---|---|
| `eboot.md` | decrypting and signing EBOOT.BIN, string references | verified |
| `drawing.md` | how text is drawn and placed, the font and layout hooks, growing the EBOOT, boxes | verified by marker, stress and torture builds |
| `text.md` | encodings, control codes, every data file that holds text, record layouts | verified, control codes partly guessed |
| `archives.md` | `.enc` archives (LZO1X) | verified (unpack and byte-identical repack) |
| `events.md` | `.evt` event scripts | verified (parse), loader limits guessed |
| `graphics.md` | graphics-text survey: every image with Japanese on it | verified against the decoded images |
| `debug.md` | the debug tool: warp addresses, game facts the scene routes depend on | verified by `tools/debug/scenes.py regen` |
