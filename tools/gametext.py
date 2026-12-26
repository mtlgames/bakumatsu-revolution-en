"""Every translatable string of the game: one walk that both reads it and writes it back (docs/re/text.md).

run(files, elf, sub) visits each string, calls sub(entry) and writes what it returns where the string was.
sub = the Japanese gives back the original bytes; sub = the English is the insert step.
files: {ISO path without leading slash: bytes} of the dump; elf: the decrypted EBOOT.
Returns a Result: entries (one per id, in game order), out (rewritten files; the EBOOT as a plain ELF under
EBOOT, to be signed), spans ({path: [(start, end)]} of every text field, for the coverage test).
In script text a line break is [n]; @1r-style colour codes and printf conversions stay as they are.
"""
import bisect
import re
import struct

import enc
import eboot_refs
import evt
import vwf

CD = "PSP_GAME/USRDIR/CDImage/"
SFO = "PSP_GAME/PARAM.SFO"
EBOOT = "PSP_GAME/SYSDIR/EBOOT.BIN"

# npc/face/npcname_N.gim, the name plate an event shows (docs/re/graphics.md)
SPEAKERS = {1: "西郷隆盛", 2: "桂小五郎", 3: "沖田総司", 4: "坂本龍馬", 5: "近藤勇", 6: "土方歳三", 7: "ペリー",
            8: "永倉新八", 30: "瓦版屋", 31: "ツン", 32: "全員", 33: "小松帯刀", 34: "？？？"}

# path: (file header bytes, record size, {field: (start, end)}), script file, id prefix
TABLES = {
    "data/item/itemall.dat": ("items", "item", 4, 190, {"name": (4, 0x14), "desc": (0x3E, 190)}),
    "data/skill/skillall.dat": ("skills", "skill", 4, 84, {"name": (2, 0x12), "desc": (0x22, 0x54)}),
    "data/questlist/ql.dat": ("quests", "quest", 4, 250, {"title": (8, 0x28), "desc": (0x28, 0xA8),
                                                          "place": (0xA8, 0xC8), "goal": (0xC8, 0xE8)}),
    "data/help.dat": ("help", "help", 0, 324, {"title": (4, 0x24), "body": (0x24, 324)}),
}
ENEMY = (4, 61, (4, 0x14))  # header, record size, name field of quest_N.enc entry 1

# ---- EBOOT ----
EBOOT_TEXT = (0x14E814, 0x2228A3)  # file offsets: .rodata and .data
JAPANESE = re.compile("[぀-ヿ一-鿿！-～　]")
# strings no relocation points at (leftovers, or reached through a computed address)
EBOOT_UNREFERENCED = (0x14EC8C, 0x14EDDC, 0x150948, 0x1511A8, 0x151C94, 0x151CD8, 0x152024, 0x158924, 0x159358,
                      0x15937C, 0x159484, 0x15989C, 0x15BF28, 0x15BF48)
EBOOT_HALFWIDTH = (0x1525BC, 0x1525C4)  # the only real strings in half-width kana (menu, map)
# relocation targets that decode to a kanji but are table bytes
EBOOT_JUNK = (0x152724, 0x152728, 0x1722C4, 0x172EA4, 0x172F20, 0x172F2C, 0x172F4C, 0x173264, 0x173304, 0x173308,
              0x150DDC,  # the lone あ the game measures to size its glyph cell: must stay
              0x208B54, 0x215EA4, 0x21FCE0, 0x21FD04, 0x21FD0C, 0x21FD14, 0x21FD5C, 0x21FD60, 0x21FD64)
# character tables (line-break rules, kana and Shift-JIS/Unicode conversion, two copies in .data): Japanese
# characters that are data, not text
EBOOT_NOT_TEXT = ((0x15C004, 0x169400), (0x173B44, 0x194154))
# one particle used in several sentences: {file offset: {id suffix: the lower-half sites that get their own English}}
EBOOT_SPLIT = {0x15A564: {"uses": (0x8CD9C,), "cured": (0x8D578, 0x8D70C)}}  # は: X uses Y / X recovers from Y
EBOOT_BASE = 0x74  # file offset of vaddr 0
EBOOT_DEBUG =((0x158924, 0x158D80),)  # network state names: translated, but probably never drawn


def field(data, start, size, codec="cp932"):
    """A fixed field's string: up to the NUL, or the whole field when it is full."""
    return bytes(data[start:start + size]).split(b"\0")[0].decode(codec)


def put_field(data, start, size, raw):
    """raw and its NUL into a fixed field; bytes after the NUL keep their old values (authoring residue)."""
    if len(raw) > size:
        raise ValueError(f"{len(raw)} bytes in a {size}-byte field: {raw.decode('cp932', 'replace')!r}")
    raw = raw + b"\0" if len(raw) < size else raw
    data[start:start + len(raw)] = raw


def shown(s):
    return s.replace("\n", "[n]")


# a % that starts no conversion, an @ that starts no colour code: every string goes through printf and that parser
PLAIN_PERCENT = re.compile(r"(?<!%)%(?!%|-?\d*[ds])")
PLAIN_AT = re.compile(r"@(?!\dr|%%dr)")


def stored(s, codec="cp932"):
    s = PLAIN_AT.sub("＠", PLAIN_PERCENT.sub("％", s))
    return s.replace("[n]", "\n").encode(codec)


class Result:
    """long: the texts behind the expansion codes (vwf.py), by index; moved: {EBOOT vaddr: bytes} of the strings
    that outgrew their place; split: {code site: bytes} of the EBOOT_SPLIT strings. build.py gives all to
    vwf.install."""

    def __init__(self, sub):
        self.sub, self.entries, self.out, self.spans = sub, {}, {}, {}
        self.long, self.moved, self.split = [], {}, {}
        self.writes = []  # (offset, original, new, writer) of every string written in the EBOOT

    def fit(self, raw, size):
        """raw, or the expansion code for it when it is longer than its field."""
        if len(raw) <= size:
            return raw
        if raw not in self.long:
            self.long.append(raw)
        return vwf.long_code(self.long.index(raw))

    def text(self, file, id_, jp, box, **extra):
        """Record one occurrence of a string and return what goes there."""
        entry = self.entries.setdefault(id_, {"file": file, "id": id_, "box": box, **extra, "jp": shown(jp)})
        assert entry["jp"] == shown(jp), id_
        return self.sub(entry)

    def span(self, path, start, end):
        self.spans.setdefault(path, []).append((start, end))


def textdata(r, path, blob):
    """UTF-16LE: u32 count, pad to 16, count x (u32 offset, 12 zero), then the strings up to the end of file."""
    count = struct.unpack_from("<I", blob)[0]
    strings = []
    for i in range(count):
        off = end = struct.unpack_from("<I", blob, 16 + 16 * i)[0]
        while blob[end:end + 2] != b"\0\0":
            end += 2
        jp = blob[off:end].decode("utf-16le")
        strings.append(stored(r.text("textdata", f"td_{i:03}", jp, "textdata"), "utf-16le") + b"\0\0")
    start = 16 + 16 * count
    head = bytearray(blob[:start])
    pos = start
    for i, s in enumerate(strings):
        struct.pack_into("<I", head, 16 + 16 * i, pos)
        pos += len(s)
    r.span(path, start, len(blob))
    r.out[path] = bytes(head) + b"".join(strings)


def table(r, path, blob):
    name, prefix, head, stride, fields = TABLES[path[len(CD):]]
    data = bytearray(blob)
    for i in range((len(blob) - head) // stride):
        rec = head + i * stride
        for f, (a, b) in fields.items():
            jp = field(blob, rec + a, b - a)
            r.span(path, rec + a, rec + b)
            if not jp:
                continue
            en = r.text(name, f"{prefix}_{i:03}_{f}", jp, f"{prefix}_{f}", size=b - a)
            if en != shown(jp):
                put_field(data, rec + a, b - a, r.fit(stored(en), b - a))
    r.out[path] = bytes(data)


def enemies(r, files):
    """Enemy names, repeated across the quest archives: one entry per distinct name."""
    head, stride, (a, b) = ENEMY
    ids = {}
    for n in range(1, 28):
        path = f"{CD}data/quest/quest_{n}.enc"
        blob = files[path]
        data = bytearray(enc.unpack(blob)[1])
        old = bytes(data)
        for i in range((len(data) - head) // stride):
            rec = head + i * stride
            jp = field(data, rec + a, b - a)
            r.span(path + "#1", rec + a, rec + b)
            if not jp:
                continue
            id_ = ids.setdefault(jp, f"enemy_{len(ids):02}")
            en = r.text("enemies", id_, jp, "enemy_name", size=b - a)
            if en != shown(jp):
                put_field(data, rec + a, b - a, r.fit(stored(en), b - a))
        r.out[path] = blob if bytes(data) == old else enc.repack(blob, {1: bytes(data)})


def event(r, path, blob):
    """One entry per page: the 4B lines up to the next other record, joined by [n]."""
    name = path.rsplit("/", 1)[1][:-4]
    out, page, speaker, pages = bytearray(), [], None, 0

    def flush():
        nonlocal pages
        if not page:
            return
        en = r.text(f"event/{name}", f"{name}_p{pages:02}", "\n".join(page), "event", speaker=speaker)
        for line in stored(en).split(b"\n"):
            args = line + bytes(4 - len(line) % 4)
            out.extend(struct.pack("<II", 0x4B, len(args)) + args)
        pages += 1
        page.clear()

    for off, op, args in evt.records(blob):
        if op in evt.TEXT_OPS:
            page.append(args.split(b"\0")[0].decode("cp932"))
            r.span(path, off + 8, off + 8 + len(args))
            continue
        flush()
        if op in (0x78, 0x8D):
            plate = int(re.match(rb"npcname_(\d+)", args)[1])
            speaker = SPEAKERS[plate]
        out.extend(struct.pack("<II", op, len(args)) + args)
    flush()
    r.out[path] = bytes(out)


def sfo(r, path, blob):
    """PARAM.SFO's TITLE (UTF-8), the name the console's menu shows."""
    key_table, data_table, count = struct.unpack_from("<III", blob, 8)
    data = bytearray(blob)
    for i in range(count):
        key_off, _, used, size, data_off = struct.unpack_from("<HHIII", blob, 20 + 16 * i)
        if blob[key_table + key_off:].split(b"\0")[0] != b"TITLE":
            continue
        at = data_table + data_off
        r.span(path, at, at + size)
        jp = field(blob, at, size, "utf-8")
        en = r.text("sfo", "sfo_title", jp, "sfo", size=size)
        if en != shown(jp):
            raw = stored(en, "utf-8") + b"\0"
            assert len(raw) <= size, en
            data[at:at + size] = raw.ljust(size, b"\0")
            struct.pack_into("<I", data, 20 + 16 * i + 4, len(raw))
    r.out[path] = bytes(data)


def within(ranges, off):
    return any(a <= off < b for a, b in ranges)


def eboot_strings(elf):
    """[(file offset, bytes, relocation sites)] of every string in the EBOOT, in file order."""
    segs = eboot_refs.segments(elf)
    sites = {}
    for vaddr, found in eboot_refs.refs(elf).items():
        off = eboot_refs.to_off(segs, vaddr)
        if off is not None:
            sites[off] = len(found)
    out = []
    for off in sorted(set(sites) | set(EBOOT_UNREFERENCED)):
        if not within((EBOOT_TEXT,), off) or within(EBOOT_NOT_TEXT, off) or off in EBOOT_JUNK:
            continue
        raw = elf[off:elf.index(b"\0", off)]
        try:
            s = raw.decode("cp932")
        except UnicodeDecodeError:
            continue
        real = JAPANESE.search(s) or off in EBOOT_HALFWIDTH
        if real and all(c.isprintable() or c in "\n　" for c in s):
            out.append((off, raw, sites.get(off, 0)))
    return out


def slots(elf, strings):
    """{file offset: bytes a string may take, without its NUL}: its zero padding counts up to the next 4-byte
    boundary, but never into data something points at (the numbers after 君主 start two bytes past its NUL)."""
    segs = eboot_refs.segments(elf)
    targets = sorted(filter(None, (eboot_refs.to_off(segs, v) for v in eboot_refs.refs(elf))))
    out = {}
    for off, raw, _ in strings:
        nul = off + len(raw)
        end = min((nul + 4) // 4 * 4, targets[bisect.bisect_right(targets, off)])
        while any(elf[nul:end]):
            end -= 1
        out[off] = end - off - 1
    return out


def eboot(r, elf):
    """In place while the string fits its slot, else into r.moved: the old copy is blanked and vwf.install stores
    the new one. Unreferenced strings can't move."""
    data = bytearray(elf)
    strings = eboot_strings(elf)
    room = slots(elf, strings)
    for off, raw, refs in strings:
        jp = raw.decode("cp932")
        slot = room[off]
        box = "eboot_debug" if within(EBOOT_DEBUG, off) else "eboot"
        en = r.text("eboot", f"eb_{off:06x}", jp, box, size=slot, refs=refs, dup=shown(jp))
        r.span(EBOOT, off, off + len(raw))
        if en != shown(jp):
            new = stored(en)
            if len(new) > slot:
                if not refs:
                    raise ValueError(f"eb_{off:06x}: {len(new)} bytes in a {slot}-byte slot, no reference: {en!r}")
                r.moved[off - EBOOT_BASE] = new
                new = b""
            data[off:off + slot + 1] = new.ljust(slot + 1, b"\0")
            r.writes.append((off, elf[off:off + slot + 1], new.ljust(slot + 1, b"\0"), f"eb_{off:06x}"))
        for suffix, sites in EBOOT_SPLIT.get(off, {}).items():
            own = r.text("eboot", f"eb_{off:06x}_{suffix}", jp, box, size=slot, refs=len(sites))
            if own != en:
                r.split.update(dict.fromkeys(sites, stored(own)))
    r.out[EBOOT] = bytes(data)


def run(files, elf, sub=lambda entry: entry["jp"]):
    r = Result(sub)
    textdata(r, CD + "text/TextData.bin", files[CD + "text/TextData.bin"])
    for path in TABLES:
        table(r, CD + path, files[CD + path])
    enemies(r, files)
    for path in sorted(p for p in files if p.endswith(".evt")):
        event(r, path, files[path])
    eboot(r, elf)
    sfo(r, SFO, files[SFO])
    return r
