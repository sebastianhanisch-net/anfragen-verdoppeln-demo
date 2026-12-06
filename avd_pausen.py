"""Serverpausen als Zustand des Servers (Variante „Serverpausen“): Ein Server hält in Pausen seine laufende Arbeit an, der Verteiler sieht es nicht.

Gerechnet wird über die aufsummierte Betriebszeit U(t) (Zeit bis t ohne Pausen) und ihre Umkehrung, nicht Pause für Pause: Eine Arbeit der Länge
`arbeit`, die zur Zeit t beginnt, endet, wenn die Betriebszeit um `arbeit` gewachsen ist. Das Orakel (tests/test_oracle_pausen.py) schreitet die
Pausen einzeln ab.
"""

from bisect import bisect_left, bisect_right

import avd_zufall as Z


class Betriebszeit:
    """Pausen eines Servers: Beginn und Länge je Pause; Betriebszeit U(t)."""

    def __init__(self, g, horizont, anteil, laenge, art):
        mittel_betrieb = laenge * (1.0 - anteil) / anteil      # mittlere Betriebsdauer zwischen zwei Pausen
        beginn, dauer = [], []
        t = 0.0
        while t <= horizont:
            t += float(g.exponential(mittel_betrieb))
            d = laenge if art == "fest" else float(g.exponential(laenge))
            beginn.append(t)
            dauer.append(d)
            t += d
        self.beginn, self.laenge = beginn, dauer
        summe, vor = 0.0, []
        for d in dauer:
            vor.append(summe)
            summe += d
        self.vor = vor                                                    # Pausenzeit vor Pause k
        self.a = [b - v for b, v in zip(beginn, vor)]                     # Betriebszeit bei Beginn der Pause k
        self.summe = vor + [summe]

    def betrieb_bis(self, t):
        k = bisect_right(self.beginn, t) - 1
        if k < 0:
            return t
        return t - self.vor[k] - min(t - self.beginn[k], self.laenge[k])

    def ende(self, t, arbeit):
        """Zeitpunkt, zu dem eine bei t begonnene Arbeit der Länge `arbeit` fertig ist."""
        ziel = self.betrieb_bis(t) + arbeit
        j = bisect_left(self.a, ziel)
        return ziel + self.summe[j]


def pausen(e, anteil, art):
    """Eine Betriebszeit je Server; art: "fest" (Länge D) oder "exp" (exponentiell mit Mittel D)."""
    horizont = e.an[-1] * 1.5 + 2000
    return [Betriebszeit(Z.strom(e.seed, Z.PAUSEN + i), horizont, anteil, e.D, art) for i in range(e.n)]
