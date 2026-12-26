# Skill gotchas

One line each: the skill file it belongs in, then the fact.

- `references/platform-psp.md`: `pyeboot.decrypt` takes input and output paths (bytes raise TypeError).
- `references/platform-psp.md`: `.enc` files with no `ARC`/zlib header can be plain LZO1X: a first byte like 0x09 before a readable magic (`MIG.00.1P…`) is its literal-run code.
- `references/platform-psp.md`: a game's LZO1X streams with no M1 matches and matches up to 49151 back come from LZO 1.x `lzo1x_1`; python-lzo (2.x) doesn't reproduce them, a short pure-Python port does (`tools/lzo1x.py`).
- `references/platform-psp.md`: growing a relocatable EBOOT inside segment 0 works: move segment 1 (.bss) up by the same amount and give the new code relocations; no pointer needs a fix because each carries a relocation with its segment.
- `references/platform-psp.md`: relocation tables list several `lui`s (joined code paths) before one lower half. A tool that moves strings must rewrite all of them; "nearest lui above" misses the other paths and pairs some lone lower halves with the wrong upper half (`tools/eboot_refs.py`).
- `references/pipeline.md` §Insert: zero padding after a string isn't always free: numbers can start two bytes past the NUL. Stop a slot at the next referenced address.
- `references/pipeline.md` §Marker: marker text shorter than real English hides fixed copy buffers (here 64 bytes, then the window's own coordinates). Add a stress build that fills every box and a torture line longer than the longest original string, and check the windows' positions, not only the text.
- `references/pipeline.md` §Marker: games that place text after text by counting characters need that count corrected for a VWF; hook the string class's length() and leave its internal calls alone.
- `references/platform-psp.md`: escape codes for long strings must not reuse the lead byte of the game's own codes, parameters included (here 0x01 and a colour number).
- `references/platform-psp.md`: PPSSPPHeadless ignores `ppsspp.ini`; `--appendconfig` with `EnableWlan` and `EnableAdhocServer` opens ad hoc lobbies offline. A second instance never saw the first one's room.
- `scripts/iso9660.py`: `x ISO OUTDIR` joins names from the image to OUTDIR unchecked, so a crafted ISO could write outside it (`..`). Upstream fix: reject names that are empty, `.`, `..` or contain `/ \ :` or NUL in `read_dir`. Not patched in our copy (doctor.py requires it to match the skill's); here only run `x` on the dump that matches `rom.sha1`.
