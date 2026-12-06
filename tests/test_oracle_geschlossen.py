"""Orakel: geschlossene Formeln gegen die Simulation (anderer Rechenweg: Formel statt Zufallslauf).

* Leerlauf (n = 200 Server, Last 0,002): Zweitkopie nach τ und Neustart nach τ gegen ihre geschlossenen Verteilungen, innerhalb von 4 Standardfehlern.
* Zwei Server: sofort verdoppeln gegen Pollaczek-Khinchine; unabhängige Exp(1)-Dauern mit „Zweitkopie auf freie Server“ sind eine M/M/1-Schlange mit Rate 2.
* Ohne langsame Starts (p = 0): gemeinsame Schlange gegen Erlang C, eine Kopie zufällig gegen M/M/1 je Server."""

import math

import numpy as np
import pytest

import avd_ereignis as E
import avd_formeln as FO
import avd_rekursion as R
import avd_scenario as S


def _ueber(antwort, t, warm=0.1):
    v = np.asarray(antwort[int(warm * len(antwort)):])
    return float((v > t).mean()), len(v)


def _toleranz(q, n):
    return 4 * math.sqrt(max(q * (1 - q), 1e-6) / n) + 2e-4


@pytest.mark.parametrize("alpha", [0.0, 1.0])
@pytest.mark.parametrize("tau", [0.0, 3.0])
def test_leerlauf_zweitkopie_nach_tau(alpha, tau):
    e = S.eingaben(11, 120_000, n=200, rho=0.002, p=0.05, D=10.0, alpha=alpha)
    antwort = E.ereignis_schlangen(e, tau=tau)[0]
    for F in (5.0, 10.0):
        sim, n = _ueber(antwort, F)
        formel = FO.ueber_zweitkopie_nach_tau(tau, 0.05, alpha, F, 10.0)
        assert sim == pytest.approx(formel, abs=_toleranz(formel, n))


@pytest.mark.parametrize("alpha", [0.0, 1.0])
@pytest.mark.parametrize("tau", [3.0, 5.0])
def test_leerlauf_neustart_nach_tau(alpha, tau):
    e = S.eingaben(23, 120_000, n=200, rho=0.002, p=0.05, D=10.0, alpha=alpha)
    sim, n = _ueber(E.ereignis_zentral(e, modus="umzug", tau=tau)[0], 10.0)
    formel = FO.ueber_neustart_nach_tau(tau, 0.05, alpha, 10.0)
    assert sim == pytest.approx(formel, abs=_toleranz(formel, n))


@pytest.mark.parametrize("alpha", [0.0, 0.5, 1.0])
def test_leerlauf_zweitkopie_auf_freie_server_ist_die_formel_fuer_sofort(alpha):
    e = S.eingaben(31, 120_000, n=200, rho=0.002, p=0.05, D=10.0, alpha=alpha)
    sim, n = _ueber(E.ereignis_zentral(e, modus="leer")[0], 10.0)
    formel = FO.ueber_sofort(10.0, 0.05, alpha, 10.0)
    assert sim == pytest.approx(formel, abs=_toleranz(formel, n))


@pytest.mark.parametrize("alpha,rho", [(0.5, 0.2), (0.5, 0.4), (1.0, 0.2), (1.0, 0.4)])
def test_zwei_server_sofort_verdoppeln_gegen_pollaczek_khinchine(alpha, rho):
    erwartet = FO.zwei_server_mittel(rho, 0.05, alpha, 10.0)[1][0]
    werte = [np.mean(R.rek_sofort(S.eingaben(s, 200_000, n=2, rho=rho, p=0.05, D=10.0, alpha=alpha))[0][20_000:]) for s in (1, 2, 3)]
    assert float(np.mean(werte)) == pytest.approx(erwartet, rel=0.025)


@pytest.mark.parametrize("rho,mittel", [(0.5, 1.0), (0.8, 2.5)])
def test_zwei_server_unabhaengige_dauern_sind_eine_mm1_schlange_mit_rate_zwei(rho, mittel):
    werte = [np.mean(E.ereignis_zentral(S.eingaben(s, 150_000, n=2, rho=rho, modell="iid"), modus="leer")[0][15_000:]) for s in (1, 2, 3)]
    assert float(np.mean(werte)) == pytest.approx(mittel, rel=0.04)       # 1 / (2·(1 − ρ))


def test_ohne_langsame_starts_gemeinsame_schlange_gegen_erlang_c():
    n, rho = 5, 0.8
    erwartet = 1.0 + FO.erlang_c(n, n * rho) / (n - n * rho)              # Dauer 1: mittlere Antwortzeit = 1 + Wartezeit
    werte = [np.mean(R.rek_zentral(S.eingaben(s, 200_000, n=n, rho=rho, p=0.0))[0][20_000:]) for s in (1, 2, 3)]
    assert float(np.mean(werte)) == pytest.approx(erwartet, rel=0.02)


def test_ohne_langsame_starts_eine_kopie_zufaellig_gegen_mm1_je_server():
    n, rho = 5, 0.5
    werte = [np.mean(R.rek_eine(S.eingaben(s, 200_000, n=n, rho=rho, p=0.0), "zufall")[0][20_000:]) for s in (1, 2, 3)]
    assert float(np.mean(werte)) == pytest.approx(1.0 / (1.0 - rho), rel=0.02)


def test_erlang_c_handwert():
    """n = 1: Erlang C ist die Last; n = 2, Angebot 1: 1/3."""
    assert FO.erlang_c(1, 0.5) == pytest.approx(0.5)
    assert FO.erlang_c(2, 1.0) == pytest.approx(1 / 3)
