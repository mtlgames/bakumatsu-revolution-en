"""Which box every string is drawn in, and whether its English fits there.

    python -X utf8 tools/fit.py             pixel widths and line counts of every "en" (tests run this)
    python -X utf8 tools/fit.py --boxes     also: every group has a measured box with a shot (the skill's boxes.py)
    python -X utf8 tools/fit.py --list ID   the groups and budget of the ids that start with ID

docs/boxes.tsv holds one measured row per group: pixels of a line at the group's text size, lines, size. The groups are
the "box" fields of script/ for the data tables; TEXTDATA and EBOOT below sort the menu and program strings by the
place that draws them. A string drawn in two places is in both groups and obeys the smaller budget.
"""
import glob
import json
import os
import re
import subprocess
import sys

import gametext
import latinfont
import vwf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOXES = os.path.join(ROOT, "docs", "boxes.tsv")
TEXT = os.path.join(ROOT, "work", "TEXT.tsv")
CODES = re.compile(r"@[0-9]r|@%%dr")
# data strings with a second, tighter box: the four orbs of the attribute screen
ALSO = {f"item_{n:03}_name": ("item_orb",) for n in range(9, 13)}
# recipe scrolls: never gear or a material, so they miss the tightest lists of item_name
SCROLLS = {f"item_{n}_name" for n in range(296, 441)}
# the widest value the game puts in each %d of a string, in order (a counter it may never cap gets six digits); a %s
# is a name of the box NAMES says
NUMBER = re.compile(r"%0?\d*d")
COUNT = 999999
NUMBERS = {"eb_152538": (COUNT,), "eb_159914": (COUNT,), "eb_15a784": (COUNT,), "eb_15a34c": (999,),  # money, rarity
           "eb_1594d8": (COUNT,), "eb_1594f0": (COUNT,), "eb_159528": (COUNT,), "eb_159550": (COUNT,),  # profile
           "eb_159574": (COUNT,), "eb_159508": (27, 27, 100),  # quests done of the 27 in ql.dat, and in percent
           "eb_159834": (4,)}  # players in a room
NAMES = {"log": "item_scroll", "popup_item": "element_change", "popup_job": "job_name"}
# profile rows: the value is drawn right after its label (x 76), up to the panel's inner edge (x 432)
PROFILE_ROOM = 432 - 76
PROFILE_ROWS = (("eb_1594e0", "eb_1594d8"), ("eb_1594f8", "eb_1594f0"), ("eb_159518", "eb_159508"),
                ("eb_159530", "eb_159528"), ("eb_159540", "eb_159528"), ("eb_15955c", "eb_159550"),
                ("eb_159580", "eb_159574"), ("eb_15959c", "eb_159574"))
# Dungeon messages the game joins from pieces at run time, one line of the log box each. {actor} is the hero, an ally
# or an enemy; heroes use items, enemies skills.
HERO = 6 * 14  # the name entry takes six characters, at most a full cell each
MESSAGES = (
    "{actor} 15a564 {ailment} 15a568", "{actor} 15a564_cured {ailment} 15a634", "{hero} 15a564_uses {item} 15a5f0",
    "{enemy} 15a564_uses {skill} 15a5f0", "{actor} 15a5fc {number} 15a608", "{actor} 15a614 {number} 15a608",
    "{actor} 15a61c", "{actor} 15a304", "{actor} 15a30c", "{actor} 15a320", "{actor} 15a32c", "{actor} 15a33c",
    "{actor} 15a594", "{actor} 15a514", "{actor} 152250", "{actor} 1525f8", "{actor} td_093", "{actor} td_094",
    "{actor} td_095", "{actor} td_096", "{actor} td_098", "{actor} td_099", "{actor} td_100", "{number} 15a2ec",
    "{number} 15a57c", "{item} 15a5bc", "{item} 15a674", "{ailment} 15a5c8", "1522cc {number} 1522d4")
AILMENTS = ("eb_15a2a0", "eb_15a2a4", "eb_15a2ac", "eb_15a2b4")
LAST_LINE = {"event": 236}  # the page-turn petal sits at the end of the last of three lines

# ids "td_NNN": numbers and ranges
TEXTDATA = {
    "vault_ask": "46 47", "vault_done": "48 49",
    "popup": "6-10 13-39 50 60-85 105 108-112 118-124 128-131",
    "menu": "44 45 114-116", "title": "125-127", "heading": "41-43 117", "menu_hint": "51-59", "quest_label": "86-88",
    "log": "89-100", "job_hint": "101-103", "popup_job": "104", "item_name": "106", "item_desc": "107", "cost": "113",
    "unit": "40",
}
# ids "eb_XXXXXX": file offsets, in hex
EBOOT = {
    "menu": "151c94 151c9c 151ca0 151ca8 151cb0 151cbc 151cc8 151e04 151e0c 151e14 151e20 151e28 151e30 1524d0 1524d8 "
            "158f78 158f80 158f88 158f94 158f9c 158fac 158fbc 158fc4 158fd4 158fe0 158fec 158ff4 158ffc 159004 15900c "
            "15901c 159028 159030 1596ec 1596f8 159950 15995c 159968 159be4 159bec 159bf8",
    "action": "151ff4 151ffc 152004 15200c 152018",
    "title": "151e20 151e28 151e30 151f80 1599ac 159c0c 159c04",
    "title_shop": "159af0 159af8 159b00", "title_dojo": "15931c", "title_rooms": "159704",
    "heading": "151c20 151e54 151e74 151e98 1520a0 1520e8 15206c 15250c 152544 15255c 15942c 1599b4 159c14 159c28 "
               "159cd8 15980c 1598e4",
    "head_material": "151e30", "success": "151e38", "head_cost": "152074", "head_count": "151cf0",
    "item_stat": "151d18 151d20 151d28 151d30 151d5c 151d68 151d74 151d80 151d98",
    "item_line": "151d38 151d44", "item_element": "151d8c", "job_letter": "151d50 151d54 151d58",
    "element": "151cf8 151cfc 151d00 151d04 151d08 151d0c", "ailment": "151bc0 151bc8 151bcc 151bd4 151bdc 151d10",
    "element_change": "157dcc 157dd0 157dd4 157dd8 157ddc", "element_label": "151e80",
    "money": "151c10", "unit": "151c18 151e50 152558 159a14", "reward": "152538 159914", "unit_price": "159b10",
    "status_label": "1520a8 1520b0 1520b8", "status_stat": "1520c0 1520c4 1520cc 1520d4 1520dc 1520e0",
    "yes": "15211c 151220 1598d4", "no": "152124 151228 1598dc",
    "quest_head": "159944 159950", "quest_rank": "1599a0",
    "quest_label": "1599f0 1599fc 159a08 1598f0 1598fc 159908", "result_label": "152518 152528",
    "create_label": "159168 159170 159178", "create_value": "159160 159164 159180 15918c",
    "create_hint": "1591b0", "keyboard": "15913c 159334",
    "job_name": "159038 159040 159048 159050 159058 159060 159068 159070 159074 15907c",
    "profile_job": "159040 159048 159050",
    "job_stat":"159440 159448 15944c 159454 159460 159464 15946c 159470",
    "profile_label": "15949c 1594a4 1594ac 1594b8", "profile_comment": "1594c0", "profile_usage": "1595b8",
    "profile_record": "1594e0 1594f8 159518 159530 159540 15955c 159580 15959c",
    "profile_value": "1594d8 1594f0 159508 159528 159550 159574",
    "friends_head": "1593a4 1593ac 1593b4", "friends_note": "1593c0",
    "store_count": "159c3c 159c48 159cf0",
    "room_hint": "159734", "room_label": "159758 1598a8 1598b8", "room_empty": "159760",
    "room_members": "159814", "room_left": "15981c 15983c 159848", "room_count": "159834", "room_message": "159850 159870 15991c",
    "room_name": "159fd4 159fdc 159fe4 159fec 159ff4 159ffc 15a004 15a00c 15a014 15a01c 15a024 15a02c 15a034 15a03c "
                 "15a044 15a04c 15a054 15a05c",
    "quantity": "151da4", "quantity_unit": "151dc0 159cec",
    "create_confirm": "159194", "popup": "151bf8 1591c8 1591e8 159204 15989c 1598c4 159978 1599c0 1599d8 159a18 159b14 159b34 159b48 "
             "159b6c 159b90 159c54 159c6c 159c80 159c94 159ca4 159cbc 159d00 159d24 159d60 159ee8 159f34",
    "popup_item": "151e64 151ea8 1595e8 151eb0 151ecc 151ef4 151f88 151fa0 151fb8 151fd8 159bb0 159bc4",
    "log": "152250 15225c 152278 15228c 15229c 1522b4 1522cc 1522d4 1522e4 1523dc 1523f8 1525e0 1525f8 15a2a0 15a2a4 "
           "15a2ac 15a2b4 15a2ec 15a304 15a30c 15a320 15a32c 15a33c 15a34c 15a35c 15a378 15a388 15a39c 15a3bc 15a3d4 "
           "15a3ec 15a404 15a420 15a438 15a450 15a468 15a484 15a49c 15a4b8 15a4d0 15a4e8 15a4fc 15a514 15a52c 15a544 "
           "15a554 15a564 15a564_uses 15a564_cured 15a568 15a57c 15a594 15a5a0 15a5bc 15a5c8 15a5dc 15a5f0 15a5fc 15a608 15a614 15a61c 15a634 "
           "15a644 15a65c 15a674 15a784",
}
# Punctuation, digits and conversions with nothing to translate, and the numerals of the room list
SYMBOLS = ("15037c 151e48 151e94 151eac 151ee0 151f9c 15212c 152134 15213c 152144 152550 157eb8 1593e8 159400 15945c "
           "159bdc 159624 15962c 159634 15963c 159644 15964c 159654 15965c 159664 15966c 159674 159680 15968c 159698 "
           "1596a4 1596b0 1596bc 1596c8 1596d4 1596e0")
# Never drawn by the game: no code refers to them, they go to the debug log, their screen has no caller, or they name
# a dungeon record (no dungeon scene's draw log has them: the name on screen is a picture)
UNDRAWN = ("14ec8c 14eddc 15032c 150358 150374 150948 150b8c 150c5c 1511a8 151cd8 152024 159358 15937c 159484 15b97c "
           "15bac4 15bad8 15baf8 15bcf0 15bd10 15bd6c 15bd8c 15be1c 15be3c 15be94 15beb4 15bf28 15bf48 15bf9c "
           "1525bc 1525c4 1525cc 1525d4 1526bc 1526d0 1526dc 1526f0 152708")
SYSTEM = "159df4"  # shown by the PSP's own menu, in the save's details
TEXTDATA_SYSTEM = "0-5 11 12"  # save names for the PSP's own dialog, and names of a school no code shows


def numbers(spec):
    for part in spec.split():
        low, _, high = part.partition("-")
        yield from range(int(low), int(high or low) + 1)


def groups_of():
    """{id of a program or menu string: [groups]}; [] for those that need none."""
    out = {}
    for group, spec in TEXTDATA.items():
        for n in numbers(spec):
            out.setdefault(f"td_{n:03}", []).append(group)
    for group, spec in EBOOT.items():
        for at in spec.split():
            out.setdefault("eb_" + at, []).append(group)
    for at in f"{SYMBOLS} {UNDRAWN} {SYSTEM}".split():
        assert "eb_" + at not in out, at
        out["eb_" + at] = []
    for n in numbers(TEXTDATA_SYSTEM):
        assert f"td_{n:03}" not in out, n
        out[f"td_{n:03}"] = []
    return out


def data_groups(entry):
    """The groups of an entry of the data tables, whose "box" field names its group."""
    if entry["id"] in SCROLLS:
        return ["item_scroll"]
    return [entry["box"], *ALSO.get(entry["id"], ())]


def entries():
    for path in sorted(glob.glob(os.path.join(ROOT, "script", "**", "*.json"), recursive=True)):
        with open(path, encoding="utf-8") as f:
            yield from json.load(f)


def strings():
    """[(id, group, entry)] of every string the game draws, once per group. Fails on a string no list names."""
    known, out, lost, used = groups_of(), [], [], set()
    for entry in entries():
        if entry["box"] in ("eboot_debug", "sfo"):
            continue
        if entry["box"] in ("eboot", "textdata"):
            if entry["id"] not in known:
                lost.append(entry["id"])
                continue
            used.add(entry["id"])
            groups = known[entry["id"]]
        else:
            groups = data_groups(entry)
        out += [(entry["id"], group, entry) for group in groups]
    if lost or known.keys() - used:
        sys.exit(f"tools/fit.py: strings in no group: {lost}; ids that don't exist: {sorted(known.keys() - used)}")
    return out


def boxes():
    """{group: (pixels, lines, size)}"""
    out = {}
    with open(BOXES, encoding="utf-8") as f:
        for line in f:
            if line.strip() and not line.startswith("#"):
                group, _, pixels, _, _, lines, size = line.rstrip("\n").split("\t")
                out[group] = int(pixels), int(lines), int(size)
    return out


def lines_of(text, id_=None):
    """The lines as drawn: colour codes gone, the numbers of string id_ at their widest."""
    values = iter(NUMBERS.get(id_, ()))
    text = NUMBER.sub(lambda m: m[0] % next(values, 999), CODES.sub("", text))
    return text.replace("%%", "%").split("[n]")


def game_look(text):
    """Whether the hook leaves a converted string to the game: digits and no letter (vwf.CONVERT_STUB)."""
    return bool(re.search(r"\d", text)) and not re.search("[A-Za-z]", text)


def width(line, group, limits, plain=None):
    """Pixels of a line from lines_of in a group's box, each %s as wide as the longest name it can hold. plain: the
    whole string is drawn in the game's own look, a full cell per character (the profile and room screens, the only
    places that draw such a string, ask for full cells)."""
    size = limits[group][2]
    if game_look(line) if plain is None else plain:
        return len(line) * int(latinfont.CELL_W * latinfont.SIZES[size][0])
    name = limits[NAMES[group]][0] if group in NAMES else 0
    return latinfont.width(line.replace("%s", ""), size) + name * line.count("%s")


def assembled(rows, limits):
    """Problems of texts the game puts side by side: dungeon messages in the log box, profile labels and values."""
    found = {id_: e for id_, _, e in rows if e.get("en")}
    pixels, _, size = limits["log"]

    def wide(text, id_=None):
        return latinfont.width("".join(lines_of(text, id_)), size)

    def widest(prefix, group=None):
        return max(wide(e["en"]) for id_, g, e in rows
                   if id_.startswith(prefix) and e.get("en") and (group is None or g == group))

    enemy, hero = widest("enemy_"), HERO
    fill = {"hero": hero, "enemy": enemy, "actor": max(hero, enemy), "item": widest("item_", "item_name"),
            "skill": widest("skill_", "skill_name"), "number": wide("9999"),
            "ailment": max(wide(found[i]["en"]) for i in AILMENTS)}
    out = []
    for message in MESSAGES:
        total = 0
        for part in message.split():
            if part[0] == "{":
                total += fill[part[1:-1]]
            else:
                id_ = part if part.startswith("td_") else f"eb_{part}"
                total += wide(found[id_]["en"], id_)
        if total > pixels:
            out.append(f"message {message}: up to {total} px, the log box shows {pixels}")
    for label, value in PROFILE_ROWS:
        parts = [(i, lines_of(found[i]["en"], i)[0]) for i in (label, value)]
        total = sum(width(line, "profile_value", limits) for _, line in parts)
        if total > PROFILE_ROOM:
            out.append(f"{label} + {value}: {total} px, the panel shows {PROFILE_ROOM}")
    return out


def problems(rows, limits):
    out = []
    for id_, group, entry in rows:
        en = entry.get("en")
        if not en:
            continue
        pixels, count, _ = limits[group]
        size = len(gametext.stored(en, "utf-16le")) // 2 if entry["box"] == "textdata" else len(gametext.stored(en))
        if size > vwf.MENU_LIMIT:
            out.append(f"{id_}: {size} bytes, the game draws {vwf.MENU_LIMIT}")
        if (n := len(NUMBER.findall(CODES.sub("", en)))) and n !=len(NUMBERS.get(id_, ())):
            out.append(f"{id_}: {n} numbers, fit.NUMBERS gives the widest of {len(NUMBERS.get(id_, ()))}")
        lines = lines_of(en, id_)
        plain = game_look("".join(lines))
        count = max(count, entry["jp"].count("[n]") + 1) if group == "popup" else count
        if len(lines) > count:
            out.append(f"{id_}: {len(lines)} lines, {group} shows {count}")
        for i, line in enumerate(lines):
            limit = min(pixels, LAST_LINE.get(group, pixels)) if i == count - 1 else pixels
            if (wide := width(line, group, limits, plain)) > limit:
                out.append(f"{id_}: {wide} px, {group} shows {limit}: {line}")
    return out


def write_text(rows):
    os.makedirs(os.path.dirname(TEXT), exist_ok=True)
    count = {}
    with open(TEXT, "w", encoding="utf-8", newline="\n") as f:
        for id_, group, entry in rows:
            count[id_] = count.get(id_, 0) + 1
            name = id_ if count[id_] == 1 else f"{id_}#{count[id_]}"
            texts = ("\\n".join(lines_of(entry.get(k) or "", id_)).replace("\t", " ") for k in ("jp", "en"))
            f.write("\t".join((name, group, *texts)) + "\n")


def main():
    rows, limits = strings(), boxes()
    if "--list" in sys.argv:
        prefix = sys.argv[sys.argv.index("--list") + 1]
        for id_, group, entry in rows:
            if id_.startswith(prefix):
                print(id_, group, *limits[group], entry["jp"], sep="\t")
        return
    missing = {g for _, g, _ in rows} - limits.keys()
    if missing:
        sys.exit(f"docs/boxes.tsv has no row for {sorted(missing)}")
    bad = problems(rows, limits) + assembled(rows, limits)
    for p in bad:
        print(p)
    print(f"fit: {len(rows)} strings in {len(limits)} boxes, {len(bad)} problems")
    if "--boxes" in sys.argv:
        write_text(rows)
        code = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "skill.py"), "boxes.py", TEXT,
                               BOXES, "--root", ROOT]).returncode
        bad = bad or code
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
