# Drawing text, and what the English build changes

EBOOT virtual addresses. All **verified** by the marker, stress and torture builds on screen unless marked. The code is
`tools/vwf.py` (hooks), `tools/latinfont.py` (glyphs), `tools/eboot.py` (growing and patching the EBOOT).

## The game's text path
| Address | What |
|---|---|
| `0x2A130` / `0x29ED8` | print(x, y, colour, flags, format, ...) / print(packed position, flags, format, ...) |
| `0x28568` | their formatter: printf plus `@Nr` colour codes (stored as byte 1, colour), into 512 bytes at `0x7483C0` |
| `0x93C4` | Shift-JIS to UTF-16, called by the three loops below |
| `0x2A554`, `0x2ABD4` | draw loops, one per print; `0x29BA8` the same loop for measuring |
| `0x1E64` | makes a glyph's texture from the system font, once per character |
| `0x2A3D4`, `0x2A4E8`, `0x2A464` | width(size, format, ...), cell width, line height |
| `0xA4394` | menus: a window object's draw method, text at scrolled window coordinates |
| `0xA2484`, `0xA29C8`, `0xA2B38` | string class: length() in characters, c_str(), assign |
| `0x331D8` | dialogue: 3 lines at x 134, y 198/214/230, typed out character by character |
| `0x4BEC8` | dungeon log: two messages at x 125, y 214/230, each joined from fragments |
| `0x46068`, `0x41F9C`, `0x454A8`, `0x45628` | popups: window = text width + 50, centred; Yes at x 170, No at x 275 |

Flags: bits 8-11 pick the size (scales at `0x197410`: 0.88, 0.80, 0.62, 1.0, 0.70), bit 12 gives ASCII a full cell.
**No box wraps text**: every line break is in the string.

## Changes
- **Proportional font.** Noto Sans, rendered per size, replaces the glyph of any ASCII character in a text with a letter
  in it; texts with only digits keep the game's wide digits, so the number columns still line up. `‘ ’ “ ” … ― ×`
  change too when a letter is beside them. A full-width Latin letter counts as the plain one: the PSP keyboard only
  types those, so a hero's name would read "M i n a" (the conversion swaps the code, `LENGTH_STUB` counts it).
- **The Create Hero job hint ignores `[n]`** and draws both lines as one: `td_101`-`td_103` keep a space before it.
- **Length in cells.** About 80 layouts put the next text at length() x cell width. length() now answers with the drawn
  width in cells of 12 px, except inside the string class (`LENGTH_INSIDE`), which indexes characters with it.
- **Texts longer than their field** (items, skills, quests...): byte `1F` and three letters (`A` + 5 bits each) stand
  for an entry in a table in the new space. Converting expands them, so they work in every box.
- **Line count of coded texts.** The skill window centres its description by the lines `0x2F62C` counts in the raw bytes,
  where a code hides the breaks: two-line texts hung over the window's frame. Its call (`0x431C8`) now spells codes out.
  The other callers count program and menu strings, which have no codes.
- **EBOOT strings longer than their slot** move to the new space and every reference follows (`Eboot.repoint`).
- **Menu text over 64 bytes.** `0xA4394` copied it into 64 bytes inside the window object, and the overflow moved the
  window off the screen; over 128 it drew nothing. It now keeps a pointer: 384 bytes, checked by `tools/fit.py`.
- **Brackets in dialogue.** `0x32FEC` turned `[ < (` into colours and `] > )` into colour off. No line uses them, so the
  comparisons are disabled and English can use brackets.
- **Moved columns** (`vwf.PLACES`): x positions in code changed by a few pixels where a whole English word needs them
  (quest goal/place/reward, "Difficulty", shop prices before "ryo", profile jobs, dojo button hints). `vwf.ATTACK` does
  the same for the gear window's attack value, whose x the game computes from the label's length.
- **Centred texts.** The menus' own popups (bag, synthesis, shop, storage, vault), the hero's creation and the money
  windows centre or right-align by `length()` x their 14 px cell (`0x98` / `0x160` of the screen, set at `0x35628`), while
  our `length()` rounds up in 12 px cells: texts came out up to 14 px left. Those 41 calls (`vwf.CENTRED`) go to a second
  `length()` that counts in 14 px, to the nearest. `tools/debug/align.py` compares every text's edges with the original.
- **The element question** (`0x3DD4C`) is three texts, "Type", the element, "Add it?"; `vwf.IMBUE` moves the third.
- **Headings and button hints** are pictures; their cut-out tables are ours (`docs/re/graphics.md` §Redrawing).
- A plain `%` or `@` is stored as `％`/`＠` (`gametext.stored`) and drawn as the ASCII one: both start codes.

## Growing the EBOOT
Segment 0 grows by `GROW` (0x20000) and segment 1 (.bss) moves up: every pointer carries a relocation, nothing is
gp-relative. `.rel.text` moves to the end of the file with our relocations added. A build with every box full uses 0x7300
of it. The zeros at `0x19EB30..0x207CC8` are a multiplayer packet buffer, not free space.

Traps:
- One `lui` can serve several strings, and several `lui`s (joined code paths) one lower half. `eboot_refs.refs` lists
  them all and `Eboot.with_neighbours` moves the strings together; all need one upper half, before and after loading.
- A slot's zero padding can hold data: two bytes after 君主 start numbers the hero's HP is computed from.
  `gametext.slots` stops at anything referenced.
- `あ` alone at file `0x150DDC` is read by code and stays Japanese.

## Boxes
`docs/boxes.tsv`: one row per group of strings, with its width in pixels, lines, text size and a marker-build shot.
`tools/fit.py` says which group each string is in (`--list ID` prints the budget) and fails on English that doesn't fit.
Widths come from the windows and neighbours in the draw logs (`tools/debug/measure.py`), confirmed by the stress build.
The last dialogue line has 236 px instead of 252 (a petal covers its end).

A string of digits and no letter keeps the game's glyphs, and the profile and room screens ask for full cells (14 px
at size 1), so `fit.py` counts them that way. It takes each `%d` from `fit.NUMBERS`, and measures the lines the game
joins at run time: dungeon messages (`fit.MESSAGES`) and profile label plus value.
