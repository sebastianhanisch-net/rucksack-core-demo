"""Wo wird der Rucksack schwer? Instanzklassen und der Kern (core) - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Vier Experimente (Einzelinstanz live, Kippkurve eingefroren, Kern live und eingefroren, Kapazität live und eingefroren) und zwei Absatz-Reiter
(Teilsumme nach Dichte, Jeroslow-Parität). Aufbau und Regeln: DEMO-PLAYBOOK §2.

Lauffähig mit: streamlit run app.py
"""

import time

import numpy as np
import streamlit as st

import rsk_algorithm as A
import rsk_beispiel as B
import rsk_constants as C
import rsk_daten as D
import rsk_evaluation as E
import rsk_formeln as F
import rsk_jeroslow as J
import rsk_texte as T
import rsk_visualization as V
from rsk_layout import dunkles_design, kopf_css
from rsk_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from rsk_scenario import Settings, effektives_R, erzeuge

st.set_page_config(page_title="Wo wird der Rucksack schwer? Instanzklassen und der Kern (core) – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _analyse(s: Settings):
    return A.analysiere(s)


@st.cache_data(show_spinner=False)
def _kern_satz(s: Settings):
    return A.kern_satz(s)


@st.cache_data(show_spinner=False)
def _kern_instanz(s: Settings):
    return A.kern_an_instanz(erzeuge(s))


@st.cache_data(show_spinner=False)
def _kap_kurve(s: Settings):
    return A.kapazitaets_kurve(s)


@st.cache_data(show_spinner=False)
def _beispiele():
    return B.beispiel_a(), B.beispiel_c(), B.beispiel_t()


@st.cache_data(show_spinner=False)
def _jeroslow(n: int):
    return J.jeroslow_bb(n)


@st.cache_data(show_spinner=False)
def _tabellen():
    return D.tabellen()


@st.cache_data(show_spinner=False)
def _zahlen():
    return T.kern_zahlen(D.tabellen())


def _melde(art: str, text: str) -> None:
    getattr(st, art)(text)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in rsk_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Wo wird der Rucksack schwer? Instanzklassen und der Kern (core)")

tab = _tabellen()
zz = _zahlen()

st.markdown(
    """
Der **0/1-Rucksack** (knapsack): aus Gegenständen mit Gewicht und Wert die Auswahl mit dem größten Gesamtwert wählen, die in den Rucksack passt. Die Demo fragt zwei Dinge. **Erstens:** Wann wird die Aufgabe für ein *einfaches* Branch-and-Bound
(B&B, Verzweigen und Abschneiden) schwer? **Zweitens:** Der **Kern** (core), die wenigen Gegenstände, auf die es beim Optimum ankommt, ist im Median klein. Heißt das, dass ihn eine Suche billig findet? Alle Instanzen sind erfunden (Zufallsinstanzen sechs verschiedener Klassen).
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/rucksack-klassen-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Die Demo fragt, wann eine Packliste für ein **einfaches Suchverfahren** schwer wird: Aus Gegenständen mit Gewicht und Wert soll die wertvollste Auswahl gewählt werden, die in den Rucksack passt. Gezählt werden die geprüften Teilprobleme, die **Knoten**, nicht Sekunden.

Ist der Wert das Gewicht plus ein fester Aufschlag (oder fast), wächst der Aufwand in der Messung stark, bei unabhängigen Werten bleibt er klein. Die Gegenstände, auf die es am Ende ankommt, bilden den **Kern**. Er ist im Median klein, doch seine Suche spart bei gekoppelten Listen nicht verlässlich, wenn jede Runde neu gerechnet wird. Bei der Teilsumme spart sie.

Alle Aufgaben sind erfundene Zufallsaufgaben aus sechs Klassen. „Schwer“ gilt für ein Paar aus Verfahren und Klasse: Ein fertiges Optimierungsprogramm löste zehn stark gekoppelte Listen im Median mit einem Knoten; seine Knoten sind nicht die des einfachen Verfahrens.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/rucksack-klassen-erklaert.html)
        """
    )
# erklaerseite:einfach:end
_melde("info", T.kernbotschaft(zz))
st.markdown("Weiter unten: vier Experimente, zwei Reiter (Teilsumme, Jeroslow), **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.")

with st.expander("So funktioniert die Demo (mit einem Beispiel zum Nachrechnen)", expanded=True):
    bsp_a, bsp_c, (t_unerreichbar, t_erreichbar) = _beispiele()
    st.markdown(
        """
1. **Instanzklassen:** Die Klasse bestimmt, wie Wert $p$ und Gewicht $w$ zusammenhängen: unabhängig (unkorreliert), grob gleich (schwach), $p = w + $ Konstante (stark), $w = p + $ Konstante (invers stark), $p = w + $ Konstante mit kleinem Zufall (fast stark) oder $p = w$ (Teilsumme).
2. **Einfaches B&B:** Die Gegenstände werden nach Wert je Gewicht sortiert und der Reihe nach „genommen“ oder „weggelassen“. Die **Dantzig-Schranke** (der Wert, wenn man den letzten Gegenstand teilen dürfte) schneidet Zweige ab, die den besten bekannten Wert nicht übertreffen können. Gezählt werden die geprüften Teilprobleme, die **Knoten**.
3. **Tabellen-DP** (dynamische Programmierung): füllt für jeden Gegenstand und jede Kapazität eine Zelle, also $n \\cdot (c + 1)$ Zellen. Sie dient hier als Prüfer und als Maßstab für die Kernsuche.
4. **Kern (core):** zwei Maße (das *Fenster* um das Bruchelement und der *Kern eines Optimums*), siehe das Beispiel. Die **Kernsuche** löst wachsende Fenster und muss beweisen, dass außerhalb nichts besser ist.
        """
    )
    st.markdown(
        f"**Beispiel A** (stark korreliert, $n = 8$, $p = w + 10$, Kapazität $c = {bsp_a.c}$ = Hälfte der Gewichtssumme): Gewichte {', '.join(map(str, B.W_A))}. "
        f"Nach Effizienz sortiert ist das **Bruchelement** der Gegenstand mit Rang {bsp_a.b} (von 0 an gezählt). Die Rundungslösung hat den Wert {E.zahl(bsp_a.rundung)}, die **Dantzig-Schranke** ist {E.zahl(bsp_a.U)}, das **Optimum** ist {E.zahl(bsp_a.opt)}. "
        f"Das einfache B&B braucht {E.zahl(bsp_a.knoten)} Knoten, die DP {E.zahl(bsp_a.zellen)} Zellen ({len(bsp_a.w)} · {bsp_a.c + 1}). "
        f"Der **Fenster-Kern** hat $m^* = {bsp_a.kern.kern_m}$ Gegenstände, der **Kern des Optimums** ist [{bsp_a.kern_a}, {bsp_a.kern_b}] (Rang der ersten Null bis Rang der letzten Eins): zwei verschiedene Maße. "
        f"Die Kernsuche kommt hier schon in der ersten Runde zum Ziel (Fenster $k = 2$, {E.zahl(bsp_a.kern.suche)} Zellen gegen {E.zahl(bsp_a.zellen)}); bei acht Gegenständen deckt das Fenster {bsp_a.kern.fenster_end} davon ab, das erklärt die Begriffe und sagt nichts über Kosten bei großen $n$."
    )
    st.markdown(
        f"**Beispiel C** (Gewichte {', '.join(map(str, B.W_C))}, $p = w + 10$, $c = {B.C_C}$): das Optimum {bsp_c.opt} wird von mehr als einer Auswahl erreicht, "
        f"die Kerne dieser Optima sind {' und '.join(f'[{a}, {b}]' for a, b in bsp_c.kerne)}: **die Größe des Kerns hängt vom gewählten Optimum ab**, der Fenster-Kern $m^* = {bsp_c.kern_m}$ nicht."
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Instanz**")
    klasse = st.selectbox(
        "Klasse", C.KLASSEN, format_func=lambda k: C.KLASSEN_ANZEIGE[k], key="klasse_select",
        help="Wie Wert und Gewicht zusammenhängen. „Fast stark“ gibt es erst ab R = 1000 (darunter ist es dieselbe Verteilung wie „stark“).",
    )
    n = st.slider("Gegenstände n", *bounds("n_slider"), key="n_slider", help="Wie viele Gegenstände zur Wahl stehen.")
    R = st.select_slider("Wertebereich R", options=list(C.R_WERTE), key="r_select", help="Gewichte liegen in 1 bis R, bei „invers stark“ in d + 1 bis R + d mit d = ⌊R/10⌋.")
    f = st.slider("Kapazität in % der Gewichtssumme", *bounds("f_slider"), step=C.F_SCHRITT, key="f_slider", help="c = ⌊Anteil · Summe aller Gewichte⌋.")
    seed = st.number_input("Zufalls-Seed der Instanz", *bounds("seed_input"), key="seed_input", step=1, help="Derselbe Zufalls-Seed gibt dieselbe Instanz.")
    st.button("🎲 Neue Instanz generieren", width="stretch", on_click=randomize_seed)

sync_query_params({"klasse_select": klasse, "n_slider": int(n), "r_select": int(R), "f_slider": int(f), "seed_input": int(seed)})

settings = Settings(klasse, int(n), int(R), int(f), int(seed))
R_eff = effektives_R(klasse, int(R))
if R_eff != int(R):
    st.warning(f"„Fast stark korreliert“ gibt es erst ab R = {C.R_WERTE[1]}: bei R = {int(R)} wäre sie dieselbe Verteilung wie „stark“. Gerechnet wird mit R = {R_eff}.")

# --- Experiment 1: eine Instanz --------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Experiment 1: Wie schwer ist diese Instanz für das einfache B&B?")
t0 = time.perf_counter()
with st.spinner("Rechne das einfache B&B (bis zu 1 000 000 Knoten) und die DP …"):
    a = _analyse(settings)
if not a.geprueft:
    st.error("Interne Prüfung fehlgeschlagen: der Wert des B&B weicht vom DP-Optimum ab.")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Knoten des einfachen B&B", ("mindestens " if a.bb.abgebrochen else "") + E.zahl(min(a.bb.knoten, E.KNOTENGRENZE)), help="Geprüfte Teilprobleme; bei Abbruch nach 1 000 000 eine Untergrenze.")
m2.metric("Zellen der DP", E.zahl(a.zellen), help="n · (c + 1): dieselbe Formel in jeder Klasse.")
m3.metric("Optimum (DP)", E.zahl(a.opt), help="Wert der besten Auswahl, von der DP bewiesen.")
m4.metric("Dantzig-Schranke U", E.zahl(a.U), help="Obere Schranke des B&B an der Wurzel.")
st.caption(
    f"n = {len(a.inst.w)}, Kapazität c = {E.zahl(a.inst.c)}, Bruchelement: Rang {a.b} (von 0 an), Rundungslösung {E.zahl(a.rundung)}. "
    "**Knoten und Zellen sind verschiedene Einheiten und stehen nie im Verhältnis.**"
)
_melde(*E.verdikt_instanz(a.bb.knoten, a.bb.abgebrochen))
frozen = D.zelle(klasse, int(f), R_eff, int(n))
if frozen is not None:
    kn = [x[0] for x in frozen]
    ab = [x[1] for x in frozen]
    q = np.quantile(kn, [0.25, 0.5, 0.75])
    anteil = E.lage_in_zelle(a.bb.knoten, kn)
    st.markdown(
        f"**Lage in der eingefrorenen Zelle** (gleiche Klasse, n, R und Kapazität; {len(kn)} gemessene Instanzen mit anderen Zufalls-Seeds): "
        f"{E.dezimal(100 * anteil, 1)} % davon brauchen weniger Knoten als diese Instanz. Median der Zelle {E.zahl(q[1])} Knoten, Viertelspanne {E.zahl(q[0])} bis {E.zahl(q[2])}, "
        f"{sum(ab)} von {len(ab)} abgebrochen."
    )
    st.plotly_chart(V.fig_verteilung(kn, a.bb.knoten, a.bb.abgebrochen, "Eingefrorene Zelle und diese Instanz"), width="stretch", key="verteilung_chart")
else:
    st.caption("Für diese Kombination aus n, R und Kapazität gibt es keine eingefrorene Zelle (gemessen: n = 20, 40, 60, 80, 100, 150; Kapazität 25, 50, 75 %).")
    st.plotly_chart(V.fig_verteilung(None, a.bb.knoten, a.bb.abgebrochen, "Diese Instanz (keine eingefrorene Zelle)"), width="stretch", key="verteilung_chart")
st.caption(f"Rechenzeit dieses Laufs im Browser-Server: {E.dezimal(time.perf_counter() - t0, 1)} s (Richtwert, hängt von Rechner und Last ab).")

st.markdown("---")

# --- Experiment 2: Kippkurve (eingefroren) -----------------------------------------------------------------------------------------------------

st.markdown("## 📈 Experiment 2: Wo kippt es? (eingefrorene Messung)")
st.markdown(
    "Je Klasse und n wurden 40 Instanzen gemessen (Zufalls-Seeds 510000 ff.). Gezeigt wird der **Median** der Knoten (Linie), für die gewählte Klasse zusätzlich das Band vom 10. bis 90. Perzentil. "
    "„Kippt“ heißt hier: Median mindestens 10^4 Knoten oder mindestens die Hälfte der Instanzen abgebrochen."
)
cf, cr = st.columns(2)
f_kipp = cf.radio("Kapazität der Zelle", [25, 50, 75], index=1, horizontal=True, key="f_kipp", format_func=lambda v: f"{v} %")
r_kipp = cr.radio("Wertebereich R der Zelle", list(C.R_WERTE), index=1, horizontal=True, key="r_kipp")
eintraege = [e for e in tab["kipp"] if e["f"] == f_kipp and e["R"] == r_kipp and not e["zwilling"]]
if r_kipp < C.R_WERTE[1]:
    st.caption("„Fast stark“ fehlt bei R = 100: dort ist sie dieselbe Verteilung wie „stark“.")
st.plotly_chart(V.fig_kipp(eintraege, band_klassen=(klasse,)), width="stretch", key="kipp_chart")
zeilen = []
for e in eintraege:
    zeilen.append({"Klasse": C.KLASSEN_ANZEIGE[e["klasse"]], "Kippstelle (80-%-Bootstrap-Intervall, Raster 20 bis 150)": e["text"].replace("**", "")})
st.dataframe(zeilen, hide_index=True, width="stretch")
st.caption(
    "Die Zeilen stehen in fester Reihenfolge, nicht nach Härte: Die Mediane zweier Reihen aus je 40 Instanzen derselben Verteilung unterscheiden sich um bis zum "
    f"{E.dezimal(tab['rauschen']['max_zwilling'], 1)}-fachen (Zwillingszellen) und in der Wiederholung bis zum {E.dezimal(tab['rauschen']['max_replik'], 1)}-fachen. Eine Rangfolge der gekoppelten Klassen ist darum nicht belegt."
)
st.markdown("**Einzelinstanz und andere Löser (Gegenlage):**")
st.markdown(
    f"* Bei den gekoppelten Klassen streut eine Einzelinstanz um Größenordnungen: p90 ÷ p10 mindestens 100 in {zz['streuung_a']} von {zz['streuung_g']} Zellen mit n ≥ 60 (stark {tab['streuung']['stark'][0]} von {tab['streuung']['stark'][1]}, invers stark {tab['streuung']['invers_stark'][0]} von {tab['streuung']['invers_stark'][1]}, "
    f"fast stark {tab['streuung']['fast_stark'][0]} von {tab['streuung']['fast_stark'][1]}; bei Abbruch Untergrenze); "
    f"schwach {tab['streuung']['schwach'][0]} von {tab['streuung']['schwach'][1]}, unkorreliert {tab['streuung']['unkorreliert'][0]} von {tab['streuung']['unkorreliert'][1]}.\n"
    "* HiGHS (ein anderer Löser) zählt anders (andere Einheit, mit Presolve und Schnitten): " + "; ".join(
        f"{C.KLASSEN_ANZEIGE[h['klasse']]}, n = {h['n']}: Median {E.zahl(h['median'])} Knoten, {h['nicht_optimal']} von {h['m']} nicht bewiesen" for h in tab["highs"]
    ) + " (R = 1000, Kapazität 50 %, 5 Sekunden Grenze; die Werte hängen von Zeitlimit und Rechner ab). Diese Knoten sind mit denen des einfachen B&B nicht vergleichbar."
)
rp = tab["replik"]
st.caption(
    "Wiederholung mit neuen Zufalls-Seeds (R = 1000, Kapazität 50 %): Kippstelle je Klasse (Rasterindex 0 = n 20) stark "
    f"{rp['stark']['orig'][0]} → {rp['stark']['replik'][0]}, invers stark {rp['invers_stark']['orig'][0]} → {rp['invers_stark']['replik'][0]}, fast stark {rp['fast_stark']['orig'][0]} → {rp['fast_stark']['replik'][0]} (Original → Wiederholung)."
)

st.markdown("---")

# --- Experiment 3: Kern ------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🔎 Experiment 3: Der Kern ist im Median klein – ist seine Suche billig?")
st.markdown(
    "Die Kernsuche löst die Fenster $k = 2, 4, 8, \\dots$ um das Bruchelement und beweist mit der Dantzig-Schranke, dass außerhalb nichts besser ist. Gemessen wird in **DP-Zellen als Anteil der vollen DP** (Voll = 1): "
    "**Orakel** (der Kern wäre gratis bekannt), **Suche** (jede Runde neu gerechnet) und **letzte Runde** (eine Untergrenze für jede inkrementelle Tabellen-DP)."
)
live_kern = int(n) <= C.KERN_LIVE_N_MAX and R_eff <= C.KERN_LIVE_R_MAX
if live_kern:
    with st.spinner("Kernsuche an 15 Instanzen …"):
        ks = _kern_satz(settings)
    if not ks.geprueft:
        st.error("Interne Prüfung fehlgeschlagen: die Kernsuche hat das DP-Optimum verfehlt.")
    if ks.verdikt is None:
        st.info("In alle 15 Instanzen passt jeder Gegenstand in den Rucksack: es gibt kein Bruchelement und nichts zu suchen. Kapazität verkleinern.")
    else:
        _melde(ks.verdikt.art, ks.verdikt.text + f" Live gerechnet: Instanzen 0 bis 14 des Zufalls-Seeds {int(seed)}; weitere Voraussetzungen siehe eingefrorene Zellen unten.")
        mediane = [float(np.median(v)) for v in ([z.orakel / z.voll for z in ks.zeilen], [z.suche / z.voll for z in ks.zeilen], [z.ende / z.voll for z in ks.zeilen])]
        c1, c2 = st.columns([1, 1])
        with c1:
            st.plotly_chart(V.fig_kern_kosten(*mediane), width="stretch", key="kern_kosten_chart")
        with c2:
            ki = _kern_instanz(settings)
            if ki.messung is not None:
                inst0 = erzeuge(settings)
                b0 = ki.messung.b
                k0 = ki.messung.kern_k
                st.plotly_chart(V.fig_fenster(inst0.w, inst0.p, b0, max(0, b0 - k0), min(len(inst0.w) - 1, b0 + k0), ki.kern_a, ki.kern_b), width="stretch", key="kern_fenster_chart")
                st.caption(
                    f"Instanz 0: Fenster-Kern $m^* = {ki.messung.kern_m}$ von {len(inst0.w)} Gegenständen; Kern des Optimums [{ki.kern_a}, {ki.kern_b}]; "
                    f"Kernsuche: {ki.messung.runden} Runde(n), Endfenster {ki.messung.fenster_end} Gegenstände."
                )
        st.caption("Mediane über die Instanzen mit Bruchelement (Balken). Fenster-Kern und Kern des Optimums sind zwei verschiedene Maße.")
else:
    st.info(
        f"Live nur bis n = {C.KERN_LIVE_N_MAX} und R = {C.KERN_LIVE_R_MAX} (15 Instanzen je Klick, höchstens 10 Sekunden). Für n = {int(n)}, R = {R_eff} zeigt die eingefrorene Tabelle unten, wenn sie die Zelle enthält."
    )
kern_zellen = [c for c in tab["kern"] if c["klasse"] == klasse]
st.markdown(f"**Eingefrorene Zellen, Klasse „{C.KLASSEN_ANZEIGE[klasse]}“** (je Zelle 30 Instanzen: 15 Original, 15 Wiederholung mit anderen Zufalls-Seeds; Kosten als Anteil der vollen DP):")
st.dataframe(
    [
        {
            "R": c["R"], "n": c["n"], "Gesamtverdikt": c["gesamt"],
            "Suche (Median)": E.dezimal(c["S"][1]), "Suche, Intervall": f"{E.dezimal(c['S'][2])} bis {E.dezimal(c['S'][3])}", "Anteil Suche über 1": E.dezimal(c["S"][4]),
            "Letzte Runde (Median)": E.dezimal(c["E"][1]), "Orakel (Median)": E.dezimal(c["orakel_median"], 3), "Fenster-Kern m* (Median)": E.zahl(c["kern_m_median"]),
        }
        for c in kern_zellen
    ],
    hide_index=True, width="stretch",
)
st.caption(
    "Aussagen gelten für die **einfache Dantzig-Schranke und die Tabellen-DP**; Minknap und Combo (Zustandslisten) sind nicht gemessen. "
    f"Zwei unabhängige Zufalls-Seed-Sätze ergeben dasselbe Suche-Verdikt in {tab['kern_s_gleich_orig_replik']} von 48 Zellen: das ist unter der vorab festgelegten Schwelle von 44, die Verdikte nahe der Grenze sind nicht bestätigt."
)

st.markdown("---")

# --- Experiment 4: Kapazität -------------------------------------------------------------------------------------------------------------------

st.markdown("## ⚖️ Experiment 4: Was macht die Kapazität?")
st.markdown("Dieselben Gegenstände, die Kapazität von 10 bis 90 % der Gewichtssumme in Schritten von 5 %. Ob eine größere Kapazität die Knotenzahl steigen lässt, wird nur für die gemessenen Fälle gesagt.")
if int(n) <= C.KAP_LIVE_N_MAX:
    with st.spinner("Rechne 17 Kapazitätsstufen mit B&B und DP …"):
        stufen, ok = _kap_kurve(settings)
    if not ok:
        st.error("Interne Prüfung fehlgeschlagen: ein B&B-Wert weicht vom DP-Optimum ab.")
    kennung, text = E.verdikt_kapazitaet([s.knoten for s in stufen], [s.abgebrochen for s in stufen])
    st.plotly_chart(V.fig_kapazitaet([s.f for s in stufen], [s.knoten for s in stufen], [s.abgebrochen for s in stufen], "Knoten gegen Kapazität (diese Instanz)"), width="stretch", key="kap_live_chart")
    _melde("info", text)
else:
    st.info(f"Live nur bis n = {C.KAP_LIVE_N_MAX} (17 B&B-Läufe je Klick). Darüber zeigen die eingefrorenen Mediane unten die gemessenen Fälle.")
kz = tab["kapazitaet_median"]
st.plotly_chart(V.fig_kap_median(kz), width="stretch", key="kap_median_chart")
for e in kz:
    gewertet = []
    for fv, ab in zip(e["f"], e["abbruch"]):
        if ab >= 0.5:
            break
        gewertet.append(fv)
    if len(gewertet) == len(e["f"]):
        bis = f"gewertet: alle Stufen {e['f'][0]} bis {e['f'][-1]} %"
    elif len(gewertet) <= 1:
        bis = "gewertet: höchstens eine Stufe (schon danach mindestens die Hälfte der Instanzen abgebrochen)"
    else:
        bis = f"gewertet: Kapazität {gewertet[0]} bis {gewertet[-1]} % (danach mindestens die Hälfte abgebrochen)"
    st.markdown(f"* **{C.KLASSEN_ANZEIGE[e['klasse']]}, n = {e['n']}:** {e['text']} ({bis}; je Stufe 40 Instanzen, Mediane)")
fe = {x["klasse"]: x for x in tab["kapazitaet_fest"]}["stark"]
st.caption(
    f"Eine feste stark korrelierte Instanz (n = 50, R = 1000, Kapazität von 5 bis 95 % in {fe['schritte']} Schritten zu je 0,5 %; {fe['abgebrochen']} Schritte abgebrochen): Minimum {E.zahl(fe['min'])} Knoten bei {E.dezimal(fe['min_f'], 1)} %, "
    f"Maximum {'mindestens ' if fe['max'] > E.KNOTENGRENZE else ''}{E.zahl(min(fe['max'], E.KNOTENGRENZE))} Knoten bei {E.dezimal(fe['max_f'], 1)} %; von {fe['schritte'] - 1} Übergängen zum nächsten Schritt "
    f"{fe['steigend']} steigend, {fe['fallend']} fallend, {fe['gleich']} gleich."
)

st.markdown("---")

# --- Reiter ------------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🗂️ Zwei Sonderfälle")
tab_ts, tab_j = st.tabs(["Teilsumme nach Dichte", "Jeroslow-Parität"])
with tab_ts:
    st.markdown(
        "**Teilsumme** ist der Sonderfall Wert = Gewicht. Hier zählt die **Dichte** $d = n / \\log_2 R$ (je kleiner d, desto seltener trifft eine Auswahl die Zielsumme). Ziel ist die halbe Gewichtssumme (nicht gepflanzt), "
        "20 Instanzen je Zelle; „schwer für dieses B&B“ heißt wieder: Median mindestens 10^4 oder mindestens die Hälfte abgebrochen."
    )
    st.plotly_chart(V.fig_dichte(tab["dichte"]), width="stretch", key="dichte_chart")
    for e in tab["dichte"]:
        st.markdown(f"* n = {e['n']}: {e['satz']}.")
    st.markdown(
        f"**Beispiel T** (Gewichte {', '.join(map(str, B.W_T))}, alle durch 6 teilbar, Summe {sum(B.W_T)}): Ziel {t_unerreichbar.ziel} ist nicht erreichbar (beste Summe {t_unerreichbar.beste_summe}), das B&B braucht {E.zahl(t_unerreichbar.knoten)} Knoten; "
        f"Ziel {t_erreichbar.ziel} wird erreicht und braucht {E.zahl(t_erreichbar.knoten)} Knoten."
    )
with tab_j:
    st.markdown(
        "**Jeroslow-Parität:** $2x_1 + \\dots + 2x_n = n$ mit ungeradem $n$ hat keine Lösung (links gerade, rechts ungerade). Das einfache B&B ohne Presolve (Tiefensuche, LP-Schranke) beweist das erst nach sehr vielen Knoten. "
        "Das zeigt die Grenze **dieses** einfachen Verfahrens, keine Eigenschaft moderner Löser."
    )
    nj = st.select_slider("n (ungerade)", options=list(range(3, C.JEROSLOW_N_MAX + 1, 2)), value=9, key="n_jeroslow")
    jr = _jeroslow(int(nj))
    st.metric("LP-zulässige Knoten", E.zahl(jr.lp_zulaessig), help="C(n+1, (n+1)/2) − 1")
    st.markdown(E.verdikt_jeroslow(int(nj), jr.lp_zulaessig, jr.ausgewertet))
    jh = tab["jeroslow_highs"]
    ns = sorted({x["n"] for x in jh})
    teile = []
    for pre in ("an", "aus"):
        zs = [x for x in jh if x["presolve"] == pre]
        teile.append(
            f"mit Presolve „{pre}“: {sum(x['infeasible'] for x in zs)} von {sum(x['laeufe'] for x in zs)} Läufen „unzulässig“, "
            f"{min(x['knoten_min'] for x in zs)} bis {max(x['knoten_max'] for x in zs)} Knoten"
        )
    st.markdown(f"**HiGHS** (eingefroren, n = {', '.join(map(str, ns))}, je n fünf Läufe): " + "; ".join(teile) + ". Warum, ist nicht untersucht.")

st.markdown("---")

# --- Grenzen -----------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(F.annahmen_markdown(zz))

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/rucksack-klassen-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind Gewichte $w_i$, Werte $p_i$ und eine Kapazität $c$; gesucht ist die Auswahl $x$ mit dem größten Gesamtwert, deren Gesamtgewicht $c$ nicht übersteigt. Die Formeln beschreiben die Schranke, die Tabellenrechnung und zwei Maße für den Kern.

| Symbol | Bedeutung |
|---|---|
| $w_i$, $p_i$ | Gewicht und Wert des Gegenstands $i$ (ganze Zahlen) |
| $c$ | Kapazität des Rucksacks |
| $x_i \in \{0,1\}$ | 1, wenn der Gegenstand $i$ mitgenommen wird, sonst 0 |
| $p_i / w_i$ | Effizienz, nach der die Gegenstände absteigend sortiert werden |
| $b$ | Bruchelement: erster Gegenstand, der in der gierigen Füllung nicht mehr passt |
| $U$ | Dantzig-Schranke: abgerundeter Wert der linearen Relaxation |
| $v_i(\gamma)$, $\gamma$ | bester Wert der Gegenstände $1, \dots, i$ bei Kapazität $\gamma$ (Tabellen-DP) |
| $F_k$, $k$ | Fenster $\{b-k, \dots, b+k\}$ um das Bruchelement mit Halbbreite $k$ |
| $m^*$ | Fenster-Kern: Zahl der Gegenstände im kleinsten Fenster, dessen Optimum dem Gesamtoptimum gleicht |
| $x^*$, $a$, $b'$ | ein Optimum und die Grenzen $[a, b']$ seines Kerns |
| $n$ | Zahl der Gegenstände |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/rucksack-klassen-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(F.FORMELN_MARKDOWN)
    st.markdown(F.LITERATUR_MARKDOWN)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
