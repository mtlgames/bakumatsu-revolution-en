"""Which strings does a scene draw, where, and from which code? Hooks the print calls for a few frames.

    python -X utf8 tools/debug/drawlog.py STATE.ppst|NAME [FRAMES=2]     NAME = a scene of work/states/

Library: log(game, frames) -> [(caller vaddr, x, y, flags, text)] of every string drawn, in drawing order,
each once. Flags: bits 8-11 the size (SIZES), bits 12-15 no half-width. windows=True adds a row ("window", x, y, 0,
"X Y") per window, in drawing order: its top left and bottom right corner sprites (16x16).
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warp

PRINT_XY, PRINT_POS, MEASURE = 0x2A130, 0x29ED8, 0x2A3D4  # the three entries; ra = the calling code
DRAW_XY, DRAW_POS = 0x2A554, 0x2ABD4  # the formatted string about to be drawn
SIZES = (0.88, 0.80, 0.62, 1.0, 0.70)
SPRITE, SPRITE_CALL = 0x2BABC, 0xA4954  # draw a sprite (a2 = its x, y, w, h), and the UI's call of it
FRAME_FIRST, FRAME_LAST = 0x45E5C, 0x45F20  # the window frame's calls for its top left and bottom right corner


def signed12(v):
    v &= 0xFFF
    return v - 0x1000 if v & 0x800 else v


def cstring(g, address, limit=512):
    return g.ws.mem(address, limit).split(b"\0")[0].decode("cp932", "replace")


def log(g, frames=2, windows=False):
    out, caller = [], [0]

    def entry(game, addr):
        caller[0] = game.reg("ra") - warp.LOAD - 8

    def add(x, y, flags, text):
        row = (caller[0], x, y, flags, text)
        if row not in out:
            out.append(row)

    def draw_xy(game, addr):
        add(signed12(game.reg("a1")), signed12(game.reg("a2")), game.reg("t0"), cstring(game, game.reg("a0")))

    def draw_pos(game, addr):
        pos = game.reg("a1")
        add(signed12(pos), signed12(pos >> 12), game.reg("a2"), cstring(game, game.reg("a0")))

    corner = [0, 0]

    def sprite(game, addr):
        """A window frame is four 16x16 corner sprites; the first and the last give its rectangle."""
        if game.reg("ra") - warp.LOAD - 8 != SPRITE_CALL:
            return
        stack = struct.unpack("<64I", game.ws.mem(game.reg("sp"), 256))
        site = next((v - warp.LOAD - 8 for v in stack if v - warp.LOAD - 8 in (FRAME_FIRST, FRAME_LAST)), None)
        if site is None:
            return
        x, y = struct.unpack("<2i", game.ws.mem(game.reg("a2"), 8))
        if site == FRAME_FIRST:
            corner[:] = x, y
        elif ("window", *corner, 0, f"{x} {y}") not in out:
            out.append(("window", *corner, 0, f"{x} {y}"))

    hooks = {PRINT_XY: entry, PRINT_POS: entry, DRAW_XY: draw_xy, DRAW_POS: draw_pos}
    if windows:
        hooks[SPRITE] = sprite
    for addr, fn in hooks.items():
        g.hook(addr, fn)
    g.wait(frames)
    for addr in hooks:
        g.unhook(addr)
    return out


def main():
    state = sys.argv[1]
    if not state.endswith(".ppst"):
        state = os.path.join(warp.ROOT, "work", "states", state + ".ppst")
    frames = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    out = os.path.join(warp.ROOT, "work", "qa", "drawlog", os.path.basename(state)[:-5])
    g = warp.Game(out, iso=os.environ.get("ROM_UNDER_TEST") or warp.ISO, state=state)
    try:
        g.wait(2)
        for caller, x, y, flags, text in log(g, frames, windows=True):
            print(f"{caller if caller == 'window' else format(caller, '06x')} x={x} y={y} flags={flags:x} {text!r}")
    finally:
        g.close()


if __name__ == "__main__":
    main()
