"""Orakel: Rekursion in Ankunftsreihenfolge gegen Ereignisliste, Anfrage für Anfrage (zwei Rechenwege derselben Regel).

Die App rechnet „sofort verdoppeln“, „eine Kopie“ (zufällig, kürzere von zwei) und „gemeinsame Schlange“ als Rekursion (`avd_rekursion`); der Gegenweg
ist die Ereignisliste (`avd_ereignis`): eigene Datenstruktur, eigene Behandlung von Abbruch, Aufräumzeit und Serverpausen. Die Antwortzeiten müssen
Anfrage für Anfrage übereinstimmen. Für tied, verdoppeln nach τ, Zweitkopie auf freie Server und Neustart gibt es keinen zweiten Rechenweg. Im Repo laufen
standardmäßig 30 Instanzen je Regel; ein größerer Lauf steht als Umgebungsvariable AVD_ORAKEL_INSTANZEN bereit."""

import os

import numpy as np
import pytest

import avd_ereignis as E
import avd_pausen as PA
import avd_rekursion as R
import avd_scenario as S

INSTANZEN = int(os.environ.get("AVD_ORAKEL_INSTANZEN", "30"))


def _zufallsinstanz(k):
    g = np.random.default_rng(20261206 + k)
    n = int(g.integers(2, 7))
    return dict(n=n, p=float(g.choice([0.02, 0.1, 0.3])), alpha=float(g.choice([0.0, 0.3, 1.0])), rho=float(g.uniform(0.1, 0.45)),
                D=float(g.choice([3.0, 10.0])), seed=1000 + k)


def _abweichung(x, y):
    return float(np.max(np.abs(np.asarray(x) - np.asarray(y))))


@pytest.mark.parametrize("k", range(INSTANZEN))
def test_regeln_ohne_serverpausen_zwei_rechenwege(k):
    d = _zufallsinstanz(k)
    e = S.eingaben(d["seed"], 600, n=d["n"], rho=d["rho"], p=d["p"], D=d["D"], alpha=d["alpha"])
    assert _abweichung(R.rek_sofort(e)[0], E.ereignis_schlangen(e, tau=0.0)[0]) < 1e-7
    assert _abweichung(R.rek_sofort(e, z=0.5)[0], E.ereignis_schlangen(e, tau=0.0, z=0.5)[0]) < 1e-7
    assert _abweichung(R.rek_sofort(e, abbruch=False)[0], E.ereignis_schlangen(e, tau=0.0, abbruch=False)[0]) < 1e-7
    assert _abweichung(R.rek_eine(e, "zufall")[0], E.ereignis_schlangen(e, doppelt=False)[0]) < 1e-7
    assert _abweichung(R.rek_eine(e, "jsq2")[0], E.ereignis_schlangen(e, doppelt=False, wahl="jsq2")[0]) < 1e-7
    assert _abweichung(R.rek_zentral(e)[0], E.ereignis_zentral(e, modus="keine")[0]) < 1e-7


@pytest.mark.parametrize("k", range(INSTANZEN))
def test_belegte_serverzeit_zwei_rechenwege(k):
    d = _zufallsinstanz(k)
    e = S.eingaben(d["seed"], 600, n=d["n"], rho=d["rho"], p=d["p"], D=d["D"], alpha=d["alpha"])
    assert R.rek_sofort(e, z=0.5)[1] == pytest.approx(E.ereignis_schlangen(e, tau=0.0, z=0.5)[1], rel=1e-9)
    assert R.rek_eine(e, "jsq2")[1] == pytest.approx(E.ereignis_schlangen(e, doppelt=False, wahl="jsq2")[1], rel=1e-9)
    assert R.rek_zentral(e)[1] == pytest.approx(E.ereignis_zentral(e, modus="keine")[1], rel=1e-9)


@pytest.mark.parametrize("k", range(INSTANZEN))
def test_serverpausen_zwei_rechenwege(k):
    d = _zufallsinstanz(k)
    e = S.eingaben(d["seed"], 600, n=d["n"], rho=d["rho"], p=0.02, D=d["D"], modell="pause", fp=0.02)
    P = PA.pausen(e, 0.02, "fest" if k % 2 else "exp")
    assert _abweichung(R.rek_sofort(e, P=P)[0], E.ereignis_schlangen(e, tau=0.0, P=P)[0]) < 1e-7
    assert _abweichung(R.rek_eine(e, "zufall", P=P)[0], E.ereignis_schlangen(e, doppelt=False, P=P)[0]) < 1e-7
