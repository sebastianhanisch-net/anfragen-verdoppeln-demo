"""Live-Länge und Einschwingen: 50 kurze Läufe (30.000 Anfragen) gegen lange Läufe, vorgerechnet in `avd_tab_einschwingen.json`.

Aufruf:  tools/py tools/avd_make_einschwingen.py [--check]

Je Lage (Last 0,5 und 0,8, Ursache α = 0,5 und 1, 5 % langsame Starts, Zusatzdauer und Frist 10 s): 50 Zufalls-Seeds mit der Live-Länge, dazu 3 Zufalls-Seeds
mit 400.000 Anfragen. Gemessen: Mittel und Standardabweichung der Kennzahlen über die kurzen Läufe, der Wert der langen Läufe, wie oft „Zweitkopie auf freie Server“
den Anteil der gemeinsamen Schlange unterbietet, und wie oft „sofort verdoppeln“ das Mittel und den Anteil über der Frist von „kürzere von zwei“ unterbietet. Ein Prozess.
"""

import argparse
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import avd_make_common as M  # noqa: E402

import avd_evaluation as ev  # noqa: E402

KURZ = tuple(range(5001, 5051))
LANG = (5901, 5902, 5903)
N_LANG = 400_000
LAGEN = ((0.5, 1.0), (0.5, 0.5), (0.8, 1.0), (0.8, 0.5), (0.5, 0.0), (0.8, 0.0))
REGELN = ("jsq2", "sofort", "leer", "umzug")
PARAMETER = {"kurz": [KURZ[0], KURZ[-1]], "lang": LANG, "n_lang": N_LANG, "lagen": LAGEN, "regeln": REGELN, "p": 0.05, "D": 10.0, "F": 10.0, "tau": 3.0}


def settings(rho, alpha, seed, N):
    return ev.Settings(alpha=alpha, rho=rho, p=0.05, D=10.0, F=10.0, tau=3.0, seed=seed, N=N)


def lauf(rho, alpha, seed, N):
    return ev.lage(settings(rho, alpha, seed, N), REGELN)[1]


def lage_zeile(rho, alpha, kurz=KURZ, lang=LANG, n_lang=N_LANG):
    k = [lauf(rho, alpha, s, ev.Settings().N) for s in kurz]
    l = [lauf(rho, alpha, s, n_lang) for s in lang]
    z = {}
    for r in ("zentral",) + REGELN:
        z[r] = {}
        for m in ("spaet", "mittel", "drift"):
            v = np.array([x[r][m] for x in k])
            z[r][m] = {"mittel": float(v.mean()), "sd": float(v.std(ddof=1)) if len(v) > 1 else 0.0, "lang": float(np.mean([x[r][m] for x in l]))}
    z["zaehlung"] = {
        "leer_unter_zentral": int(sum(x["leer"]["spaet"] < x["zentral"]["spaet"] - 1e-12 for x in k)),
        "leer_gleich_zentral": int(sum(abs(x["leer"]["spaet"] - x["zentral"]["spaet"]) <= 1e-12 for x in k)),
        "sofort_unter_jsq2_mittel": int(sum(x["sofort"]["mittel"] < x["jsq2"]["mittel"] for x in k)),
        "sofort_unter_jsq2_spaet": int(sum(x["sofort"]["spaet"] < x["jsq2"]["spaet"] for x in k)),
        "sofort_nicht_eingeschwungen": int(sum(x["sofort"]["drift"] > 1.3 for x in k)),
        "laeufe": len(k),
    }
    return z


def pruefzellen():
    z = lage_zeile(0.8, 1.0, kurz=KURZ[:1], lang=(5901,), n_lang=5_000)
    return {f"{r}|{m}": z[r][m]["lang"] for r in ("zentral", "leer") for m in ("spaet", "mittel")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        sys.exit(M.main_check("einschwingen", PARAMETER, pruefzellen))
    t0 = time.time()
    daten = {}
    for rho, alpha in LAGEN:
        daten[f"{rho}|{alpha}"] = lage_zeile(rho, alpha)
        print(rho, alpha, f"{time.time() - t0:.0f} s", flush=True)
    M.schreibe("einschwingen", {"meta": {"erzeugt_mit": "tools/avd_make_einschwingen.py", "parameter": PARAMETER}, "lagen": daten, "pruefzellen": pruefzellen()})
    print(f"avd_tab_einschwingen.json geschrieben, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
