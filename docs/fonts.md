# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/NotoSans.ttf` | https://github.com/google/fonts/tree/main/ofl/notosans (variable font, fetched 2026-12-27, SHA-1 e1487b2a…) | SIL OFL 1.1, `fonts/OFL.txt` | yes, as rendered glyphs | all in-game text (`tools/latinfont.py`) | rendered to 4-bit glyphs at weight 500, width 88 |
