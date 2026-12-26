"""The game's .enc archive: u32 count, then per entry (u32 csize | 0x80000000 if LZO1X, u32 size, u32 offset).

    python -X utf8 tools/enc.py x ISO_EXTRACT_DIR OUTDIR     unpack every .enc (one folder per archive)
"""
import struct
import sys
from pathlib import Path

import lzo1x


def entries(blob):
    """[(offset, stored size, unpacked size, compressed)]"""
    count = struct.unpack_from("<I", blob)[0]
    out = []
    for i in range(count):
        c, size, off = struct.unpack_from("<III", blob, 4 + i * 12)
        out.append((off, c & 0x7FFFFFFF, size, bool(c >> 31)))
    return out


def unpack(blob):
    """Each entry's unpacked bytes, checked against the header sizes."""
    files = []
    for off, stored, size, packed in entries(blob):
        data = blob[off:off + stored]
        if packed:
            data, used = lzo1x.decompress(data)
            assert used == stored, f"used {used} of {stored}"
        assert len(data) == size, f"got {len(data)} of {size}"
        files.append(data)
    return files


def main():
    src, dst = Path(sys.argv[2]), Path(sys.argv[3])
    for p in sorted(src.rglob("*.enc")):
        files = unpack(p.read_bytes())
        out = dst / p.relative_to(src).with_suffix("")
        out.mkdir(parents=True, exist_ok=True)
        for i, data in enumerate(files):
            ext = "gim" if data.startswith(b"MIG.00.1PSP") else "bin"
            (out / f"{i:02}.{ext}").write_bytes(data)
        print(p.name, len(files), sum(map(len, files)))


if __name__ == "__main__":
    main()
