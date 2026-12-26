"""The room each string has on screen, from a marker tour's draw logs.

    python -X utf8 tools/debug/visit.py build/marker.iso work/qa/marker
    python -X utf8 tools/debug/measure.py work/qa/marker [ID ...]      one row per place a string is drawn, tightest first
    python -X utf8 tools/debug/measure.py --shots work/qa/marker       copy the shots docs/boxes.tsv names to docs/boxes

Row: id, pixels, size, scene, call site, x, y, what ends the room. The room runs from the string's x to the next
string on its row or, with none, to the inner edge of the window around it (the screen's edge outside any window).
A string right-aligned or centred by the game has more room than this says, and numbers after a string count as the
next string: look at the shot before trusting a tight one.
"""
import ast
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "tools"), ROOT]

EDGE = 4  # the last pixel column inside a window, counted from the x of its right corner sprites
GAP = 4  # pixels to leave before the next string on a row
SCREEN = 480
CODE = re.compile("\x1f(.)(.)(.)", re.S)


def expansions():
    """[text] behind the marker build's expansion codes, by index; and the set of all ids."""
    import extract
    import gametext
    import marker

    ids = set()

    def sub(entry):
        ids.add(entry["id"])
        return marker.text(entry)

    files, elf = extract.originals()
    return [t.decode("cp932") for t in gametext.run(files, elf, sub).long], ids


def rows(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            caller, x, y, flags, text = line.rstrip("\n").split("\t", 4)
            yield caller, int(x), int(y), int(flags, 16), ast.literal_eval(text)


def spell(text, long):
    return CODE.sub(lambda m: long[sum((ord(c) - 0x41) << 5 * (2 - i) for i, c in enumerate(m.groups()))], text)


def places(folder, long, ids):
    """[(id, pixels, size, scene, caller, x, y, why)]"""
    find = re.compile("|".join(sorted(map(re.escape, ids), key=len, reverse=True)))
    out = []
    for path in sorted(glob.glob(os.path.join(folder, "*.txt"))):
        scene = os.path.splitext(os.path.basename(path))[0]
        windows, texts = [], []
        for caller, x, y, flags, text in rows(path):
            if caller == "window":
                right, bottom = map(int, text.split())
                windows.append((x, y, right, bottom))
            else:
                box = next((w for w in reversed(windows) if w[0] <= x <= w[2] + 16 and w[1] - 8 <= y <= w[3] + 16), None)
                texts.append((caller, x, y, flags, spell(text, long), box))
        for caller, x, y, flags, text, box in texts:
            for m in find.finditer(text):
                end, why = (box[2] + EDGE, "window") if box else (SCREEN, "screen")
                for _, x2, y2, _, text2, box2 in texts:
                    if box2 == box and abs(y2 - y) < 8 and x < x2 < end + GAP:
                        end, why = x2 - GAP, f"next {text2[:20]!r}"
                out.append((m.group(), end - x, flags >> 8 & 0xF, scene, caller, x, y, why))
    return out


def save_shots(folder):
    """Copy the shots docs/boxes.tsv names into docs/boxes, in 256 colours."""
    from PIL import Image

    names = set()
    with open(os.path.join(ROOT, "docs", "boxes.tsv"), encoding="utf-8") as f:
        for line in f:
            if line.strip() and not line.startswith("#"):
                names.add(line.split("\t")[3])
    os.makedirs(os.path.join(ROOT, "docs", "boxes"), exist_ok=True)
    for name in sorted(names):
        shot = Image.open(os.path.join(folder, os.path.basename(name))).convert("RGB")
        shot.quantize(256).save(os.path.join(ROOT, name), optimize=True)
    print(f"{len(names)} shots")


def main():
    if sys.argv[1] == "--shots":
        return save_shots(sys.argv[2])
    folder, wanted = sys.argv[1], sys.argv[2:]
    found = places(folder, *expansions())
    seen = set()
    for row in sorted(found, key=lambda r: (r[0], r[1])):
        if (not wanted or any(row[0].startswith(w) for w in wanted)) and row[:3] + row[4:7] not in seen:
            seen.add(row[:3] + row[4:7])
            print(*row, sep="\t")


if __name__ == "__main__":
    main()
