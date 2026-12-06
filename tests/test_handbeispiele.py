"""Handbeispiele 1 bis 10: Erwartungswerte stehen als Handrechnung im Test (nicht aus dem Code abgeschrieben).

Handbeispiel 1 Brüche (gleiche Verteilung je Start, andere Chance auf zwei langsame Starts), Handbeispiel 2 drei Anfragen auf zwei Servern (alle Regeln), Handbeispiel 3 Gegenfall
(Ursache in der Anfrage), Handbeispiel 4 Zweitkopie gegen Neustart, Handbeispiel 5 zwei Server exakt (Pollaczek-Khinchine), Handbeispiel 6 99-%-Quantil im Leerlauf, Handbeispiel 7 Fan-out im
Leerlauf, Handbeispiel 8 tied = gemeinsame Schlange bei zwei Servern, Handbeispiel 9 Neustart im Leerlauf geschlossen, Handbeispiel 10 die 95-%-Kante."""

import math
import random
from fractions import Fraction as F

import pytest
from conftest import instanz, nah

import avd_ereignis as E
import avd_formeln as FO
import avd_rekursion as R


# ---------------------------------------------------------------------- Handbeispiel 1
@pytest.mark.parametrize("alpha,beide", [(F(1), F(1, 100)), (F(1, 2), F(1, 19)), (F(0), F(1, 10))])
def test_h1_beide_starts_langsam(alpha, beide):
    p = F(1, 10)
    h = p * (1 - alpha)
    s = (p - h) / (1 - h)
    assert h + (1 - h) * s == p                       # die Verteilung EINES Starts ist für jedes α gleich
    assert h + (1 - h) * s * s == beide
    summe = F(0)                                       # zweiter Weg: Aufzählung (Anfrage langsam?, Start 1 langsam?, Start 2 langsam?)
    for schwer, w0 in ((1, h), (0, 1 - h)):
        for s1, w1 in ((1, s), (0, 1 - s)):
            for s2, w2 in ((1, s), (0, 1 - s)):
                if (schwer or s1) and (schwer or s2):
                    summe += w0 * w1 * w2
    assert summe == beide


def test_h1_formel_stimmt_mit_den_brueche_ueberein():
    assert FO.beide_langsam(0.1, 1.0) == pytest.approx(1 / 100)
    assert FO.beide_langsam(0.1, 0.5) == pytest.approx(1 / 19)
    assert FO.beide_langsam(0.1, 0.0) == pytest.approx(1 / 10)
    assert F(1, 20) + F(19, 20) * F(1, 19) == F(1, 10)


# ---------------------------------------------------------------------- Handbeispiel 2
def test_h2_gemeinsame_schlange(h2):
    antwort, arbeit = R.rek_zentral(h2)
    assert nah(antwort, [11, 2, 2]) and arbeit == 15           # 11 + 2 + 2


def test_h2_sofort_verdoppeln(h2):
    """A1: Kopie auf Server 2 dauert 1, fertig bei 1. A2 wartet bis 1, fertig 3. A3 (Ankunft 2,5) wartet bis 3 und ist bei 5 fertig: Antwort 2,5."""
    antwort, arbeit = R.rek_sofort(h2)
    assert nah(antwort, [1, 3, 2.5])
    assert arbeit == 2 * 1 + 2 * 2 + 2 * 2                      # je Anfrage beide Kopien bis zum Abbruch
    assert nah(E.ereignis_schlangen(h2, tau=0.0)[0], [1, 3, 2.5])


def test_h2_zweitkopie_auf_freie_server_mit_verdraengung(h2):
    """Bei 2 wird A2 fertig, A1 bekommt eine Zweitkopie. Bei 2,5 kommt A3: die Zweitkopie wird verdrängt, A3 läuft bis 4,5.
    Dann bekommt A1 wieder eine Zweitkopie (hier mit derselben Dauer 1), fertig bei 5,5."""
    antwort, arbeit, zweit = E.ereignis_zentral(h2, modus="leer", neu_ziehen=False)
    assert nah(antwort, [5.5, 2, 2])
    assert arbeit == pytest.approx(5.5 + 0.5 + 1.0 + 2 + 2)     # A1 erst, Zweitkopie 2 bis 2,5, zweite Zweitkopie 4,5 bis 5,5, A2, A3
    assert zweit == 1                                           # nur A1 hat je eine Zweitkopie bekommen


def test_h2_zweitkopie_auf_freie_server_verdraengung_im_protokoll(h2):
    protokoll = []
    E.ereignis_zentral(h2, modus="leer", neu_ziehen=False, protokoll=protokoll)
    abbrueche = [(t, i, kopie) for t, art, i, kopie, s in protokoll if art == "abbruch"]
    assert (2.5, 0, 1) in abbrueche                              # die Zweitkopie von A1 wird bei 2,5 verdrängt


# ---------------------------------------------------------------------- Handbeispiel 3
def test_h3_gegenfall_ursache_in_der_anfrage(h3):
    assert nah(R.rek_zentral(h3)[0], [4, 4])
    assert nah(R.rek_sofort(h3)[0], [4, 8])                      # A1 belegt beide Server, die zweite Anfrage wartet
    assert nah(E.ereignis_zentral(h3, modus="leer")[0], [4, 4])
    assert nah(R.rek_tied(h3)[0], [4, 4])


# ---------------------------------------------------------------------- Handbeispiel 4
@pytest.mark.parametrize("r1,r2,antwort_zweit,arbeit_zweit,antwort_neustart,arbeit_neustart",
                         [(11, 1, 4, 5, 4, 4), (11, 11, 11, 19, 14, 14)])
def test_h4_zweitkopie_gegen_neustart(r1, r2, antwort_zweit, arbeit_zweit, antwort_neustart, arbeit_neustart):
    e = instanz([(0, r1, r2)])
    a, w, _ = E.ereignis_schlangen(e, tau=3.0)
    assert nah(a, [antwort_zweit]) and w == pytest.approx(arbeit_zweit)
    a, w, _ = E.ereignis_zentral(e, modus="umzug", tau=3.0)
    assert nah(a, [antwort_neustart]) and w == pytest.approx(arbeit_neustart)


# ---------------------------------------------------------------------- Handbeispiel 5
def test_h5_zwei_server_exakt():
    p, D = F(1, 10), 10
    rate = 2 * F(1, 2) / (1 + p * D)                              # Ankunftsrate beider Server für ρ = 1/2
    assert rate == F(1, 2)

    def pk(lam, q):
        es = 1 + q * D
        es2 = 2 + 2 * q * D + q * D * D
        if lam * es >= 1:
            return None, lam * es
        return es + lam * es2 / (2 * (1 - lam * es)), lam * es

    assert pk(rate / 2, p) == (F(11, 2), F(1, 2))                 # eine Kopie zufällig: 11/2
    assert pk(rate, F(1, 100)) == (F(259, 90), F(11, 20))         # sofort verdoppeln, Ursache am Server: 259/90
    assert pk(rate, F(1, 10))[1] == 1                             # Ursache in der Anfrage: Last 1, instabil
    # dieselben Zahlen aus der Formel der Demo
    einzeln, doppelt = FO.zwei_server_mittel(0.5, 0.1, 1.0, 10)
    assert einzeln[0] == pytest.approx(11 / 2) and doppelt[0] == pytest.approx(259 / 90)
    assert FO.zwei_server_mittel(0.5, 0.1, 0.0, 10)[1] == (None, pytest.approx(1.0))


# ---------------------------------------------------------------------- Handbeispiel 6
def test_h6_neunundneunzig_prozent_quantil_im_leerlauf():
    assert F(1, 20) * F(1, 20) == F(1, 400)
    assert FO.quantil_leerlauf(0.01, 1 / 400, 10) == pytest.approx(math.log(133), abs=1e-9)    # 4,89
    assert round(FO.quantil_leerlauf(0.01, 1 / 20, 10), 2) == 11.61
    assert 0.835 < FO.alpha_unter_ein_prozent(0.05) < 0.836
    assert FO.quantil_leerlauf(0.01, FO.beide_langsam(0.05, 0.84), 10) == pytest.approx(8.40, abs=0.01)
    # stetig, aber sehr steil: kein Sprung
    werte = [FO.quantil_leerlauf(0.01, FO.beide_langsam(0.05, a / 1000), 10) for a in range(0, 1001, 5)]
    assert all(x >= y - 1e-9 for x, y in zip(werte, werte[1:]))   # nie steigend in α
    assert max(x - y for x, y in zip(werte, werte[1:])) < 2.0     # größter Schritt je 0,005 in α, kein Sprung von ~1,6 s


# ---------------------------------------------------------------------- Handbeispiel 7
def test_h7_fanout_im_leerlauf():
    assert round(100 * FO.fanout_leerlauf(0.01, 100), 1) == 63.4
    assert round(100 * FO.fanout_leerlauf(0.0001, 100), 2) == 1.0


# ---------------------------------------------------------------------- Handbeispiel 8
def test_h8_bei_zwei_servern_ist_tied_die_gemeinsame_schlange():
    g = random.Random(7)
    for _ in range(200):
        t, anfragen = 0.0, []
        for _i in range(12):
            t += g.expovariate(1.0)
            r = g.choice([1.0, 2.0, 11.0])
            anfragen.append((t, r, r))
        e = instanz(anfragen)
        assert nah(R.rek_tied(e)[0], R.rek_zentral(e)[0])


# ---------------------------------------------------------------------- Handbeispiele 9 und 10
@pytest.mark.parametrize("tau,erwartet", [(3.0, 0.57), (4.0, 0.58), (5.0, 0.92), (6.0, 0.58)])
def test_h9_neustart_im_leerlauf_geschlossen(tau, erwartet):
    assert 100 * FO.ueber_neustart_nach_tau(tau, 0.05, 1.0, 10.0) == pytest.approx(erwartet, abs=0.02)


def test_h9_der_neustart_ist_in_tau_nicht_monoton():
    q = {t: FO.ueber_neustart_nach_tau(t, 0.05, 1.0, 10.0) for t in (3.0, 4.0, 5.0, 6.0)}
    assert q[5.0] > q[4.0] and q[5.0] > q[6.0]


@pytest.mark.parametrize("p", [0.07, 0.10])
def test_h10_zweitkopie_nach_dem_95_prozent_quantil_aendert_nichts(p):
    ohne = FO.ueber_einzeln(10.0, p, 10.0)
    assert ohne > 0.05
    for tau in (10.0, 10.5, 12.0):
        assert FO.ueber_zweitkopie_nach_tau(tau, p, 1.0, 10.0, 10.0) == pytest.approx(ohne, abs=1e-4)


def test_h10_bei_p_5_prozent_liegt_man_an_der_kante():
    assert 0 < FO.ueber_einzeln(10.0, 0.05, 10.0) - 0.05 < 1e-4
