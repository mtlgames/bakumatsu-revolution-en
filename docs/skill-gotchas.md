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
- `references/translation.md` §Review: `review_agent.py codex:gpt-5.5` fails on a ChatGPT-account codex ("not supported"); plain `codex` uses the CLI's own default model and works.
- `references/translation.md` §Review: a second review round needs only the lines changed since the first: compare each line's digest with the `.txt.hashes` of ALL earlier rounds (one round's folder alone marks the rest of the script as changed).
- `references/graphics.md` §Edit and re-import: `gim.py encode` finds the nearest palette colour in pure Python (2.5 s a picture, 57 s a build); snapping the picture to the palette with numpy first took the build to 8 s.
- `references/graphics.md` §Edit and re-import: `gim.py encode` builds a whole new palette when one pixel fits badly; anti-aliased edges trigger that. Pass `repalette=False` when the redraw uses the original's colours.
- `references/graphics.md` §Survey: hook the game's sprite call and log source rectangles per scene; the EBOOT often holds the cut-outs as (u, v, w, h) tables, which can be rewritten so English gets wider cut-outs.
- `references/pipeline.md` §Checks: a box group added during translation (recipe scrolls) broke the passed marker check, which nothing re-runs; re-run the marker tour's `--logs` pass after adding a group.
- `references/pipeline.md` §Checks: a ROM-diff test that permits a site because its patched word points into the new space passes any misdirected write; derive the sites from the original references to what moved, and read every string back from the built files.
- `assets/batches.py`: control codes are compared as counts, so two colour codes swapped pass lint; compare the colour codes in order too. `needs_english` must not skip whole categories: each one goes in `keep_jp.txt` with its reason.
- `references/translation.md`: message pieces that end in a space lose it in a TSV edited by hand (an editor or tool trims line ends); re-add them with a script and test the joined sentences.
- `references/platform-psp.md` §Engine: when long strings are stored as short codes and expanded at draw time, the game's own line counter sees no line breaks in the code; give it the count (here `vwf.LINES`), or multi-line boxes come out one line high.
- `references/platform-psp.md` §Engine: after a font change that alters what the game's length() counts, search every caller that multiplies it by a cell width: one screen used its own cell and drew its question over the window border.
- `references/emulator-qa.md` §Hooks: list screens cache a second copy of each record's name; overwriting only the record leaves the old name on screen.
- `references/emulator-qa.md` §Hooks: two breakpoints can fire in the same microsecond, so a hook runner that skips "already handled" stops must compare time and address, not time alone.
- `references/emulator-qa.md` §Hooks: the draw log runs ahead of the picture; log first, wait a few frames, then take the shot.
- `references/emulator-qa.md` §Text coverage: a script that a running tour chain loads later must not be edited until the chain has started it; copy the tools or wait.
- `references/emulator-qa.md` §Visual QA: compare every text's left, centre and right edge with the original's draw log (tools/debug/align.py here); it found popups 8-14 px off centre that marker tours, fit checks and earlier reviews had passed.
- `references/emulator-qa.md` §Debug tool: showing a popup's text in another popup does not test its own window; three pieces joined in the real one ran over the border. Open each real popup (sell the needed items through the shop's stock in memory).
- `references/emulator-qa.md` §Debug tool: a scratch script named like a standard module (typing.py) breaks every script run from its folder.
- `references/emulator-qa.md` §Hooks: a wait of 1000 frames can outlast psp.py's 30 s socket limit on a busy machine and looks like a hang; run long waits in steps.
- `references/emulator-qa.md` §Debug tool (PSP): a box whose text depends on the cursor (the Create Hero job hint) was only shot by a forced job in another box, so every gate passed "This jobis"; tour each cursor position of a hint bar.
- `references/emulator-qa.md` §Agent playtest (PSP): savestates need their memory stick (`play.py --sav .../SAVEDATA/<id>`), and an event forced from new game ends on a black screen, in the original too.
