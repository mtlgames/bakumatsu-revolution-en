# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/NotoSans.ttf` | https://github.com/google/fonts/tree/main/ofl/notosans (variable font, fetched 2026-12-27, SHA-1 e1487b2a…) | SIL OFL 1.1, `fonts/OFL.txt` | yes, as rendered glyphs | all in-game text (`tools/latinfont.py`) | rendered to 4-bit glyphs at weight 500, width 88 |
| `fonts/NotoSans.ttf` | same file | same | yes, as drawn pictures | button hints and the boot notice (`tools/gfx_labels.py`) | drawn at weight 650-700 with an outline |
| `fonts/KaushanScript-Regular.ttf` | https://github.com/google/fonts/tree/main/ofl/kaushanscript (fetched 2026-12-27, SHA-1 65498e14…) | SIL OFL 1.1, `fonts/KaushanScript-OFL.txt` | yes, as drawn pictures | brush lettering: headings, name plates, title menu, stamps, signs (`tools/gfx_labels.py`) | drawn with outlines and gradients |
