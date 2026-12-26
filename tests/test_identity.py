"""Unpack and repack with no edits gives the original bytes: every .enc archive and the whole disc."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.append(str(ROOT))
import build
import enc
import lzo1x

pytestmark = pytest.mark.skipif(not build.ISO.exists(), reason="no dump in rom/")


def test_archives():
    archives = {p: d for p, d in build.originals().items() if p.endswith(".enc")}
    assert len(archives) == 59
    for path, blob in archives.items():
        assert enc.repack(blob) == blob, path


@pytest.mark.parametrize("data", [b"", b"a", b"abcdefghijklm", b"a" * 14, b"\0" * 100000,
                                  bytes(range(256)) * 300, b"0123456789abcdefghij" + b"z" * 40000 + b"0123456789"])
def test_lzo_edges(data):
    """Lengths around the packer's limits, which edited files can hit and the originals don't."""
    packed = lzo1x.compress(data)
    assert lzo1x.decompress(packed) == (data, len(packed))


def test_changed_entry():
    blob = next(d for p, d in build.originals().items() if p.endswith("quest_1.enc"))
    files = enc.unpack(blob)
    longer = files[4] + bytes(range(256)) * 16
    assert enc.unpack(enc.repack(blob, {4: longer})) == files[:4] + [longer]


def test_disc():
    subprocess.run([sys.executable, "-X", "utf8", "build.py", "--identity"], cwd=ROOT, check=True)
