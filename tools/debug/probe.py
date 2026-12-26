"""Breakpoint probe on a cold boot: print registers each time a function is hit, while playing a route.

    python -X utf8 tools/debug/probe.py OUT "ROUTE" ADDR[,ADDR..] [FRAMES]
ADDR is an EBOOT virtual address (hex), as tools/mipsdis.py prints it.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warp

REGS = ("a0", "a1", "a2", "a3", "ra")


def main():
    out, route, addrs = sys.argv[1:4]
    g = warp.Game(out)

    def show(game, addr):
        print(f"frame {game.frame()} hit {addr:x}: " + " ".join(f"{r}={game.reg(r):x}" for r in REGS))

    for a in addrs.split(","):
        g.hook(int(a, 16), show)
    g.play(route)
    if len(sys.argv) > 4:
        g.wait(int(sys.argv[4]))
    g.shot("probe.png")
    g.close()


if __name__ == "__main__":
    main()
