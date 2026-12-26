"""Write every string of the game to script/*.json, keeping the English already there.

    python -X utf8 tools/extract.py             write script/
    python -X utf8 tools/extract.py --check     phase 4: require the dump, then run tests/test_extract.py

One entry per string: id, box (its column or window), speaker (event pages), size (bytes its field holds),
jp, en. Line breaks are [n].
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pyeboot

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import check_rom  # noqa: E402
import gametext  # noqa: E402

SCRIPT = ROOT / "script"


@contextlib.contextmanager
def quiet():
    """pyeboot prints from C: park fd 1 while it runs."""
    sys.stdout.flush()
    saved = os.dup(1)
    with open(os.devnull, "w") as null:
        os.dup2(null.fileno(), 1)
    try:
        yield
    finally:
        os.dup2(saved, 1)
        os.close(saved)


def decrypt(blob):
    """The plain ELF of a ~PSP EBOOT (pyeboot takes paths)."""
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp, "EBOOT.BIN"), Path(tmp, "eboot.elf")
        src.write_bytes(blob)
        with quiet():
            pyeboot.decrypt(str(src), str(dst))
        return dst.read_bytes()


def originals():
    """(the dump's files without leading slashes, its plain EBOOT)."""
    files = {path.lstrip("/"): data for path, data in build.originals().items()}
    return files, decrypt(files[gametext.EBOOT])


def documents(entries):
    """{script file name: its JSON text}, each entry's English taken from the file already there."""
    groups = {}
    for e in entries.values():
        groups.setdefault(e["file"], []).append(e)
    out = {}
    for name, group in groups.items():
        path = SCRIPT / f"{name}.json"
        old = {e["id"]: e for e in json.loads(path.read_text(encoding="utf-8"))} if path.exists() else {}
        rows = []
        for e in group:
            row = {k: v for k, v in e.items() if k != "file"}
            row["en"] = old.get(e["id"], {}).get("en", "")
            rows.append(row)
        buf = io.StringIO()
        json.dump(rows, buf, ensure_ascii=False, indent=1)
        out[name] = buf.getvalue() + "\n"
    return out


def main():
    check_rom.check()
    if "--check" in sys.argv[1:]:
        cmd = [sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_extract.py"]
        sys.exit(subprocess.run(cmd, cwd=ROOT).returncode)
    files, elf = originals()
    entries = gametext.run(files, elf).entries
    for name, text in documents(entries).items():
        path = SCRIPT / f"{name}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    counts = {}
    for e in entries.values():
        counts[e["box"]] = counts.get(e["box"], 0) + 1
    print(f"{len(entries)} strings in {SCRIPT.name}/:", ", ".join(f"{k} {v}" for k, v in counts.items()))


if __name__ == "__main__":
    main()
