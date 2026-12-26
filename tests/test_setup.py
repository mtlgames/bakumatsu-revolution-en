"""The ISO reader finds the game's files, and the dump is the supported one."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom
import iso9660

ISO = ROOT / "rom" / "Bakumatsu Revolution.iso"
pytestmark = pytest.mark.skipif(not ISO.exists(), reason="no dump in rom/")


def test_dump():
    check_rom.check()


def test_listing():
    with open(ISO, "rb") as f:
        names = {e[0].lstrip("/") for e in iso9660.listing(f)}
    assert "PSP_GAME/SYSDIR/EBOOT.BIN" in names
    assert "PSP_GAME/USRDIR/CDImage/data/item/itemall.dat" in names
    assert len(names) == 245
