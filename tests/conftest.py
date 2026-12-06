"""Gemeinsame Fixtures: die Mini-Instanzen, an denen jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import avd_scenario as S  # noqa: E402


def instanz(anfragen, n=2, modell="plus", D=10.0):
    """Handinstanz: anfragen = Liste (Ankunft, Dauer des ersten Starts, Dauer eines zweiten Starts). Server a = 0, b = 1."""
    k = len(anfragen)
    return S.Eingaben([float(t) for t, _, _ in anfragen], [float(r) for _, r, _ in anfragen], [float(r) for _, _, r in anfragen],
                      [0] * k, [1] * k, [1.0] * k, [False] * k, 0.0, float(D), n, modell, 1, k)


def nah(x, y, tol=1e-9):
    return len(x) == len(y) and all(abs(a - b) <= tol for a, b in zip(x, y))


@pytest.fixture
def h2():
    """Handbeispiel 2: zwei Server, drei Anfragen. A1 und A2 kommen bei 0, A3 bei 2,5. A1 dauert auf dem ersten Server 11, anderswo 1; A2 und A3 dauern 2."""
    return instanz([(0, 11, 1), (0, 2, 2), (2.5, 2, 2)])


@pytest.fixture
def h3():
    """Handbeispiel 3: zwei Anfragen zugleich, jeder Start dauert 4 (Ursache in der Anfrage)."""
    return instanz([(0, 4, 4), (0, 4, 4)])
