"""Konstanten: Regler-Grenzen, feste Annahmen, Regeln, Farben und Presets."""

# --- feste Annahmen des Modells ---------------------------------------------------------------------------------------------------------------
N_SERVER = 20                 # Server (fest; das Raster zeigt auch 5 und 100)
EINSCHWINGEN = 0.1            # die ersten 10 % der Anfragen zählen nicht
LIVE_LAENGE = 30_000          # Anfragen je Live-Lauf (Streuung des Anteils bei der gemeinsamen Schlange: Standardabweichung 0,13 Prozentpunkte)
DRIFT_GRENZE = 1.3            # zweite Laufhälfte mehr als 1,3-mal so langsam wie die erste: „nicht eingeschwungen“
BLOECKE = 20                  # Blöcke für den gepaarten Unterschied der Verdikte
D_KLEIN, F_KLEIN, P_KLEIN = 3.0, 3.0, 0.02   # Fall „Kleine Verlangsamung“: feste Annahmen
PAUSE_ANTEIL, PAUSE_LAENGE = 0.02, 10.0   # Fall „Serverpausen“: 2 % der Zeit, Länge 10 s (fest oder exponentiell), Frist = Pausenlänge

# --- Regler ---------------------------------------------------------------------------------------------------------------------------------
ALPHA_WERTE = (0.0, 0.25, 0.5, 0.75, 1.0)          # Ursache: 0 = in der Anfrage, 1 = am Server
RHO_MIN, RHO_MAX, RHO_SCHRITT, DEFAULT_RHO = 0.10, 0.80, 0.05, 0.50
P_WERTE = (0.005, 0.01, 0.02, 0.05, 0.10)          # Anteil langsamer Starts
D_MIN, D_MAX, DEFAULT_D = 3, 30, 10                # Zusatzdauer in Sekunden
F_MIN, F_MAX, DEFAULT_F = 2, 40, 10                # Frist (Messschwelle) in Sekunden
TAU_WERTE = (0.5, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0)   # Wartezeit τ in Sekunden (die vorgerechnete Tabelle hat genau diese Stufen)
DEFAULT_TAU = 3.0
Z_WERTE = (0.0, 0.5, 2.0)                          # Abbruchzeit in Sekunden
SEED_MAX, DEFAULT_SEED = 999999, 7
DEFAULT_ALPHA, DEFAULT_P = 1.0, 0.05

# --- Reiter -----------------------------------------------------------------------------------------------------------------------------------
REITER = ("Eine Lage", "Ursache und Zuteilung", "Warten, verdoppeln, neu starten", "Wo es nicht reicht")
FAELLE = ("Abbruch kostet Zeit", "Kein Abbruch", "Kleine Verlangsamung", "Serverpausen")
ZUTEILUNGEN = ("zufällig", "kürzere von zwei", "gemeinsame Schlange")
KENNZAHLEN = ("Anteil über der Frist", "Mittel", "99-%-Quantil")
FAN_M = (1, 10, 50, 100)

# --- Regeln: Schlüssel -> (Name in der App, Fachbegriff) -------------------------------------------------------------------------------------
REGELN = {
    "zufall": ("zufällige Zuteilung", "random routing"),
    "jsq2": ("kürzere von zwei", "JSQ(2)"),
    "zentral": ("gemeinsame Warteschlange", "central queue, M/G/n"),
    "tied": ("in zwei Schlangen, beim Start gestrichen", "tied requests"),
    "sofort": ("sofort verdoppeln", "redundancy"),
    "frist_zufall": ("verdoppeln nach Wartezeit τ", "hedged requests"),
    "frist_jsq2": ("verdoppeln nach τ, kürzere von zwei", "hedged requests"),
    "leer": ("Zweitkopie auf freie Server", "work-conserving hedging"),
    "umzug": ("Neustart nach Wartezeit τ", "cancel and retry"),
}

# --- Farben (Zweitkopie warm, Neustart kühl, Gegner grau) -------------------------------------------------------------------------------------
FARBEN = {
    "zufall": "#9e9e9e", "jsq2": "#7f7f7f", "zentral": "#2F6B65", "tied": "#a6a6a6", "sofort": "#e6a23c",
    "frist_zufall": "#d98c1f", "frist_jsq2": "#c8741a", "leer": "#b5372f", "umzug": "#4c78a8",
}
FARBE_FORMEL = "#6b4c9a"

# --- Presets --------------------------------------------------------------------------------------------------------------------------------
# Jedes Preset setzt alle Regler (Schlüssel wie in avd_presets.PRESET_KEYS); fehlende Schlüssel meinen den Standardwert.
STANDARD = {"alpha": DEFAULT_ALPHA, "rho": DEFAULT_RHO, "p": DEFAULT_P, "D": DEFAULT_D, "F": DEFAULT_F, "tau": DEFAULT_TAU, "z": 0.0,
            "seed": DEFAULT_SEED, "reiter": REITER[0], "fall": FAELLE[0], "zuteilung": ZUTEILUNGEN[1]}
PRESETS = {
    "Langsamer Server": {},
    "Langsame Anfrage (Gegenfall)": {"alpha": 0.0},
    "Halb und halb": {"alpha": 0.5, "reiter": REITER[1]},
    "Hohe Last": {"alpha": 0.5, "rho": 0.8},
    "Abbruch kostet Zeit": {"alpha": 0.0, "rho": 0.7, "z": 2.0, "reiter": REITER[3], "fall": FAELLE[0]},
    "Kleine Verlangsamung": {"D": 3, "F": 3, "p": 0.02, "reiter": REITER[3], "fall": FAELLE[2]},
    "Serverpausen": {"reiter": REITER[3], "fall": FAELLE[3]},
    "Je Server eine Schlange": {"alpha": 0.0, "reiter": REITER[1], "zuteilung": ZUTEILUNGEN[0]},
}
PRESET_HELP = {
    "Langsamer Server": "Voreinstellung: Die Langsamkeit sitzt am Server (jeder Start ist unabhängig langsam). Last 50 %, 5 % langsame Starts, 10 s Zusatzdauer.",
    "Langsame Anfrage (Gegenfall)": "Die Langsamkeit liegt in der Anfrage selbst: Jeder Start derselben Anfrage ist gleich langsam. „Zweitkopie auf freie Server“ (Abbruch ohne Zeit) ändert dann keine Antwortzeit gegenüber der gemeinsamen Warteschlange; für die anderen Regeln mit Zweitkopie gilt das nicht.",
    "Halb und halb": "Die Hälfte der Langsamkeit sitzt am Server, die Hälfte in der Anfrage. Reiter „Ursache und Zuteilung“.",
    "Hohe Last": "Last 80 % bei Ursache halb und halb: Die Leerlauf-Formel unterschätzt hier den Anteil über der Frist.",
    "Abbruch kostet Zeit": "Ein abgebrochener oder verdrängter Server ist noch 2 s belegt; Last 70 %, Ursache in der Anfrage. Reiter „Wo es nicht reicht“.",
    "Kleine Verlangsamung": "Langsame Starts dauern nur 3 s länger (Frist 3 s, 2 % langsame Starts). Reiter „Wo es nicht reicht“.",
    "Serverpausen": "Server pausieren 2 % der Zeit; keine Verlangsamung je Start. Reiter „Wo es nicht reicht“.",
    "Je Server eine Schlange": "Ursache in der Anfrage, aber zufällige Zuteilung: Hier hilft eine Zweitkopie scheinbar. Reiter „Ursache und Zuteilung“.",
}
