# Skill gotchas

One line each: the skill file it belongs in, then the fact.

- `references/platform-psp.md`: `pyeboot.decrypt` takes input and output paths (bytes raise TypeError).
- `references/platform-psp.md`: `.enc` files with no `ARC`/zlib header can be plain LZO1X: a first byte like 0x09 before a readable magic (`MIG.00.1P…`) is its literal-run code.
- `scripts/iso9660.py`: `x ISO OUTDIR` joins names from the image to OUTDIR unchecked, so a crafted ISO could write outside it (`..`). Upstream fix: reject names that are empty, `.`, `..` or contain `/ \ :` or NUL in `read_dir`. Not patched in our copy (doctor.py requires it to match the skill's); here only run `x` on the dump that matches `rom.sha1`.
