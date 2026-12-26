"""Event scripts (event/**/*.evt): a flat list of (u32 opcode, u32 length, args) records (docs/re/events.md).

    python -X utf8 tools/evt.py dump FILE.evt        one record per line
    python -X utf8 tools/evt.py ops DIR              opcode histogram with sample args, fails on a bad file
"""
import collections
import struct
import sys
from pathlib import Path

TEXT_OPS = {0x4B}


def records(blob):
    """[(offset, opcode, args)]; raises ValueError if the records don't cover the file exactly."""
    out, i = [], 0
    while i < len(blob):
        if i + 8 > len(blob):
            raise ValueError(f"truncated record header at {i:#x}")
        op, size = struct.unpack_from("<II", blob, i)
        if i + 8 + size > len(blob) or op > 0xFFFF:
            raise ValueError(f"bad record at {i:#x}: op {op:#x} size {size:#x}")
        out.append((i, op, blob[i + 8:i + 8 + size]))
        i += 8 + size
    return out


def show(args):
    s = args.rstrip(b"\0")
    try:
        t = s.decode("cp932")
        if t.isprintable():
            return repr(t)
    except UnicodeDecodeError:
        pass
    return args.hex(" ")


def main():
    cmd, path = sys.argv[1], Path(sys.argv[2])
    if cmd == "dump":
        for off, op, args in records(path.read_bytes()):
            print(f"{off:05x} {op:02x} {show(args)}")
        return
    count, sample = collections.Counter(), {}
    files = sorted(path.rglob("*.evt"))
    for p in files:
        try:
            for _, op, args in records(p.read_bytes()):
                count[op] += 1
                sample.setdefault(op, {}).setdefault((len(args), show(args)), p.name)
        except ValueError as e:
            print(p.name, e)
    print(len(files), "files")
    for op in sorted(count):
        ex = list(sample[op])
        print(f"{op:02x} n={count[op]} lens={sorted({n for n, _ in ex})[:8]} ex={[t for _, t in ex[:3]]}")


if __name__ == "__main__":
    main()
