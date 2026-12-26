# Debug tool

`tools/debug/`: `warp.py` (cold boot, routes, breakpoint hooks over PPSSPP's debugger API), `scenes.py` (the scene
list; `regen` proves every one), `viewer.py` (any string in the dialogue box), `strings.py` (the text sources),
`explore.py` (try routes from a savestate while adding a scene). `tools/mipsdis.py` disassembles the EBOOT.
The module loads at `0x08804000` (**verified**: breakpoints hit); addresses below are EBOOT virtual addresses unless
they say RAM. All **verified** by the scene list's proof shots unless marked.

| Address | What | Used for |
|---|---|---|
| `0x95460` | start event: a0 = family, a1 = number | all 46 events: family 0 `board/B%d`, 4 `terminal/T%02d`, 5 `station/S%04d` |
| `0x90478` | builds the event path (8 families; 1 call, 2 ev, 3 npc, 6 report, 7 gameover have no files on disc) | |
| `0x9432C` | event loader, v0 = file size before the buffer is allocated | viewer: make the buffer our size |
| `0x90408` | read-complete callback; word `0x20C0F0` then points at the script | viewer: write our records; event proof |
| `0x79964` | quest accept: a1 = s3 = N of `quest/quest_N.enc` (1-27) about to load | the three dungeons (N = 1, 8, 16) |
| `0x4DAE0` | dungeon frame: a0 = dungeon object | stairs, results |
| dungeon object `+0x1D0` | state: 3 go home, 7 loot exchange; 3 with `+0x1CC` = 1 each frame: quest complete | |
| dungeon object `+0x205` = 1, `+0x2C5` = 0 | stairs prompt | |
| heap, address depends on the build's text | hero's dungeon record: u32 5, HP, 0, SP (15 at level 1); `scenes.py` searches for it | game over: set HP 1, step into an enemy |
| heap, `itemall.dat`, `skillall.dat`, `ql.dat` records | a list keeps a second copy of the name: 187 bytes behind an item's, 82 behind a skill's; reopen the list to redraw | `forced.py`: lists |
| hero record in the heap | found by the name: four stat bytes at -0xDA (power, wits, speed, luck), HP u16 -0xD6, SP u16 -0xD4, money u32 -0x153C (the game caps money at 999999: `0x56180`) | `forced.py stress_*` |
| `0x46344` | draws the town screens' general popup, a0 = object: +0x4C active, +0x50 timer (-1 none), +0x54 kind, +0x58 text number, +0x5C dots; it calls `0x46068` (a3 = text, t1 = 2 with Yes and No) | `popups` |
| `0x30490` | system message window: a0 = text number, a1 = go-on mark, a2 = Yes and No, a3 = cursor | `notices_*` |
| `0x4DFD4`, `0x4C070`, `0x4C0DC` | message box of the dungeon: a0 = open; length of line 1 and 2 | `log` |
| `0xA446C`, `0xA4598` | menu text: a1 = C string, a1 = string object | `swap_*` |
| `0x19744C`, `0x209C94` | two words whose values differ per screen (**guess** what they hold) | scene proof flags |

Game facts the routes depend on:
- Town menus remember the cursor; a greyed entry still holds it.
- Skills come from equipment: as a priest (job change in the dorm), the shop's staff grants one.
- The new game autosaves at creation; a savestate loaded with an empty memory stick then shows a "no save data"
  dialog, so scenes always cold boot. Loading (つづきから) goes straight to the town.
- A level-1 hero dies within seconds in the later two dungeons.

- Any item in the bag opens the synthesis screens. The co-op lobby and room list open with ad hoc networking on
  (`Scene(net=True)`, `tools/debug/adhoc.ini`).

Touring a build (no states cross builds; each tour cold-boots its own checkpoints):
- `visit.py ISO OUT [NAME..]`: shot and draw log (`drawlog.py`: every string with its position) of each scene.
- `forced.py ISO OUT [JOB..]`: every string the scenes don't reach, put into the game's own boxes (jobs in its docstring):
  events page by page, all items, gear, skills and quests, popups, system notices, dungeon messages, unreachable labels,
  every heading, button hint, stamp and badge (`pics_*`), and `stress_*`, menus with the widest hero name and largest
  numbers. About 10 min for all, 4 at a time. The profile's friendship picks its stamp at `0x3673C`: from 3, 10, 20.
- `cover.py TOUR FORCED`: which strings those two runs showed; exit 1 for one neither shown nor in `docs/text_unshown.tsv`.
- `qasheets.py TOUR FORCED OUT`: contact sheets for the visual review, same names for the English and the original.
- `centre.py FORCED`: popup texts and notices are centred on the screen.
- `align.py TOUR TOUR_JP`: texts that share no edge and no centre with the original's. A list to read: moved columns are on it.
- `scenes.orbs`: the shop sells other items (an item record starts with its number, from 1), so upgrades and elements can
  be tried. Recipes are in `alc/athanorall.dat`: 145 records of 17 bytes from byte 4, three times material u16 and
  count u8, then fee, result, recipe number and percent, u16 each; items count from 1. Three Herbs make a Medicine.
- `torture.py`: every character of the font in dialogue, compared pixel by pixel, and in two menus.
- `measure.py`: the room each string has, from the logs of a marker tour; `--shots` refreshes `docs/boxes/`.
- `suspects.py`: which marker string breaks a scene (bisects with builds). `stubs.py`: our added code, disassembled.

Not reachable: a second player's screens (another emulator never saw the host's room), DL quests (no DLC). No ending or credits graphics or strings were found in the data: the last
quest's event is `board/B27` (**guess** that nothing else follows).
