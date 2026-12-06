"""Kennzahlen, Regeln auf Eingaben anwenden und Verdikte (reine Funktionen: die App ruft st.<Art>(Text), `tests/test_verdicts.py` prüft jede Zahl).

Hauptkennzahl ist der Anteil der Anfragen mit Antwortzeit über der Frist F; daneben Mittel, 99-%-Quantil und Rechenzeit (belegte Serverzeit aller
Server einschließlich abgebrochener Teilarbeit und Aufräumzeit, geteilt durch dieselbe Größe der gemeinsamen Warteschlange ohne Zweitkopie).
Die ersten 10 % der Anfragen zählen nicht (Einschwingen).
"""

from dataclasses import dataclass

import numpy as np

import avd_constants as C
import avd_ereignis as E
import avd_formeln as FO
import avd_pausen as PA
import avd_rekursion as R
import avd_scenario as S


@dataclass(frozen=True)
class Settings:
    alpha: float = C.DEFAULT_ALPHA
    rho: float = C.DEFAULT_RHO
    p: float = C.DEFAULT_P
    D: float = float(C.DEFAULT_D)
    F: float = float(C.DEFAULT_F)
    tau: float = C.DEFAULT_TAU
    z: float = 0.0
    seed: int = C.DEFAULT_SEED
    n: int = C.N_SERVER
    N: int = C.LIVE_LAENGE


@dataclass
class Lauf:
    regel: str
    antwort: np.ndarray    # Antwortzeiten nach dem Einschwingen
    arbeit: float          # belegte Serverzeit aller Anfragen
    zweitstarts: int       # Zahl der Anfragen mit einem zweiten Start
    anfragen: int          # alle Anfragen des Laufs (auch die zum Einschwingen)


def nach_einschwingen(antwort, anteil=C.EINSCHWINGEN):
    return np.asarray(antwort[int(anteil * len(antwort)):], dtype=float)


def rechne_regel(e, regel, tau=0.0, z=0.0, P=None, abbruch=True) -> Lauf:
    """Wendet eine Regel auf die Eingaben an. Regeln: siehe `avd_constants.REGELN`."""
    N = len(e.an)
    zweit = 0
    if regel == "zufall":
        a, w = R.rek_eine(e, "zufall", P)
    elif regel == "jsq2":
        a, w = R.rek_eine(e, "jsq2", P)
    elif regel == "tied":
        a, w = R.rek_tied(e, P)
    elif regel == "zentral":
        a, w = R.rek_zentral(e) if P is None else E.ereignis_zentral(e, modus="keine", P=P)[:2]
    elif regel == "sofort":
        a, w = R.rek_sofort(e, P=P, z=z, abbruch=abbruch)
        zweit = N
    elif regel in ("frist_zufall", "frist_jsq2"):
        a, w, zweit = E.ereignis_schlangen(e, tau=tau, wahl="jsq2" if regel == "frist_jsq2" else "zufall", z=z, abbruch=abbruch, P=P)
    elif regel == "leer":
        a, w, zweit = E.ereignis_zentral(e, modus="leer", z=z, P=P)
    elif regel == "umzug":
        a, w, zweit = E.ereignis_zentral(e, modus="umzug", tau=tau, z=z, P=P)
    else:
        raise ValueError(f"unbekannte Regel {regel}")
    return Lauf(regel, nach_einschwingen(a), float(w), int(zweit), N)


def drift(antwort):
    """Mittel der zweiten Laufhälfte durch Mittel der ersten: deutlich über 1 heißt „nicht eingeschwungen“."""
    h = len(antwort) // 2
    return float(np.mean(antwort[h:]) / np.mean(antwort[:h]))


def kennzahlen(lauf: Lauf, F, referenz_arbeit=None):
    """Anteil über F, Mittel, 99-%-Quantil, 95-%-Quantil, Drift, Anteil Anfragen mit zweitem Start, Rechenzeit relativ zur Referenz."""
    v = lauf.antwort
    return {
        "spaet": float((v > F).mean()), "mittel": float(v.mean()), "p99": float(np.quantile(v, 0.99)), "p95": float(np.quantile(v, 0.95)),
        "drift": drift(v), "zweit": lauf.zweitstarts / lauf.anfragen,
        "arbeit": None if referenz_arbeit is None else lauf.arbeit / referenz_arbeit,
    }


def eingaben_von(s: Settings, modell="plus", fp=0.0):
    return S.eingaben(s.seed, s.N, n=s.n, rho=s.rho, p=s.p, D=s.D, alpha=s.alpha, modell=modell, fp=fp)


def lage(s: Settings, regeln, abbruch=True):
    """Rechnet die genannten Regeln auf denselben Eingaben und liefert {Regel: Kennzahlen} (Rechenzeit relativ zur gemeinsamen Schlange)."""
    e = eingaben_von(s)
    laeufe = {"zentral": rechne_regel(e, "zentral")}
    for r in regeln:
        if r not in laeufe:
            laeufe[r] = rechne_regel(e, r, tau=s.tau, z=s.z, abbruch=abbruch)
    ref = laeufe["zentral"].arbeit
    return laeufe, {r: kennzahlen(l, s.F, ref) for r, l in laeufe.items()}


def serverpausen_lage(s: Settings, art, regeln, anteil=C.PAUSE_ANTEIL, laenge=C.PAUSE_LAENGE):
    """Wie `lage`, aber mit Serverpausen (Anteil der Zeit, Länge fest oder exponentiell) statt Verlangsamung je Start; Frist = Pausenlänge."""
    e = S.eingaben(s.seed, s.N, n=s.n, rho=s.rho, p=0.0, D=laenge, alpha=1.0, modell="pause", fp=anteil)
    P = PA.pausen(e, anteil, art)
    laeufe = {"zentral": rechne_regel(e, "zentral", P=P)}
    for r in regeln:
        if r not in laeufe:
            laeufe[r] = rechne_regel(e, r, tau=s.tau, z=s.z, P=P)
    ref = laeufe["zentral"].arbeit
    return laeufe, {r: kennzahlen(l, laenge, ref) for r, l in laeufe.items()}


# --------------------------------------------------------------------------- gepaarter Unterschied
@dataclass(frozen=True)
class Vergleich:
    art: str        # "gleich", "weniger", "mehr" oder "kein Unterschied"
    d: float        # mittlere gepaarte Differenz (A minus B) der Kennzahl über die Blöcke
    se: float       # Standardfehler dieser Differenz


def _block_kennzahl(v, F, kennzahl):
    if kennzahl == "spaet":
        return float((v > F).mean())
    if kennzahl == "mittel":
        return float(v.mean())
    return float(np.quantile(v, 0.99))


def vergleiche(a, b, F, kennzahl="spaet", bloecke=C.BLOECKE):
    """Vergleich zweier Läufe auf denselben Anfragen: „gleich“ nur, wenn jede Antwortzeit übereinstimmt; „weniger“/„mehr“ nur, wenn die gepaarte
    Differenz über `bloecke` Blöcke größer als zwei Standardfehler ist; sonst „kein Unterschied“ (außerhalb der Streuung dieses Laufs)."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if a.shape == b.shape and np.allclose(a, b, rtol=0.0, atol=1e-9):
        return Vergleich("gleich", 0.0, 0.0)
    teile_a, teile_b = np.array_split(a, bloecke), np.array_split(b, bloecke)
    diffs = np.array([_block_kennzahl(x, F, kennzahl) - _block_kennzahl(y, F, kennzahl) for x, y in zip(teile_a, teile_b)])
    d, se = float(diffs.mean()), float(diffs.std(ddof=1) / np.sqrt(len(diffs)))
    if abs(d) > 2.0 * se:
        return Vergleich("weniger" if d < 0 else "mehr", d, se)
    return Vergleich("kein Unterschied", d, se)


# --------------------------------------------------------------------------- Zahlen und Verdikte (reine Funktionen: Zahlen hinein, (Art, Text) heraus)
def de(x, stellen=2):
    """Zahl mit deutschem Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",")


def pz(anteil, stellen=2):
    """Anteil (0 bis 1) als Prozentangabe."""
    return de(100.0 * anteil, stellen) + " %"


def pp(anteil):
    """Unterschied zweier Anteile in Prozentpunkten."""
    return de(100.0 * abs(anteil), 2) + " Prozentpunkte"


def nicht_eingeschwungen(*kz):
    return any(k["drift"] > C.DRIFT_GRENZE for k in kz)


DRIFT_TEXT = ("Nicht eingeschwungen: Die zweite Laufhälfte ist mehr als {g} mal so langsam wie die erste, der Lauf ist zu kurz für Mittelwerte. "
              "Kein Vergleich möglich.")


def _drift(*kz):
    return "warning", DRIFT_TEXT.format(g=de(C.DRIFT_GRENZE, 1))


def _frist(F):
    return f"{F:g} s"


def verdict_zweitkopie(F, ohne, mit, vgl):
    """Kernfrage 1: Anteil der Anfragen über der Frist ohne und mit Zweitkopie auf freie Server (gepaarter Vergleich über `C.BLOECKE` Blöcke)."""
    if nicht_eingeschwungen(ohne, mit):
        return _drift(ohne, mit)
    basis = f"Über der Frist von {_frist(F)}: ohne Zweitkopie {pz(ohne['spaet'])}, mit Zweitkopie auf freie Server {pz(mit['spaet'])}"
    if vgl.art == "gleich":
        return "info", (basis + ". Jede Antwortzeit ist genau so groß wie ohne Zweitkopie: Die Langsamkeit liegt in der Anfrage, und die zweite Kopie "
                        "trifft denselben Fehler.")
    if vgl.art == "weniger":
        return "success", (basis + f" (Unterschied {pp(vgl.d)}, mehr als zwei Standardfehler von {pp(vgl.se)}; gepaart über {C.BLOECKE} Blöcke). "
                           "Gilt für diese Last, diesen Zufalls-Seed und einen Abbruch ohne Zeitverlust.")
    if vgl.art == "mehr":
        return "warning", basis + f": Mit Zweitkopie sind {pp(vgl.d)} mehr Anfragen zu spät (mehr als zwei Standardfehler)."
    return "info", basis + ": In diesem Lauf kein Unterschied außerhalb der Streuung."


def verdict_rechenzeit(mit, neu):
    """Kernfrage 2: Rechenzeit (belegte Serverzeit) relativ zur gemeinsamen Schlange ohne Zweitkopie."""
    def rel(a):
        x = 100.0 * (a - 1.0)
        return f"{de(abs(x), 0)} % {'länger' if x >= 0 else 'kürzer'}"
    return "info", (f"Rechenzeit gegenüber der gemeinsamen Schlange ohne Zweitkopie: Zweitkopie auf freie Server {rel(mit['arbeit'])} "
                    f"({de(100 * mit['zweit'], 0)} % der Anfragen bekommen eine Zweitkopie); Neustart {rel(neu['arbeit'])} "
                    f"({de(100 * neu['zweit'], 0)} % der Anfragen werden neu gestartet). Gerechnet wird die belegte Serverzeit einschließlich der "
                    "abgebrochenen Arbeit und der Abbruchzeit.")


def verdict_neustart(F, tau, ohne, mit, neu, vgl_neu):
    """Kernfrage 3: Ginge es auch ohne zweite Kopie, durch Abbrechen und Neustart? `vgl_neu`: Neustart gegen gemeinsame Schlange (Anteil)."""
    if nicht_eingeschwungen(ohne, mit, neu):
        return _drift(ohne, mit, neu)
    basis = (f"Neustart nach τ = {tau:g} s: über der Frist von {_frist(F)} {pz(neu['spaet'])} (gemeinsame Schlange ohne Neustart {pz(ohne['spaet'])}, "
             f"Zweitkopie auf freie Server {pz(mit['spaet'])}")
    if vgl_neu.art == "weniger":
        gewinn = ohne["spaet"] - mit["spaet"]
        teil = (f" Der Neustart erreicht {de(100 * (ohne['spaet'] - neu['spaet']) / gewinn, 0)} % der Verbesserung durch die Zweitkopie, "
                if gewinn > 0 else " Der Neustart geschieht ")
        return "success", basis + f"); gepaarter Unterschied {pp(vgl_neu.d)}." + teil + f"ohne zweite Kopie und mit Rechenzeit {de(100 * neu['arbeit'], 0)} %."
    if vgl_neu.art == "mehr":
        return "warning", basis + f"): Der Neustart verschlechtert den Anteil um {pp(vgl_neu.d)}."
    return "info", basis + "): Der Neustart senkt den Anteil in diesem Lauf nicht außerhalb der Streuung."


def verdict_ursache(alpha, F, p, D, ohne, mit, vgl_p99):
    """Experiment Ursache verschieben: Anteil, Leerlauf-Formel, 99-%-Quantil."""
    if nicht_eingeschwungen(ohne, mit):
        return _drift(ohne, mit)
    formel = FO.ueber_sofort(F, p, alpha, D)
    beide = FO.beide_langsam(p, alpha)
    text = (f"α = {alpha:g}: Von {pz(ohne['spaet'])} bleiben {pz(mit['spaet'])} (Leerlauf-Formel h + (1 − h)·s² = {pz(beide)} zwei langsame Starts, "
            f"Anteil über der Frist im Leerlauf {pz(formel)}). 99-%-Quantil: {de(ohne['p99'])} → {de(mit['p99'])} s")
    if vgl_p99.art == "gleich":
        return "info", text + ": unverändert."
    spruch = (f". Es fällt erst steil, wenn weniger als 1 % der Anfragen zwei langsame Starts haben (hier {pz(beide)}; unter 1 % ab α = "
              f"{de(FO.alpha_unter_ein_prozent(p), 2)}).") if beide > 0.01 else "."
    return "success", text + spruch


def verdict_zuteilung(alpha, tau, name, ohne, mit, zentral, vgl):
    """Liegt es am Verdoppeln oder an der Zuteilung? ohne/mit: Kennzahlen der gewählten Zuteilung ohne und mit Zweitkopie."""
    if nicht_eingeschwungen(ohne, mit, zentral):
        return _drift(ohne, mit, zentral)
    text = f"Bei „{name}“ {'senkt' if vgl.art == 'weniger' else 'ändert'} die Zweitkopie "
    if vgl.art == "gleich":
        return "info", f"Bei „{name}“ ändert die Zweitkopie keine Antwortzeit ({pz(ohne['spaet'])})."
    if vgl.art == "weniger":
        text += (f"den Anteil über der Frist von {pz(ohne['spaet'])} auf {pz(mit['spaet'])}"
                 + (", obwohl die Ursache in der Anfrage liegt" if alpha <= 0.25 else "")
                 + f". Die gemeinsame Schlange erreicht ohne Zweitkopie {pz(zentral['spaet'])}.")
        return "success", text
    if vgl.art == "mehr":
        return "warning", f"Bei „{name}“ erhöht die Zweitkopie den Anteil von {pz(ohne['spaet'])} auf {pz(mit['spaet'])}."
    return "info", (f"Bei „{name}“ in diesem Lauf kein Unterschied außerhalb der Streuung ({pz(ohne['spaet'])} und {pz(mit['spaet'])}). "
                    f"Die gemeinsame Schlange erreicht ohne Zweitkopie {pz(zentral['spaet'])}.")


def verdict_tau(tau, F, p, alpha, zeile, zeitpunkt95):
    """Wann, und verdoppeln oder neu starten? Aus der vorgerechneten Zeile (`avd_tab_tau.json`)."""
    fz, um, z0 = zeile[f"frist_jsq2|{tau}"], zeile[f"umzug|{tau}"], zeile["ohne_zentral"]
    text = (f"τ = {tau:g} s, α = {alpha:g}, p = {de(100 * p, 0)} %: Zweitkopie nach τ (kürzere von zwei) {pz(fz['spaet'])} über der Frist, "
            f"{de(100 * fz['zweit'], 0)} % Zweitstarts, Rechenzeit {de(fz['arbeit'], 2)}-fach; Neustart nach τ (gemeinsame Schlange) {pz(um['spaet'])}, "
            f"Rechenzeit {de(um['arbeit'], 2)}-fach; gemeinsame Schlange ohne beides {pz(z0['spaet'])}.")
    if tau >= F:
        text += " Die Zweitkopie kommt erst nach der Frist und kann diese Antworten nicht mehr retten."
    if alpha == 0 and um["p99"] > z0["p99"]:
        text += f" Der Neustart verlängert das 99-%-Quantil von {de(z0['p99'])} auf {de(um['p99'])} s."
    if zeitpunkt95 is not None and tau > zeitpunkt95:
        text += f" τ liegt hinter dem 95-%-Quantil ({de(zeitpunkt95)} s) ohne Zweitkopie."
    text += " Die beiden Regeln haben verschiedene Zuteilungen (kürzere von zwei, gemeinsame Schlange)."
    return ("success" if min(fz["spaet"], um["spaet"]) < 0.9 * z0["spaet"] else "info"), text


def verdict_fall(fall, F, ohne, mit, vgl, z=0.0):
    """Wo es nicht reicht: `vgl` ist {Kennzahl: Vergleich} (gemeinsame Schlange gegen Zweitkopie auf freie Server)."""
    if nicht_eingeschwungen(ohne, mit):
        return _drift(ohne, mit)
    def aender(k, einheit):
        a, b = ohne[k], mit[k]
        return a, b, 100.0 * (b - a) / a if a else 0.0
    if fall == "Abbruch kostet Zeit":
        a, b, r = aender("mittel", "s")
        art = {"weniger": "besser", "mehr": "schlechter"}.get(vgl["mittel"].art, "kein Unterschied außerhalb der Streuung")
        return ("warning" if vgl["mittel"].art == "mehr" else "info"), (
            f"Abbruchzeit {z:g} s: Mittel der Antwortzeit ohne Zweitkopie {de(a)} s, mit Zweitkopie auf freie Server {de(b)} s ({de(abs(r), 0)} % {art}); "
            f"Anteil über der Frist {pz(ohne['spaet'])} und {pz(mit['spaet'])}. Dass keine Anfrage später fertig wird, gilt nur bei Abbruchzeit null, gleichen Servern und ohne Serverpausen.")
    if fall == "Kleine Verlangsamung":
        a, b, r = aender("p99", "s")
        return "info", (f"Langsame Starts dauern nur {C.D_KLEIN:g} s länger: Anteil über der Frist {pz(ohne['spaet'])} → {pz(mit['spaet'])}, "
                        f"99-%-Quantil {de(a)} → {de(b)} s ({de(abs(r), 0)} % {'kleiner' if r < 0 else 'größer'}).")
    if fall == "Serverpausen":
        a, b, r = aender("p99", "s")
        return "info", (f"Server pausieren: 99-%-Quantil {de(a)} → {de(b)} s ({de(abs(r), 0)} % {'kleiner' if r < 0 else 'größer'}), "
                        f"Anteil über der Frist {pz(ohne['spaet'], 3)} → {pz(mit['spaet'], 3)}: Je nach Kennzahl fällt das Urteil anders aus.")
    raise ValueError(fall)


def verdict_ohne_abbruch(zufall, doppelt):
    """Fall „Kein Abbruch“: beide Kopien rechnen zu Ende. `doppelt`: Kennzahlen von sofort verdoppeln ohne Abbruch (mit Drift)."""
    if doppelt["drift"] > C.DRIFT_GRENZE:
        return "warning", (f"Die Schlange wächst mit der Laufzeit: Die zweite Laufhälfte ist {de(doppelt['drift'], 1)} mal so langsam wie die erste "
                           f"(Mittel über den ganzen Lauf {de(doppelt['mittel'])} s, mit einer zufälligen Kopie {de(zufall['mittel'])} s). "
                           "Hier ist ein Mittelwert nicht definiert, der Lauf ist nicht eingeschwungen.")
    wort = "schlechter" if doppelt["mittel"] > zufall["mittel"] else "besser"
    return "info", (f"Mittel der Antwortzeit ohne Abbruch {de(doppelt['mittel'])} s, mit einer zufälligen Kopie {de(zufall['mittel'])} s: {wort}; "
                    "jede Kopie belegt einen Server bis zum Ende.")


def verdict_fanout(m, alpha, zeile):
    """Viele Teilanfragen: aus der vorgerechneten Zeile (`avd_tab_faecher.json`)."""
    z, le = zeile["zentral"], zeile["leer"]
    text = (f"Bei m = {m} Teilanfragen je Nutzeranfrage sind ohne Zweitkopie {pz(z['anteil'])} der Nutzeranfragen zu spät, mit Zweitkopie auf freie "
            f"Server {pz(le['anteil'])}")
    if alpha < 1.0 and m > 1 and abs(z["anteil"] - le["anteil"]) <= 2 * (z["se"] + le["se"]):
        return "info", text + f" (kein Unterschied außerhalb der Streuung). 99-%-Quantil {de(z['p99'])} und {de(le['p99'])} s."
    text += (f" (Leerlauf-Formel mit Zweitkopie {pz(zeile['leerlauf_doppelt'])}: Kommen alle Teilanfragen zugleich, sind nicht sofort Server frei). "
             f"99-%-Quantil {de(z['p99'])} → {de(le['p99'])} s.")
    return "success", text


def verdict_schwelle(alpha, schwellen, zwei_server):
    """Bis zu welcher Last ist sofort verdoppeln beim Mittel besser? Aus `avd_tab_schwelle.json`."""
    def last(k):
        return de(schwellen[k], 2)
    return "info", (f"α = {alpha:g}: Sofort verdoppeln (mit Abbruch) hat das kleinere Mittel bis zur Last {last('sofort|zufall')} gegen zufällige Zuteilung, "
                    f"{last('sofort|jsq2')} gegen „kürzere von zwei“, {last('sofort|tied')} gegen tied und {last('sofort|zentral')} gegen die gemeinsame "
                    f"Schlange (Rastergrenze 0,96); ohne Abbruch gegen zufällige Zuteilung nur bis {last('ohne_abbruch|zufall')}. "
                    f"Für zwei Server gegen zufällige Zuteilung (Pollaczek-Khinchine, Mittel, Poisson-Ankünfte) {de(zwei_server, 3)}.")
