"""Phase 6 in one command: every string and picture is English, checked, and every chapter passed its story review.

    python -X utf8 tools/translate_check.py

Runs batches.py check, gfx.py check and the story gate, side by side. The chapter files are written again from script/
first, so a line edited after its review fails the gate. The verdicts live in work/qa/story/ (not in git)."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORY = "work/qa/story"
CHAPTERS = ["tools/batches.py", "chapters", "--out", f"{STORY}/chapters"]
CHECKS = (["tools/batches.py", "check"], ["tools/gfx.py", "check"],
          ["tools/skill.py", "qa_gate.py", "check", f"{STORY}/manifest.tsv", f"{STORY}/verdicts",
           "--polish", "docs/polish.md"])


def run(cmd):
    # stdin=DEVNULL: a harness may start this with no valid stdin handle, which capture_output can't inherit (WinError 6)
    r = subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return cmd, r.returncode, (r.stdout + r.stderr).strip()


def main():
    failed = 0
    with ThreadPoolExecutor(3) as pool:
        for cmd, code, out in [run(CHAPTERS), *pool.map(run, CHECKS)]:
            print(f"{'ok  ' if code == 0 else 'FAIL'} {' '.join(cmd[:3])}: {out[-1500:] if code else out[-200:]}")
            failed += bool(code)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
