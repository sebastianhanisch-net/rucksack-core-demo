"""Eingefrorene Messdaten (`daten/*.csv`): Struktur, Selbstkonsistenz und Stichprobe, die mit den Modulen der Demo neu gerechnet wird.

Knoten, Zellen und Optima sind ganze Zahlen aus exakter Arithmetik (Zufallsquelle mit `decimal`, Sortierung mit Bruchzahlen): sie sind auf jeder Plattform gleich, der Vergleich ist exakt.
Sekundenspalten stehen nicht in den Dateien (plattformabhängig)."""

import pytest

import rsk_bb as BB
import rsk_constants as C
import rsk_daten as D
import rsk_dp as DP
import rsk_gen as G
from rsk_sortieren import sortiere_nach_effizienz

@pytest.mark.parametrize("name", ["klassen_f50", "klassen_f25_75", "klassen_replik", "kapazitaet_f"])
def test_zeilen_sind_in_sich_stimmig(name):
    rows = D.zeilen(name)
    assert rows
    for r in rows:
        assert r["zellen"] == r["n"] * (r["c"] + 1)
        assert r["knoten"] <= C.KNOTENGRENZE + 1 and r["abgebrochen"] in (0, 1)
        if r["abgebrochen"]:
            assert r["knoten"] == C.KNOTENGRENZE + 1 and r["bb_best"] <= r["opt_dp"]
        else:
            assert r["bb_best"] == r["opt_dp"] and r["knoten"] >= 1


def test_klassen_f50_hat_alle_zellen_mit_je_40_instanzen():
    z = D.zellen_knoten(("klassen_f50",))
    assert len(z) == 6 * 3 * 6
    assert {len(v) for v in z.values()} == {40}
    assert {k[1] for k in z} == {50} and {k[2] for k in z} == set(C.R_WERTE) and {k[3] for k in z} == {20, 40, 60, 80, 100, 150}


def test_klassen_f25_75_hat_beide_kapazitaeten_bei_r_1000():
    z = D.zellen_knoten(("klassen_f25_75",))
    assert {k[1] for k in z} == {25, 75} and {k[2] for k in z} == {1000}
    assert {len(v) for v in z.values()} == {40} and len(z) == 6 * 2 * 6


def test_replik_hat_die_drei_gekoppelten_klassen_mit_je_40_instanzen():
    z = D.zellen_knoten(("klassen_replik",))
    assert {k[0] for k in z} == {"stark", "invers_stark", "fast_stark"} and {len(v) for v in z.values()} == {40} and len(z) == 3 * 6


def _stichprobe(name, schritt):
    rows = D.zeilen(name)
    return [r for i, r in enumerate(rows) if i % schritt == 0 and r["knoten"] <= 60_000]


@pytest.mark.parametrize("name, basis, schritt", [("klassen_f50", 510000, 61), ("klassen_f25_75", 510000, 47), ("klassen_replik", 100000, 23), ("kapazitaet_f", 510000, 83)])
def test_stichprobe_neu_gerechnet_gleich_gespeichert(name, basis, schritt):
    rows = _stichprobe(name, schritt)
    assert len(rows) >= 8
    for r in rows:
        w, p, c = G.instanz(r["klasse"], r["n"], r["R"], r["f_pct"], basis, r["inst"])
        ws, ps = sortiere_nach_effizienz(w, p)
        assert c == r["c"], (name, r)
        opt, zellen = DP.dp_knapsack(ws, ps, c)
        res = BB.bb_knapsack(ws, ps, c)
        assert (opt, zellen, res.wert, res.knoten, int(res.abgebrochen)) == (r["opt_dp"], r["zellen"], r["bb_best"], r["knoten"], r["abgebrochen"]), (name, r)


def test_fast_stark_zellen_bei_r_100_gibt_es_nur_als_zwillingszelle_und_sind_gleich_stark_verteilt():
    z = D.zellen_knoten(("klassen_f50",))
    assert ("fast_stark", 50, 100, 20) in z  # Zwillingszelle (r = 0): wird in den Tabellen nicht als eigene Klasse gezählt
    w1, p1, _ = G.instanz("fast_stark", 20, 100, 50, 1, 0)
    assert all(abs(pi - (wi + 10)) == 0 for wi, pi in zip(w1, p1))  # r = 0: p = w + d


@pytest.mark.parametrize("name, basis", [("kern_orig", 520000), ("kern_replik", 100000)])
def test_kern_zeilen_selbstkonsistent_und_stichprobe_neu_gerechnet(name, basis):
    from rsk_kern import kern_messung

    rows = D.zeilen(name)
    assert len(rows) == 6 * 2 * 4 * 15 and {r["inst"] for r in rows} == set(range(15))
    for r in rows:
        assert r["voll"] == r["n"] * (r["c"] + 1) and r["suche_wert"] == r["opt"] and r["kern_m"] <= r["n"] and r["ende"] <= r["suche"] and r["orakel"] <= r["suche"]
    probe = [r for i, r in enumerate(rows) if i % 17 == 0 and r["n"] <= 100 and r["R"] == 1000]
    assert len(probe) >= 6
    for r in probe:
        w, p, c = G.instanz(r["klasse"], r["n"], r["R"], r["f_pct"], basis, r["inst"])
        ws, ps = sortiere_nach_effizienz(w, p)
        km = kern_messung(ws, ps, c)
        assert (km.c, km.b, km.opt, km.voll, km.kern_m, km.kern_k, km.orakel, km.suche, km.ende, km.runden, km.fenster_end, km.pruefungen, km.suche_wert) == (
            r["c"], r["b"], r["opt"], r["voll"], r["kern_m"], r["kern_k"], r["orakel"], r["suche"], r["ende"], r["runden"], r["fenster_end"], r["tests"], r["suche_wert"]
        ), r


def test_zehn_messlaeufe_meldeten_20543_pruefungen_ohne_fehler():
    import re

    summe = fehler = anzahl = 0
    for pfad in sorted(D.DATEN.glob("lauf_*.txt")):
        for zeile in pfad.read_text(encoding="utf-8").splitlines():
            m = re.match(r"GESAMT: (\d+) Prüfungen, (\d+) Fehler", zeile)
            if m:
                summe += int(m.group(1))
                fehler += int(m.group(2))
                anzahl += 1
    assert (anzahl, summe, fehler) == (10, 20543, 0)
