"""Shoot scenes of a build without proofs or savestates: the marker tour.

    python -X utf8 tools/debug/visit.py ISO OUTDIR [NAME ...]     scenes matching NAME*, all by default, 4 at a time

Writes OUTDIR/<scene>.png and OUTDIR/<scene>.txt (every string drawn on that frame: drawlog.py). The stretches many
scenes share (CHECKPOINTS) are played once per build, from a cold boot, and the rest start from the state saved
there, so no state ever crosses builds. Exit 1 if a scene died.
"""
import concurrent.futures
import hashlib
import os
import shutil
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drawlog
import scenes
import warp

# shared prefixes, each played from the one before; a hook set on a scene may fire after CONFIRM or in the quest's
# accept, so scenes with hooks start from one of HOOKED
CHECKPOINTS = {"confirm": warp.CONFIRM, "town": warp.TOWN, "dungeon": scenes.DUNGEON, "buy": scenes.BUY,
               "deposit": scenes.DEPOSIT, "staff": scenes.STAFF, "equipped": scenes.EQUIPPED}
HOOKED = ("confirm", "town")


def split(route, names):
    """(the longest checkpoint among names that starts the route, or None; the rest of the route)."""
    fits = [n for n in names if (route + ";").startswith(CHECKPOINTS[n] + ";")]
    if not fits:
        return None, route
    best = max(fits, key=lambda n: len(CHECKPOINTS[n]))
    return best, route[len(CHECKPOINTS[best]) + 1:]


def start_of(scene):
    if scene.then is scenes.reload_title:  # reboots on what this very run saved
        return None, scene.route
    return split(scene.route, HOOKED if scene.hooks else CHECKPOINTS)


def digest(iso):
    with open(iso, "rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def make_checkpoint(name, iso, folder):
    """Make a checkpoint and the ones it starts from, unless this build has them already."""
    if os.path.exists(os.path.join(folder, name + ".ppst")):
        return
    before, rest = split(CHECKPOINTS[name], [n for n in CHECKPOINTS if n != name])
    if before:
        make_checkpoint(before, iso, folder)
    start = time.time()
    g = open_at(before, iso, os.path.join(folder, name), folder)
    try:
        g.play(rest)
        g.save_state(os.path.join(folder, name + ".ppst"))
    finally:
        g.close()
    print(f"checkpoint {name} {time.time() - start:.0f}s", flush=True)


def open_at(name, iso, run, folder, net=False):
    if not name:
        return warp.Game(run, iso=iso, net=net)
    return warp.Game(run, iso=iso, state=os.path.join(folder, name + ".ppst"),
                     memstick=os.path.join(folder, name, "memstick"), net=net)


def visit(scene, iso, out, folder):
    name, rest = start_of(scene)
    g = open_at(name, iso, os.path.join(out, "run", scene.name), folder, scene.net)
    try:
        for install in scene.hooks:
            install(g)
        if rest:
            g.play(rest)
        if scene.then:
            scene.then(g)
        shutil.copy(g.shot("s.png"), os.path.join(out, scene.name + ".png"))
        rows = drawlog.log(g, 2, windows=True)
        if len(rows) < 3:  # some dungeon windows are drawn every few frames
            rows = drawlog.log(g, 8, windows=True)
        with open(os.path.join(out, scene.name + ".txt"), "w", encoding="utf-8", newline="\n") as f:
            for caller, x, y, flags, text in rows:
                f.write(f"{caller if caller == 'window' else format(caller, '06x')}\t{x}\t{y}\t{flags:x}\t{text!r}\n")
    finally:
        g.close()


def main():
    iso, out, names = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
    todo = [s for s in scenes.scenes() if s.name != "viewer" and (not names or any(s.name.startswith(n) for n in names))]
    os.makedirs(out, exist_ok=True)
    folder = os.path.join(warp.ROOT, "work", "qa", "checkpoints", digest(iso)[:12])
    os.makedirs(folder, exist_ok=True)
    for name in sorted({start_of(s)[0] for s in todo} - {None}):
        make_checkpoint(name, iso, folder)
    failed = []

    def one(scene):
        start = time.time()
        for attempt in (1, 2):  # an emulator hang gets one retry
            try:
                visit(scene, iso, out, folder)
                return scene, f"{time.time() - start:.0f}s", None
            except Exception:
                if attempt == 2:
                    return scene, "", traceback.format_exc(limit=2)

    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        for scene, took, err in ex.map(one, todo):
            print(("FAIL " if err else "ok   ") + scene.name, err or took, flush=True)
            if err:
                failed.append(scene.name)
    sys.exit(1 if failed or not todo else 0)


if __name__ == "__main__":
    main()
