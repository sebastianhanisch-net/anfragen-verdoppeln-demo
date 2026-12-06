"""Gemeinsames der Werkzeuge `avd_make_*.py`: Pfade, JSON schreiben und lesen, Prüfzellen.

Jede vorgerechnete Tabelle (`avd_tab_*.json` im Repo-Wurzelordner) enthält `meta` (Erzeuger, Parameter, Seeds, Längen) und `pruefzellen`: wenige kurze
Läufe, die `--check` neu rechnet und mit den gespeicherten Werten vergleicht (relative Toleranz 1e-6, weil Exponentialziehungen aus der C-Bibliothek
auf anderen Plattformen in der letzten Stelle abweichen können). Ändert sich der Kern oder ein Parameter, schlägt `--check` fehl: Tabelle neu erzeugen.
"""

import json
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
if str(WURZEL) not in sys.path:
    sys.path.insert(0, str(WURZEL))


def pfad(name):
    return WURZEL / f"avd_tab_{name}.json"


def schreibe(name, daten):
    pfad(name).write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def lade(name):
    return json.loads(pfad(name).read_text(encoding="utf-8"))


def vergleiche_pruefzellen(gespeichert, neu, toleranz=1e-6):
    """Liste der abweichenden Prüfzellen (leer = in Ordnung)."""
    schlecht = []
    for k, w in neu.items():
        alt = gespeichert.get(k)
        if alt is None or abs(alt - w) > toleranz * max(1.0, abs(w)):
            schlecht.append(f"{k}: gespeichert {alt}, neu {w}")
    schlecht += [f"{k}: nur gespeichert" for k in gespeichert if k not in neu]
    return schlecht


def main_check(name, parameter, pruefzellen):
    """Gemeinsamer `--check`: Parameter gleich, Prüfzellen gleich. Gibt den Prozess-Rückgabewert zurück."""
    daten = lade(name)
    fehler = []
    if daten["meta"]["parameter"] != json.loads(json.dumps(parameter)):
        fehler.append("Parameter des Werkzeugs weichen von meta.parameter der Datei ab")
    fehler += vergleiche_pruefzellen(daten["pruefzellen"], pruefzellen())
    if fehler:
        print(f"avd_tab_{name}.json: NICHT in Ordnung")
        for f in fehler:
            print("  ", f)
        return 1
    print(f"avd_tab_{name}.json: in Ordnung ({len(daten['pruefzellen'])} Prüfzellen neu gerechnet)")
    return 0
