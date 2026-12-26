# Event scripts

`data/event/{board,station,terminal}/*.evt`: a flat list of `u32 opcode, u32 length, args` records, no header, no
offsets or jumps seen, so lines can change length. **Verified**: all 46 files parse to their last byte
(`tools/evt.py ops <dir>`). `event/eventFileListTbl.dat` holds their paths.

| Opcode | Args | Meaning |
|---|---|---|
| 4B | cp932 string, NUL-padded to 4 | one line of dialogue (825 lines) - the only text |
| 52 | none | follows lines: wait for a button (guess) |
| 77, 7B-86, 8A | `npcN_M` | show/change a portrait, `data/npc/bustup/npcN_M.gim` (guess) |
| 78, 8D | `npcname_N` | speaker name plate, an image (`data/npc/face/npcname_N.gim`) |
| 51 | u32 | wait, in frames (guess) |

The other opcodes (00, 42, 93, 96, 97, A3, B8, B9, C2, D0, FF) carry no text.

Guess, to test with the marker build: how many characters and lines a box holds, and whether consecutive 4B records
each start a new line. Loader buffer size unknown: test a much longer file before relying on growth.
