# Text

All paths under `PSP_GAME/USRDIR/CDImage/`. Encodings are **verified** by decoding (and, for the EBOOT, on screen);
record strides are verified by exact size division (`tools/recon_check.py`). No compression apart from `.enc`.

| Source | Encoding | Layout | Content |
|---|---|---|---|
| EBOOT `.rodata`/`.data` | cp932, NUL-terminated | pointer words and lui/addiu pairs (eboot.md) | UI, menus, battle log, shop, system prompts (~430 strings) |
| `text/TextData.bin` | UTF-16LE, NUL-terminated | u32 count (132), pad to 16; count x 16 bytes (u32 absolute offset, 12 zero) ; strings end at EOF | system and dialog messages |
| `data/event/**/*.evt` (46) | cp932 | opcode 0x4B records (events.md) | 825 dialogue lines |
| `data/item/itemall.dat` | cp932 | "0.01" + 446 records of 190: name at +4, description at +0x3E | items |
| `data/skill/skillall.dat` | cp932 | "0.01" + 83 records of 84: name at +2, description at +0x22 (after 2 bytes `02 xx`) | skills |
| `data/questlist/ql.dat` | cp932 | "0.01" + 27 records of 250: title +0x08, description +0x28, place +0xA8, goal +0xC8 | quests |
| `data/help.dat` | cp932 | 18 records of 324: title +4, body +0x24 | help pages |
| `data/quest/quest_N.enc` entry 1 | cp932 | 4-byte header ("0.01") + 6-10 records of 61, name at +4 | enemy names (31 distinct, repeated across quests) |
| `text/debug.bin` | UTF-16LE | same table as TextData.bin (1352) | leftover debug menu: not translated, but a lead for the phase-2 debug tool |

No text: `bgm.dat`, `alc/athanorall.dat` (recipes), `event/eventFileListTbl.dat` (paths), `em/*.enc` (sprites),
the other quest entries.

## Extraction (verified: `tools/extract.py --check`)
`tools/gametext.py` reads and writes every string in one walk; `script/*.json` holds them (2171 entries; event
lines are grouped per page, `0x52`, at most 3 lines). The test writes every string back byte-identically, writes
a marker into each and reads it back, and finds no kana left outside the extracted fields (character tables and
code excluded by range).

Field bytes (verified by the data: bytes after them are numbers): item name 16 at +4 (unterminated when full),
item description 128 at +0x3E; skill name 16 at +2, description 50 at +0x22; quest title 32, description 128,
place 32, goal 32; help title 32 (bodies are empty: the help pages are the terminal events `T01`-`T18`, guess);
enemy name 16 at +4. Bytes after a NUL are authoring residue and are kept. English longer than its field or slot is
stored elsewhere (`drawing.md`), so field bytes don't limit it; pixels do (`tools/fit.py`).

Dungeon messages are glued from pieces at run time (`Ryoma` + ` is hit with ` + `Poison` + `!`), so the pieces carry the
spaces. The particle は at `0x15A564` serves three sentences; `EBOOT_SPLIT` gives each its own English (`_uses`,
`_cured`) through `Eboot.point`. `tests/test_batches.py` joins the common ones. `batches.py fix` strips nothing, but an
editor may: check pieces that end in a space after editing a TSV.

Item descriptions start with the name's kana reading on their own line (e.g. `こんごうせき\n合成素材として…`). It is
drawn like the rest (verified: `docs/boxes/shop_items.png`), so English can use all three lines.

## Control codes
- `\n` line break (verified: on-screen layouts).
- printf formats `%s %d %4d %3d` in EBOOT and TextData: keep their count and order.
- `@Nr` (`@0r`, `@5r`, ...) inline, e.g. `@5r%s@%%drを手に入れた！`: colour change (verified on screen; `@%%dr` gets its
  number from a second printf).
- `[ < (` and `] > )` were colour codes in dialogue; the English build disables that (`drawing.md`).
- Full-width spaces (U+3000) pad and centre many strings.

## Name entry
The PSP system keyboard (firmware OSK) enters the hero's name, 6 characters, with an English mode (verified on
screen). English names need the limit checked in phase 5.
