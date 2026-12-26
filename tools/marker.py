"""Marker text: what build.py --marker (text) and --stress (stress) put in place of every string.

A marker starts with the string's id, keeps its printf conversions and colour codes in order, has as many lines as
the original, and fills each line of running text with a ruler: words that end in their own pixel position, so a
screenshot shows how much of a line the box displays.
"""
import re

import latinfont

CODES = re.compile(r"@[0-9]r|@%%dr|%%|%-?\d*[ds]")
# boxes that hold running text, drawn at size 1 unless noted: fill the lines to this many pixels
RULER = {"event": 330, "item_desc": 330, "skill_desc": 330, "quest_desc": 330, "help_body": 330}


def ruler(start, pixels):
    """start, then words up to the given width: each number is the pixel where it ends."""
    line = start
    while True:
        at = latinfont.width(line + " 000")
        if at > pixels:
            return line
        line += f" {at:03}"


def stress():
    """A replacement for text(): "[nnn]" lines as wide as docs/boxes.tsv allows, on every line the box has."""
    import fit

    limits, room = fit.boxes(), {}
    for id_, group, entry in fit.strings():
        pixels, count, size = limits[group]
        if group == "log":
            pixels //= 2 if "%s" not in entry["jp"] else 1  # joined with a name, which width() counts
        if group == "popup":
            count = entry["jp"].count("[n]") + 1
        room[id_] = min(room.get(id_, (pixels, count, size, group)), (pixels, count, size, group))

    def line(start, pixels, group):
        def width(filler):
            return fit.width(fit.lines_of(start + "[" + filler + "]")[0], group, limits)

        filler = ""
        for char in "ni":
            while width(filler + char) <= pixels:
                filler += char
        return f"{start}[{filler}]" if filler else start + "n"

    def full(entry):
        if entry["id"] not in room or not entry["jp"].strip("　 "):
            return entry["jp"]
        pixels, count, _, group = room[entry["id"]]
        jp = entry["jp"].split("[n]")
        codes = ["".join(CODES.findall(jp[i])) if i < len(jp) else "" for i in range(count)]
        last = fit.LAST_LINE.get(group, pixels)
        out = "[n]".join(line(codes[i], last if i == count - 1 else pixels, group) for i in range(count))
        return out if entry.get("refs") != 0 else entry["jp"]

    return full


def text(entry):
    jp, box = entry["jp"], entry["box"]
    if not jp.strip("　 "):
        return jp  # padding
    codes = "".join(CODES.findall(jp))
    if box == "sfo":
        return "Marker build"
    if box in RULER:
        lines = jp.split("[n]")
        return "[n]".join(ruler(f"{entry['id']}.{i}" + (f" {codes}" if codes and not i else ""), RULER[box])
                          for i in range(len(lines)))
    head = entry["id"] + (" " + codes if codes else "")
    if entry.get("refs") == 0:  # no reference: it can't move out of its slot
        return head[:entry["size"]]
    return "[n]".join([head] + [f"line {i}" for i in range(1, jp.count("[n]") + 1)])
