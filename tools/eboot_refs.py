"""References into the decrypted EBOOT, read from its PSP relocations (docs/re/eboot.md).

    python -X utf8 tools/eboot_refs.py work/recon/eboot.elf

Library: segments(elf), refs(elf) -> {target vaddr: [(kind, site vaddr)]}, to_off(segments, vaddr).
"""
import collections
import struct
import sys

SHT_PSP_REL = 0x700000A0
R_32, R_26, R_HI16, R_LO16 = 2, 4, 5, 6


def segments(elf):
    """[(file offset, vaddr, file size, memory size)] of the program headers."""
    phoff = struct.unpack_from("<I", elf, 0x1C)[0]
    num = struct.unpack_from("<H", elf, 0x2C)[0]
    out = []
    for i in range(num):
        _, off, vaddr, _, filesz, memsz, _, _ = struct.unpack_from("<8I", elf, phoff + i * 32)
        out.append((off, vaddr, filesz, memsz))
    return out


def to_off(segs, vaddr):
    for off, base, filesz, _ in segs:
        if base <= vaddr < base + filesz:
            return off + vaddr - base
    return None


def relocations(elf):
    shoff = struct.unpack_from("<I", elf, 0x20)[0]
    for i in range(struct.unpack_from("<H", elf, 0x30)[0]):
        sec = struct.unpack_from("<10I", elf, shoff + i * 40)
        if sec[1] == SHT_PSP_REL:
            for p in range(sec[4], sec[4] + sec[5], 8):
                yield struct.unpack_from("<II", elf, p)


def refs(elf):
    """{target vaddr: [(kind, site vaddr)]} for data words and lui/addiu(or lw) pairs."""
    segs = segments(elf)
    out = collections.defaultdict(list)
    hi = []  # HI16 sites waiting for their LO16
    for where, info in relocations(elf):
        kind = info & 0xFF
        site = segs[info >> 8 & 0xFF][1] + where
        base = segs[info >> 16 & 0xFF][1]
        off = to_off(segs, site)
        word = struct.unpack_from("<I", elf, off)[0]
        if kind == R_32:
            out[(base + word) & 0xFFFFFFFF].append(("word", site))
        elif kind == R_HI16:
            hi.append((site, word, base))
        elif kind == R_LO16:
            low = (word & 0xFFFF) - ((word & 0x8000) << 1)
            for hsite, hword, hbase in hi:
                out[(hbase + ((hword & 0xFFFF) << 16) + low) & 0xFFFFFFFF].append(("hi/lo", hsite))
            if not hi:
                last = out.get("last")
                if last:
                    out[(base + (last << 16) + low) & 0xFFFFFFFF].append(("lo", site))
            else:
                out["last"] = hi[-1][1] & 0xFFFF
            hi = []
    out.pop("last", None)
    return out


def main():
    elf = open(sys.argv[1], "rb").read()
    segs = segments(elf)
    for s in segs:
        print("segment off=%#x vaddr=%#x filesz=%#x memsz=%#x" % s)
    r = refs(elf)
    kinds = collections.Counter(k for v in r.values() for k, _ in v)
    print(len(r), "targets", dict(kinds))


if __name__ == "__main__":
    main()
