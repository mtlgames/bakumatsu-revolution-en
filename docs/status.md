# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate next (phase 5, engine and marker build, done 2026-12-27). Last build: Japanese text with the
  English engine in it, `build/bakumatsu_en.iso`.
- **Done:** repo wired (phase 0). Recon (phase 1, `docs/re/`): text sources, formats, graphics survey.
  Debug tool (phase 2, `docs/re/debug.md`): `tools/debug/scenes.py regen` reaches 134 scenes from cold boot, all 46
  events, shops, synthesis, dungeons, results and the co-op lobby among them.
  Identity build (phase 3) and extract (phase 4): `script/*.json`, 2169 entries.
  Engine (phase 5, `docs/re/drawing.md`): proportional font, text of any length in every field, labels and values
  placed by drawn width, brackets usable in dialogue. `docs/boxes.tsv` has 75 measured boxes; `tools/fit.py` checks all
  English against them. `build.py --marker` (string ids) and `--stress` (every box full) toured all scenes.
- **Next:** phase 6. Romanization research and `glossary.md` first, then batches: `tools/batches.py` adapter over
  `script/*.json` (`en` fields), with `tools/fit.py` as its width check. Graphics redraws run beside it
  (`docs/re/graphics.md` lists them).
- **For translators:**
  - `python -X utf8 tools/fit.py --list ID` prints a string's box, pixels, lines and text size. No box wraps text:
    break lines with `[n]`. Dialogue: 3 lines of 252 px, the last one 236.
  - A popup question under 150 px leaves Yes and No outside its window (fixed positions): keep it longer, or pad it.
  - Keep `%s`, `%d`, `@5r`, `@0r`, `@%%dr` in order. Everything else, `%`, `@` and brackets included, can be typed as is.
    Fullwidth-only strings (`？？？`, `％`) hold no kana, so `batches.py`'s `JAPANESE` must count fullwidth forms.
  - Dungeon messages are fragments joined with a name at run time (`X` + `を合成しました`), group `log` in the list. The
    English must read right with the name first, or it needs code.
  - Item descriptions open with a kana reading of the name; English can use that line.
  - Strings in no box (`UNDRAWN` in `tools/fit.py`) are never drawn: leave them empty.
- **Not seen on screen:** ailment names in the item window, co-op room names, the dungeon log's enemy names and most
  popup texts; their boxes were measured with other strings in the same place. Check them in phase 8.
- **Debug tool limits:** RAM writes and breakpoints instead of a save editor (PSP saves are encrypted), so there is no
  `--sav-cases`; phase 8 stress cases are more hooks or routes. Not reachable: a second player's screens, DL quests.
- **Not tested:** real PSP hardware; keyboard input in the windowed `tools/ppsspp/` (would need the owner's desktop).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
