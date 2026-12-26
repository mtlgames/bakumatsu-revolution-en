"""Text drawn as graphics: where each picture lives, and putting the English ones (gfx/*.png) into the build.

    python -X utf8 tools/gfx.py export     the Japanese originals to work/gfx/orig/<name>.png
    python -X utf8 tools/gfx.py check      every row of docs/re/graphics.md has its English, in the original's size

Library: insert(files) -> {ISO path: new bytes}, called by build.py. The pictures are drawn by tools/gfx_draw.py.
"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import enc
import gim

ROOT = Path(__file__).resolve().parents[1]
GFX = ROOT / "gfx"
DATA = "PSP_GAME/USRDIR/CDImage/data/"
PLATES = (1, 2, 3, 4, 5, 6, 7, 8, 30, 31, 32, 33, 34)
# Where the game cuts headings and button hints out of system_window.gim: two EBOOT tables of (u, v, w, h), and our
# cut-outs in their order. Hints line up from the right edge by these widths, so any width works. None: not text, kept.
HEADING_TABLE, HINT_TABLE = 0x15175C, 0x15180C
HEADINGS = {"Newsstand": (64, 112, 80, 32), "Co-op Room": (280, 144, 92, 32), "General Store": (64, 144, 100, 32),
            "Lodgings": (230, 112, 66, 32), "Storage": (64, 80, 62, 32), "Change Job": (144, 112, 86, 32),
            "Great Edo Town": (164, 144, 116, 32), "Vault": (432, 112, 46, 32), "Profile": (126, 80, 54, 32),
            "Menu": (304, 112, 128, 32)}
FIRST_HINT = 10
HINTS = {"Quit": (128, 16, 30, 16), "Back": (160, 16, 33, 16), "Page": (194, 16, 33, 16),
         "Show/Hide Window": (400, 144, 112, 16), "Fast-Forward": (64, 32, 77, 16), "Start Quest": (64, 48, 68, 16),
         "Cancel Recruiting": (134, 48, 100, 16), "Leave Room": (64, 64, 72, 16), "Menu": (138, 64, 37, 16),
         "OK": (176, 64, 23, 16), "Quantity": (192, 80, 55, 16), "Details": (186, 32, 44, 16),
         "Switch": (142, 32, 42, 16), "Lock/Unlock": (200, 64, 74, 16), "Edit": (250, 80, 28, 16),
         "Next": (280, 80, 33, 16), "Take One": (276, 64, 58, 16), "Sort": (260, 96, 30, 16),
         "Synthesize": (192, 96, 65, 16)}
HINT_ORDER = ("Quit", "Back", "Page", "Show/Hide Window", "Fast-Forward", "Start Quest", "Cancel Recruiting", "Leave Room",
              "Menu", "OK", "Quantity", "Details", "Switch", "Lock/Unlock", "Edit", None, None, "Next", "Take One", "Sort",
              "Synthesize")


def place_cutouts(elf):
    """Point the EBOOT (eboot.Eboot) at the English cut-outs."""
    for table, order, rects in ((HEADING_TABLE, tuple(HEADINGS), HEADINGS), (HINT_TABLE + 16 * FIRST_HINT, HINT_ORDER, HINTS)):
        for k, name in enumerate(order):
            for j, value in enumerate(rects.get(name, ())):
                elf.put(table + 16 * k + 4 * j, value)


def pictures():
    """{name: [(ISO path, archive entry or None, image number in the GIM)]}: one picture, all the files that hold it."""
    out = {name: [(f"{DATA}common/{name}.gim", None, 0)]
           for name in ("attention", "charamake", "info", "number", "system_window", "bg")}
    out |= {f"npcname_{n}": [(f"{DATA}npc/face/npcname_{n}.gim", None, 0)] for n in PLATES}
    out["title_shop"] = [(f"{DATA}common/title.enc", 2, 0)]
    out["title_menu"] = [(f"{DATA}common/title.enc", 3, 0)]
    return out


def quest_path(n):
    return f"{DATA}quest/quest_{n}.enc"


def to_image(data, k=0):
    img = gim.parse(data)[k]
    w, h, rows = gim.to_rgba(data, img)
    return Image.frombytes("RGBA", (w, h), b"".join(rows)).crop((0, 0, img.w, img.h))


def snap(picture, pal):
    """The picture in the palette's colours, and each pixel's error (gim.py's distance, all colours at once)."""
    pixels = np.asarray(picture.convert("RGBA"))
    colours, where = np.unique(pixels.reshape(-1, 4), axis=0, return_inverse=True)
    c, p = colours.astype(float)[:, None], np.array(pal, float)[None]
    alpha = (c[..., 3] + p[..., 3]) / 510
    far = alpha * ((c[..., :3] - p[..., :3]) ** 2).sum(-1) + 3 * (c[..., 3] - p[..., 3]) ** 2
    best = far.argmin(1)
    out = np.array(pal, "uint8")[best][where.reshape(-1)].reshape(pixels.shape)
    return out, far.min(1)[where.reshape(-1)].reshape(pixels.shape[:2])


def from_image(data, picture, k=0):
    """The GIM with its pixels replaced, in the original palette: the redraws use the originals' own colours."""
    img = gim.parse(data)[k]
    if picture.size != (img.w, img.h):
        raise ValueError(f"picture is {picture.size}, the game's is {(img.w, img.h)}")
    raw = snap(picture, gim.palette(data, img))[0].tobytes()
    out = gim.encode(data, img, [raw[y * img.w * 4:(y + 1) * img.w * 4] for y in range(img.h)], repalette=False)
    assert len(out) == len(data)
    return bytes(out)


def read(files, path, entry):
    return files[path] if entry is None else enc.unpack(files[path])[entry]


def tags(files):
    """{Japanese dungeon tag's bytes: [quest numbers]}: the 27 archives hold three different name pictures."""
    out = {}
    for n in range(1, 28):
        out.setdefault(read(files, quest_path(n), 4), []).append(n)
    return out


def all_pictures(files):
    out = pictures()
    for quests in tags(files).values():
        out[f"place_{quests[0]}"] = [(quest_path(n), 4, 0) for n in quests]
    return out


def insert(files):
    """{ISO path: bytes} of the files whose picture has an English version in gfx/."""
    changes = {}
    for name, homes in all_pictures(files).items():
        png, done = GFX / f"{name}.png", {}
        if png.exists():
            for path, entry, k in homes:
                old = read(files, path, entry)
                if old not in done:
                    done[old] = from_image(old, Image.open(png), k)
                changes.setdefault(path, {})[entry] = done[old]
    return {path: new[None] if None in new else enc.repack(files[path], new) for path, new in changes.items()}


def originals():
    sys.path.insert(0, str(ROOT))
    import build
    return {path.lstrip("/"): data for path, data in build.originals().items()}


def export(files):
    out = ROOT / "work/gfx/orig"
    out.mkdir(parents=True, exist_ok=True)
    for name, homes in all_pictures(files).items():
        path, entry, k = homes[0]
        data = read(files, path, entry)
        image = to_image(data, k)
        image.save(out / f"{name}.png")
        info = gim.parse(data)[k]
        print(name, image.size, f"format {info.fmt}", len(gim.parse(data)), "image(s),", len(homes), "file(s)")


def check(files):
    """Problems: a picture without English, one of the wrong size, or a survey row this file doesn't know."""
    bad = []
    for name, homes in all_pictures(files).items():
        path, entry, k = homes[0]
        png = GFX / f"{name}.png"
        if not png.exists():
            bad.append(f"{name}: no gfx/{name}.png")
            continue
        old, new = to_image(read(files, path, entry), k), Image.open(png).convert("RGBA")
        if new.size != old.size:
            bad.append(f"{name}: {new.size}, the game's is {old.size}")
        elif new.tobytes() == old.tobytes():
            bad.append(f"{name}: still the Japanese picture")
    survey = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8")
    rows = [r for r in survey.splitlines() if r.startswith("|") and re.search(r"\| *(redraw|keep|done)", r)]
    bad += [f"graphics.md still says redraw: {r[:60]}" for r in rows if re.search(r"\| *redraw", r)]
    return bad


def main():
    files = originals()
    if sys.argv[1:] == ["export"]:
        export(files)
        return 0
    if sys.argv[1:] == ["check"]:
        bad = check(files)
        print("\n".join(bad) or f"graphics ok: {len(all_pictures(files))} pictures")
        return 1 if bad else 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
