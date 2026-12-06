"""Vorgerechnete Tabellen (`avd_tab_*.json`, erzeugt von `tools/avd_make_*.py`) lesen und auswerten.

Die Tabellen gelten für die dort genannten festen Annahmen (`meta.parameter`); die App zeigt sie mit diesen Annahmen und markiert den gewählten Wert.
Die Zählungen über das Raster („in k von m Lagen“) werden aus den gespeicherten Lagen gebildet, nicht von Hand eingetragen.
"""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

WURZEL = Path(__file__).resolve().parent
KOSTEN_VARIANTEN = ("Abbruchzeit 0,5 s", "Abbruchzeit 2 s")      # Hauptraster = alle übrigen Lagen
MASSE = {"spaet": "Anteil über der Frist", "p99": "99-%-Quantil", "mittel": "Mittel"}


@lru_cache(maxsize=None)
def lade(name):
    return json.loads((WURZEL / f"avd_tab_{name}.json").read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- Haupttabelle über α
def alpha_wert(alpha, regel, groesse):
    """Wert aus der Haupttabelle (Last 0,5, p = 5 %, D = Frist = 10 s): groesse = spaet, mittel, p99, arbeit, zweit, spaet_3 ..."""
    return lade("alpha")["regeln"][f"{alpha}|{regel}"][groesse]


def alpha_formel(alpha, frist=10):
    return lade("alpha")["formel"][str(alpha)][f"{frist:g}"]


# --------------------------------------------------------------------------- Raster
def zellen():
    return lade("raster")["zellen"]


def hauptraster(alpha):
    """Lagen des Hauptrasters (ohne die Varianten mit Abbruchzeit) für Ursache alpha (1.0 oder 0.0)."""
    return [z for z in zellen() if z["alpha"] == alpha and z["variante"] not in KOSTEN_VARIANTEN]


def kosten_lagen():
    return [z for z in zellen() if z["variante"] in KOSTEN_VARIANTEN]


def _schluessel(z, spec, m):
    return z["wahl"][f"{spec[5:]}|{m}"] if spec.startswith("wahl:") else spec


def gewinne(lagen, m, ohne, doppelt):
    """Gewinn 1 − Wert(doppelt)/Wert(ohne) je Lage. `ohne` und `doppelt`: fester Schlüssel („zentral|None“) oder „wahl:<Gruppe>“ (auf den Abstimm-Seeds gewählt)."""
    aus = []
    for z in lagen:
        a, b = z["werte"][_schluessel(z, ohne, m)][m], z["werte"][_schluessel(z, doppelt, m)][m]
        aus.append(1.0 - b / a)
    return aus


def zaehle(g):
    """Zählung eines Gewinn-Vektors: Zahl der Lagen mit Gewinn ≥ 25 % bzw. ≥ 10 %, unter 5 %, mit Verschlechterung über 1 %, Minimum, Median, Maximum."""
    g = np.asarray(g)
    return {"n": int(len(g)), "ab25": int((g >= 0.25).sum()), "ab10": int((g >= 0.10).sum()), "unter5": int((g < 0.05).sum()),
            "schlechter": int((g < -0.01).sum()), "min": float(g.min()), "median": float(np.median(g)), "max": float(g.max())}


VERGLEICHE = {
    "A": ("wahl:ohne", "wahl:doppelt"),                 # bestes Verdoppeln gegen beste Regel ohne Zweitkopie (ohne Neustart)
    "B": ("wahl:ohne_mit_neustart", "wahl:doppelt"),    # dasselbe, der Neustart zählt zu den Gegnern
    "C1": ("jsq2|None", "wahl:frist_jsq2"),             # Zweitkopie nach τ (kürzere von zwei) gegen kürzere von zwei
    "C2": ("tied|None", "wahl:frist_jsq2"),             # dasselbe gegen tied
    "D": ("zentral|None", "leer|None"),                 # Zweitkopie auf freie Server gegen gemeinsame Schlange
    "E": ("zentral|None", "wahl:umzug"),                # Neustart gegen gemeinsame Schlange
    "F": ("wahl:umzug", "leer|None"),                   # Zweitkopie auf freie Server gegen Neustart
}


def raster_zaehlung(vergleich, m, alpha):
    ohne, doppelt = VERGLEICHE[vergleich]
    return zaehle(gewinne(hauptraster(alpha), m, ohne, doppelt))


def raster_gewinne(vergleich, m, alpha):
    ohne, doppelt = VERGLEICHE[vergleich]
    lagen = hauptraster(alpha)
    return [(z["variante"], z["rho"], g) for z, g in zip(lagen, gewinne(lagen, m, ohne, doppelt))]


def gewaehlte_regeln(m, alpha, gruppe):
    """Wie oft wurde welche Regel gewählt (Lagen des Hauptrasters, beide Ursachen wenn alpha None)?"""
    lagen = hauptraster(alpha) if alpha is not None else hauptraster(1.0) + hauptraster(0.0)
    zaehler = {}
    for z in lagen:
        regel = z["wahl"][f"{gruppe}|{m}"].split("|")[0]
        zaehler[regel] = zaehler.get(regel, 0) + 1
    return zaehler


def anteil_des_gewinns_durch_neustart():
    """Verbesserung (Anteil über der Frist), die der Neustart gegenüber der besten Regel ohne Zweitkopie erreicht, als Bruchteil der Verbesserung durch das
    Verdoppeln (Ursache am Server, Lagen mit Verbesserung durch das Verdoppeln)."""
    werte = []
    for z in hauptraster(1.0):
        w = z["werte"]
        ohne = w[z["wahl"]["ohne|spaet"]]["spaet"]
        umzug = w[z["wahl"]["umzug|spaet"]]["spaet"]
        dopp = w[z["wahl"]["doppelt|spaet"]]["spaet"]
        if ohne - dopp > 0:
            werte.append(((ohne - umzug) / (ohne - dopp), z["variante"], z["rho"]))
    return sorted(werte)


def lage(variante, rho, alpha):
    for z in zellen():
        if z["variante"] == variante and z["rho"] == rho and z["alpha"] == alpha:
            return z
    raise KeyError((variante, rho, alpha))


# --------------------------------------------------------------------------- Wartezeit τ, Fan-out, Schwelle
def tau_zeile(p, alpha):
    return lade("tau")["tabelle"].get(f"{p}|{alpha}")


def faecher_zeile(m, alpha):
    return lade("faecher")["zeilen"][f"{m}|{alpha}"]


def schwelle(alpha):
    return lade("schwelle")["alpha"][str(alpha)]
