"""Build build/bakumatsu_en.iso from the original dump.

    python -X utf8 build.py [--identity]

Checks the dump against rom.sha1, then patches changed files into a copy of the ISO. collect() returns
{ISO path without leading slash: new bytes}; it is empty until the insert phases fill it in.
--identity writes build/identity.iso by replacing every game file with its own bytes.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import check_rom
import iso9660

ISO = ROOT / "rom" / "Bakumatsu Revolution.iso"
OUT = ROOT / "build" / "bakumatsu_en.iso"


def collect():
    """Changed files of the English build."""
    return {}


def originals():
    """Every game file (system updater excluded) with its unmodified bytes."""
    files = {}
    with open(ISO, "rb") as f:
        for path, lba, size, _ in iso9660.listing(f):
            if "/UPDATE/" not in path:
                f.seek(lba * 2048)
                files[path] = f.read(size)
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true")
    a = ap.parse_args()
    check_rom.check()
    out = OUT.with_name("identity.iso") if a.identity else OUT
    out.parent.mkdir(exist_ok=True)
    iso9660.patch(str(ISO), str(out), originals() if a.identity else collect())
    print(f"built {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
