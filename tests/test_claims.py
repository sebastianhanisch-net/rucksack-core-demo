"""Claims-Tests (DEMO-PLAYBOOK §11a): jede Zahl der App und der README wird hier aus den Rohdaten (`daten/*.csv`) mit numpy NEU gezählt, mit k von m und Bedingung,
und gegen `daten/rsk_tabellen.json` (aus der die App ihre Texte baut) gehalten; zu jeder Absolutaussage steht eine Gegenprobe.

Ausnahme: Verdikte (Bootstrap mit der Zufallsquelle der Demo) rechnet `rsk_evaluation` – sie sind in tests/test_verdicts.py an Grenzfällen geprüft, hier werden nur ihre Zähler (Median, Anteil über 1) neu berechnet.
Messdaten sind exakte Ganzzahlen (Knoten, Zellen): der Vergleich ist exakt; nur die HiGHS-Zeilen sind Messungen eines Fremdlösers (eingefroren, nicht neu gerechnet)."""

import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pytest

import rsk_algorithm as A
import rsk_beispiel as B
import rsk_constants as C
import rsk_daten as D
import rsk_evaluation as E
import rsk_formeln as F
import rsk_jeroslow as J
import rsk_texte as T
from rsk_scenario import Settings, effektives_R

ROOT = Path(__file__).resolve().parent.parent
GRENZE = 1_000_001
RASTER = [20, 40, 60, 80, 100, 150]
GEKOPPELT = ("stark", "invers_stark", "fast_stark")


@pytest.fixture(scope="module")
def tab():
    return D.tabellen()


@pytest.fixture(scope="module")
def z(tab):
    return T.kern_zahlen(tab)


def _zellen():
    """{(Klasse, f, R, n): (Knoten-Array, Abbruch-Array)} aus allen drei Klassen-Dateien, Zufalls-Seeds 510000 ff."""
    out = defaultdict(lambda: ([], []))
    for name in ("klassen_f50", "klassen_f25_75"):
        for r in D.zeilen(name):
            k = (r["klasse"], r["f_pct"], r["R"], r["n"])
            out[k][0].append(r["knoten"])
            out[k][1].append(r["abgebrochen"])
    return {k: (np.array(a), np.array(b)) for k, (a, b) in out.items()}


def _kippt(zelle):
    kn, ab = zelle
    return np.median(kn) >= 10_000 or ab.mean() >= 0.5


def _kippstelle(zellen, kl, f, R):
    for n in RASTER:
        if _kippt(zellen[(kl, f, R, n)]):
            return n
    return None


@pytest.fixture(scope="module")
def zellen():
    return _zellen()


# ------------------------------------------------------------------------------------------------------------ Kippstellen, Streuung, Rauschen
def test_kippstellen_14_zellen_10_bei_n_60_und_4_bei_n_80(zellen, z):
    stellen = []
    for kl in GEKOPPELT:
        for (f, R) in {(50, 100), (50, 1000), (50, 10000), (25, 1000), (75, 1000)}:
            if kl == "fast_stark" and R == 100:
                continue
            stellen.append(_kippstelle(zellen, kl, f, R))
    assert len(stellen) == 14 and Counter(stellen) == {60: 10, 80: 4}
    assert z["kipp_zellen_gesamt"] == 14 and z["kipp_zellen_je_n"] == {60: 10, 80: 4} and z["kipp_zellen_ohne"] == 0
    je_klasse = {kl: Counter(s for s in z["kipp_zellen"][kl]["stellen"]) for kl in GEKOPPELT}
    assert je_klasse == {"stark": {60: 5}, "invers_stark": {60: 2, 80: 3}, "fast_stark": {60: 3, 80: 1}}


def test_median_bei_n_60_ueber_zehntausend_in_den_drei_gekoppelten_klassen(zellen, z):
    for kl in GEKOPPELT:
        m = float(np.median(zellen[(kl, 50, 1000, 60)][0]))
        assert m >= 10_000 and m == z["median_n60"][kl]
    assert [round(z["median_n60"][kl]) for kl in GEKOPPELT] == [33853, 15109, 34108]


def test_leichte_klassen_bleiben_in_allen_zellen_unter_2300_und_kippen_nie(zellen, z):
    for kl in ("unkorreliert", "schwach", "teilsumme"):
        alle = [(f, R) for (k, f, R, n) in zellen if k == kl and n == 20]
        assert len(alle) == 5
        for f, R in alle:
            assert _kippstelle(zellen, kl, f, R) is None, (kl, f, R)
    groesster = max(float(np.median(zellen[(kl, f, R, n)][0])) for kl in ("unkorreliert", "schwach") for (k, f, R, n) in zellen if k == kl)
    assert groesster == z["max_median_leicht"] == 2221.5 and groesster < 2300
    # Gegenprobe: die Teilsumme-Zelle R = 10^4 hat bei n = 20 und 40 einen Median über 1 000 (Dichte hier klein), kippt aber nicht
    assert float(np.median(zellen[("teilsumme", 50, 10000, 20)][0])) > 1000


def test_einzelinstanz_streut_in_den_gekoppelten_klassen_in_50_von_56_zellen(zellen, tab, z):
    zaehl = {}
    for kl in ("unkorreliert", "schwach", "stark", "invers_stark", "fast_stark", "teilsumme"):
        a = g = 0
        for (k, f, R, n), (kn, ab) in zellen.items():
            if k != kl or n < 60 or (kl == "fast_stark" and R == 100):
                continue
            g += 1
            p10, p90 = np.quantile(kn, [0.1, 0.9])
            a += int(p90 / max(p10, 1.0) >= 100)
        zaehl[kl] = [a, g]
    assert zaehl == tab["streuung"]
    assert [zaehl[kl] for kl in ("schwach", "stark", "invers_stark", "fast_stark")] == [[1, 20], [17, 20], [18, 20], [15, 16]]
    assert (z["streuung_a"], z["streuung_g"]) == (50, 56)  # nur die drei gekoppelten Klassen: 17 + 18 + 15 von 20 + 20 + 16
    assert zaehl["unkorreliert"] == [0, 20]  # Gegenprobe: bei unkorrelierten Instanzen streut keine einzige Zelle so weit
    assert zaehl["schwach"] == [1, 20] and z["streuung_schwach"] == [1, 20] and z["streuung_unkorreliert"] == [0, 20]  # schwach: nur eine Zelle, steht neben den 50 von 56


def test_rauschen_zwillingszellen_bis_22_7_und_wiederholung_bis_5_8(zellen, tab):
    zw = [max(a, b) / min(a, b) for a, b in ((np.median(zellen[("stark", 50, 100, n)][0]), np.median(zellen[("fast_stark", 50, 100, n)][0])) for n in RASTER)]
    assert round(max(zw), 1) == 22.7 and zw.index(max(zw)) == 3  # n = 80
    rep = defaultdict(list)
    for r in D.zeilen("klassen_replik"):
        rep[(r["klasse"], r["n"])].append(r["knoten"])
    quot = []
    for kl in GEKOPPELT:
        for n in RASTER:
            a, b = np.median(zellen[(kl, 50, 1000, n)][0]), np.median(rep[(kl, n)])
            quot.append(max(a, b) / min(a, b))
    assert len(quot) == 18 and round(max(quot), 1) == 5.8 and sum(q > 5 for q in quot) == 1
    assert tab["rauschen"]["replik_zellen"] == 18 and tab["rauschen"]["replik_zellen_ueber_5"] == 1


def test_wiederholung_trifft_dieselbe_kippstelle_in_allen_drei_gekoppelten_klassen(tab):
    for kl in GEKOPPELT:
        r = tab["replik"][kl]
        assert r["orig"][0] == r["replik"][0] == 2 and r["abweichung"] == 0  # Rasterindex 2 = n 60
    rep = defaultdict(lambda: ([], []))
    for r in D.zeilen("klassen_replik"):
        rep[(r["klasse"], r["n"])][0].append(r["knoten"])
        rep[(r["klasse"], r["n"])][1].append(r["abgebrochen"])
    for kl in GEKOPPELT:
        stelle = next(n for n in RASTER if _kippt((np.array(rep[(kl, n)][0]), np.array(rep[(kl, n)][1]))))
        assert stelle == 60


def test_keine_rangfolge_der_gekoppelten_klassen_in_den_texten(tab):
    # Gegenprobe zur Aussage „keine Rangfolge“: die Reihenfolge der Mediane bei n = 80 wechselt zwischen den Zellen
    zellen = _zellen()
    ordnungen = {tuple(sorted(GEKOPPELT, key=lambda kl: np.median(zellen[(kl, f, R, 80)][0]))) for (f, R) in ((50, 1000), (25, 1000), (75, 1000), (50, 10000))}
    assert len(ordnungen) > 1


def test_dp_zellen_bei_n_100_klassenmedian_2_50_bis_3_01_millionen_je_instanz_2_21_bis_3_29():
    zeilen = [r for r in D.zeilen("klassen_f50") if r["n"] == 100 and r["R"] == 1000]
    zel = [r["zellen"] for r in zeilen]
    assert len(zel) == 6 * 40 and (min(zel), max(zel)) == (2210600, 3286500)
    med = [float(np.median([r["zellen"] for r in zeilen if r["klasse"] == kl])) for kl in C.KLASSEN]
    assert (round(min(med) / 1e6, 2), round(max(med) / 1e6, 2)) == (2.5, 3.01)
    assert all(r["zellen"] == r["n"] * (r["c"] + 1) for r in D.zeilen("klassen_f50"))  # eine Formel in jeder Klasse


def test_verhaeltnis_stark_zu_unkorreliert_bei_n_100_untergrenze_3034(zellen):
    st = np.median(zellen[("stark", 50, 1000, 100)][0])
    un = np.median(zellen[("unkorreliert", 50, 1000, 100)][0])
    assert st == GRENZE and un == 329.5 and int(st // un) == 3035 - 1 and st / un < 3035  # „mindestens 3 034“, nicht 3 035


# ------------------------------------------------------------------------------------------------------------ Kern
def _kernzellen():
    z = defaultdict(list)
    for r in D.kern_zeilen():
        z[(r["klasse"], r["R"], r["n"])].append(r)
    return z


def test_kern_je_zelle_30_instanzen_und_kerngroesse_median_5_bis_42():
    zz = _kernzellen()
    assert len(zz) == 48 and {len(v) for v in zz.values()} == {30}
    med = {}
    for kl in C.KLASSEN:
        for n in (50, 100, 200, 400):
            med[(kl, n)] = float(np.median([r["kern_m"] for (k, R, nn), v in zz.items() if k == kl and nn == n for r in v]))
    assert min(med.values()) == 5 and max(med.values()) == 42
    erwartet = {"unkorreliert": [5, 7, 11, 14], "schwach": [16, 13, 20, 16], "stark": [13, 15, 19, 23], "invers_stark": [11, 13, 18, 24], "fast_stark": [15, 21, 29, 42], "teilsumme": [15, 15, 17, 25]}
    for kl, werte in erwartet.items():
        assert [med[(kl, n)] for n in (50, 100, 200, 400)] == werte, kl
    assert max(r["kern_m"] for v in zz.values() for r in v) == 395  # größter Fenster-Kern (schwach, n = 400): der Median beschreibt die Verteilung nicht
    assert max(r["kern_m"] for (k, R, n), v in zz.items() if k == "schwach" for r in v) == 395
    tab_z = T.kern_zahlen(D.tabellen())
    assert tab_z["kern_m_max_einzel"] == 395  # der Text sagt „im Median klein“ und nennt den größten Wert einer Instanz


def test_kernsuche_spart_nicht_verlaesslich_in_32_von_32_zellen_der_vier_klassen(tab, z):
    vier = [c for c in tab["kern"] if c["klasse"] in T.VIER]
    assert len(vier) == 32 and all(c["S"][0] == "nichts" for c in vier) and z["kern_S_nichts"] == 32
    zz = _kernzellen()
    medi, anteile = [], []
    for c in vier:  # Zähler aus den Rohdaten: Median der Suche über volle DP, Anteil Instanzen mit Suche > voll
        rows = zz[(c["klasse"], c["R"], c["n"])]
        q = [r["suche"] / r["voll"] for r in rows]
        assert round(float(np.median(q)), 6) == c["S"][1] and round(float(np.mean([x > 1 for x in q])), 6) == c["S"][4]
        assert c["S"][4] >= 0.25 or c["S"][2] >= 0.5  # Regel K2 „nichts“ (= nicht verlässlich)
        medi.append(float(np.median(q)))
        anteile.append(float(np.mean([x > 1 for x in q])))
    # Der Satz „nicht verlässlich“ sagt nicht „spart nichts“: in 11 Zellen liegt der Median unter der vollen DP, in allen 32 brauchen mindestens 30 % der Instanzen mehr Zellen als die volle DP
    assert (round(min(medi), 2), round(max(medi), 2)) == (0.61, 1.79) and sum(m < 1 for m in medi) == 11
    assert (round(min(m for m in medi if m < 1), 2), round(max(m for m in medi if m < 1), 2)) == (0.61, 0.88)
    assert round(min(anteile), 2) == 0.30 and (z["kern_S_median_min"], z["kern_S_median_max"], z["kern_S_median_unter_1"]) == (min(round(m, 6) for m in medi), max(round(m, 6) for m in medi), 11)
    assert round(100 * z["kern_S_anteil_min"]) == 30


def test_letzte_runde_15_zellen_nichts_15_offen_2_spart(tab, z):
    vier = [c for c in tab["kern"] if c["klasse"] in T.VIER]
    assert Counter(c["E"][0] for c in vier) == {"nichts": 15, "offen": 15, "spart": 2}
    assert (z["kern_E_nichts"], z["kern_E_offen"], z["kern_E_spart"]) == (15, 15, 2)
    zz = _kernzellen()
    for c in vier:
        e = [r["ende"] / r["voll"] for r in zz[(c["klasse"], c["R"], c["n"])]]
        assert round(float(np.median(e)), 6) == c["E"][1]


def test_gesamtverdikte_je_klasse_wie_in_der_readme(z):
    g = z["kern_gesamt_je_klasse"]
    assert g["teilsumme"] == {"spart": 8}
    assert g["unkorreliert"] == {"spart": 5, "offen": 1, "spart bei Neuberechnung nicht verlässlich, inkrementell offen": 2}
    assert g["schwach"] == {"spart nicht verlässlich, auch inkrementell nicht": 7, "spart bei Neuberechnung nicht verlässlich, inkrementell offen": 1}
    assert g["stark"] == {"spart bei Neuberechnung nicht verlässlich, inkrementell offen": 8}
    assert g["invers_stark"] == {"spart nicht verlässlich, auch inkrementell nicht": 8}
    assert g["fast_stark"] == {"spart bei Neuberechnung nicht verlässlich, inkrementell offen": 6, "spart nur inkrementell": 2}


def test_gegenprobe_kernsuche_spart_in_teilsumme_und_unkorreliert(tab):
    # „spart nicht verlässlich“ gilt nur für schwach, stark, invers stark, fast stark mit der einfachen Schranke: Gegenbeispiele existieren
    assert all(c["gesamt"] == "spart" for c in tab["kern"] if c["klasse"] == "teilsumme")
    spart_unkorreliert = [(c["R"], c["n"]) for c in tab["kern"] if c["klasse"] == "unkorreliert" and c["gesamt"] == "spart"]
    assert sorted(spart_unkorreliert) == [(1000, 200), (1000, 400), (10000, 50), (10000, 100), (10000, 400)]
    live = [c["gesamt"] for c in tab["kern"] if c["klasse"] == "unkorreliert" and c["R"] == 1000 and c["n"] in (50, 100)]
    assert "spart" not in live  # im Live-Bereich (R = 1000, n <= 100) spart sie dort nicht


def test_orakel_kern_kostet_in_allen_48_zellenmedianen_hoechstens_0_17_der_vollen_dp(tab):
    zz = _kernzellen()
    for c in tab["kern"]:
        rows = zz[(c["klasse"], c["R"], c["n"])]
        assert round(float(np.median([r["orakel"] / r["voll"] for r in rows])), 6) == c["orakel_median"]
    vier = [c["orakel_median"] for c in tab["kern"] if c["klasse"] in T.VIER]
    assert (round(min(vier), 3), round(max(vier), 2)) == (0.002, 0.15)  # vier Klassen: Zellenmediane von 0,002 bis 0,15 der vollen DP
    assert max(c["orakel_median"] for c in tab["kern"]) < 0.17


def test_zwei_seed_saetze_gleiches_suche_verdikt_in_42_von_48_zellen_unter_der_schwelle_44(tab):
    assert tab["kern_s_gleich_orig_replik"] == 42 < 44
    assert sum(c["S_orig"] == c["S_replik"] for c in tab["kern"]) == 42
    # die sechs Abweichungen stehen nur in unkorreliert und fast stark
    assert {c["klasse"] for c in tab["kern"] if c["S_orig"] != c["S_replik"]} <= {"unkorreliert", "fast_stark"}


def test_ein_kernsuche_beweis_ist_in_jeder_zeile_geprueft():
    for r in D.kern_zeilen():
        assert r["suche_wert"] == r["opt"] and r["ende"] <= r["suche"] and r["orakel"] <= r["suche"] and r["kern_m"] <= r["n"]


# ------------------------------------------------------------------------------------------------------------ HiGHS, Jeroslow
def test_highs_zeilen_median_1_bei_stark_9203_bei_invers_stark_n_60():
    zz = defaultdict(list)
    for r in D.zeilen("highs_rucksack"):
        zz[(r["klasse"], r["n"])].append(r)
    assert {len(v) for v in zz.values()} == {10} and len(zz) == 6
    med = {k: float(np.median([r["knoten"] for r in v])) for k, v in zz.items()}
    assert med[("stark", 60)] == med[("stark", 100)] == med[("unkorreliert", 60)] == med[("unkorreliert", 100)] == 1.0
    assert med[("invers_stark", 60)] == 9203.0
    nicht = {k: sum(1 - r["optimal"] for r in v) for k, v in zz.items()}
    assert nicht[("invers_stark", 60)] == 1 and nicht[("invers_stark", 100)] == 4 and nicht[("stark", 60)] == nicht[("stark", 100)] == 0
    # Gegenprobe: ein Wert für n = 100 invers stark (Median) hängt vom 5-Sekunden-Limit ab und ist nicht der Wert der Planung (7 548)
    assert med[("invers_stark", 100)] == 6353.0


def test_jeroslow_n_21_705431_und_1410863_und_highs_50_von_50(tab):
    assert J.formel_lp_zulaessig(21) == 705431 and J.formel_ausgewertet(21) == 1410863 and J.jeroslow_bb(21).lp_zulaessig == 705431
    zeilen = D.zeilen("highs_jeroslow")
    assert len(zeilen) == 50 and all(r["status"] == "Infeasible" for r in zeilen)
    assert {r["knoten"] for r in zeilen if r["presolve"] == "an"} == {0} and {r["knoten"] for r in zeilen if r["presolve"] == "aus"} == {1}
    assert sorted({r["n"] for r in zeilen}) == [9, 15, 21, 27, 41]


# ------------------------------------------------------------------------------------------------------------ Kapazität
def test_kapazitaet_median_stark_n_60_und_die_verdikte(tab):
    zz = defaultdict(list)
    for r in D.zeilen("kapazitaet_f"):
        zz[(r["klasse"], r["n"], r["f_pct"])].append(r["knoten"])
    stark60 = [float(np.median(zz[("stark", 60, f)])) for f in range(10, 91, 10)]
    assert [round(x) for x in stark60] == [3013, 15479, 16924, 36414, 33853, 131807, 49249, 15720, 43126]  # (Median auf halbe Zahlen gerundet)
    kz = {(e["klasse"], e["n"]): e for e in tab["kapazitaet_median"]}
    assert kz[("stark", 60)]["kennung"] == "nicht_monoton" and kz[("invers_stark", 60)]["kennung"] == "nicht_monoton"
    assert kz[("unkorreliert", 60)]["kennung"] == kz[("unkorreliert", 100)]["kennung"] == "flach" and kz[("invers_stark", 100)]["kennung"] == "zensiert"
    # Gegenprobe zu „größere Kapazität ist schwerer“: bei invers stark fällt der Median ab f = 40 % (bei n = 60) um mehr als den Faktor 100
    assert max(kz[("invers_stark", 60)]["median"]) / min(kz[("invers_stark", 60)]["median"]) > 100
    # Zensur: bei n = 100 ist stark ab f = 40 % (alle Stufen bis 90 %) zensiert, invers stark NUR bei f = 20 %: die Stufen 30 bis 90 % haben Abbruchanteile unter 0,5 und gemessene Mediane
    ab = {(e["klasse"], e["n"]): e["abbruch"] for e in tab["kapazitaet_median"]}
    assert all(a >= 0.5 for a in ab[("stark", 100)][3:]) and not any(a >= 0.5 for a in ab[("stark", 100)][:3])
    assert ab[("invers_stark", 100)][1] >= 0.5 and all(a < 0.5 for a in ab[("invers_stark", 100)][2:]) and ab[("invers_stark", 100)][0] < 0.5
    med_inv = {f: m for f, m in zip(*[next(e for e in tab["kapazitaet_median"] if (e["klasse"], e["n"]) == ("invers_stark", 100))[k] for k in ("f", "median")])}
    assert (med_inv[30], med_inv[90]) == (569342.0, 1096.0) and all(m < GRENZE for f, m in med_inv.items() if f >= 30)
    assert "die Zählung endet an der ersten Stufe" in kz[("invers_stark", 100)]["text"]  # Regel K5 zählt nur bis zur ersten zensierten Stufe, die späteren sind trotzdem gemessen


def test_feste_instanz_minimum_70_maximum_abgebrochen_142_steigend_36_fallend(tab):
    rows = [r for r in D.zeilen("kapazitaet_fest") if r["klasse"] == "stark"]
    kn = np.array([r["knoten"] for r in rows])
    assert len(rows) == 181 and kn.min() == 70 and kn.max() == GRENZE
    assert rows[int(np.argmin(kn))]["f_promille"] == 115 and rows[int(np.argmax(kn))]["f_promille"] == 510
    d = np.diff(kn)
    assert ((d > 0).sum(), (d < 0).sum(), (d == 0).sum()) == (142, 36, 2)
    fe = {x["klasse"]: x for x in tab["kapazitaet_fest"]}["stark"]
    assert (fe["steigend"], fe["fallend"], fe["gleich"], fe["min"], fe["max"]) == (142, 36, 2, 70, GRENZE)


# ------------------------------------------------------------------------------------------------------------ Teilsumme nach Dichte
def test_teilsumme_dichte_schwelle_wandert_mit_n_nach_oben(tab):
    saetze = {e["n"]: e["satz"] for e in tab["dichte"]}
    assert saetze == {
        20: "schwer für dieses B&B bei d ≤ 1,25, leicht ab d ≥ 1,50",
        30: "schwer für dieses B&B bei d ≤ 1,50, leicht ab d ≥ 2,00",
        40: "schwer für dieses B&B bei d ≤ 2,00, leicht ab d ≥ 3,00",
    }
    zz = defaultdict(list)
    for r in D.zeilen("teilsumme_dichte"):
        zz[(r["n"], r["d"])].append(r)
    assert {len(v) for v in zz.values()} == {20}
    exakt = {k: sum(r["exakt"] for r in v) for k, v in zz.items()}
    assert [exakt[(20, d)] for d in (0.8, 1.0, 1.25, 1.5)] == [0, 3, 19, 20] and [exakt[(30, 1.0)], exakt[(40, 1.0)]] == [3, 1]
    ohne = [r["knoten"] for r in zz[(20, 1.0)] if not r["exakt"]]
    mit = [r["knoten"] for r in zz[(20, 1.0)] if r["exakt"]]
    assert (len(ohne), float(np.median(ohne)), len(mit), float(np.median(mit))) == (17, 64291.0, 3, 6361.0)
    # Gegenprobe zu „Teilsumme ist immer schwerer als unkorreliert“: bei Dichte d >= 3 bleibt der Median in allen drei n unter 10^4 (leicht für dieses B&B)
    assert all(float(np.median([r["knoten"] for r in zz[(n, d)]])) < 10_000 for n in (20, 30, 40) for d in (3.0, 4.0))


# ------------------------------------------------------------------------------------------------------------ Voreinstellungen zeigen, was Name und Hilfetext sagen
def _setting(name):
    p = C.PRESETS[name]
    return Settings(p["klasse"], p["n"], p["R"], p["f"], p["seed"])


def test_preset_stark_n_60_schwer_29475_knoten_47_5_prozent_weniger_zellenmedian_33853():
    a = A.analysiere(_setting("Stark korreliert, n = 60"))
    assert a.geprueft and a.bb.knoten == 29475 and E.verdikt_instanz(a.bb.knoten, a.bb.abgebrochen)[0] == "warning" and a.opt == 17689 and a.zellen == 797400
    zelle = [x[0] for x in D.zelle("stark", 50, 1000, 60)]
    assert np.median(zelle) == 33853 and round(100 * E.lage_in_zelle(a.bb.knoten, zelle), 1) == 47.5
    assert round(float(np.quantile(zelle, 0.25))) == 2511 and round(float(np.quantile(zelle, 0.75))) == 171187


def test_preset_gegenstueck_unkorreliert_leicht_243_knoten():
    a = A.analysiere(_setting("Gegenstück: unkorreliert, n = 60"))
    assert a.geprueft and a.bb.knoten == 243 and E.verdikt_instanz(a.bb.knoten, a.bb.abgebrochen)[0] == "success"
    assert _setting("Gegenstück: unkorreliert, n = 60").seed == _setting("Stark korreliert, n = 60").seed


def test_preset_mini_ist_klein_und_leicht():
    s = _setting("Mini-Instanz: stark, n = 8")
    a = A.analysiere(s)
    assert s.n == 8 and a.geprueft and a.bb.knoten == 31 and a.zellen == 8 * (a.inst.c + 1)


@pytest.mark.parametrize(
    "name, gesamt",
    [
        ("Kern: schwach, n = 100", "spart nicht verlässlich, auch inkrementell nicht"),
        ("Kern: stark, n = 100", "spart bei Neuberechnung nicht verlässlich, inkrementell offen"),
        ("Kern: unkorreliert, n = 100", "offen"),
        ("Kern: Teilsumme, n = 100", "spart"),
    ],
)
def test_kern_presets_zeigen_das_verdikt_ihres_namens(name, gesamt):
    k = A.kern_satz(_setting(name))
    assert k.geprueft and k.verdikt.gesamt == gesamt and len(k.zeilen) == 15
    # der Hilfetext sagt dasselbe wie das Verdikt
    h = C.PRESET_HELP[name]
    if gesamt == "spart nicht verlässlich, auch inkrementell nicht":
        assert "spart nicht verlässlich" in h and "letzte Runde allein auch nicht" in h
    if gesamt == "spart bei Neuberechnung nicht verlässlich, inkrementell offen":
        assert "spart nicht verlässlich" in h and "offen" in h
    if gesamt == "spart":
        assert "hier spart die Kernsuche" in h
    assert "spart nichts" not in h and "spart nichts" not in k.verdikt.text
    assert ("Nicht verlässlich“ heißt hier" in k.verdikt.text) == ("nicht verlässlich" in gesamt)  # die Definition steht genau dann im Text, wenn das Wort vorkommt


@pytest.mark.parametrize("klasse", ["schwach", "stark", "invers_stark", "fast_stark", "unkorreliert", "teilsumme"])
@pytest.mark.parametrize("n, f", [(20, 10), (60, 50), (100, 90)])
def test_kern_verdikt_nicht_verlaesslich_gilt_in_allen_reglerstellungen_nur_nach_regel_k2(klasse, n, f):
    # „spart nicht verlässlich“ darf nur stehen, wenn Regel K2 es deckt (mindestens 25 % der Instanzen über der vollen DP oder untere Grenze des Medians mindestens 0,5); nie als „spart nichts“
    k = A.kern_satz(Settings(klasse, n, 1000, f, 9000))
    if k.verdikt is None:
        return
    v = k.verdikt
    assert "spart nichts" not in v.text and "spart nichts" not in v.gesamt
    if "nicht verlässlich" in v.gesamt:
        assert any(g.anteil_ueber_1 >= 0.25 or g.lo >= 0.5 for g in (v.S, v.E))


def test_kern_preset_unkorreliert_suche_median_0_20_intervall_0_19_bis_0_67():
    v = A.kern_satz(_setting("Kern: unkorreliert, n = 100")).verdikt
    assert (round(v.S.median, 2), round(v.S.lo, 2), round(v.S.hi, 2)) == (0.20, 0.19, 0.67)


def test_preset_kapazitaet_nicht_monoton_20_von_20_zufalls_seeds():
    s = _setting("Kapazität: stark, n = 40")
    stufen, ok = A.kapazitaets_kurve(s)
    kn = [x.knoten for x in stufen]
    assert ok and E.verdikt_kapazitaet(kn, [x.abgebrochen for x in stufen])[0] == "nicht_monoton"
    assert (min(kn), max(kn), kn[stufen.index(next(x for x in stufen if x.f == 50))]) == (143, 148492, 56126)
    nm = 0
    for sd in range(9000, 9020):
        st, _ = A.kapazitaets_kurve(Settings(s.klasse, s.n, s.R, s.f, sd))
        nm += E.verdikt_kapazitaet([x.knoten for x in st], [x.abgebrochen for x in st])[0] == "nicht_monoton"
    assert nm == 20


def test_jeder_preset_seed_liegt_zwischen_9000_und_99999_getrennt_von_den_messreihen():
    assert all(9000 <= p["seed"] < 100000 for p in C.PRESETS.values())


# ------------------------------------------------------------------------------------------------------------ Texte
def _app_text() -> str:
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=300)
    at.run()
    assert not at.exception
    teile = []
    for art in ("markdown", "caption", "info", "warning", "success", "error"):
        teile += [e.value for e in getattr(at, art)]
    return "\n".join(teile) + "\n" + F.FORMELN_MARKDOWN + F.LITERATUR_MARKDOWN


VERBOTEN = [
    r"\btr[äa]gt\b", r"\btragen\b", r"Schwanz", r"Saatwert", r"Seed-Wert", r"geplant", r"folgt", r"TODO",
    r"spart (die Kernsuche )?nichts", r"weniger an der Zahl der Gegenstände", r"Gewichte liegen in 1 bis R\.",
    r"Teilsumme ist immer schwerer", r"Der Kern ist ein Fenster um das Bruchelement", r"bewiesen exponentiell", r"Kernsuche kostet nichts",
    r"[Gg]rößere Kapazität (ist|macht) (leichter|schwerer)",
]


def test_app_und_readme_ohne_verbotene_formulierungen():
    texte = {"app": _app_text(), "readme": (ROOT / "README.md").read_text(encoding="utf-8"), "app.py": (ROOT / "app.py").read_text(encoding="utf-8")}
    for wo, t in texte.items():
        for muster in VERBOTEN:
            assert not re.search(muster, t), (wo, muster)


def test_app_nennt_die_voraussetzungen_der_absolutaussagen():
    t = _app_text()
    assert "einfache Dantzig-Schranke" in t and "Tabellen-DP" in t and "jede Runde neu" in t  # „Kernsuche spart nicht verlässlich“ nie ohne diese Voraussetzungen
    assert "Raster 20" in t and "Median" in t  # Kippstelle nur mit Median und Raster
    assert "Rangfolge" in t and "nicht belegt" in t  # keine Rangfolge der gekoppelten Klassen
    assert "dieses einfache B&B" in t or "dieses Verfahren" in t


def test_kernbotschaft_zaehlt_auch_die_zellen_offen_in_denen_nur_die_untergrenze_spart(z):
    # offen sind die 15 unentschiedenen Zellen und die 2, in denen nur die letzte Runde allein (eine Untergrenze) spart
    assert "ob eine inkrementelle Suche spart, ist in 17 von 32 Zellen offen" in T.kernbotschaft(z)


def test_kernbotschaft_der_app_steht_wortgleich_in_der_readme(tab, z):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert T.kernbotschaft(z) in readme


def test_annahmentabelle_der_app_steht_wortgleich_in_der_readme(z):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert F.annahmen_markdown(z).strip() in readme


def test_readme_zahlen_der_handbeispiele_stehen_in_der_readme():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    a = B.beispiel_a()
    for s in (str(a.U), str(a.opt), f"{a.knoten} Knoten", "1 096 Zellen", f"m\\* = {a.kern.kern_m}", f"[{a.kern_a}, {a.kern_b}]"):
        assert s in readme, s


def test_effektives_r_fast_stark():
    assert effektives_R("fast_stark", 100) == 1000
