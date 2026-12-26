# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator next (phase 7 done 2026-12-27). Last build: `build/bakumatsu_en.iso`, all text and
  pictures in English, smoke passes, marker check 0 problems.
- **Done:** repo wired (phase 0). Recon (phase 1, `docs/re/`). Debug tool (phase 2, `docs/re/debug.md`): 134 scenes from
  cold boot. Identity build and extract (phases 3-4). Engine (phase 5, `docs/re/drawing.md`): proportional font, text of
  any length, 75 measured boxes (`docs/boxes.tsv`).
  Translate (phase 6): 2171 entries in `script/*.json`, 0 lint problems; 24 pictures in `gfx/`, drawn by
  `tools/gfx_draw.py`. Codex reviewed every batch, then every changed line until no Critical or Important was left
  (`work/review/r1`-`r9`: `review.py batches OUT since:r1,..,r9` finds no line that differs). After the harness's review
  of phase 6, all 6 story chapters were reviewed again on the final text and are `ok`: each chapter's report, text and
  verdict match (`work/qa/story/chapters`, `verdicts`; older rounds in `r1`-`r5`). `docs/polish.md` is fully ticked.
  Insert, fit, check (phase 7): `tools/check.py` covers lint, fits, pictures (`gfx.AREAS`), round trips and what the
  build may change (`tests/test_romdiff.py`: files, bytes in each, a logged write behind every EBOOT change, only the
  references of moved strings; a new code patch goes in its `code_sites` and passes the original word it replaces).
  The same file reads every string back from the build and scans it for Japanese; a string left Japanese needs a
  reason in `script/keep_jp.txt`. `tools/fit.py` also checks numbers at their widest (`NUMBERS`), joined dungeon
  messages (`MESSAGES`) and profile rows. 階 now reads "Floor" on the floor card and the HUD (seen: floor card with 1
  and a forced 28). Both harness reviews of phase 7 are fixed. Since the second: `test_romdiff.py` checks the whole
  `.rel.text` the loader reads (original records, then exactly the ones our hooks and code need), and scans for
  half-width kana and lone kanji too. Program bytes that only read as Japanese are listed one by one in
  `script/not_text.txt`; a new hit (a new code patch, a moved string) fails until someone reads it. ﾒﾆｭｰ and ﾏｯﾌﾟ are
  soft keys drawn by an empty function (`script/keep_jp.txt`).
- **Next:** phase 8. A new full tour, contact sheets through `qa_gate.py`, visual-QA verdicts by codex
  (`review_agent.py`). `item_scroll` (recipe scrolls) is in no scene: put one in a bag or storage list and look.
- **Seen on screen in phase 6:** full tours `work/qa/en2` and `en3` (133 scenes each, no failure); 56 of `en2`'s shots
  looked at (menus, shops, synthesis, profile, co-op lobby, dungeons, results, events). That was not the phase 8 review.
  The edits after `en3` (about 50 lines and their scrolls) had only small tours: 4 scenes, then 13 in `work/qa/en4`.
  Not seen since: the reworded trap messages (`eb_15a3d4`-`eb_15a4fc`) and "Get Success Charm" (`quest_017_goal`).
- **For phase 8:**
  - Not seen on screen: ailment names in the item window, the dungeon log's enemy names, most popup texts, the
    profile stamps other than "Seal", the "Done" and "Time" badges, the grey "Done".
  - The exchange scene shows "1/715827883": the scene's hook opens it with 0 items; not a translation bug (guess: check
    it against the original).
  - A popup question under 150 px leaves Yes and No outside its window (fixed positions).
- **Rules for text edits:** `tools/fit.py --list ID` prints a string's box. No box wraps text: break lines with `[n]`.
  Keep `%s`, `%d`, `@5r`, `@0r`, `@%%dr` in order. Dungeon messages are pieces joined at run time (`docs/re/text.md`).
  Renaming an item: rename its recipe scroll (`item_296`-`item_440`) and its quest goal (`quest_*_goal`) too, and
  give a quest item a glossary row so the lint compares both. After an edit, run `tools/translate_check.py`:
  it re-opens the story verdict of the chapter that changed.
- **Debug tool limits:** RAM writes and breakpoints instead of a save editor (PSP saves are encrypted), so there is no
  `--sav-cases`; phase 8 stress cases are more hooks or routes. Not reachable: a second player's screens, DL quests.
- **Not tested:** real PSP hardware; keyboard input in the windowed `tools/ppsspp/` (would need the owner's desktop).
- **Open bugs:** none.
- **Waiting on the user** (not urgent): the redrawn pictures in `gfx/` still hold the game's own art around the English.
  The repo is private today; if it is ever made public, decide first whether they may stay in it.
