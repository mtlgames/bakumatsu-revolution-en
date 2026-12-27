# Bakumatsu Revolution English translation

Unofficial English fan translation of **Bakumatsu Revolution** (バクマツ☆維新伝, PSP, ACQUIRE, 2010, NPJH-00053): the
source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story (quest events, dojo lessons) | Translated |
| Menus, items, skills, system messages | Translated |
| Text in pictures (headings, name plates, buttons, stamps, signs) | Translated |
| Title logo and XMB icon | Left in Japanese (no official English logo) |
| Name entry | The PSP's own keyboard; a typed English name (full-width on that keyboard) is drawn with normal spacing |

Known issues: the loot exchange shows "1/715827883" when first opened, as the Japanese game does.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/` | The redrawn pictures. |
| `glossary.md` | Binding names, terms and style rules. |
| `build.py`, `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ISO

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/bakumatsu-revolution-en
cd bakumatsu-revolution-en
# copy your dump to: rom/Bakumatsu Revolution.iso
#   (147,161,088 bytes, SHA-1 in rom.sha1; the build refuses any other dump)
python -X utf8 build.py                                # -> build/bakumatsu_en.iso
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. Fonts: SIL OFL 1.1 (`docs/fonts.md`). The original Japanese text in `script/` is
ACQUIRE's and is included only so the translation can be checked against it. Bakumatsu Revolution is (c) ACQUIRE; this
project is not affiliated with them. Do not share patched ISOs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
