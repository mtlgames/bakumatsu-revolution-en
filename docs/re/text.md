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

Field widths (guess until the drawing code or a marker build shows the limits): the gaps between the offsets above.
Item descriptions start with the name's kana reading on their own line (e.g. `こんごうせき\n合成素材として…`); check
on screen whether that line is shown or only used for sorting.

## Control codes
- `\n` line break (verified: on-screen layouts).
- printf formats `%s %d %4d %3d` in EBOOT and TextData: keep their count and order.
- `@Nr` (`@0r`, `@5r`, ...) inline, e.g. `@5r%s@%%drを手に入れた！`: colour change (guess).
- Full-width spaces (U+3000) pad and centre many strings.

## Name entry
The PSP system keyboard (firmware OSK) enters the hero's name, 6 characters, with an English mode (verified on
screen). English names need the limit checked in phase 5.
