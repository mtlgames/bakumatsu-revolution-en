"""Centred boxes: every popup and system notice of a forced.py run sits in the middle of its window.

    python -X utf8 tools/debug/centre.py FORCEDIR [--tol 3]

Those windows are centred on the screen and as wide as their text plus a margin, so the ink of a text has to be as far
from the left as from the right of the screen's middle. The rectangle comes from the draw log (first pixel of the text,
its lines), the measuring from the skill's inkbox.py. Lines are flush left on purpose: the widest one counts. Exit 1 if
a text is off-centre, or if none was found.
"""
import ast
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warp  # noqa: F401  (puts the skill's scripts on the path)

import inkbox

POPUP_CALLERS = ("0456b0", "0462d0", "0306")  # the calls that draw a popup's or a notice's text
MIDDLE, LINE, SPACE = 240, 19, 4
WHITE = (255, 255, 255)


def rect(path):
    """(the box around the popup text of a shot's log, symmetric around the screen's middle; whether a blank ends its
    widest line: eb_159b14 keeps the original's, which shifts it by half its width); None without a popup."""
    with open(path, encoding="utf-8") as f:
        for row in f:
            caller, x, y, _, text = row.rstrip("\n").split("\t", 4)
            if caller.startswith(POPUP_CALLERS):
                left, lines = int(x) - 8, ast.literal_eval(text).rstrip("\n").split("\n")
                box = left, int(y), 2 * (MIDDLE - left), LINE * len(lines) - 3
                return box, max(lines, key=len).endswith(" ")
    return None


def main():
    folder = sys.argv[1]
    tol = int(sys.argv[sys.argv.index("--tol") + 1]) if "--tol" in sys.argv else 3
    seen, bad = 0, 0
    for log in sorted(glob.glob(os.path.join(folder, "popups", "*.txt")) + glob.glob(os.path.join(folder, "notices_*", "*.txt"))):
        drawn = rect(log)
        if drawn is None:
            print(f"{log}: no popup text in the log")
            bad += 1
            continue
        box, blank = drawn
        *_, bpp, rows = inkbox.read_png(log[:-4] + ".png")
        found = inkbox.margins(rows, bpp, box, diff=90, ink=WHITE)
        seen += 1
        if found is None or abs(found[0] - found[1]) > tol + SPACE * blank:
            print(f"{log}: {box} margins {found}")
            bad += 1
    print(f"{seen} popup texts measured, {bad} off-centre or not found")
    sys.exit(1 if bad or not seen else 0)


if __name__ == "__main__":
    main()
