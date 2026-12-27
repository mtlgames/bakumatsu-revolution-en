# Bakumatsu Revolution (PSP, NPJH-00053, バクマツ☆維新伝) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `<folder printed by python tools/skill.py>/SKILL.md`). Read it before ROM, text or QA work. `python tools/skill.py <script.py> args` runs a skill script from any shell.

## Commands (run from repo root)
- Build:    `python -X utf8 build.py`        -> build/bakumatsu_en.iso (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint, in parallel; the pre-commit hook runs this)
- Text:     `python -X utf8 tools/batches.py fix FILE.tsv` (`id<TAB>English` rows into `script/`), then `batches.py lint`
- Pictures: edit `tools/gfx_labels.py`, `python -X utf8 tools/gfx_draw.py NAME`, `tools/gfx.py check` (`docs/re/graphics.md`)
- Review:   `python -X utf8 tools/review.py batches OUTDIR since:DIR` or `story OUTDIR` (codex reads, you write verdicts)
- Fits:     `python -X utf8 tools/fit.py` (English vs `docs/boxes.tsv`; `--list ID` prints a string's box and pixels)
- Tour:     `python -X utf8 tools/debug/visit.py ISO OUT [name..]` (shot + draw log per scene, any build); `build.py --marker`
  / `--stress` for engine or box changes, `tools/debug/marker_check.py` for the whole proof (~2 min).
- Forced:   `python -X utf8 tools/debug/forced.py ISO OUT [job..]` (every string no scene reaches, stress cases), then
  `cover.py`, `centre.py`, `align.py` and `qasheets.py` on the folders, then the skill's `qa_gate.py` and `vqa.py` (`docs/re/debug.md`).
- QA gate:  `python -X utf8 tools/qa_check.py` (smoke, every string seen, popups centred, every sheet's verdict on this build)
- Smoke:    `python -X utf8 tools/skill.py emu.py build/bakumatsu_en.iso --out work/qa/smoke --frames 900 --smoke`
- Scenes:   `python -X utf8 tools/debug/scenes.py regen [name..]` (debug tool, ~10 min for all; env `ROM_UNDER_TEST`
  for a build). Reach any screen with it, never ask for saves. Strings: `tools/debug/viewer.py OUT --id items:0-9`.
- Release:  `python -X utf8 tools/release.py --version 1.0 [--force]` (every gate, patch, verify, zip in `release/`; never publish without the user)
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Fresh clone: `git config core.hooksPath tools/hooks`, then `python tools/skill.py fetch_emu.py ppsspp-headless` (also `ppsspp`, `xdelta3`).

## Paths
- Original ISO: `rom/Bakumatsu Revolution.iso` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`).
- Emulator: PPSSPPHeadless QA fork `qa-4` (https://github.com/mtlgames/ppsspp/releases/tag/qa-4), one shared install in `%LOCALAPPDATA%\translate-retro-game\ppsspp-headless\`; for playing, `tools/ppsspp/` v2.0.2 (https://github.com/hrydgard/ppsspp/releases/tag/v2.0.2; gitignored). No Lua on PSP: probes use the skill's `psp.py`.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Keep commands short: run independent tests, tours and builds in parallel (at most 4 emulators), and never drop a check to save time.
- Buttons: circle confirms. Never ship a decrypted EBOOT (sign it).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
