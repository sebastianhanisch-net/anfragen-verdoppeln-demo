"""Zweimal fragen? Wann eine zweite Kopie der Anfrage hilft - interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein erfundener Online-Dienst mit 20 gleichen Servern: Wann senkt eine Zweitkopie der Anfrage den Anteil der Antworten über der Frist, was kostet sie an
Rechenzeit, und geht es auch durch Abbrechen und Neustart? Simulation (Rekursion und Ereignisliste), Leerlauf-Formeln als zweiter Rechenweg,
vorgerechnete Tabellen für Raster, Wartezeit, Teilanfragen und Schwellenlast.

Lauffähig mit: streamlit run app.py
"""

import dataclasses

import streamlit as st

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import avd_constants as C
import avd_evaluation as ev
import avd_formeln as FO
import avd_frozen as FZ
import avd_pdf_export as PDF
import avd_texts as T
import avd_visualization as V
from avd_layout import dunkles_design, kopf_css
from avd_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title=f"{T.TITEL} – Sebastian Hanisch", layout="wide")

ALLE = ("zufall", "jsq2", "tied", "sofort", "frist_zufall", "frist_jsq2", "leer", "umzug")
KENNZAHL_SCHLUESSEL = {"Anteil über der Frist": "spaet", "Mittel": "mittel", "99-%-Quantil": "p99"}
ALPHA_NAMEN = {0.0: "0 (in der Anfrage)", 0.25: "0,25", 0.5: "0,5 (halb und halb)", 0.75: "0,75", 1.0: "1 (am Server)"}


@st.cache_data(show_spinner="Rechne alle Regeln …", max_entries=24)
def _lage(settings):
    laeufe, kz = ev.lage(settings, ALLE)
    return {r: l.antwort for r, l in laeufe.items()}, kz


@st.cache_data(show_spinner="Rechne den Fall …", max_entries=24)
def _fall(settings, fall, art):
    """Live-Zahlen eines Falls aus „Wo es nicht reicht“: (Antworten, Kennzahlen)."""
    if fall == "Abbruch kostet Zeit":
        s = dataclasses.replace(settings, z=settings.z or 2.0)
        laeufe, kz = ev.lage(s, ("leer",))
    elif fall == "Kleine Verlangsamung":
        s = dataclasses.replace(settings, D=C.D_KLEIN, F=C.F_KLEIN, p=C.P_KLEIN)
        laeufe, kz = ev.lage(s, ("leer",))
    elif fall == "Serverpausen":
        laeufe, kz = ev.serverpausen_lage(settings, art, ("leer",))
    else:   # Kein Abbruch: sofort verdoppeln ohne Abbruch gegen eine zufällige Kopie (α = 1)
        s = dataclasses.replace(settings, alpha=1.0)
        e = ev.eingaben_von(s)
        laeufe = {"zufall": ev.rechne_regel(e, "zufall"), "sofort": ev.rechne_regel(e, "sofort", abbruch=False)}
        ref = laeufe["zufall"].arbeit
        kz = {r: ev.kennzahlen(l, s.F, ref) for r, l in laeufe.items()}
    return {r: l.antwort for r, l in laeufe.items()}, kz


@st.cache_data(show_spinner=False)
def _zwei_server(settings):
    """Zwei Server: Simulation von zufällig (eine Kopie) und sofort verdoppeln gegen Pollaczek-Khinchine."""
    s = dataclasses.replace(settings, n=2)
    _laeufe, kz = ev.lage(s, ("zufall", "sofort"))
    return kz


@st.cache_data(show_spinner=False)
def _pdf(settings, texte):
    antw, kz = _lage(settings)
    zeilen = [(C.REGELN[r][0], ev.pz(kz[r]["spaet"]), ev.de(kz[r]["mittel"]) + " s", ev.de(kz[r]["p99"]) + " s", ev.de(100 * kz[r]["arbeit"], 0) + " %")
              for r in ("zentral", "leer", "umzug")]
    einst = [("Ursache α", f"{settings.alpha:g}"), ("Last ρ", ev.de(settings.rho)), ("langsame Starts p", ev.pz(settings.p, 1)),
             ("Zusatzdauer D", f"{settings.D:g} s"), ("Frist F", f"{settings.F:g} s"), ("Wartezeit τ", f"{settings.tau:g} s"),
             ("Abbruchzeit z", f"{settings.z:g} s"), ("Zufalls-Seed", str(settings.seed)), ("Server / Anfragen", f"{settings.n} / {settings.N}")]
    return PDF.bericht(T.TITEL, einst, zeilen, list(texte))


def _melde(art_text):
    getattr(st, art_text[0])(art_text[1])


def _tabelle(kz, regeln):
    return [{"Regel": C.REGELN[r][0], "Anteil über der Frist": ev.pz(kz[r]["spaet"]), "Mittel (s)": ev.de(kz[r]["mittel"]),
             "99-%-Quantil (s)": ev.de(kz[r]["p99"]), "Rechenzeit": ev.de(100 * kz[r]["arbeit"], 0) + " %",
             "Anfragen mit zweitem Start": ev.de(100 * kz[r]["zweit"], 1) + " %"} for r in regeln]


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in avd_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title(f"🔁 {T.TITEL}")
st.markdown(T.EINLEITUNG)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/zweimal-fragen-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Dienst im Internet hat viele Rechner, die alle dieselben Anfragen beantworten können. Manche Antworten dauern ungewöhnlich lange. Man kann eine Anfrage an zwei Rechner geben und die schnellere Antwort nehmen. Das hilft, wenn ein **Rechner** gerade hängt, denn der zweite ist vermutlich nicht betroffen. Es hilft nicht, wenn die **Anfrage selbst** aufwendig ist, denn dann braucht auch der zweite lange. Außerdem kostet die Kopie Rechenzeit. Die Demo vergleicht deshalb verschiedene Regeln, auch das Abbrechen und neu Anfangen, und zeigt, wie das Urteil von der Ursache, von der gemessenen Größe und vom Vergleichsgegner abhängt. Alle Daten sind erfunden.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/zweimal-fragen-erklaert.html)
        """
    )
# erklaerseite:einfach:end
st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Ursache**")
    alpha = st.select_slider("Ursache α der Langsamkeit", options=C.ALPHA_WERTE, key="alpha_select", format_func=lambda a: ALPHA_NAMEN[a],
                             help="0: Die Anfrage selbst ist langsam, jeder Start derselben Anfrage ist es. 1: Der Server ist langsam, jeder Start ist unabhängig langsam. "
                                  "Die Verteilung eines einzelnen Starts ist für jedes α gleich.")
    st.markdown("**Dienst**")
    rho = st.slider("Last ρ", *bounds("rho_slider"), step=C.RHO_SCHRITT, key="rho_slider", format="%.2f",
                    help="Ankunftsrate mal mittlere Dauer eines Starts, geteilt durch die Zahl der Server (20).")
    p = st.select_slider("Anteil langsamer Starts p", options=C.P_WERTE, key="p_select", format_func=lambda x: ev.de(100 * x, 1) + " %")
    D = st.slider("Zusatzdauer D eines langsamen Starts (s)", *bounds("d_slider"), key="d_slider", help="Die mittlere Grunddauer einer Anfrage ist 1 s.")
    F = st.slider("Frist F (s)", *bounds("f_slider"), key="f_slider", help="Messschwelle: Gezählt wird der Anteil der Anfragen mit längerer Antwortzeit. Nichts wird abgebrochen.")
    st.markdown("**Regeln**")
    tau = st.select_slider("Wartezeit τ (s)", options=C.TAU_WERTE, key="tau_select", format_func=lambda x: f"{x:g}".replace(".", ","),
                           help="Nach dieser Wartezeit startet die Zweitkopie (hedged requests) oder der Neustart.")
    z = st.select_slider("Abbruchzeit z (s)", options=C.Z_WERTE, key="z_select", format_func=lambda x: f"{x:g}".replace(".", ","),
                         help="So lange bleibt ein Server nach dem Abbruch oder Verdrängen einer Kopie belegt.")
    seed = st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neuen Zufalls-Seed würfeln", width="stretch", on_click=randomize_seed)

sync_query_params({k: st.session_state[k] for k in ("alpha_select", "rho_slider", "p_select", "d_slider", "f_slider", "tau_select", "z_select", "seed_input",
                                                      "reiter_wahl", "fall_wahl", "zuteilung_wahl")})

settings = ev.Settings(alpha=float(alpha), rho=float(rho), p=float(p), D=float(D), F=float(F), tau=float(tau), z=float(z), seed=int(seed))
antw, kz = _lage(settings)

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
st.caption(f"{settings.n} Server, {settings.N:,} Anfragen je Regel (die ersten 10 % zählen nicht), alle Regeln auf denselben Anfragen.".replace(",", "."))
m1, m2, m3, m4 = st.columns(4)
zentral, leer, umzug = kz["zentral"], kz["leer"], kz["umzug"]


def _delta(wert, referenz):
    d = wert - referenz
    return None if abs(d) < 1e-12 else f"{'+' if d > 0 else '-'}{ev.de(100 * abs(d))} Prozentpunkte"


m1.metric(f"Über {settings.F:g} s: gemeinsame Schlange", ev.pz(zentral["spaet"]), delta="Referenz", delta_color="off")
m2.metric("Zweitkopie auf freie Server", ev.pz(leer["spaet"]), delta=_delta(leer["spaet"], zentral["spaet"]), delta_color="inverse")
m3.metric(f"Neustart nach {settings.tau:g} s", ev.pz(umzug["spaet"]), delta=_delta(umzug["spaet"], zentral["spaet"]), delta_color="inverse")
m4.metric("Rechenzeit Zweitkopie", ev.de(100 * leer["arbeit"], 0) + " %", delta=f"{'+' if leer['arbeit'] >= 1 else '-'}{ev.de(100 * abs(leer['arbeit'] - 1), 0)} % gegen gemeinsame Schlange",
          delta_color="inverse")
st.plotly_chart(V.ueberlebenskurve({r: antw[r] for r in ("zentral", "leer", "umzug")}, settings.F), width="stretch", key="main_chart")
st.caption("Anteil der Anfragen mit Antwortzeit über t (logarithmische Achse); Kurven, die zusammenfallen, sind gleich Anfrage für Anfrage.")

# --- Kernfragen ----------------------------------------------------------------------------------------------------------------------------

st.markdown(T.KERNFRAGEN_KOPF)
vgl_leer = ev.vergleiche(antw["leer"], antw["zentral"], settings.F, "spaet")
vgl_umzug = ev.vergleiche(antw["umzug"], antw["zentral"], settings.F, "spaet")
v1 = ev.verdict_zweitkopie(settings.F, zentral, leer, vgl_leer)
v2 = ev.verdict_rechenzeit(leer, umzug)
v3 = ev.verdict_neustart(settings.F, settings.tau, zentral, leer, umzug, vgl_umzug)
st.markdown(T.FRAGE_1)
_melde(v1)
st.markdown(T.FRAGE_2)
_melde(v2)
st.markdown(T.FRAGE_3)
_melde(v3)
st.caption(T.VERDIKT_REGEL.strip())
st.download_button("📄 Bericht als PDF", data=_pdf(settings, (v1[1], v2[1], v3[1])), file_name="anfragen-verdoppeln.pdf", mime="application/pdf",
                   key="pdf_download")

st.markdown("---")

# --- Reiter --------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🔬 Experimente")
reiter = st.segmented_control("Reiter", C.REITER, key="reiter_wahl", label_visibility="collapsed") or C.REITER[0]

if reiter == C.REITER[0]:
    st.markdown(T.REITER_1)
    st.markdown("**Kennzahlen dieser Lage**")
    st.dataframe(_tabelle(kz, ("zentral", "leer", "umzug")), hide_index=True, width="stretch")
    st.subheader("Viele Teilanfragen")
    st.markdown(T.FANOUT_TEXT)
    par = FZ.lade("faecher")["meta"]["parameter"]
    zeilen = {m: FZ.faecher_zeile(m, settings.alpha) for m in C.FAN_M}
    m = st.select_slider("Teilanfragen je Nutzeranfrage m", options=C.FAN_M, value=C.FAN_M[-1], key="fan_m")
    q1 = FO.ueber_einzeln(par["D"], par["p"], par["D"])
    q2 = FO.ueber_sofort(par["D"], par["p"], settings.alpha, par["D"])
    st.plotly_chart(V.fanout_figur(C.FAN_M, zeilen, q1, q2, settings.alpha), width="stretch", key="fanout_chart")
    _melde(ev.verdict_fanout(m, settings.alpha, zeilen[m]))

elif reiter == C.REITER[1]:
    st.markdown(T.REITER_2)
    st.subheader("Ursache verschieben")
    kennzahl_name = st.segmented_control("Kennzahl", list(KENNZAHL_SCHLUESSEL), key="kennzahl_wahl", default=C.KENNZAHLEN[0]) or C.KENNZAHLEN[0]
    k = KENNZAHL_SCHLUESSEL[kennzahl_name]
    gewaehlt = st.multiselect("Regeln in der Kurve", list(C.REGELN), default=["zentral", "jsq2", "frist_jsq2", "umzug", "leer"], key="e2_regeln",
                              format_func=lambda r: C.REGELN[r][0])
    fak = 100.0 if k == "spaet" else 1.0
    werte = {r: [fak * FZ.alpha_wert(a, r, k) for a in C.ALPHA_WERTE] for r in gewaehlt if r in ("zufall", "jsq2", "tied", "zentral", "sofort", "frist_jsq2", "umzug", "leer")}
    fein = [i / 40 for i in range(41)]
    par_p, par_D = FZ.lade("alpha")["meta"]["parameter"]["p"], FZ.lade("alpha")["meta"]["parameter"]["D"]
    formel = (fein, [100 * FO.ueber_sofort(par_D, par_p, a, par_D) for a in fein]) if k == "spaet" else None
    quantil = (fein, [FO.quantil_leerlauf(0.01, FO.beide_langsam(par_p, a), par_D) for a in fein]) if k == "p99" else None
    st.plotly_chart(V.verlauf_ueber_alpha(werte, k, settings.alpha, formel, quantil), width="stretch", key="alpha_chart")
    st.caption("Vorgerechnet: Last 50 %, 5 % langsame Starts, Zusatzdauer und Frist 10 s. Regeln mit nur einem Start je Anfrage laufen waagerecht, "
               "weil die Verteilung eines einzelnen Starts für jedes α gleich ist; der Neustart fällt mit der gemeinsamen Schlange nur bei α = 0 zusammen.")
    vgl_p99 = ev.vergleiche(antw["leer"], antw["zentral"], settings.F, "p99")
    _melde(ev.verdict_ursache(settings.alpha, settings.F, settings.p, settings.D, zentral, leer, vgl_p99))

    st.subheader("Liegt es am Verdoppeln oder an der Zuteilung?")
    zut = st.segmented_control("Zuteilung", C.ZUTEILUNGEN, key="zuteilung_wahl") or C.ZUTEILUNGEN[1]
    paare = {"zufällig": ("zufall", "frist_zufall"), "kürzere von zwei": ("jsq2", "frist_jsq2"), "gemeinsame Schlange": ("zentral", "leer")}
    gruppen = list(C.ZUTEILUNGEN)
    serien = [("ohne Zweitkopie", "#9e9e9e", [100 * kz[paare[g][0]]["spaet"] for g in gruppen]),
              (f"mit Zweitkopie (nach τ = {settings.tau:g} s; gemeinsame Schlange: auf freie Server)", C.FARBEN["leer"], [100 * kz[paare[g][1]]["spaet"] for g in gruppen])]
    st.plotly_chart(V.gruppierte_balken(gruppen, serien, f"Anteil über {settings.F:g} s (%)"), width="stretch", key="zuteilung_chart")
    ohne_r, mit_r = paare[zut]
    vgl_z = ev.vergleiche(antw[mit_r], antw[ohne_r], settings.F, "spaet")
    _melde(ev.verdict_zuteilung(settings.alpha, settings.tau, zut, kz[ohne_r], kz[mit_r], zentral, vgl_z))

elif reiter == C.REITER[2]:
    st.markdown(T.REITER_3)
    p_tab = st.radio("Anteil langsamer Starts in der Tabelle", (0.02, 0.05), index=1, horizontal=True, key="tau_p", format_func=lambda x: ev.de(100 * x, 0) + " %")
    groesse_name = st.segmented_control("Größe", ("Anteil über der Frist", "99-%-Quantil", "Rechenzeit", "Anteil mit zweitem Start"), key="tau_groesse",
                                        default="Anteil über der Frist") or "Anteil über der Frist"
    groesse = {"Anteil über der Frist": "spaet", "99-%-Quantil": "p99", "Rechenzeit": "arbeit", "Anteil mit zweitem Start": "zweit"}[groesse_name]
    zeile = FZ.tau_zeile(p_tab, settings.alpha)
    titel = {"spaet": "Anteil über der Frist 10 s (%)", "p99": "99-%-Quantil (s)", "arbeit": "Rechenzeit (1 = ohne zweiten Start)",
             "zweit": "Anfragen mit zweitem Start (%)"}[groesse]
    st.plotly_chart(V.verlauf_ueber_tau(zeile, groesse, settings.tau, titel, zeile["ohne_jsq2"]["p95"]), width="stretch", key="tau_chart")
    st.caption(f"α = {settings.alpha:g} (Seitenleiste). Waagerecht: Regeln ohne Wartezeit. Punktlinie: 95-%-Quantil der Antwortzeit bei „kürzere von zwei“ ohne Zweitkopie.")
    _melde(ev.verdict_tau(settings.tau, 10.0, p_tab, settings.alpha, zeile, zeile["ohne_jsq2"]["p95"]))

else:
    st.markdown(T.REITER_4)
    fall = st.segmented_control("Fall", C.FAELLE, key="fall_wahl") or C.FAELLE[0]
    art = "fest"
    if fall == "Serverpausen":
        art = st.radio("Länge der Pausen", ("fest", "exp"), horizontal=True, key="pausen_art", format_func=lambda a: "fest 10 s" if a == "fest" else "exponentiell, Mittel 10 s")
    st.info(T.FALL_ERKLAERUNG[fall])
    aw, kzf = _fall(settings, fall, art)
    if fall == "Kein Abbruch":
        _melde(ev.verdict_ohne_abbruch(kzf["zufall"], kzf["sofort"]))
        st.dataframe(_tabelle(kzf, ("zufall", "sofort")), hide_index=True, width="stretch")
        ab = FZ.lade("alpha")["ohne_abbruch"]
        st.markdown("**Vorgerechnet (α = 1, 5 % langsame Starts, Zusatzdauer 10 s, 20 Server, 200.000 Anfragen):** Mittel der Antwortzeit je Last, sofort verdoppeln "
                    "ohne Abbruch in der ersten und zweiten Laufhälfte, und eine zufällige Kopie.")
        st.dataframe([{"Last": ev.de(float(r)), "ohne Abbruch, erste Hälfte (s)": ev.de(v["doppelt_erste_haelfte"]), "ohne Abbruch, zweite Hälfte (s)": ev.de(v["doppelt_zweite_haelfte"]),
                       "eine zufällige Kopie (s)": ev.de(v["zufall_mittel"])} for r, v in ab.items()], hide_index=True, width="stretch")
    else:
        sw = {"Abbruch kostet Zeit": ("leer",), "Kleine Verlangsamung": ("leer",), "Serverpausen": ("leer",)}[fall]
        f_fall = {"Kleine Verlangsamung": C.F_KLEIN, "Serverpausen": C.PAUSE_LAENGE}.get(fall, settings.F)
        vgl = {kn: ev.vergleiche(aw["leer"], aw["zentral"], f_fall, kn) for kn in ("spaet", "mittel", "p99")}
        _melde(ev.verdict_fall(fall, f_fall, kzf["zentral"], kzf["leer"], vgl, z=settings.z or 2.0))
        st.dataframe(_tabelle(kzf, ("zentral",) + sw), hide_index=True, width="stretch")
        variante, alpha_t = {"Abbruch kostet Zeit": ("Abbruchzeit 2 s" if (settings.z or 2.0) >= 2.0 else "Abbruchzeit 0,5 s", 0.0), "Kleine Verlangsamung": ("D = 3", 1.0),
                             "Serverpausen": ("Pause fest" if art == "fest" else "Pause exponentiell", 1.0)}[fall]
        st.markdown(f"**Vorgerechnet: Lagen „{variante}“** (Ursache α = {alpha_t:g}), gemeinsame Schlange gegen Zweitkopie auf freie Server.")
        zeilen = []
        for rho_t in (0.3, 0.5, 0.7):
            w = FZ.lage(variante, rho_t, alpha_t)["werte"]
            a, b = w["zentral|None"], w["leer|None"]
            zeilen.append({"Last": ev.de(rho_t, 1), "Anteil über der Frist": f"{ev.pz(a['spaet'], 3)} → {ev.pz(b['spaet'], 3)}", "Mittel (s)": f"{ev.de(a['mittel'])} → {ev.de(b['mittel'])}",
                           "99-%-Quantil (s)": f"{ev.de(a['p99'])} → {ev.de(b['p99'])}"})
        st.dataframe(zeilen, hide_index=True, width="stretch")

    st.subheader("Über das Raster gezählt")
    st.markdown("Die Regeln wurden je Lage auf Abstimm-Zufalls-Seeds gewählt und auf anderen bewertet; gezählt wird, in wie vielen Lagen der Gewinn mindestens 10 % beträgt "
                "(Gewinn = 1 − Wert mit Zweitkopie / Wert ohne). Lagen: 36 mit Ursache am Server (α = 1), 30 mit Ursache in der Anfrage (α = 0).")
    namen = {"A": "bestes Verdoppeln gegen beste Regel ohne Zweitkopie (ohne Neustart)", "B": "dasselbe, der Neustart zählt zu den Gegnern",
             "D": "Zweitkopie auf freie Server gegen gemeinsame Schlange", "E": "Neustart gegen gemeinsame Schlange", "F": "Zweitkopie auf freie Server gegen Neustart"}
    tab = []
    for v, name in namen.items():
        for m_, mname in (("spaet", "Anteil über der Frist"), ("p99", "99-%-Quantil"), ("mittel", "Mittel")):
            z1, z0 = FZ.raster_zaehlung(v, m_, 1.0), FZ.raster_zaehlung(v, m_, 0.0)
            tab.append({"Vergleich": name, "Kennzahl": mname, "α = 1: Lagen mit Gewinn ≥ 10 %": f"{z1['ab10']} von {z1['n']}", "α = 0": f"{z0['ab10']} von {z0['n']}"})
    st.dataframe(tab, hide_index=True, width="stretch")

    st.subheader("Bis zu welcher Last?")
    st.markdown(T.SCHWELLE_TEXT)
    sch = FZ.schwelle(settings.alpha)
    gew = st.multiselect("Regeln in der Kurve", ["sofort", "ohne_abbruch", "zufall", "jsq2", "tied", "zentral"], default=["sofort", "zufall", "jsq2", "zentral"], key="schwelle_regeln",
                         format_func=lambda r: {"sofort": "sofort verdoppeln", "ohne_abbruch": "sofort verdoppeln, ohne Abbruch", "zufall": "zufällige Zuteilung", "jsq2": "kürzere von zwei",
                                                "tied": "tied", "zentral": "gemeinsame Schlange"}[r])
    st.plotly_chart(V.schwelle_figur(sch["mittel"], gew or ["sofort"], settings.rho), width="stretch", key="schwelle_chart")
    _melde(ev.verdict_schwelle(settings.alpha, sch["schwellen"], sch["exakt_zwei_server"]))

# --- Methodenvergleich ---------------------------------------------------------------------------------------------------------------------

st.markdown("---")
with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    tab_regeln, tab_alle, tab_nach = st.tabs(["Regeln", "Alle Regeln im Vergleich", "🧮 Nachrechnen"])
    with tab_regeln:
        st.markdown(T.BEGRIFFE)
        st.markdown(T.REGEL_TABELLE)
        st.markdown(T.REGEL_HINWEISE)
    with tab_alle:
        st.caption("Alle Regeln auf denselben Anfragen dieser Lage; Rechenzeit gegenüber der gemeinsamen Schlange ohne Zweitkopie.")
        st.dataframe(_tabelle(kz, ("zufall", "jsq2", "zentral", "tied", "sofort", "frist_zufall", "frist_jsq2", "leer", "umzug")), hide_index=True, width="stretch")
    with tab_nach:
        st.markdown(T.NACHRECHNEN)
        nach = [{"Regel": "ein Start je Anfrage", "Leerlauf-Formel": ev.pz(FO.ueber_einzeln(settings.F, settings.p, settings.D)), "Simulation": ev.pz(kz["zentral"]["spaet"])},
                {"Regel": "sofort verdoppeln", "Leerlauf-Formel": ev.pz(FO.ueber_sofort(settings.F, settings.p, settings.alpha, settings.D)),
                 "Simulation": ev.pz(kz["leer"]["spaet"]) + " (Zweitkopie auf freie Server)"},
                {"Regel": f"Zweitkopie nach τ = {settings.tau:g} s", "Leerlauf-Formel": ev.pz(FO.ueber_zweitkopie_nach_tau(settings.tau, settings.p, settings.alpha, settings.F, settings.D)),
                 "Simulation": ev.pz(kz["frist_zufall"]["spaet"]) + " (zufälliges Ziel, unter Last)"}]
        if settings.F == settings.D and settings.tau < settings.F:
            nach.append({"Regel": f"Neustart nach τ = {settings.tau:g} s", "Leerlauf-Formel": ev.pz(FO.ueber_neustart_nach_tau(settings.tau, settings.p, settings.alpha, settings.F)),
                         "Simulation": ev.pz(kz["umzug"]["spaet"])})
        st.markdown("**Anteil über der Frist** (die Simulation läuft unter Ihrer Last, die Formel im Leerlauf; im Leerlauf stimmt sie auch für F < D mit der Simulation überein, unter Last weicht die Simulation ab, bei hoher Last liegt sie darüber):")
        st.dataframe(nach, hide_index=True, width="stretch")
        zs = _zwei_server(settings)
        einzeln, doppelt = FO.zwei_server_mittel(settings.rho, settings.p, settings.alpha, settings.D)
        pk = [{"Regel": "eine Kopie, zufälliger Server", "Pollaczek-Khinchine (s)": "instabil" if einzeln[0] is None else ev.de(einzeln[0]), "Simulation (s)": ev.de(zs["zufall"]["mittel"])},
              {"Regel": "sofort verdoppeln mit Abbruch", "Pollaczek-Khinchine (s)": "instabil" if doppelt[0] is None else ev.de(doppelt[0]), "Simulation (s)": ev.de(zs["sofort"]["mittel"])}]
        st.markdown("**Zwei Server, Mittel der Antwortzeit** (Pollaczek-Khinchine gegen Simulation mit n = 2):")
        st.dataframe(pk, hide_index=True, width="stretch")
        st.caption("Bei einem instabilen Lauf (Last der Schlange ab 1) ist das Mittel der Simulation vom Ende des Laufs abhängig und kein Vergleichswert.")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/zweimal-fragen-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind $n$ gleiche Server, die Last $\rho$, die Verteilung der Bearbeitungsdauer (Anteil $p$ langsamer Starts, Ursache $\alpha$), die Frist $F$, die Wartezeit $\tau$ und die Abbruchzeit $z$. Gesucht sind für jede Regel der Anteil der Antworten über der Frist, das Mittel, das 99-%-Quantil und die Rechenzeit.

| Symbol | Bedeutung |
|---|---|
| $n$ | Zahl der Server |
| $\rho$ | Last: Ankunftsrate mal mittlere Dauer eines Starts, geteilt durch $n$ |
| $X$ | Grunddauer der Anfrage, bei jedem Start gleich |
| $D$, $I$ | Zusatzdauer und Kennzeichen „dieser Start ist langsam“ |
| $p$ | Wahrscheinlichkeit, dass ein Start langsam ist |
| $\alpha$ | Anteil der Langsamkeit am Server (0 in der Anfrage, 1 am Server) |
| $h$, $s$ | Anteil selbst langsamer Anfragen und Wahrscheinlichkeit eines langsamen Starts einer sonst schnellen Anfrage |
| $F$ | Frist (Messschwelle) |
| $\tau$ | Wartezeit bis zur Zweitkopie oder zum Neustart |
| $z$ | Zeit, die ein abgebrochener Server noch belegt bleibt |
| $m$ | Teilanfragen je Nutzeranfrage |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/zweimal-fragen-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(T.MATHE_LESEHILFE)
    for titel_, formel_ in T.MATHE_BLOECKE:
        st.markdown(f"*{titel_}*")
        st.latex(formel_)
    st.markdown(T.MATHE_NACH)

st.markdown("---")
st.markdown(T.GRENZEN)
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zum Thema: [IT-Systeme und Rechenzentren](https://sebastianhanisch.net/it-systeme-rechenzentren-optimierung.html)."
)
