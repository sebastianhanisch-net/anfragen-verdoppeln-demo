"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import numpy as np
import plotly.graph_objects as go

import avd_constants as C
import avd_formeln as FO

KENNZAHL_ACHSE = {"spaet": "Anteil über der Frist (%)", "mittel": "Mittel der Antwortzeit (s)", "p99": "99-%-Quantil der Antwortzeit (s)"}


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360, legende=True):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)", showlegend=legende,
                      legend=dict(orientation="h", y=-0.25))
    return lock_axes(fig)


def ueberlebenskurve(antworten, F, tmax=None):
    """P(Antwortzeit > t) je Regel (logarithmische Achse), senkrechter Strich bei der Frist. antworten: {Regel: Antwortzeiten nach dem Einschwingen}."""
    fig = go.Figure()
    if tmax is None:
        tmax = float(max(np.quantile(a, 0.9995) for a in antworten.values())) * 1.05
    t = np.linspace(0.0, tmax, 160)
    untergrenze = 1.0
    for regel, a in antworten.items():
        s = np.sort(np.asarray(a))
        ueber = 1.0 - np.searchsorted(s, t, side="right") / len(s)
        ueber = np.where(ueber <= 0, np.nan, ueber)
        untergrenze = min(untergrenze, 1.0 / len(s))
        fig.add_trace(go.Scatter(x=np.round(t, 3), y=np.round(ueber, 6), mode="lines", name=C.REGELN[regel][0], line=dict(color=C.FARBEN[regel], width=2.5)))
    fig.add_vline(x=F, line=dict(color="rgba(120,120,120,0.9)", dash="dash"), annotation_text="Frist", annotation_position="top")
    fig.update_yaxes(type="log", range=[np.log10(max(untergrenze, 1e-5)), 0], title="Anteil der Anfragen mit Antwortzeit > t")
    fig.update_xaxes(title="t in Sekunden", range=[0, tmax])
    return _base(fig)


def balken(zeilen, y_titel, hline=None, hline_text=None, height=330, format_="{:.2f}"):
    """Balkendiagramm. zeilen: Liste (Beschriftung, Wert, Farbe)."""
    fig = go.Figure(go.Bar(x=[z[0] for z in zeilen], y=[z[1] for z in zeilen], marker_color=[z[2] for z in zeilen],
                           text=[format_.format(z[1]).replace(".", ",") for z in zeilen], textposition="outside", cliponaxis=False))
    if hline is not None:
        fig.add_hline(y=hline, line=dict(color="rgba(120,120,120,0.9)", dash="dash"), annotation_text=hline_text or "", annotation_position="top left")
    fig.update_yaxes(title=y_titel, rangemode="tozero")
    fig.update_layout(bargap=0.35)
    return _base(fig, height=height, legende=False)


def gruppierte_balken(gruppen, serien, y_titel, height=350):
    """Balken je Gruppe mit mehreren Serien. serien: Liste (Name, Farbe, Werte je Gruppe)."""
    fig = go.Figure()
    for name, farbe, werte in serien:
        fig.add_trace(go.Bar(name=name, x=list(gruppen), y=werte, marker_color=farbe, text=[f"{w:.2f}".replace(".", ",") for w in werte],
                             textposition="outside", cliponaxis=False))
    fig.update_yaxes(title=y_titel, rangemode="tozero")
    fig.update_layout(barmode="group", bargap=0.3)
    return _base(fig, height=height)


def verlauf_ueber_alpha(werte, kennzahl, alpha, formel=None, leerlauf_quantil=None):
    """Kennzahl über der Ursache α. werte: {Regel: [Wert je α in C.ALPHA_WERTE]} (Anteil in %). Marke bei dem gewählten α.
    formel: Leerlauf-Anteil in % je α (feines Raster) oder leerlauf_quantil: 99-%-Quantil im Leerlauf (feines Raster)."""
    fig = go.Figure()
    for regel, ys in werte.items():
        fig.add_trace(go.Scatter(x=list(C.ALPHA_WERTE), y=ys, mode="lines+markers", name=C.REGELN[regel][0], line=dict(color=C.FARBEN[regel], width=2.5)))
    fein = None
    if formel is not None:
        fein, ys = formel
        fig.add_trace(go.Scatter(x=fein, y=ys, mode="lines", name="Leerlauf-Formel (sofort verdoppeln)", line=dict(color=C.FARBE_FORMEL, dash="dot", width=2)))
    if leerlauf_quantil is not None:
        fein, ys = leerlauf_quantil
        fig.add_trace(go.Scatter(x=fein, y=ys, mode="lines", name="Leerlauf-Formel (sofort verdoppeln)", line=dict(color=C.FARBE_FORMEL, dash="dot", width=2)))
    fig.add_vline(x=alpha, line=dict(color="rgba(120,120,120,0.9)", dash="dash"), annotation_text="gewählt", annotation_position="top")
    fig.update_xaxes(title="Ursache α: 0 = in der Anfrage, 1 = am Server", range=[-0.02, 1.02])
    fig.update_yaxes(title=KENNZAHL_ACHSE[kennzahl], rangemode="tozero")
    return _base(fig, height=400)


def verlauf_ueber_tau(zeile, groesse, tau, titel, p95=None):
    """Verlauf über die Wartezeit τ: verdoppeln nach τ (kürzere von zwei) und Neustart nach τ; waagerecht die Regeln ohne zweiten Start."""
    taus = sorted(float(k.split("|")[1]) for k in zeile if k.startswith("umzug|"))
    fak = 100.0 if groesse in ("spaet", "zweit") else 1.0
    fig = go.Figure()
    for regel, farbe in (("frist_jsq2", C.FARBEN["frist_jsq2"]), ("umzug", C.FARBEN["umzug"])):
        fig.add_trace(go.Scatter(x=taus, y=[fak * zeile[f"{regel}|{t}"][groesse] for t in taus], mode="lines+markers", name=C.REGELN[regel][0],
                                 line=dict(color=farbe, width=2.5)))
    if groesse != "zweit":
        for schluessel, regel in (("ohne_zentral", "zentral"), ("ohne_jsq2", "jsq2"), ("leer", "leer")):
            fig.add_hline(y=fak * zeile[schluessel][groesse], line=dict(color=C.FARBEN[regel], dash="dot"), annotation_text=C.REGELN[regel][0],
                          annotation_position="top right")
    if tau is not None:
        fig.add_vline(x=tau, line=dict(color="rgba(120,120,120,0.9)", dash="dash"), annotation_text="gewählt", annotation_position="top")
    if p95 is not None:
        fig.add_vline(x=p95, line=dict(color=C.FARBE_FORMEL, dash="dot"), annotation_text="95-%-Quantil", annotation_position="bottom")
    fig.update_xaxes(title="Wartezeit τ in Sekunden")
    fig.update_yaxes(title=titel, rangemode="tozero")
    return _base(fig, height=380)


def fanout_figur(ms, sim, formel_einzeln, formel_doppelt, alpha):
    """Anteil der Nutzeranfragen über der Frist über der Zahl m der Teilanfragen: Leerlauf-Formeln als Kurven, vorgerechnete Läufe als Punkte."""
    fig = go.Figure()
    fein = np.arange(1, 101)
    fig.add_trace(go.Scatter(x=fein, y=100 * np.array([FO.fanout_leerlauf(formel_einzeln, int(m)) for m in fein]), mode="lines", name="Formel, eine Kopie",
                             line=dict(color=C.FARBEN["zentral"], dash="dot")))
    fig.add_trace(go.Scatter(x=fein, y=100 * np.array([FO.fanout_leerlauf(formel_doppelt, int(m)) for m in fein]), mode="lines",
                             name="Formel, sofort verdoppelt", line=dict(color=C.FARBEN["leer"], dash="dot")))
    if sim is not None:
        fig.add_trace(go.Scatter(x=list(ms), y=[100 * sim[m]["zentral"]["anteil"] for m in ms], mode="markers", name="gemeinsame Schlange (gerechnet)",
                                 marker=dict(color=C.FARBEN["zentral"], size=10)))
        fig.add_trace(go.Scatter(x=list(ms), y=[100 * sim[m]["leer"]["anteil"] for m in ms], mode="markers", name="Zweitkopie auf freie Server (gerechnet)",
                                 marker=dict(color=C.FARBEN["leer"], size=10, symbol="diamond")))
    fig.update_xaxes(title="Teilanfragen je Nutzeranfrage m", type="log")
    fig.update_yaxes(title="Nutzeranfragen über der Frist (%)", rangemode="tozero")
    return _base(fig, height=380)


def schwelle_figur(mittel, regeln, rho_marke=None):
    """Mittel der Antwortzeit über der Last für ausgewählte Regeln (aus der vorgerechneten Schwellentabelle)."""
    rhos = sorted(float(r) for r in mittel)
    fig = go.Figure()
    farben = {"sofort": C.FARBEN["sofort"], "ohne_abbruch": "#8c564b", "zufall": C.FARBEN["zufall"], "jsq2": C.FARBEN["jsq2"], "tied": C.FARBEN["tied"],
              "zentral": C.FARBEN["zentral"]}
    namen = {"sofort": "sofort verdoppeln", "ohne_abbruch": "sofort verdoppeln, ohne Abbruch", "zufall": "zufällige Zuteilung", "jsq2": "kürzere von zwei",
             "tied": "tied", "zentral": "gemeinsame Warteschlange"}
    for r in regeln:
        fig.add_trace(go.Scatter(x=rhos, y=[min(mittel[str(x)][r], 30.0) for x in rhos], mode="lines", name=namen[r], line=dict(color=farben[r], width=2.5)))
    if rho_marke is not None:
        fig.add_vline(x=rho_marke, line=dict(color="rgba(120,120,120,0.9)", dash="dash"), annotation_text="gewählt", annotation_position="top")
    fig.update_xaxes(title="Last", range=[0, 0.97])
    fig.update_yaxes(title="Mittel der Antwortzeit (s), bei 30 abgeschnitten", range=[0, 30])
    return _base(fig, height=380)
