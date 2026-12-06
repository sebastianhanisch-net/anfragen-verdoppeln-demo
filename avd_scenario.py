"""Eingaben eines Laufs: Ankünfte, Bearbeitungszeiten und Serverwahl je Anfrage, unabhängig von der Regel.

Modell (README und 📐-Expander): n gleiche Server, Poisson-Strom, Dauer eines Starts X + D·I. X ~ Exp(1) gehört zur Anfrage und ist bei jedem Start
gleich; I = 1 heißt „dieser Start ist langsam“, mit Wahrscheinlichkeit p für jeden Start. Ursache α (Anteil am Server): Die Anfrage selbst ist mit
h = p·(1 − α) langsam (dann jeder Start), sonst ist jeder Start unabhängig langsam mit s = (p − h)/(1 − h). Die Verteilung EINES Starts ist für jedes α
gleich. Last ρ = Ankunftsrate × mittlere Dauer eines Starts / n.

Alle Regeln eines Vergleichs bekommen dieselben Eingaben (gemeinsame Zufallszahlen); R1 und R2 sind die Dauern des ersten und eines zweiten Starts.
Herkunft: Bauweise nach dem Rechenskript der früheren Messung (nur als Beschreibung gelesen, neu geschrieben).
"""

from dataclasses import dataclass, field

import numpy as np

import avd_zufall as Z


@dataclass
class Eingaben:
    an: list           # Ankunftszeiten
    R1: list           # Dauer des ersten Starts je Anfrage
    R2: list           # Dauer eines zweiten Starts (nur für Regeln mit zweitem Start)
    a: list            # erster zufälliger Server je Anfrage
    b: list            # zweiter zufälliger Server (verschieden vom ersten)
    X: list            # Grundzeit der Anfrage
    schwer: list       # Anfrage selbst langsam
    s: float           # Wahrscheinlichkeit „Start langsam“ bei leichter Anfrage
    D: float
    n: int
    modell: str
    seed: int
    N: int
    extra: dict = field(default_factory=dict)


def verlangsamung(p, alpha):
    """(h, s): Anteil selbst langsamer Anfragen und Wahrscheinlichkeit eines langsamen Starts bei leichter Anfrage."""
    h = p * (1.0 - alpha)
    return h, (p - h) / (1.0 - h)


def erwartete_dauer(modell, p, D):
    """Mittlere Dauer eines Starts in Zeiteinheiten (Mittel von X ist 1)."""
    if modell == "plus":
        return 1.0 + p * D
    if modell == "mal":
        return 1.0 + p * (D - 1.0)
    return 1.0


def eingaben(seed, N, n=20, rho=0.5, p=0.05, D=10.0, alpha=1.0, modell="plus", basis="exp", fp=0.0):
    """Zieht alle Zufallsgrößen eines Laufs.

    modell: "plus" (Dauer X + D·I), "mal" (X·D bei I = 1), "pause" (Dauer X, dazu Serverpausen mit Anteil fp der Zeit),
    "iid" (je Start unabhängig Exp(1); nur als Prüfmodell). basis: "exp" (X ~ Exp(1)) oder "fest" (X = 1).
    """
    if n < 2:
        raise ValueError("mindestens zwei Server")
    lam = rho * n / erwartete_dauer(modell, p, D)
    if modell == "pause":
        lam *= 1.0 - fp
    an = np.cumsum(Z.strom(seed, Z.ANKUNFT).exponential(1.0 / lam, N))
    X = Z.strom(seed, Z.GRUNDZEIT).exponential(1.0, N) if basis == "exp" else np.ones(N)
    h, s = verlangsamung(p, alpha)
    schwer = Z.strom(seed, Z.SCHWER).random(N) < h
    u = Z.strom(seed, Z.VERLANGSAMUNG).random((N, 2))
    if modell == "iid":
        R = Z.strom(seed, Z.EIGENE_DAUER).exponential(1.0, (N, 2))
        R1, R2 = R[:, 0], R[:, 1]
    elif modell == "pause":
        R1 = R2 = X
    else:
        l1, l2 = schwer | (u[:, 0] < s), schwer | (u[:, 1] < s)
        if modell == "plus":
            R1, R2 = X + D * l1, X + D * l2
        else:
            R1, R2 = np.where(l1, X * D, X), np.where(l2, X * D, X)
    g = Z.strom(seed, Z.ZUTEILUNG)
    a = g.integers(0, n, N)
    b = (a + g.integers(1, n, N)) % n
    return Eingaben(an.tolist(), R1.tolist(), R2.tolist(), a.tolist(), b.tolist(), X.tolist(), schwer.tolist(), float(s), float(D), int(n),
                    modell, int(seed), int(N))
