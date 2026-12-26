"""Phase 5: strings that outgrow their place are still found by every reference, nothing else in the EBOOT moves, and
every string has a measured box that its English fits (tools/vwf.py, eboot.py, fit.py)."""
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
import extract
import fit
import gametext
import latinfont
import vwf

needs_dump = pytest.mark.skipif(not build.ISO.exists(), reason="no dump in rom/")


@pytest.fixture(scope="module")
def grown():
    """(original ELF, Result, patcher, new ELF) with every string longer than its place."""
    files, elf = extract.originals()
    # these can't move
    fixed = {"sfo_title", *(f"eb_{off:06x}" for off, _, refs in gametext.eboot_strings(elf) if not refs)}

    def longest(entry):
        return "A" if entry["id"] in fixed else entry["id"].ljust(entry.get("size", 28) + 1, "x")

    r = gametext.run(files, elf, longest)
    patcher = eboot.Eboot(r.out[gametext.EBOOT])
    vwf.install(patcher, r.long, r.moved, r.split)
    return elf, r, patcher, patcher.build()


def string(elf, vaddr):
    at = eboot_refs.to_off(eboot_refs.segments(elf)[:1], vaddr)
    return bytes(elf[at:elf.index(b"\0", at)])


@needs_dump
def test_moved_strings(grown):
    """Each reference to a moved string reads the new text, before loading and as the loader relocates it."""
    elf, r, patcher, new = grown
    assert len(r.moved) > 300
    original = eboot.Eboot(elf)
    refs = original.references()

    uppers = {}  # lui: the upper halves the loader may give it, one per lower half that uses it

    def targets(ref):
        if ref[0] == "word":
            return [patcher.word(ref[1])]
        lo = patcher.word(ref[2]) & 0xFFFF
        out = [((patcher.word(lui) & 0xFFFF) << 16) + lo - ((lo & 0x8000) << 1) for lui in ref[1]]
        for lui, address in zip(ref[1], out):
            uppers.setdefault(lui, set()).add(eboot.hi_lo(address + 0x08804000)[0])
        return out

    for vaddr, raw in r.moved.items():
        assert refs[vaddr], hex(vaddr)
        for ref in refs[vaddr]:
            for address in targets(ref):
                assert string(new, address) == r.split.get(ref[-1], raw), (hex(vaddr), ref)
    assert len(r.split) == 3
    assert all(len(x) == 1 for x in uppers.values())


@needs_dump
def test_only_strings_change(grown):
    """Writing the longest texts leaves everything that is referenced and is no string as it was."""
    elf, r, _, _ = grown
    written = r.out[gametext.EBOOT]
    strings = {off for off, _, _ in gametext.eboot_strings(elf)}
    segs = eboot_refs.segments(elf)
    for vaddr in eboot_refs.refs(elf):
        off = eboot_refs.to_off(segs, vaddr)
        if off is not None and off not in strings:
            end = min((x for x in range(off + 1, off + 4) if x in strings), default=off + 4)
            assert written[off:end] == elf[off:end], hex(vaddr)


@needs_dump
def test_new_space(grown):
    """The grown segment ends where .bss now starts, and every added relocation sits on code of ours or a hook."""
    elf, _, patcher, new = grown
    (_, base, size, mem), bss = eboot_refs.segments(new)[:2]
    old = eboot_refs.segments(elf)
    assert size == mem == old[0][2] + eboot.GROW and base + size == bss[1] == old[1][1] + eboot.GROW
    assert len(list(eboot_refs.relocations(new))) == len(list(eboot_refs.relocations(elf))) + len(patcher.relocs)
    assert len(patcher.new) <= eboot.GROW


@needs_dump
def test_long_texts(grown):
    """Every expansion code spells its index and leads to its text."""
    _, r, _, _ = grown
    table = vwf.long_table(r.long)
    assert len(r.long) > 300
    for i, raw in enumerate(r.long):
        code = vwf.long_code(i)
        assert len(code) == 4 and code[0] == 0x1F and all(0x41 <= c < 0x61 for c in code[1:])
        assert (code[1] - 0x41) << 10 | (code[2] - 0x41) << 5 | code[3] - 0x41 == i
        at = struct.unpack_from("<I", table, 4 * i)[0]
        assert table[at:table.index(b"\0", at)] == raw


@pytest.mark.parametrize("text, plain", [("100% off", "100％ off"), ("%d%%", "%d%%"), ("%04d", "%04d"), ("50%", "50％"),
                                         ("@3r%s@1r", "@3r%s@1r"), ("a@b", "a＠b")])
def test_plain_marks(text, plain):
    assert gametext.stored(text).decode("cp932") == plain
    assert all(c in latinfont.CODES for c in plain)


def test_boxes():
    """Every string has a box with a shot, and all English fits."""
    rows, limits = fit.strings(), fit.boxes()
    assert {g for _, g, _ in rows} == set(limits)
    lines = [x.split("\t") for x in Path(fit.BOXES).read_text(encoding="utf-8").splitlines() if x[0] != "#"]
    assert all(len(x) == 7 for x in lines)
    for row in lines:
        if row[0] in limits:
            assert (ROOT / row[3]).is_file(), row
    assert not fit.problems(rows, limits)
    assert not fit.assembled(rows, limits)


def test_numbers_are_wide():
    """A string of digits and no letter keeps the game's full-cell glyphs, and takes its widest values."""
    limits = fit.boxes()
    line, = fit.lines_of("%d/%d (%d%)", "eb_159508")
    assert line == "27/27 (100%)"
    assert fit.width(line, "profile_value", limits) == 12 * 14


def test_joined_texts_catch():
    """A dungeon message or a profile row that is too long, though each piece fits."""
    rows, limits = fit.strings(), fit.boxes()
    for id_, message in (("eb_15a564_cured", "message {actor} 15a564_cured"), ("eb_1594e0", "eb_1594e0 + eb_1594d8")):
        long = [(i, g, {**e, "en": "x" * 40} if i == id_ else e) for i, g, e in rows]
        assert any(p.startswith(message) for p in fit.assembled(long, limits)), id_


@needs_dump
def test_hooks_are_guarded():
    """A hook may not swallow a branch target, and a call is only retargeted from where it goes."""
    files, elf = extract.originals()
    patcher = eboot.Eboot(elf)
    relocated = {site for site, _ in patcher.old_sites()}
    for pc in range(0x1000, 0x10000, 4):
        word = patcher.word(pc)
        target = pc + 4 + (((word & 0xFFFF) ^ 0x8000) - 0x8000) * 4
        if word >> 26 in (4, 5) and not {target - 4, target} & relocated and target - 4 != pc:
            break
    assert pc in patcher.entries(target)
    with pytest.raises(AssertionError, match="is entered from"):
        patcher.hook(target - 4, 0, (patcher.word(target - 4), patcher.word(target)))
    with pytest.raises(AssertionError, match="does not call"):
        patcher.jal(vwf.CONVERT_CALLS[0], 0, vwf.NEW_GLYPH)


def test_boxes_catch():
    """The gate sees a line too wide, a line too many and a text too long."""
    rows, limits = fit.strings(), fit.boxes()
    _, group, entry = next(x for x in rows if x[0] == "item_273_desc")
    for en in ("W" * 40, "a[n]" * 6, "i" * 400):
        assert fit.problems([("item_273_desc", group, {**entry, "en": en})], limits), en
