"""Randfälle (DEMO-PLAYBOOK §12): Eckwerte aller Regler, p = 0, α = 0 und 1, τ und Abbruchzeit an den Grenzen, n = 2, leere und winzige Läufe."""

import itertools
import time

import numpy as np
import pytest

import avd_constants as C
import avd_evaluation as ev
import avd_scenario as S

ALLE = ("zufall", "jsq2", "tied", "sofort", "frist_zufall", "frist_jsq2", "leer", "umzug")


def _pruefe(kz):
    for r, k in kz.items():
        assert 0.0 <= k["spaet"] <= 1.0 and np.isfinite(k["mittel"]) and k["mittel"] > 0 and k["p99"] >= k["mittel"] * 0.5, r
        assert k["arbeit"] > 0 and 0.0 <= k["zweit"] <= 1.0, r


@pytest.mark.parametrize("alpha,rho,p,D,F,tau,z", [
    (0.0, C.RHO_MIN, C.P_WERTE[0], C.D_MIN, C.F_MIN, C.TAU_WERTE[0], 0.0),
    (1.0, C.RHO_MAX, C.P_WERTE[-1], C.D_MAX, C.F_MAX, C.TAU_WERTE[-1], 2.0),
    (0.5, C.RHO_MAX, C.P_WERTE[-1], C.D_MAX, C.F_MIN, C.TAU_WERTE[-1], 0.5),
    (0.0, C.RHO_MIN, C.P_WERTE[-1], C.D_MIN, C.F_MAX, C.TAU_WERTE[0], 2.0),
])
def test_eckwerte_der_regler_rechnen_ohne_fehler(alpha, rho, p, D, F, tau, z):
    s = ev.Settings(alpha=alpha, rho=rho, p=p, D=float(D), F=float(F), tau=tau, z=z, N=3000)
    laeufe, kz = ev.lage(s, ALLE)
    _pruefe(kz)
    assert kz["zentral"]["arbeit"] == pytest.approx(1.0)


def test_p_null_keine_langsamen_starts_zweitkopie_aendert_nichts_am_mittel_der_ersten_kopie():
    e = S.eingaben(2, 5000, n=6, rho=0.4, p=0.0, D=10.0, alpha=1.0)
    assert not any(e.schwer) and e.s == 0.0 and all(r == x for r, x in zip(e.R1, e.X))
    z = ev.rechne_regel(e, "zentral")
    l = ev.rechne_regel(e, "leer")
    assert np.all(l.antwort <= z.antwort + 1e-9)


def test_tau_an_den_grenzen():
    e = S.eingaben(4, 3000, n=6, rho=0.5, p=0.1, D=10.0, alpha=1.0)
    gross = ev.rechne_regel(e, "frist_jsq2", tau=1e9)
    assert gross.zweitstarts == 0 and np.allclose(gross.antwort, ev.rechne_regel(e, "jsq2").antwort)
    assert ev.rechne_regel(e, "umzug", tau=1e9).zweitstarts == 0
    klein = ev.rechne_regel(e, "frist_jsq2", tau=0.0)
    assert klein.zweitstarts == e.N          # sofort: jede Anfrage bekommt eine Zweitkopie


def test_abbruchzeit_kostet_arbeit_und_nie_weniger():
    e = S.eingaben(4, 4000, n=6, rho=0.6, p=0.1, D=10.0, alpha=1.0)
    frei = ev.rechne_regel(e, "leer", z=0.0)
    mit = ev.rechne_regel(e, "leer", z=2.0)
    assert mit.arbeit >= frei.arbeit - 1e-9


def test_zwei_server_mit_kuerzere_von_zwei_und_zweitkopie_ist_ausgeschlossen():
    e = S.eingaben(4, 500, n=2, rho=0.5, p=0.1, D=10.0, alpha=1.0)
    with pytest.raises(AssertionError, match="mindestens drei Server"):
        ev.rechne_regel(e, "frist_jsq2", tau=1.0)
    assert len(ev.rechne_regel(e, "zentral").antwort) == 450      # der Rest läuft bei n = 2
    with pytest.raises(ValueError, match="mindestens zwei Server"):
        S.eingaben(1, 100, n=1)


def test_winziger_lauf_hat_noch_antworten():
    e = S.eingaben(1, 12, n=4, rho=0.3, p=0.1, D=10.0, alpha=1.0)
    for r in ("zentral", "leer", "umzug", "sofort"):
        l = ev.rechne_regel(e, r, tau=2.0)
        assert len(l.antwort) == 11 and np.all(l.antwort > 0)


def test_unbekannte_regel_wird_gemeldet():
    with pytest.raises(ValueError, match="unbekannte Regel"):
        ev.rechne_regel(S.eingaben(1, 50), "gibt-es-nicht")


def test_schlechtester_fall_der_live_rechnung_bleibt_im_zeitrahmen():
    """Größte Last, größte Zusatzdauer, größter Anteil, alle Regeln, Live-Länge: die Obergrenze ist großzügig (Last auf dem Rechner schwankt)."""
    s = ev.Settings(alpha=0.5, rho=C.RHO_MAX, p=C.P_WERTE[-1], D=float(C.D_MAX), F=10.0, tau=C.TAU_WERTE[-1], z=2.0)
    t = time.perf_counter()
    _laeufe, kz = ev.lage(s, ALLE)
    dauer = time.perf_counter() - t
    _pruefe(kz)
    assert dauer < 20.0, dauer


def test_jede_kombination_von_alpha_und_p_ist_gueltig():
    for alpha, p in itertools.product(C.ALPHA_WERTE, C.P_WERTE):
        h, s = S.verlangsamung(p, alpha)
        assert 0.0 <= h <= p and 0.0 <= s <= 1.0 and h + (1 - h) * s == pytest.approx(p)
