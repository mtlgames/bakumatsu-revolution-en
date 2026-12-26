"""Grow and patch the decrypted EBOOT: new space at the end of segment 0, new code with relocations (docs/re/eboot.md).

    elf = Eboot(plain_elf_bytes)
    at = elf.add(data)                   new bytes, returns their vaddr
    at = elf.asm(source, symbols)        new code (see asm)
    elf.jal(site, target, was)           retarget an existing jal/j that goes to was
    elf.hook(site, target, was)          overwrite the two instructions was with "j target; nop"
    elf.repoint({old: new})              every reference to the string at old now reads new
    elf.point(site, new)                 only the reference at this code site does
    blob = elf.build()
    elf.writes + elf.header              every write into the original bytes: (offset, original, new, writer)

Segment 0 grows by GROW bytes and segment 1 (.bss) moves up by as much: every pointer into it carries a relocation
based on that segment, so the loader does the rest. Addresses are EBOOT vaddrs.
"""
import collections
import struct

import keystone

import eboot_refs

GROW = 0x20000 # bytes of new space: 0x2228F0.. ; a multiple of the .bss alignment
R_32, R_26, R_HI16, R_LO16 = 2, 4, 5, 6


def hi_lo(vaddr):
    return (vaddr + 0x8000) >> 16, vaddr & 0xFFFF


class Eboot:
    def __init__(self, elf):
        self.old = elf
        self.data = bytearray(elf)
        self.segs = eboot_refs.segments(elf)
        off, base, size, mem = self.segs[0]
        assert size == mem and base + size == self.segs[1][1]
        self.start = base + size  # vaddr of the new space
        self.new = bytearray()
        self.relocs = []  # (site vaddr, kind), all based on segment 0
        self.writes, self.header = [], []

    # ---- reading and writing ----
    def off(self, vaddr):
        return eboot_refs.to_off(self.segs[:1], vaddr)

    def word(self, vaddr):
        return struct.unpack_from("<I", self.data, self.off(vaddr))[0]

    def put(self, vaddr, word, by, was=None):
        """One logged write. was: the word that has to be there now."""
        assert was is None or self.word(vaddr) == was, f"{by} {vaddr:#x}: {self.word(vaddr):#x}, not {was:#x}"
        at = self.off(vaddr)
        self.writes.append((at, self.old[at:at + 4], struct.pack("<I", word), f"{by} {vaddr:#x}"))
        struct.pack_into("<I", self.data, at, word)

    def here(self, align=4):
        self.new.extend(bytes(-(self.start + len(self.new)) % align))
        return self.start + len(self.new)

    def add(self, data, align=4):
        at = self.here(align)
        self.new.extend(data)
        if len(self.new) > GROW:
            raise ValueError(f"{len(self.new):#x} bytes of new data, GROW is {GROW:#x}")
        return at

    # ---- code ----
    def asm(self, source, symbols=()):
        """One instruction per line; "label:" lines and # comments allowed. Extra forms, which get relocations:
        "la $reg, SYM" (two instructions), "j SYM", "jal SYM", SYM a key of symbols or a hex vaddr."""
        symbols = dict(symbols)
        at = self.here(4)

        def value(name):
            return symbols[name] if name in symbols else int(name, 16)

        lines, pending = [], []  # pending: (instruction index, kind)
        count = 0
        for raw in source.splitlines():
            line = raw.split("#")[0].strip()
            if not line or line.endswith(":"):
                lines.append(line)
                continue
            op, _, args = line.partition(" ")
            if op == "la":
                reg, sym = (x.strip() for x in args.split(","))
                hi, lo = hi_lo(value(sym))
                low = lo - ((lo & 0x8000) << 1)
                lines += [f"lui {reg}, {hi}", f"addiu {reg}, {reg}, {low}"]
                pending += [(count, R_HI16), (count + 1, R_LO16)]
                count += 2
                continue
            if op in ("j", "jal"):
                word = (2 if op == "j" else 3) << 26 | value(args.strip()) >> 2
                lines.append(f".word {word:#x}")
                pending.append((count, R_26))
            else:
                lines.append(line)
            count += 1
        ks = keystone.Ks(keystone.KS_ARCH_MIPS, keystone.KS_MODE_MIPS32 + keystone.KS_MODE_LITTLE_ENDIAN)
        code = bytes(ks.asm("\n".join([".set noreorder", ".set noat", *lines]), at)[0])
        if len(code) != 4 * count:
            raise ValueError(f"{len(code) // 4} instructions assembled from {count}")
        self.relocs += [(at + 4 * i, kind) for i, kind in pending]
        return self.add(code)

    def jal(self, site, target, was):
        """Retarget a jal/j that now goes to was: its relocation is already there."""
        word = self.word(site)
        assert word >> 26 in (2, 3) and (word & 0x3FFFFFF) << 2 == was, f"{site:#x}: {word:#x} does not call {was:#x}"
        self.put(site, word & 0xFC000000 | target >> 2, "call")

    def hook(self, site, target, was):
        taken = {s for s, _ in self.old_sites()}
        assert site not in taken and site + 4 not in taken, f"{site:#x} already carries a relocation"
        enter = self.entries(site + 4)
        assert not enter, f"{site + 4:#x}, inside the hook at {site:#x}, is entered from {[hex(x) for x in enter]}"
        self.put(site, 2 << 26 | target >> 2, "hook", was[0])
        self.put(site + 4, 0, "hook", was[1])
        self.relocs.append((site, R_26))

    def entries(self, at):
        """[vaddr] of what lands on the instruction at: a branch within 4 KiB, any j or jal, or a pointer."""
        out = []
        for pc in range(max(0, at - 0x1000), at + 0x1000, 4):
            word = struct.unpack_from("<I", self.old, self.off(pc))[0]
            op, rs, rt = word >> 26, word >> 21 & 31, word >> 16 & 31
            # beq bne blez bgtz and their likely forms, bltz bgez (and link), bc1f bc1t, the VFPU's bvf bvt
            if not (op in (4, 5, 6, 7, 20, 21, 22, 23) or op == 1 and rt in (0, 1, 2, 3, 16, 17, 18, 19)
                    or op in (17, 18) and rs == 8):
                continue
            if pc + 4 + (((word & 0xFFFF) ^ 0x8000) - 0x8000) * 4 == at:
                out.append(pc)
        for site, (kind, base) in self.old_sites():
            if kind == R_26:
                word = struct.unpack_from("<I", self.old, self.off(site))[0]
                if self.segs[base][1] + ((word & 0x3FFFFFF) << 2) == at:
                    out.append(site)
        out += [ref[-1] for ref in self.references().get(at, ())]
        return out

    # ---- references ----
    def old_sites(self):
        """[(site vaddr, kind, base segment)] of the original relocations."""
        if not hasattr(self, "_sites"):
            self._sites = [(self.segs[i >> 8 & 0xFF][1] + w, (i & 0xFF, i >> 16 & 0xFF))
                           for w, i in eboot_refs.relocations(self.old)]
        return self._sites

    def references(self):
        """eboot_refs.refs of the file as it was given."""
        if not hasattr(self, "_refs"):
            self._refs = eboot_refs.refs(self.old)
        return self._refs

    def groups(self):
        """{lui site: the targets its references read}."""
        shared = collections.defaultdict(set)
        for target, sites in self.references().items():
            for ref in sites:
                for lui in ref[1] if ref[0] == "code" else ():
                    shared[lui].add(target)
        return shared

    def with_neighbours(self, moved):
        """moved ({vaddr: bytes}) plus the strings that share a lui with one of them, at their present text."""
        moved, groups = dict(moved), self.groups()
        grown = True
        while grown:
            more = {t for g in groups.values() if g & moved.keys() for t in g} - moved.keys()
            for t in more:
                at = self.off(t)
                moved[t] = bytes(self.data[at:self.data.index(b"\0", at)])
            grown = bool(more)
        return moved

    def repoint(self, moves, own=()):
        """{old vaddr: new vaddr}: every reference follows, except those whose lower half is in own (point() writes
        them). A lui shared by several references needs all of them moved, to addresses with one upper half (also
        after the module is loaded at 0x08804000)."""
        refs, shared = self.references(), self.groups()
        words = {}  # {site: word}: a lui or a lower half serves several references, and is written once
        for old, new in moves.items():
            for ref in refs.get(old, ()):
                if ref[0] == "word":
                    words[ref[1]] = new
                    continue
                _, luis, low = ref
                if low in own:
                    continue
                hi, lo = hi_lo(new)
                for lui in luis:
                    group = [moves.get(t) for t in shared[lui]]
                    if None in group or len({(hi_lo(t)[0], hi_lo(t + 0x4000)[0]) for t in group}) > 1:
                        raise ValueError(f"lui at {lui:#x} is shared by {[hex(t) for t in shared[lui]]}: "
                                         "move them together")
                    words[lui] = self.word(lui) & 0xFFFF0000 | hi
                words[low] = self.word(low) & 0xFFFF0000 | lo
        for site, word in words.items():
            self.put(site, word, "string reference")

    def point(self, site, new):
        """The one reference whose lower half is at site now reads new; its luis must serve nothing else."""
        luis = next(ref[1] for found in self.references().values() for ref in found if ref[0] == "code" and ref[2] == site)
        users = [ref for found in self.references().values() for ref in found if ref[0] == "code" and set(ref[1]) & set(luis)]
        if len(users) > 1:
            raise ValueError(f"the lui of {site:#x} serves {len(users)} references")
        hi, lo = hi_lo(new)
        for lui in luis:
            self.put(lui, self.word(lui) & 0xFFFF0000 | hi, "string reference")
        self.put(site, self.word(site) & 0xFFFF0000 | lo, "string reference")

    # ---- output ----
    def build(self):
        """The grown ELF. The new bytes go in at the end of segment 0; everything after them moves by GROW, except
        .rel.text, which moves to the end of the file with the new relocations added."""
        data = self.data
        cut = self.segs[0][0] + self.segs[0][2]
        shoff, = struct.unpack_from("<I", data, 0x20)
        phoff, = struct.unpack_from("<I", data, 0x1C)
        phnum, shnum = struct.unpack_from("<H", data, 0x2C)[0], struct.unpack_from("<H", data, 0x30)[0]
        out = bytearray(data[:cut]) + self.new.ljust(GROW, b"\0") + data[cut:]

        def moved(off):
            return off + GROW if off >= cut else off

        assert phnum == 2 and phoff < cut
        off, vaddr = struct.unpack_from("<II", out, phoff + 32 + 4)
        self.header = []
        for at, new in ((0x20, struct.pack("<I", moved(shoff))),
                        (phoff + 16, struct.pack("<II", self.segs[0][2] + GROW, self.segs[0][3] + GROW)),
                        (phoff + 32 + 4, struct.pack("<II", moved(off), vaddr + GROW))):
            self.header.append((at, self.old[at:at + len(new)], new, "program header"))
            out[at:at + len(new)] = new
        rel_text = None
        for i in range(shnum):
            at = moved(shoff) + 40 * i
            kind, flags, addr, offset, size = struct.unpack_from("<5I", out, at + 4)
            if addr >= self.start:
                addr += GROW
            struct.pack_into("<II", out, at + 12, addr, moved(offset))
            if kind == eboot_refs.SHT_PSP_REL and rel_text is None:
                rel_text = (at, moved(offset), size)  # the first one, .rel.text
        at, offset, size = rel_text
        extra = b"".join(struct.pack("<II", site, kind) for site, kind in self.relocs)
        out.extend(bytes(-len(out) % 4))
        struct.pack_into("<II", out, at + 16, len(out), size + len(extra))
        # the log of the records added: (offset in the new file, bytes, writer)
        self.appended = [(len(out) + size + 8 * i, extra[8 * i:8 * i + 8], f"relocation {site:#x}")
                         for i, (site, _) in enumerate(self.relocs)]
        return bytes(out + out[offset:offset + size] + extra)
