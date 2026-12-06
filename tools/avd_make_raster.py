"""Raster „Lagen“: gewählte beste Regel mit und ohne Zweitkopie über 78 Lagen, vorgerechnet in `avd_tab_raster.json`.

Aufruf:  tools/py tools/avd_make_raster.py [--teil 1..4] [--check]     (mit `--teil` nur diese Varianten; ohne alles, dann wird zusammengesetzt)

Ablauf je Lage (Variante × Last × Ursache): Die Regel wird auf den Abstimm-Zufalls-Seeds GEWÄHLT (jede Zeitgröße, getrennt je Kennzahl), auf anderen
Zufalls-Seeds BEWERTET. Regeln ohne zweite Kopie: kürzere von zwei, tied, gemeinsame Schlange, Neustart nach τ. Regeln mit zweiter Kopie: sofort
(zufällig), nach Wartezeit τ (zufällig oder kürzere von zwei), Zweitkopie auf freie Server. Gewählt wird je Gruppe und Kennzahl die beste stabile
Regel (zweite Laufhälfte höchstens 1,3-mal so langsam wie die erste). Höchstens 2 Arbeitsprozesse.
Fortschritt: `it-planung/_bau_doppelt/raster_teil_<k>.jsonl` (Scratch, nicht im Repo); ein abgebrochener Lauf setzt dort fort.
"""

import argparse
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import avd_make_common as M  # noqa: E402

import avd_evaluation as ev  # noqa: E402
import avd_pausen as PA  # noqa: E402
import avd_scenario as S  # noqa: E402

ABSTIMM, BEWERT = (701, 702), (711, 712, 713, 714)
N_AB, N_BE = 60_000, 150_000
TAU_REL = (0.0, 0.1, 0.2, 0.3, 0.5, 0.8, 1.0, 1.3)      # Wartezeit als Vielfaches der Zusatzdauer D
NEUSTART_REL = (0.1, 0.2, 0.3, 0.5, 0.8, 1.0)
MASSE = ("spaet", "p99", "mittel")
FEST = ("jsq2", "tied", "zentral", "sofort", "leer")

VARIANTEN = {
    "Grundfall": {},
    "D = 3": dict(D=3.0),
    "D = 30": dict(D=30.0),
    "p = 0,5 %": dict(p=0.005),
    "p = 5 %": dict(p=0.05),
    "p = 10 %": dict(p=0.1),
    "Grunddauer fest": dict(basis="fest"),
    "zehnfach statt plus 10 s": dict(modell="mal"),
    "n = 5": dict(n=5),
    "n = 100": dict(n=100),
    "Pause fest": dict(modell="pause", fp=0.02, art="fest"),
    "Pause exponentiell": dict(modell="pause", fp=0.02, art="exp"),
    "Abbruchzeit 0,5 s": dict(z=0.5),
    "Abbruchzeit 2 s": dict(z=2.0),
}
TEILE = {
    1: ("Grundfall", "D = 3", "D = 30", "p = 0,5 %"),
    2: ("p = 5 %", "p = 10 %", "Grunddauer fest", "zehnfach statt plus 10 s"),
    3: ("n = 5", "n = 100", "Pause fest", "Pause exponentiell"),
    4: ("Abbruchzeit 0,5 s", "Abbruchzeit 2 s"),
}
KOSTEN = ("Abbruchzeit 0,5 s", "Abbruchzeit 2 s")
LASTEN = (0.3, 0.5, 0.7)
PARAMETER = {"abstimm": ABSTIMM, "bewert": BEWERT, "n_ab": N_AB, "n_be": N_BE, "tau_rel": TAU_REL, "neustart_rel": NEUSTART_REL,
             "varianten": VARIANTEN, "lasten": LASTEN, "grundfall": {"n": 20, "p": 0.02, "D": 10.0, "modell": "plus", "basis": "exp"}}


def optionen(v):
    return dict(dict(n=20, p=0.02, D=10.0, modell="plus", basis="exp", fp=0.0, art=None, z=0.0), **VARIANTEN[v])


def eingaben(v, rho, alpha, seed, N):
    o = optionen(v)
    e = S.eingaben(seed, N, n=o["n"], rho=rho, p=o["p"], D=o["D"], alpha=alpha, modell=o["modell"], basis=o["basis"], fp=o["fp"])
    P = PA.pausen(e, o["fp"], o["art"]) if o["modell"] == "pause" else None
    return e, P, o


def rechne(e, P, o, regel, tau):
    lauf = ev.rechne_regel(e, regel, tau=tau or 0.0, z=o["z"], P=P)
    k = ev.kennzahlen(lauf, o["D"])
    k["roh_arbeit"] = lauf.arbeit
    return k


def kandidaten(o):
    D = o["D"]
    liste = [(r, None) for r in ("jsq2", "tied", "zentral", "sofort", "leer")]
    liste += [("umzug", r * D) for r in NEUSTART_REL]
    liste += [("frist_zufall", r * D) for r in TAU_REL if r > 0]
    liste += [("frist_jsq2", r * D) for r in TAU_REL]
    return liste


def zelle(auftrag):
    v, rho, alpha = auftrag
    t0 = time.time()
    ab = {}
    for s in ABSTIMM:
        e, P, o = eingaben(v, rho, alpha, s, N_AB)
        for regel, tau in kandidaten(o):
            ab.setdefault((regel, tau), []).append(rechne(e, P, o, regel, tau))
    wert = {k: {m: float(np.mean([x[m] for x in ks])) for m in MASSE + ("drift",)} for k, ks in ab.items()}
    gruppen = {
        "ohne": [k for k in wert if k[0] in ("jsq2", "tied", "zentral")],
        "ohne_mit_neustart": [k for k in wert if k[0] in ("jsq2", "tied", "zentral", "umzug")],
        "doppelt": [k for k in wert if k[0] in ("sofort", "frist_zufall", "frist_jsq2", "leer")],
        "umzug": [k for k in wert if k[0] == "umzug"],
        "frist_zufall": [k for k in wert if k[0] in ("sofort", "frist_zufall")],
        "frist_jsq2": [k for k in wert if k[0] == "frist_jsq2"],
    }
    wahl = {}
    for g, keys in gruppen.items():
        stabil = [k for k in keys if wert[k]["drift"] < 1.3] or keys
        for m in MASSE:
            wahl[(g, m)] = min(stabil, key=lambda k: (wert[k][m], wert[k]["mittel"]))
    noetig = set(wahl.values()) | {(r, None) for r in FEST}
    be = {k: [] for k in noetig}
    zentral_arbeit = []
    for s in BEWERT:
        e, P, o = eingaben(v, rho, alpha, s, N_BE)
        zentral_arbeit.append(rechne(e, P, o, "zentral", None)["roh_arbeit"])
        for regel, tau in noetig:
            be[(regel, tau)].append(rechne(e, P, o, regel, tau))
    werte = {}
    for k, ks in be.items():
        d = {}
        for m in MASSE:
            w = np.array([x[m] for x in ks])
            d[m] = float(w.mean())
            d[m + "_se"] = float(w.std(ddof=1) / np.sqrt(len(w)))
        d["drift"] = float(np.mean([x["drift"] for x in ks]))
        d["zusatzarbeit"] = float(np.mean([x["roh_arbeit"] / za - 1.0 for x, za in zip(ks, zentral_arbeit)]))
        d["zweit"] = float(np.mean([x["zweit"] for x in ks]))
        werte[f"{k[0]}|{k[1]}"] = d
    return {"variante": v, "rho": rho, "alpha": alpha, "sek": round(time.time() - t0, 1), "werte": werte,
            "wahl": {f"{g}|{m}": f"{k[0]}|{k[1]}" for (g, m), k in wahl.items()}}


def auftraege(teile):
    jobs = []
    for t in teile:
        for v in TEILE[t]:
            for rho in LASTEN:
                for alpha in ((1.0,) if v.startswith("Pause") else (1.0, 0.0)):
                    jobs.append((v, rho, alpha))
    return jobs


def pruefzellen():
    """Zwei kurze Zellen: Wert je Regel auf einem festen kurzen Lauf (Grundfall, Last 0,5)."""
    aus = {}
    for alpha in (1.0, 0.0):
        e, P, o = eingaben("Grundfall", 0.5, alpha, 5, 8_000)
        for regel, tau in (("zentral", None), ("leer", None), ("umzug", 3.0), ("frist_jsq2", 3.0), ("sofort", None)):
            aus[f"{regel}|{tau}|{alpha}"] = rechne(e, P, o, regel, tau)["spaet"]
    return aus


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--teil", type=int, choices=sorted(TEILE))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        sys.exit(M.main_check("raster", PARAMETER, pruefzellen))
    scratch = M.WURZEL.parent / "it-planung" / "_bau_doppelt"
    scratch.mkdir(exist_ok=True)
    teile = (a.teil,) if a.teil else tuple(TEILE)
    t0 = time.time()
    for t in teile:
        datei = scratch / f"raster_teil_{t}.jsonl"
        fertig = {}
        if datei.exists():
            for zeile in datei.read_text(encoding="utf-8").splitlines():
                r = json.loads(zeile)
                fertig[(r["variante"], r["rho"], r["alpha"])] = r
        offen = [j for j in auftraege((t,)) if j not in fertig]
        with Pool(2) as pool, open(datei, "a", encoding="utf-8") as f:
            for r in pool.imap(zelle, offen):
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                f.flush()
                print(r["variante"], r["rho"], r["alpha"], f"{r['sek']:.0f} s", flush=True)
        print(f"Teil {t} fertig, {time.time() - t0:.0f} s", flush=True)
    if a.teil:
        return
    zellen = []
    for t in TEILE:
        zellen += [json.loads(z) for z in (scratch / f"raster_teil_{t}.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(zellen) == len(auftraege(tuple(TEILE))), len(zellen)
    M.schreibe("raster", {"meta": {"erzeugt_mit": "tools/avd_make_raster.py", "parameter": json.loads(json.dumps(PARAMETER)), "zellen": len(zellen)},
                          "zellen": zellen, "pruefzellen": pruefzellen()})
    print(f"avd_tab_raster.json geschrieben: {len(zellen)} Lagen, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
