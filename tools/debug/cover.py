"""Which strings the tours showed: draw logs (visit.py, forced.py) turned into the skill's text coverage.

    python -X utf8 tools/debug/cover.py TOURDIR FORCEDIR      logs of the English build's two tours

Writes work/qa/cover/<scene>/log.txt ("TEXT <number>" per string shown), work/qa/strings.tsv (id, number) and
work/qa/text.tsv (id, group, jp, en), then runs the skill's textcover.py against docs/text_unshown.tsv. Exit 1 while a
string is neither shown nor waived there with its reason.

A string counts as shown when one frame drew every line of it, numbers and names filled in; pieces of joined messages
when they are part of a drawn line. Two strings with the same English are both counted: docs/boxes.tsv has a shot of
every box, so the pair differs in nothing a reader sees.
"""
import ast
import glob
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forced
import warp

import fit

OUT = os.path.join(warp.ROOT, "work", "qa", "cover")
STRINGS = os.path.join(warp.ROOT, "work", "qa", "strings.tsv")
EXPORT = os.path.join(warp.ROOT, "work", "qa", "text.tsv")
WAIVED = os.path.join(warp.ROOT, "docs", "text_unshown.tsv")
PIECES = {"log", "popup_item", "enemy_name", "item_name", "unit", "quantity_unit", "ailment", "element", "job_name",
          "element_change", "element_label", "room_name", "room_label"}


def drawn(path):
    """The lines a frame drew, for comparing."""
    out = set()
    with open(path, encoding="utf-8") as f:
        for row in f:
            caller, _, _, _, text = row.rstrip("\n").split("\t", 4)
            if caller != "window":
                out |= {forced.plain(x) for x in forced.spell(ast.literal_eval(text)).split("\n")}
    return out - {""}


def pattern(line):
    """A line of a string as it can be on screen: %s any name, %d a number of any width."""
    parts = re.split(r"(%s|%0?\d*d)", re.sub(r"@\dr|@%%dr", "", line))
    text = "".join(".+" if p == "%s" else r"\d+" if re.fullmatch(r"%0?\d*d", p) else re.escape(forced.plain(p)) for p in parts)
    return re.compile(text)


def scene_of(path, root):
    parts = os.path.relpath(path, root).replace("\\", "/").split("/")
    return parts[0].removesuffix(".txt")


def main():
    build = forced.Build(os.path.join(warp.ROOT, "build", "bakumatsu_en.iso"))
    forced.load_long(build)
    ids = [i for i, e in build.entries.items() if e["en"]]  # the rest stays as it was: script/keep_jp.txt says why
    groups = {}
    for id_, group, _ in fit.strings():
        groups.setdefault(id_, set()).add(group)
    exact, others = {}, []  # {line: [(id, index of the line)]}; strings that need a search
    lines_of = {}
    for id_ in ids:
        lines = [x for x in build.text(id_).split("[n]") if forced.plain(x)]
        lines_of[id_] = len(lines)
        for n, line in enumerate(lines):
            if "%s" in line or fit.NUMBER.search(line):
                others.append((id_, n, pattern(line).fullmatch))
            else:
                exact.setdefault(forced.plain(line), []).append((id_, n))
            if groups.get(id_, set()) & PIECES:
                others.append((id_, n, pattern(line).search))
    shutil.rmtree(OUT, ignore_errors=True)
    shown = {}
    for root in sys.argv[1:3]:
        for path in glob.glob(os.path.join(root, "**", "*.txt"), recursive=True):
            rows = drawn(path)
            hit = {x for row in rows for x in exact.get(row, ())}
            hit |= {(id_, n) for id_, n, find in others if any(find(row) for row in rows)}
            count = {}
            for id_, _ in hit:
                count[id_] = count.get(id_, 0) + 1
            shown.setdefault(scene_of(path, root), set()).update(i for i, n in count.items() if n == lines_of[i])
    number = {id_: n + 1 for n, id_ in enumerate(ids)}
    for scene, found in shown.items():
        os.makedirs(os.path.join(OUT, scene), exist_ok=True)
        with open(os.path.join(OUT, scene, "log.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.writelines(f"TEXT {number[i]:x}\n" for i in sorted(found, key=number.get))
    with open(STRINGS, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(f"{i}\t{n:x}\n" for i, n in number.items() if lines_of[i])
    with open(EXPORT, "w", encoding="utf-8", newline="\n") as f:
        f.write("id\tgroup\tjp\ten\n")
        f.writelines(f"{i}\t{e['box']}\t{e['jp']}\t{e['en']}\n" for i, e in build.entries.items())
    print(f"{len(shown)} scenes, {len(set().union(*shown.values()))} of {len(ids)} strings shown", flush=True)
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", os.path.join(warp.ROOT, "tools", "skill.py"), "textcover.py", OUT,
                             STRINGS, "--waive", WAIVED]).returncode)


if __name__ == "__main__":
    main()
