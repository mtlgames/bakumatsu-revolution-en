"""Phase 4: writing every extracted string back gives the original bytes, the encoder writes where the decoder
reads, script/ matches the dump, and no Japanese is left outside the extracted fields."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.append(str(ROOT))
import build
import enc
import extract
import gametext

pytestmark = pytest.mark.skipif(not build.ISO.exists(), reason="no dump in rom/")


@pytest.fixture(scope="module")
def game():
    files, elf = extract.originals()
    return files, elf, gametext.run(files, elf)


def test_roundtrip(game):
    files, elf, r = game
    for path, data in r.out.items():
        assert data == (elf if path == gametext.EBOOT else files[path]), path
    # every file the walk can change came back
    assert len(r.out) == 1 + 4 + 27 + 46 + 1 + 1


def test_writes(game):
    """Every string replaced: each one is read back from the new files."""
    files, elf, r = game
    done = gametext.run(files, elf, lambda e: "A")
    changed = dict(files, **{k: v for k, v in done.out.items() if k != gametext.EBOOT})
    back = gametext.run(changed, done.out[gametext.EBOOT])
    # the EBOOT and enemy names are found by their Japanese or a reference, so they are compared as bytes
    for i, e in back.entries.items():
        assert e["jp"] == "A", i
    missing = set(r.entries) - set(back.entries)
    assert all(r.entries[i]["box"] in ("eboot", "eboot_debug", "enemy_name") for i in missing), sorted(missing)[:5]
    for off, raw, _ in gametext.eboot_strings(elf):
        assert done.out[gametext.EBOOT][off:off + 2] == b"A\0", hex(off)


def test_script(game):
    """script/ is what the dump holds (tools/extract.py), English aside."""
    docs = extract.documents(game[2].entries)
    on_disk = {p.relative_to(extract.SCRIPT).with_suffix("").as_posix() for p in extract.SCRIPT.rglob("*.json")}
    assert on_disk == set(docs)
    for name, text in docs.items():
        assert (extract.SCRIPT / f"{name}.json").read_text(encoding="utf-8") == text, name


# two kana in a row, or three kana/kanji: random data rarely looks like that
KANA = "[぀-ヿ]{2}|[぀-ヿ一-鿿々]{3}"
SJIS = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]|\x81[\x40-\x5b]|[\x88-\x9f][\x40-\xfc]){2,}")
UTF16 = re.compile(rb"(?:[\x41-\xf6]\x30|[\x00-\xff][\x4e-\x9f]){2,}")
UTF8 = re.compile(rb"(?:\xe3[\x81-\x83][\x80-\xbf]){2,}")
# not text: pictures, sound, system modules, the leftover debug menu's table (docs/re/text.md)
SKIP = (".gim", ".png", ".pmf", ".at3", ".at9", ".fsb", ".prx", ".sfo", "EBOOT.BIN", "BOOT.BIN", "OPNSSMP.BIN",
        "Thumbs.db", "text/debug.bin")
# bytes that only happen to read as Japanese: compiled code (.text, before .rodata)
FALSE_HITS = {gametext.EBOOT: [(0, gametext.EBOOT_TEXT[0])]}


def japanese(blob):
    for pattern, codec, kana in ((SJIS, "cp932", "[぀-ヿ]{2}"), (UTF16, "utf-16le", "[぀-ヿ]{2}"),
                                 (UTF8, "utf-8", "[぀-ヿ]{2}")):
        for m in pattern.finditer(blob):
            s = m.group().decode(codec, "ignore")
            if re.search(kana, s):
                yield m.start(), codec, s


def test_coverage(game):
    files, elf, r = game
    scan = {}
    for path, blob in files.items():
        if path.endswith(".enc"):
            for i, data in enumerate(enc.unpack(blob)):
                if not data.startswith(b"MIG.00.1PSP"):
                    scan[f"{path}#{i}"] = data
        elif not path.lower().endswith(tuple(s.lower() for s in SKIP)) and "/UPDATE/" not in path:
            scan[path] = blob
    scan[gametext.EBOOT] = elf
    scan[gametext.SFO] = files[gametext.SFO]
    left = []
    for path, blob in scan.items():
        data = bytearray(blob)
        spans = r.spans.get(path, [])
        if path == gametext.EBOOT:
            spans = spans + list(gametext.EBOOT_NOT_TEXT)
        for a, b in spans + FALSE_HITS.get(path, []):
            data[a:b] = bytes(len(data[a:b]))
        left += [(path, hex(at), codec, s) for at, codec, s in japanese(bytes(data))]
    assert not left, f"{len(left)} hits: {left[:40]}"
