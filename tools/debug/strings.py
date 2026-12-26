"""Every text source of docs/re/text.md as a list of strings, for the string viewer.

    python -X utf8 tools/debug/strings.py             counts per source
    python -X utf8 tools/debug/strings.py SOURCE      list them with their ids
Sources: textdata, items, skills, quests, help, event, eboot.
"""
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from evt import records  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CD = os.path.join(ROOT, "work", "iso", "PSP_GAME", "USRDIR", "CDImage")


def read(*p):
    with open(os.path.join(CD, *p), "rb") as f:
        return f.read()


def z(b, off, end=None):
    s = b[off:end]
    return s.split(b"\0")[0].decode("cp932", "replace")


def textdata():
    b = read("text", "TextData.bin")
    out = []
    for i in range(struct.unpack_from("<I", b)[0]):
        o = e = struct.unpack_from("<I", b, 16 + 16 * i)[0]
        while e + 1 < len(b) and b[e:e + 2] != b"\0\0":
            e += 2
        out.append(b[o:e].decode("utf-16le"))
    return out


def table(path, stride, fields):
    b = read("data", *path)[4:]
    return [z(b, r + f, r + n) for r in range(0, len(b) - stride + 1, stride)
            for f, n in zip(fields, fields[1:] + [stride]) if z(b, r + f, r + n)]


def event():
    base = os.path.join(CD, "data", "event")
    out = []
    for d in ("board", "station", "terminal"):
        for n in sorted(os.listdir(os.path.join(base, d))):
            with open(os.path.join(base, d, n), "rb") as f:
                out += [a.split(b"\0")[0].decode("cp932") for _, op, a in records(f.read()) if op == 0x4B]
    return out


def eboot():
    with open(os.path.join(ROOT, "work", "recon", "eboot.elf"), "rb") as f:
        b = f.read()
    out = []
    for part in b[0x14E814:0x2228A3].split(b"\0"):
        try:
            s = part.decode("cp932")
        except UnicodeDecodeError:
            continue
        if re.search("[぀-ヿ一-龯]", s) and s.replace("\n", "").isprintable():
            out.append(s)
    return out


def help_pages():
    b = read("data", "help.dat")
    return [z(b, r + f, r + n) for r in range(0, len(b) - 323, 324) for f, n in ((4, 36), (36, 324))]


SOURCES = {
    "textdata": textdata,
    "items": lambda: table(["item", "itemall.dat"], 190, [4, 0x3E]),
    "skills": lambda: table(["skill", "skillall.dat"], 84, [2, 0x22]),
    "quests": lambda: table(["questlist", "ql.dat"], 250, [8, 0x28, 0xA8, 0xC8]),
    "help": help_pages,
    "event": event,
    "eboot": eboot,
}


def strings(source):
    return SOURCES[source]()


def main():
    if len(sys.argv) > 1:
        for i, s in enumerate(strings(sys.argv[1])):
            print(i, s.replace("\n", "\\n"))
    else:
        for name in SOURCES:
            print(name, len(strings(name)))


if __name__ == "__main__":
    main()
