"""Oberfläche: jedes Preset, jeder Reiter, jeder Fall, die Eckstufen der Auswahlregler, Permalink und die Ausgabe der Verdikte (AppTest)."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import avd_constants as C

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(**zustand):
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for k, v in zustand.items():
        at.session_state[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _texte(at):
    return [m.value for kind in ("success", "info", "warning", "error") for m in getattr(at, kind)]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft_und_zeigt_die_drei_kernfragen(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    markdown = " ".join(m.value for m in at.markdown)
    assert "Kernfragen" in markdown and "Wie viele Anfragen kommen nach der Frist an" in markdown and "abbrechen und neu starten" in markdown
    assert len(_texte(at)) >= 3


@pytest.mark.parametrize("reiter", C.REITER)
def test_jeder_reiter_rechnet_ohne_fehler_und_zeigt_diagramme(reiter):
    at = _app(reiter_wahl=reiter)
    assert len(at.get("plotly_chart")) >= 1
    if reiter != C.REITER[0]:
        assert len(at.get("plotly_chart")) >= 2        # Hauptdiagramm plus Reiterdiagramm


@pytest.mark.parametrize("fall", C.FAELLE)
def test_jeder_fall(fall):
    at = _app(reiter_wahl=C.REITER[3], fall_wahl=fall)
    assert len(at.dataframe) >= 3          # Kennzahlen des Falls, vorgerechnete Lagen, Zählung über das Raster


def test_serverpausen_mit_exponentieller_laenge():
    at = _app(reiter_wahl=C.REITER[3], fall_wahl="Serverpausen")
    at.radio(key="pausen_art").set_value("exp").run()
    assert not at.exception, [str(e) for e in at.exception]


@pytest.mark.parametrize("key,optionen", [("alpha_select", C.ALPHA_WERTE), ("p_select", C.P_WERTE), ("tau_select", C.TAU_WERTE), ("z_select", C.Z_WERTE)])
def test_auswahlregler_an_ihren_eckstufen(key, optionen):
    for wert in (optionen[0], optionen[-1]):
        for reiter in (C.REITER[0], C.REITER[2]):
            at = _app(reiter_wahl=reiter)
            at.select_slider(key=key).set_value(wert).run()
            assert not at.exception, (key, wert, reiter, [str(e) for e in at.exception])


def test_tabelle_fuer_zwei_prozent_langsame_starts_im_wartezeit_reiter():
    at = _app(reiter_wahl=C.REITER[2])
    at.radio(key="tau_p").set_value(0.02).run()
    assert not at.exception, [str(e) for e in at.exception]


def test_alpha_null_zeigt_gleich_anfrage_fuer_anfrage():
    at = _app(alpha_select=0.0)
    assert any("genau so groß wie ohne Zweitkopie" in t for t in _texte(at))


def test_alpha_eins_zeigt_weniger_anfragen_ueber_der_frist():
    at = _app(alpha_select=1.0)
    assert any("Zweitkopie auf freie Server" in t and "Standardfehler" in t for t in _texte(at))


def test_hohe_last_und_lange_frist_bleiben_eingeschwungen_oder_melden_es():
    at = _app(rho_slider=C.RHO_MAX, f_slider=C.F_MAX, d_slider=C.D_MAX)
    assert not at.exception


def test_der_pdf_bericht_wird_angeboten():
    at = _app()
    assert len(at.get("download_button")) == 1


def test_expander_per_titel_und_grenzen_sichtbar():
    at = _app()
    titel = [e.label for e in at.expander]
    assert "🔧 Wie wir das erreichen – vollständiger Methodenvergleich" in titel and "📐 Mathematische Formulierung" in titel
    assert any("Anwendungsbeispiel, keine Beratung; alle Daten erfunden." in m.value for m in at.markdown)


def test_ein_preset_setzt_alle_regler_zurueck_die_es_nicht_nennt():
    at = _app()
    at.sidebar.button(key="preset_Abbruch kostet Zeit").click().run()
    assert at.session_state["z_select"] == 2.0 and at.session_state["alpha_select"] == 0.0 and at.session_state["rho_slider"] == 0.7
    at.sidebar.button(key="preset_Hohe Last").click().run()
    assert at.session_state["z_select"] == 0.0 and at.session_state["alpha_select"] == 0.5 and at.session_state["rho_slider"] == 0.8
    assert at.session_state["reiter_wahl"] == C.REITER[0] and at.session_state["fall_wahl"] == C.FAELLE[0]
