"""The EBOOT's imports and call sites, in one pass over the code.

    python -X utf8 tools/imports.py [LIB-SUBSTRING]      imported functions, stub addresses, who calls them
    python -X utf8 tools/imports.py callers ADDR ...     jal/j sites of any function, with the calling function
"""
import collections
import struct
import sys

from eboot_refs import segments, to_off
from mipsdis import TEXT_END, e, func_bounds

FONT_NIDS = {
    0x67F17ED7: "sceFontNewLib", 0x574B6FBC: "sceFontDoneLib", 0x48293280: "sceFontSetResolution",
    0x27F6E642: "sceFontGetNumFontList", 0xBC75D85B: "sceFontGetFontList", 0x099EF33C: "sceFontFindOptimumFont",
    0x681E61A7: "sceFontFindFont", 0x2F67356A: "sceFontCalcMemorySize", 0x5333322D: "sceFontGetFontInfoByIndexNumber",
    0xA834319D: "sceFontOpen", 0x57FCB733: "sceFontOpenUserFile", 0xBB8E7FE6: "sceFontOpenUserMemory",
    0x3AEA8CB6: "sceFontClose", 0x0DA7535E: "sceFontGetFontInfo", 0xDCC80C2F: "sceFontGetCharInfo",
    0xAA3DE7B5: "sceFontGetShadowInfo", 0x5C3E4A9E: "sceFontGetCharImageRect",
    0x48B06520: "sceFontGetShadowImageRect", 0x980F4895: "sceFontGetCharGlyphImage",
    0xCA1E6945: "sceFontGetCharGlyphImage_Clip", 0x74B21701: "sceFontPixelToPointH",
    0xF8F0752E: "sceFontPixelToPointV", 0x3C4B7E82: "sceFontPointToPixelH", 0x472694CD: "sceFontPointToPixelV",
    0xEE232411: "sceFontSetAltCharacterCode", 0x02D7F94B: "sceFontFlush",
}


def imports():
    """[(library, nid, stub vaddr)]."""
    segs = segments(e)
    mod = struct.unpack_from("<I", e, struct.unpack_from("<I", e, 0x1C)[0] + 12)[0] & 0x7FFFFFFF  # paddr: module info
    start, end = struct.unpack_from("<II", e, mod + 44)
    out, p = [], start
    while p < end:
        name, _, _, size, nvar, nfunc, nids, stubs = struct.unpack_from("<IHHBBHII", e, to_off(segs, p))
        o = to_off(segs, name)
        lib = e[o:e.index(b"\0", o)].decode()
        for i in range(nfunc):
            out.append((lib, struct.unpack_from("<I", e, to_off(segs, nids + 4 * i))[0], stubs + 8 * i))
        p += size * 4
    return out


def call_sites():
    """{target vaddr: [jal/j sites]} in one pass over the code."""
    out = collections.defaultdict(list)
    words = struct.unpack_from(f"<{TEXT_END // 4}I", e, to_off(segments(e), 0))
    for i, w in enumerate(words):
        if w >> 26 in (2, 3):
            out[(w & 0x3FFFFFF) << 2].append(4 * i)
    return out


if __name__ == "__main__":
    sites = call_sites()
    if sys.argv[1:2] == ["callers"]:
        for a in sys.argv[2:]:
            found = sites[int(a, 16)]
            print(f"{a}:", " ".join(f"{c:x}(in {func_bounds(c)[0]:x})" for c in found))
        sys.exit()
    for lib, nid, stub in imports():
        if len(sys.argv) < 2 or sys.argv[1].lower() in lib.lower():
            print(f"{stub:06x} {lib} {nid:08X} {FONT_NIDS.get(nid, '')}", [f"{c:x}" for c in sites[stub]])
