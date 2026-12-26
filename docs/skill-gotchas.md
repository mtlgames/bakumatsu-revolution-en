# Skill gotchas

One line each: the skill file it belongs in, then the fact.

- `references/platform-psp.md`: `pyeboot.decrypt` takes input and output paths (bytes raise TypeError).
- `references/platform-psp.md`: `.enc` files with no `ARC`/zlib header can be plain LZO1X: a first byte like 0x09 before a readable magic (`MIG.00.1P…`) is its literal-run code.
- `references/platform-psp.md`: a game's LZO1X streams with no M1 matches and matches up to 49151 back come from LZO 1.x `lzo1x_1`; python-lzo (2.x) doesn't reproduce them, a short pure-Python port does (`tools/lzo1x.py`).
- `scripts/iso9660.py`: `x ISO OUTDIR` joins names from the image to OUTDIR unchecked, so a crafted ISO could write outside it (`..`). Upstream fix: reject names that are empty, `.`, `..` or contain `/ \ :` or NUL in `read_dir`. Not patched in our copy (doctor.py requires it to match the skill's); here only run `x` on the dump that matches `rom.sha1`.
