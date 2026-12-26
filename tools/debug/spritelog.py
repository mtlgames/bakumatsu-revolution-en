"""Which cut-outs of which picture does the game draw? Hooks the sprite call in every scene of the tour.

    python -X utf8 tools/debug/spritelog.py ISO OUT.tsv [NAME ...]

One row per picture and source rectangle: picture (width x height and a checksum of its first pixels), u v w h, how
often, a place on screen, size on screen, scenes. Uses the checkpoints of visit.py, so tour that build first.
"""
import concurrent.futures
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenes
import visit
import warp

SPRITE = 0x2BABC  # a2 -> x y w h on screen, a3 -> u v w h in the picture, t0 -> the picture


def log(scene, iso, folder, out):
    name, rest = visit.start_of(scene)
    g = visit.open_at(name, iso, os.path.join(out, scene.name), folder, scene.net)
    seen = {}
    try:
        for install in scene.hooks:
            install(g)
        if rest:
            g.play(rest)
        if scene.then:
            scene.then(g)

        def sprite(game, addr):
            place = struct.unpack("<4i", game.ws.mem(game.reg("a2"), 16))
            cut = struct.unpack("<4i", game.ws.mem(game.reg("a3"), 16))
            texture = zlib.crc32(game.ws.mem(game.reg("t0"), 16)) & 0xFFFF
            seen.setdefault((texture, cut), (place, game.reg("ra") - warp.LOAD - 8))

        g.hook(SPRITE, sprite)
        g.wait(2)
        g.unhook(SPRITE)
    finally:
        g.close()
    return seen


def main():
    iso, out, names = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
    todo = [s for s in scenes.scenes() if s.name != "viewer" and (not names or any(s.name.startswith(n) for n in names))]
    folder = os.path.join(warp.ROOT, "work", "qa", "checkpoints", visit.digest(iso)[:12])
    rows, run = {}, os.path.join(warp.ROOT, "work", "qa", "spritelog")
    os.makedirs(run, exist_ok=True)

    def one(scene):
        try:
            return scene, log(scene, iso, folder, run)
        except Exception as err:
            return scene, err

    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for scene, seen in pool.map(one, todo):
            if isinstance(seen, Exception):
                print("FAIL", scene.name, repr(seen)[:200], flush=True)
                continue
            for (texture, cut), (place, _) in seen.items():
                rows.setdefault((cut, texture), []).append((scene.name, place))
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for (cut, texture), hits in sorted(rows.items()):
            f.write("\t".join((f"{texture:04x}", " ".join(map(str, cut)), str(len(hits)), " ".join(map(str, hits[0][1])),
                               " ".join(h[0] for h in hits[:4]))) + "\n")
    print(len(rows), "cut-outs")


if __name__ == "__main__":
    main()
