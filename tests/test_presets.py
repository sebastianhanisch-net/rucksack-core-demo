"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, Permalink-Werte werden begrenzt.

Dass jedes Preset zeigt, was Name und Fazit sagen, prüft tests/test_claims.py (Rechnung je Preset)."""

import rsk_constants as C
import rsk_presets as P
from rsk_scenario import Settings


def test_jedes_preset_hat_hilfetext_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_liegen_in_den_reglergrenzen():
    for name, preset in C.PRESETS.items():
        assert preset["klasse"] in C.KLASSEN and preset["R"] in C.R_WERTE, name
        assert C.N_MIN <= preset["n"] <= C.N_MAX and C.F_MIN <= preset["f"] <= C.F_MAX and 0 <= preset["seed"] <= C.SEED_MAX, name
        assert (preset["f"] - C.F_MIN) % C.F_SCHRITT == 0, name
        assert not (preset["klasse"] == "fast_stark" and preset["R"] < 1000), name  # „fast stark“ erst ab R = 1000


def test_abstimm_seeds_getrennt_von_mess_seeds():
    # Voreinstellungen ab 9000 (Abstimmung), Messreihen ab 100000: die Seeds der Voreinstellungen liegen weit darunter
    assert all(9000 <= p["seed"] < 100000 for p in C.PRESETS.values())


def test_standard_preset_gleich_standardeinstellungen():
    erstes = next(iter(C.PRESETS.values()))
    assert Settings(erstes["klasse"], erstes["n"], erstes["R"], erstes["f"], erstes["seed"]) == Settings()
    assert Settings() == Settings(C.DEFAULT_KLASSE, C.DEFAULT_N, C.DEFAULT_R, C.DEFAULT_F, C.DEFAULT_SEED)


def test_setting_specs_decken_jeden_preset_schluessel():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_begrenze_diskrete_werte_und_raster():
    spec = P.SETTING_SPECS["r_select"]
    assert P.begrenze(spec, 1000) == 1000 and P.begrenze(spec, 500) is None
    assert P.begrenze(P.SETTING_SPECS["klasse_select"], "stark") == "stark" and P.begrenze(P.SETTING_SPECS["klasse_select"], "xyz") is None
    f = P.SETTING_SPECS["f_slider"]
    assert P.begrenze(f, 1) == C.F_MIN and P.begrenze(f, 99) == C.F_MAX and P.begrenze(f, 52) == 50 and P.begrenze(f, 53) == 55  # auf den Rasterschritt 5 gerastet
    n = P.SETTING_SPECS["n_slider"]
    assert P.begrenze(n, 0) == C.N_MIN and P.begrenze(n, 10**6) == C.N_MAX and P.begrenze(n, 77) == 77
    s = P.SETTING_SPECS["seed_input"]
    assert P.begrenze(s, -5) == 0 and P.begrenze(s, 10**9) == C.SEED_MAX


def test_jeder_regler_hat_den_standardwert_innerhalb_seiner_grenzen():
    for key, spec in P.SETTING_SPECS.items():
        assert P.begrenze(spec, spec.default) == spec.default, key
