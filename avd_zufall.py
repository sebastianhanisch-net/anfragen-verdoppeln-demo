"""Zufall der Demo: je Zweck ein eigener Strom aus Zufalls-Seed und Zweck-Nummer.

`numpy.random.default_rng(SeedSequence([Zufalls-Seed, Zweck]))`: gleicher Zufalls-Seed, gleiche Ausgabe; jede Regel sieht dieselben Anfragen
(gemeinsame Zufallszahlen). Nie Python-`hash()`.

Warum nicht der ganzzahlige SplitMix64 mit exakter Exponentialziehung (Vorlage `rng_splitmix64_exact.py` des Portfolios)? Dort läuft jede
Exponentialziehung über `decimal` mit 45 Stellen. Ein Lauf braucht je Anfrage mindestens drei Ziehungen, 30.000 Anfragen sind die Live-Länge,
und die vorgerechneten Tabellen brauchen Hunderte Millionen Ziehungen (Messung der Zeit je Ziehung: `tools/avd_zeit_rng.py`, Ergebnis in der README). Folge: Die
Exponentialziehungen kommen aus der C-Bibliothek, Simulationszahlen sind in Tests Bänder, keine bitgleichen Werte.
"""

import numpy as np

# Zweck-Nummern der Zufallsströme
ANKUNFT = 1          # Ankunftsabstände
GRUNDZEIT = 2        # Grundbearbeitungszeit X der Anfrage (bei jedem Start gleich)
SCHWER = 3           # ist die Anfrage selbst langsam (Ursache in der Anfrage)
VERLANGSAMUNG = 4    # ist der erste bzw. zweite Start auf dem Server langsam
EIGENE_DAUER = 6     # unabhängige Dauer je Kopie (nur Prüfmodell „iid“)
ZUTEILUNG = 7        # zufällige Server der ersten und zweiten Kopie
ZIEL_JSQ2 = 8        # Ziele der Zweitkopie bei „kürzere von zwei“
FREIER_SERVER = 9    # Wahl unter den freien Servern (gemeinsame Schlange)
NEUZIEHEN = 10       # neu gezogene Verlangsamung eines neuen Starts
STOSS = 20           # Ankunftszeiten der Nutzeranfragen (Teilanfragen)
PAUSEN = 100         # Serverpausen (Basis, plus Servernummer)


def strom(zufalls_seed, zweck):
    """Eigener Zufallsstrom für (Zufalls-Seed, Zweck)."""
    return np.random.default_rng(np.random.SeedSequence([int(zufalls_seed), int(zweck)]))
