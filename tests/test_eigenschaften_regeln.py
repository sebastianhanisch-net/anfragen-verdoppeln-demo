"""Eigenschaften der Regeln auf Zufallsinstanzen (Rekursion und Ereignisliste), Zweig-Tests und Wiederholbarkeit.

Jede Eigenschaft gilt Anfrage für Anfrage (nicht nur im Mittel). Gegenproben zeigen, dass eine Eigenschaft ohne ihre Voraussetzung verletzt wird.
"""

import dataclasses
import itertools

import numpy as np
import pytest

import avd_ereignis as E
import avd_evaluation as ev
import avd_rekursion as R
import avd_scenario as S

INSTANZEN = 25


def inst(k, n=6, rho=0.55, p=0.1, alpha=1.0, D=10.0, N=1500):
    return S.eingaben(100 + k, N, n=n, rho=rho, p=p, D=D, alpha=alpha)


def skaliert(e, c):
    """Alle Zeiten mal c (Ankünfte, Dauern, Grunddauer, Zusatzdauer)."""
    return dataclasses.replace(e, an=[c * x for x in e.an], R1=[c * x for x in e.R1], R2=[c * x for x in e.R2], X=[c * x for x in e.X], D=c * e.D)


def test_alpha_null_zweitkopie_auf_freie_server_aendert_keine_antwortzeit():
    for k in range(INSTANZEN):
        e = inst(k, alpha=0.0)
        assert np.allclose(E.ereignis_zentral(e, modus="leer")[0], R.rek_zentral(e)[0], atol=1e-9, rtol=0), k


def test_antwort_nie_spaeter_als_in_der_gemeinsamen_schlange_bei_abbruchzeit_null():
    spaeter, strikt_frueher = 0, 0
    for k in range(INSTANZEN):
        e = inst(k, rho=float(np.random.default_rng(k).uniform(0.3, 0.8)), alpha=float(np.random.default_rng(k + 1).choice([0.0, 0.5, 1.0])))
        leer, zentral = np.asarray(E.ereignis_zentral(e, modus="leer")[0]), np.asarray(R.rek_zentral(e)[0])
        spaeter += int((leer > zentral + 1e-9).sum())
        strikt_frueher += int((leer < zentral - 1e-9).sum())
    assert spaeter == 0 and strikt_frueher > 0


def test_gegenprobe_mit_abbruchzeit_wird_die_eigenschaft_verletzt():
    spaeter = 0
    for k in range(INSTANZEN):
        e = inst(k, rho=0.7, alpha=0.0, p=0.1)
        leer, zentral = np.asarray(E.ereignis_zentral(e, modus="leer", z=0.5)[0]), np.asarray(R.rek_zentral(e)[0])
        spaeter += int((leer > zentral + 1e-9).sum())
    assert spaeter > 0


def test_gegenprobe_mit_serverpausen_wird_die_eigenschaft_verletzt():
    import avd_pausen as PA
    spaeter = 0
    for k in range(5):
        e = S.eingaben(300 + k, 3000, n=6, rho=0.5, p=0.0, D=10.0, alpha=1.0, modell="pause", fp=0.05)
        P = PA.pausen(e, 0.05, "fest")
        leer = np.asarray(E.ereignis_zentral(e, modus="leer", P=P)[0])
        zentral = np.asarray(E.ereignis_zentral(e, modus="keine", P=P)[0])
        spaeter += int((leer > zentral + 1e-9).sum())
    assert spaeter > 0


def test_zwei_server_tied_ist_gemeinsame_schlange():
    """Bei zwei Servern stehen beide Schlangen für dieselben Anfragen. Gleiche Dauer auf beiden Servern vorausgesetzt (R2 = R1), sonst zieht tied je nach
    Server eine andere Dauer als die gemeinsame Schlange und die Antwortzeiten stimmen nur in der Verteilung überein."""
    for k in range(INSTANZEN):
        e = inst(k, n=2, rho=0.5, p=0.1, alpha=float(k % 2))
        e = dataclasses.replace(e, R2=list(e.R1))
        assert np.allclose(R.rek_tied(e)[0], R.rek_zentral(e)[0], atol=1e-9, rtol=0), k


def test_tied_ist_ab_drei_servern_nicht_die_gemeinsame_schlange():
    e = inst(0, n=4, rho=0.6)
    assert not np.allclose(R.rek_tied(e)[0], R.rek_zentral(e)[0])


def test_grenzfaelle_der_wartezeit():
    """τ sehr groß: nie eine zweite Kopie, also die Regel ohne Zweitstart; τ = 0 mit zufälligem Ziel ist sofort verdoppeln."""
    for k in range(5):
        e = inst(k, n=5)
        a, _, zw = E.ereignis_schlangen(e, tau=1e12, wahl="jsq2")
        assert zw == 0 and np.allclose(a, R.rek_eine(e, "jsq2")[0])
        a, _, zw = E.ereignis_zentral(e, modus="umzug", tau=1e12)
        assert zw == 0 and np.allclose(a, R.rek_zentral(e)[0])
        assert np.allclose(E.ereignis_schlangen(e, tau=0.0, wahl="zufall")[0], R.rek_sofort(e)[0])


def _durchlauf(e, modus, tau=0.0):
    prot = []
    antwort, _, _ = E.ereignis_zentral(e, modus=modus, tau=tau, protokoll=prot)
    return np.asarray(antwort), prot


@pytest.mark.parametrize("modus,tau,hoechstens", [("leer", 0.0, 2), ("umzug", 3.0, 1)])
def test_protokoll_invarianten(modus, tau, hoechstens):
    """Je Server höchstens ein Start zur Zeit, zwei Kopien nie auf demselben Server, genau eine fertige Kopie je Anfrage, Antwort = deren Ende."""
    for k in range(10):
        e = inst(k, n=5, rho=0.6)
        antwort, prot = _durchlauf(e, modus, tau)
        server = {}                      # Server -> (Anfrage, Kopie), solange belegt
        laufend = {}                     # Anfrage -> {Kopie: Server}
        fertig = {}
        for t, art, i, kopie, s in prot:
            if art == "start":
                assert s not in server, (k, t, s)
                server[s] = (i, kopie)
                laufend.setdefault(i, {})[kopie] = s
                assert len(laufend[i]) <= hoechstens, (k, i)
                assert len(set(laufend[i].values())) == len(laufend[i]), (k, i)
            else:
                assert server.get(s) == (i, kopie), (k, t, art, i, kopie, s)
                del server[s]
                del laufend[i][kopie]
                if art == "fertig":
                    assert i not in fertig
                    fertig[i] = t
        assert len(fertig) == e.N and not server
        assert np.allclose([fertig[i] - e.an[i] for i in range(e.N)], antwort)


@pytest.mark.parametrize("regel", ["zufall", "jsq2", "tied", "zentral", "sofort", "frist_zufall", "frist_jsq2", "leer", "umzug"])
def test_alle_zeiten_mal_c_skaliert_die_antwortzeiten(regel):
    e = inst(1, n=5)
    c = 3.5
    a = ev.rechne_regel(e, regel, tau=2.0, z=0.5)
    b = ev.rechne_regel(skaliert(e, c), regel, tau=2.0 * c, z=0.5 * c)
    assert np.allclose(b.antwort, c * a.antwort, rtol=1e-9) and b.zweitstarts == a.zweitstarts
    assert b.arbeit == pytest.approx(c * a.arbeit, rel=1e-9)


@pytest.mark.parametrize("regel", ["zufall", "jsq2", "tied", "zentral", "sofort", "frist_jsq2", "leer", "umzug"])
def test_gleicher_zufalls_seed_gleiche_ausgabe_anderer_seed_andere(regel):
    a = ev.rechne_regel(inst(2), regel, tau=2.0)
    b = ev.rechne_regel(inst(2), regel, tau=2.0)
    c = ev.rechne_regel(inst(3), regel, tau=2.0)
    assert np.array_equal(a.antwort, b.antwort) and a.arbeit == b.arbeit
    assert not np.array_equal(a.antwort, c.antwort)


def test_jede_regel_weicht_von_jeder_anderen_ab():
    """Zweig-Test: Keine zwei Regeln sind dieselbe Abbildung (α = 1, mittlere Last, kleine Instanz)."""
    e = inst(7, n=6, rho=0.6, N=2500)
    antworten = {r: ev.rechne_regel(e, r, tau=2.0).antwort for r in ("zufall", "jsq2", "tied", "zentral", "sofort", "frist_zufall", "frist_jsq2", "leer", "umzug")}
    for (r1, a1), (r2, a2) in itertools.combinations(antworten.items(), 2):
        assert not np.allclose(a1, a2), (r1, r2)


def test_verdraengen_geschieht_in_der_handinstanz_und_in_zufallsinstanzen():
    """Eine neue Anfrage verdrängt die jüngste Zweitkopie: im Protokoll steht ein „abbruch“ einer Zweitkopie zu einem Zeitpunkt, an dem ein Start folgt."""
    e = inst(4, n=3, rho=0.7)
    prot = []
    E.ereignis_zentral(e, modus="leer", protokoll=prot)
    verdraengt = [x for x in prot if x[1] == "abbruch" and x[3] == 1]
    assert verdraengt
    gleiche_zeit_start = {(t, s) for t, art, _i, k, s in prot if art == "start" and k == 0}
    assert any((t, s) in gleiche_zeit_start for t, _a, _i, _k, s in verdraengt)


def test_regeln_mit_einem_start_je_anfrage_haengen_nicht_von_alpha_ab_als_band():
    """Die Verteilung eines einzelnen Starts ist für jedes α gleich: Anteil über der Frist der gemeinsamen Schlange liegt für α = 0 und 1 innerhalb des Bandes."""
    werte = []
    for alpha in (0.0, 1.0):
        e = S.eingaben(31, 30_000, n=20, rho=0.5, p=0.05, D=10.0, alpha=alpha)
        werte.append(ev.kennzahlen(ev.rechne_regel(e, "zentral"), 10.0)["spaet"])
    assert abs(werte[0] - werte[1]) < 0.010
    assert all(0.04 < w < 0.06 for w in werte)
