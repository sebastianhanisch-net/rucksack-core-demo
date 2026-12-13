"""Plotly-Figuren (alle Achsen fest: fixedrange; keine Auswahl, die Spuren abdunkelt)."""

from __future__ import annotations

import math

import numpy as np
import plotly.graph_objects as go

import rsk_constants as C

_LAYOUT = dict(margin=dict(l=60, r=20, t=40, b=50), height=380, legend=dict(orientation="h", y=-0.25))
_POTENZEN = [0, 1, 2, 3, 4, 5, 6]
_KIPP = 10_000  # Schwelle „schwer“: 10^4 Knoten


def _achsen(fig: go.Figure, x_titel: str, y_titel: str, y_log: bool = False) -> go.Figure:
    fig.update_xaxes(title_text=x_titel, fixedrange=True)
    fig.update_yaxes(title_text=y_titel, fixedrange=True, **({"type": "log"} if y_log else {}))
    return fig


def _hoch(p: int) -> str:
    return f"10^{p}"


def fig_verteilung(zelle_knoten: list[int] | None, knoten: int, abgebrochen: bool, titel: str) -> go.Figure:
    """Verteilung der Knotenzahlen der 40 eingefrorenen Instanzen einer Zelle (Zehnerlogarithmus) und die Lage der gezeigten Instanz."""
    fig = go.Figure()
    if zelle_knoten:
        lg = np.log10(np.maximum(np.array(zelle_knoten, dtype=float), 1.0))
        kanten = np.arange(0, 6.5 + 0.01, 0.5)
        zahl, _ = np.histogram(np.clip(lg, 0, 6.4999), bins=kanten)
        fig.add_trace(go.Bar(x=kanten[:-1] + 0.25, y=zahl, width=0.45, marker_color=C.COLOR_AUSSEN, name="40 eingefrorene Instanzen der Zelle"))
    lx = math.log10(max(knoten, 1))
    fig.add_vline(x=lx, line_color=C.COLOR_FENSTER, line_width=3, annotation_text=("≥ " if abgebrochen else "") + "diese Instanz", annotation_position="top")
    fig.add_vline(x=4, line_dash="dot", line_color="gray", annotation_text="10^4", annotation_position="bottom right")
    fig.update_layout(title=titel, **_LAYOUT)
    fig.update_xaxes(tickvals=_POTENZEN, ticktext=[_hoch(p) for p in _POTENZEN], range=[-0.1, 6.6])
    return _achsen(fig, "Knoten des einfachen B&B (Zehnerlogarithmus; ganz rechts: abgebrochen)", "Instanzen")


def fig_kipp(eintraege: list[dict], band_klassen: tuple[str, ...] = ()) -> go.Figure:
    """Median der Knoten gegen n je Klasse (Log-Skala); Abbruchanteil >= 0,5 = zensierter Median (hohles Zeichen); Linie bei 10^4."""
    fig = go.Figure()
    for e in eintraege:
        kl = e["klasse"]
        ns = e["n"]
        med = [max(z["median"], 1.0) for z in e["zellen"]]
        farbe = C.COLOR_KLASSE[kl]
        if kl in band_klassen:
            p10 = [max(z["p10"], 1.0) for z in e["zellen"]]
            p90 = [max(z["p90"], 1.0) for z in e["zellen"]]
            fig.add_trace(go.Scatter(x=ns + ns[::-1], y=p90 + p10[::-1], fill="toself", fillcolor=farbe, opacity=0.15, line=dict(width=0), hoverinfo="skip", showlegend=False))
        zensiert = [z["abbruch"] >= 0.5 for z in e["zellen"]]
        fig.add_trace(go.Scatter(
            x=ns, y=med, mode="lines+markers", name=C.KLASSEN_ANZEIGE[kl], line=dict(color=farbe),
            marker=dict(color=[("white" if zc else farbe) for zc in zensiert], line=dict(color=farbe, width=2), size=9),
            hovertemplate="n = %{x}<br>Median %{y:,.0f} Knoten<extra></extra>",
        ))
    fig.add_hline(y=_KIPP, line_dash="dot", line_color="gray", annotation_text="10^4 Knoten", annotation_position="bottom right")
    fig.update_layout(title="Median der Knoten des einfachen B&B je Klasse (hohl: mindestens die Hälfte abgebrochen, Median ist Untergrenze)", **_LAYOUT)
    fig.update_yaxes(range=[0, 6.3])
    fig.update_xaxes(tickvals=[20, 40, 60, 80, 100, 150])
    return _achsen(fig, "Gegenstände n", "Knoten (Median, logarithmisch)", y_log=True)


def fig_kern_kosten(orakel: float, suche: float, ende: float) -> go.Figure:
    """Kosten in DP-Zellen als Anteil der vollen DP (= 1)."""
    namen = ["Kern gratis bekannt (Orakel)", "Kernsuche, jede Runde neu", "Letzte Runde allein"]
    werte = [orakel, suche, ende]
    fig = go.Figure(go.Bar(x=namen, y=werte, marker_color=[C.COLOR_FENSTER, C.COLOR_KLASSE["stark"], C.COLOR_KLASSE["fast_stark"]], text=[f"{v:.2f}".replace(".", ",") for v in werte], textposition="outside"))
    fig.add_hline(y=1.0, line_dash="dash", line_color="gray", annotation_text="volle DP = 1", annotation_position="top left")
    fig.update_layout(title="Kosten in DP-Zellen, Anteil der vollen DP", showlegend=False, **{**_LAYOUT, "height": 340})
    fig.update_yaxes(range=[0, max(1.25, max(werte) * 1.2)])
    return _achsen(fig, "", "Anteil der vollen DP (Zellen)")


def fig_fenster(w, p, b: int, lo: int, hi: int, kern_a: int, kern_b: int) -> go.Figure:
    """Gegenstände in Effizienzreihenfolge: Effizienz p/w gegen Index; das Endfenster der Kernsuche ist hervorgehoben, der Kern des Optimums [a, b] schattiert."""
    n = len(w)
    eff = [pi / wi for pi, wi in zip(p, w)]
    innen = [lo <= i <= hi for i in range(n)]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=list(range(n)), y=eff, mode="markers", name="Gegenstand",
        marker=dict(color=[C.COLOR_FENSTER if k else C.COLOR_AUSSEN for k in innen], size=8),
        hovertemplate="Index %{x}<br>Effizienz %{y:.3f}<extra></extra>",
    ))
    if 0 <= b < n:
        fig.add_trace(go.Scatter(x=[b], y=[eff[b]], mode="markers", name="Bruchelement b", marker=dict(symbol="diamond", size=14, color="#e45756", line=dict(color="black", width=1))))
    if 0 <= kern_a <= kern_b < n:
        fig.add_vrect(x0=kern_a - 0.5, x1=kern_b + 0.5, fillcolor="#f58518", opacity=0.15, line_width=0, annotation_text="Kern des Optimums [a, b]", annotation_position="top left")
    fig.update_layout(title="Gegenstände nach Effizienz: Endfenster der Kernsuche (grün) und Kern des Optimums (orange)", **_LAYOUT)
    return _achsen(fig, "Rang nach Effizienz (0 = effizientester)", "Effizienz p/w")


def fig_kapazitaet(fs: list[int], knoten: list[int], zensiert: list[bool], titel: str) -> go.Figure:
    farbe = C.COLOR_LINIE
    fig = go.Figure(go.Scatter(
        x=fs, y=[max(k, 1) for k in knoten], mode="lines+markers", line=dict(color=farbe),
        marker=dict(color=["white" if z else farbe for z in zensiert], line=dict(color=farbe, width=2), size=9),
        hovertemplate="f = %{x} %<br>%{y:,.0f} Knoten<extra></extra>", name="Knoten",
    ))
    fig.update_layout(title=titel, showlegend=False, **_LAYOUT)
    fig.update_xaxes(tickvals=list(range(10, 91, 10)))
    return _achsen(fig, "Kapazität c in Prozent der Gewichtssumme", "Knoten (logarithmisch; hohl: abgebrochen)", y_log=True)


def fig_kap_median(eintraege: list[dict]) -> go.Figure:
    fig = go.Figure()
    for e in eintraege:
        zens = [a >= 0.5 for a in e["abbruch"]]
        farbe = C.COLOR_KLASSE[e["klasse"]]
        fig.add_trace(go.Scatter(
            x=e["f"], y=[max(m, 1) for m in e["median"]], mode="lines+markers", name=f"{C.KLASSEN_ANZEIGE[e['klasse']]}, n = {e['n']}",
            line=dict(color=farbe, dash="solid" if e["n"] == 60 else "dash"),
            marker=dict(color=["white" if z else farbe for z in zens], line=dict(color=farbe, width=2), size=8),
        ))
    fig.update_layout(title="Median der Knoten gegen die Kapazität (40 Instanzen je Punkt; hohl: mindestens die Hälfte abgebrochen)", **_LAYOUT)
    return _achsen(fig, "Kapazität c in Prozent der Gewichtssumme", "Knoten (Median, logarithmisch)", y_log=True)


def fig_dichte(eintraege: list[dict]) -> go.Figure:
    fig = go.Figure()
    palette = {20: "#4c78a8", 30: "#f58518", 40: "#e45756"}
    for e in eintraege:
        zs = e["zeilen"]
        zens = [z["abbruch"] >= 0.5 for z in zs]
        farbe = palette.get(e["n"], "#7f7f7f")
        fig.add_trace(go.Scatter(
            x=[z["d"] for z in zs], y=[max(z["median"], 1) for z in zs], mode="lines+markers", name=f"n = {e['n']}", line=dict(color=farbe),
            marker=dict(color=["white" if z else farbe for z in zens], line=dict(color=farbe, width=2), size=8),
        ))
    fig.add_hline(y=_KIPP, line_dash="dot", line_color="gray", annotation_text="10^4 Knoten", annotation_position="bottom right")
    fig.update_layout(title="Teilsumme: Median der Knoten gegen die Dichte d = n ÷ log₂ R (hohl: mindestens die Hälfte abgebrochen)", **_LAYOUT)
    fig.update_xaxes(tickvals=[0.8, 1, 1.25, 1.5, 2, 3, 4])
    return _achsen(fig, "Dichte d", "Knoten (Median, logarithmisch)", y_log=True)
