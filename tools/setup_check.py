"""Phase 0 check: build, then doctor.py with the guard and the smoke command from AGENTS.md. Exit 0 only if both pass.

    python -X utf8 tools/setup_check.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SMOKE = "python -X utf8 tools/skill.py emu.py build/bakumatsu_en.iso --out work/qa/smoke --frames 900 --smoke"


def main():
    build = subprocess.run([sys.executable, "-X", "utf8", "build.py"], cwd=ROOT)
    if build.returncode:
        sys.exit("build failed")
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "doctor.py", ".", "--guard",
                             "--smoke", SMOKE], cwd=ROOT).returncode)


if __name__ == "__main__":
    main()
