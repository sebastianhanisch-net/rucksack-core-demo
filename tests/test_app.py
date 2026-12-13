"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


def _setze(at, art: str, index: int, value):
    getattr(at, art)[index].set_value(value).run(timeout=TIMEOUT)
    assert not at.exception, (art, index, value, [str(e) for e in at.exception])


def test_jede_klasse_laeuft_ohne_ausnahme_und_zeigt_die_vier_experimente():
    import rsk_constants as C

    for klasse in C.KLASSEN:
        at = _fresh_app()
        _setze(at, "selectbox", 0, klasse)
        text = " ".join(m.value for m in at.markdown)
        for stichwort in ("Experiment 1", "Experiment 2", "Experiment 3", "Experiment 4"):
            assert stichwort in text, (klasse, stichwort)


def test_jeder_wert_der_auswahlregler_laeuft_ohne_ausnahme():
    import rsk_constants as C

    faelle = [
        ("select_slider", "r_select", C.R_WERTE),
        ("select_slider", "n_jeroslow", tuple(range(3, C.JEROSLOW_N_MAX + 1, 2))),
        ("radio", "f_kipp", (25, 50, 75)),
        ("radio", "r_kipp", C.R_WERTE),
    ]
    for art, key, werte in faelle:
        for wert in werte:
            at = _fresh_app()
            getattr(at, art)(key=key).set_value(wert).run(timeout=TIMEOUT)
            assert not at.exception, (key, wert, [str(e) for e in at.exception])


def test_fast_stark_bei_r_100_zeigt_den_hinweis_und_rechnet_mit_r_1000():
    at = _fresh_app()
    _setze(at, "selectbox", 0, "fast_stark")
    sl = [s for s in at.select_slider if s.key == "r_select"][0]
    sl.set_value(100).run(timeout=TIMEOUT)
    assert not at.exception
    assert any("erst ab R = 1000" in w.value for w in at.warning)


def test_permalink_werte_werden_begrenzt_und_ungueltiges_faellt_auf_den_standard():
    at = AppTest.from_file(APP_PATH)
    at.query_params["n"] = "99999"
    at.query_params["R"] = "12345"
    at.query_params["klasse"] = "unsinn"
    at.query_params["f"] = "53"
    at.run(timeout=TIMEOUT)
    assert not at.exception
    assert at.session_state["n_slider"] == 150 and at.session_state["r_select"] == 1000 and at.session_state["klasse_select"] == "stark" and at.session_state["f_slider"] == 55
