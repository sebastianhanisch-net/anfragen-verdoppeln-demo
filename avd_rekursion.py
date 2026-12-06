"""Regeln, die sich Anfrage für Anfrage in Ankunftsreihenfolge rechnen lassen (Rekursion, keine Ereignisliste).

* `rek_eine`: ein Start, zufälliger Server oder „kürzere von zwei“ (je Server eine Schlange).
* `rek_zentral`: gemeinsame Schlange (M/G/n, Kiefer-Wolfowitz): die nächste Anfrage geht an den Server, der als erster frei wird.
* `rek_tied`: zwei Schlangen, die zweite Anfrage verfällt beim Start der ersten (tied requests): Start beim früher freien von zwei Servern.
* `rek_sofort`: sofort auf zwei zufällige Server, Antwort mit der ersten fertigen Kopie, die andere wird abgebrochen (Aufräumzeit z) oder läuft weiter.

Jede Funktion liefert (Antwortzeiten, belegte Serverzeit). Der Gegenweg über eine Ereignisliste steht in `avd_ereignis.py`; `tests/test_oracle_*.py`
vergleicht beide Anfrage für Anfrage.
"""

import heapq
from collections import deque


def rek_eine(e, wahl, P=None):
    """Eine Kopie. wahl: "zufall" oder "jsq2" (weniger Anfragen im System, bei Gleichstand der erste Server)."""
    n, an, R1, a, b = e.n, e.an, e.R1, e.a, e.b
    frei_ab = [0.0] * n                      # Zeitpunkt, zu dem der Server seine bisherigen Anfragen erledigt hat
    im_system = [deque() for _ in range(n)]  # Endzeiten der Anfragen je Server (nur für „kürzere von zwei“)
    antwort = [0.0] * len(an)
    arbeit = 0.0
    for i, t in enumerate(an):
        s = a[i]
        if wahl == "jsq2":
            for c in (s, b[i]):
                d = im_system[c]
                while d and d[0] <= t:
                    d.popleft()
            if len(im_system[b[i]]) < len(im_system[s]):
                s = b[i]
        start = frei_ab[s] if frei_ab[s] > t else t
        ende = start + R1[i] if P is None else P[s].ende(start, R1[i])
        frei_ab[s] = ende
        if wahl == "jsq2":
            im_system[s].append(ende)
        antwort[i] = ende - t
        arbeit += ende - start
    return antwort, arbeit


def rek_zentral(e):
    """Gemeinsame Schlange ohne Zweitkopie (ohne Serverpausen; mit Pausen siehe `ereignis_zentral(modus="keine")`)."""
    n, an, R1 = e.n, e.an, e.R1
    frei_ab = [0.0] * n
    antwort = [0.0] * len(an)
    arbeit = 0.0
    for i, t in enumerate(an):
        v = heapq.heappop(frei_ab)
        start = v if v > t else t
        heapq.heappush(frei_ab, start + R1[i])
        antwort[i] = start + R1[i] - t
        arbeit += R1[i]
    return antwort, arbeit


def rek_tied(e, P=None):
    """Beide Schlangen, die zweite Kopie wird beim Start der ersten gestrichen: Start beim früher freien von zwei Servern."""
    n, an, R1, R2, a, b = e.n, e.an, e.R1, e.R2, e.a, e.b
    frei_ab = [0.0] * n
    antwort = [0.0] * len(an)
    arbeit = 0.0
    for i, t in enumerate(an):
        x, y = a[i], b[i]
        sx = frei_ab[x] if frei_ab[x] > t else t
        sy = frei_ab[y] if frei_ab[y] > t else t
        if sy < sx:
            s, start, r = y, sy, R2[i]
        else:
            s, start, r = x, sx, R1[i]
        ende = start + r if P is None else P[s].ende(start, r)
        frei_ab[s] = ende
        antwort[i] = ende - t
        arbeit += ende - start
    return antwort, arbeit


def rek_sofort(e, P=None, z=0.0, abbruch=True):
    """Sofort auf zwei zufällige Server; Antwort mit der ersten fertigen Kopie. z: Aufräumzeit des Servers, dessen Kopie abgebrochen wird."""
    n, an, R1, R2, a, b = e.n, e.an, e.R1, e.R2, e.a, e.b
    frei_ab = [0.0] * n
    antwort = [0.0] * len(an)
    arbeit = 0.0
    for i, t in enumerate(an):
        x, y = a[i], b[i]
        sx = frei_ab[x] if frei_ab[x] > t else t
        sy = frei_ab[y] if frei_ab[y] > t else t
        ex = sx + R1[i] if P is None else P[x].ende(sx, R1[i])
        ey = sy + R2[i] if P is None else P[y].ende(sy, R2[i])
        fertig = ex if ex <= ey else ey
        antwort[i] = fertig - t
        if not abbruch:                       # beide Kopien laufen zu Ende
            frei_ab[x], frei_ab[y] = ex, ey
            arbeit += (ex - sx) + (ey - sy)
            continue
        if ex <= ey:                          # die Kopie auf x gewinnt
            frei_ab[x] = ex
            arbeit += ex - sx
            if sy < fertig:                   # die andere lief schon und wird abgebrochen
                frei_ab[y] = fertig + z
                arbeit += fertig - sy + z
        else:
            frei_ab[y] = ey
            arbeit += ey - sy
            if sx < fertig:
                frei_ab[x] = fertig + z
                arbeit += fertig - sx + z
    return antwort, arbeit
