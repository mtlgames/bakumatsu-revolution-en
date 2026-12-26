# EBOOT

## Decrypt and sign (verified: corrupt-and-boot)
`PSP_GAME/SYSDIR/EBOOT.BIN` is `~PSP`, tag D91613F0. `pyeboot.decrypt(in_path, out_path)` (paths, not bytes) gives
a relocatable ELF. A string patched in it, re-signed with `pyeboot.sign(elf, out, "1")` and put back with
`iso9660.patch`, boots and shows on the hero-creation screen ("Name?" in place of 名前入力). `BOOT.BIN` is the plain
copy with its start zeroed; unused.

## Layout (verified: ELF headers)
| Segment | file offset | vaddr | size |
|---|---|---|---|
| 0 (.text, .rodata, .data) | 0x74 | 0 | 0x2228f0 |
| 1 (.cplinit.. + .bss) | 0x222968 | 0x2228f0 | 0x9bc file, 0xd217c0 memory |

`.rodata` is at file offset 0x14e814-0x173624, `.data` 0x173674-0x2228a3.

## String references (verified: relocations parsed by `tools/eboot_refs.py`)
PSP relocations (section type 0x700000A0): `R_MIPS_32` words (pointer tables) and `lui`/`addiu` (HI16/LO16) pairs.
Of 511 NUL-terminated, 4-byte-aligned Shift-JIS candidates, 429 are a relocation target: 298 by code pairs, 125 by
pointer words, 6 by both kinds. Most of the other 82 are not text (kanji-like junk in tables); a few real ones have no
direct reference (e.g. 0x150948, 0x15c004 area): phase 4 finds how they are reached.

## Font
Text goes through `libfont.prx` (sceLibFont), loaded from `USRDIR/CDModules/`; no `.pgf` name in the EBOOT, so the
game picks a system font (guess: `sceFontFindOptimumFont` with Japanese, i.e. jpn0.pgf). Every character takes a
full-width cell; the English build draws its own font (`drawing.md`).

## Free space
- In place: each string's slot plus its zero padding, up to the next referenced address (`gametext.slots`).
- Growth: segment 0 is extended and .bss moves up (verified: `drawing.md`, "Growing the EBOOT"). The heap is a fixed
  5 MB, so 128 KB more module costs nothing the game uses.
- Disc: `iso9660.patch` appends a file that outgrows its sectors at the end of the image; no size limit we know of.
