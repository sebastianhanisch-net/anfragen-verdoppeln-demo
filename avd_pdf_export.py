"""Kurzer PDF-Bericht zur gewählten Einstellung (fpdf2, Kernschrift Helvetica: Umlaute gehen, Gedankenstrich und Pfeile nicht)."""

from fpdf import FPDF

ERSATZ = {"–": "-", "—": "-", "−": "-", "„": '"', "“": '"', "→": "->", "≥": ">=", "≤": "<=", "≈": "ca.", " ": " ", "…": "...", "·": "*",
          "τ": "tau", "α": "alpha", "ρ": "rho", "π": "pi"}
HINWEIS = ("Anwendungsbeispiel, keine Beratung; alle Daten erfunden. Die Zahlen gelten nur für dieses Modell: 20 gleiche Server, Grunddauer exponentiell "
           "mit Mittel 1 s, Zweipunkt-Verlangsamung, höchstens zwei Kopien, keine Netzlaufzeit, keine Datenlage. Ein Lauf mit 30.000 Anfragen streut; "
           "kleine Unterschiede entscheidet er nicht.")


def pdf_text(text: str) -> str:
    """Auf den Zeichenvorrat der Kernschrift bringen und Markdown-Sterne entfernen."""
    for alt, neu in ERSATZ.items():
        text = text.replace(alt, neu)
    return text.replace("**", "").encode("latin-1", "replace").decode("latin-1")


def bericht(titel, einstellungen, kennzahlen, absaetze) -> bytes:
    """`einstellungen`: Liste von (Name, Wert); `kennzahlen`: Liste von Zeilen (Regel, Anteil, Mittel, 99-%-Quantil, Rechenzeit); `absaetze`: Texte."""
    pdf = FPDF()
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()

    def zeile(text, groesse=10, fett=False, hoehe=5.5):
        pdf.set_font("Helvetica", "B" if fett else "", groesse)
        pdf.multi_cell(0, hoehe, pdf_text(text), new_x="LMARGIN", new_y="NEXT")

    zeile(titel, 15, True, 8)
    pdf.ln(2)
    zeile("Einstellungen", 12, True, 7)
    for name, wert in einstellungen:
        zeile(f"{name}: {wert}")
    pdf.ln(2)
    zeile("Ergebnis dieses einen Laufs", 12, True, 7)
    for regel, anteil, mittel, p99, arbeit in kennzahlen:
        zeile(f"{regel}: über der Frist {anteil}, Mittel {mittel}, 99-%-Quantil {p99}, Rechenzeit {arbeit}")
    pdf.ln(2)
    for text in absaetze:
        zeile(text)
        pdf.ln(1)
    pdf.ln(3)
    zeile(HINWEIS, 9)
    return bytes(pdf.output())
