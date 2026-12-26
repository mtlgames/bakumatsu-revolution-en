"""The build writes only what it means to (which files of the disc, which bytes of each, which words of the EBOOT),
and every string reads back from the built files as its translation, with no other Japanese left in them.

What may change and what has to be there is worked out from the dump and script/, never from the built files."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.append(str(ROOT))
import batches
import build
import eboot
import eboot_refs
import enc
import evt
import extract
import gametext
import gfx
import gim
import iso9660
import romdiff
import test_extract
import vwf

pytestmark = pytest.mark.skipif(not build.ISO.exists(), reason="no dump in rom/")

CD = gametext.CD
TEXTDATA = CD + "text/TextData.bin"
BASE = gametext.EBOOT_BASE
SECTOR = 2048
# every file the English build may rewrite
FILES = ({gametext.EBOOT, gametext.SFO, TEXTDATA}
         | {CD + path for path in gametext.TABLES}
         | {gfx.quest_path(n) for n in range(1, 28)}
         | {path for homes in gfx.pictures().values() for path, _, _ in homes})


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """(original files, original EBOOT, the walk's Result, build.collect's files, the image, the build's write log,
    the English)."""
    files, elf = extract.originals()
    english = build.english()
    writes = []
    out = build.collect(lambda e: english.get(e["id"], e["jp"]), writes)
    iso = tmp_path_factory.mktemp("romdiff") / "en.iso"
    iso9660.patch(str(build.ISO), str(iso), out)
    return files, elf, gametext.run(files, elf), out, iso, writes, english


def listing(path):
    with open(path, "rb") as f:
        return {name.lstrip("/"): (lba, size, pos) for name, lba, size, pos in iso9660.listing(f)}


def test_files(built):
    """Only the files with text or pictures change, and the image holds build.collect's bytes for them."""
    files, _, _, out, iso, *_ = built
    events = {p for p in files if p.endswith(".evt")}
    assert FILES <= set(out) <= FILES | events
    assert set(out) & events
    with open(iso, "rb") as f:
        for name, (lba, size, _) in listing(iso).items():
            if name in files:
                f.seek(lba * SECTOR)
                assert f.read(size) == out.get(name, files[name]), name


def test_disc(built):
    """Outside the changed files' places, their directory records and the volume size, the image is the dump."""
    *_, out, iso, _, _ = built
    old, new = listing(build.ISO), listing(iso)
    allowed = [range(16 * SECTOR + 80, 16 * SECTOR + 88)]
    for name in out:
        for lba, size, pos in (old[name], new[name]):
            allowed.append(range(lba * SECTOR, (lba + -(-size // SECTOR)) * SECTOR))
            allowed.append(range(pos + 2, pos + 18))
    before, after = build.ISO.read_bytes(), iso.read_bytes()
    allowed.append(range(len(before), len(after)))  # files that outgrew their sectors
    errors, _ = romdiff.check(before, after, allowed, [])
    assert not errors


def outside(old, new, allowed):
    """Offsets where two equally long blocks differ, outside the (start, end) ranges."""
    assert len(old) == len(new), (len(old), len(new))
    errors, _ = romdiff.check(bytes(old), bytes(new), [range(a, b) for a, b in allowed], [])
    return errors


def pixels(data):
    """Where a GIM keeps its first picture's pixels."""
    img = gim.parse(data)[0]
    return [(img.pix, img.pix_end)]


def test_data_files(built):
    """Inside each data file only text fields, text records and picture pixels change."""
    files, _, r, out, *_ = built
    homes = {(path, entry) for name, where in gfx.all_pictures(files).items() for path, entry, _ in where}
    for path, new in out.items():
        old = files[path]
        if path == gametext.EBOOT:
            continue
        if path.endswith(".evt"):
            rest = lambda blob: [(op, args) for _, op, args in evt.records(blob) if op not in evt.TEXT_OPS]
            assert rest(old) == rest(new), path
        elif path.endswith(".enc"):
            a, b = enc.unpack(old), enc.unpack(new)
            assert len(a) == len(b)
            for k, (x, y) in enumerate(zip(a, b)):
                if x == y:
                    continue
                if (path, k) in homes:
                    assert not outside(x, y, pixels(x)), (path, k)
                else:
                    assert f"{path}#{k}" in r.spans, (path, k)
                    assert not outside(x, y, r.spans[f"{path}#{k}"]), (path, k)
        elif path.endswith(".gim"):
            assert not outside(old, new, pixels(old)), path
        elif path == TEXTDATA:
            count = struct.unpack_from("<I", old)[0]
            start = 16 + 16 * count
            assert not outside(old[:start], new[:start], [(16 + 16 * i, 20 + 16 * i) for i in range(count)])
        elif path == gametext.SFO:
            lengths = [(20 + 16 * i + 4, 20 + 16 * i + 8) for i in range(struct.unpack_from("<I", old, 16)[0])]
            assert not outside(old, new, r.spans[path] + lengths), path
        else:
            assert not outside(old, new, r.spans[path]), path


# ---- what the program has to say ----
def expected(english, id_, jp, codec="cp932"):
    """The bytes the build has to hold for a string whose Japanese is jp."""
    en = english.get(id_, gametext.shown(jp))
    return jp.encode(codec) if en == gametext.shown(jp) else gametext.stored(en, codec)


def program(elf, english):
    """({vaddr: bytes} every original reference to a string has to read, {vaddr} of the strings that have to move,
    {lower-half site: bytes} of the references with a text of their own)."""
    strings = gametext.eboot_strings(elf)
    room = gametext.slots(elf, strings)
    want, moved, split = {}, set(), {}
    for off, raw, _ in strings:
        jp, id_ = raw.decode("cp932"), f"eb_{off:06x}"
        want[off - BASE] = expected(english, id_, jp)
        if len(want[off - BASE]) > room[off]:
            moved.add(off - BASE)
        for suffix, sites in gametext.EBOOT_SPLIT.get(off, {}).items():
            own = expected(english, f"{id_}_{suffix}", jp)
            if own != want[off - BASE]:
                split.update(dict.fromkeys(sites, own))
    # strings that share a lui with a moved one move too, with the text they have
    groups = {}
    for target, found in eboot_refs.refs(elf).items():
        for ref in found:
            for lui in ref[1] if ref[0] == "code" else ():
                groups.setdefault(lui, set()).add(target)
    while more := {t for g in groups.values() if g & moved for t in g} - moved:
        moved |= more
    segs = eboot_refs.segments(elf)
    for vaddr in moved - want.keys():
        want[vaddr] = string(elf, eboot_refs.to_off(segs, vaddr))
    return want, moved, split


def code_sites():
    """[(vaddr, bytes)] of every place in the program the build patches on purpose (vwf.py, gfx.py)."""
    words = [*vwf.CONVERT_CALLS, *vwf.NEW_GLYPH_CALLS, *vwf.PLACES, *vwf.BRACKETS, *vwf.MENU_TEXT, *vwf.LENGTH_INSIDE,
             *gfx.FLOOR_CARD, gfx.FLOOR_DRAW_CALL]
    return ([(site, 4) for site in words] + [(site, 8) for site in (*vwf.HOOKS, vwf.LENGTH)]
            + [(gfx.HEADING_TABLE, 16 * len(gfx.HEADINGS)),
               (gfx.HINT_TABLE + 16 * gfx.FIRST_HINT, 16 * len(gfx.HINT_ORDER))])


def eboot_allowed(elf, english):
    """(start, end) file offsets of the original EBOOT the build may change."""
    segs = eboot_refs.segments(elf)
    off = lambda vaddr: eboot_refs.to_off(segs, vaddr)
    strings = gametext.eboot_strings(elf)
    room = gametext.slots(elf, strings)
    _, moved, split = program(elf, english)
    allowed = [(at, at + room[at] + 1) for at, _, _ in strings]
    allowed += [(off(site), off(site) + size) for site, size in code_sites()]
    for target, found in eboot_refs.refs(elf).items():
        for ref in found:
            if ref[0] == "word":
                sites = [ref[1]] if target in moved else []
            else:
                sites = [*ref[1], ref[2]] if target in moved or ref[2] in split else []
            allowed += [(off(site), off(site) + 4) for site in sites]
    phoff = struct.unpack_from("<I", elf, 0x1C)[0]
    allowed.append((0x20, 0x24))  # where the section headers are
    allowed.append((phoff + 16, phoff + 24))  # segment 0 grows
    allowed.append((phoff + 32 + 4, phoff + 32 + 12))  # segment 1 moves
    return allowed


@pytest.fixture(scope="module")
def programs(built):
    """(the original ELF, the built one, cut: where the new space was put in)."""
    _, elf, _, out, *_ = built
    new = extract.decrypt(out[gametext.EBOOT])
    off, _, size, _ = eboot_refs.segments(elf)[0]
    return elf, new, off + size


def test_eboot(built, programs):
    """Before the new space every change has one logged write that found the bytes it expected, and lies in a string's
    slot, a reference to a moved string or a named patch. After it: the file as it was, moved, with section headers
    that follow."""
    elf, new, cut = programs
    errors, _ = romdiff.check(elf[:cut], new[:cut], [], built[5])
    assert not errors
    assert not outside(elf[:cut], new[:cut], eboot_allowed(elf, built[6]))
    shoff = struct.unpack_from("<I", elf, 0x20)[0]
    count = struct.unpack_from("<H", elf, 0x30)[0]
    headers = [(shoff - cut + 40 * i + 12, shoff - cut + 40 * i + 24) for i in range(count)]  # address, offset, size
    assert not outside(elf[cut:], new[cut + eboot.GROW:len(elf) + eboot.GROW], headers)


@pytest.mark.parametrize("at, word", [
    (0x1000, 0xFFFFFFFF),  # an instruction no one patches
    (0x14DE44, 0x2428EC),  # a pointer to a string that stays, sent into the new space
])
def test_stray_writes_are_seen(built, programs, at, word):
    elf, new, cut = programs
    bad = bytearray(new[:cut])
    struct.pack_into("<I", bad, at, word)
    assert outside(elf[:cut], bad, eboot_allowed(elf, built[6]))
    assert romdiff.check(elf[:cut], bytes(bad), [], built[5])[0]


# ---- reading the build back ----
def string(data, at):
    """The NUL-terminated bytes at a file offset; None when there is no such string."""
    end = data.find(b"\0", at) if at is not None and 0 <= at < len(data) else -1
    return None if end < 0 else bytes(data[at:end])


def long_texts(new):
    """The strings behind the expansion codes, found the way the game finds them: the table whose address the
    conversion stub loads into $t6."""
    off = lambda vaddr: eboot_refs.to_off(eboot_refs.segments(new)[:1], vaddr)
    word = lambda vaddr: struct.unpack_from("<I", new, off(vaddr))[0]
    stubs = {(word(site) & 0x3FFFFFF) << 2 for site in vwf.CONVERT_CALLS}
    assert len(stubs) == 1
    pc = stubs.pop()
    while word(pc) >> 16 != 0x3C0E:  # lui $t6
        pc += 4
    low = word(pc + 4)
    assert low >> 16 == 0x25CE, hex(low)  # addiu $t6, $t6
    table = off(((word(pc) & 0xFFFF) << 16) + (low & 0xFFFF) - ((low & 0x8000) << 1))
    count = struct.unpack_from("<I", new, table)[0] // 4
    return [string(new, table + struct.unpack_from("<I", new, table + 4 * i)[0]) for i in range(count)]


def event_pages(blob):
    """The pages of an event: each run of text records, as [(offset, args)]."""
    pages, page = [], []
    for off, op, args in evt.records(blob):
        if op in evt.TEXT_OPS:
            page.append((off, args))
        elif page:
            pages.append(page)
            page = []
    return pages + [page] if page else pages


def read_back(built, out, new):
    """(problems, {scan name: [(start, end, why)]}) of a build (its files, its decrypted EBOOT): every string at
    every place the game reads it, and the places the leftover scan may skip."""
    files, elf, r, english = built[0], built[1], built[2], built[6]
    now = {**files, **out}
    bad, skip = [], {}
    keep = batches.kept_japanese()

    def seen(where, id_, jp, raw, codec="cp932"):
        """raw: the bytes the build holds. A string that stays Japanese needs its line in keep_jp.txt."""
        if raw != expected(english, id_, jp, codec):
            bad.append(f"{where}: {id_} reads {raw!r}, not {expected(english, id_, jp, codec)!r}")

    def kept(name, start, end, id_, jp):
        if english.get(id_, gametext.shown(jp)) == gametext.shown(jp) and id_ in keep:
            skip.setdefault(name, []).append((start, end, keep[id_]))

    # TextData: the offsets lead to the strings, one after another to the end of the file
    old, data = files[TEXTDATA], now[TEXTDATA]
    count = struct.unpack_from("<I", old)[0]
    pos = 16 + 16 * count
    for i in range(count):
        a = end = struct.unpack_from("<I", old, 16 + 16 * i)[0]
        while old[end:end + 2] != b"\0\0":
            end += 2
        at = b = struct.unpack_from("<I", data, 16 + 16 * i)[0]
        if at != pos:
            bad.append(f"td_{i:03}: offset {at:#x}, the string before it ends at {pos:#x}")
            at = b = pos
        while b < len(data) and data[b:b + 2] != b"\0\0":
            b += 2
        seen("TextData", f"td_{i:03}", old[a:end].decode("utf-16le"), data[at:b], "utf-16le")
        pos = b + 2
    if pos != len(data):
        bad.append(f"TextData: {len(data) - pos} bytes after the last string")

    long = long_texts(new)

    def field(name, a, b, id_, jp):
        """A fixed field of a data file: its string, spelled out; what follows the NUL is the dump's residue."""
        blob = current[name]
        raw = blob[a:b].split(b"\0")[0]
        skip.setdefault(name, []).append((a + len(raw) + 1, b, "past the terminator: nothing reads it"))
        if raw[:1] == b"\x1f":
            k = [c - 0x41 for c in raw[1:]]
            index = k[0] << 10 | k[1] << 5 | k[2] if len(k) == 3 and all(0 <= c < 32 for c in k) else len(long)
            if index >= len(long) or long[index] is None:
                bad.append(f"{name}: {id_}: no expansion for {raw!r}")
                return
            raw = long[index]
        seen(name, id_, jp, raw)
        kept(name, a, a + len(raw), id_, jp)

    current = {}
    for path, (_, prefix, head, stride, fields) in gametext.TABLES.items():
        name = CD + path
        old, current[name] = files[name], now[name]
        for i in range((len(old) - head) // stride):
            rec = head + i * stride
            for f, (a, b) in fields.items():
                jp = gametext.field(old, rec + a, b - a)
                if jp:
                    field(name, rec + a, rec + b, f"{prefix}_{i:03}_{f}", jp)
                elif current[name][rec + a:rec + b] != old[rec + a:rec + b]:
                    bad.append(f"{name}: empty field {prefix}_{i:03}_{f} changed")

    head, stride, (a, b) = gametext.ENEMY
    enemies = {e["jp"]: e["id"] for e in r.entries.values() if e["file"] == "enemies"}
    for n in range(1, 28):
        path = f"{CD}data/quest/quest_{n}.enc"
        old, name = enc.unpack(files[path])[1], path + "#1"
        current[name] = enc.unpack(now[path])[1]
        for i in range((len(old) - head) // stride):
            rec = head + i * stride
            jp = gametext.field(old, rec + a, b - a)
            if jp:
                field(name, rec + a, rec + b, enemies[jp], jp)

    for path in sorted(p for p in files if p.endswith(".evt")):
        stem = path.rsplit("/", 1)[1][:-4]
        was, pages = event_pages(files[path]), event_pages(now[path])
        if len(was) != len(pages):
            bad.append(f"{path}: {len(pages)} pages, the dump has {len(was)}")
        for i, (old, page) in enumerate(zip(was, pages)):
            if any(b"\0" not in args for _, args in page):
                bad.append(f"{stem}_p{i:02}: a line without its NUL")
            jp = "\n".join(args.split(b"\0")[0].decode("cp932") for _, args in old)
            seen(path, f"{stem}_p{i:02}", jp, b"\n".join(args.split(b"\0")[0] for _, args in page))

    blob = now[gametext.SFO]
    key_table, data_table, count = struct.unpack_from("<III", blob, 8)
    for i in range(count):
        key_off, _, used, size, data_off = struct.unpack_from("<HHIII", blob, 20 + 16 * i)
        if string(blob, key_table + key_off) == b"TITLE":
            at = data_table + data_off
            raw = blob[at:at + size].split(b"\0")[0]
            seen("PARAM.SFO", "sfo_title", r.entries["sfo_title"]["jp"], raw, "utf-8")
            if used != len(raw) + 1:
                bad.append(f"PARAM.SFO: TITLE length {used} for {len(raw)} bytes")

    # the program: every original reference, followed in the built file
    want, _, split = program(elf, english)
    refs = eboot_refs.refs(elf)
    off = lambda vaddr: eboot_refs.to_off(eboot_refs.segments(new)[:1], vaddr)
    word = lambda vaddr: struct.unpack_from("<I", new, off(vaddr))[0]
    for vaddr, raw in want.items():
        for ref in refs.get(vaddr, ()):
            if ref[0] == "word":
                targets = [word(ref[1])]
            else:
                low = word(ref[2]) & 0xFFFF
                targets = [((word(lui) & 0xFFFF) << 16) + low - ((low & 0x8000) << 1) for lui in ref[1]]
            for target in targets:
                text = split.get(ref[-1], raw)
                if (got := string(new, off(target))) != text:
                    bad.append(f"EBOOT {ref[-1]:#x}: reads {got!r} at {target:#x}, not {text!r}")
    for at, raw, sites in gametext.eboot_strings(elf):
        if not sites and string(new, at) != want[at - BASE]:
            bad.append(f"EBOOT {at:#x}: {string(new, at)!r}, not {want[at - BASE]!r}")
        kept(gametext.EBOOT, at, at + len(raw), f"eb_{at:06x}", raw.decode("cp932"))
    return bad, skip


def leftovers(files, out, new, skip):
    """Japanese in the built program and the decoded files, outside skip, the character tables and the code."""
    now = {**files, **out}
    scan = {}
    for path, blob in now.items():
        if path.endswith(".enc"):
            for i, data in enumerate(enc.unpack(blob)):
                if not data.startswith(b"MIG.00.1PSP"):
                    scan[f"{path}#{i}"] = data
        elif not path.lower().endswith(tuple(s.lower() for s in test_extract.SKIP)) and "/UPDATE/" not in path:
            scan[path] = blob
    scan[gametext.EBOOT], scan[gametext.SFO] = new, now[gametext.SFO]
    skip = {name: [(a, b) for a, b, _ in spans] for name, spans in skip.items()}
    # not text: the game's compiled code, and its character tables
    skip[gametext.EBOOT] = (skip.get(gametext.EBOOT, []) + list(gametext.EBOOT_NOT_TEXT)
                            + test_extract.FALSE_HITS[gametext.EBOOT])
    found = []
    for name, blob in scan.items():
        data = bytearray(blob)
        for a, b in skip.get(name, []):
            data[a:b] = bytes(len(data[a:b]))
        found += [(name, hex(at), codec, s) for at, codec, s in test_extract.japanese(bytes(data))]
    return found


def test_read_back(built, programs):
    """Every occurrence of every string is its translation."""
    bad, _ = read_back(built, built[3], programs[1])
    assert not bad, f"{len(bad)} problems: {bad[:20]}"


def test_no_japanese(built, programs):
    """No Japanese is left in the build but the strings keep_jp.txt gives a reason for."""
    _, skip = read_back(built, built[3], programs[1])
    found = leftovers(built[0], built[3], programs[1], skip)
    assert not found, f"{len(found)} hits: {found[:20]}"


def test_broken_offset_and_skipped_insert_are_seen(built, programs):
    files, _, _, out, *_ = built
    textdata = bytearray(out[TEXTDATA])
    struct.pack_into("<I", textdata, 0x70, 0xFFFFFFFF)  # td_006's offset
    items = CD + "data/item/itemall.dat"
    data = bytearray(out[items])
    data[0xB520:0xB530] = files[items][0xB520:0xB530]  # item_244_name as the dump has it
    broken = {**out, TEXTDATA: bytes(textdata), items: bytes(data)}
    bad, skip = read_back(built, broken, programs[1])
    assert any(x.startswith("td_006: offset") for x in bad), bad
    assert any("item_244_name reads" in x for x in bad), bad
    assert leftovers(files, broken, programs[1], skip)
