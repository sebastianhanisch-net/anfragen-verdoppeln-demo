"""Schwellenlast beim Mittel: bis zu welcher Last ist sofort verdoppeln besser als der Gegner? Vorgerechnet in `avd_tab_schwelle.json`.

Aufruf:  tools/py tools/avd_make_schwelle.py [--check]

Voraussetzungen: 20 Server, p = 5 %, D = 10 s, Lastraster 0,02 bis 0,96 in Schritten von 0,02, drei Zufalls-Seeds mit je 200.000 Anfragen, gemeinsame
Zufallszahlen. Gegner: zufällige Zuteilung (mit Abbruch und ohne), kürzere von zwei, tied, gemeinsame Schlange. Eine Schwelle ist die größte Rasterlast,
bis zu der das Mittel von „sofort verdoppeln“ ununterbrochen kleiner ist als das des Gegners (und der Lauf eingeschwungen ist). Dazu die exakte Schwelle
für zwei Server (Pollaczek-Khinchine, Bisektion). Höchstens 2 Arbeitsprozesse.
"""

import argparse
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import avd_make_common as M  # noqa: E402

import avd_constants as C  # noqa: E402
import avd_formeln as FO  # noqa: E402
import avd_rekursion as R  # noqa: E402
import avd_scenario as S  # noqa: E402

RHOS = tuple(round(float(x), 2) for x in np.arange(0.02, 0.97, 0.02))
SEEDS = (741, 742, 743)
N = 200_000
ALPHAS = (0.0, 0.25, 0.5, 0.75, 1.0)
P, D = 0.05, 10.0
REGELN = ("sofort", "ohne_abbruch", "zufall", "jsq2", "tied", "zentral")
PAARE = (("ohne_abbruch", "zufall"), ("sofort", "zufall"), ("sofort", "jsq2"), ("sofort", "tied"), ("sofort", "zentral"))
PARAMETER = {"rhos": RHOS, "seeds": SEEDS, "n": N, "alphas": ALPHAS, "p": P, "D": D, "server": 20, "paare": PAARE}


def job(auftrag, n_anfragen=N):
    alpha, rho, seed = auftrag
    e = S.eingaben(seed, n_anfragen, n=20, rho=rho, p=P, D=D, alpha=alpha)
    aus = {}
    funktionen = {"sofort": lambda: R.rek_sofort(e), "ohne_abbruch": lambda: R.rek_sofort(e, abbruch=False), "zufall": lambda: R.rek_eine(e, "zufall"),
                  "jsq2": lambda: R.rek_eine(e, "jsq2"), "tied": lambda: R.rek_tied(e), "zentral": lambda: R.rek_zentral(e)}
    for name in REGELN:
        v = np.asarray(funktionen[name]()[0][n_anfragen // 10:])
        h = len(v) // 2
        aus[name] = (float(v.mean()), float(v[h:].mean() / v[:h].mean()))
    return aus


def exakt_zwei_server(alpha):
    """Größte Last, bis zu der sofort verdoppeln bei zwei Servern (mit Abbruch) im Mittel besser ist als eine Kopie zufällig (M/G/1 je Server)."""
    def diff(rho):
        einzeln, doppelt = FO.zwei_server_mittel(rho, P, alpha, D)
        if doppelt[0] is None:
            return float("inf")
        return doppelt[0] - einzeln[0]

    if diff(1e-6) > 0:
        return 0.0
    lo, hi = 1e-6, 0.999
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if diff(mid) < 0 else (lo, mid)
    return lo


def pruefzellen():
    aus = {}
    for alpha in (1.0, 0.0):
        for name, (mittel, dr) in job((alpha, 0.5, 5), n_anfragen=8_000).items():
            aus[f"{name}|{alpha}"] = mittel
    return aus


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        sys.exit(M.main_check("schwelle", PARAMETER, pruefzellen))
    t0 = time.time()
    auf = [(al, r, s) for al in ALPHAS for r in RHOS for s in SEEDS]
    with Pool(2) as pool:
        erg = dict(zip(auf, pool.map(job, auf, chunksize=3)))
    daten = {}
    for al in ALPHAS:
        mittel = {r: {n: float(np.mean([erg[(al, r, s)][n][0] for s in SEEDS])) for n in REGELN} for r in RHOS}
        drift = {r: {n: float(np.mean([erg[(al, r, s)][n][1] for s in SEEDS])) for n in REGELN} for r in RHOS}
        schwellen = {}
        for mit, gegen in PAARE:
            grenze = 0.0
            for r in RHOS:
                if mittel[r][mit] < mittel[r][gegen] and drift[r][mit] < C.DRIFT_GRENZE:
                    grenze = r
                else:
                    break
            schwellen[f"{mit}|{gegen}"] = grenze
        daten[str(al)] = {"schwellen": schwellen, "exakt_zwei_server": exakt_zwei_server(al), "mittel": {str(r): v for r, v in mittel.items()},
                          "drift": {str(r): v for r, v in drift.items()}}
    M.schreibe("schwelle", {"meta": {"erzeugt_mit": "tools/avd_make_schwelle.py", "parameter": PARAMETER}, "alpha": daten, "pruefzellen": pruefzellen()})
    print(f"avd_tab_schwelle.json geschrieben, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
