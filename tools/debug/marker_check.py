"""Phase 5's check: every string has a measured box, the font draws every character, and the marker build shows string
ids, and nothing but them, in every scene.

    python -X utf8 tools/debug/marker_check.py [--logs FOLDER]     --logs: read a finished tour's draw logs, run nothing

Runs tools/fit.py --boxes, torture.py, a marker build and its tour (visit.py). Then reads the draw logs: no Japanese
but the hero's own name, no stray bytes, every text on the screen, and every group of docs/boxes.tsv seen.
"""
import glob
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "work", "qa", "marker")
HERO = "あああ"
JAPANESE = re.compile(r"[぀-ヿ一-鿿]")
# groups no scene shows, measured with another text in the same place: a dash for the ailments, an empty room for the
# room names. The keyboard is the console's own; enemy names are only part of dungeon messages. Recipe scrolls are
# listed in the storage and bag columns like any item (their own group only has a wider budget), and no scene holds one.
UNSEEN = {"ailment", "room_name", "keyboard", "enemy_name", "item_scroll"}


def run(*cmd):
    print("+", " ".join(cmd), flush=True)
    if subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT).returncode:
        sys.exit(f"failed: {' '.join(cmd)}")


def problems(folder):
    import fit
    import measure

    long, ids = measure.expansions()
    out, drawn = [], []
    for path in sorted(glob.glob(os.path.join(folder, "*.txt"))):
        name = os.path.basename(path)[:-4]
        for row in measure.rows(path):
            if row[0] == "window":
                continue
            raw, x = row[4], row[1]
            text = measure.spell(raw, long)
            drawn.append(text)
            if JAPANESE.search(text.replace(HERO, "")):
                out.append(f"{name}: Japanese: {text}")
            if any(ord(c) < 0x20 and c != "\n" or c == "\ufffd" for c in re.sub("\x01.", "", text, flags=re.S)):
                out.append(f"{name}: stray bytes: {raw!r}")
            if not -14 <= x < 480:  # the game itself draws the sell list's count at -14
                out.append(f"{name}: off the screen at x {x}: {text}")
    text = "\n".join(drawn)
    seen = {i for i in ids if re.search(rf"{re.escape(i)}(?![0-9a-z])", text)}
    groups = {}
    for id_, group, _ in fit.strings():
        groups[group] = groups.get(group, False) or id_ in seen
    out += [f"no string of group {g} was drawn" for g, shown in groups.items() if not shown and g not in UNSEEN]
    print(f"marker: {len(drawn)} texts drawn, {len(seen)} different ids, {sum(groups.values())} of {len(groups)} groups")
    return out


def main():
    folder = OUT
    if "--logs" in sys.argv:
        folder = sys.argv[sys.argv.index("--logs") + 1]
    else:
        run("tools/fit.py", "--boxes")
        run("tools/debug/torture.py")
        run("build.py", "--marker")
        for old in glob.glob(os.path.join(OUT, "*.txt")):
            os.remove(old)
        run("tools/debug/visit.py", os.path.join("build", "marker.iso"), OUT)
    bad = problems(folder)
    print("\n".join(bad))
    print(f"marker check: {len(bad)} problems")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
