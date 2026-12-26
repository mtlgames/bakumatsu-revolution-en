"""The English font: Noto Sans rendered once per text size of the game, as the bytes the VWF hook copies (vwf.py).

    python -X utf8 tools/latinfont.py OUT.png     proof sheet of every size

blob() -> (advances, offsets, glyphs). A glyph's code is size << 7 | character; characters under 0x20 are SPECIAL.
advances: one byte per code. offsets: u32 per code into glyphs. A glyph: bytes per row, rows, first row, 0, then
4-bit pixels, left pixel in the low nibble (the PSP's T4 texture order).
"""
import functools
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = Path(__file__).resolve().parents[1] / "fonts" / "NotoSans.ttf"
CELL_W, CELL_H = 18, 23  # the game's glyph texture (EBOOT 0x770764)
# the game's size table: (scale, font pixels, baseline row)
SIZES = ((0.88, 14, 14), (0.80, 13, 12), (0.62, 10, 9), (1.0, 16, 15), (0.70, 12, 11))
WEIGHT, WIDTH = 500, 88
# characters outside ASCII that English text uses, by code from 1; all exist in Shift-JIS. The full-width ％ and ＠
# stand for a plain % and @ (gametext.stored), which the game would read as printf and colour codes.
SPECIAL = "‘’“”…―×％＠"
DRAWN_AS = {"％": "%", "＠": "@"}
CODES = {**{chr(c): c for c in range(0x20, 0x7F)}, **{c: i + 1 for i, c in enumerate(SPECIAL)}}


@functools.cache
def font(size):
    f = ImageFont.truetype(str(FONT), SIZES[size][1], layout_engine=ImageFont.Layout.BASIC)
    f.set_variation_by_axes([WEIGHT, WIDTH] if f.get_variation_axes()[0]["name"] == b"Weight" else [WIDTH, WEIGHT])
    return f


@functools.cache
def glyph(size, char):
    """(advance, cell image): the glyph drawn from the cell's left edge."""
    f, base = font(size), SIZES[size][2]
    char = DRAWN_AS.get(char, char)
    shift = max(0, -int(f.getbbox(char, anchor="ls")[0]))
    im = Image.new("L", (CELL_W, CELL_H))
    ImageDraw.Draw(im).text((shift, base), char, fill=255, font=f, anchor="ls")
    return max(1, round(f.getlength(char))) + (shift if char != "j" else 0), im


def width(text, size=1):
    """Pixels of one line, as the hook advances. Characters the font lacks take the game's full cell."""
    return sum(glyph(size, c)[0] if c in CODES else int(CELL_W * SIZES[size][0]) for c in text)


def blob():
    advances, offsets, glyphs = bytearray(len(SIZES) << 7), [0] * (len(SIZES) << 7), bytearray(4)
    for size in range(len(SIZES)):
        for char, code in CODES.items():
            advance, im = glyph(size, char)
            advances[size << 7 | code] = advance
            box = im.getbbox()
            if not box:
                continue
            row_bytes = (box[2] + 1) // 2
            offsets[size << 7 | code] = len(glyphs)
            glyphs += bytes((row_bytes, box[3] - box[1], box[1], 0))
            for y in range(box[1], box[3]):
                row = [im.getpixel((x, y)) * 15 // 255 if x < CELL_W else 0 for x in range(row_bytes * 2)]
                glyphs += bytes(row[x] | row[x + 1] << 4 for x in range(0, len(row), 2))
    glyphs += bytes(-len(glyphs) % 4)
    return bytes(advances), struct.pack(f"<{len(offsets)}I", *offsets), bytes(glyphs)


def main():
    lines = ["The quick brown fox jumps over the lazy dog. 0123456789", "ABCDEFGHIJKLMNOPQRSTUVWXYZ !?&%+-/:;,.'\"()",
             "Sakamoto Ryoma: “Let’s go…” ×3 ― [~] {|} <=> @#$^_`\\*"]
    sheet = Image.new("L", (460, 24 * len(lines) * len(SIZES)), 0)
    y = 0
    for size in range(len(SIZES)):
        for line in lines:
            x = 4
            for c in line:
                advance, im = glyph(size, c)
                sheet.paste(255, (x, y), im)
                x += advance
            y += 24
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(sys.argv[1])
    print("bytes:", [len(b) for b in blob()])


if __name__ == "__main__":
    main()
