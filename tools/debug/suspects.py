"""Which marker string breaks something? Splits the strings four ways, builds and tests each part, narrows down.

    python -X utf8 tools/debug/suspects.py SCENE X,Y,W,H [BOX ...]

A part is bad when the crop of SCENE's shot differs from the build without any marker (or the run dies). BOX limits
the strings looked at (gametext's box names). Prints the culprit ids; each round is four builds and boots at once.
"""
import concurrent.futures
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools"), ROOT]
import warp  # noqa: E402,F401  (puts the skill's scripts on the path)
import sheet  # noqa: E402

import build  # noqa: E402
import extract  # noqa: E402
import gametext  # noqa: E402
import iso9660  # noqa: E402
import marker  # noqa: E402
import visit  # noqa: E402

WORK = os.path.join(ROOT, "work", "qa", "suspects")


def crop(png, box):
    w, h, bpp, rows = sheet.read_png(png)
    x, y, cw, ch = box
    return [bytes(rows[j][x * bpp:(x + cw) * bpp]) for j in range(y, y + ch)]


def shoot(name, ids, scene, box):
    iso = os.path.join(WORK, name + ".iso")
    out = os.path.join(WORK, name)
    shutil.rmtree(out, ignore_errors=True)
    iso9660.patch(str(build.ISO), iso, build.collect(lambda e: marker.text(e) if e["id"] in ids else e["jp"]))
    try:
        cmd = [sys.executable, "-X", "utf8", os.path.join(HERE, "visit.py"), iso, out, scene]
        png = os.path.join(out, scene + ".png")
        for _ in range(2):  # a lost emulator gets one retry
            with open(os.path.join(WORK, name + ".log"), "w", encoding="utf-8") as log:
                subprocess.run(cmd, stdout=log, stderr=log)
            if os.path.exists(png):
                return crop(png, box)
        return None
    finally:
        shutil.rmtree(os.path.join(ROOT, "work", "qa", "checkpoints", visit.digest(iso)[:12]), ignore_errors=True)
        os.remove(iso)


def main():
    scene, box, boxes = sys.argv[1], [int(v) for v in sys.argv[2].split(",")], sys.argv[3:]
    os.makedirs(WORK, exist_ok=True)
    entries = gametext.run(*extract.originals()).entries.values()
    todo = [[e["id"] for e in entries if not boxes or e["box"] in boxes]]
    good = shoot("base", set(), scene, box)
    assert good, "the build without markers failed too"
    found = []
    while todo:
        ids = todo.pop()
        size = -(-len(ids) // 4)
        parts = [ids[i:i + size] for i in range(0, len(ids), size)]
        # building parks fd 1 for the whole process, so builds go one by one inside a pool of processes
        with concurrent.futures.ProcessPoolExecutor(4) as ex:
            jobs = [ex.submit(shoot, f"part{i}", set(p), scene, box) for i, p in enumerate(parts)]
            for part, job in zip(parts, jobs):
                got = job.result()
                if got != good:
                    why = "looks different" if got else "no shot"
                    print(f"bad ({why}): {len(part)} strings, {part[0]}..{part[-1]}", flush=True)
                    (found if len(part) == 1 else todo).append(part)
    print("culprits:", *(p[0] for p in found))


if __name__ == "__main__":
    main()
