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
- `torture.py`: every character of the font in dialogue, compared pixel by pixel, and in two menus.
- `measure.py`: the room each string has, from the logs of a marker tour; `--shots` refreshes `docs/boxes/`.
- `suspects.py`: which marker string breaks a scene (bisects with builds). `stubs.py`: our added code, disassembled.

Not reachable: a second player's screens (another emulator never saw the host's room), DL quests (no DLC). No ending or credits graphics or strings were found in the data: the last
quest's event is `board/B27` (**guess** that nothing else follows).
