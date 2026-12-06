"""Viele Teilanfragen (Fan-out): eine Nutzeranfrage wartet auf m Teilanfragen; vorgerechnet in `avd_tab_faecher.json`.

Aufruf:  tools/py tools/avd_make_faecher.py [--check]

Voraussetzungen: 100 Server, p = 1 %, D = Frist = 10 s, Last 0,3 (durch die Teilanfragen), die m Teilanfragen einer Nutzeranfrage kommen gleichzeitig an
und haben je eigene Grunddauer; Gemessen: Anteil der Nutzeranfragen über der Frist (Maximum der m Antwortzeiten) und 99-%-Quantil. Regeln: gemeinsame
Schlange und Zweitkopie auf freie Server; fünf Zufalls-Seeds. Gegenprobe im Leerlauf: 1 − (1 − q)^m. Höchstens 2 Arbeitsprozesse.
"""

import argparse
import math
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import avd_make_common as M  # noqa: E402

import avd_evaluation as ev  # noqa: E402
import avd_formeln as FO  # noqa: E402
import avd_scenario as S  # noqa: E402
import avd_zufall as Z  # noqa: E402

N_NUTZER = {1: 300_000, 10: 40_000, 50: 8_000, 100: 4_000}
SEEDS = (731, 732, 733, 734, 735)
ALPHAS = (0.0, 0.25, 0.5, 0.75, 1.0)
P, D, RHO, SERVER = 0.01, 10.0, 0.3, 100
PARAMETER = {"nutzer": {str(k): v for k, v in N_NUTZER.items()}, "seeds": SEEDS, "alphas": ALPHAS, "p": P, "D": D, "rho": RHO, "server": SERVER}


def job(auftrag, skala=1.0):
    m, alpha, seed = auftrag
    nutzer = max(int(N_NUTZER[m] * skala), 200)
    N = nutzer * m
    e = S.eingaben(seed, N, n=SERVER, rho=RHO, p=P, D=D, alpha=alpha)
    lam = RHO * SERVER / (1 + P * D) / m          # Nutzeranfragen je Zeiteinheit: Teilrate durch m
    t = np.cumsum(Z.strom(seed, Z.STOSS).exponential(1 / lam, nutzer))
    e.an = np.repeat(t, m).tolist()
    aus = {}
    for regel in ("zentral", "leer"):
        lauf = ev.rechne_regel(e, regel)
        a = np.asarray(lauf.antwort)   # nach Einschwingen; ganze Nutzeranfragen: auf Vielfaches von m kürzen
        a_voll = np.concatenate([np.zeros(N - len(a)), a])
        nu = a_voll.reshape(nutzer, m).max(axis=1)[nutzer // 10:]
        aus[regel] = (float((nu > D).mean()), float(np.quantile(nu, 0.99)))
    return aus


def leerlauf(m, alpha):
    q_einzeln = FO.ueber_einzeln(D, P, D)
    q_doppelt = FO.ueber_sofort(D, P, alpha, D)
    return FO.fanout_leerlauf(q_einzeln, m), FO.fanout_leerlauf(q_doppelt, m)


def pruefzellen():
    aus = {}
    for alpha in (1.0, 0.0):
        for regel, (anteil, p99) in job((10, alpha, 5), skala=0.05).items():
            aus[f"{regel}|{alpha}|anteil"] = anteil
            aus[f"{regel}|{alpha}|p99"] = p99
    return aus


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        sys.exit(M.main_check("faecher", PARAMETER, pruefzellen))
    t0 = time.time()
    auf = [(m, al, s) for m in N_NUTZER for al in ALPHAS for s in SEEDS]
    with Pool(2) as pool:
        erg = dict(zip(auf, pool.map(job, auf, chunksize=1)))
    zeilen = {}
    for m in N_NUTZER:
        for al in ALPHAS:
            z = {}
            for regel in ("zentral", "leer"):
                an = np.array([erg[(m, al, s)][regel][0] for s in SEEDS])
                p99 = np.array([erg[(m, al, s)][regel][1] for s in SEEDS])
                z[regel] = {"anteil": float(an.mean()), "se": float(an.std(ddof=1) / math.sqrt(len(an))), "p99": float(p99.mean())}
            z["leerlauf_einzeln"], z["leerlauf_doppelt"] = leerlauf(m, al)
            zeilen[f"{m}|{al}"] = z
    M.schreibe("faecher", {"meta": {"erzeugt_mit": "tools/avd_make_faecher.py", "parameter": PARAMETER}, "zeilen": zeilen, "pruefzellen": pruefzellen()})
    print(f"avd_tab_faecher.json geschrieben, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
