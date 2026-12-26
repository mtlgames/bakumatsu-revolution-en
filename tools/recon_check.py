"""Re-prove the structural claims of docs/re/ against the dump (phase 1's check). No emulator.

    python -X utf8 tools/recon_check.py
"""
import struct
import sys
import tempfile
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import pyeboot

sys.path.append(str(Path(__file__).resolve().parents[1]))
import build
import check_rom
import enc
import eboot_refs
import evt

DATA = "PSP_GAME/USRDIR/CDImage/data/"
TEXT = "PSP_GAME/USRDIR/CDImage/text/"
DOCS = ["README.md", "eboot.md", "text.md", "archives.md", "events.md", "graphics.md"]
# file: (header bytes, record size, record count)
RECORDS = {"item/itemall.dat": (4, 190, 446), "skill/skillall.dat": (4, 84, 83),
           "questlist/ql.dat": (4, 250, 27), "help.dat": (0, 324, 18)}


def table_strings(blob):
    """The offset-table layout of TextData.bin; the strings must end at end of file."""
    count = struct.unpack_from("<I", blob)[0]
    offs = [struct.unpack_from("<I", blob, 16 + 16 * i)[0] for i in range(count)]
    assert offs[0] == 16 + 16 * count and offs == sorted(offs)
    text = blob[offs[-1]:].decode("utf-16le")
    assert text.index("\0") == len(text) - 1
    return count


def main():
    check_rom.check()
    for name in DOCS:
        assert (build.ROOT / "docs" / "re" / name).is_file(), name
    files = {k.lstrip("/"): v for k, v in build.originals().items()}

    for name, (head, size, count) in RECORDS.items():
        assert len(files[DATA + name]) == head + size * count, name
    assert table_strings(files[TEXT + "TextData.bin"]) == 132

    scripts = [v for k, v in files.items() if k.endswith(".evt")]
    lines = [a for s in scripts for _, op, a in evt.records(s) if op in evt.TEXT_OPS]
    for a in lines:
        a.rstrip(b"\0").decode("cp932")
    assert (len(scripts), len(lines)) == (46, 825), (len(scripts), len(lines))

    archives = {k: enc.unpack(v) for k, v in files.items() if k.endswith(".enc")}
    assert len(archives) == 59, len(archives)
    enemies = set()
    for k, entries in archives.items():
        if "/quest/" in k:
            assert (len(entries[1]) - 4) % 61 == 0, k
            for i in range(8, len(entries[1]), 61):
                enemies.add(entries[1][i:i + 32].split(b"\0")[0].decode("cp932"))

    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp, "EBOOT.BIN"), Path(tmp, "eboot.elf")
        src.write_bytes(files["PSP_GAME/SYSDIR/EBOOT.BIN"])
        with redirect_stdout(StringIO()):
            pyeboot.decrypt(str(src), str(dst))
        elf = dst.read_bytes()
    assert elf[:4] == b"\x7fELF"
    segs = eboot_refs.segments(elf)
    refs = eboot_refs.refs(elf)
    for jp in ("名前入力", "主人公を作成して下さい"):
        off = elf.index(jp.encode("cp932"))
        assert off - segs[0][0] + segs[0][1] in refs, jp
    print(f"recon ok: {len(lines)} event lines, {len(archives)} archives, {len(enemies)} enemy names, "
          f"{len(refs)} EBOOT targets")


if __name__ == "__main__":
    sys.exit(main())
