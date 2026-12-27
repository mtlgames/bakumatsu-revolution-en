"""Savestates of a build's scenes, to start playtest sessions from (no state crosses builds).

    python -X utf8 tools/debug/states.py ISO OUTDIR NAME..     scenes matching NAME*, 4 at a time

Writes OUTDIR/<scene>.ppst, <scene>.png (what the state shows: read it, nothing else proves where it is) and
<scene>.memstick/, the memory stick that goes with the state (play.py --sav).
"""
import concurrent.futures
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenes
import visit
import warp


def save(scene, iso, out, folder):
    name, rest = visit.start_of(scene)
    run = os.path.join(out, "run", scene.name)
    shutil.rmtree(run, ignore_errors=True)
    g = visit.open_at(name, iso, run, folder, scene.net)
    try:
        for install in scene.hooks:
            install(g)
        if rest:
            g.play(rest)
        if scene.then:
            scene.then(g)
        shutil.copy(g.shot("s.png"), os.path.join(out, scene.name + ".png"))
        g.save_state(os.path.join(out, scene.name + ".ppst"))
    finally:
        g.close()
    memstick = os.path.join(run, "memstick")
    if not os.path.isdir(memstick):
        memstick = os.path.join(folder, name, "memstick")
    shutil.copytree(memstick, os.path.join(out, scene.name + ".memstick"), dirs_exist_ok=True)


def main():
    iso, out, names = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3:]
    todo = [s for s in scenes.scenes() if s.name != "viewer" and any(s.name.startswith(n) for n in names)]
    os.makedirs(out, exist_ok=True)
    folder = os.path.join(warp.ROOT, "work", "qa", "checkpoints", visit.digest(iso)[:12])
    os.makedirs(folder, exist_ok=True)
    for name in sorted({visit.start_of(s)[0] for s in todo} - {None}):
        visit.make_checkpoint(name, iso, folder)
    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda s: save(s, iso, out, folder), todo))
    print(f"{len(todo)} states in {out}")
    sys.exit(0 if todo else 1)


if __name__ == "__main__":
    main()
