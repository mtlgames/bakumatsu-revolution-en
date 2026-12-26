"""Text drawn as graphics: every surveyed picture has its English, and the EBOOT cuts it out where we drew it."""
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]

import eboot
import extract
import gfx
import gim


@pytest.fixture(scope="module")
def game():
    return extract.originals()


def test_every_picture_is_english(game):
    assert gfx.check(game[0]) == []


def test_part_redraws_are_seen(game):
    path, entry, k = gfx.all_pictures(game[0])["info"][0]
    old = gfx.to_image(gfx.read(game[0], path, entry), k)
    new = Image.open(gfx.GFX / "info.png").convert("RGBA")
    assert gfx.areas_check("info", old, new) == []
    undone = new.copy()
    x, y, w, h = gfx.AREAS["info"][1]
    undone.paste(old.crop((x, y, x + w, y + h)), (x, y))
    assert any("nothing redrawn" in p for p in gfx.areas_check("info", old, undone))
    stray = new.copy()
    stray.putpixel((120, 160), (255, 0, 255, 255))
    assert any("outside" in p for p in gfx.areas_check("info", old, stray))


def test_english_survives_the_palette(game):
    """What the game will show is what was drawn: no pixel jumps to a far colour in numbers anyone would see."""
    for name, homes in gfx.all_pictures(game[0]).items():
        path, entry, k = homes[0]
        data = gfx.read(game[0], path, entry)
        picture = Image.open(gfx.GFX / f"{name}.png")
        _, far = gfx.snap(picture, gim.palette(data, gim.parse(data)[k]))
        assert (far > 90 ** 2).mean() < 0.01, name


def test_insert_reads_back(game):
    out = gfx.insert({p: d for p, d in game[0].items() if "npcname_1.gim" in p or "quest_" in p or "/common/" in p
                      or "npcname_" in p})
    path = gfx.DATA + "npc/face/npcname_1.gim"
    data = game[0][path]
    want, _ = gfx.snap(Image.open(gfx.GFX / "npcname_1.png"), gim.palette(data, gim.parse(data)[0]))
    seen = lambda rgba: rgba * (rgba[..., 3:] > 0)  # an invisible pixel may have any colour
    assert (seen(np.asarray(gfx.to_image(out[path]))) == seen(want)).all()
    assert len([p for p in out if "quest_" in p]) == 27


def test_cutouts_do_not_overlap():
    rects = [*gfx.HEADINGS.items(), *gfx.HINTS.items()]
    for (a, (x, y, w, h)), (b, (u, v, s, t)) in combinations(rects, 2):
        assert x + w <= u or u + s <= x or y + h <= v or v + t <= y, (a, b)
    assert set(gfx.HINT_ORDER) - {None} == set(gfx.HINTS)


def test_tables_start_where_we_write(game):
    """The game's own first and last cut-outs: the addresses and the order are right."""
    e = eboot.Eboot(game[1])
    rect = lambda table, k: tuple(e.word(table + 16 * k + 4 * j) for j in range(4))
    assert rect(gfx.HEADING_TABLE, 0) == (64, 80, 48, 32) and rect(gfx.HEADING_TABLE, 9) == (304, 112, 128, 32)
    assert rect(gfx.HINT_TABLE, gfx.FIRST_HINT) == (128, 16, 32, 16)
    assert rect(gfx.HINT_TABLE, gfx.FIRST_HINT + len(gfx.HINT_ORDER) - 1) == (304, 80, 32, 16)
    gfx.place_cutouts(e)
    assert rect(gfx.HEADING_TABLE, 6) == gfx.HEADINGS["Great Edo Town"]
    assert rect(gfx.HINT_TABLE, gfx.FIRST_HINT + 15) == (32, 79, 16, 17)  # an icon between the hints, untouched
