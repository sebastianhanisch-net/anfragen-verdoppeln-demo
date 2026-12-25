"""Regeln mit Ereignisliste: Zweitkopie nach Wartezeit τ (eigene Schlangen), Zweitkopie auf freie Server und Neustart nach τ (gemeinsame Schlange).

* `ereignis_schlangen`: je Server eine FIFO-Schlange. Eine Zweitkopie geht sofort (τ = 0) oder erst, wenn nach τ keine Antwort da ist, an einen
  anderen Server (zufällig oder die kürzere von zwei anderen Schlangen); die zuerst fertige Kopie gewinnt, die andere wird gestrichen
  (wartend: kostenlos) oder abgebrochen (laufend: Aufräumzeit z).
* `ereignis_zentral`, Modus "keine": gemeinsame Schlange, nur Originale (Gegenprobe der Rekursion, auch mit Serverpausen).
* Modus "leer" („Zweitkopie auf freie Server“): ein freier Server, für den keine Anfrage wartet, rechnet die älteste laufende Anfrage ohne Zweitkopie
  ein zweites Mal; eine neue Anfrage verdrängt die jüngste Zweitkopie. Originale gehen immer vor.
* Modus "umzug" („Neustart nach τ“): geprüft wird nur einmal, τ nach Bearbeitungsbeginn. Ist die Anfrage dann noch nicht fertig und ein Server frei,
  wird sie abgebrochen und dort von vorn begonnen (neu gezogene Verlangsamung), sonst läuft sie weiter; nie zwei Kopien zugleich.

Jeder neue Start auf einem Server zieht die Server-Verlangsamung neu, auch eine nach Verdrängung neu begonnene Zweitkopie (`neu_ziehen`).
Rückgabe: (Antwortzeiten, belegte Serverzeit einschließlich abgebrochener Teilarbeit und Aufräumzeit, Zahl der Anfragen mit zweitem Start).
Das Ereignisprotokoll (`protokoll`) hält Start, Abbruch und Ende je Kopie fest und dient den Eigenschaftstests.
Herkunft: Bauweise nach dem Rechenskript der früheren Messung (als Beschreibung gelesen, neu geschrieben).
"""

import heapq
from collections import deque

import avd_zufall as Z

UNENDLICH = float("inf")


# --------------------------------------------------------------------------- eigene Schlangen
def ereignis_schlangen(e, tau=0.0, wahl="zufall", doppelt=True, z=0.0, abbruch=True, P=None, protokoll=None):
    """Je Server eine FIFO-Schlange; Zweitkopie nach Wartezeit tau (0 = sofort, UNENDLICH = nie). wahl: Ziel der Zweitkopie und Wahl des ersten Servers."""
    n, an, R1, R2, a, b = e.n, e.an, e.R1, e.R2, e.a, e.b
    N = len(an)
    if wahl == "jsq2" and doppelt:
        assert n >= 3, "Zweitkopie auf die kürzere von zwei anderen Schlangen braucht mindestens drei Server"
        g = Z.strom(e.seed, Z.ZIEL_JSQ2)
        ziel1 = g.integers(0, n - 1, N).tolist()
        ziel2 = g.integers(0, n - 2, N).tolist()
    schlange = [deque() for _ in range(n)]
    aktiv = [-1] * n                  # laufende Kopie je Server (-1: keine)
    seit = [0.0] * n
    gen = [0] * n                     # Erzeugung: veraltete Endereignisse abgebrochener Kopien werden übersprungen
    gesperrt = [False] * n            # Server räumt nach Abbruch auf
    anzahl = [0] * n                  # Kopien im System je Server (wartend oder laufend)
    server_von = [-1] * (2 * N)
    zustand = bytearray(2 * N)        # 0 nicht gesendet, 1 wartet, 2 läuft, 3 erledigt
    antwort = [0.0] * N
    fertig = bytearray(N)
    kalender = []
    arbeit = 0.0
    zweitstarts = 0
    laufnr = 0

    def starte(k, s, t):
        nonlocal laufnr
        zustand[k] = 2
        aktiv[s] = k
        seit[s] = t
        i = k >> 1
        r = R2[i] if k & 1 else R1[i]
        ende = t + r if P is None else P[s].ende(t, r)
        laufnr += 1
        heapq.heappush(kalender, (ende, laufnr, 0, s, gen[s]))
        if protokoll is not None:
            protokoll.append((t, "start", i, k & 1, s))

    def sende(k, s, t):
        server_von[k] = s
        anzahl[s] += 1
        if aktiv[s] < 0 and not gesperrt[s]:
            starte(k, s, t)
        else:
            zustand[k] = 1
            schlange[s].append(k)

    def naechster(s, t):
        d = schlange[s]
        while d:
            k = d.popleft()
            if zustand[k] == 1:
                starte(k, s, t)
                return

    def zweitziel(i, erster):
        if wahl == "zufall":
            return b[i] if b[i] != erster else a[i]
        x = ziel1[i] + (ziel1[i] >= erster)
        y = ziel2[i]
        lo, hi = (erster, x) if erster < x else (x, erster)
        if y >= lo:
            y += 1
        if y >= hi:
            y += 1
        return y if anzahl[y] < anzahl[x] else x

    i = 0
    while i < N or kalender:
        if i < N and (not kalender or an[i] <= kalender[0][0]):
            t = an[i]
            erster = a[i]
            if wahl == "jsq2" and anzahl[b[i]] < anzahl[erster]:
                erster = b[i]
            sende(2 * i, erster, t)
            if doppelt:
                if tau <= 0:
                    zweitstarts += 1
                    sende(2 * i + 1, zweitziel(i, erster), t)
                elif tau < UNENDLICH:
                    laufnr += 1
                    heapq.heappush(kalender, (t + tau, laufnr, 1, i, 0))
            i += 1
            continue
        t, _, art, obj, g_alt = heapq.heappop(kalender)
        if art == 1:                                  # Wartezeit abgelaufen: Zweitkopie, falls noch keine Antwort da ist
            if not fertig[obj]:
                zweitstarts += 1
                sende(2 * obj + 1, zweitziel(obj, server_von[2 * obj]), t)
            continue
        s = obj
        if g_alt != gen[s]:
            continue
        if art == 2:                                  # Aufräumen beendet
            gesperrt[s] = False
            arbeit += z
            naechster(s, t)
            continue
        k = aktiv[s]                                  # eine Kopie ist fertig
        aktiv[s] = -1
        anzahl[s] -= 1
        zustand[k] = 3
        arbeit += t - seit[s]
        j = k >> 1
        if not fertig[j]:
            fertig[j] = 1
            antwort[j] = t - an[j]
            if protokoll is not None:
                protokoll.append((t, "fertig", j, k & 1, s))
            if abbruch and doppelt:
                o = k ^ 1
                if zustand[o] == 1:                   # wartende Kopie streichen: kostenlos
                    zustand[o] = 3
                    anzahl[server_von[o]] -= 1
                elif zustand[o] == 2:                 # laufende Kopie abbrechen
                    s2 = server_von[o]
                    zustand[o] = 3
                    arbeit += t - seit[s2]
                    aktiv[s2] = -1
                    anzahl[s2] -= 1
                    gen[s2] += 1
                    if protokoll is not None:
                        protokoll.append((t, "abbruch", j, o & 1, s2))
                    if z > 0:
                        gesperrt[s2] = True
                        laufnr += 1
                        heapq.heappush(kalender, (t + z, laufnr, 2, s2, gen[s2]))
                    else:
                        naechster(s2, t)
        if aktiv[s] < 0 and not gesperrt[s]:
            naechster(s, t)
    return antwort, arbeit, zweitstarts


# --------------------------------------------------------------------------- gemeinsame Schlange
def ereignis_zentral(e, modus="leer", z=0.0, tau=0.0, P=None, neu_ziehen=True, protokoll=None):
    """Gemeinsame Schlange. modus: "keine" (nur Originale), "leer" (Zweitkopie auf freie Server) oder "umzug" (Neustart nach tau)."""
    n, an, R1, R2 = e.n, e.an, e.R1, e.R2
    X, schwer, s_aus, D, modell = e.X, e.schwer, e.s, e.D, e.modell
    N = len(an)
    zufall_wahl = Z.strom(e.seed, Z.FREIER_SERVER)
    puffer, pi = zufall_wahl.random(4096).tolist(), 0
    zufall_neu = Z.strom(e.seed, Z.NEUZIEHEN)
    frei = list(range(n))
    aktiv = [None] * n                   # (Anfrage, Art) Art 0 = Original, 1 = Zweitkopie
    seit = [0.0] * n
    gen = [0] * n
    ort = [[-1, -1] for _ in range(N)]   # Server von Original und Zweitkopie je Anfrage
    antwort = [-1.0] * N
    gestartet = bytearray(N)             # hat die Anfrage schon einen zweiten Start bekommen
    warte = deque()
    einzeln = deque()                    # laufende Anfragen ohne Zweitkopie (Kandidaten, älteste zuerst)
    doppelte = []                        # Stapel der Anfragen mit laufender Zweitkopie (jüngste zuletzt)
    kalender = []
    arbeit = 0.0
    zweitstarts = 0
    raeumen = 0                          # Server, die gerade aufräumen
    laufnr = 0

    def zufall():
        nonlocal pi, puffer
        if pi >= len(puffer):
            puffer, pi = zufall_wahl.random(4096).tolist(), 0
        pi += 1
        return puffer[pi - 1]

    def neue_dauer(i):
        if modell == "iid":
            return float(zufall_neu.exponential(1.0))
        if modell == "pause":
            return X[i]
        langsam = schwer[i] or float(zufall_neu.random()) < s_aus
        if modell == "plus":
            return X[i] + D * langsam
        return X[i] * D if langsam else X[i]

    def belege(i, art, s, dauer, t):
        nonlocal laufnr
        aktiv[s] = (i, art)
        seit[s] = t
        ort[i][art] = s
        ende = t + dauer if P is None else P[s].ende(t, dauer)
        laufnr += 1
        heapq.heappush(kalender, (ende, laufnr, 0, s, gen[s]))
        if protokoll is not None:
            protokoll.append((t, "start", i, art, s))

    def nimm_frei():
        k = int(zufall() * len(frei))
        s = frei[k]
        frei[k] = frei[-1]
        frei.pop()
        return s

    def stoppe(s, t):
        nonlocal arbeit
        i, art = aktiv[s]
        arbeit += t - seit[s]
        aktiv[s] = None
        ort[i][art] = -1
        gen[s] += 1
        if protokoll is not None:
            protokoll.append((t, "abbruch", i, art, s))

    def raeume(s, t):
        """Server nach Abbruch oder Verdrängung: sofort frei oder erst nach z."""
        nonlocal raeumen, laufnr, arbeit
        if z > 0:
            raeumen += 1
            arbeit += z
            laufnr += 1
            heapq.heappush(kalender, (t + z, laufnr, 2, s, gen[s]))
        else:
            gib_frei(s, t)

    def starte_original(i, s, t):
        nonlocal laufnr
        belege(i, 0, s, R1[i], t)
        if modus == "leer":
            einzeln.append(i)
        elif modus == "umzug" and tau < UNENDLICH:
            laufnr += 1
            heapq.heappush(kalender, (t + tau, laufnr, 1, i, 0))

    def gib_frei(s, t):
        if warte:
            starte_original(warte.popleft(), s, t)
        else:
            frei.append(s)

    def verdopple(t):
        nonlocal zweitstarts
        while frei and not warte:
            while einzeln:
                i = einzeln[0]
                if antwort[i] >= 0 or ort[i][0] < 0 or ort[i][1] >= 0:
                    einzeln.popleft()
                    continue
                break
            if not einzeln:
                return
            i = einzeln.popleft()
            if gestartet[i] and neu_ziehen:
                dauer = neue_dauer(i)
            else:
                dauer = R2[i]
                if not gestartet[i]:
                    zweitstarts += 1
            gestartet[i] = 1
            belege(i, 1, nimm_frei(), dauer, t)
            doppelte.append(i)

    ai = 0
    while ai < N or kalender:
        if ai < N and (not kalender or an[ai] <= kalender[0][0]):
            t = an[ai]
            i = ai
            ai += 1
            if frei:
                starte_original(i, nimm_frei(), t)
            else:
                warte.append(i)
                if modus == "leer" and len(warte) > raeumen:      # jüngste Zweitkopie verdrängen
                    while doppelte:
                        j = doppelte.pop()
                        if antwort[j] < 0 and ort[j][1] >= 0:
                            s = ort[j][1]
                            stoppe(s, t)
                            einzeln.appendleft(j)
                            raeume(s, t)
                            break
            if modus == "leer":
                verdopple(t)
            continue
        t, _, art, obj, g_alt = heapq.heappop(kalender)
        if art == 1:                                              # Wartezeit für den Neustart abgelaufen
            i = obj
            if antwort[i] < 0 and frei and not gestartet[i]:
                alt = ort[i][0]
                neu = nimm_frei()
                gestartet[i] = 1
                zweitstarts += 1
                stoppe(alt, t)
                belege(i, 0, neu, R2[i], t)
                raeume(alt, t)
            continue
        s = obj
        if g_alt != gen[s]:
            continue
        if art == 2:
            raeumen -= 1
            gib_frei(s, t)
        else:
            i, kopie = aktiv[s]
            arbeit += t - seit[s]
            aktiv[s] = None
            ort[i][kopie] = -1
            gen[s] += 1
            antwort[i] = t - an[i]
            if protokoll is not None:
                protokoll.append((t, "fertig", i, kopie, s))
            andere = ort[i][1 - kopie]
            if andere >= 0:
                stoppe(andere, t)
                raeume(andere, t)
            gib_frei(s, t)
        if modus == "leer":
            verdopple(t)
    return antwort, arbeit, zweitstarts
