# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract next (phase 3, identity build, done 2026-12-27). Last build: unmodified copy.
- **Done:** repo wired (phase 0). Recon (phase 1, `docs/re/`): text sources, formats, `.enc` unpack (`tools/enc.py`),
  event scripts (`tools/evt.py`), EBOOT references (`tools/eboot_refs.py`), graphics survey.
  Debug tool (phase 2, `docs/re/debug.md`): `tools/debug/scenes.py regen` reaches 122 scenes from cold boot (menus,
  shops, dungeons, results, all 46 events) with states in `work/states/` and shots in `work/qa/shots/`;
  `tools/debug/viewer.py` shows any string in the dialogue box.
  Identity build (phase 3): `build.py --identity` repacks all 59 `.enc` archives (`lzo1x.compress` gives the game's
  own bytes) and the disc comes out byte-identical (`docs/re/archives.md`).
- **Next:** phase 4, extract every text source in `docs/re/text.md` and `events.md` to `script/` with a roundtrip
  test (`.evt`, data tables, `TextData.bin`, `.enc` enemy text, EBOOT strings) and a coverage check.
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
