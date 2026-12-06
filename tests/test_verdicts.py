"""Verdikte als reine Funktionen: an von Hand gesetzten Zahlen geprüft (Art des Hinweises und jede genannte Zahl), dazu der gepaarte Vergleich."""

import numpy as np
import pytest

import avd_constants as C
import avd_evaluation as ev
import avd_formeln as FO

V = ev.Vergleich


def kz(spaet=0.05, mittel=1.5, p99=11.6, drift=1.0, arbeit=1.0, zweit=0.0, p95=5.0):
    return {"spaet": spaet, "mittel": mittel, "p99": p99, "p95": p95, "drift": drift, "arbeit": arbeit, "zweit": zweit}


def test_zahlen_mit_dezimalkomma():
    assert ev.de(4.987) == "4,99" and ev.de(0.5, 0) in ("0", "1") and ev.de(12.0, 0) == "12"
    assert ev.pz(0.0499) == "4,99 %" and ev.pz(0.00239, 3) == "0,239 %"
    assert ev.pp(-0.0475) == "4,75 Prozentpunkte"


def test_verdict_zweitkopie_vier_faelle_und_drift():
    ohne, mit = kz(0.0499), kz(0.0024, arbeit=1.34)
    art, text = ev.verdict_zweitkopie(10, ohne, mit, V("weniger", -0.0475, 0.0003))
    assert art == "success" and "4,99 %" in text and "0,24 %" in text and "4,75 Prozentpunkte" in text and "Abbruch ohne Zeitverlust" in text
    art, text = ev.verdict_zweitkopie(10, ohne, kz(0.0499), V("gleich", 0.0, 0.0))
    assert art == "info" and "genau so groß" in text and "in der Anfrage" in text
    art, text = ev.verdict_zweitkopie(10, ohne, kz(0.06), V("mehr", 0.011, 0.001))
    assert art == "warning" and "1,10 Prozentpunkte mehr" in text
    art, text = ev.verdict_zweitkopie(10, ohne, kz(0.0502), V("kein Unterschied", 0.0003, 0.0004))
    assert art == "info" and "kein Unterschied außerhalb der Streuung" in text
    art, text = ev.verdict_zweitkopie(10, ohne, kz(0.01, drift=1.5), V("weniger", -0.04, 0.001))
    assert art == "warning" and "Nicht eingeschwungen" in text and "1,3" in text


def test_verdict_rechenzeit():
    art, text = ev.verdict_rechenzeit(kz(arbeit=1.34, zweit=0.75), kz(arbeit=0.9, zweit=0.14))
    assert art == "info" and "34 % länger" in text and "75 % der Anfragen bekommen eine Zweitkopie" in text
    assert "10 % kürzer" in text and "14 % der Anfragen werden neu gestartet" in text


def test_verdict_neustart_anteil_der_verbesserung():
    ohne, mit, neu = kz(0.0499), kz(0.0024), kz(0.0059, arbeit=0.9)
    art, text = ev.verdict_neustart(10, 3.0, ohne, mit, neu, V("weniger", -0.044, 0.0004))
    assert art == "success" and "93 % der Verbesserung" in text and "0,59 %" in text and "90 %" in text      # (4,99 − 0,59) / (4,99 − 0,24)
    art, text = ev.verdict_neustart(10, 3.0, ohne, kz(0.0499), kz(0.0499), V("gleich", 0.0, 0.0))
    assert art == "info" and "nicht" in text
    art, text = ev.verdict_neustart(10, 3.0, ohne, mit, kz(0.0549), V("mehr", 0.005, 0.0004))
    assert art == "warning" and "verschlechtert" in text
    art, _ = ev.verdict_neustart(10, 3.0, ohne, mit, kz(0.0549, drift=2.0), V("mehr", 0.005, 0.0004))
    assert art == "warning"


def test_verdict_neustart_ohne_verbesserung_durch_die_zweitkopie_nennt_keinen_anteil():
    ohne = kz(0.0499)
    _, text = ev.verdict_neustart(10, 3.0, ohne, kz(0.0499), kz(0.04), V("weniger", -0.01, 0.0004))
    assert "der Verbesserung" not in text and "ohne zweite Kopie" in text


def test_verdict_ursache_nennt_formel_und_steilheit():
    art, text = ev.verdict_ursache(0.5, 10, 0.05, 10.0, kz(0.05, p99=11.62), kz(0.0255, p99=10.95), V("weniger", -0.7, 0.1))
    q = FO.beide_langsam(0.05, 0.5)
    assert art == "success" and ev.pz(FO.ueber_sofort(10, 0.05, 0.5, 10.0)) in text and "11,62 → 10,95 s" in text and ev.pz(q) in text and "steil" in text
    art, text = ev.verdict_ursache(0.0, 10, 0.05, 10.0, kz(0.05), kz(0.05), V("gleich", 0.0, 0.0))
    assert art == "info" and "unverändert" in text
    art, text = ev.verdict_ursache(1.0, 10, 0.05, 10.0, kz(0.05, p99=11.6), kz(0.0024, p99=4.9), V("weniger", -3, 0.1))
    assert "unter 1 %" not in text and "erst steil" not in text       # bei α = 1 haben nur 0,25 % zwei langsame Starts


def test_verdict_zuteilung():
    art, text = ev.verdict_zuteilung(0.0, 4.0, "kürzere von zwei", kz(0.0716), kz(0.0553), kz(0.0498), V("weniger", -0.016, 0.001))
    assert art == "success" and "7,16 %" in text and "5,53 %" in text and "obwohl die Ursache in der Anfrage liegt" in text and "4,98 %" in text
    _, text = ev.verdict_zuteilung(1.0, 4.0, "kürzere von zwei", kz(0.0716), kz(0.003), kz(0.0498), V("weniger", -0.06, 0.001))
    assert "obwohl" not in text
    art, text = ev.verdict_zuteilung(0.0, 4.0, "gemeinsame Schlange", kz(0.0498), kz(0.0498), kz(0.0498), V("gleich", 0.0, 0.0))
    assert art == "info" and "keine Antwortzeit" in text
    assert ev.verdict_zuteilung(0.0, 4.0, "tied", kz(0.05), kz(0.06), kz(0.05), V("mehr", 0.01, 0.001))[0] == "warning"
    assert "kein Unterschied außerhalb der Streuung" in ev.verdict_zuteilung(0.0, 4.0, "tied", kz(0.05), kz(0.0501), kz(0.05), V("kein Unterschied", 0.0, 0.1))[1]


def _zeile(tau, fz, um, z0, p95=5.0):
    return {f"frist_jsq2|{tau}": fz, f"umzug|{tau}": um, "ohne_zentral": z0}


def test_verdict_tau():
    fz = {"spaet": 0.0030, "zweit": 0.14, "arbeit": 0.87, "p99": 6.0}
    um = {"spaet": 0.0058, "zweit": 0.10, "arbeit": 0.90, "p99": 7.0}
    z0 = {"spaet": 0.0499, "p99": 11.6, "p95": 5.0}
    art, text = ev.verdict_tau(3.0, 10.0, 0.05, 1.0, _zeile(3.0, fz, um, z0), 5.0)
    assert art == "success" and "0,30 %" in text and "0,58 %" in text and "0,87-fach" in text and "0,90-fach" in text and "verschiedene Zuteilungen" in text
    _, text = ev.verdict_tau(10.0, 10.0, 0.05, 1.0, _zeile(10.0, fz, um, z0), 5.0)
    assert "erst nach der Frist" in text and "hinter dem 95-%-Quantil" in text
    um0 = dict(um, spaet=0.0499, p99=14.58)
    art, text = ev.verdict_tau(3.0, 10.0, 0.05, 0.0, _zeile(3.0, dict(fz, spaet=0.0499), um0, z0), None)
    assert art == "info" and "verlängert das 99-%-Quantil von 11,60 auf 14,58 s" in text


def test_verdict_fall_je_fall():
    ohne, mit = kz(0.05, mittel=1.50, p99=11.6), kz(0.05, mittel=1.9, p99=11.6)
    art, text = ev.verdict_fall("Abbruch kostet Zeit", 10, ohne, mit, {"mittel": V("mehr", 0.4, 0.01)}, z=2.0)
    assert art == "warning" and "27 % schlechter" in text and "Abbruchzeit 2 s" in text
    art, text = ev.verdict_fall("Abbruch kostet Zeit", 10, ohne, kz(0.05, mittel=1.4), {"mittel": V("weniger", -0.1, 0.01)}, z=0.5)
    assert art == "info" and "besser" in text
    _, text = ev.verdict_fall("Kleine Verlangsamung", 3, kz(0.0689, p99=6.4), kz(0.0512, p99=6.0), {})
    assert "6,89 %" in text and "5,12 %" in text and "6 % kleiner" in text
    _, text = ev.verdict_fall("Serverpausen", 10, kz(0.003, p99=21.0), kz(0.0001, p99=19.0), {})
    assert "10 % kleiner" in text and "0,300 %" in text and "0,010 %" in text and "anders" in text
    with pytest.raises(ValueError):
        ev.verdict_fall("unbekannt", 10, ohne, mit, {})
    assert ev.verdict_fall("Serverpausen", 10, kz(drift=2.0), mit, {})[0] == "warning"


def test_verdict_ohne_abbruch():
    art, text = ev.verdict_ohne_abbruch(kz(mittel=3.3), kz(mittel=60.0, drift=2.1))
    assert art == "warning" and "wächst" in text and "2,1 mal" in text
    art, text = ev.verdict_ohne_abbruch(kz(mittel=3.3), kz(mittel=5.2, drift=1.0))
    assert art == "info" and "schlechter" in text and "5,20 s" in text
    assert "besser" in ev.verdict_ohne_abbruch(kz(mittel=3.3), kz(mittel=2.0))[1]


def test_verdict_fanout_und_schwelle():
    zeile = {"zentral": {"anteil": 0.631, "se": 0.002, "p99": 14.79}, "leer": {"anteil": 0.0272, "se": 0.001, "p99": 12.80}, "leerlauf_doppelt": 0.0144}
    art, text = ev.verdict_fanout(100, 1.0, zeile)
    assert art == "success" and "63,10 %" in text and "2,72 %" in text and "1,44 %" in text and "14,79 → 12,80 s" in text
    gleich = {"zentral": {"anteil": 0.39, "se": 0.01, "p99": 14.0}, "leer": {"anteil": 0.391, "se": 0.01, "p99": 14.0}, "leerlauf_doppelt": 0.39}
    assert ev.verdict_fanout(50, 0.0, gleich)[0] == "info"
    sch = {"sofort|zufall": 0.96, "sofort|jsq2": 0.8, "sofort|tied": 0.38, "sofort|zentral": 0.26, "ohne_abbruch|zufall": 0.3}
    art, text = ev.verdict_schwelle(0.5, sch, 0.165)
    assert art == "info" and "0,96" in text and "0,26" in text and "0,38" in text and "0,165" in text and "0,30" in text


def _antworten(n=20000, faktor=1.0, seed=3):
    return np.random.default_rng(seed).exponential(1.0, n) * faktor


def test_vergleich_gleich_nur_bei_identischen_antwortzeiten():
    a = _antworten()
    assert ev.vergleiche(a, a.copy(), 2.0).art == "gleich"
    b = a.copy()
    b[5] += 1e-6
    assert ev.vergleiche(a, b, 2.0).art != "gleich"
    assert ev.vergleiche(a, a[:-1], 2.0).art != "gleich"


@pytest.mark.parametrize("kennzahl", ["spaet", "mittel", "p99"])
def test_vergleich_richtung_und_symmetrie(kennzahl):
    a, b = _antworten(), _antworten(faktor=0.6, seed=3)       # b = 0,6·a: kleinere Zeiten
    v = ev.vergleiche(b, a, 2.0, kennzahl)
    w = ev.vergleiche(a, b, 2.0, kennzahl)
    assert v.art == "weniger" and w.art == "mehr" and v.d < 0 < w.d and abs(v.d + w.d) < 1e-12


def test_vergleich_zwei_unabhaengige_laeufe_haben_keinen_unterschied():
    assert ev.vergleiche(_antworten(seed=11), _antworten(seed=12), 2.0, "mittel").art == "kein Unterschied"


def test_drift_grenze():
    assert ev.nicht_eingeschwungen(kz(drift=C.DRIFT_GRENZE + 0.01)) and not ev.nicht_eingeschwungen(kz(drift=C.DRIFT_GRENZE))
    assert ev.drift(np.concatenate([np.ones(50), 2 * np.ones(50)])) == pytest.approx(2.0)
