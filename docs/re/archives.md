# `.enc` archives (verified)

Not encrypted. u32 entry count, then per entry `u32 stored_size | 0x80000000 if compressed, u32 size, u32 offset`
(offsets 0x40-aligned). Compressed entries are LZO1X. `tools/enc.py x work/iso work/unpacked` unpacks all 59
archives with every entry consuming exactly its stored bytes and giving exactly its listed size.

| Archive | Entries |
|---|---|
| `data/common/title.enc` | 4 GIMs: two logos, title background, title sheet (Japanese) |
| `data/quest/quest_1..27.enc` | version, enemies (text), two tables, dungeon GIM with its Japanese name (3 distinct) |
| `data/em/em_*.enc` (31) | enemy sprite GIMs |

The EBOOT also names `texture/event.enc` and `texture/residingTexture.enc`, which are not on the disc.

No compressor yet: rebuilding a changed archive needs an LZO1X packer (or literal-only streams, or entries stored
plain with the flag cleared; guess that the loader honours a cleared flag, since uncompressed entries already exist).
