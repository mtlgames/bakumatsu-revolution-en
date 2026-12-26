# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build next (phase 4, extract, done 2026-12-27). Last build: unmodified copy.
- **Done:** repo wired (phase 0). Recon (phase 1, `docs/re/`): text sources, formats, `.enc` unpack (`tools/enc.py`),
  event scripts (`tools/evt.py`), EBOOT references (`tools/eboot_refs.py`), graphics survey.
  Debug tool (phase 2, `docs/re/debug.md`): `tools/debug/scenes.py regen` reaches 122 scenes from cold boot (menus,
  shops, dungeons, results, all 46 events) with states in `work/states/` and shots in `work/qa/shots/`;
  `tools/debug/viewer.py` shows any string in the dialogue box.
  Identity build (phase 3): `build.py --identity` repacks all 59 `.enc` archives (`lzo1x.compress` gives the game's
  own bytes) and the disc comes out byte-identical (`docs/re/archives.md`).
  Extract (phase 4): `tools/gametext.py` reads and writes every string; `tools/extract.py` keeps `script/*.json`
  (2171 entries: `[n]` breaks, event pages grouped, `size` = field bytes), tested by `tests/test_extract.py`.
- **Next:** phase 5, half-width/VWF hook, marker build, boxes measured (`docs/boxes.tsv`). `build.py` `collect()`
  still returns nothing: feed it `gametext.run(..)` with the marker/English text, signing the EBOOT when changed.
- **For phases 6-7:** fullwidth-only strings (`？？？`, `．．．`, `％`) hold no kana, so make `batches.py`'s
  `JAPANESE` count fullwidth forms. EBOOT strings are in place only: longer ones need relocation. Some EBOOT
  strings are sentence fragments joined with names at run time (`を合成しました`), so word order needs code or
  rewording. `@1r`/`@5r`/`@%%dr` colour codes must survive (add them to the adapter's `TOKEN`).
- **Debug tool limits:** RAM writes and breakpoints instead of a save editor (PSP saves are encrypted), so there
  is no `--sav-cases`; phase 8 stress cases are more hooks or routes. Not reachable: a second player's screens,
  DL quests, synthesis with materials in hand. The viewer uses the dialogue box only; real boxes come from scenes.
  After text changes the route timings and `tools/debug/flags.json` may need a look (`regen --record`, then check
  the shots).
- **For phase 5:** ASCII renders but each character takes a full-width cell; a half-width/VWF hook is needed. The
  opening dialogue box holds 3 lines; a long ASCII line runs past its right edge.
- **Not tested:** keyboard input in the windowed `tools/ppsspp/` (would need the owner's desktop); headless input works.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
