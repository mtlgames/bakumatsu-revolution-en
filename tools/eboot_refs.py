"""References into the decrypted EBOOT, read from its PSP relocations (docs/re/eboot.md).

    python -X utf8 tools/eboot_refs.py work/recon/eboot.elf

Library: segments(elf), refs(elf) -> {target vaddr: [("word", site) or ("code", lui sites, lower-half site)]},
to_off(segments, vaddr).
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
    """{target vaddr: [("word", site) or ("code", (lui site, ...), lower-half site)]}. Several luis share one lower
    half where code paths join: the table lists them all before it. A lower half without its own entry there belongs
    to the nearest lui above that sets its base register, and to the luis listed with that one."""
    segs = segments(elf)
    table = [(segs[info >> 8 & 0xFF][1] + where, info & 0xFF, segs[info >> 16 & 0xFF][1])
             for where, info in relocations(elf)]
    word = {site: struct.unpack_from("<I", elf, to_off(segs, site))[0] for site, _, _ in table}
    luis = {site: word[site] >> 16 & 31 for site, kind, _ in table if kind == R_HI16}
    listed, waiting = {}, []  # lui: the luis of its register listed with it
    out = collections.defaultdict(list)
    lone = []
    for site, kind, base in table:
        if kind == R_32:
            out[(base + word[site]) & 0xFFFFFFFF].append(("word", site))
        elif kind == R_HI16:
            waiting.append(site)
        elif kind == R_LO16:
            for lui in waiting:
                listed[lui] = tuple(x for x in waiting if luis[x] == luis[lui] and word[x] == word[lui])
            own = [x for x in waiting if luis[x] == word[site] >> 21 & 31]
            waiting = []
            lone.append((site, base, own[-1] if own else None))
    for site, base, lui in lone:
        if lui is None:
            lui = site - 4
            while luis.get(lui) != word[site] >> 21 & 31:
                lui -= 4
        low = (word[site] & 0xFFFF) - ((word[site] & 0x8000) << 1)
        out[(base + ((word[lui] & 0xFFFF) << 16) + low) & 0xFFFFFFFF].append(("code", listed[lui], site))
    return out


def main():
    elf = open(sys.argv[1], "rb").read()
    segs = segments(elf)
    for s in segs:
        print("segment off=%#x vaddr=%#x filesz=%#x memsz=%#x" % s)
    r = refs(elf)
    kinds = collections.Counter(x[0] for v in r.values() for x in v)
    print(len(r), "targets", dict(kinds))


if __name__ == "__main__":
    main()
