# Zweimal fragen? Wann eine zweite Kopie der Anfrage hilft – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-anfragen-verdoppeln-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`). Ein erfundener Online-Dienst mit 20 gleichen Servern: Lohnt es, eine Anfrage zweimal zu schicken, damit die schnellere Kopie gewinnt? Die Demo rechnet das für einstellbare Lagen nach und vergleicht die zweite Kopie mit dem, was ohne sie möglich ist: einer guten Zuteilung der Anfragen und dem Abbrechen und Neustarten einer langsamen Anfrage. *Anwendungsbeispiel, keine Beratung; alle Daten erfunden.* Die Demo behauptet keine Erfahrung mit einem echten Rechenzentrum.

## Warum dieses Problem

„Zweimal fragen hilft gegen langsame Antworten“ ist als Satz unvollständig. Er braucht vier Angaben: **wo die Langsamkeit sitzt** (am Server oder in der Anfrage selbst), **was man misst** (Anteil über der Frist, Mittel, 99-%-Quantil), **womit man vergleicht** (zufällige Zuteilung, gemeinsame Warteschlange, Abbrechen und neu Starten) und **was der Abbruch kostet**. Das Taxi-Bild: Ein zweites Taxi hilft, wenn der erste Fahrer feststeckt, nicht, wenn die Strecke selbst lang ist.

Die drei Kernfragen der App: (1) Wie viele Anfragen kommen nach der Frist an, mit und ohne Zweitkopie? (2) Was kostet das an Rechenzeit? (3) Ginge es auch, ohne zu verdoppeln: abbrechen und neu starten?

## Modell

Alles ist erfunden; die Zeiteinheit ist 1 s = mittlere Grunddauer einer Anfrage.

* **Dienst:** n = 20 gleiche Server, jeder kann jede Anfrage bearbeiten; die Anfragen kommen als Poisson-Strom. **Last** ρ = Ankunftsrate mal mittlere Dauer **eines** Starts, geteilt durch n.
* **Start** heißt eine Bearbeitung einer Anfrage auf einem Server, **Zweitkopie** ein zweiter Start zur selben Anfrage. Ein Start dauert X + D·I: X ~ Exp(1) gehört zur Anfrage und ist bei jedem Start gleich, D ist die Zusatzdauer, I = 1 heißt „dieser Start ist langsam“.
* **Ursache α** (Anteil am Server): Die Anfrage selbst ist langsam mit h = p·(1 − α) (dann jeder ihrer Starts); sonst ist jeder Start unabhängig langsam mit s = (p − h)/(1 − h). **Die Verteilung eines einzelnen Starts ist für jedes α dieselbe**; Regeln, die jede Anfrage nur einmal starten, liefern deshalb für jedes α dasselbe.
* **Frist** F: Messschwelle, bei Überschreiten wird nichts abgebrochen. **Kennzahlen:** Anteil der Anfragen mit Antwortzeit über F, Mittel, 99-%-Quantil und **Rechenzeit** (belegte Serverzeit einschließlich abgebrochener Arbeit und Abbruchzeit, geteilt durch dieselbe Größe der gemeinsamen Schlange ohne Zweitkopie). Die ersten 10 % der Anfragen eines Laufs zählen nicht (Einschwingen).
* **Abbruchzeit** z: Ein Server, dessen laufende Kopie abgebrochen oder verdrängt wird, bleibt noch z Sekunden belegt; eine nur wartende Kopie zu streichen kostet nichts. Jeder neue Start zieht die Verlangsamung durch den Server neu.
* **Regeln** (App-Name, Fachbegriff): zufällige Zuteilung (random routing), kürzere von zwei (JSQ(2)), gemeinsame Warteschlange (central queue, M/G/n), in zwei Schlangen beim Start gestrichen (tied requests), sofort verdoppeln (redundancy), verdoppeln nach Wartezeit τ (hedged requests, Ziel zufällig oder die kürzere von zwei Schlangen), Zweitkopie auf freie Server (work-conserving hedging, angelehnt: ein freier Server ohne wartende Anfrage rechnet die älteste laufende Anfrage ein zweites Mal, eine neue Anfrage verdrängt die jüngste Zweitkopie) und Neustart nach Wartezeit τ (cancel and retry: geprüft wird nur einmal, τ nach Bearbeitungsbeginn; ist die Anfrage dann noch nicht fertig und ein Server frei, wird sie abgebrochen und dort von vorn begonnen, sonst läuft sie weiter; nie zwei Kopien zugleich).
* **Serverpausen** (Fall): Pausen als Zustand des Servers (2 % der Zeit, Länge 10 s fest oder exponentiell), keine Verlangsamung je Start; die Frist ist die Pausenlänge; der Verteiler sieht die Pause nicht.

Die Formeln (Leerlauf, Pollaczek-Khinchine für zwei Server, Begründung der Ordnungseigenschaft) stehen im Expander „📐 Mathematische Formulierung“ der App; der Block ist ausdrücklich eine Skizze, den Ablauf rechnet die Simulation.

## Methodik

* **Zwei Rechenwege für vier Regeln.** Eine Rekursion in Ankunftsreihenfolge (`avd_rekursion.py`, Kiefer-Wolfowitz für die gemeinsame Schlange) und eine Ereignisliste (`avd_ereignis.py`, eigene Datenstruktur, eigene Behandlung von Abbruch, Aufräumzeit und Serverpausen). Das gilt für zufällige Zuteilung, kürzere von zwei, gemeinsame Schlange und sofort verdoppeln (auch mit Abbruchzeit, ohne Abbruch und mit Serverpausen): Die App nutzt den schnelleren Weg, der Orakel-Test rechnet den anderen und verlangt Übereinstimmung Anfrage für Anfrage. Tied, verdoppeln nach Wartezeit τ, Zweitkopie auf freie Server und Neustart haben nur eine Umsetzung; sie sind durch Handbeispiele, Eigenschaftstests und die Leerlauf-Formeln abgesichert (die Formeln gelten bei geringer Last).
* **Gemeinsame Zufallszahlen.** Alle Regeln sehen dieselben Anfragen (Ankunft, Grunddauer, Verlangsamung, Zuteilung); ein Zufallsstrom je Zweck (`numpy.random.default_rng(SeedSequence([Zufalls-Seed, Zweck]))`). Der ganzzahlige SplitMix64 mit exakter Exponentialziehung wäre zu langsam: Messung mit `tools/avd_zeit_rng.py` auf einem ausgelasteten Rechner, 42 µs je Exponentialziehung gegen 0,0065 µs bei numpy. Folge: Zahlen aus Zufallsläufen sind in den Tests Bänder, keine bitgleichen Werte.
* **Live und vorgerechnet.** Live (30.000 Anfragen je Regel, unter etwa 2 s): die Lage der Seitenleiste mit allen Regeln. Vorgerechnet und eingefroren (`avd_tab_*.json`, erzeugt von `tools/avd_make_*.py`, jedes Werkzeug mit `--check`, das Prüfzellen neu rechnet): Haupttabelle über α, Raster mit 78 Lagen, Wartezeit τ, viele Teilanfragen, Schwellenlast, Live-Länge. Wo Regel oder Wartezeit gewählt werden, geschieht die Wahl auf anderen Zufalls-Seeds als die Bewertung.
* **Verdikte** sind reine Funktionen (`avd_evaluation.py`): „gleich“ nur, wenn jede Antwortzeit übereinstimmt (Toleranz 1e-9); „weniger“ oder „mehr“ nur, wenn die gepaarte Differenz über 20 Blöcke größer als zwei Standardfehler ist (die Blöcke sind aufeinanderfolgende Anfragen und damit autokorreliert, der Standardfehler fällt eher zu klein aus); sonst „kein Unterschied außerhalb der Streuung“. Bei den live gerechneten Verdikten gilt: Ist die zweite Laufhälfte mehr als 1,3-mal so langsam wie die erste, meldet die App „nicht eingeschwungen“ und vergleicht nicht; die vorgerechneten Tabellen haben diese Sperre nicht.

## Befunde (gemessen, keine Behauptungen)

Wenn nichts anderes steht: 20 Server, Last 0,5, 5 % langsame Starts, D = F = 10 s, Abbruch ohne Zeitverlust, gemeinsame Warteschlange als Bezug. Die Haupttabelle und die Tabelle zur Wartezeit nutzen **5 %** langsame Starts (zusätzlich 2 % bei der Wartezeit), das **Raster** nutzt im Grundfall **2 %** (Varianten 0,5 % und 5 % und 10 %); bei jeder Zahl steht, welches gilt. Haupttabelle: Regeln auf 2 Abstimm-Zufalls-Seeds (je 100.000 Anfragen) gewählt, auf 5 anderen mit je 400.000 Anfragen bewertet. Raster: Auswahl auf 2 Zufalls-Seeds mit je 60.000, Bewertung auf 4 anderen mit je 150.000 Anfragen. Alle Tests dazu: `tests/test_claims.py`, sofern keine andere Datei steht.

| Frage | Befund | Test |
|---|---|---|
| Hängt die Antwort an der Ursache? Anteil über der Frist 10 s | Gemeinsame Warteschlange bei jedem α rund 5,0 %. **Zweitkopie auf freie Server** bei α = 0 / 0,25 / 0,5 / 0,75 / 1: **4,99 / 3,76 / 2,55 / 1,37 / 0,24 %.** Bei α = 0 ist jede Antwortzeit gleich wie ohne Zweitkopie. | `test_zweitkopie_auf_freie_server_ueber_alpha`, `test_gemeinsame_schlange_ist_fuer_jedes_alpha_gleich_bei_fuenf_prozent` |
| Stimmt die Leerlauf-Formel? | h + (1 − h)·s² (Anteil zweier langsamer Starts) liefert für den Anteil über der Frist 5,00 / 3,77 / 2,57 / 1,40 / 0,25 %; die Simulation bei Last 0,5 liegt höchstens 0,03 Prozentpunkte daneben. Bei Last 0,8 und α = 0,5 liegt sie mit 3,01 % darüber (Formel 2,57 %). | `test_leerlauf_formel_trifft_zweitkopie_auf_freie_server_bei_halber_last`, Handbeispiel 1 |
| Was kostet es an Rechenzeit? | Zweitkopie auf freie Server: **+75 / +67 / +57 / +46 / +33 %** (α = 0 bis 1); 75 bis 96 % der Anfragen bekommen eine Zweitkopie. | `test_rechenzeit_der_zweitkopie_auf_freie_server` |
| Hängt das Urteil an der Kennzahl? | α = 0,5: Der Anteil halbiert sich (5,00 → 2,55 %), das 99-%-Quantil sinkt nur von 11,6 auf 10,9 s; bei α = 1 auf 4,9 s. Das Quantil ist stetig, fällt aber erst steil, wenn weniger als 1 % der Anfragen zwei langsame Starts haben. Mittel bei α = 1: 1,50 → 1,03 s. | `test_das_99_prozent_quantil_faellt_erst_bei_ursache_am_server_steil`, Handbeispiel 6 |
| Ist „zufällig“ ein fairer Gegner? | Nein. Anteil über der Frist bei α = 0: zufällige Zuteilung 15,5 %, kürzere von zwei 7,2 %, tied 5,2 %, gemeinsame Schlange 5,0 %; sofort verdoppeln (zufälliges Ziel) 7,0 % bei α = 0 und 0,33 % bei α = 1. | `test_andere_regeln_ueber_alpha` |
| Geht es ohne zweite Kopie? (Neustart nach τ, α = 1) | **Neustart 0,57 %** (je nach Zufalls-Seed 0,57 bis 0,59 %) gegen Zweitkopie 0,24 % und 4,99 % ohne beides; Rechenzeit 0,89-fach, die Zweitkopie 1,33-fach. Bei α = 0 hilft der Neustart nicht (5,0 %). Der Neustart ist durch die Modellannahme benachteiligt, dass die Grunddauer X bei jedem Start gleich bleibt (wer nach τ von vorn beginnt, zahlt τ + X); der Vergleich gilt für dieses Modell, α = 1 und τ = 3 s. | `test_neustart_gegen_zweitkopie_bei_ursache_am_server` |
| Nie später als die gemeinsame Schlange? | Ja, **bei Abbruchzeit null**: Mit Zweitkopie auf freie Server wird keine Anfrage später fertig (25 Zufallsinstanzen, Antwort für Antwort). Gegenproben: mit Abbruchzeit 0,5 s und mit Serverpausen gibt es Anfragen, die später fertig werden. | `tests/test_eigenschaften_regeln.py::test_antwort_nie_spaeter_als_in_der_gemeinsamen_schlange_bei_abbruchzeit_null`, `::test_gegenprobe_mit_abbruchzeit_wird_die_eigenschaft_verletzt`, `::test_gegenprobe_mit_serverpausen_wird_die_eigenschaft_verletzt` |
| Wie viele Lagen des Rasters? (Ursache am Server, 36 Lagen) | Bestes Verdoppeln gegen die beste Regel ohne Zweitkopie (ohne Neustart): beim **Anteil über der Frist mindestens 10 % weniger in 36 von 36** (mindestens 25 % in 35; kleinster Gewinn 18 %, Zusatzdauer 3 s), beim **99-%-Quantil in 28 von 36** (mindestens 25 % in 22; mit anderen Zufalls-Seeds 23), beim **Mittel in 24 von 36** (mindestens 25 % in 9). Drei Lagen liegen beim 99-%-Quantil näher als 2 Prozentpunkte an der Grenze von 10 %. | `test_rasterzaehlung`, `test_kleinster_gewinn_beim_anteil_und_lagen_nahe_der_schwelle` |
| … und bei Ursache in der Anfrage (30 Lagen)? | **0 von 30** bei allen drei Kennzahlen. Beim 99-%-Quantil und beim Mittel war die beste Regel ohne Zweitkopie in 66 von 66 Lagen die gemeinsame Schlange. | `test_rasterzaehlung`, `test_beste_regel_ohne_zweitkopie_beim_p99_und_mittel_ist_die_gemeinsame_schlange` |
| Der Neustart als Gegner (Anteil, Ursache am Server) | Mindestens 10 % weniger als die gemeinsame Schlange in **32 von 36** Lagen; nicht in den drei Lagen mit Zusatzdauer 3 s (6,9 → 6,9 bis 7,2 %) und bei exponentiellen Pausen mit Last 0,7. Er holt im Median **84 %** der Verbesserung durch das Verdoppeln (mindestens 80 % in 20, mindestens 50 % in 28 von 36 Lagen). Zählt der Neustart zu den Gegnern, hat das Verdoppeln in 32 statt 36 Lagen mindestens 10 % Gewinn. | `test_neustart_holt_im_median_vier_fuenftel_der_verbesserung`, `test_neustart_bringt_bei_kleiner_verlangsamung_nichts`, `test_rasterzaehlung` |
| Liegt es am Verdoppeln oder an der Zuteilung? (Ursache in der Anfrage) | Gegen „kürzere von zwei“ ohne Kopie senkt die Zweitkopie nach gewähltem τ den Anteil in **24 von 30** Lagen um mindestens 10 %; gegen tied in **0 von 30** (in 24 schlechter). Bei α = 0, Last 0,5: kürzere von zwei 7,2 → 5,5 %, gemeinsame Schlange 5,0 %. | `test_zuteilung_zaehlt_ohne_gemeinsame_schlange`, `test_andere_regeln_ueber_alpha` |
| Wann soll die Zweitkopie starten? (kürzere von zwei, α = 1, 5 % langsame Starts) | τ = 3 s: **0,30 %** über der Frist, 14 % Zweitstarts, Rechenzeit **0,87-fach** (weniger als ohne Zweitkopie, weil langsame Starts früh abgebrochen werden); τ = 8 s: 1,77 %; τ = 10 s: 6,84 % (ohne Kopie 7,17 %). Liegen mehr als 5 % über der Frist, liegt das 95-%-Quantil dahinter (hier 10,56 s), und eine Zweitkopie nach diesem Zeitpunkt kann den Anteil kaum senken. | `test_zweitkopie_nach_drei_sekunden_bei_ursache_am_server`, `test_zweitkopie_nach_der_frist_hilft_kaum` |
| Ist der Neustart monoton in τ? | Nein: α = 1, τ = 3 / 4 / 5 / 6 s: 0,58 / 0,57 / 0,92 / 0,57 % (Leerlauf-Formel 0,57 / 0,57 / 0,92 / 0,57 %); wer nach τ von vorn beginnt, verliert seinen Fortschritt. Bei α = 0 und τ = 3 s steigt das 99-%-Quantil von 11,6 auf 14,6 s bei 1,19-facher Rechenzeit. | `test_neustart_ist_nicht_monoton_in_tau_und_folgt_der_leerlauf_formel`, `test_neustart_bei_ursache_in_der_anfrage_verlaengert_das_quantil`, Handbeispiel 9 |
| Abbruchzeit | Zweitkopie auf freie Server, Mittel gegen die gemeinsame Schlange, Last 0,3 / 0,5 / 0,7, Raster mit 2 % langsamen Starts: Abbruchzeit 2 s bei α = 0 **8,4 / 21,4 / 27,5 % schlechter**; bei α = 1 10,5 % besser, 2,0 % und 12,6 % schlechter; Abbruchzeit 0,5 s bei α = 0: 1,4 / 7,7 / 11,0 % schlechter, bei α = 1: 15,8 / 10,7 / 5,0 % besser. | `test_abbruchzeit_aendert_das_mittel_in_prozent` |
| Kleine Verlangsamung (D = F = 3 s, 2 %, α = 1) | Anteil 6,94 / 6,95 / 7,04 → 5,08 / 5,19 / 5,75 % (Last 0,3 / 0,5 / 0,7); das 99-%-Quantil sinkt nur um 6 / 6 / 3 %; der Neustart bringt nichts. | `test_kleine_verlangsamung_zahlen` |
| Serverpausen (2 % der Zeit, 10 s) | 99-%-Quantil kleiner um 16 / 9 / 3 % (fest) und 10 / 5 / 1 % (exponentiell), Mittel um höchstens 5,4 %; der **Anteil über der Frist** fällt dagegen von 0,14 bis 0,36 % auf 0,01 bis 0,04 %: je nach Kennzahl ein anderes Urteil. | `test_serverpausen_p99_mittel_und_anteil` |
| Ohne Abbruch | Sofort verdoppeln, α = 1: bei Last 0,4 ist das Mittel größer als mit einer zufälligen Kopie (5,5 gegen 3,2 s), bei 0,5 wächst die Schlange (Mittel der ersten und zweiten Laufhälfte 91 und 147 s im vorgerechneten Lauf, mit anderen Zufalls-Seeds 86 bis 133 und 117 bis 264 s, gegen 4,1 s). Die 5,5 s bei Last 0,4 sind der Wert der ersten Laufhälfte; das Gesamtmittel liegt bei etwa 5,3 s. | `test_ohne_abbruch_waechst_die_schlange_bei_halber_last` |
| Bis zu welcher Last bleibt das Mittel kleiner? (sofort verdoppeln mit Abbruch, α = 0 / 0,5 / 1) | Gegen zufällige Zuteilung bis Last 0,76 / 0,86 / 0,96 (Rasterende; mit anderen Zufalls-Seeds 0,76 bis 0,78 und 0,86 bis 0,88); gegen tied 0 / 0,38 / 0,96; gegen die gemeinsame Schlange 0 / 0,26 / 0,58; ohne Abbruch gegen zufällige Zuteilung nur bis 0,28 bis 0,32. Das sind Rasterwerte (Schritt 0,02) aus drei Zufalls-Seeds; nahe der Instabilität streuen sie um 0,02 bis 0,04, und 0,96 ist das Ende des Rasters, keine Schwelle. Für zwei Server gegen zufällige Zuteilung (Pollaczek-Khinchine, Mittel, Poisson-Ankünfte) 0 / 0,165 / 0,573. | `test_schwellenlast_sofort_verdoppeln`, `test_schwellenlast_fuer_zwei_server_ist_exakt`, Handbeispiel 5 |
| Viele Teilanfragen (100 Server, 1 % langsame Starts, Last 0,3, α = 1, m gleichzeitig) | m = 1 / 10 / 50 / 100: Anteil über der Frist ohne Zweitkopie 1,0 / 9,7 / 39,7 / 63,6 %, mit Zweitkopie auf freie Server 0,01 / 0,16 / 0,72 / 3,12 % (Standardfehler 0,14 Prozentpunkte bei m = 100; mit 12 anderen Zufalls-Seeds zu je 4000 Nutzeranfragen 2,88 % bei Standardfehler 0,05, je nach Zufalls-Seed also 2,7 bis 3,1 %; Leerlauf-Formel bei m = 100: 1,44 %). 99-%-Quantil bei m = 100: 14,9 → 13,1 s. Bei α = 0 unverändert. Kommen die Teilanfragen nicht als Stoß, sondern einzeln als Poisson-Strom gleicher Last (je 100 aufeinanderfolgende bilden eine Nutzeranfrage, sonst wie oben), sind es mit den fünf Zufalls-Seeds der Tabelle zu je 4000 Nutzeranfragen 1,2 bis 1,8 %, im Mittel 1,6 % (Formel 1,44 %; Messung dieser README, nicht in den Tests). | `test_fanout_bei_ursache_am_server`, `test_fanout_leerlauf_formel_trifft_den_fall_ohne_zweitkopie`, `test_fanout_ursache_in_der_anfrage_aendert_nichts` |
| Wie genau ist ein Live-Lauf? (30.000 Anfragen, 50 Zufalls-Seeds je Lage) | Der Anteil der gemeinsamen Schlange streut mit Standardabweichung 0,13 Prozentpunkte. „Zweitkopie auf freie Server weniger als gemeinsame Schlange“ gilt für α = 0,5 und 1 bei Last 0,5 und 0,8 in 50 von 50 Läufen; bei α = 0 sind alle 50 gleich. „Sofort verdoppeln weniger als kürzere von zwei“ (Anteil, α = 0, Last 0,5) dagegen nur in 43 von 50 (mit 50 anderen Zufalls-Seeds 44 von 50): Knappe Unterschiede entscheidet ein Lauf nicht. Bei α = 0 und Last 0,8 ist sofort verdoppeln nicht eingeschwungen (Mittel rund 18 bis 20 s bei 30.000, rund 22 bis 27 s bei 400.000 Anfragen, Einzelläufe 15 bis 30 s). | `test_live_laenge_streuung_und_einschwingen`, `test_zweitkopie_unterbietet_die_gemeinsame_schlange_in_allen_kurzen_laeufen`, `test_knappe_unterschiede_entscheidet_ein_lauf_nicht`, `test_bei_alpha_null_und_hoher_last_ist_sofort_verdoppeln_nicht_eingeschwungen` |

Die Orakel-Tests, Handbeispiele und Eigenschaften stehen im Abschnitt „Verifikation“.

## Befunde und Korrekturen gegenüber der ersten Rechnung

Die App rechnet alles mit eigenem Code neu; die erste Rechnung (andere Umsetzung, andere Zufalls-Seeds) war eine Erwartung. Abweichungen:

* **99-%-Quantil: 28 von 36 Lagen** (nicht 29): die zusätzliche Lage unter 10 % war „Pause exponentiell, Last 0,3“; sie liegt jetzt bei 9,6 %. Die Zählung gilt nur mit getrennten Zufalls-Seeds für Wahl und Bewertung. Mittel (24 von 36) und „0 von 30“ bestätigt; beim Anteil über der Frist 36 von 36.
* **Der Neustart fehlte als Gegner** in der ersten Rechnung. Er holt beim Anteil im Median 84 % der Verbesserung durch das Verdoppeln; die Aussage „Regeln ohne zweite Kopie sind waagerechte Linien über α“ gilt für ihn nicht (Haupttabelle: 5,00 → 0,57 %).
* Neustart gegen die gemeinsame Schlange: mindestens 10 % weniger in **32** (erwartet 33) von 36 Lagen; die vier Ausnahmen sind D = 3 s (drei Lasten) und exponentielle Pausen bei Last 0,7. Bei D = 30 s und bei fester Grunddauer holt der Neustart bei Last 0,3 dagegen genauso viel wie die Zweitkopie (je 0,04 % gegen 2,01 % ohne beides).
* Zweitkopie nach gewähltem τ gegen „kürzere von zwei“ (α = 0, Anteil): **24** von 30 Lagen (erwartet 23); gegen tied weiter 0 von 30, in 24 schlechter (erwartet 23). Beim 99-%-Quantil mindestens 25 % in 22 (erwartet 23) von 36 Lagen. Mindestens 80 % der Verbesserung durch den Neustart in 20 (erwartet 19), mindestens 50 % in 28 (erwartet 29) von 36.
* Viele Teilanfragen, m = 100: mit Zweitkopie **3,12 %** (erwartet 2,72 %; Standardfehler 0,14 Prozentpunkte, der Unterschied beträgt knapp drei Standardfehler; die Ursache ist nicht geklärt, es sind andere Zufalls-Seeds und Längen) und 99-%-Quantil 14,9 → 13,1 s (erwartet 14,8 → 12,8 s).
* Schwellenlast gegen zufällige Zuteilung bei α = 0,5: 0,86 (erwartet 0,88); Serverpausen: das Mittel sinkt um höchstens 5,4 % (erwartet 5 %).
* Leerlauf-Formel für α = 1: 0,25 % (die erste Rechnung rundete auf 0,26 %). Rechenzeit der Zweitkopie auf freie Server bei α = 1: +33 % (erwartet +34 %; gemessen 33,45 %).
* **Wahl von τ:** Bei α = 1 wählt die Abstimmung für „verdoppeln nach τ (kürzere von zwei)“ τ = 0 (also sofort verdoppeln mit Ziel „kürzere von zwei“, 0,28 %); die Tabelle zur Wartezeit zeigt den Verlauf, in dem τ = 2 bis 3 s fast gleich gut ist und deutlich weniger Rechenzeit braucht.
* **Zwei Fälle von Stichprobengröße:** Lagen nahe der Grenze von 10 % (beim 99-%-Quantil: 0,5 % langsame Starts bei Last 0,7 mit 11,4 %, Pause fest bei Last 0,5 mit 8,9 %, Pause exponentiell bei Last 0,3 mit 9,6 %) können mit anderen Zufalls-Seeds die Seite wechseln; die Zählung „28 von 36“ ist deshalb auf etwa ±3 Lagen zu lesen (drei Lagen liegen nahe der Grenze).

## Ehrliche Grenzen

* **Erfundene Daten, einfaches Modell:** Grunddauer exponentiell oder fest, Zweipunkt-Verlangsamung, keine schweren Tails, keine echten Messdaten. Kein Netz, keine Datenlage (jeder Server kann jede Anfrage bearbeiten; bei wenigen Replikaten gilt es anders), höchstens zwei Kopien, keine Prioritäten.
* **Wie ein Betreiber α bestimmt, ist nicht gemessen.** Im Leerlauf mit τ = 3 s gewinnt die Zweitkopie bei α = 0 bis 1 in rund 0 bis 1 / 13 bis 14 / 25 bis 26 / 37 bis 38 / 49 % der Zweitstarts (Leerlauf-Simulation mit 200 Servern und Last 0,002, hängt an p, D und τ; im Grenzfall Last null 0 / 12,7 / 25,0 / 37,1 / 48,8 %).
* **Neustart:** nur gemeinsame Schlange, nur bei freiem Server, höchstens einmal; mehrfacher Neustart und Neustart zwischen Einzelschlangen sind nicht gemessen.
* **Serverpausen:** nur Frist gleich Pausenlänge; keine Regel sieht die Pause.
* **Abbruchzeit:** Eine verdrängende Anfrage wartet z; eine Regel, die wegen z gar nicht verdrängt oder verdoppelt, ist nicht gemessen.
* **Größe:** n = 20 live, im Raster zusätzlich 5 und 100; die Teilanfragen-Tabelle nur mit 1 % langsamen Starts, Last 0,3, gleichzeitigen Teilanfragen und zwei Regeln. „Beste Wartezeit“ heißt beste im Raster. Rechenzeit ist nicht als Kosten (Energie, Miete) bewertet; ein Optimum (Entscheidungsproblem) ist nicht berechnet.
* **Ungleiche Server** sind nicht modelliert und nicht getestet; die Aussage „keine Anfrage später fertig“ ist für gleiche Server, Abbruchzeit null und ohne Serverpausen gezeigt. Die vorgerechnete Tabelle „Ohne Abbruch“ zeigt bei kritischer Last einen einzigen Zufalls-Seed ohne Streuung; die Mittel der Laufhälften schwanken je nach Zufalls-Seed um den Faktor 1,5 bis 2.
* **Das Raster mischt 2 % (Grundfall) und 5 % langsame Starts** (Variante); Zahlen aus der Haupttabelle und dem Raster gehören nicht zusammen.
* Ein Live-Lauf mit 30.000 Anfragen streut (Anteil der gemeinsamen Schlange ± 0,13 Prozentpunkte, eine Standardabweichung); die App zeigt Unterschiede unter zwei Standardfehlern als „kein Unterschied außerhalb der Streuung“.
* **Verwechslung mit Wiederholungen:** Hier setzt jede Regel außer dem Fall „Kein Abbruch“ voraus, dass der Abbruch wirkt (mit Abbruchzeit z, nicht sofort). Wiederholsturm und Überlast durch Wiederholungen behandelt [`wiederholsturm-demo`](https://github.com/sebastianhanisch-net/wiederholsturm-demo) mit der Gegenannahme (der Server merkt den Abbruch nicht).
* **Kein Neuheitsanspruch.** Die Regeln und die Frage sind aus der Literatur bekannt; die folgenden Arbeiten wurden an den genannten Inhalten gelesen (nicht jede vollständig), ihre Zahlen sind nicht nachgerechnet:
  * J. Dean, L. A. Barroso (2013), „The Tail at Scale“, Communications of the ACM 56(2): hedged requests (zweite Anfrage an ein weiteres Replikat erst nach kurzer Wartezeit) und tied requests (zwei Server, wer beginnt, meldet dem anderen den Abbruch).
  * A. Vulimiri u. a. (2013), „Low Latency via Redundancy“, arXiv 1306.3707: unter welcher Last es die mittlere Antwortzeit senkt, jede Anfrage zu verdoppeln.
  * N. B. Shah, K. Lee, K. Ramchandran, „When Do Redundant Requests Reduce Latency?“, arXiv 1311.2851: bei unabhängigen gedächtnislosen Bearbeitungszeiten und sofortigem Entfernen überzähliger Kopien senkt Redundanz die mittlere Latenz; kostet das Entfernen Zeit, ist bei 100 % Auslastung keine Redundanz optimal (Sätze 1 und 5).
  * K. Gardner, M. Harchol-Balter, A. Scheller-Wolf, B. Van Houdt, „A Better Model for Job Redundancy“: Modell, das die Größe einer Anfrage (X) von der Verlangsamung durch den Server (S) trennt.
  * M. Primorac, K. Argyraki, E. Bugnion (2021), „When to Hedge in Interactive Services“, USENIX NSDI: Zweitkopie nur auf freie Replikate (work-conserving hedging, Verfahren LÆDGE).

## Verifikation

* **Handbeispiele von Hand** (`tests/test_handbeispiele.py`): Brüche (gleiche Verteilung je Start, andere Chance auf zwei langsame), drei Anfragen auf zwei Servern für jede Regel (Verdrängen), Gegenfall, Zweitkopie gegen Neustart, zwei Server exakt (11/2, 259/90, instabil), 99-%-Quantil im Leerlauf, Teilanfragen, Neustart im Leerlauf geschlossen.
* **Orakel-Tests** (unabhängiger Rechenweg): `tests/test_oracle_rekursion_gegen_ereignis.py` (Rekursion gegen Ereignisliste, Anfrage für Anfrage, für zufällige Zuteilung, kürzere von zwei, gemeinsame Schlange und sofort verdoppeln, mit Abbruchzeit und ohne Abbruch, mit Serverpausen für zufällige Zuteilung und sofort verdoppeln; 30 Zufallsinstanzen je Regel), `tests/test_oracle_pausen.py` (aufsummierte Betriebszeit gegen schrittweises Durchlaufen der Pausen) und `tests/test_oracle_geschlossen.py` (Leerlauf-Verteilungen, Pollaczek-Khinchine für zwei Server, Erlang C bei p = 0, Aufzählung der Zustände, innerhalb von vier Standardfehlern).
* **Eigenschaften** (`tests/test_eigenschaften_regeln.py`): α = 0 → Zweitkopie auf freie Server gleich gemeinsame Schlange; nie später (und die Gegenproben); n = 2 → tied gleich gemeinsame Schlange; je Server höchstens ein Start, zwei Kopien nie auf demselben Server, genau eine fertige Kopie, Antwort gleich deren Ende; alle Zeiten mal c → Antwortzeiten mal c; gleicher Zufalls-Seed gleiche Ausgabe; jede Regel weicht von jeder anderen ab; Verdrängen geschieht.
* **Randfälle** (`tests/test_edge_cases.py`): Eckwerte aller Regler, p = 0, τ null und sehr groß, Abbruchzeit, n = 2 (die Zweitkopie auf die kürzere von zwei braucht mindestens drei Server und ist ausgeschlossen), Worst-Case der Live-Rechnung.
* **Verdikte** (`tests/test_verdicts.py`), **Zufall** (`tests/test_zufall.py`), **Claims** (`tests/test_claims.py`, Tabelle oben), **Presets und Layout** (`tests/test_presets.py`, `tests/test_layout.py`), **Oberfläche** (`tests/test_app.py` Rauchtest, `tests/test_app_ansichten.py`: jedes Preset, jeder Reiter, jeder Fall, Eckstufen der Auswahlregler), **Wortwahl** (`tests/test_woerter.py`), **Laufzeit-Importe, Footer, `modul_frisch`**.
* **Eingefrorene Tabellen:** `python tools/avd_make_<name>.py --check` rechnet Prüfzellen neu (relative Toleranz 1e-6).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: Ergebnis, Kernfragen, vier Reiter, Expander |
| `avd_zufall.py` | Zufallsströme je Zweck |
| `avd_scenario.py` | Eingaben (Ankünfte, Dauern, Zuteilung), Verlangsamung h und s |
| `avd_pausen.py` | Serverpausen über aufsummierte Betriebszeit |
| `avd_rekursion.py` | Rekursion: eine Kopie, gemeinsame Schlange, tied, sofort verdoppeln |
| `avd_ereignis.py` | Ereignisliste: Zweitkopie nach τ, auf freie Server, Neustart, Pausen |
| `avd_formeln.py` | Leerlauf-Formeln, Pollaczek-Khinchine, Erlang C, Teilanfragen |
| `avd_evaluation.py` | Kennzahlen, gepaarter Vergleich, Verdikte |
| `avd_frozen.py` | Eingefrorene Tabellen lesen, Zählungen über das Raster |
| `avd_constants.py` | Regler-Grenzen, Regeln, Farben, Presets |
| `avd_texts.py` | Erklärtexte |
| `avd_presets.py` | Permalink, Presets (Schnellstart in der Seitenleiste), Zufalls-Seed-Knopf |
| `avd_layout.py` | Fester Kopf (Stylesheet) |
| `avd_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `avd_pdf_export.py` | PDF-Bericht der gewählten Lage |
| `modul_frisch.py` | Hilfsmodule nach einem Update neu laden (Streamlit Cloud) |
| `avd_tab_*.json` | Eingefrorene Tabellen: `alpha`, `raster`, `tau`, `faecher`, `schwelle`, `einschwingen` |
| `tools/avd_make_*.py` | Werkzeuge, die die Tabellen erzeugen (`--check`); `tools/avd_zeit_rng.py` misst die Zeit je Ziehung |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit-Bibliotheken (ungepinnt), dazu pytest |
| `tests/` | Handbeispiele, Orakel, Eigenschaften, Randfälle, Verdikte, Claims, Presets, Layout, AppTest, Footer, Wortwahl |

## Bewusst nicht umgesetzt

Netzlaufzeiten; Datenlage und wenige Replikate; mehr als zwei Kopien; Zeitlimits, Wiederholungsstürme und Budgets (siehe [`wiederholsturm-demo`](https://github.com/sebastianhanisch-net/wiederholsturm-demo)); Prioritäten; lernende oder vorhersagende Regeln; Kosten und Energie; echte Messdaten; Optimierung der Regel; Aussagen über reale Systeme. Der Regler „Abbruch wirkt (ja oder nein)“ ist als Fall „Kein Abbruch“ umgesetzt, nicht als Regler. Ein Expander „💬 In einfachen Worten“ gibt es erst mit einer Erklärseite. Anwendungsbeispiel, keine Beratung; alle Daten erfunden.

Verwandte Demos: [`power-of-d-demo`](https://github.com/sebastian-hanisch/power-of-d-demo) (Wahl der Schlange, eine Kopie; hier ist „kürzere von zwei“ nur Gegner), [`mmc-queue-demo`](https://github.com/sebastian-hanisch/mmc-queue-demo) (gemeinsame gegen getrennte Schlangen), [`mg1-kingman-demo`](https://github.com/sebastian-hanisch/mg1-kingman-demo) (Streuung der Bearbeitungszeit, Pollaczek-Khinchine), [`unterbrochene-uhr-demo`](https://github.com/sebastian-hanisch/unterbrochene-uhr-demo) („neu ziehen“ gegen „gleiche Dauer“ entspricht α = 1 gegen α = 0; dort unfreiwillige Unterbrechung an einer Station, hier freiwilliger Zweitstart bei vielen Servern), [`neustarts-sat-demo`](https://github.com/sebastian-hanisch/neustarts-sat-demo) (Neustart gegen lange Läufe in einem anderen Modell), [`wiederholsturm-demo`](https://github.com/sebastianhanisch-net/wiederholsturm-demo) und [`kopien-verteilen-demo`](https://github.com/sebastianhanisch-net/kopien-verteilen-demo) (dort sind Kopien von Dateiblöcken gemeint, hier die Zweitkopie einer Anfrage).

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Die Suite hat 332 Tests (Handbeispiele, Orakel, Eigenschaften, Randfälle, Verdikte, Claims, Oberfläche); sie läuft seriell in gut einer Minute. Ein Orakel-Test lässt sich mit `AVD_ORAKEL_INSTANZEN=250` auf 250 Zufallsinstanzen je Regel vergrößern (Standard: 30).

Gebaut mit Streamlit, Plotly und NumPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zum Thema: [IT-Systeme und Rechenzentren](https://sebastianhanisch.net/it-systeme-rechenzentren-optimierung.html).
