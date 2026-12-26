"""Build build/bakumatsu_en.iso from the original dump.

    python -X utf8 build.py [--identity | --marker | --stress] [--set ID=TEXT ...] [--out FILE]

Checks the dump against rom.sha1, then patches changed files into a copy of the ISO: the English of script/*.json
(Japanese where it is still empty), the font and its hooks (tools/vwf.py), in a signed EBOOT.
--identity writes build/identity.iso: every .enc archive unpacked and repacked, every game file put back.
It exits 1 unless the result is byte-identical to the dump.
--marker writes build/marker.iso: every string is its own id plus filler (tools/marker.py).
--stress writes build/stress.iso: every string fills its box to the limit in docs/boxes.tsv.
--set replaces single strings in any of these builds ([n] = line break), --out writes the image elsewhere.
"""
import argparse
import filecmp
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import check_rom
import enc
import iso9660

ISO = ROOT / "rom" / "Bakumatsu Revolution.iso"
OUT = ROOT / "build" / "bakumatsu_en.iso"


def english():
    """{id: English} of every translated string."""
    out = {}
    for path in sorted((ROOT / "script").rglob("*.json")):
        out.update((e["id"], e["en"]) for e in json.loads(path.read_text(encoding="utf-8")) if e["en"])
    return out


def sign(elf):
    """A ~PSP EBOOT of a plain ELF, checked by decrypting it again."""
    import extract
    import pyeboot

    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp, "eboot.elf"), Path(tmp, "EBOOT.BIN")
        src.write_bytes(elf)
        with extract.quiet():
            pyeboot.sign(str(src), str(dst), "1")
        signed = dst.read_bytes()
    back = extract.decrypt(signed)
    if back[:len(elf)] != elf or any(back[len(elf):]):
        sys.exit("the signed EBOOT does not decrypt to the patched one")
    return signed


def collect(sub, writes=None, appended=None):
    """{ISO path: new bytes} with every string passed through sub(entry). writes: a list that gets every write into
    the original program bytes, as (offset, original, new, writer). appended: a list that gets every relocation
    record added to the program, as (offset, bytes, writer)."""
    import eboot
    import extract
    import gametext
    import gfx
    import vwf

    files, elf = extract.originals()
    r = gametext.run(files, elf, sub)
    patched = eboot.Eboot(r.out.pop(gametext.EBOOT))
    vwf.install(patched, r.long, r.moved, r.split)
    gfx.place_cutouts(patched)
    out = {path: data for path, data in r.out.items() if data != files[path]}
    out |= gfx.insert({**files, **out})
    out[gametext.EBOOT] = sign(patched.build())
    if writes is not None:
        writes += r.writes + patched.writes + patched.header
    if appended is not None:
        appended += patched.appended
    return out


def originals():
    """Every game file (system updater excluded) with its unmodified bytes."""
    files = {}
    with open(ISO, "rb") as f:
        for path, lba, size, _ in iso9660.listing(f):
            if "/UPDATE/" not in path:
                f.seek(lba * 2048)
                files[path] = f.read(size)
    return files


def identity():
    """The no-edit build's files: the originals, with each archive taken apart and packed again."""
    return {path: enc.repack(data) if path.endswith(".enc") else data for path, data in originals().items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true")
    ap.add_argument("--marker", action="store_true")
    ap.add_argument("--stress", action="store_true")
    ap.add_argument("--set", action="append", default=[], metavar="ID=TEXT")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    check_rom.check()
    mode = next((m for m in ("identity", "marker", "stress") if getattr(a, m)), None)
    out = a.out or OUT.with_name(f"{mode}.iso" if mode else OUT.name)
    out = Path(os.path.abspath(out))
    out.parent.mkdir(parents=True, exist_ok=True)
    if a.identity:
        files = identity()
    else:
        import marker

        texts = {} if a.marker or a.stress else english()
        fill = marker.text if a.marker else marker.stress() if a.stress else lambda e: texts.get(e["id"], e["jp"])
        chosen = dict(s.split("=", 1) for s in a.set)
        seen = set()

        def sub(entry):
            i = entry["id"]
            seen.add(i)
            if i in chosen:
                return chosen[i]
            return fill(entry)

        files = collect(sub)
        if chosen.keys() - seen:
            sys.exit(f"no such string: {sorted(chosen.keys() - seen)}")
    iso9660.patch(str(ISO), str(out), files)
    print(f"built {os.path.relpath(out, ROOT)}")
    if a.identity:
        if not filecmp.cmp(ISO, out, shallow=False):
            sys.exit(f"{out.name} differs from the dump")
        print("byte-identical to the dump")


if __name__ == "__main__":
    main()
