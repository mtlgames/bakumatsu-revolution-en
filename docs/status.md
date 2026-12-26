# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release next (phase 8 done 2026-12-27). Last build: `build/bakumatsu_en.iso`, all text and pictures in
  English; `tools/qa_check.py`, `tools/check.py` and `tools/translate_check.py` exit 0 on it.
- **Done:** repo wired (phase 0). Recon (phase 1, `docs/re/`). Debug tool (phase 2, `docs/re/debug.md`): 160 scenes from
  cold boot. Identity build and extract (phases 3-4). Engine (phase 5, `docs/re/drawing.md`): proportional font, text of
  any length, 79 measured boxes (`docs/boxes.tsv`).
  Translate (phase 6): 2171 entries in `script/*.json`, 0 lint problems; 24 pictures in `gfx/`, drawn by
  `tools/gfx_draw.py`. Codex reviewed every batch, and every story chapter on its final text: all 6 are `ok`
  (`work/qa/story`, last rounds `r6`-`r9`). `docs/polish.md` is fully ticked.
  Insert, fit, check (phase 7): `tools/check.py` covers lint, fits, pictures (`gfx.AREAS`), round trips and what the
  build may change (`tests/test_romdiff.py`: files, bytes in each, a logged write behind every EBOOT change, only the
  references of moved strings; a new code patch goes in its `code_sites` and passes the original word it replaces).
  The same file reads every string back from the build and scans it for Japanese; a string left Japanese needs a
  reason in `script/keep_jp.txt`, program bytes that only read as Japanese a line in `script/not_text.txt`.
  `tools/fit.py` also checks numbers at their widest (`NUMBERS`), joined dungeon messages (`MESSAGES`), profile rows.
  QA in the emulator (phase 8): 159 scenes toured, 109 forced jobs for what no scene shows (`tools/debug/forced.py`);
  2070 of 2081 strings seen on screen, 11 waived with reasons (`docs/text_unshown.tsv`); codex passed all 394 sheets
  beside their Japanese twins (`work/qa/manifest.tsv`, `verdicts`). Fixed on the way: menu popups, the hero's values and
  the shop questions sat up to 14 px left (`vwf.CENTRED`), the vault's questions and the element question ran over their
  windows, lone words on last lines.
- **How the last tour was made:** the full tour and forced run were on the build before the last two text edits
  (`eb_159194`, `item_192_desc`); the scenes that show those two were toured again on the final build.
  `qa_gate.py scope work/qa/manifest.tsv` lists nothing.
- **Next:** phase 9. `tools/release.py` from the skill's `assets/release.py`, README (base hashes, screenshots), the 4
  page images in `docs/screenshots/`, agent playtesters on the release candidate, `docs/bugs.md`. Never publish (D9).
- **After any edit** to `script/`, `tools/` or `gfx/`: `qa_gate.py scope` names the scenes to tour again; then
  `qasheets.py`, `qa_gate.py init`, `todo` and `vqa.py` for the sheets that changed (`docs/re/debug.md`). `git add` new
  tools before `init`: its snapshot holds tracked files only, so a tool committed later makes every sheet stale.
- **Rules for text edits:** `tools/fit.py --list ID` prints a string's box. No box wraps text: break lines with `[n]`.
  Keep `%s`, `%d`, `@5r`, `@0r`, `@%%dr` in order. Dungeon messages are pieces joined at run time (`docs/re/text.md`).
  Renaming an item: rename its recipe scroll (`item_296`-`item_440`) and its quest goal (`quest_*_goal`) too, and
  give a quest item a glossary row so the lint compares both. After an edit, run `tools/translate_check.py`:
  it re-opens the story verdict of the chapter that changed. A popup question under 150 px leaves Yes and No outside
  its window (fixed positions).
- **The game's own quirk, not a bug of ours:** the loot exchange shows "1/715827883" when opened (same in the original).
- **Debug tool limits:** RAM writes and breakpoints instead of a save editor (PSP saves are encrypted), so there is no
  `--sav-cases`; stress cases are forced jobs (`stress_*`). Not reachable: a second player's screens, DL quests.
- **Not tested:** real PSP hardware; the PSP's own save menu (PPSSPPHeadless has none); keyboard input in the windowed
  `tools/ppsspp/` (would need the owner's desktop).
- **Open bugs:** none.
- **Waiting on the user** (not urgent): the redrawn pictures in `gfx/` still hold the game's own art around the English.
  The repo is private today; if it is ever made public, decide first whether they may stay in it.
