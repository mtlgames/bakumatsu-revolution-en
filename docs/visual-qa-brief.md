# Visual-QA reviewer brief - Bakumatsu Revolution

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
Not an issue: in `stress_*` sheets the test writes the hero's name as six solid squares `■■■■■■` (the widest a name
can be), so squares where the player's name goes are expected; judge only whether they fit their field.

An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (the controller adds the game's own below):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.
- the hero's name あああ (typed by the test tool), the PSP's own on-screen keyboard with its kana, and the Japanese game
  logo on the title screens (no official English logo exists): the only Japanese that may show in the English build;
- the caption line above each tile is the test tool's, not the game's;
- "shadow" as the room's name in the co-op lobby: the emulator's own nickname for the console;
- prices of 0 ryo, items called Dummy or Test, a shop heading that says Gear over other items: the test tool puts every
  item's record into the shop's list;
- popup and message texts shown over a menu or a dungeon they don't belong to, "Herb×1" above an unrelated question, and
  one label repeated in every row of the co-op room list: the test tool puts them there. Judge the text, its window and
  its Yes and No, not whether the message fits the moment;
- a popup shorter than its Yes and No row leaves them partly outside the window: the original does the same;
- sheets whose name starts with swap_ or pics_: one label, heading, button hint or badge on each tile is put there by the
  test tool in place of another, so it does not match the rest of the screen (a recipe scroll with the Herb's icon and
  description, "Parcel Box" over storage, "Done" on a floor card). Judge whether it is English, whole and in its box;
- "1/715827883" on the `exchange` sheets: the test tool opens that window with nothing in it, the original shows it too;
- grey entries (not usable now), a grey skill name (too few SP), "---" and dashes for empty values;
- 【 】 around job and element names, and × ： → between values: the game's own signs;
- item descriptions in Japanese start with the name's reading in kana; the English leaves that line out on purpose;
- "Yes" and "No" start right after their arrow, like はい and いいえ; they are not centred in the highlight;
- "Hundred Eyes" is a gun (百銃), not the yokai Hyakume (百目); "Vault" is 金庫 and "Storage" is 倉庫, two places;
- lists whose entries have sheets of their own: the dojo lessons (dojo_01 to dojo_18), items and recipes (items_, gear_),
  skills, quests;
- "Tells you how to make:" with the item's name alone on the next line; a sentence of one word ("Thanks."), a nickname
  after a quotation ("Hii-chan♪") or "defeated!!" on a line of its own;
- a blank or missing line where the Japanese has only the particle に, を or 個: English needs no word there;
- in log_ sheets the item or enemy put into a message is each language's widest name, so the two sides show different
  ones ("Mark of the Overlord" beside 上強化玉・錫杖);
- lines cut off on purpose: every line break in the English is deliberate and measured, so report a break only when it
  splits a word, leaves one short word alone, or the text runs out of its window.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
