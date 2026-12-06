"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, Abbildung der Adresszeilenwerte auf die Reglerstufen."""

import avd_constants as C
import avd_evaluation as ev
import avd_presets as P


def test_every_preset_has_help_and_only_known_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) <= set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_the_eight_presets_of_the_app():
    assert list(C.PRESETS) == ["Langsamer Server", "Langsame Anfrage (Gegenfall)", "Halb und halb", "Hohe Last", "Abbruch kostet Zeit",
                               "Kleine Verlangsamung", "Serverpausen", "Je Server eine Schlange"]


def test_preset_values_are_on_the_slider_stops():
    for name, preset in C.PRESETS.items():
        werte = {**C.STANDARD, **preset}
        assert werte["alpha"] in C.ALPHA_WERTE and werte["p"] in C.P_WERTE and werte["tau"] in C.TAU_WERTE and werte["z"] in C.Z_WERTE, name
        assert C.RHO_MIN <= werte["rho"] <= C.RHO_MAX and C.D_MIN <= werte["D"] <= C.D_MAX and C.F_MIN <= werte["F"] <= C.F_MAX, name
        assert werte["reiter"] in C.REITER and werte["fall"] in C.FAELLE and werte["zuteilung"] in C.ZUTEILUNGEN, name
        assert 0 <= werte["seed"] <= C.SEED_MAX


def test_default_preset_equals_the_default_settings():
    assert ev.Settings(alpha=C.STANDARD["alpha"], rho=C.STANDARD["rho"], p=C.STANDARD["p"], D=C.STANDARD["D"], F=C.STANDARD["F"], tau=C.STANDARD["tau"],
                       z=C.STANDARD["z"], seed=C.STANDARD["seed"]) == ev.Settings()
    assert C.PRESETS["Langsamer Server"] == {}


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
    for key, state_key in P.PRESET_KEYS.items():
        assert P.SETTING_SPECS[state_key].default == C.STANDARD[key], key


def test_permalink_values_snap_to_the_stops_or_are_dropped():
    sp = P.SETTING_SPECS
    assert P.abbilden(sp["alpha_select"], 0.6) == 0.5
    assert P.abbilden(sp["tau_select"], 100.0) == 12.0
    assert P.abbilden(sp["rho_slider"], 5.0) == C.RHO_MAX and P.abbilden(sp["rho_slider"], -1.0) == C.RHO_MIN
    assert P.abbilden(sp["d_slider"], 1000) == C.D_MAX
    assert P.abbilden(sp["reiter_wahl"], "unbekannt") is None
    assert P.abbilden(sp["reiter_wahl"], C.REITER[2]) == C.REITER[2]
    assert P.abbilden(sp["seed_input"], 10**9) == C.SEED_MAX
    assert P.abbilden(sp["alpha_select"], float("nan")) in C.ALPHA_WERTE
