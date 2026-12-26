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

## Packing (verified)

Entry data starts on 0x40 boundaries, padding is zero, and nothing follows the last entry. The game's packer is
LZO 1.x `lzo1x_1` (14-bit dictionary, no M1 matches): `lzo1x.compress` gives all 191 compressed entries byte for
byte. `lzo.compress` from python-lzo (2.x) does not. `enc.repack(blob, {index: bytes})` rebuilds an archive and
keeps each entry's flag. `python -X utf8 build.py --identity` proves the whole disc (also `tests/test_identity.py`).
Guess, to check in phase 5: the loader takes an entry that grew (buffer limits unknown).
