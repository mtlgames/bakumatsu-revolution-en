"""The build writes only what it means to: which files of the disc, which bytes of each, which words of the EBOOT."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.append(str(ROOT))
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
import vwf

pytestmark = pytest.mark.skipif(not build.ISO.exists(), reason="no dump in rom/")

CD = gametext.CD
SECTOR = 2048
# every file the English build may rewrite
FILES = ({gametext.EBOOT, gametext.SFO, CD + "text/TextData.bin"}
         | {CD + path for path in gametext.TABLES}
         | {gfx.quest_path(n) for n in range(1, 28)}
         | {path for homes in gfx.pictures().values() for path, _, _ in homes})


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """(original files, original EBOOT, the walk's Result, build.collect's files, the image)."""
    files, elf = extract.originals()
    english = build.english()
    sub = lambda e: english.get(e["id"], e["jp"])
    out = build.collect(sub)
    iso = tmp_path_factory.mktemp("romdiff") / "en.iso"
    iso9660.patch(str(build.ISO), str(iso), out)
    return files, elf, gametext.run(files, elf, sub), out, iso


def listing(path):
    with open(path, "rb") as f:
        return {name.lstrip("/"): (lba, size, pos) for name, lba, size, pos in iso9660.listing(f)}


def test_files(built):
    """Only the files with text or pictures change, and the image holds build.collect's bytes for them."""
    files, _, _, out, iso = built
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
    *_, out, iso = built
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
    files, _, r, out, _ = built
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
        elif path.endswith("TextData.bin"):
            count = struct.unpack_from("<I", old)[0]
            start = 16 + 16 * count
            assert not outside(old[:start], new[:start], [(16 + 16 * i, 20 + 16 * i) for i in range(count)])
        elif path == gametext.SFO:
            lengths = [(20 + 16 * i + 4, 20 + 16 * i + 8) for i in range(struct.unpack_from("<I", old, 16)[0])]
            assert not outside(old, new, r.spans[path] + lengths), path
        else:
            assert not outside(old, new, r.spans[path]), path


def code_sites():
    """[(vaddr, bytes)] of every place in the program the build patches on purpose (vwf.py, gfx.py)."""
    words = [*vwf.CONVERT_CALLS, *vwf.NEW_GLYPH_CALLS, *vwf.PLACES, *vwf.BRACKETS, *vwf.MENU_TEXT, *vwf.LENGTH_INSIDE,
             *gfx.FLOOR_CARD, gfx.FLOOR_DRAW_CALL]
    return ([(site, 4) for site in words] + [(site, 8) for site in (*vwf.HOOKS, vwf.LENGTH)]
            + [(gfx.HEADING_TABLE, 16 * len(gfx.HEADINGS)),
               (gfx.HINT_TABLE + 16 * gfx.FIRST_HINT, 16 * len(gfx.HINT_ORDER))])


def eboot_allowed(elf, new):
    """(start, end) file offsets of the original EBOOT the build may change."""
    segs = eboot_refs.segments(elf)
    off = lambda vaddr: eboot_refs.to_off(segs, vaddr)
    strings = gametext.eboot_strings(elf)
    room = gametext.slots(elf, strings)
    allowed = [(at, at + room[at] + 1) for at, _, _ in strings]
    allowed += [(off(site), off(site) + size) for site, size in code_sites()]
    # a reference may change when it now reads a string in the new space
    start = segs[0][1] + segs[0][2]
    word = lambda vaddr: struct.unpack_from("<I", new, off(vaddr))[0]
    for found in eboot_refs.refs(elf).values():
        for ref in found:
            if ref[0] == "word":
                if start <= word(ref[1]) < start + eboot.GROW:
                    allowed.append((off(ref[1]), off(ref[1]) + 4))
                continue
            _, luis, low = ref
            lo = word(low) & 0xFFFF
            targets = [((word(lui) & 0xFFFF) << 16) + lo - ((lo & 0x8000) << 1) for lui in luis]
            if all(start <= t < start + eboot.GROW for t in targets):
                allowed += [(off(site), off(site) + 4) for site in (*luis, low)]
    phoff = struct.unpack_from("<I", elf, 0x1C)[0]
    allowed.append((0x20, 0x24))  # where the section headers are
    allowed.append((phoff + 16, phoff + 24))  # segment 0 grows
    allowed.append((phoff + 32 + 4, phoff + 32 + 12))  # segment 1 moves
    return allowed


@pytest.fixture(scope="module")
def programs(built):
    """(the original ELF, the built one, cut: where the new space was put in)."""
    _, elf, _, out, _ = built
    new = extract.decrypt(out[gametext.EBOOT])
    off, _, size, _ = eboot_refs.segments(elf)[0]
    return elf, new, off + size


def test_eboot(programs):
    """Before the new space: strings, references to moved ones and the named patches. After it: the file as it was,
    moved, with section headers that follow."""
    elf, new, cut = programs
    assert not outside(elf[:cut], new[:cut], eboot_allowed(elf, new))
    shoff = struct.unpack_from("<I", elf, 0x20)[0]
    count = struct.unpack_from("<H", elf, 0x30)[0]
    headers = [(shoff - cut + 40 * i + 12, shoff - cut + 40 * i + 24) for i in range(count)]  # address, offset, size
    assert not outside(elf[cut:], new[cut + eboot.GROW:len(elf) + eboot.GROW], headers)


def test_stray_writes_are_seen(programs):
    elf, new, cut = programs
    bad = bytearray(new[:cut])
    bad[0x1000] ^= 1  # an instruction no one patches
    assert outside(elf[:cut], bad, eboot_allowed(elf, new))
