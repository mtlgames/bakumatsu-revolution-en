"""Phase 8 in one command: the build boots, every string was seen, popups are centred, every sheet passed its review.

    python -X utf8 tools/qa_check.py

Runs the smoke test, cover.py and centre.py on the last tours, and the visual-QA gate, side by side. The tours, sheets
and verdicts live in work/qa/ (not in git); the gate fails when the build or a sheet changed since its verdict."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QA = "work/qa"
CHECKS = (["tools/skill.py", "emu.py", "build/bakumatsu_en.iso", "--out", f"{QA}/smoke", "--frames", "900", "--smoke"],
          ["tools/debug/cover.py", f"{QA}/tour", f"{QA}/force"],
          ["tools/debug/centre.py", f"{QA}/force"],
          ["tools/skill.py", "qa_gate.py", "check", f"{QA}/manifest.tsv", f"{QA}/verdicts",
           "--polish", "docs/polish.md"])


def run(cmd):
    # stdin=DEVNULL: a harness may start this with no valid stdin handle, which capture_output can't inherit (WinError 6)
    r = subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return cmd, r.returncode, (r.stdout + r.stderr).strip()


def main():
    failed = 0
    with ThreadPoolExecutor(len(CHECKS)) as pool:
        for cmd, code, out in pool.map(run, CHECKS):
            print(f"{'ok  ' if code == 0 else 'FAIL'} {' '.join(cmd[:3])}: {out[-1500:] if code else out[-200:]}")
            failed += bool(code)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
