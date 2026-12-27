"""Show every string a normal tour doesn't reach, in the game's own boxes, by changing what the game has in memory.

    python -X utf8 tools/debug/forced.py ISO OUTDIR [JOB ...]     jobs matching JOB*, all by default, 4 at a time

Jobs (all start from visit.py's checkpoints of the same build, so no state crosses builds):
  event_*   each event played to its end, one shot per page
  items_*   the item shop's list: each listed item's record is overwritten with the next item's
  gear_*    the gear shop's list, the same way, on the description view
  stats_*, power_*   that list on its two views of numbers
  skills    the skill list, the same way
  quests    the newsstand's list, the same way
  popups    the general popup, sized by its text, with every popup text
  notices_* the system's messages in the window that shows one at boot
  boxed     the shop question's fixed window with the texts it shares ("popup_item")
  swap_*    a menu scene with the labels no route reaches put in place of one of its own (SWAPS)
  stress_*  a menu scene with the longest name and the largest numbers a hero can have (STRESS)
  pics_*    the redrawn stamps, badges, headings and button hints, drawn by a sprite of the same picture
  log       the dungeon's message box with every message and every enemy name
Writes OUTDIR/<job>/<id>.png and .txt (every string drawn on that frame: drawlog.py). Exit 1 if a job failed or a string
it was to show was not drawn. Works on the original dump too: the same ids, in Japanese.
"""
import base64
import concurrent.futures
import contextlib
import functools
import os
import re
import struct
import sys
import threading
import time
import traceback

from PIL import Image, ImageStat

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drawlog
import scenes
import visit
import warp

sys.path[:0] = [os.path.join(warp.ROOT, "tools"), warp.ROOT]
import fit
import gametext
import gfx
import iso9660

# {scene: (code address, registers, their values for each shot)}. The profile's friendship picks the stamp (from 3, 10, 20); the
# floor card's label call takes a cut-out of info.gim: there the three "Done" badges and "Time" (gfx.AREAS, with a margin).
PARTS = {"profile_view": (0x72200, ("a0",), ((3,), (10,), (20,))),
         "floor_card_oumagatouge": (0x4C3A4, ("t0", "t1", "t2", "t3"), ((172, 0, 38, 30), (208, 0, 46, 32), (206, 222, 38, 34),
                                                                        (160, 192, 50, 66)))}
RAM = (0x08800000, 0x0A000000)
STRESS = ("menu", "menu_item_use", "status_equipped", "skills", "equip_choice", "synth_mix", "synth_attribute",
          "shop_weapons", "shop_items", "shop_confirm", "shop_quantity", "shop_sell", "vault_deposit", "vault_withdraw",
          "store_withdraw_items", "profile_view", "profile_2", "job", "record", "coop_lobby", "dungeon_menu", "quest_clear")
HEAP = (0x09800000, 0x09A00000)  # the game's own copies of the table records
SCRATCH = 0x1A0000  # zeros of the multiplayer packet buffer (docs/re/drawing.md): room for our strings
POPUP_OWNER = 0x46344  # draws the popup a0 when it is active
POPUP, BOXED = 0x46068, 0x45628  # a3 = text, t1 = 2 with Yes and No, 0 without; t3 = text
NOTICE = 0x30490  # the system's message window: a0 = text number, a1 = the "go on" mark, a2 = Yes and No, a3 = cursor
NOTICES = (*range(6, 11), *range(13, 40), 105, *range(108, 113), 130, 131)  # the texts of TextData.bin for it
LOG_OPEN = 0x4DFD4  # a0 = whether the message box is open
# the message box: v0 = length of the message, then v0 = its characters, for each of the two lines
LOG = ((0x4C070, 0x4C088), (0x4C0DC, 0x4C0F0))
# where a text can be swapped: the menus pass it to a window's draw method (before it is measured); then the two print
# calls, one instruction in, because drawlog.py hooks their first
MENU_TEXT = ((0xA446C, "a1"), (0xA4620, "v0"), (0x2A134, "t0"), (0x29EDC, "a2"))
ROOM_NAMES = [f"eb_{at}" for at in fit.EBOOT["room_name"].split()]  # drawn after the word Room
ROOM_NUMBERS = [f"eb_{at}" for at in fit.SYMBOLS.split() if "159624" <= at <= "1596e0"]  # [1] to [20]
# labels no route reaches: {scene: {a text of the same group it draws: the texts to put there}}
SWAPS = {
    "menu": {"eb_151cb0": ["eb_151cbc"]},
    "town": {"eb_158f80": ["eb_158ff4", "eb_158ffc"]},
    "store": {"eb_159bf8": ["eb_158f9c", "eb_158fac", "eb_158fc4"]},
    "status": {"eb_159040": ["eb_159038", "eb_159058", "eb_159060", "eb_159068", "eb_159070", "eb_159074", "eb_15907c"]},
    "shop_weapons": {"eb_151d0c": ["eb_151bc0", "eb_151bc8", "eb_151bcc", "eb_151bd4", "eb_151bdc", "eb_151d10"]},
    "synth_mix": {"eb_151e54": ["eb_151e98", "eb_151c20"]},
    "coop_lobby": {"eb_159850": ["eb_159870", "eb_15991c"], "eb_15981c": ["eb_159848", "eb_15983c"]},
    "coop_rooms": {"eb_159758": ["eb_1598a8", "eb_1598b8", *ROOM_NAMES, *ROOM_NUMBERS]},
    "store_withdraw_items": {"eb_159c14": ["eb_159cd8"], "eb_159c3c": ["eb_159cf0"],
                             "item_273_name": ["item_425_name", "item_427_name"]},  # the widest recipe scrolls
    "shop_items": {"item_273_name": ["td_106"], "item_273_desc": ["td_107"]},
}
DATA = "PSP_GAME/USRDIR/CDImage/data/"
# file, record size, where the name starts, its size, where the fields to swap end (docs/re/text.md), and how far behind
# the name in memory the game keeps a second one
ITEMS = "item/itemall.dat", 190, 4, 16, 190, 187
SKILLS = "skill/skillall.dat", 84, 2, 16, 84, 82
QUESTS = "questlist/ql.dat", 250, 8, 32, 0xE8, 0
CODE = re.compile(b"\x1f(.)(.)(.)", re.S)
COLOUR = re.compile("\x01.", re.S)
SHOP_GEAR = (25, 32, 66, 81, 96, 101, 137, 142)  # the shop's gear, from the top
SHOP_ITEMS = (273, 277, 286, 284, 281, 282, 283, 285)  # the shop's other items, from the top
# items with numbers: weapons, armour, accessories, charms
GEAR = [n for a, b in ((25, 62), (66, 92), (96, 119), (122, 134), (137, 155), (250, 267)) for n in range(a, b)]
QUEST_LIST = (0, 20, 24)  # what the newsstand lists


def entries():
    return {e["id"]: e for e in fit.entries()}


class Build:
    """The strings and tables of an ISO."""

    def __init__(self, iso):
        self.iso, self.japanese = iso, os.path.samefile(iso, warp.ISO)
        self.folder = os.path.join(warp.ROOT, "work", "qa", "checkpoints", visit.digest(iso)[:12])
        self.entries = entries()
        self.files = {}
        with open(iso, "rb") as f:
            for path, lba, size, _ in iso9660.listing(f):
                path = path.strip("/")
                if path.endswith(("itemall.dat", "skillall.dat", "ql.dat")):
                    f.seek(lba * 2048)
                    self.files[path] = f.read(size)

    def text(self, id_):
        e = self.entries[id_]
        return e["jp"] if self.japanese or not e["en"] else e["en"]

    def record(self, path, stride, n):
        return self.files[DATA + path][4 + stride * n:4 + stride * (n + 1)]


def plain(text):
    """Text for comparing: no colour codes, the plain % and @ as the build stores them, no spaces."""
    text = text.replace("ｰ}", "™")  # what the game's converter makes of it, and draws as one
    text =COLOUR.sub("", re.sub(r"@\dr|@%%dr|@%dr", "", text))
    return re.sub(r"\s", "", text.replace("[n]", "").replace("％", "%").replace("＠", "@").replace("%%", "%"))


LONG = []  # the texts behind the expansion codes of the build under test


def load_long(build):
    """The expansion table of the build: the insert step run again on the same script."""
    if build.japanese:
        return
    import extract

    files, elf = extract.originals()
    LONG[:] = gametext.run(files, elf, lambda e: build.text(e["id"])).long


def spell(text):
    raw = text.encode("cp932", "replace")

    def one(m):
        n = 0
        for c in m.groups():
            n = n << 5 | (c[0] - 0x41)
        return LONG[n]

    return CODE.sub(one, raw).decode("cp932", "replace")


def shoot(g, out, name, want=()):
    """Shot and log of the present screen; the wanted texts must be on it."""
    for _ in range(4):  # a screen still being set up gets a few more frames
        rows = drawlog.log(g, 2)  # no windows: tracing the sprites takes most of a shot's time
        drawn = plain("".join(spell(r[4]) for r in rows))
        lost = [w for w in want if plain(w) not in drawn]
        if not lost:
            break
        g.wait(12)
    g.wait(6)  # the picture on screen is a few frames behind the calls just logged
    os.replace(g.shot("s.png"), os.path.join(out, name + ".png"))
    with open(os.path.join(out, name + ".txt"), "w", encoding="utf-8", newline="\n") as f:
        for caller, x, y, flags, text in rows:
            f.write(f"{caller:06x}\t{x}\t{y}\t{flags:x}\t{text!r}\n")
    return [f"{name}: not drawn: {lost}"] if lost else []


def brightest(g, path, area):
    """Replace a shot by the one of the next frames where a pulsing text is brightest."""
    def light(p):
        with Image.open(p) as im:
            return ImageStat.Stat(im.convert("L").crop(area)).var[0]

    best = light(path)
    for _ in range(8):
        g.wait(9)
        now = g.shot("s.png")
        if light(now) > best:
            best = light(now)
            os.replace(now, path)


def poke(g, address, data):
    g.ws.call("memory.write", address=address, base64=base64.b64encode(data).decode())


def copies_of(g, build, table, listed):
    """For each listed record its (address, start, end) in memory: every copy of its fields (the game's table, the open
    shop's stock), then of its name alone, which the game keeps a second time with a NUL."""
    path, stride, name, size, end, again = table
    heap = g.ws.mem(HEAP[0], HEAP[1] - HEAP[0])
    out = []
    for n in listed:
        record = build.record(path, stride, n)
        found = [(HEAP[0] + m.start(), name, end) for m in re.finditer(re.escape(record[name:end]), heap)]
        if not found:
            raise RuntimeError("a table record is not in memory")
        title = record[name:name + size].split(b"\0")[0] + b"\0"
        found += [(a + again, name, name + size) for a, _, _ in found
                  if again and heap[a + again - HEAP[0]:].startswith(title)]
        out.append(found)
    return out


# ---- jobs: fn(build, out folder) -> [problems] ----
def events(scene):
    def job(b, out):
        name = scene.name[len("event_"):]
        pages = sorted(i for i in b.entries if i.startswith(name + "_p"))
        g = visit.open_at("confirm", b.iso, os.path.join(out, "run"), b.folder)
        bad = []
        try:
            for install in scene.hooks:
                install(g)
            g.play(visit.split(scene.route, ("confirm",))[1])
            before = None
            for id_ in pages:
                want = [plain(x) for x in b.text(id_).split("[n]")]
                g.wait(2 * sum(map(len, want)))  # the page types itself out, slower than this
                for n in range(60):
                    drawn = [plain(r[4]) for r in drawlog.log(g, 2)]
                    if all(not w or w in drawn for w in want):
                        break
                    if n % 8 == 7 and before and all(not w or w in drawn for w in before):
                        g.play("8 circle;8 -")  # the last page is still there: the press came too early
                    g.wait(16)
                else:
                    bad.append(f"{id_}: never typed out: {drawn}")
                    break
                g.wait(4)
                bad += shoot(g, out, id_, b.text(id_).split("[n]"))
                g.play("8 circle;24 -")
                before = want
        finally:
            g.close()
        return bad

    return job


def swap_list(b, out, checkpoint, route, reopen, listed, table, ids, check, step=scenes.DOWN):
    """Overwrite the records a list shows with others, reopen it, and shoot it with the cursor on each."""
    g = visit.open_at(checkpoint, b.iso, os.path.join(out, "run"), b.folder)
    bad = []
    try:
        g.play(route)
        at = copies_of(g, b, table, listed)
        for i in range(0, len(ids), len(listed)):
            for copies, n in zip(at, ids[i:i + len(listed)]):
                for address, start, end in copies:
                    poke(g, address, b.record(*table[:2], n)[start:end])
            g.play(reopen)
            for n in ids[i:i + len(listed)]:
                bad += check(g, out, n)
                g.play(step)
    finally:
        g.close()
    return bad


def items(ids, view="item"):
    """Name and description of each; for gear also the two other views R switches to: stats and power."""
    def check(b):
        def look(g, out, n):
            fields = [f"item_{n:03}_{f}" for f in ("name", *(("desc",) if view == "item" else ()))]
            return shoot(g, out, f"{view}_{n:03}", [b.text(i) for i in fields if i in b.entries])

        return look

    # leave the list and come back, so that the game reads the records again; the cursor returns to the top
    gear = ids[0] in GEAR  # the gear shop never opens without gear in stock
    shop = scenes.routes(scenes.SHOP, scenes.pick(0 if gear else 1),
                         *[scenes.tap("rtrigger", 40, 8)] * (("stats", "power", "item").index(view) if gear else 0))
    return lambda b, out: swap_list(b, out, "town", shop, scenes.routes(scenes.B, scenes.A),
                                    SHOP_GEAR if gear else SHOP_ITEMS, ITEMS, ids, check(b))


def skills(b, out):
    def check(g, folder, n):
        return shoot(g, folder, f"skill_{n:03}", [b.text(f"skill_{n:03}_{f}") for f in ("name", "desc")])

    ids = [n for n in range(83) if f"skill_{n:03}_name" in b.entries]
    return swap_list(b, out, "equipped", scenes.routes(scenes.B, scenes.pick(1)), scenes.routes(scenes.B, scenes.A), (12,),
                     SKILLS, ids, check, step="2 -")


def quests(b, out):
    def check(g, folder, n):
        return shoot(g, folder, f"quest_{n:03}", [b.text(f"quest_{n:03}_{f}") for f in ("title", "desc", "place", "goal")])

    return swap_list(b, out, "town", scenes.routes(scenes.KAWARA, scenes.pick(0), scenes.pick(0)),
                     scenes.routes(scenes.B, scenes.A), QUEST_LIST, QUESTS, list(range(27)), check)


def raw(text):
    return gametext.stored(text) + b"\0"


def is_question(b, id_):
    return b.entries[id_]["jp"].rstrip("　 ").endswith(("？", "か"))


def popups(b, out):
    g = visit.open_at("town", b.iso, os.path.join(out, "run"), b.folder)
    buttons, number = [0], [0]  # number: of the text in TextData.bin, None for one of the program's

    def show(game, _):
        """Keep the popup every town screen owns open: active, no time limit, its text drawn, no dots after it."""
        for at, value in ((0x4C, 1), (0x50, -1), (0x54, 1), (0x58, number[0] or 0), (0x5C, -1)):
            game.write(game.reg("a0") - warp.LOAD + at, struct.pack("<i", value))

    def swap(game, _):
        if number[0] is None:
            game.set_reg("a3", warp.LOAD + SCRATCH)
        game.set_reg("t1", buttons[0])

    bad = []
    try:
        g.play(scenes.routes(scenes.KAWARA, scenes.pick(0), scenes.pick(0)))
        g.hook(POPUP_OWNER, show)
        g.hook(POPUP, swap)
        for id_, group, _ in fit.strings():
            if group == "popup" and id_ not in [f"td_{n:03}" for n in NOTICES]:
                buttons[0] = 2 * is_question(b, id_)
                number[0] = int(id_[3:]) if id_.startswith("td_") else None
                if number[0] is None:
                    g.write(SCRATCH, raw(b.text(id_)))
                g.wait(4)
                bad += shoot(g, out, id_, [b.text(id_)])
    finally:
        g.close()
    return bad


def notices(b, out, numbers):
    """The system's messages, in the window that shows one at boot (for a few seconds: 18 messages or so)."""
    g = visit.open_at(None, b.iso, os.path.join(out, "run"), b.folder)
    now = [0, 0]

    def swap(game, _):
        number, question = now
        for register, value in (("a0", number), ("a1", 1 - question), ("a2", question), ("a3", 0)):
            game.set_reg(register, value)

    bad = []
    try:
        g.play("300 -;6 circle;150 -")
        g.hook(NOTICE, swap)
        for number in numbers:
            id_ = f"td_{number:03}"
            now[:] = number, int(is_question(b, id_))
            g.wait(4)
            bad += shoot(g, out, id_, [b.text(id_)])
    finally:
        g.close()
    return bad


def boxed(b, out):
    """The shop's question, our text under the item's name."""
    g = visit.open_at("town", b.iso, os.path.join(out, "run"), b.folder)
    bad = []
    try:
        g.play(scenes.routes(scenes.SHOP, scenes.pick(1), scenes.A))
        g.hook(BOXED, lambda game, _: game.set_reg("t3", warp.LOAD + SCRATCH))
        for id_, group, _ in fit.strings():
            if group == "popup_item":
                text = b.text(id_).replace("%s", b.text("eb_157dcc"))
                g.write(SCRATCH, raw(text))
                g.wait(4)
                bad += shoot(g, out, id_, [text])
    finally:
        g.close()
    return bad


def swaps(name):
    """A scene with one of its texts replaced where the menus draw it."""
    def job(b, out):
        scene = next(s for s in scenes.scenes() if s.name == name)
        start, rest = visit.start_of(scene)
        g = visit.open_at(start, b.iso, os.path.join(out, "run"), b.folder, scene.net)
        now = [None]

        def swap(register):
            def fn(game, _):
                if spell(drawlog.cstring(game, game.reg(register), 128)) == now[0]:
                    game.set_reg(register, warp.LOAD + SCRATCH)

            return fn

        bad = []
        try:
            g.play(rest)
            for address, register in MENU_TEXT:
                g.hook(address, swap(register))
            for old, news in SWAPS[name].items():
                now[0] = spell(raw(b.text(old))[:-1].decode("cp932"))
                for new in news:
                    text = b.text(old) + b.text(new) if new in ROOM_NAMES else b.text(new)
                    g.write(SCRATCH, raw(text))
                    g.wait(6)
                    bad += shoot(g, out, new, [text])
                    if name == "coop_lobby":
                        brightest(g, os.path.join(out, new + ".png"), (160, 206, 480, 224))
        finally:
            g.close()
        return bad

    return job


def labels(b, out):
    """Every button hint and heading: its row of the cut-out table put in the place of the town's own two."""
    g = visit.open_at("town", b.iso, os.path.join(out, "run"), b.folder)
    hints = gfx.HINT_TABLE + 16 * gfx.FIRST_HINT
    try:
        rows = {t: [g.read(t + 16 * n, 16) for n in range(k)] for t, k in ((hints, len(gfx.HINT_ORDER)),
                                                                           (gfx.HEADING_TABLE, len(gfx.HEADINGS)))}
        for n, name in enumerate(gfx.HINT_ORDER):
            if name:
                g.write(hints + 16 * gfx.HINT_ORDER.index("Menu"), rows[hints][n])
                heading = rows[gfx.HEADING_TABLE][n % len(gfx.HEADINGS)]
                g.write(gfx.HEADING_TABLE + 16 * list(gfx.HEADINGS).index("Great Edo Town"), heading)
                g.wait(4)
                shoot(g, out, f"hint_{n:02}")
    finally:
        g.close()
    return []


def cutouts(name):
    """Parts of a picture no route shows (PARTS), drawn where the scene draws another part of it."""
    def job(b, out):
        call, registers, parts = PARTS[name]
        scene = next(s for s in scenes.scenes() if s.name == name)
        start, rest = visit.start_of(scene)
        g = visit.open_at(start, b.iso, os.path.join(out, "run"), b.folder, scene.net)
        now, hits = [None], [0]

        def swap(game, _):
            for register, value in zip(registers, now[0]):
                game.set_reg(register, value)
            hits[0] += 1

        try:
            g.play(rest)
            if scene.then:
                scene.then(g)
            g.hook(call, swap)
            for n, now[0] in enumerate(parts):
                hits[0] = 0
                g.wait(4)
                shoot(g, out, f"{name}_{n}")
                if not hits[0]:
                    return [f"{name}: {call:#x} did not run"]
        finally:
            g.close()
        return []

    return job


def stress(name):
    """A menu scene with the widest hero: six full cells (■, as a kana name; full-width letters are narrower, vwf.py),
    999,999 ryo, every number at its most digits."""
    def job(b, out):
        scene = next(s for s in scenes.scenes() if s.name == name)
        start, rest = visit.start_of(scene)
        g = visit.open_at(start, b.iso, os.path.join(out, "run"), b.folder, scene.net)
        try:
            g.wait(10)
            ram = g.ws.mem(RAM[0], RAM[1] - RAM[0])
            old, new = ("あああ".encode("cp932") + b"\0", "■■■■■■".encode("cp932") + b"\0")
            records = 0
            for m in re.finditer(re.escape(old), ram):
                at = m.start()
                if ram[at:at + len(new)].rstrip(b"\0") != old[:-1]:
                    continue  # no room for the long name: not a name field
                poke(g, RAM[0] + at, new)
                if struct.unpack_from("<H", ram, at - 0xD6)[0] in (100, 109):  # the hero's record: HP behind four stats
                    poke(g, RAM[0] + at - 0xDA, struct.pack("<4B2H", 255, 255, 255, 255, 999, 999))
                    poke(g, RAM[0] + at - 0x153C, struct.pack("<I", 999999))
                    records += 1
            if records != 1:
                return [f"{name}: {records} hero records in memory"]
            g.play(rest)
            if scene.then:
                scene.then(g)
            return shoot(g, out, name)
        finally:
            g.close()

    return job


def messages(b):
    """[(name, line)] for the message box: fit.MESSAGES with the widest names, single messages, every enemy's name."""
    groups = {}
    for id_, group, _ in fit.strings():
        groups.setdefault(group, []).append(id_)
    joined = {f"eb_{p}" if not p.startswith("td_") else p for m in fit.MESSAGES for p in m.split() if p[0] != "{"}

    def longest(group):
        return max((b.text(i) for i in groups[group]), key=len)

    fill = {"hero": "ああああああ" if b.japanese else "WWWWWW", "actor": longest("enemy_name"), "enemy": longest("enemy_name"),
            "item": longest("item_name"), "skill": longest("skill_name"), "number": "9999", "ailment": b.text("eb_15a2b4")}
    out = []
    for n, message in enumerate(fit.MESSAGES):
        line = "".join(fill[p[1:-1]] if p[0] == "{" else b.text(p if p.startswith("td_") else f"eb_{p}").replace("%d", "30")
                       for p in message.split())
        out.append((f"joined_{n:02}", line))
    for id_ in groups["log"]:
        if id_ not in joined:
            out.append((id_, b.text(id_).replace("@%%dr", "@0r").replace("%s", fill["item"]).replace("%d", "999")))
    attack = b.text("eb_15a304")
    return out + [(id_, b.text(id_) + attack) for id_ in groups["enemy_name"]]


def log(b, out):
    g = visit.open_at("dungeon", b.iso, os.path.join(out, "run"), b.folder)
    lines = messages(b)
    bad = []
    try:
        g.play(scenes.TO_CHEST)
        g.hook(LOG_OPEN, lambda game, _: game.set_reg("a0", 1))
        for i, (length, chars) in enumerate(LOG):
            g.hook(length, lambda game, _: game.set_reg("v0", 1))
            g.hook(chars, lambda game, _, i=i: game.set_reg("v0", warp.LOAD + SCRATCH + 512 * i))
        for i in range(0, len(lines), 2):
            pair = lines[i:i + 2]
            for k in range(2):
                g.write(SCRATCH + 512 * k, raw(pair[k][1] if k < len(pair) else " "))
            g.wait(4)
            bad += shoot(g, out, pair[0][0], [t for _, t in pair])
    finally:
        g.close()
    return bad


def jobs():
    out = {s.name: events(s) for s in scenes.event_scenes()}
    step = 40  # five screens of eight
    for name, ids, view in (("items", [n for n in range(446) if n not in GEAR], "item"), ("gear", GEAR, "item"),
                            ("stats", GEAR, "stats"), ("power", GEAR, "power")):
        for i in range(0, len(ids), step):
            out[f"{name}_{i:03}"] = items(ids[i:i + step], view)
    out |= {f"swap_{name}": swaps(name) for name in SWAPS}
    out |= {f"stress_{name}": stress(name) for name in STRESS}
    out |= {"pics_labels": labels} | {f"pics_{name}": cutouts(name) for name in PARTS}
    out |= {f"notices_{n}": functools.partial(notices, numbers=NOTICES[n::3]) for n in range(3)}
    return out | {"skills": skills, "quests": quests, "popups": popups, "boxed": boxed, "log": log}


def main():
    build, out, names = Build(os.path.abspath(sys.argv[1])), sys.argv[2], sys.argv[3:]
    load_long(build)
    todo = {n: fn for n, fn in jobs().items() if not names or any(n.startswith(x) for x in names)}
    os.makedirs(build.folder, exist_ok=True)
    starts = {visit.start_of(s)[0] for s in scenes.scenes() if {"swap_" + s.name, "stress_" + s.name} & {*todo}} - {None}
    for name in ["confirm", "town", "equipped", "dungeon", *sorted(starts)]:
        visit.make_checkpoint(name, build.iso, build.folder)

    network = threading.Lock()  # two emulators with the ad hoc network on end each other's rooms

    def one(name):
        start = time.time()
        folder = os.path.join(out, name)
        for attempt in (1, 2):  # an emulator hang gets one retry
            try:
                os.makedirs(folder, exist_ok=True)
                with network if "_coop_" in name else contextlib.nullcontext():
                    return name, todo[name](build, folder), time.time() - start
            except Exception:
                if attempt == 2:
                    return name, [traceback.format_exc(limit=3)], time.time() - start

    failed = 0
    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        for name, bad, took in ex.map(one, todo):
            print(("FAIL " if bad else "ok   ") + name, f"{took:.0f}s", *bad, sep="\n     " if bad else " ", flush=True)
            failed += bool(bad)
    sys.exit(1 if failed or not todo else 0)


if __name__ == "__main__":
    main()
