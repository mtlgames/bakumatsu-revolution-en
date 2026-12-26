"""Glyph torture: every character of the English font in the game's own boxes, beside what the font should draw.

    python -X utf8 tools/debug/torture.py        -> build/torture.iso, work/qa/torture/*.png

Shoots the dialogue (size 1, typed out), the item description (size 4) and the room list's hint (size 2) with all
printable ASCII, the typographic characters and double spaces, then compares the dialogue pixel by pixel with
tools/latinfont.py. Exit 1 when a glyph is missing or out of place.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import latinfont

ISO = os.path.join(ROOT, "build", "torture.iso")
OUT = os.path.join(ROOT, "work", "qa", "torture")
CHARS = "".join(c for c in latinfont.CODES if c not in latinfont.DRAWN_AS and c != " ")
SCENES = {"event_B1": 1, "shop_items": 4, "coop_rooms": 2}
AT = (134, 198, 16)  # the dialogue's first line: x, y, line step


def lines(size, pixels):
    """All the characters, broken into lines that fit; double spaces after each ten."""
    out = [""]
    for i, c in enumerate(CHARS):
        c += "  " if i % 10 == 9 else ""
        if latinfont.width(out[-1] + c.strip(), size) > pixels:
            out.append("")
        out[-1] += c
    return [x.rstrip() for x in out]


def pages():
    """{string id: text}: the dialogue's pages hold them all, the other two boxes a part."""
    with open(os.path.join(ROOT, "script", "event", "B1.json"), encoding="utf-8") as f:
        ids = [e["id"] for e in json.load(f)]
    text = lines(1, 236)
    text[-1] += "  end"  # marks change to the English font only in a line with a letter
    boxes = ["[n]".join(text[i:i + 3]) for i in range(0, len(text), 3)]
    assert len(boxes) <= len(ids), len(boxes)
    small = lines(4, 136)
    return {**dict(zip(ids, boxes)), "item_273_desc": "[n]".join(small[:3]), "item_277_desc": "[n]".join(small[3:6]),
            "eb_159734": lines(2, 340)[0]}


def ink(image, x, y, text, size):
    """[(character, x, pixels found, pixels wanted)] where under 90% of a glyph's solid pixels are dark in the shot."""
    missing = []
    for char in text:
        advance, cell = latinfont.glyph(size, char)
        solid = [(cx, cy) for cy in range(cell.height) for cx in range(cell.width) if cell.getpixel((cx, cy)) > 200]
        found = [sum(image.getpixel((x + cx, y + cy))) < 3 * 110 for cx, cy in solid if x + cx < image.width]
        if solid and sum(found) < 0.9 * len(found):
            missing.append((char, x, sum(found), len(found)))
        x += advance
    return missing


def main():
    from PIL import Image

    import visit

    texts = pages()
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "build.py"), "--out", ISO,
                    *(a for k, v in texts.items() for a in ("--set", f"{k}={v}"))], check=True)
    os.makedirs(OUT, exist_ok=True)
    folder = os.path.join(ROOT, "work", "qa", "checkpoints", visit.digest(ISO)[:12])
    os.makedirs(folder, exist_ok=True)
    visit.make_checkpoint("town", ISO, folder)
    byname = {s.name: s for s in visit.scenes.scenes()}
    for name in ("shop_items", "coop_rooms"):
        visit.visit(byname[name], ISO, OUT, folder)
    bad = []
    scene = byname["event_B1"]
    start, rest = visit.start_of(scene)
    visit.make_checkpoint(start, ISO, folder)
    g = visit.open_at(start, ISO, os.path.join(OUT, "run", "event"), folder)
    try:
        for install in scene.hooks:
            install(g)
        g.play(rest)
        for i, text in enumerate(t for k, t in texts.items() if k.startswith("B1_")):
            g.wait(260)  # typed out
            path = os.path.join(OUT, f"dialogue_{i}.png")
            os.replace(g.shot("s.png"), path)
            shot = Image.open(path).convert("RGB")
            for n, line in enumerate(text.split("[n]")):
                bad += [(i, n, *m) for m in ink(shot, AT[0], AT[1] + n * AT[2], line, 1)]
            g.play("8 circle;30 -")
    finally:
        g.close()
    for b in bad:
        print("page {}, line {}: {!r} at x {}: {} of {} pixels".format(*b))
    print(f"torture: {len(CHARS)} characters, {len(bad)} not drawn as the font has them")
    # the menus: a text longer than the game's own buffers must not move anything off the screen
    astray = []
    for name in ("shop_items", "coop_rooms"):
        with open(os.path.join(OUT, name + ".txt"), encoding="utf-8") as f:
            astray += [f"{name}: {line.strip()}" for line in f if not 0 <= int(line.split("\t")[1]) < 480]
    print("\n".join(astray) or "torture: menus in place")
    sys.exit(1 if bad or astray else 0)


if __name__ == "__main__":
    main()
