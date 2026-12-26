# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon next (phase 0, setup, done 2026-12-27). Last build: unmodified copy of the dump.
- **Done:** repo wired (hook, `rom.sha1`, check, build skeleton), PPSSPPHeadless qa-4 boots the original and takes
  input (`emu.py --selfcheck`), guard canary blocked in session.
- **Next:** phase 1. First facts, from the ISO listing only:
  - Loose files under `PSP_GAME/USRDIR/CDImage/data/`: `event/*.evt` (46), `event/eventFileListTbl.dat`,
    `item/itemall.dat`, `skill/skillall.dat`, `help.dat`, `questlist/ql.dat`, `alc/athanorall.dat`, `quest/*.enc` (27), `em/*.enc` (31), `common/title.enc`,
    many `.gim` images. Also `CDImage/text/TextData.bin` and `text/debug.bin` (leftover debug text?), and
    `USRDIR/CDModules/libfont.prx` (text is probably drawn with the PSP's system font).
  - `SYSDIR/BOOT.BIN` starts with zeros (first 64 KB blank); `EBOOT.BIN` is `~PSP` encrypted: decrypt with pyeboot.
  - The boot shows a memory-card notice (white text in a blue window) and an orange notice page.
- **Not tested:** keyboard input in the windowed `tools/ppsspp/` (would need the owner's desktop); headless input works.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
