# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D9 are the owner's standing answers, given in the harness prompt on 2026-12-27.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-27 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-27 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-27 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-27 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms, engine work first |
| D5 | 2026-12-27 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the Japanese logo only if it has no official English version |
| D6 | 2026-12-27 | Specs and plans | need approval, pre-approved | Pre-approved, every checkpoint included |
| D7 | 2026-12-27 | Existing saves | given, none | None: build the debug tool as usual |
| D8 | 2026-12-27 | Review agent | claude, codex, opencode, antigravity | codex, through the skill's `review_agent.py` (`tools/review.py`; model: see below) |
| D9 | 2026-12-27 | Publishing | release, stop at the zip | Never run `gh release create` or change the repo's visibility; the run ends at a built and verified release zip. Replaced by D10 |
| D10 | 2026-12-27 | Publishing v1.0, and the repo's visibility | public with everything, keep private, public without the art | The owner asked to publish v1.0 and make the repo public, with the redrawn pictures in `gfx/` and the screenshots, like the sibling games. Later releases still need the owner's word |

## Choices made while translating (phase 6, 2026-12-27, pre-approved run; the owner can change any of them)

- **Review model:** plain `codex`, with the CLI's own default model. `codex:gpt-5.5` is refused on this account ("not
  supported when using Codex with a ChatGPT account").
- **Job names are gender-neutral** (Blade, Monk, Gunner, Ascetic, Ruler...): a hero of either sex can take any job.
- **Counters without an English word** (個, the を after a sum) are a single blank; 頁 in the page counter is erased.
- **Weapon and shield puns** get a new English pun when the literal name carries none ("Fiefdom Come", "Blind Date").
- **"White of the eye" pair:** `Hyakume's Eye White` / `Hyakume's White Eye` keep the 白目/白眼 mirror; "Sclera" loses it.
- **階 (floor, phase 7):** the word in full (D4). The floor card reads "Floor 1" (the number and label swapped in the
  program); the dungeon HUD has "Floor" under its two-digit number, inside the badge.
- **Pictures:** brush lettering for headings, plates and signs, plain sans for button hints; the shop street's signs are
  English too (General Store, New Arrivals, Dango, Pawn). The logo stays Japanese (D5).
- **Popups (phase 8):** the program centres texts by their real width, and the element question is short ("Type【Fire】
  Add it?") because its window is fixed. Texts that start at a fixed place get a wording that ends up centred.
- **Lone words:** no description or line ends on a single leftover word, except a sentence of its own ("Thanks."), a
  punchline ("Hii-chan♪") and an item's name after "Tells you how to make:".
