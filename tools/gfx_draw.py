"""Draw the English pictures gfx/*.png from the Japanese ones (tools/gfx.py export): the originals are never committed.

    python -X utf8 tools/gfx_draw.py [NAME ..]    all by default; then look at work/gfx/pair_<name>.png (old over new)

Every label is: clear the old rectangle, draw the English inside the cut-out the game takes (tools/debug/spritelog.py).
Colours are the originals' own. Fonts: fonts/KaushanScript-Regular.ttf (brush headings, like the game's digits) and
fonts/NotoSans.ttf (button hints, notices).
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ORIG, OUT = ROOT / "work/gfx/orig", ROOT / "gfx"
BRUSH, SANS = ROOT / "fonts/KaushanScript-Regular.ttf", ROOT / "fonts/NotoSans.ttf"
SCALE = 4  # text is drawn this much larger, then reduced


def font(name, size, weight=700, width=100):
    f = ImageFont.truetype(str(name), size)
    if name == SANS:
        f.set_variation_by_axes([weight, width])
    return f


def mask(text, name, size, weight=700, width=100, spacing=0, align="center", line=None):
    """The ink of a text as a big mask, cropped to the ink; line: at least as tall as these letters, on one baseline."""
    f = font(name, round(size * SCALE), weight, width)
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    box = probe.multiline_textbbox((0, 0), text, font=f, spacing=spacing * SCALE, align=align)
    m = Image.new("L", (int(box[2] - box[0]) + 8, int(box[3] - box[1]) + 8))
    ImageDraw.Draw(m).multiline_text((4 - box[0], 4 - box[1]), text, font=f, fill=255, spacing=spacing * SCALE, align=align)
    m = m.crop(m.getbbox())
    if line:
        tall = probe.textbbox((0, 0), line, font=f)
        top, bottom = min(0, round(tall[1] - box[1])), max(m.height, round(tall[3] - box[1]))
        m = m.crop((0, top, m.width, bottom))
    return m


def grow(m, radius):
    """The mask spread by radius (in final pixels) in every direction."""
    r = round(radius * SCALE)
    big = Image.new("L", (m.width + 2 * r, m.height + 2 * r))
    big.paste(m, (r, r))
    if r:
        big = big.filter(ImageFilter.GaussianBlur(r / 2)).point(lambda v: 255 if v > 14 else round(v * 18))
    return big


def gradient(size, top, bottom):
    line = Image.new("RGBA", (1, max(size[1], 2)))
    for y in range(line.height):
        t = y / (line.height - 1)
        line.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    return line.resize(size)


def art(m, layers):
    """Layers [(radius, colour or (top, bottom), (dx, dy))], back to front, painted through the text mask."""
    pad = max(r + max(map(abs, d)) for r, _, d in layers)
    p = round(pad * SCALE)
    canvas = Image.new("RGBA", (m.width + 2 * p, m.height + 2 * p))
    for radius, colour, (dx, dy) in layers:
        g = grow(m, radius)
        r = (g.width - m.width) // 2
        paint = gradient(g.size, *colour) if isinstance(colour[0], tuple) else Image.new("RGBA", g.size, colour)
        paint.putalpha(ImageChops.multiply(g, paint.getchannel("A")))
        canvas.alpha_composite(paint, (p - r + round(dx * SCALE), p - r + round(dy * SCALE)))
    return canvas


def reduced(big, width, height):
    """Down to the picture's scale without dark fringes: colours are averaged with their alpha."""
    return big.convert("RGBa").resize((max(1, width), max(1, height)), Image.LANCZOS).convert("RGBA")


def label(image, box, text, layers, name=BRUSH, size=20, align="c", valign="m", clear=None, squeeze=0.72, dy=0, **kw):
    """Clear the box (x, y, w, h), then write the text inside it, as large as size, smaller when it must be."""
    x, y, w, h = box
    cx, cy, cw, ch = clear or box
    image.paste((0, 0, 0, 0), (cx, cy, cx + cw, cy + ch))
    while True:
        big = art(mask(text, name, size, **kw), layers)
        tw, th = big.width / SCALE, big.height / SCALE
        if th <= h and tw * squeeze <= w:
            break
        size -= 0.5
        if size < 6:
            raise ValueError(f"{text!r} does not fit {box}")
    tw = min(tw, w)
    small = reduced(big, round(tw), round(th))
    px = x + {"l": 0, "c": (w - small.width) // 2, "r": w - small.width}[align]
    py = y + {"t": 0, "m": (h - small.height) // 2, "b": h - small.height}[valign] + dy
    image.alpha_composite(small, (max(px, x), max(py, y)))
    return size


def pair(name, old, new):
    back = (70, 110, 70, 255)
    sheet = Image.new("RGBA", (old.width, old.height * 2 + 4), (255, 255, 255, 255))
    for k, im in enumerate((old, new)):
        tile = Image.new("RGBA", im.size, back)
        tile.alpha_composite(im)
        sheet.paste(tile, (0, k * (old.height + 4)))
    s = 3 if old.width <= 128 else 2
    sheet.resize((sheet.width * s, sheet.height * s), Image.NEAREST).convert("RGB").save(ROOT / f"work/gfx/pair_{name}.png")


def main():
    from gfx_labels import DRAW
    OUT.mkdir(exist_ok=True)
    for name in sys.argv[1:] or DRAW:
        old = Image.open(ORIG / f"{name}.png").convert("RGBA")
        new = DRAW[name](old.copy())
        assert new.size == old.size, name
        new.save(OUT / f"{name}.png")
        pair(name, old, new)
        print(name)


if __name__ == "__main__":
    main()
