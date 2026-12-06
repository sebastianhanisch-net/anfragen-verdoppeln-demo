"""Orakel: aufsummierte Betriebszeit der Serverpausen gegen schrittweises Durchlaufen der Pausen, dazu Handwerte."""

import numpy as np
import pytest

import avd_pausen as PA
import avd_zufall as Z


def ende_schrittweise(beginn, laenge, t, arbeit):
    """Wanderung durch die Pausen: arbeiten bis zur nächsten Pause, in der Pause warten, weiterarbeiten."""
    rest, jetzt = arbeit, t
    for b, ln in zip(beginn, laenge):
        if b + ln <= jetzt:                  # Pause liegt vor dem Beginn
            continue
        if b <= jetzt:                       # der Start fällt in die Pause
            jetzt = b + ln
            continue
        if rest <= b - jetzt:                # fertig vor der nächsten Pause
            return jetzt + rest
        rest -= b - jetzt
        jetzt = b + ln
    return jetzt + rest


def test_handwert_eine_pause_in_der_mitte():
    """Pause von 5 bis 8 (Länge 3): Arbeit 4 ab 3 arbeitet 3 bis 5 (2), wartet bis 8, arbeitet 2 weiter: fertig bei 10."""
    b = PA.Betriebszeit.__new__(PA.Betriebszeit)
    b.beginn, b.laenge = [5.0], [3.0]
    b.vor = [0.0]
    b.a = [5.0]
    b.summe = [0.0, 3.0]
    assert b.ende(3.0, 4.0) == pytest.approx(10.0)
    assert b.ende(3.0, 2.0) == pytest.approx(5.0)       # genau bis zum Beginn der Pause: noch nicht unterbrochen
    assert b.ende(6.0, 1.0) == pytest.approx(9.0)       # Start in der Pause: warten bis 8, dann 1
    assert b.ende(9.0, 1.0) == pytest.approx(10.0)      # nach der Pause nichts mehr


@pytest.mark.parametrize("art", ["fest", "exp"])
def test_betriebszeit_gegen_schrittweises_durchlaufen(art):
    g = np.random.default_rng(5)
    for k in range(60):
        P = PA.Betriebszeit(Z.strom(k, Z.PAUSEN), 500.0, 0.05 + 0.3 * float(g.random()), 3.0 + 5.0 * float(g.random()), art)
        for _ in range(40):
            t = float(g.uniform(0, 400))
            arbeit = float(g.exponential(4.0))
            assert P.ende(t, arbeit) == pytest.approx(ende_schrittweise(P.beginn, P.laenge, t, arbeit), abs=1e-9)


def test_pausenanteil_ist_der_vorgegebene():
    P = PA.Betriebszeit(Z.strom(1, Z.PAUSEN), 200_000.0, 0.02, 10.0, "fest")
    anteil = sum(P.laenge) / (P.beginn[-1] + P.laenge[-1])
    assert anteil == pytest.approx(0.02, abs=0.003)
