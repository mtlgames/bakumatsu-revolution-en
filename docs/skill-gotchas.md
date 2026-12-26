# Skill gotchas

One line each: the skill file it belongs in, then the fact.

- `scripts/iso9660.py`: `x ISO OUTDIR` joins names from the image to OUTDIR unchecked, so a crafted ISO could write outside it (`..`). Upstream fix: reject names that are empty, `.`, `..` or contain `/ \ :` or NUL in `read_dir`. Not patched in our copy (doctor.py requires it to match the skill's); here only run `x` on the dump that matches `rom.sha1`.
