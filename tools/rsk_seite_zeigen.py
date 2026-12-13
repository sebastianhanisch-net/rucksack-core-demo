"""Gibt die Texte der App (AppTest, ohne Browser) für eine Einstellung aus: Aufruf `rsk_seite_zeigen.py [Preset-Name]` (Hilfe beim Gegenlesen; ändert nichts)."""

import os
import sys

from streamlit.testing.v1 import AppTest

DEMO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, DEMO)

at = AppTest.from_file(os.path.join(DEMO, "app.py"), default_timeout=300)
at.run()
if len(sys.argv) > 1:
    at.sidebar.button(key=f"preset_{sys.argv[1]}").click().run()
print("EXCEPTIONS:", [str(e) for e in at.exception])
elemente = []
for art in ("title", "header", "subheader", "markdown", "caption", "info", "warning", "success", "error"):
    for e in getattr(at, art):
        elemente.append((art, e.value))
for art, v in elemente:
    print(f"[{art}] {v}")
for m in at.metric:
    print(f"[metric] {m.label}: {m.value}")
print("TABELLEN:", len(at.dataframe), "PLOTS:", len(at.get("plotly_chart")))
