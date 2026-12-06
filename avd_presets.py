"""Permalink (Begrenzen), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio)."""

import random
from dataclasses import dataclass

import streamlit as st

import avd_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    werte: tuple | None = None      # erlaubte Werte (Auswahlregler, Reiter): ein Wert aus der Adresszeile wird darauf abgebildet oder verworfen


SETTING_SPECS = {
    "alpha_select": SettingSpec("a", float, C.DEFAULT_ALPHA, werte=C.ALPHA_WERTE),
    "rho_slider": SettingSpec("rho", float, C.DEFAULT_RHO, C.RHO_MIN, C.RHO_MAX),
    "p_select": SettingSpec("p", float, C.DEFAULT_P, werte=C.P_WERTE),
    "d_slider": SettingSpec("d", int, C.DEFAULT_D, C.D_MIN, C.D_MAX),
    "f_slider": SettingSpec("f", int, C.DEFAULT_F, C.F_MIN, C.F_MAX),
    "tau_select": SettingSpec("tau", float, C.DEFAULT_TAU, werte=C.TAU_WERTE),
    "z_select": SettingSpec("z", float, 0.0, werte=C.Z_WERTE),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
    "reiter_wahl": SettingSpec("reiter", str, C.REITER[0], werte=C.REITER),
    "fall_wahl": SettingSpec("fall", str, C.FAELLE[0], werte=C.FAELLE),
    "zuteilung_wahl": SettingSpec("zut", str, C.ZUTEILUNGEN[1], werte=C.ZUTEILUNGEN),
}
PRESET_KEYS = {"alpha": "alpha_select", "rho": "rho_slider", "p": "p_select", "D": "d_slider", "F": "f_slider", "tau": "tau_select", "z": "z_select",
               "seed": "seed_input", "reiter": "reiter_wahl", "fall": "fall_wahl", "zuteilung": "zuteilung_wahl"}


def abbilden(spec, value):
    """Bringt einen Wert auf die Grenzen und Stufen des Reglers; None, wenn er nicht passt (nur bei Auswahlwerten)."""
    if spec.werte is not None:
        if spec.caster is str:
            return value if value in spec.werte else None
        return min(spec.werte, key=lambda w: abs(w - value))
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return round(value, 2) if spec.caster is float else value


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            value = abbilden(spec, value)
            if value is not None:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt jeden Regler: was das Preset nicht nennt, bekommt den Standardwert (sonst bliebe ein früheres Preset in einzelnen Reglern wirksam)."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen
    Standardwert) mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS,
    dann hebt auch seine Änderung die Markierung auf (tests/test_layout.py prüft das für jeden Regler)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
