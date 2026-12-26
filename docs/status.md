# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool next (phase 1, recon, done 2026-12-27; notes in `docs/re/`). Last build: unmodified copy.
- **Done:** repo wired (phase 0). Recon: every text source, its encoding and record layout; `.enc` archives unpack
  (`tools/enc.py`); event scripts parse (`tools/evt.py`); EBOOT references (`tools/eboot_refs.py`); graphics survey.
- **Next:** phase 2, the debug tool (warp to any scene, menu or ending from a cold boot). Leads:
  - `text/debug.bin` is a debug menu's strings (中継点, エンカウント率, warp-like entries): find the code that uses
    it in the EBOOT; if it can be switched on, that is the tool.
  - A patched EBOOT re-signed with pyeboot boots (`docs/re/eboot.md`), so hooks are possible. No Lua on PSP: probes
    use the skill's `psp.py`.
  - From a cold boot: circle past the notices, Start on the title, はじめから opens hero creation (about frame 2000).
    Name entry is the firmware keyboard.
- **For phase 5:** ASCII renders but each character takes a full-width cell; a half-width/VWF hook is needed.
- **Not tested:** keyboard input in the windowed `tools/ppsspp/` (would need the owner's desktop); headless input works.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
