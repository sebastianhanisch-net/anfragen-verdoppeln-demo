"""Verlauf über die Wartezeit τ: verdoppeln nach τ (kürzere von zwei) gegen Neustart nach τ, vorgerechnet in `avd_tab_tau.json`.

Aufruf:  tools/py tools/avd_make_tau.py [--check]

Voraussetzungen: 20 Server, Last 0,5, D = Frist = 10 s, p = 2 % und 5 %, α in fünf Stufen, drei Zufalls-Seeds mit je 200.000 Anfragen. Je Wert:
Anteil über der Frist, 99-%-Quantil, 95-%-Quantil, Rechenzeit relativ zur Summe der Originaldauern, Anteil der Anfragen mit zweitem Start.
Höchstens 2 Arbeitsprozesse.
"""

import argparse
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import avd_make_common as M  # noqa: E402

import avd_evaluation as ev  # noqa: E402
import avd_scenario as S  # noqa: E402

TAUS = (0.5, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0)
SEEDS = (651, 652, 653)
N = 200_000
PS = (0.02, 0.05)
ALPHAS = (0.0, 0.25, 0.5, 0.75, 1.0)
D, RHO = 10.0, 0.5
PARAMETER = {"taus": TAUS, "seeds": SEEDS, "n": N, "ps": PS, "alphas": ALPHAS, "D": D, "rho": RHO, "server": 20}


def eintrag(e, regel, tau, einzel):
    lauf = ev.rechne_regel(e, regel, tau=tau)
    k = ev.kennzahlen(lauf, D)
    return {"spaet": k["spaet"], "p99": k["p99"], "p95": k["p95"], "arbeit": lauf.arbeit / einzel, "zweit": k["zweit"]}


def job(auftrag, taus=TAUS, n_anfragen=N):
    p, alpha, seed = auftrag
    e = S.eingaben(seed, n_anfragen, n=20, rho=RHO, p=p, D=D, alpha=alpha)
    einzel = float(np.sum(e.R1))
    aus = {"ohne_jsq2": eintrag(e, "jsq2", 0.0, einzel), "ohne_zentral": eintrag(e, "zentral", 0.0, einzel), "leer": eintrag(e, "leer", 0.0, einzel)}
    for tau in taus:
        aus[f"frist_jsq2|{tau}"] = eintrag(e, "frist_jsq2", tau, einzel)
        aus[f"umzug|{tau}"] = eintrag(e, "umzug", tau, einzel)
    return aus


def pruefzellen():
    aus = {}
    for alpha in (1.0, 0.0):
        for k, v in job((0.05, alpha, 5), taus=(3.0,), n_anfragen=8_000).items():
            aus[f"{k}|{alpha}"] = v["spaet"]
    return aus


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        sys.exit(M.main_check("tau", PARAMETER, pruefzellen))
    t0 = time.time()
    auf = [(p, al, s) for p in PS for al in ALPHAS for s in SEEDS]
    with Pool(2) as pool:
        erg = dict(zip(auf, pool.map(job, auf, chunksize=1)))
    tabelle = {}
    for p in PS:
        for al in ALPHAS:
            zeile = {}
            for schluessel in erg[(p, al, SEEDS[0])]:
                zeile[schluessel] = {m: float(np.mean([erg[(p, al, s)][schluessel][m] for s in SEEDS])) for m in ("spaet", "p99", "p95", "arbeit", "zweit")}
            tabelle[f"{p}|{al}"] = zeile
    M.schreibe("tau", {"meta": {"erzeugt_mit": "tools/avd_make_tau.py", "parameter": PARAMETER}, "tabelle": tabelle, "pruefzellen": pruefzellen()})
    print(f"avd_tab_tau.json geschrieben, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
