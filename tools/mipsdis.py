"""Disassemble the decrypted EBOOT by virtual address, naming data references (needs capstone).

    python -X utf8 tools/dis.py ADDR [COUNT]      COUNT instructions from ADDR (hex)
    python -X utf8 tools/dis.py func ADDR         the whole function around ADDR
    python -X utf8 tools/dis.py callers ADDR      jal sites of ADDR and pointer references
    python -X utf8 tools/dis.py str TEXT          strings containing TEXT, with their referencing code
Reads work/recon/eboot.elf (see docs/re/eboot.md).
"""
import struct
import sys

import capstone

from eboot_refs import refs, relocations, segments, to_off

ELF = "work/recon/eboot.elf"
e = open(ELF, "rb").read()
segs = segments(e)
TEXT_END = 0x14E000


def word(va):
    return struct.unpack_from("<I", e, to_off(segs, va))[0]


_refs = None


def site_targets():
    """{site vaddr: target vaddr} for HI16 and pointer-word sites."""
    global _refs
    if _refs is None:
        _refs = refs(e)
    out = {}
    for tgt, sites in _refs.items():
        for site in sites:
            out[site[-1]] = tgt
    return out


def cstr(va):
    off = to_off(segs, va)
    if off is None:
        return None
    b = e[off:e.find(b"\0", off)]
    if len(b) < 3 or len(b) > 80:
        return None
    try:
        s = b.decode("cp932")
    except UnicodeDecodeError:
        return None
    return s if s.isprintable() else None


def jal_target(va):
    w = word(va)
    if w >> 26 in (2, 3):
        return ((w & 0x3FFFFFF) << 2)
    return None


def func_bounds(va):
    start = va
    while start > 0:
        # previous function ends with jr ra + delay slot
        if word(start - 8) == 0x03E00008:
            break
        start -= 4
    end = va
    while word(end) != 0x03E00008:
        end += 4
    return start, end + 8


def dis(start, end):
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 + capstone.CS_MODE_LITTLE_ENDIAN)
    st = site_targets()
    for va in range(start, end, 4):
        w = word(va)
        ins = next(md.disasm(struct.pack("<I", w), va), None)
        text = f"{ins.mnemonic} {ins.op_str}" if ins else f".word {w:08x}"
        note = ""
        if va in st:
            t = st[va]
            s = cstr(t)
            note = f"  ; -> {t:#x}" + (f" {s!r}" if s else "")
        t = jal_target(va)
        if t is not None:
            text = f"{'jal' if w >> 26 == 3 else 'j'} {t:#x}"
        print(f"{va:06x}  {text}{note}")


def callers(tgt):
    out = [va for va in range(0, TEXT_END, 4) if jal_target(va) == tgt]
    st = site_targets()
    out += [s for s, t in st.items() if t == tgt]
    return sorted(out)


def main():
    a = sys.argv[1:]
    if a[0] == "func":
        dis(*func_bounds(int(a[1], 16)))
    elif a[0] == "callers":
        for va in callers(int(a[1], 16)):
            print(f"{va:06x}", f"in func {func_bounds(va)[0]:06x}" if va < TEXT_END else "data")
    elif a[0] == "str":
        key = a[1].encode("cp932")
        st = site_targets()
        for off, base, filesz, _ in segs:
            p = off
            while True:
                p = e.find(key, p, off + filesz)
                if p < 0:
                    break
                s0 = e.rfind(b"\0", 0, p) + 1
                va = base + s0 - off
                sites = [f"{s:06x}" for s, t in st.items() if t == va]
                print(f"{va:#x}", e[s0:e.find(b"\0", p)].decode("cp932", "replace"), sites)
                p += len(key)
    else:
        start = int(a[0], 16)
        dis(start, start + 4 * int(a[1] if len(a) > 1 else 40))


if __name__ == "__main__":
    main()
