"""The translation gate (tools/batches.py): all English passes its checks, and the checks see this game's mistakes."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches


@pytest.fixture(scope="module")
def script():
    return batches.index(), batches.glossary()


def test_english(script):
    assert batches.check_all(*script, True) == 0


def test_polish_ticked():
    """Every Minor of the translation reviews was fixed or waived before QA reads the text."""
    assert "- [ ]" not in (ROOT / "docs/polish.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("id_, en, problem", [
    ("S0000_p05", "Then why not try the dojo?", "control codes"),  # its colour codes are gone
    ("B10_p04", "Only, I don't have a[n]@1rSukiyaki Pot@3r...", "out of order"),
    ("eb_15a784", "Got money!", "printf"),
    ("eb_159c04", "The storage room", "px"),  # wider than the window's title
    ("quest_000_desc", "a[n]b[n]c[n]d", "4 lines"),
    ("item_244_name", "Sponge Cake", "glossary"),
    ("quest_001_desc", "Saigo has a quest for you.", "honorific"),
    ("eb_159c04", "倉庫", "Japanese"),
])
def test_catches(script, id_, en, problem):
    entries, terms = script
    assert any(problem in p for p in batches.problems(entries[id_], en, terms)), batches.problems(entries[id_], en, terms)


def test_fragments_join(script):
    """Dungeon messages are glued together at run time: the spaces between the pieces are in the pieces."""
    en = {i[3:]: e["en"] for i, e in script[0].items() if i.startswith(("eb_", "td_"))}
    assert "Ryoma" + en["15a564"] + en["15a2a0"] + en["15a568"] == "Ryoma is hit with Poison!"
    assert "Ryoma" + en["15a564_uses"] + "Purgatory" + en["15a5f0"] == "Ryoma uses Purgatory!"
    assert "Ryoma" + en["15a564_cured"] + en["15a2a4"] + en["15a634"] == "Ryoma recovers from Sleep!"
    assert "Ryoma" + en["15a5fc"] + "20" + en["15a608"] == "Ryoma restores HP by 20!"
    assert "Ryoma" + en["15a614"] + "20" + en["15a608"] == "Ryoma restores SP by 20!"
    assert en["1522cc"] + "10" + en["1522d4"] == "Returning in 10 seconds"
    for tail in ("15a2ec", "15a304", "15a30c", "15a320", "15a5bc", "15a5c8", "15a674", "093", "095", "098", "099", "100"):
        assert en[tail].startswith(" "), tail


def test_brackets_are_text(script):
    entries, terms = script
    assert not batches.problems(entries["eb_151e54"], "[Result]", terms)
