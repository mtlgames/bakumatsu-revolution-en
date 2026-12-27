# Bugs

What the agent playtesters of the release candidate reported (phase 9, 2026-12-27: every story event and dojo lesson,
and a cold boot through hero creation, the town menus and the first dungeon). Each is fixed or ruled.

- [x] B21_p02 - "Review, preview, self-study, conversion..." lost the pun on 改宗 - fixed: "Preview, review, rehearse, repent..."
- [x] td_101-103 - Create Hero joins the two lines: "This jobis" - fixed: a space before the line break
- [x] A typed Latin name is full-width ("M i n a"), the PSP keyboard offers no other - fixed: full-width Latin letters are drawn proportionally (`vwf.py`)
- [x] eb_1594d8 - "0×10,000 koku" - fixed: "0 (×10,000 koku)"
- [x] quest_000_title - "A Certain Quest's Start Point" is stiff - waived: parodies とある, as in "A Certain Magical Index"
- [x] " is attacked" has no full stop - waived: neither has the Japanese を攻撃した
- [x] item_166_desc - no full stops - waived: item descriptions are fragments without them
- [x] Boot notice: faint soft patches where the Japanese was painted out - waived: the background is left-right mirrored, so where the centred Japanese covered both sides there is nothing to copy (no other repeat in it: checked by shifting it over itself)
- [x] Black screen after the last page of an event started from a test state - waived: the original does the same; a forced event has no quest to go to
- [x] "1/715827883" in the loot exchange - waived: the original does the same

Human QA (the owner, 2026-12-27, first look at the title screen):

- [x] Title menu: "New Game" sits above the middle of the selection bar, the original is centred - fixed: both labels 5 px lower (`gfx_labels.title_menu`)
