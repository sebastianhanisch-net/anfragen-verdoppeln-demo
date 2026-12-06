"""Wortwahl: keine Planungswörter, kein „Umzug“ für den Neustart, keine verbotenen Wendungen in README, App-Texten, Docstrings und Tests."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERBOTEN = re.compile(r"\bPlan\b|Einzelplan|Vormessung|Zuschnitt|Phase 0|\bStück\b|\bZ[0-9]\b|\bB[0-9]{1,2}\b|Umzug|\bträgt\b|\btragen\b|läuft lokal|Saatwert|Schwanz|Standardfall")


def _dateien():
    return [p for p in list(ROOT.glob("*.py")) + list(ROOT.glob("tests/*.py")) + list(ROOT.glob("tools/*.py")) + [ROOT / "README.md"]
            if p.name != "test_woerter.py"]


def test_keine_verbotenen_woerter():
    treffer = []
    for p in _dateien():
        for nr, zeile in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if VERBOTEN.search(zeile):
                treffer.append(f"{p.relative_to(ROOT)}:{nr}: {zeile.strip()[:100]}")
    assert not treffer, "\n".join(treffer)


def test_der_neustart_heisst_neustart():
    from avd_constants import REGELN
    assert "Neustart" in REGELN["umzug"][0] and REGELN["umzug"][1] == "cancel and retry"
    assert all("Umzug" not in name for name, _ in REGELN.values())
