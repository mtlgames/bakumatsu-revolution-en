"""String viewer: show any strings in the game's own dialogue box, from a cold boot.

    python -X utf8 tools/debug/viewer.py OUT "text" ["text" ...]     show the given strings
    python -X utf8 tools/debug/viewer.py OUT --id SOURCE:N[-M] ...   show strings from the game files (strings())
Each string is one box (split every 3 lines). OUT gets one PNG per box.

The opening event (station 0) is loaded as usual, then its dialogue records are replaced in memory with ours,
keeping the records that set up the portrait and name plate (docs/re/debug.md).
"""
import base64
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strings
import warp

AFTER_SIZE = 0x9432C  # in the event loader: v0 = the script file's size, about to allocate its buffer
LOADED = 0x90408  # read-complete callback of that load
SCRIPT_PTR = 0x20C0F0  # holds the script buffer's address
LINES = 3
OPENING = os.path.join(warp.ROOT, "work", "iso", "PSP_GAME", "USRDIR", "CDImage", "data", "event", "station",
                       "S0000.evt")


def record(op, args=b""):
    args += b"\0" * (-len(args) % 4)
    return struct.pack("<II", op, len(args)) + args


def boxes(texts):
    out = []
    for t in texts:
        lines = t.split("\n")
        out += [lines[i:i + LINES] for i in range(0, len(lines), LINES)]
    return out


def script(box_list):
    blob = open(OPENING, "rb").read()
    i = 0
    while struct.unpack_from("<I", blob, i)[0] != 0x4B:  # keep the set-up records before the first line
        i += 8 + struct.unpack_from("<I", blob, i + 4)[0]
    out = blob[:i]
    for lines in box_list:
        for line in lines:
            out += record(0x4B, (line or " ").encode("cp932", "replace") + b"\0")
        out += record(0x52)
    return out + record(0xD0)


def show(out, texts, hold=90, iso=warp.ISO, state_path=None):
    """Cold boot, show every box, one shot each. Returns the shot paths.
    state_path: save a state on the first box."""
    box_list = boxes(texts)
    data = script(box_list)
    g = warp.Game(out, iso=iso)
    done = []

    def size(game, addr):  # the file size sizes the buffer: make it ours
        game.set_reg("v0", len(data))

    def inject(game, addr):  # the file has been read into the buffer
        game.ws.call("memory.write", address=game.word(SCRIPT_PTR),
                     base64=base64.b64encode(data).decode())
        done.append(True)

    g.hook(AFTER_SIZE, size)
    g.hook(LOADED, inject)
    g.play(warp.NEW_GAME)
    if not done:
        g.close()
        raise RuntimeError("the event loader was never reached")
    shots = []
    for i, lines in enumerate(box_list):
        g.wait(hold + 8 * sum(len(x) for x in lines))  # the box types its text out: a press before the end only skips
        shots.append(g.shot(f"box{i:04d}.png"))
        if i == 0 and state_path:
            if g.ws.mem(g.word(SCRIPT_PTR), len(data)) != data:
                raise RuntimeError("the viewer's script is not the one loaded")
            g.save_state(state_path)
        g.play("8 circle;20 -")
    g.close()
    return shots


def main():
    out, args = sys.argv[1], sys.argv[2:]
    if args and args[0] == "--id":
        texts = []
        for spec in args[1:]:
            src, _, rng = spec.partition(":")
            a, _, b = rng.partition("-")
            texts += strings.strings(src)[int(a):int(b or a) + 1]
    else:
        texts = [a.replace("\\n", "\n") for a in args]
    print("\n".join(show(out, texts)))


if __name__ == "__main__":
    main()
