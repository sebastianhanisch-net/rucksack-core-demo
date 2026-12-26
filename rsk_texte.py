"""Texte, deren Zahlen aus den eingefrorenen Messdaten kommen (Kernbotschaft, Zählungen): die App, die README und tests/test_claims.py benutzen dieselben Zahlen.

Nichts hier ist handgeschrieben, was ein Befund ist: jede Zahl wird aus `daten/rsk_tabellen.json` gebildet; die Tests rechnen sie aus den Rohdaten (`daten/*.csv`) unabhängig nach.
"""

from __future__ import annotations

import math

import rsk_evaluation as E

VIER = ("schwach", "stark", "invers_stark", "fast_stark")
DREI = ("stark", "invers_stark", "fast_stark")


def kern_zahlen(tab: dict) -> dict:
    """Alle Zahlen der Kernbotschaft in einem Wörterbuch (Zähler und Nenner stehen dabei)."""
    z: dict = {}
    # Kippstelle je gekoppelter Klasse bei R = 1000, f = 50 % (Raster 20, 40 Instanzen je Zelle)
    kipp = {(e["klasse"], e["f"], e["R"]): e for e in tab["kipp"]}
    z["kippstelle_n"] = {}
    z["kipp_zellen"] = {}
    for kl in DREI:
        e = kipp[(kl, 50, 1000)]
        z["kippstelle_n"][kl] = e["n"][e["beob"]] if e["beob"] < len(e["n"]) else None
        # Zählung über alle Zellen (Klasse, f, R) ohne Zwillingszelle
        zellen = [x for x in tab["kipp"] if x["klasse"] == kl and not x["zwilling"]]
        stellen = [x["n"][x["beob"]] if x["beob"] < len(x["n"]) else None for x in zellen]  # Kippstelle je Zelle (None: kein Kipp bis 150)
        z["kipp_zellen"][kl] = {"gesamt": len(zellen), "stellen": stellen}
    alle = [s for kl in DREI for s in z["kipp_zellen"][kl]["stellen"]]
    z["kipp_zellen_gesamt"] = len(alle)
    z["kipp_zellen_je_n"] = {n: alle.count(n) for n in sorted({s for s in alle if s is not None})}
    z["kipp_zellen_ohne"] = alle.count(None)
    z["median_n60"] = {kl: kipp[(kl, 50, 1000)]["zellen"][kipp[(kl, 50, 1000)]["n"].index(60)]["median"] for kl in DREI}
    # schwach und unkorreliert: größter Zellenmedian über alle Zellen (n <= 150, alle R und f)
    z["max_median_leicht"] = max(s["median"] for e in tab["kipp"] if e["klasse"] in ("schwach", "unkorreliert") for s in e["zellen"])
    z["kein_kipp_leicht"] = {kl: [x["beob"] >= len(x["n"]) for x in tab["kipp"] if x["klasse"] == kl and not x["zwilling"]] for kl in ("unkorreliert", "schwach", "teilsumme")}
    # Kern
    kg = tab["kern_gebuendelt"]
    mm = [kg[kl][n]["median"] for kl in kg for n in kg[kl]]
    z["kern_m_min"], z["kern_m_max"] = min(mm), max(mm)
    z["kern_m_max_einzel"] = max(c["kern_m_max"] for c in tab["kern"])  # größter Fenster-Kern einer Einzelinstanz (schwach, n = 400)
    kern = [c for c in tab["kern"] if c["klasse"] in VIER]
    z["kern_zellen_vier"] = len(kern)
    z["kern_S_nichts"] = sum(c["S"][0] == "nichts" for c in kern)
    z["kern_E_nichts"] = sum(c["E"][0] == "nichts" for c in kern)
    z["kern_E_offen"] = sum(c["E"][0] == "offen" for c in kern)
    z["kern_E_spart"] = sum(c["E"][0] == "spart" for c in kern)
    z["kern_gesamt_je_klasse"] = {kl: {} for kl in tab["kern_gebuendelt"]}
    for c in tab["kern"]:
        d = z["kern_gesamt_je_klasse"][c["klasse"]]
        d[c["gesamt"]] = d.get(c["gesamt"], 0) + 1
    # Kosten der Suche (jede Runde neu) in den 32 Zellen der vier Klassen: Anteil der Instanzen über der vollen DP, Median der Kosten
    z["kern_S_anteil_min"] = min(c["S"][4] for c in kern)
    z["kern_S_median_min"], z["kern_S_median_max"] = min(c["S"][1] for c in kern), max(c["S"][1] for c in kern)
    z["kern_S_median_unter_1"] = sum(c["S"][1] < 1 for c in kern)
    # Streuung der Einzelinstanz: die drei gekoppelten Klassen zusammen (schwach 1 von 20 und unkorreliert 0 von 20 stehen daneben)
    a = sum(tab["streuung"][kl][0] for kl in DREI)
    g = sum(tab["streuung"][kl][1] for kl in DREI)
    z["streuung_a"], z["streuung_g"] = a, g
    z["streuung_schwach"], z["streuung_unkorreliert"] = tab["streuung"]["schwach"], tab["streuung"]["unkorreliert"]
    # HiGHS
    h = {(x["klasse"], x["n"]): x for x in tab["highs"]}
    z["highs"] = h
    return z


def runde_hundert_auf(x: float) -> int:
    return int(math.ceil(x / 100.0) * 100)


def kernbotschaft(z: dict) -> str:
    """Die Kernbotschaft der Demo (Markdown) mit Voraussetzungen und Gegenlage im selben Absatz."""
    h = z["highs"]
    hs, hi = h[("stark", 60)], h[("invers_stark", 60)]
    m60 = z["median_n60"]
    je_n = z["kipp_zellen_je_n"]
    kipp_verteilung = " und ".join(f"bei n = {n} in {k}" for n, k in je_n.items())
    return (
        "**Ob ein Rucksack für ein einfaches Branch-and-Bound (B&B: Dantzig-Schranke, ohne Kern und Schnitte) schwer wird, hängt stark daran, "
        "wie eng Wert und Gewicht gekoppelt sind; bei enger Kopplung wächst der Aufwand zusätzlich mit der Zahl der Gegenstände.** Bei „Wert = Gewicht + Konstante“ (stark, invers stark und fast stark korreliert) liegt der Median der Knoten bei n = 60 "
        f"(R = 1000, Kapazität 50 %) über 10^4 (stark {E.zahl(m60['stark'])}, invers stark {E.zahl(m60['invers_stark'])}, fast stark {E.zahl(m60['fast_stark'])}); "
        f"in den {z['kipp_zellen_gesamt']} gemessenen Zellen aus Wertebereich R und Kapazität kippt er {kipp_verteilung} Zellen (Kipp: Median mindestens 10^4 oder mindestens die Hälfte der Instanzen abgebrochen; "
        f"Raster 20 bis 150, 40 Instanzen je Zelle). Bei unabhängigen und schwach gekoppelten Werten bleibt der Median in allen gemessenen Zellen bis n = 150 unter {E.zahl(runde_hundert_auf(z['max_median_leicht']))}. "
        f"Der **Kern** (core), die Gegenstände, auf die es ankommt, ist im Median klein ({E.zahl(z['kern_m_min'])} bis {E.zahl(z['kern_m_max'])} Gegenstände bei n = 50 bis 400; bei schwach korrelierten Instanzen streut er stark, größter Wert einer Instanz {E.zahl(z['kern_m_max_einzel'])} bei n = 400), sein Beweis nicht: "
        f"Mit der einfachen Dantzig-Schranke und der Tabellen-DP spart die Kernsuche in schwach, stark, invers stark und fast stark in keiner der {z['kern_zellen_vier']} Zellen verlässlich, wenn jede Runde neu gerechnet wird "
        f"(in allen {z['kern_zellen_vier']} Zellen brauchen mindestens {E.zahl(100 * z['kern_S_anteil_min'] + 1e-9)} % der Instanzen mehr DP-Zellen als die volle DP; Median der Kosten {E.dezimal(z['kern_S_median_min'])} bis {E.dezimal(z['kern_S_median_max'])} der vollen DP); "
        f"ob eine inkrementelle Suche spart, ist in {z['kern_E_offen'] + z['kern_E_spart']} von {z['kern_zellen_vier']} Zellen offen (in {z['kern_E_offen']} bleibt auch die letzte Runde allein unentschieden, "
        f"in {z['kern_E_spart']} spart sie zwar, ist aber nur eine Untergrenze). "
        "**Gegenlage:** Das gilt für Verteilungen und dieses Verfahren. Bei den gekoppelten Klassen streut eine Einzelinstanz um Größenordnungen "
        f"(p90 ÷ p10 mindestens 100 in {z['streuung_a']} von {z['streuung_g']} Zellen mit n ≥ 60; schwach {z['streuung_schwach'][0]} von {z['streuung_schwach'][1]}, unkorreliert {z['streuung_unkorreliert'][0]} von {z['streuung_unkorreliert'][1]}), HiGHS löst stark korrelierte Instanzen (n = 60 und 100) im Median mit {E.zahl(hs['median'])} Knoten "
        f"({hs['m']} Instanzen je Zelle), invers stark korrelierte nicht (Median {E.zahl(hi['median'])} Knoten bei n = 60), und Kernsuchen mit Zustandslisten sind nicht gemessen."
    )
