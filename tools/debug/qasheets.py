"""Contact sheets for the visual review, from the shots of visit.py and forced.py.

    python -X utf8 tools/debug/qasheets.py TOURDIR FORCEDIR OUTDIR

OUTDIR/<scene>/<scene>_N.png, every tile with its shot's name above it. Same names and tiles for the English and the
Japanese tours, so qa_gate.py and vqa.py pair them. Event scenes come from FORCEDIR only (every page, not just the
first).
"""
import glob
import os
import shutil
import sys

from PIL import Image, ImageDraw

FULL = (0, 0, 480, 272)
CAPTION = 14
# job prefix: (crop x, y, w, h; zoom; columns; tiles on a sheet)
LAYOUT = {
    "event_": ((0, 160, 480, 112), 2, 1, 6),
    "items_": ((302, 80, 170, 114), 2, 2, 8), "gear_": ((302, 80, 170, 114), 2, 2, 8),
    "stats_": ((302, 80, 170, 114), 2, 2, 8), "power_": ((302, 80, 170, 114), 2, 2, 8),
    "skills": ((155, 38, 240, 148), 2, 2, 10), "quests": ((14, 38, 450, 208), 2, 1, 4),
    "pics_labels": (FULL, 2, 1, 2), "pics_": (FULL, 2, 1, 4), "swap_": (FULL, 2, 1, 3), "stress_": (FULL, 2, 1, 1), "popups": ((14, 38, 452, 190), 2, 1, 4),
    "notices": ((14, 38, 452, 190), 2, 1, 4), "boxed": ((70, 90, 340, 90), 2, 1, 8), "log": ((80, 195, 340, 62), 2, 1, 12),
}
LISTS = ("items_", "gear_", "stats_", "power_")  # these also get the shop's list on every sheet
LIST_CROP = (14, 80, 285, 172)


def tile(path, crop, zoom, name):
    x, y, w, h = crop
    shot = Image.open(path).convert("RGB").crop((x, y, x + w, y + h)).resize((w * zoom, h * zoom), Image.NEAREST)
    out = Image.new("RGB", (w * zoom, h * zoom + CAPTION), "black")
    out.paste(shot, (0, CAPTION))
    ImageDraw.Draw(out).text((2, 1), name, fill="white")
    return out


def grid(tiles, columns):
    w, h = tiles[0].size
    rows = -(-len(tiles) // columns)
    out = Image.new("RGB", (columns * (w + 6) - 6, rows * h), "black")
    for i, t in enumerate(tiles):
        out.paste(t, (i % columns * (w + 6), i // columns * h))
    return out


def stack(top, bottom):
    out = Image.new("RGB", (max(top.width, bottom.width), top.height + bottom.height), "black")
    out.paste(top, (0, 0))
    out.paste(bottom, (0, top.height))
    return out


def stem(path):
    return os.path.splitext(os.path.basename(path))[0]


def main():
    tour, force, out = sys.argv[1:4]
    shutil.rmtree(out, ignore_errors=True)
    made = 0

    def save(image, scene, n):
        nonlocal made
        os.makedirs(os.path.join(out, scene), exist_ok=True)
        image.save(os.path.join(out, scene, f"{scene}_{n}.png"))
        made += 1

    for path in sorted(glob.glob(os.path.join(tour, "*.png"))):
        if not stem(path).startswith("event_"):
            save(tile(path, FULL, 2, stem(path)), stem(path), 1)
    for folder in sorted(glob.glob(os.path.join(force, "*", ""))):
        job = os.path.basename(os.path.dirname(folder))
        kind = next(k for k in LAYOUT if job.startswith(k))
        crop, zoom, columns, count = LAYOUT[kind]
        shots = sorted(p for p in glob.glob(os.path.join(folder, "*.png")))
        for n, i in enumerate(range(0, len(shots), count), 1):
            part = shots[i:i + count]
            sheet = grid([tile(p, crop, zoom, stem(p)) for p in part], columns)
            if kind in LISTS:
                sheet = stack(tile(part[0], LIST_CROP, 2, f"{stem(part[0])}: the list"), sheet)
            save(sheet, job, n)
    print(f"{made} sheets in {out}")


if __name__ == "__main__":
    main()
