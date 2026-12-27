"""The English of every picture: DRAW = {picture name: function(the Japanese picture) -> the English one}.

Used by gfx_draw.py. Cut-outs are what the game takes from each picture (tools/debug/spritelog.py); the two tables of
system_window.gim are ours (gfx.HEADINGS, gfx.HINTS), written into the EBOOT by gfx.place_cutouts().
"""
import numpy as np
from PIL import Image, ImageFilter

import gfx
from gfx_draw import BRUSH, SANS, SCALE, art, grow, label, mask, reduced

BROWN, CREAM, DARK = (86, 38, 3, 255), (254, 240, 214, 255), (39, 23, 13, 255)
HEADING = [(2.9, DARK, (0, 0)), (1.8, CREAM, (0, 0)), (0.3, BROWN, (0, 0))]
PAPER = [(2.1, (210, 183, 153, 150), (0.5, 0.7)), (1.7, CREAM, (0, 0)), (0.3, BROWN, (0, 0))]
HINT = [(1.3, (0, 0, 0, 255), (0, 0)), (0, (255, 255, 255, 255), (0, 0))]
LINE = "Hg"  # one line's height: labels side by side share a baseline


# --- taking the Japanese out of painted places -----------------------------------------------------------------------

def spread(m, n):
    for _ in range(n):
        g = m.copy()
        g[1:] |= m[:-1]
        g[:-1] |= m[1:]
        g[:, 1:] |= m[:, :-1]
        g[:, :-1] |= m[:, 1:]
        m = g
    return m


def heal(image, box, bad, margin=1, smooth=60):
    """Inside box (x, y, w, h) repaint the pixels bad(r, g, b, a) picks, and margin around them, from what surrounds them."""
    x, y, w, h = box
    a = np.asarray(image.convert("RGBA")).astype(float).copy()
    part = a[y:y + h, x:x + w]
    hole = spread(bad(*(part[..., i] for i in range(4))), margin)
    known = ~hole
    if not known.any():
        raise ValueError(f"nothing left to repaint {box} from")
    cur = np.where(known[..., None], part, 0)

    def around(v):
        p = np.pad(v, ((1, 1), (1, 1)) + ((0, 0),) * (v.ndim - 2), mode="constant")
        return p[2:, 1:-1] + p[:-2, 1:-1] + p[1:-1, 2:] + p[1:-1, :-2]

    while not known.all():
        n = around(known.astype(float))
        new = ~known & (n > 0)
        cur[new] = around(cur * known[..., None])[new] / n[new][:, None]
        known = known | new
    ones = np.ones(hole.shape)
    for _ in range(smooth):
        cur[hole] = (around(cur) / around(ones)[..., None])[hole]
    a[y:y + h, x:x + w] = cur
    return Image.fromarray(a.round().clip(0, 255).astype("uint8"), "RGBA")


def fill_ellipse(image, box, colour):
    """A flat, soft-edged ellipse over the ink of a stamp."""
    x, y, w, h = box
    from PIL import ImageDraw
    m = Image.new("L", (w * 4, h * 4))
    ImageDraw.Draw(m).ellipse((0, 0, w * 4 - 1, h * 4 - 1), fill=255)
    patch = Image.new("RGBA", (w, h), colour)
    patch.putalpha(m.resize((w, h), Image.LANCZOS))
    image.alpha_composite(patch, (x, y))


def write(image, box, text, layers, **kw):
    """label() on painted ground: nothing is cleared first."""
    layer = Image.new("RGBA", image.size)
    size = label(layer, box, text, layers, **kw)
    image.alpha_composite(layer)
    return size


def on_quad(image, quad, text, colour, size, name=BRUSH, blur=0.25):
    """Text painted onto a slanted board: quad = where its top left, top right, bottom right, bottom left go."""
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = [(px * SCALE, py * SCALE) for px, py in quad]
    ink = mask(text, name, size)
    w, h = ink.size
    rows = []
    for (u, v), (px, py) in zip(((0, 0), (w, 0), (w, h), (0, h)), ((ax, ay), (bx, by), (cx, cy), (dx, dy))):
        rows += [[px, py, 1, 0, 0, 0, -u * px, -u * py], [0, 0, 0, px, py, 1, -v * px, -v * py]]
    c = np.linalg.solve(np.array(rows, float), np.array([0, 0, w, 0, w, h, 0, h], float))
    big = ink.transform((image.width * SCALE, image.height * SCALE), Image.PERSPECTIVE, tuple(c), Image.BICUBIC)
    m = big.filter(ImageFilter.GaussianBlur(blur * SCALE)).resize(image.size, Image.LANCZOS)
    paint = Image.new("RGBA", image.size, colour[:3] + (255,))
    paint.putalpha(m.point(lambda v: v * colour[3] // 255))
    image.alpha_composite(paint)


# --- the pictures ----------------------------------------------------------------------------------------------------

def system_window(im):
    old = im.copy()
    for box in ((64, 80, 128, 32), (64, 112, 240, 32), (64, 144, 448, 32),                  # headings
                (128, 16, 106, 16), (64, 32, 176, 16), (64, 48, 192, 16), (64, 64, 304, 16),  # hints
                (192, 80, 144, 16), (192, 96, 192, 16)):
        im.paste((0, 0, 0, 0), (box[0], box[1], box[0] + box[2], box[1] + box[3]))
    for text, box in gfx.HEADINGS.items():
        if text != "Menu":
            label(im, box, text, HEADING, size=17, squeeze=0.94, line=LINE)
    for text, box in list(gfx.HINTS.items()) + [("Remove", (292, 96, 50, 16))]:
        label(im, box, text, HINT, name=SANS, size=11, weight=650, squeeze=1, align="l", line=LINE)
    # Menu: the bar behind it (rows 123-136) is the same from top to bottom, its ends mirror each other, its middle is even
    x, y, w, h = gfx.HEADINGS["Menu"]
    im.paste((0, 0, 0, 0), (x, y, x + w, y + h))
    for c in range(w):
        end = min(c, w - 1 - c)
        im.paste(old.getpixel((x + w - 1 - end, 133)) if end < 34 else (218, 132, 70, 255), (x + c, 125, x + c + 1, 135))
        for r in (123, 124, 135, 136):
            im.putpixel((x + c, r), old.getpixel((x + min(end, 20), r)))
    write(im, (x, y, w, h), "Menu", [(1.7, (86, 38, 3, 255), (0, 0)), (0.2, ((255, 252, 220, 255), (255, 214, 110, 255)), (0, 0))],
          size=18, dy=1)
    # status bar: the ground behind the two labels is even along x
    for x0, x1, y0, y1, text, colour in ((200, 230, 193, 205, "HP", (255, 205, 90, 255)), (209, 230, 205, 215, "SP", (60, 232, 240, 255))):
        for r in range(y0, y1):
            im.paste(old.getpixel((x0 - 2, r)), (x0, r, x1, r + 1))
        write(im, (x0, y0 - 1, x1 - x0 - 5, 14), text, [(1.2, DARK, (0, 0)), (0.2, colour, (0, 0))], size=11, align="r")
    # floor badge: its right half is the mirrored left half
    for r in range(119, 143):
        for c in range(43, 64):
            im.putpixel((c, r), old.getpixel((73 - c, r)))
    # "Floor" under the number (the HUD draws it at rows 122-138): the badge is widest in the middle, so it sits just below
    write(im, (16, 139, 32, 13), "Floor", [(1.4, DARK, (0, 0)), (0, ((255, 222, 90, 255), (255, 170, 40, 255)), (0, 0))],
          size=11.5, squeeze=0.85)
    return im


def charamake(im):
    for box, text in (((64, 176, 144, 32), "Create Hero"), ((208, 176, 96, 32), "Friends List"),
                      ((304, 176, 144, 32), "Profile"), ((352, 224, 80, 32), "Dojo")):
        label(im, box, text, PAPER, size=19, squeeze=0.9)
    label(im, (401, 208, 46, 18), "Friendship", [(0.15, (112, 26, 18, 255), (0, 0))], size=12, squeeze=0.85, clear=(400, 208, 48, 18))
    ink = [(1.0, (255, 240, 225, 255), (0, 0)), (0, (96, 16, 8, 255), (0, 0))]
    a = np.asarray(im).copy()
    for box in ((14, 280, 48, 330), (80, 282, 110, 327)):  # dark strokes with a pale rim go, the red and gold frame stays
        part = a[box[1]:box[3], box[0]:box[2]]
        part[(part[..., 2] > 130) | (part[..., 0] < 200)] = 0
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    a[((xx - 160) / 20.5) ** 2 + ((yy - 302) / 25) ** 2 < 1] = 0  # the third stamp's words have the frame's own colours
    im = Image.fromarray(a, "RGBA")
    write(im, (13, 283, 38, 44), "Sorta\nPals", ink, size=15, spacing=-4)
    write(im, (75, 285, 44, 40), "Hunting\nBuddies", ink, size=12.5, spacing=-3)
    write(im, (137, 279, 46, 48), "True\nFriend\nLevel", [(1.0, (255, 226, 60, 255), (0, 0)), (0, (222, 34, 10, 255), (0, 0))],
          size=13, spacing=-4)
    im.paste((0, 0, 0, 0), (211, 292, 238, 317))
    write(im, (208, 290, 34, 28), "Seal", [(0, (190, 74, 42, 255), (0, 0))], size=14)
    return im


def info(im):
    label(im, (0, 64, 144, 48), "Quest\nComplete", [(2.2, (1, 1, 1, 255), (0, 0)),
                                                  (0, ((255, 232, 130, 255), (253, 160, 50, 255)), (0, 0))],
          size=21, spacing=-9)
    label(im, (80, 224, gfx.FLOOR_LABEL_W, 32), "Floor", [(0, (255, 255, 255, 255), (0, 0))], size=30, align="r",
          squeeze=0.95)
    done = [(1.3, (255, 255, 255, 255), (0, 0)), (0, (10, 8, 8, 255), (0, 0))]
    fill_ellipse(im, (177, 3, 29, 21), (255, 152, 58, 255))
    write(im, (177, 2, 30, 22), "Done", done, size=12)
    fill_ellipse(im, (213, 3, 35, 25), (255, 152, 58, 255))
    write(im, (213, 3, 37, 25), "Done", done, size=15)
    fill_ellipse(im, (211, 228, 29, 21), (128, 128, 128, 255))
    write(im, (210, 227, 31, 22), "Done", [(1.3, (206, 206, 206, 255), (0, 0)), (0, (24, 24, 24, 255), (0, 0))], size=12)

    a = np.asarray(im).copy()
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    a[abs(xx - 184.3) + abs(yy - 212.8) < 16] = (238, 74, 18, 255)
    im = Image.fromarray(a, "RGBA")
    write(im, (163, 201, 43, 24), "Time", done, size=14)
    return im


def number(im):
    """頁, the counter word after a page number: English writes just 1 / 2."""
    im.paste((0, 0, 0, 0), (144, 160, 160, 176))
    return im


PLATES = {1: "Takamori Saigo", 2: "Kogoro Katsura", 3: "Soji Okita", 4: "Ryoma Sakamoto", 5: "Isami Kondo",
          6: "Toshizo Hijikata", 7: "Perry", 8: "Shinpachi Nagakura", 30: "Newsman", 31: "Tsun", 32: "Everyone",
          33: "Tatewaki Komatsu", 34: "???"}


def plate(text):
    def draw(im):
        box = (13, 3, 104, 27)  # the badge under it narrows to both sides
        label(im, box, text, [(1.6, (255, 255, 255, 255), (0, 0)), (0.2, (0, 0, 0, 255), (0, 0))], size=14.5,
              squeeze=0.92, clear=(0, 0, 128, 32), line=LINE)
        return im
    return draw


def place(tag, banner):
    def draw(im):
        label(im, (160, 64, 96, 32), tag, HEADING, size=16.5, squeeze=0.95, spacing=-5)
        label(im, (6, 240, 244, 48), banner, [(0.2, (255, 255, 255, 255), (0, 0))], size=34, squeeze=0.95, clear=(0, 240, 256, 48))
        return im
    return draw


def title_menu(im):
    picked = [(2.4, (228, 213, 179, 110), (0, 0)), (1.5, (255, 242, 222, 255), (0, 0)), (0, (63, 40, 16, 255), (0, 0))]
    plain = [(0.8, (250, 247, 240, 90), (0, 0)), (0, (255, 255, 255, 255), (0, 0))]
    label(im, (256, 178, 240, 30), "Press the START Button", picked, size=19)
    for y, text in ((208, "New Game"), (240, "Continue")):
        # centred on row 17.5 of the cell, like the original, so the text sits in the middle of the selection bar;
        # no line=LINE: neither label has a descender, and room for one would lift both
        for x, layers in ((304, plain), (400, picked)):
            label(im, (x, y + 4, 96, 28), text, layers, size=19, squeeze=0.95, clear=(x, y, 96, 32))
    return im


NOTICE = [(20, "About Storage Media", True), (40, "You need storage media to play this game.", False),
          (60, "If you remove or swap the storage media", False), (80, "after the game has started,", False),
          (100, "you may not be able to continue playing.", False), (135, "About Autosave", True),
          (156, "This game has an autosave feature.", False), (176, "While it saves, the Memory Stick™", False),
          (196, "access indicator blinks.", False), (216, "Do not remove the storage media", False),
          (236, "or turn off the system during this time.", False)]


def attention(im):
    ring = im.crop((169, 246, 188, 267))
    ink = lambda r, g, b, a: (b > 105) | (r < 165) | ((g < 118) & (r > 150))
    a = np.asarray(im).astype(float)
    words = np.zeros(a.shape[:2], bool)
    words[8:268, 48:432] = spread(ink(*(a[8:268, 48:432, i] for i in range(4))), 3)
    # the hexagons are left-right mirrored and repeat every 240 px: borrow the clean twin of each hidden pixel
    tint = np.array([np.median(a[y, :480][~words[y, :480]], 0) for y in range(272)])[:, None]
    a, hidden = a - tint, words.copy()
    for twin in (lambda v: v[:, 479::-1], lambda v: np.roll(v[:, :480], 240, 1), lambda v: np.roll(v[:, 479::-1], 240, 1)):
        ok = hidden[:, :480] & ~twin(words)
        a[:, :480][ok] = twin(a)[ok]
        hidden[:, :480] &= ~ok
    im = Image.fromarray((a + tint).round().clip(0, 255).astype("uint8"), "RGBA")
    im = heal(im, (45, 5, 390, 263), lambda *_: hidden[5:268, 45:435], margin=1, smooth=20)
    for y, text, head in NOTICE:
        write(im, (20, y - 11, 440, 22), text, [(1.4, (74, 36, 6, 255), (0, 0)), (0, (255, 86, 80, 255) if head else (255, 255, 255, 255), (0, 0))],
              name=SANS, size=14 if head else 13, weight=700, squeeze=1, line=LINE)
    parts = [("Press", 0), (None, 0), ("to continue.", 0)]
    white = [(1.4, (74, 36, 6, 255), (0, 0)), (0, (255, 255, 255, 255), (0, 0))]
    tiles = [ring if t is None else tile(t, white) for t, _ in parts]
    x = 240 - (sum(t.width for t in tiles) + 6) // 2
    for t in tiles:
        im.alpha_composite(t, (x, 256 - t.height // 2 + (0 if t is ring else 1)))
        x += t.width + 3
    return im


def tile(text, layers, size=13):
    """A line of its own, baseline kept by drawing a tall and a deep letter beside it."""
    big = art(mask(text, SANS, size, 700), layers)
    return reduced(big, round(big.width / SCALE), round(big.height / SCALE))


def signs(ink, plum, blue):
    """The shop street behind the menus: one painting, in full colour and faded for the title screen."""
    def draw(im):
        def poly(points, bad, margin=1):
            from PIL import ImageDraw
            m = Image.new("L", im.size)
            ImageDraw.Draw(m).polygon(points, fill=255)
            area = np.asarray(m) > 0
            x0, y0 = min(p[0] for p in points) - 3, min(p[1] for p in points) - 3
            x1, y1 = max(p[0] for p in points) + 3, max(p[1] for p in points) + 3
            sub = area[y0:y1, x0:x1]
            return heal(im, (x0, y0, x1 - x0, y1 - y0), lambda r, g, b, a: bad(r, g, b) & sub, margin)
        dark = lambda limit: (lambda r, g, b: (r + g + b) / 3 < limit)
        everything = lambda r, g, b: np.ones(r.shape, bool)
        im = poly([(267, 68), (283, 73), (262, 150), (246, 146)], dark(232), 1)
        on_quad(im, ((283, 76), (262, 148), (249, 145), (269, 72)), "New Arrivals", ink, 16)
        im = poly([(238, 21), (245, 21), (246, 52), (238, 51)], everything, 0)
        on_quad(im, ((246, 21), (246, 52), (238, 51), (238, 20)), "Dango", blue, 16)
        im = poly([(131, 90), (150, 85), (172, 84), (192, 88), (210, 98), (208, 105), (190, 98), (170, 93), (150, 94), (133, 99)],
                  everything, 0)
        arc(im, "General Store", plum)
        im = poly([(398, 204), (408, 205), (409, 244), (399, 242)], dark(190), 1)
        on_quad(im, ((409, 206), (409, 246), (399, 243), (398, 204)), "Pawn", ink, 16)
        return im
    return draw


def arc(im, text, colour):
    """The arched shop sign, letter by letter along its curve."""
    xs = np.array([132, 150, 171, 191, 210.0])
    ys = np.array([95, 90, 89, 93.5, 102.0])
    curve = np.polynomial.Polynomial.fit(xs, ys, 3)
    slope = curve.deriv()
    widths = [3.0 if c == " " else mask(c, BRUSH, 11).width / SCALE + 0.6 for c in text]
    k = 72 / sum(widths)
    x = 135.0
    base = mask("G", BRUSH, 11).height / SCALE
    for c, w in zip(text, widths):
        w *= k
        if c != " ":
            m = mask(c, BRUSH, 11)
            h = m.height / SCALE
            cx, cy, s = x + w / 2, float(curve(x + w / 2)), float(slope(x + w / 2))
            half, bottom = (w - 0.5) / 2, base / 2
            top = bottom - h
            on_quad(im, ((cx - half, cy + top - s * half), (cx + half, cy + top + s * half),
                         (cx + half, cy + bottom + s * half), (cx - half, cy + bottom - s * half)), c, colour, 11, blur=0.15)
        x += w


DRAW = {"system_window": system_window, "charamake": charamake, "info": info, "number": number,
        "title_menu": title_menu, "attention": attention,
        "bg": signs((96, 104, 128, 255), (92, 34, 62, 255), (30, 52, 96, 255)),
        "title_shop": signs((150, 154, 164, 255), (134, 94, 108, 255), (94, 112, 146, 255)),
        "place_1": place("Witching Pass", "Witching Pass"),
        "place_8": place("Misty\nMountain Path", "Misty Mountain Path"),
        "place_16": place("Deep\nMountain Path", "Deep Mountain Path")}
DRAW |= {f"npcname_{n}": plate(text) for n, text in PLATES.items()}
