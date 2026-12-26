# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check next (phase 6, translate, done 2026-12-27). Last build: `build/bakumatsu_en.iso`, all
  text and pictures in English, smoke passes.
- **Done:** repo wired (phase 0). Recon (phase 1, `docs/re/`). Debug tool (phase 2, `docs/re/debug.md`): 134 scenes from
  cold boot. Identity build and extract (phases 3-4). Engine (phase 5, `docs/re/drawing.md`): proportional font, text of
  any length, 75 measured boxes (`docs/boxes.tsv`).
  Translate (phase 6): 2171 entries in `script/*.json`, 0 lint problems; 24 pictures in `gfx/`, drawn by
  `tools/gfx_draw.py`. Codex reviewed every batch, then every changed line until no Critical or Important was left
  (`work/review/r1`-`r4`); all 6 chapters of the story pass are `ok`. `docs/polish.md` is fully ticked.
- **Next:** phase 7. The build already inserts text and pictures and `tools/check.py` is green (lint, fits, graphics,
  round trips). Missing: a `romdiff`-style test that only the intended files and EBOOT ranges change (compare with
  `build.collect`), then set the phase's check. Phase 8 follows: contact sheets of a new tour through `qa_gate.py`.
- **Seen on screen in phase 6:** full tours `work/qa/en2` and `en3` (133 scenes each, no failure); 56 of `en2`'s shots
  looked at (menus, shops, synthesis, profile, co-op lobby, dungeons, results, events). That was not the phase 8 review.
  The edits after `en3` (rounds 3-6, about 20 lines and their scrolls) had only a 4-scene tour, and the last 5 of
  them, all Minors the reviewer suggested, no second review.
- **For phase 8:**
  - Not seen on screen: ailment names in the item window, the dungeon log's enemy names, most popup texts, the
    profile stamps other than "Seal", the "Done" and "Time" badges, the grey "Done".
  - The exchange scene shows "1/715827883": the scene's hook opens it with 0 items; not a translation bug (guess: check
    it against the original).
  - A popup question under 150 px leaves Yes and No outside its window (fixed positions).
- **Rules for text edits:** `tools/fit.py --list ID` prints a string's box. No box wraps text: break lines with `[n]`.
  Keep `%s`, `%d`, `@5r`, `@0r`, `@%%dr` in order. Dungeon messages are pieces joined at run time (`docs/re/text.md`).
  Renaming an item: rename its recipe scroll (`item_296`-`item_440`) too. After an edit, run `tools/translate_check.py`:
  it re-opens the story verdict of the chapter that changed.
- **Debug tool limits:** RAM writes and breakpoints instead of a save editor (PSP saves are encrypted), so there is no
  `--sav-cases`; phase 8 stress cases are more hooks or routes. Not reachable: a second player's screens, DL quests.
- **Not tested:** real PSP hardware; keyboard input in the windowed `tools/ppsspp/` (would need the owner's desktop).
- **Open bugs:** none.
- **Waiting on the user** (not urgent): the redrawn pictures in `gfx/` still hold the game's own art around the English.
  The repo is private today; if it is ever made public, decide first whether they may stay in it.
