"""One-command check (the pre-commit hook runs it): every tests/test_*.py, one process per file, in parallel.

    python -X utf8 tools/check.py

Exit 1 if any file fails. Emulator runs don't belong here (keep it under a minute)."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(cmd):
    # stdin=DEVNULL: a harness may start this with no valid stdin handle, which capture_output can't inherit (WinError 6)
    r = subprocess.run(cmd, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return cmd[-1], r.returncode, (r.stdout + r.stderr).strip()


def main():
    tests = sorted((ROOT / "tests").glob("test_*.py"))
    if not tests:
        sys.exit("no tests found")
    jobs = [[sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider", f"tests/{t.name}"]
            for t in tests]
    failed = 0
    with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        for name, code, out in pool.map(run, jobs):
            print(f"{'ok  ' if code == 0 else 'FAIL'} {name}")
            if code:
                failed += 1
                print(out)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
