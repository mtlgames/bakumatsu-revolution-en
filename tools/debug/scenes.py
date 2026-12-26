"""The debug tool's scene list: every screen, menu, event and ending state, each reached from a cold boot.

    python -X utf8 tools/debug/scenes.py regen [NAME ...]    all scenes (or those matching NAME*), 4 at a time
    python -X utf8 tools/debug/scenes.py regen --record      rewrite tools/debug/flags.json from this run
    python -X utf8 tools/debug/scenes.py list
Each scene writes work/states/<name>.ppst and work/qa/shots/<name>.png, then proves where it is: an event scene
by the loaded script file, every other one by the screen words recorded in flags.json. Exit 1 if any scene fails.
ROM: the original dump by default, env ROM_UNDER_TEST for a build.
"""
import concurrent.futures
import json
import os
import re
import shutil
import struct
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import viewer
import warp
from warp import NEW_GAME, ROOT, TOWN, routes, tap
import sheet  # the skill's screenshot reader (warp.py put its scripts on the path)

FLAGS = os.path.join(ROOT, "tools", "debug", "flags.json")
STATES = os.path.join(ROOT, "work", "states")
SHOTS = os.path.join(ROOT, "work", "qa", "shots")
RUNS = os.path.join(ROOT, "work", "qa", "warp")
EVENTS = os.path.join(ROOT, "work", "iso", "PSP_GAME", "USRDIR", "CDImage", "data", "event")

# code and data addresses (docs/re/debug.md)
START_EVENT = 0x95460  # a0 = family, a1 = number
LOAD_QUEST = 0x79964  # a1 = s3 = number of the quest data file about to load
DUNGEON_FRAME = 0x4DAE0  # a0 = the dungeon object
HEAP = (0x9800000, 0x9A00000)  # RAM around the hero's record in the dungeon: 5, HP (1-100), 0, SP (15)
HERO = re.compile(rb"\x05\0{3}[\x01-\x64]\0{7}\x0f\0{3}")
SCREEN_WORDS = (0x19744C, 0x209C94)

A = tap("circle", 100, 8)  # choose, then let the screen settle
B = tap("cross", 100, 8)
DOWN = tap("down", 20, 8)
RIGHT = tap("right", 40, 8)


def pick(n):
    """Move the cursor down n rows and choose."""
    return routes(*[DOWN] * n, A)


MENU = tap("triangle", 100, 8)
DORM, KAWARA, SHOP, DOJO = pick(0), pick(1), pick(2), pick(3)
QUESTS = routes(TOWN, KAWARA, pick(0), pick(0))  # personal, normal: the request list
YES = routes(A, tap("left", 20, 8), tap("circle", 120, 8))
ACCEPT = routes(QUESTS, YES)  # confirm "yes": the quest's event starts
SKIP_EVENT = routes(*[tap("circle", 40, 8)] * 38)
DUNGEON = routes(ACCEPT, SKIP_EVENT)
# from the first dungeon's entrance onto its first chest: the dungeon's message box
TO_CHEST = "8 right;40 -;8 right;40 -;8 right;70 -;8 right;30 -;8 down;30 -;8 left;30 -;8 down;16 -"
UP = tap("up", 20, 8)  # town menus remember the cursor
BUY = routes(TOWN, SHOP, pick(1), A, A, B, B)  # buy one medicine, back to town (cursor on the shop)
DEPOSITED = routes(TOWN, DORM, pick(1), pick(0), A)  # all the money into the vault
DEPOSIT = routes(BUY, UP, UP, A, pick(0), pick(0))  # dorm > warehouse > deposit: the bag's list
# become a priest (the job whose staff grants a skill), buy the staff (third weapon), equip it
PRIEST = routes(TOWN, DORM, pick(3), pick(1), tap("left", 20, 8), A, B, B)
STAFF = routes(PRIEST, DOWN, DOWN, A, pick(0), pick(2), A, B, B)
EQUIPPED = routes(STAFF, tap("triangle", 100, 8), pick(0), A, A)
LEFT = tap("left", 20, 8)  # from No to Yes
# buy two more herbs and put all three in the pot: medicine; then the question
MIX = routes(BUY, A, pick(1), A, A, A, A, B, B, MENU, pick(2), pick(0), pick(0), A, *[UP] * 3, A, tap("start", 100, 8))


# ---- hooks ----
def once(addr, action):
    def install(g):
        done = []

        def fn(game, _):
            if not done:
                done.append(True)
                action(game)

        g.hook(addr, fn)

    return install


def event(family, number):
    def action(g):
        g.set_reg("a0", family)
        g.set_reg("a1", number)

    return once(START_EVENT, action)


def quest_data(number):
    """Load another quest's data file (quest/quest_N.enc, which holds the dungeon) for the accepted request."""

    def action(g):
        g.set_reg("a1", number)
        g.set_reg("s3", number)

    return once(LOAD_QUEST, action)


def dungeon(writes, every_frame=False):
    """Write (offset, bytes) into the dungeon object: once, or each frame."""

    def fn(g):
        obj = g.reg("a0") - warp.LOAD
        for off, data in writes:
            g.write(obj + off, data)

    if every_frame:
        return lambda g: g.hook(DUNGEON_FRAME, lambda game, _: fn(game))
    return once(DUNGEON_FRAME, fn)


def state(n):
    return (0x1D0, struct.pack("<I", n))


# ---- scenes ----
class Scene:
    """play(route) from a cold boot; then(g) continues (hooks installed late, extra input). net: warp.Game's."""

    def __init__(self, name, route, hooks=(), then=None, proof=None, net=False):
        self.name, self.route, self.hooks, self.then, self.proof, self.net = name, route, hooks, then, proof, net


def late(hook, route):
    def then(g):
        hook(g)
        g.play(route)

    return then


def die(g):
    """HP to 1, then into an enemy. The hero's record is on the heap, at an address that depends on the build's text."""
    found = [HEAP[0] + m.start() + 4 for m in HERO.finditer(g.ws.mem(HEAP[0], HEAP[1] - HEAP[0]))]
    if len(found) != 1:
        raise RuntimeError(f"the hero's record was found {len(found)} times")
    g.write(found[0] - warp.LOAD, struct.pack("<I", 1))
    g.play("40 down;8 -;8 circle;60 -;8 circle;60 -")


def reload_title(g):
    """The new game autosaved: reboot on the same memory stick and open the load screen (the title's default
    entry is then つづきから)."""
    g.reboot()
    g.play(routes(warp.TITLE_MENU, tap("circle", 300, 10)))


def to_floor_card(g):
    """Press through the quest's event until the floor card: a black screen with white text."""
    for _ in range(60):
        g.play(tap("circle", 40, 8))
        w, h, bpp, rows = sheet.read_png(g.shot("card.png"))
        px = [rows[y][x * bpp:x * bpp + 3] for y in range(0, h, 4) for x in range(0, w, 4)]
        black = sum(max(p) < 16 for p in px)
        white = sum(min(p) > 200 for p in px)
        blue = sum(p[2] > p[0] + 40 for p in px)  # the autosave notice is also white on black, in a blue window
        if black > 0.9 * len(px) and white > 20 and blue < 20:
            return
    raise RuntimeError("the floor card never showed")


def into_dungeon(g):
    to_floor_card(g)
    g.wait(240)


def orbs(*steps):
    """From the shop's open item list, whose first two items become the staff's upgrade orb and the fire orb: buy one of
    each and play the steps. An item record starts with its number, from 1."""
    def then(g):
        sys.path.append(os.path.join(ROOT, "tools"))
        import iso9660
        with open(g.iso, "rb") as f:
            table = next(f"{lba * 2048} {size}" for path, lba, size, _ in iso9660.listing(f) if path.endswith("itemall.dat"))
            at, size = map(int, table.split())
            f.seek(at)
            table = f.read(size)
        heap = g.ws.mem(HEAP[0], HEAP[1] - HEAP[0])
        for listed, sold in ((273, 2), (277, 9)):
            record = table[4 + 190 * listed:4 + 190 * (listed + 1)]
            found = [m.start() for m in re.finditer(re.escape(record[:40]), heap)]
            if not found:
                raise RuntimeError("the shop's stock is not in memory")
            for start in found:
                g.write(HEAP[0] + start - warp.LOAD, struct.pack("<H", sold + 1))
        g.play(routes(A, A, DOWN, A, A, B, B, MENU, *steps))
    return then


def exchange_items(g):
    """The loot exchange with something to cash in: the first chest's item."""
    g.play(routes(TO_CHEST, "60 -"))
    late(dungeon([state(7)]), "120 -")(g)


def event_scenes():
    out = []
    for family, folder, fmt in ((0, "board", "B{}"), (4, "terminal", "T{:02d}"), (5, "station", "S{:04d}")):
        for n in range(100):
            path = os.path.join(EVENTS, folder, fmt.format(n) + ".evt")
            if os.path.exists(path):
                out.append(Scene(f"event_{fmt.format(n)}", routes(NEW_GAME, "200 -"), [event(family, n)],
                                 proof=("event", path)))
    return out


def scenes():
    s = [
        Scene("notice", "300 -"),
        Scene("title_start", routes(warp.TITLE_PROMPT, "60 -")),
        Scene("title_menu", warp.TITLE_MENU),
        Scene("create", warp.CREATE),
        Scene("name_keyboard", routes(warp.OSK, "60 -")),
        Scene("create_confirm", warp.CONFIRM),
        Scene("load", NEW_GAME, then=reload_title),
        Scene("town", TOWN),
        Scene("dorm", routes(TOWN, DORM)),
        Scene("store", routes(TOWN, DORM, pick(0))),
        Scene("store_deposit", routes(TOWN, DORM, pick(0), pick(0))),
        Scene("store_withdraw", routes(TOWN, DORM, pick(0), pick(1))),
        Scene("store_parcel", routes(TOWN, DORM, pick(0), pick(2))),
        Scene("vault", routes(TOWN, DORM, pick(1))),
        Scene("profile", routes(TOWN, DORM, pick(2))),
        Scene("profile_view", routes(TOWN, DORM, pick(2), pick(0))),
        Scene("job", routes(TOWN, DORM, pick(3))),
        Scene("kawara", routes(TOWN, KAWARA)),
        Scene("kawara_personal", routes(TOWN, KAWARA, pick(0))),
        Scene("quest_list", QUESTS),
        Scene("quest_confirm", routes(QUESTS, A)),
        Scene("coop", routes(TOWN, KAWARA, pick(1))),
        Scene("coop_normal", routes(TOWN, KAWARA, pick(1), pick(0))),
        Scene("shop", routes(TOWN, SHOP)),
        Scene("shop_weapons", routes(TOWN, SHOP, pick(0))),
        Scene("shop_items", routes(TOWN, SHOP, pick(1))),
        Scene("shop_confirm", routes(TOWN, SHOP, pick(1), A)),
        Scene("dojo", routes(TOWN, DOJO)),
        Scene("menu", routes(TOWN, MENU)),
        Scene("menu_items", routes(BUY, MENU, pick(0))),
        Scene("menu_item_use", routes(BUY, MENU, pick(0), A)),
        Scene("synth", routes(TOWN, MENU, pick(2))),
        Scene("synth_howto", routes(TOWN, MENU, pick(2), pick(2))),
        Scene("synth_howto_weapons", routes(TOWN, MENU, pick(2), pick(2), pick(0))),
        Scene("status", routes(TOWN, MENU, pick(3))),
        Scene("job_confirm", routes(TOWN, DORM, pick(3), pick(1))),
        Scene("shop_sell", routes(BUY, A, pick(2))),
        Scene("shop_sell_confirm", routes(BUY, A, pick(2), A)),
        Scene("store_deposit_items", DEPOSIT),
        Scene("store_deposit_done", routes(DEPOSIT, A)),
        Scene("store_withdraw_items", routes(DEPOSIT, A, "120 -", B, "120 -", B, "120 -", B, "120 -", A, "120 -", DOWN, "60 -", pick(0))),
        Scene("equip_choice", routes(STAFF, MENU, pick(0), A)),
        Scene("status_equipped", routes(EQUIPPED, B, pick(3))),
        Scene("skills", routes(EQUIPPED, B, pick(1))),
        Scene("record", routes(TOWN, MENU, pick(4))),
        Scene("profile_2", routes(TOWN, DORM, pick(2), pick(0), RIGHT)),
        Scene("profile_3", routes(TOWN, DORM, pick(2), pick(0), RIGHT, RIGHT)),
        Scene("profile_comment", routes(TOWN, DORM, pick(2), pick(0), tap("square", 150, 8))),
        Scene("friends", routes(TOWN, DORM, pick(2), pick(1))),
        # any item in the bag opens synthesis: a staff in the pot, then its strengthening and attributes
        Scene("synth_mix", routes(STAFF, MENU, pick(2), pick(0), pick(0), A)),
        Scene("synth_strengthen", routes(STAFF, MENU, pick(2), pick(0), pick(1))),
        Scene("synth_attribute", routes(STAFF, MENU, pick(2), pick(0), pick(2), A)),
        Scene("synth_quantity", routes(BUY, MENU, pick(2), pick(0), pick(0), A)),
        Scene("shop_quantity", routes(BUY, A, pick(1), MENU)),  # triangle is "quantity" here
        Scene("coop_lobby", routes(TOWN, KAWARA, pick(1), pick(0), pick(0), YES, *[tap("circle", 40, 8)] * 13, "300 -"),
              net=True),
        Scene("coop_rooms", routes(TOWN, KAWARA, pick(1), pick(1), "400 -"), net=True),
    ]
    s += [
        Scene("town_newsstand", routes(TOWN, DOWN)),
        Scene("town_shop", routes(TOWN, DOWN, DOWN)),
        Scene("town_dojo", routes(TOWN, DOWN, DOWN, DOWN)),
        Scene("job_gunner", routes(TOWN, DORM, pick(3), DOWN, DOWN)),
        Scene("create_female", routes(warp.CREATE, DOWN, RIGHT)),
        Scene("vault_deposit", routes(TOWN, DORM, pick(1), pick(0))),
        Scene("vault_withdraw", routes(TOWN, DORM, pick(1), pick(1))),
        Scene("vault_deposited", routes(DEPOSITED, "60 -")),
        Scene("vault_withdraw_ask", routes(DEPOSITED, "60 -", A, "60 -", DOWN, "60 -", A, "60 -")),
        Scene("vault_withdrawn", routes(DEPOSITED, "60 -", A, "60 -", DOWN, "60 -", A, "60 -", A, "60 -")),
        Scene("item_remove", routes(EQUIPPED, A)),
        # the bag's and the synthesis screens' own popups
        Scene("discard_confirm", routes(BUY, MENU, pick(0), A, A)),
        Scene("discard_done", routes(BUY, MENU, pick(0), A, A, LEFT, A, "60 -")),
        Scene("synth_menu", routes(STAFF, MENU, pick(2), pick(0))),
        Scene("synth_confirm", MIX),
        Scene("synth_done", routes(MIX, LEFT, A, "320 -")),
        Scene("upgrade_confirm", routes(STAFF, A, pick(1)), then=orbs(pick(2), pick(0), pick(1), A, "60 -")),
        Scene("upgrade_done", routes(STAFF, A, pick(1)), then=orbs(pick(2), pick(0), pick(1), A, "60 -", LEFT, A, "90 -")),
        Scene("imbue_confirm", routes(STAFF, A, pick(1)), then=orbs(pick(2), pick(0), pick(2), A, A)),
        Scene("imbue_done", routes(STAFF, A, pick(1)), then=orbs(pick(2), pick(0), pick(2), A, A, LEFT, A, "90 -")),
    ]
    # 18 dojo tutorials, ten to a page
    s.append(Scene("dojo_page_2", routes(TOWN, DOJO, RIGHT)))
    for i in range(18):
        page, row = divmod(i, 10)
        s.append(Scene(f"dojo_{i + 1:02d}", routes(TOWN, DOJO, *[RIGHT] * page, pick(row), "120 -")))
    # the three dungeons, by a quest of each
    for name, q in (("oumagatouge", 1), ("oboro", 8), ("okufukaki", 16)):  # quest_N.enc, from 1
        # stop soon after the card: a level-1 hero dies in the later dungeons within seconds
        s.append(Scene(f"dungeon_{name}", ACCEPT, [quest_data(q)], then=into_dungeon))
        s.append(Scene(f"floor_card_{name}", ACCEPT, [quest_data(q)], then=to_floor_card))
    s += [
        Scene("dungeon_menu", DUNGEON, then=lambda g: g.play(MENU)),
        *[Scene(f"dungeon_menu_{n}", DUNGEON, then=lambda g, n=n: g.play(routes(MENU, *[DOWN] * n))) for n in range(1, 5)],
        Scene("exchange_items", DUNGEON, then=exchange_items),
        Scene("stairs", DUNGEON, then=late(dungeon([(0x2C5, b"\0"), (0x205, b"\1")], True), "60 -")),
        Scene("exchange", DUNGEON, then=late(dungeon([state(7)]), "120 -")),
        Scene("quest_clear", DUNGEON, then=late(dungeon([state(3), (0x1CC, b"\1")], True), "150 -")),
        Scene("go_home", DUNGEON, then=late(dungeon([state(3)]), "30 -")),
        Scene("chest", DUNGEON, then=lambda g: g.play(TO_CHEST)),
        Scene("game_over", DUNGEON, then=die),
        Scene("viewer", "", then=lambda g: None, proof=("viewer",)),
    ]
    return s + event_scenes()


def screen(g):
    return [g.word(a) for a in SCREEN_WORDS]


def run(scene, iso, flags, record):
    out = os.path.join(RUNS, scene.name)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(STATES, exist_ok=True)
    os.makedirs(SHOTS, exist_ok=True)
    state_path = os.path.join(STATES, scene.name + ".ppst")
    shot_path = os.path.join(SHOTS, scene.name + ".png")
    for p in (state_path, shot_path):
        if os.path.exists(p):
            os.remove(p)
    if scene.proof == ("viewer",):
        shots = viewer.show(out, ["ビューア確認"], iso=iso, state_path=state_path)
        shutil.copy(shots[0], shot_path)
        return None
    g = warp.Game(out, iso=iso, net=scene.net)
    try:
        for install in scene.hooks:
            install(g)
        g.play(scene.route)
        if scene.then:
            scene.then(g)
        shutil.copy(g.shot("s.png"), shot_path)
        got = None
        if scene.proof:
            with open(scene.proof[1], "rb") as f:
                want = f.read()
            if g.ws.mem(g.word(viewer.SCRIPT_PTR), len(want)) != want:
                raise RuntimeError("the loaded script is not " + os.path.basename(scene.proof[1]))
        else:
            got = screen(g)
            if not record and got != flags.get(scene.name):
                raise RuntimeError(f"screen words {got}, expected {flags.get(scene.name)}")
        if not scene.net:  # PPSSPP saves no states while networked
            g.save_state(state_path)
        return got
    finally:
        g.close()


def main():
    args = sys.argv[1:]
    if args[:1] == ["list"]:
        print(" ".join(s.name for s in scenes()))
        return
    if args[:1] != ["regen"]:
        sys.exit(__doc__)
    record = "--record" in args
    names = [a for a in args[1:] if a != "--record"]
    todo = [s for s in scenes() if not names or any(s.name.startswith(n) for n in names)]
    iso = os.environ.get("ROM_UNDER_TEST") or warp.ISO
    flags = {}
    if os.path.exists(FLAGS):
        with open(FLAGS, encoding="utf-8") as f:
            flags = json.load(f)
    failed = []

    def one(scene):
        for attempt in (1, 2):  # an emulator hang gets one retry
            try:
                return scene, run(scene, iso, flags, record), None
            except Exception as e:
                flaky = isinstance(e, (OSError, EOFError)) or "debugger port never opened" in str(e)
                if not flaky or attempt == 2:
                    return scene, None, traceback.format_exc(limit=2)

    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        for scene, got, err in ex.map(one, todo):
            print(("FAIL " if err else "ok   ") + scene.name, err or "", flush=True)
            if err:
                failed.append(scene.name)
            elif record and got:
                flags[scene.name] = got
    if record:
        with open(FLAGS, "w", encoding="utf-8", newline="\n") as f:
            json.dump(flags, f, indent=1, sort_keys=True)
    print(f"{len(todo) - len(failed)}/{len(todo)} scenes reached", ("; failed: " + " ".join(failed)) if failed else "")
    sys.exit(1 if failed or not todo else 0)


if __name__ == "__main__":
    main()
