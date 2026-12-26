"""Texts that lost their alignment: neither the left edge, the centre nor the right edge is where the original has it.

    python -X utf8 tools/debug/align.py TOUR_EN TOUR_JP [--tol 4]     folders of visit.py, the same scenes in both

Pairs the texts of a scene by the code that drew them, their line and their order, and compares the ink's edges
(tools/latinfont.py; the game's own glyphs fill their cell). Prints one line per code address and offset with an
example; a moved column (vwf.PLACES) is listed too, so read the list, it is not a gate.
"""
import ast
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import latinfont

CELLS = {0: 14, 1: 14, 2: 12, 3: 16, 4: 12}


def rows(path):
    """{(caller, y, n): (left, right, text)}: the n-th text that a call drew on a line."""
    out, count = {}, {}
    with open(path, encoding="utf-8") as f:
        for row in f:
            caller, x, y, flags, text = row.rstrip("\n").split("\t", 4)
            text = ast.literal_eval(text)
            if caller == "window" or not text.strip() or "\n" in text or min(text) < " ":
                continue
            size = int(flags, 16) >> 8 & 15
            if size not in CELLS:
                continue  # the console's own sizes, not the game's
            if any(c.isalpha() and c.isascii() for c in text):
                wide = latinfont.width(text, size)
            else:
                wide = CELLS.get(size, 14) * len(text)
            n = count[caller, y] = count.get((caller, y), -1) + 1
            out[caller, y, n] = int(x), int(x) + wide, text
    return out


def main():
    english, original = sys.argv[1:3]
    tolerance = float(sys.argv[4]) if "--tol" in sys.argv else 4
    found = {}
    for path in sorted(glob.glob(os.path.join(english, "*.txt"))):
        twin = os.path.join(original, os.path.basename(path))
        if not os.path.exists(twin):
            continue
        a, b = rows(path), rows(twin)
        for key in a.keys() & b.keys():
            (l1, r1, t1), (l2, r2, t2) = a[key], b[key]
            off = l1 - l2, (l1 + r1 - l2 - r2) / 2, r1 - r2
            if t1 != t2 and min(map(abs, off)) > tolerance:
                found.setdefault((key[0], key[1], t1, t2, off), []).append(os.path.basename(path)[:-4])
    for (caller, y, t1, t2, off), scenes in sorted(found.items()):
        print(f"{caller} y {y}: {t1!r} for {t2!r}: left {off[0]:+d}, centre {off[1]:+.1f}, right {off[2]:+d}  ({len(scenes)}: {scenes[0]})")
    print(f"{len(found)} texts share no edge with the original")


if __name__ == "__main__":
    main()
