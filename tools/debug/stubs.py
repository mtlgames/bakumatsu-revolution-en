"""Disassemble the code tools/vwf.py adds, as it is in a build: python -X utf8 tools/debug/stubs.py ISO

Prints every stub with its vaddr, entered from the hooked sites (follow the j/jal targets into the new space).
"""
import os
import struct
import sys

import capstone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "tools"), ROOT]
import eboot_refs
import extract
import gametext
import iso9660
import vwf


def main():
    with open(sys.argv[1], "rb") as f:
        for path, lba, size, _ in iso9660.listing(f):
            if path.lstrip("/") == gametext.EBOOT:
                f.seek(lba * 2048)
                elf = extract.decrypt(f.read(size))
    segs = eboot_refs.segments(elf)
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 + capstone.CS_MODE_LITTLE_ENDIAN)

    def word(va):
        return struct.unpack_from("<I", elf, eboot_refs.to_off(segs, va))[0]

    sites = [*vwf.CONVERT_CALLS[:1], *vwf.NEW_GLYPH_CALLS[:1], *vwf.HOOKS, vwf.LENGTH]
    starts = sorted({(word(s) & 0x3FFFFFF) << 2: s for s in sites}.items())
    for i, (start, site) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else start + 0x40
        print(f"--- {start:#x} from {site:#x}")
        for va in range(start, end, 4):
            w = word(va)
            ins = next(md.disasm(struct.pack("<I", w), va), None)
            print(f"{va:06x}  {ins.mnemonic} {ins.op_str}" if ins else f"{va:06x}  .word {w:08x}")


if __name__ == "__main__":
    main()
