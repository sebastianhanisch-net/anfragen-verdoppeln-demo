"""Haupttabelle über die Ursache α: acht Regeln, fünf Werte von α, vorgerechnet in `avd_tab_alpha.json`.

Aufruf:  tools/py tools/avd_make_alpha.py [--check]

Voraussetzungen: 20 Server, Last 0,5, p = 5 %, D = Frist = 10 s, gemeinsame Zufallszahlen für alle Regeln. Die Wartezeit τ von „Neustart nach τ“ und
„verdoppeln nach τ (kürzere von zwei)“ wird je α auf den Abstimm-Seeds gewählt (Anteil über der Frist), bewertet wird auf fünf anderen Seeds mit je
400.000 Anfragen. Dazu: Leerlauf-Formel, andere Fristen, sofort verdoppeln ohne Abbruch (Mittel je Laufhälfte), Siegquote der Zweitkopie.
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

import avd_ereignis as E  # noqa: E402
import avd_evaluation as ev  # noqa: E402
import avd_formeln as FO  # noqa: E402
import avd_rekursion as R  # noqa: E402
import avd_scenario as S  # noqa: E402

ALPHAS = (0.0, 0.25, 0.5, 0.75, 1.0)
ABSTIMM, BEWERT = (601, 602), (621, 622, 623, 624, 625)
N_AB, N_BE = 100_000, 400_000
GITTER = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0)
REGELN = ("zufall", "jsq2", "tied", "zentral", "umzug", "sofort", "frist_jsq2", "leer")
FRISTEN = (3.0, 5.0, 10.0, 13.0)
P, D, RHO = 0.05, 10.0, 0.5
PARAMETER = {"alphas": ALPHAS, "abstimm": ABSTIMM, "bewert": BEWERT, "n_ab": N_AB, "n_be": N_BE, "gitter": GITTER, "regeln": REGELN, "fristen": FRISTEN,
             "p": P, "D": D, "rho": RHO, "n": 20}


def job(auftrag):
    alpha, regel, tau, seed, N = auftrag
    e = S.eingaben(seed, N, n=20, rho=RHO, p=P, D=D, alpha=alpha)
    lauf = ev.rechne_regel(e, regel, tau=tau)
    k = ev.kennzahlen(lauf, D)
    for F in FRISTEN:
        k[f"spaet_{F:g}"] = float((lauf.antwort > F).mean())
    k["roh_arbeit"] = lauf.arbeit
    k["einzel"] = float(np.sum(e.R1))
    return k


def formel_zeile(alpha):
    return {f"{F:g}": FO.ueber_sofort(F, P, alpha, D) for F in FRISTEN}


def siegquote(alpha):
    """Leerlauf (200 Server, Last 0,002), Zweitkopie nach 3 s: Anteil der gestarteten Zweitkopien, die vor dem Original fertig werden."""
    e = S.eingaben(621, 400_000, n=200, rho=0.002, p=P, D=D, alpha=alpha)
    prot = []
    E.ereignis_schlangen(e, tau=3.0, protokoll=prot)
    siege = sum(1 for _t, art, _i, k, _s in prot if art == "fertig" and k == 1)
    gestartet = sum(1 for _t, art, _i, k, _s in prot if art == "start" and k == 1)
    return 100.0 * siege / gestartet


def ohne_abbruch(rho):
    e = S.eingaben(621, 200_000, n=20, rho=rho, p=P, D=D, alpha=1.0)
    a = np.asarray(R.rek_sofort(e, abbruch=False)[0])
    z = np.asarray(R.rek_eine(e, "zufall")[0])
    return {"doppelt_erste_haelfte": float(a[20_000:110_000].mean()), "doppelt_zweite_haelfte": float(a[110_000:].mean()),
            "zufall_mittel": float(z[20_000:].mean())}


def pruefzellen():
    aus = {}
    for alpha in (1.0, 0.0):
        for regel, tau in (("zentral", 0.0), ("leer", 0.0), ("umzug", 3.0), ("frist_jsq2", 3.0), ("sofort", 0.0)):
            aus[f"{regel}|{tau}|{alpha}"] = job((alpha, regel, tau, 5, 8_000))["spaet"]
    return aus


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        sys.exit(M.main_check("alpha", PARAMETER, pruefzellen))
    t0 = time.time()
    with Pool(2) as pool:
        auf = [(al, r, tau, s, N_AB) for al in ALPHAS for r in ("umzug", "frist_jsq2") for tau in (((0.0,) if r == "frist_jsq2" else ()) + GITTER)
               for s in ABSTIMM]
        erg = dict(zip(auf, pool.map(job, auf, chunksize=2)))
        beste = {}
        for al in ALPHAS:
            for r in ("umzug", "frist_jsq2"):
                taus = ((0.0,) if r == "frist_jsq2" else ()) + GITTER
                beste[(al, r)] = min(taus, key=lambda tau: float(np.mean([erg[(al, r, tau, s, N_AB)]["spaet"] for s in ABSTIMM])))
        print("gewählte Wartezeiten:", beste, flush=True)
        auf = [(al, r, beste.get((al, r), 0.0), s, N_BE) for al in ALPHAS for r in REGELN for s in BEWERT]
        erg = dict(zip(auf, pool.map(job, auf, chunksize=1)))
    regeln = {}
    for al in ALPHAS:
        for r in REGELN:
            tau = beste.get((al, r), 0.0)
            ks = [erg[(al, r, tau, s, N_BE)] for s in BEWERT]
            zs = [erg[(al, "zentral", 0.0, s, N_BE)] for s in BEWERT]
            d = {m: float(np.mean([k[m] for k in ks])) for m in ("spaet", "spaet_3", "spaet_5", "spaet_10", "spaet_13", "mittel", "p99", "zweit")}
            d["spaet_se"] = float(np.std([k["spaet"] for k in ks], ddof=1) / np.sqrt(len(ks)))
            d["arbeit"] = float(np.mean([k["roh_arbeit"] / z["roh_arbeit"] for k, z in zip(ks, zs)]))
            d["tau"] = tau if (al, r) in beste else None
            regeln[f"{al}|{r}"] = d
    daten = {
        "meta": {"erzeugt_mit": "tools/avd_make_alpha.py", "parameter": PARAMETER},
        "regeln": regeln,
        "formel": {str(al): formel_zeile(al) for al in ALPHAS},
        "ohne_abbruch": {str(rho): ohne_abbruch(rho) for rho in (0.2, 0.3, 0.4, 0.5)},
        "siegquote": {str(al): siegquote(al) for al in ALPHAS},
        "pruefzellen": pruefzellen(),
    }
    M.schreibe("alpha", daten)
    print(f"avd_tab_alpha.json geschrieben, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
