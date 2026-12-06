"""Claims: jede Zahl der README steht hier (Tabelle „Zahl → Test“ in der README). Ganzzahlen und geschlossene Formeln exakt, Zahlen aus Zufallsläufen als Band.

Die Bänder sind um die im Bau gemessenen Werte gelegt (Breite mindestens vier Standardfehler der Messung). Gemessen wurde mit den Werkzeugen `tools/avd_make_*.py`;
die Tabellen `avd_tab_*.json` sind eingefroren, `--check` jedes Werkzeugs rechnet Prüfzellen neu.
"""

import pytest

import avd_formeln as FO
import avd_frozen as FZ

ALPHAS = (0.0, 0.25, 0.5, 0.75, 1.0)


def a(alpha, regel, groesse):
    return FZ.alpha_wert(alpha, regel, groesse)


# --------------------------------------------------------------------------- Haupttabelle (Last 0,5, p = 5 %, D = F = 10 s, Abbruch ohne Zeitverlust)
def test_gemeinsame_schlange_ist_fuer_jedes_alpha_gleich_bei_fuenf_prozent():
    for al in ALPHAS:
        assert 0.0470 < a(al, "zentral", "spaet") < 0.0530
        assert 1.45 < a(al, "zentral", "mittel") < 1.55 and 11.3 < a(al, "zentral", "p99") < 11.9


def test_zweitkopie_auf_freie_server_ueber_alpha():
    erwartet = {0.0: (0.0470, 0.0530), 0.25: (0.0345, 0.0405), 0.5: (0.0230, 0.0280), 0.75: (0.0120, 0.0155), 1.0: (0.0018, 0.0030)}
    for al, (lo, hi) in erwartet.items():
        assert lo < a(al, "leer", "spaet") < hi, al
    assert a(0.0, "leer", "spaet") == pytest.approx(a(0.0, "zentral", "spaet"), abs=1e-12)     # α = 0: Anfrage für Anfrage gleich
    assert a(0.0, "leer", "p99") == pytest.approx(a(0.0, "zentral", "p99"), abs=1e-9)


def test_leerlauf_formel_trifft_zweitkopie_auf_freie_server_bei_halber_last():
    for al in ALPHAS:
        assert abs(100 * (a(al, "leer", "spaet") - FZ.alpha_formel(al))) < 0.03, al            # Prozentpunkte
    assert [round(100 * FZ.alpha_formel(al), 2) for al in ALPHAS] == [5.00, 3.77, 2.57, 1.40, 0.25]


def test_rechenzeit_der_zweitkopie_auf_freie_server():
    erwartet = {0.0: (1.70, 1.80), 0.25: (1.62, 1.72), 0.5: (1.52, 1.62), 0.75: (1.41, 1.51), 1.0: (1.30, 1.40)}
    for al, (lo, hi) in erwartet.items():
        assert lo < a(al, "leer", "arbeit") < hi, al
    assert 0.75 < a(0.0, "leer", "zweit") < 0.80 and 0.95 < a(1.0, "leer", "zweit") < 0.98


def test_das_99_prozent_quantil_faellt_erst_bei_ursache_am_server_steil():
    assert a(0.5, "leer", "p99") > 10.0 and a(0.5, "zentral", "p99") - a(0.5, "leer", "p99") < 1.2
    assert a(1.0, "leer", "p99") < 5.5
    assert FO.beide_langsam(0.05, 0.5) > 0.01 > FO.beide_langsam(0.05, 0.9)


def test_andere_regeln_ueber_alpha():
    assert 0.150 < a(0.0, "zufall", "spaet") < 0.160 and 0.150 < a(1.0, "zufall", "spaet") < 0.160
    assert 0.069 < a(0.0, "jsq2", "spaet") < 0.074 and 0.050 < a(0.0, "tied", "spaet") < 0.054
    assert 0.066 < a(0.0, "sofort", "spaet") < 0.073 and 0.002 < a(1.0, "sofort", "spaet") < 0.005
    assert 0.052 < a(0.0, "frist_jsq2", "spaet") < 0.058 and a(1.0, "frist_jsq2", "spaet") < 0.0035


def test_neustart_gegen_zweitkopie_bei_ursache_am_server():
    assert 0.0045 < a(1.0, "umzug", "spaet") < 0.0070
    assert a(1.0, "umzug", "arbeit") < 1.0 < a(1.0, "leer", "arbeit")        # der Neustart rechnet kürzer als ohne, die Zweitkopie länger
    assert a(0.0, "umzug", "spaet") == pytest.approx(a(0.0, "zentral", "spaet"), abs=0.003)


def test_ohne_abbruch_waechst_die_schlange_bei_halber_last():
    ab = FZ.lade("alpha")["ohne_abbruch"]
    assert ab["0.4"]["doppelt_erste_haelfte"] > ab["0.4"]["zufall_mittel"] * 1.3        # schon bei 0,4 schlechter als eine zufällige Kopie
    assert ab["0.5"]["doppelt_zweite_haelfte"] > 1.3 * ab["0.5"]["doppelt_erste_haelfte"] > 100.0 * 0.9
    assert ab["0.2"]["doppelt_erste_haelfte"] < ab["0.2"]["zufall_mittel"]


def test_siegquote_der_zweitkopie_im_leerlauf():
    s = FZ.lade("alpha")["siegquote"]
    assert s["0.0"] < 2.0 and 45.0 < s["1.0"] < 53.0 and s["0.0"] < s["0.25"] < s["0.5"] < s["0.75"] < s["1.0"]


# --------------------------------------------------------------------------- Raster (Anteil über der Frist, p99, Mittel; Regel auf anderen Zufalls-Seeds gewählt als bewertet)
@pytest.mark.parametrize("vergleich,kennzahl,alpha,ab10,ab25,n", [
    ("A", "spaet", 1.0, 36, 35, 36), ("A", "p99", 1.0, 28, 22, 36), ("A", "mittel", 1.0, 24, 9, 36),
    ("A", "spaet", 0.0, 0, 0, 30), ("A", "p99", 0.0, 0, 0, 30), ("A", "mittel", 0.0, 0, 0, 30),
    ("B", "spaet", 1.0, 32, 31, 36), ("E", "spaet", 1.0, 32, 31, 36),
])
def test_rasterzaehlung(vergleich, kennzahl, alpha, ab10, ab25, n):
    z = FZ.raster_zaehlung(vergleich, kennzahl, alpha)
    assert (z["n"], z["ab10"], z["ab25"]) == (n, ab10, ab25)


def test_kleinster_gewinn_beim_anteil_und_lagen_nahe_der_schwelle():
    g = FZ.raster_gewinne("A", "spaet", 1.0)
    assert min(x[2] for x in g) == pytest.approx(0.183, abs=0.01) and min(g, key=lambda x: x[2])[0] == "D = 3"
    nah = [x for x in FZ.raster_gewinne("A", "p99", 1.0) if abs(x[2] - 0.10) < 0.02]
    assert len(nah) >= 1 and ("Pause exponentiell", 0.3) in {(x[0], x[1]) for x in nah}


def test_beste_regel_ohne_zweitkopie_beim_p99_und_mittel_ist_die_gemeinsame_schlange():
    for m in ("p99", "mittel"):
        gewaehlt = FZ.gewaehlte_regeln(m, None, "ohne")
        assert gewaehlt == {"zentral": 66}, (m, gewaehlt)


def test_zweitkopie_auf_freie_server_wird_am_haeufigsten_gewaehlt():
    assert FZ.gewaehlte_regeln("spaet", 1.0, "doppelt") == {"leer": 33, "frist_jsq2": 3}
    assert FZ.gewaehlte_regeln("p99", 1.0, "doppelt") == {"leer": 36}


def test_neustart_holt_im_median_vier_fuenftel_der_verbesserung():
    w = FZ.anteil_des_gewinns_durch_neustart()
    anteile = [x[0] for x in w]
    assert len(anteile) == 36 and 0.82 < sorted(anteile)[18] < 0.86
    assert sum(x >= 0.8 for x in anteile) == 20 and sum(x >= 0.5 for x in anteile) == 28


def test_zuteilung_zaehlt_ohne_gemeinsame_schlange():
    assert FZ.raster_zaehlung("C1", "spaet", 0.0)["ab10"] == 24 and FZ.raster_zaehlung("C1", "spaet", 0.0)["n"] == 30
    z = FZ.raster_zaehlung("C2", "spaet", 0.0)
    assert z["ab10"] == 0 and z["schlechter"] == 24
    assert FZ.raster_zaehlung("D", "spaet", 0.0)["ab10"] == 0


def test_gegner_neustart_beim_neustart_gegen_gemeinsame_schlange_bei_ursache_in_der_anfrage_nie_besser():
    for m in ("spaet", "p99", "mittel"):
        assert FZ.raster_zaehlung("E", m, 0.0)["ab10"] == 0
    assert FZ.raster_zaehlung("E", "mittel", 0.0)["schlechter"] == 30


def test_abbruchzeit_macht_das_mittel_bei_ursache_in_der_anfrage_schlechter():
    for variante, lo, hi in (("Abbruchzeit 2 s", 0.15, 0.35), ("Abbruchzeit 0,5 s", 0.03, 0.15)):
        w = FZ.lage(variante, 0.7, 0.0)["werte"]
        schlechter = w["leer|None"]["mittel"] / w["zentral|None"]["mittel"] - 1.0
        assert lo < schlechter < hi, (variante, schlechter)
    for variante in ("Abbruchzeit 0,5 s", "Abbruchzeit 2 s"):
        w = FZ.lage(variante, 0.5, 0.0)["werte"]
        assert w["leer|None"]["mittel"] > w["zentral|None"]["mittel"]


def test_kleine_verlangsamung_und_serverpausen():
    for rho in (0.3, 0.5, 0.7):
        w = FZ.lage("D = 3", rho, 1.0)["werte"]
        assert 0.06 < w["zentral|None"]["spaet"] < 0.075 and w["leer|None"]["spaet"] < w["zentral|None"]["spaet"]
        assert w["leer|None"]["p99"] / w["zentral|None"]["p99"] > 0.90          # das 99-%-Quantil sinkt um weniger als 10 %
    for variante in ("Pause fest", "Pause exponentiell"):
        for rho in (0.3, 0.5, 0.7):
            w = FZ.lage(variante, rho, 1.0)["werte"]
            assert w["leer|None"]["spaet"] < 0.4 * w["zentral|None"]["spaet"]   # der Anteil über der Frist fällt stark
            assert 0.80 < w["leer|None"]["p99"] / w["zentral|None"]["p99"] <= 1.0001
            assert w["leer|None"]["mittel"] / w["zentral|None"]["mittel"] > 0.93


# --------------------------------------------------------------------------- Wartezeit τ (Last 0,5, D = F = 10 s, drei Zufalls-Seeds mit je 200.000 Anfragen)
def zeile(p, alpha):
    return FZ.tau_zeile(p, alpha)


def test_zweitkopie_nach_drei_sekunden_bei_ursache_am_server():
    z = zeile(0.05, 1.0)["frist_jsq2|3.0"]
    assert 0.0026 < z["spaet"] < 0.0034 and 0.12 < z["zweit"] < 0.16 and 0.84 < z["arbeit"] < 0.90      # weniger Rechenzeit als ohne Kopie
    assert 0.0165 < zeile(0.05, 1.0)["frist_jsq2|8.0"]["spaet"] < 0.0190


def test_zweitkopie_nach_der_frist_hilft_kaum():
    z = zeile(0.05, 1.0)
    assert 0.066 < z["frist_jsq2|10.0"]["spaet"] < z["ohne_jsq2"]["spaet"] < 0.075
    assert z["ohne_jsq2"]["p95"] > 10.0            # mehr als 5 % über der Frist: das 95-%-Quantil liegt dahinter
    assert 10.3 < z["ohne_jsq2"]["p95"] < 10.8


def test_neustart_ist_nicht_monoton_in_tau_und_folgt_der_leerlauf_formel():
    z = zeile(0.05, 1.0)
    u = {t: z[f"umzug|{t}"]["spaet"] for t in (3.0, 4.0, 5.0, 6.0)}
    assert u[5.0] > 1.4 * u[4.0] and u[5.0] > 1.4 * u[6.0]
    for t in (3.0, 4.0, 5.0, 6.0):                                  # Simulation unter Last 0,5 gegen Leerlauf-Formel (Prozentpunkte)
        assert abs(100 * (u[t] - FO.ueber_neustart_nach_tau(t, 0.05, 1.0, 10.0))) < 0.06, t
    assert [round(100 * FO.ueber_neustart_nach_tau(t, 0.05, 1.0, 10.0), 2) for t in (3.0, 4.0, 5.0, 6.0)] == [0.57, 0.57, 0.92, 0.57]


def test_neustart_bei_ursache_in_der_anfrage_verlaengert_das_quantil():
    z = zeile(0.05, 0.0)
    assert abs(z["umzug|3.0"]["spaet"] - z["ohne_zentral"]["spaet"]) < 0.002
    assert 14.0 < z["umzug|3.0"]["p99"] < 15.2 and 11.4 < z["ohne_zentral"]["p99"] < 11.9 and 1.15 < z["umzug|3.0"]["arbeit"] < 1.23


def test_zweitkopie_nach_tau_bei_zwei_prozent_langsamer_starts():
    z = zeile(0.02, 1.0)
    assert 0.0170 < z["ohne_zentral"]["spaet"] < 0.0230 and z["leer"]["spaet"] < 0.001
    assert z["frist_jsq2|3.0"]["spaet"] < 0.0008 and z["umzug|3.0"]["spaet"] < 0.0030


# --------------------------------------------------------------------------- viele Teilanfragen (100 Server, p = 1 %, Last 0,3, fünf Zufalls-Seeds)
def test_fanout_bei_ursache_am_server():
    erwartet = {1: (0.0085, 0.0115, 0.0000, 0.0004), 10: (0.090, 0.103, 0.0010, 0.0022), 50: (0.380, 0.415, 0.0055, 0.0090), 100: (0.620, 0.655, 0.025, 0.037)}
    for m, (lo, hi, lo2, hi2) in erwartet.items():
        z = FZ.faecher_zeile(m, 1.0)
        assert lo < z["zentral"]["anteil"] < hi and lo2 <= z["leer"]["anteil"] < hi2, m
        assert z["leer"]["p99"] < z["zentral"]["p99"]
    assert 0.0120 < FZ.faecher_zeile(100, 1.0)["leerlauf_doppelt"] < 0.0160       # Leerlauf-Formel liegt unter der Simulation: die Teilanfragen kommen gleichzeitig


def test_fanout_leerlauf_formel_trifft_den_fall_ohne_zweitkopie():
    for m in (1, 10, 50, 100):
        z = FZ.faecher_zeile(m, 1.0)
        assert abs(z["zentral"]["anteil"] - z["leerlauf_einzeln"]) < 4 * z["zentral"]["se"] + 0.002, m
    assert FZ.faecher_zeile(100, 1.0)["leerlauf_einzeln"] == pytest.approx(FO.fanout_leerlauf(FO.ueber_einzeln(10.0, 0.01, 10.0), 100), rel=1e-12)


def test_fanout_ursache_in_der_anfrage_aendert_nichts():
    for m in (1, 10, 50, 100):
        z = FZ.faecher_zeile(m, 0.0)
        assert z["leer"]["anteil"] == pytest.approx(z["zentral"]["anteil"], abs=1e-12) and z["leer"]["p99"] == pytest.approx(z["zentral"]["p99"], abs=1e-9)


# --------------------------------------------------------------------------- Schwellenlast beim Mittel
def test_schwellenlast_sofort_verdoppeln():
    s = {al: FZ.schwelle(al) for al in (0.0, 0.5, 1.0)}
    zufall = [s[al]["schwellen"]["sofort|zufall"] for al in (0.0, 0.5, 1.0)]
    assert zufall[0] == pytest.approx(0.76, abs=0.04) and zufall[1] == pytest.approx(0.86, abs=0.04) and zufall[2] >= 0.94
    assert [s[al]["schwellen"]["sofort|zentral"] for al in (0.0, 0.5, 1.0)] == [0.0, 0.26, 0.58]
    assert [s[al]["schwellen"]["sofort|tied"] for al in (0.0, 0.5)] == [0.0, 0.38]
    assert all(0.26 <= s[al]["schwellen"]["ohne_abbruch|zufall"] <= 0.34 for al in (0.0, 0.5, 1.0))


def test_schwellenlast_fuer_zwei_server_ist_exakt():
    erwartet = {0.0: 0.0, 0.25: 0.06, 0.5: 0.165, 0.75: 0.343, 1.0: 0.573}
    for al, w in erwartet.items():
        assert FZ.schwelle(al)["exakt_zwei_server"] == pytest.approx(w, abs=0.002), al


# --------------------------------------------------------------------------- Gegenfälle im Raster: genaue Bänder für die Zahlen der README
def _verhaeltnis(variante, rho, alpha, groesse, regel="leer|None"):
    w = FZ.lage(variante, rho, alpha)["werte"]
    return w[regel][groesse] / w["zentral|None"][groesse] - 1.0


@pytest.mark.parametrize("variante,alpha,erwartet", [
    ("Abbruchzeit 2 s", 0.0, (8.4, 21.4, 27.5)), ("Abbruchzeit 2 s", 1.0, (-10.5, 2.0, 12.6)),
    ("Abbruchzeit 0,5 s", 0.0, (1.4, 7.7, 11.0)), ("Abbruchzeit 0,5 s", 1.0, (-15.8, -10.7, -5.0)),
])
def test_abbruchzeit_aendert_das_mittel_in_prozent(variante, alpha, erwartet):
    for rho, soll in zip((0.3, 0.5, 0.7), erwartet):
        assert 100 * _verhaeltnis(variante, rho, alpha, "mittel") == pytest.approx(soll, abs=1.5), (variante, alpha, rho)


def test_kleine_verlangsamung_zahlen():
    for rho, vorher, nachher, p99 in ((0.3, 6.94, 5.08, 6.3), (0.5, 6.95, 5.19, 5.6), (0.7, 7.04, 5.75, 2.6)):
        w = FZ.lage("D = 3", rho, 1.0)["werte"]
        assert 100 * w["zentral|None"]["spaet"] == pytest.approx(vorher, abs=0.15) and 100 * w["leer|None"]["spaet"] == pytest.approx(nachher, abs=0.15)
        assert -100 * _verhaeltnis("D = 3", rho, 1.0, "p99") == pytest.approx(p99, abs=1.0)


def test_neustart_bringt_bei_kleiner_verlangsamung_nichts():
    z = FZ.lage("D = 3", 0.5, 1.0)
    w = z["werte"]
    assert w[z["wahl"]["umzug|spaet"]]["spaet"] == pytest.approx(w["zentral|None"]["spaet"], abs=0.003)
    unter = sorted((v, r) for v, r, g in FZ.raster_gewinne("E", "spaet", 1.0) if g < 0.10)
    assert unter == [("D = 3", 0.3), ("D = 3", 0.5), ("D = 3", 0.7), ("Pause exponentiell", 0.7)]


def test_serverpausen_p99_mittel_und_anteil():
    soll = {"Pause fest": (16.4, 8.9, 3.1), "Pause exponentiell": (9.6, 5.1, 1.2)}
    for variante, werte in soll.items():
        for rho, s in zip((0.3, 0.5, 0.7), werte):
            assert -100 * _verhaeltnis(variante, rho, 1.0, "p99") == pytest.approx(s, abs=1.5), (variante, rho)
            assert -100 * _verhaeltnis(variante, rho, 1.0, "mittel") < 6.0
            w = FZ.lage(variante, rho, 1.0)["werte"]
            assert 0.0012 < w["zentral|None"]["spaet"] < 0.0040 and 0.0 < w["leer|None"]["spaet"] < 0.0005


# --------------------------------------------------------------------------- Live-Länge (30.000 Anfragen) und Einschwingen: 50 kurze Läufe gegen drei Läufe mit 400.000 Anfragen
def einsch(rho, alpha):
    return FZ.lade("einschwingen")["lagen"][f"{rho}|{alpha}"]


def test_live_laenge_streuung_und_einschwingen():
    for rho, alpha in ((0.5, 1.0), (0.5, 0.5), (0.8, 1.0), (0.8, 0.5), (0.5, 0.0), (0.8, 0.0)):
        z = einsch(rho, alpha)
        assert 0.0010 < z["zentral"]["spaet"]["sd"] < 0.0016, (rho, alpha)                 # Standardabweichung des Anteils: rund 0,13 Prozentpunkte
        lang, kurz, sd = z["zentral"]["spaet"]["lang"], z["zentral"]["spaet"]["mittel"], z["zentral"]["spaet"]["sd"]
        assert abs(kurz - lang) < 3 * sd / 50 ** 0.5 + 0.0003, (rho, alpha)               # kein Fehler durch das Einschwingen außerhalb der Messgenauigkeit
        assert abs(z["zentral"]["mittel"]["mittel"] / z["zentral"]["mittel"]["lang"] - 1.0) < 0.01


def test_zweitkopie_unterbietet_die_gemeinsame_schlange_in_allen_kurzen_laeufen():
    for rho, alpha in ((0.5, 1.0), (0.5, 0.5), (0.8, 1.0), (0.8, 0.5)):
        assert einsch(rho, alpha)["zaehlung"]["leer_unter_zentral"] == 50, (rho, alpha)
    for rho in (0.5, 0.8):
        z = einsch(rho, 0.0)["zaehlung"]
        assert z["leer_gleich_zentral"] == 50 and z["leer_unter_zentral"] == 0


def test_knappe_unterschiede_entscheidet_ein_lauf_nicht():
    z = einsch(0.5, 0.0)["zaehlung"]
    assert z["sofort_unter_jsq2_spaet"] == 43 and z["sofort_unter_jsq2_mittel"] == 0 and z["laeufe"] == 50       # 7 von 50 Läufen kehren die Reihenfolge um
    assert einsch(0.8, 0.0)["zaehlung"]["sofort_unter_jsq2_spaet"] == 0


def test_bei_alpha_null_und_hoher_last_ist_sofort_verdoppeln_nicht_eingeschwungen():
    z = einsch(0.8, 0.0)
    assert z["zaehlung"]["sofort_nicht_eingeschwungen"] >= 10
    assert z["sofort"]["drift"]["lang"] > 1.3 and z["sofort"]["mittel"]["lang"] > 1.3 * z["sofort"]["mittel"]["mittel"]    # lange Läufe zeigen ein größeres Mittel als kurze
    assert einsch(0.5, 0.0)["zaehlung"]["sofort_nicht_eingeschwungen"] == 0


# --------------------------------------------------------------------------- weitere Zahlen der README
def test_siegquote_der_zweitkopie_nach_drei_sekunden_im_leerlauf():
    s = FZ.lade("alpha")["siegquote"]
    for al, (lo, hi) in {"0.0": (0.5, 1.5), "0.25": (12.5, 14.5), "0.5": (24.5, 27.0), "0.75": (36.5, 38.8), "1.0": (48.0, 50.5)}.items():
        assert lo < s[al] < hi, al


def test_mittel_und_rechenzeit_bei_ursache_am_server():
    assert 1.00 < a(1.0, "leer", "mittel") < 1.06 and 1.45 < a(1.0, "zentral", "mittel") < 1.55
    assert 4.6 < a(1.0, "leer", "p99") < 5.2 and 10.6 < a(0.5, "leer", "p99") < 11.2 and 11.3 < a(0.5, "zentral", "p99") < 11.9
    assert 1.325 < a(1.0, "leer", "arbeit") < 1.345 and 0.88 < a(1.0, "umzug", "arbeit") < 0.91


def test_bei_hoher_last_liegt_die_simulation_ueber_der_leerlauf_formel():
    z = einsch(0.8, 0.5)["leer"]["spaet"]
    assert z["lang"] > FO.ueber_sofort(10, 0.05, 0.5, 10.0) + 0.003 and z["lang"] == pytest.approx(0.030, abs=0.002)


def test_neustart_bei_langer_zusatzdauer_und_fester_grunddauer_bei_last_null_komma_drei():
    for variante in ("D = 30", "Grunddauer fest"):
        z = FZ.lage(variante, 0.3, 1.0)
        w = z["werte"]
        assert w["zentral|None"]["spaet"] == pytest.approx(0.0201, abs=0.002)
        assert w["leer|None"]["spaet"] < 0.0008 and w[z["wahl"]["umzug|spaet"]]["spaet"] < 0.0008


def test_lagen_nahe_der_schwelle_von_zehn_prozent_beim_99_prozent_quantil():
    nah = {(x[0], x[1]) for x in FZ.raster_gewinne("A", "p99", 1.0) if abs(x[2] - 0.10) < 0.02}
    assert nah == {("p = 0,5 %", 0.7), ("Pause fest", 0.5), ("Pause exponentiell", 0.3)}
