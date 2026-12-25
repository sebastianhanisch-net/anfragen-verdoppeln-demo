"""Erklärtexte der App (Markdown). Zahlen, die aus Messungen stammen, werden in `app.py` aus den vorgerechneten Tabellen eingesetzt, nicht hier von Hand."""

TITEL = "Zweimal fragen? Wann eine zweite Kopie der Anfrage hilft"

EINLEITUNG = """
Ein erfundener **Online-Dienst** mit 20 gleichen **Servern**: Jede Anfrage wird bearbeitet, meist schnell, manchmal sehr langsam. Lohnt es, eine
Anfrage **zweimal zu schicken**, damit die schnellere Kopie gewinnt? Die Antwort hängt davon ab, **wo die Langsamkeit sitzt** (am Server oder in der
Anfrage selbst), **was man misst** (Anteil über der Frist, Mittel, 99-%-Quantil), **womit man vergleicht** (zufällige Zuteilung, gemeinsame Warteschlange,
Abbrechen und neu Starten) und **was der Abbruch kostet**. Die Demo rechnet das für Ihre Einstellungen nach.

*Anwendungsbeispiel, keine Beratung; alle Daten erfunden.* Weiter unten: die drei **Kernfragen**, vier Reiter mit Experimenten und die Expander
**🔧 Wie wir das erreichen – vollständiger Methodenvergleich** und **📐 Mathematische Formulierung**.
"""

KERNFRAGEN_KOPF = "## ❓ Kernfragen"
FRAGE_1 = "**1. Wie viele Anfragen kommen nach der Frist an, mit und ohne Zweitkopie?**"
FRAGE_2 = "**2. Was kostet das an Rechenzeit?**"
FRAGE_3 = "**3. Ginge es auch, ohne zu verdoppeln: abbrechen und neu starten?**"

BEGRIFFE = """
**Start** heißt eine Bearbeitung einer Anfrage auf einem Server, **Zweitkopie** ein zweiter Start zur selben Anfrage. Ein Start dauert **X + D·I**:
X ist die Grunddauer der Anfrage (im Mittel 1 s), D die Zusatzdauer, I = 1 bei einem langsamen Start. Ein Anteil **p** aller Starts ist langsam.
**Ursache α** sagt, wo das herkommt: Bei α = 1 ist jeder Start unabhängig langsam (der Server hat gerade ein Problem), bei α = 0 ist die Anfrage selbst
langsam und **jeder** Start derselben Anfrage ist es. **Die Verteilung eines einzelnen Starts ist für jedes α dieselbe**; Regeln, die jede Anfrage
nur einmal starten, liefern deshalb für jedes α dasselbe. Die **Frist** ist nur eine Messschwelle: Nichts wird bei ihrem Überschreiten abgebrochen.
"""

REGEL_TABELLE = """
| Name in der App | Fachbegriff | Ablauf |
|---|---|---|
| zufällige Zuteilung | random routing | Je Server eine Schlange; eine Anfrage geht an einen zufälligen Server, ein Start. |
| kürzere von zwei | JSQ(2), join the shorter of two queues | Zwei zufällige Server; die Anfrage geht an den mit weniger Anfragen. |
| gemeinsame Warteschlange | central queue, M/G/n | Alle Anfragen warten in einer Schlange und gehen der Reihe nach an den nächsten freien Server. |
| in zwei Schlangen, beim Start gestrichen | tied requests | Die Anfrage steht in zwei Schlangen; beginnt eine Kopie, verfällt die andere. |
| sofort verdoppeln | redundancy | Zwei zufällige Server, beide beginnen; die erste fertige Kopie antwortet, die andere wird abgebrochen. |
| verdoppeln nach Wartezeit τ | hedged requests | Die Zweitkopie startet erst, wenn nach τ keine Antwort da ist (Ziel zufällig oder die kürzere von zwei anderen Schlangen). |
| Zweitkopie auf freie Server | work-conserving hedging (angelehnt) | Gemeinsame Schlange; ein freier Server ohne wartende Anfrage rechnet die älteste laufende Anfrage ein zweites Mal; eine neue Anfrage verdrängt die jüngste Zweitkopie. |
| Neustart nach Wartezeit τ | cancel and retry | Gemeinsame Schlange; geprüft wird nur einmal, τ nach Bearbeitungsbeginn: Ist die Anfrage dann noch nicht fertig und ein Server frei, wird sie abgebrochen und dort von vorn begonnen, sonst läuft sie weiter; nie zwei Kopien zugleich. |
"""

REGEL_HINWEISE = """
**Abbruchzeit z:** Ein Server, dessen laufende Kopie abgebrochen oder verdrängt wird, ist danach noch z Sekunden belegt; eine nur wartende Kopie zu
streichen kostet nichts. **Neu gezogen:** Jeder neue Start auf einem Server zieht die Verlangsamung durch den Server neu, auch ein Neustart und eine
nach Verdrängung neu begonnene Zweitkopie. **Rechenzeit:** belegte Serverzeit aller Server einschließlich abgebrochener Teilarbeit und Abbruchzeit,
geteilt durch dieselbe Größe der gemeinsamen Schlange ohne Zweitkopie. **Einschwingen:** Die ersten 10 % der Anfragen jedes Laufs zählen nicht.
"""

VERDIKT_REGEL = """
**Wann ein Unterschied gilt:** „gleich“ nur, wenn jede Antwortzeit übereinstimmt; „weniger“ oder „mehr“ nur, wenn die gepaarte Differenz (dieselben
Anfragen in beiden Läufen, 20 Blöcke) größer ist als zwei Standardfehler; sonst steht dort „kein Unterschied außerhalb der Streuung“. Ist die zweite
Laufhälfte mehr als 1,3-mal so langsam wie die erste, gilt der Lauf als nicht eingeschwungen und es gibt keinen Vergleich (nur bei den live gerechneten
Verdikten; die vorgerechneten Tabellen haben diese Sperre nicht).
"""

REITER_1 = """
Alle Zahlen dieses Reiters rechnet die App live für Ihre Einstellungen (30.000 Anfragen). Der Abschnitt „Viele Teilanfragen“ ist vorgerechnet.
"""

FANOUT_TEXT = """
**Viele Teilanfragen.** Wartet eine Nutzeranfrage auf m Teilanfragen, ist sie zu spät, sobald **eine** zu spät ist: Der Anteil über der Frist
wächst im Leerlauf wie 1 − (1 − q)^m mit q der Überschreitungswahrscheinlichkeit einer Teilanfrage. Vorgerechnet (100 Server, 1 % langsame Starts,
Zusatzdauer und Frist 10 s, Last 30 %, die m Teilanfragen kommen gleichzeitig, fünf Zufalls-Seeds); Punkte gerechnet, Kurven Leerlauf-Formel.
"""

REITER_2 = """
Hauptexperiment: Ursache verschieben. Die Kurve ist vorgerechnet (Last 50 %, 5 % langsame Starts, Zusatzdauer und Frist 10 s, fünf Zufalls-Seeds mit je
400.000 Anfragen); die Zahlen im Text darunter rechnet die App live für Ihre Einstellungen.
"""

REITER_3 = """
Wann soll die Zweitkopie starten, und ist ein Neustart die einfachere Antwort? Vorgerechnet (Last 50 %, Zusatzdauer und Frist 10 s, drei Zufalls-Seeds
mit je 200.000 Anfragen). „Verdoppeln nach τ“ nutzt hier die Zuteilung „kürzere von zwei“, der Neustart die gemeinsame Schlange; die Zuteilungen
unterscheiden sich also, der Vergleich bei gleicher Zuteilung steht im Raster unten.
"""

REITER_4 = """
Wo eine zweite Kopie nicht reicht. Die Zahlen des gewählten Falls rechnet die App live (30.000 Anfragen); darunter stehen die vorgerechneten Lagen
dieses Falls (150.000 Anfragen, vier Zufalls-Seeds, Regeln auf anderen Zufalls-Seeds gewählt als bewertet).
"""

FALL_ERKLAERUNG = {
    "Abbruch kostet Zeit": ("Ein abgebrochener oder verdrängter Server bleibt z Sekunden belegt (Seitenleiste: Abbruchzeit; steht sie auf 0, gilt hier 2 s). "
                            "Die Ursache liegt hier in Ihrer Einstellung α."),
    "Kein Abbruch": ("Beide Kopien rechnen zu Ende, die langsame belegt ihren Server bis zum Schluss. Verglichen wird „sofort verdoppeln, ohne Abbruch“ mit "
                     "einer zufälligen Kopie (α = 1, Last und Rest nach den Reglern)."),
    "Kleine Verlangsamung": ("Langsame Starts dauern nur 3 s länger, die Frist ist 3 s, 2 % der Starts sind langsam (feste Annahmen dieses Falls; "
                             "Last, α und Zufalls-Seed nach den Reglern)."),
    "Serverpausen": ("Server pausieren 2 % der Zeit, 10 s lang (fest oder exponentiell verteilt), die Frist ist die Pausenlänge; es gibt keine Verlangsamung "
                     "je Start, und der Verteiler sieht die Pause nicht (feste Annahmen dieses Falls)."),
}

SCHWELLE_TEXT = """
**Bis zu welcher Last hat sofort verdoppeln das kleinere Mittel?** Vorgerechnet (20 Server, 5 % langsame Starts, Zusatzdauer 10 s, drei Zufalls-Seeds mit je
200.000 Anfragen, Lastraster 0,02 bis 0,96): die größte Last, bis zu der „sofort verdoppeln“ ununterbrochen das kleinere Mittel hat als der Gegner.
"""

NACHRECHNEN = """
**Nachrechnen im Leerlauf.** Ohne Warten (Last gegen null) gibt es geschlossene Formeln. Sie sind nicht die Simulation, sondern ein zweiter Rechenweg
für dieselbe Größe; die Tabelle zeigt, wie weit die Simulation für Ihre Einstellungen davon entfernt ist (bei hoher Last liegt sie bewusst darüber).
Für **zwei Server** gilt die Pollaczek-Khinchine-Formel: Sofort verdoppeln mit sofortigem Abbruch ist dann **eine** M/G/1-Schlange, deren Dauer das
Minimum der beiden Kopien ist.
"""

MATHE_LESEHILFE = """
**Gegeben:** n gleiche Server, Ankunftsrate aus der Last ρ, Grunddauer X, Zusatzdauer D, Anteil p langsamer Starts, Ursache α, Frist F, Wartezeit τ,
Abbruchzeit z. **Gesucht:** der Anteil der Anfragen mit Antwortzeit über F, das Mittel, das 99-%-Quantil und die Rechenzeit je Regel.
Dieser Block ist **eine Skizze**: Er nennt die Größen und die geschlossenen Formeln für den Leerlauf. Den vollständigen Ablauf (Warteschlangen,
Verdrängen, Abbruchzeit, Pausen) rechnet die Simulation; er steht in der README und im Code.

| Symbol | Bedeutung |
|---|---|
| n | Zahl der Server (20) |
| ρ | Last: Ankunftsrate mal mittlere Dauer **eines** Starts, geteilt durch n |
| X | Grunddauer der Anfrage, exponentiell mit Mittel 1 s, bei jedem Start gleich |
| D, I | Zusatzdauer und Kennzeichen „dieser Start ist langsam“ (I = 1) |
| p | Wahrscheinlichkeit, dass ein Start langsam ist |
| α | Anteil der Langsamkeit am Server (0 in der Anfrage, 1 am Server) |
| h, s | Anteil der selbst langsamen Anfragen und Wahrscheinlichkeit eines langsamen Starts einer sonst schnellen Anfrage |
| F | Frist (Messschwelle) |
| τ | Wartezeit bis zur Zweitkopie oder zum Neustart |
| z | Abbruchzeit: so lange bleibt ein abgebrochener Server belegt |
| m | Teilanfragen je Nutzeranfrage |
"""

MATHE_BLOECKE = [
    ("Dauer eines Starts", r"T_{\text{Start}} = X + D \cdot I"),
    ("Ursache: selbst langsame Anfragen und langsame Starts", r"h = p\,(1-\alpha), \qquad s = \frac{p-h}{1-h}, \qquad P(I=1) = h + (1-h)\,s = p"),
    ("Beide Starts einer Anfrage langsam (gleiche Verteilung des einzelnen Starts, andere Chance auf zwei langsame)", r"q = h + (1-h)\,s^{2}"),
    ("Leerlauf, sofort verdoppeln, Frist F über D", r"P(T > F) = q\,e^{-(F-D)} + (1-q)\,e^{-F}"),
    ("Leerlauf, Zweitkopie nach τ (beide laufen weiter)", r"T = X + \min\!\big(D\,I_1,\; \tau + D\,I_2\big)"),
    ("Leerlauf, Neustart nach τ mit τ < F = D (wer bei τ nicht fertig ist, beginnt von vorn)",
     r"P(T>F) = q_{00}\,e^{-\max(\tau,\,F-\tau)} + q_{01}\,e^{-\tau} + q_{10}\,e^{-(F-\tau)} + q_{11}"),
    ("Viele Teilanfragen im Leerlauf", r"P(\text{Nutzeranfrage zu spät}) = 1 - (1-q_F)^{m}"),
    ("Zwei Server, sofort verdoppeln mit Abbruch (eine M/G/1-Schlange, Pollaczek-Khinchine)",
     r"E[W] = E[S] + \frac{\lambda\,E[S^{2}]}{2\,(1-\lambda\,E[S])}"),
]

MATHE_NACH = """
Dabei sind q₀₀ bis q₁₁ die Wahrscheinlichkeiten, dass erster Start und Neustart (nicht) langsam sind, q_F die Überschreitungswahrscheinlichkeit einer
Teilanfrage und S die Dauer der Schlange mit dem Minimum beider Kopien.

**Warum „Zweitkopie auf freie Server“ keine Anfrage später fertig macht als die gemeinsame Schlange (Abbruchzeit null).** Originale haben Vorrang: Eine neue
Anfrage verdrängt sofort eine Zweitkopie. Für die Originale ist das System deshalb eine Schlange mit n Servern in der Reihenfolge der Ankunft, in der die
Dauer jeder Anfrage durch „Ende der ersten fertigen Kopie minus Start des Originals“ ersetzt ist, also nie größer ist. In solchen Schlangen macht keine
kleinere Dauer einen späteren Start später (Kiefer-Wolfowitz-Rekursion). Voraussetzungen: gleiche Server, derselbe Originalstart mit derselben Dauer in beiden
Systemen, Abbruch und Verdrängen ohne Zeit. Mit Abbruchzeit oder mit Serverpausen gilt das nicht (Reiter „Wo es nicht reicht“); ungleiche Server sind nicht modelliert.

**Was die Skizze nicht enthält:** den Ablauf der Warteschlangen, die Reihenfolge beim Verdrängen und die Pausen; sie sind im Code als Rekursion und als
Ereignisliste umgesetzt; für zufällige Zuteilung, kürzere von zwei, gemeinsame Schlange und sofort verdoppeln prüfen sich beide Wege gegenseitig (Orakel-Tests).
"""

GRENZEN = """
**Was die Zahlen nicht sagen:** Es sind erfundene Daten und ein einfaches Modell: Grunddauer exponentiell oder fest, eine Zweipunkt-Verlangsamung, keine
schweren Tails, kein Netz, keine Datenlage (jeder Server kann jede Anfrage bearbeiten), höchstens zwei Kopien. Wie ein Betreiber α in einem echten System
bestimmt, ist nicht gemessen. Aussagen gelten für die genannten Einstellungen; bei anderen können sie kippen.
"""
