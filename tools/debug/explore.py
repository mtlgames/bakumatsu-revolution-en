"""Try routes from one savestate and sheet the results (for finding menu routes).

    python -X utf8 tools/debug/explore.py STATE OUT "name=ROUTE" ...
Each route is played from STATE; OUT/<name>.png is the last screen.
"""
import concurrent.futures
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warp


def main():
    state, out = sys.argv[1:3]

    def one(spec):
        name, route = spec.split("=", 1)
        g = warp.Game(os.path.join(out, "_" + name), state=state)
        g.play(route)
        os.replace(g.shot("s.png"), os.path.join(out, name + ".png"))
        g.close()

    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        list(ex.map(one, sys.argv[3:]))


if __name__ == "__main__":
    main()
