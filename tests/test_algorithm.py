"""Handbeispiele A bis D, T und J (von Hand nachgerechnet, zusätzlich mit dem unabhängigen Rechenweg in tests/unabhaengig.py) gegen die Module der Demo."""

import pytest

import rsk_algorithm as A
import rsk_beispiel as B
import rsk_jeroslow as J
import unabhaengig as U
from rsk_bb import bb_knapsack
from rsk_dp import dp_knapsack, dp_loesung
from rsk_kern import kern_des_optimums, kern_messung
from rsk_scenario import Settings
from rsk_sortieren import dantzig, sortiere_nach_effizienz


def test_beispiel_a_von_hand(mini):
    w, p, c = list(mini.w), list(mini.p), mini.c
    assert sum(w) == 272 and c == 136  # Hälfte der Gewichtssumme
    U_, b, W, P = dantzig(w, p, c)
    assert b == 5  # 11 + 21 + 23 + 29 + 36 = 120 <= 136 < 164 = 120 + 44
    assert W[5] == 120 and P[5] == 170  # Rundungslösung: Gewinn 170
    assert U_ == 170 + 16 * 54 // 44 == 189  # Rest 16, Effizienz 54/44: 19,6 abgerundet
    opt, x = dp_loesung(w, p, c)
    assert opt == 185 and sum(x) == 5 and sum(a * g for a, g in zip(x, w)) == 135  # 135 + 5 · 10
    assert bb_knapsack(w, p, c).knoten == 26
    assert dp_knapsack(w, p, c) == (185, 8 * 137)  # 8 Gegenstände, Kapazitäten 0..136 = 1 096 Zellen


def test_beispiel_a_kern_von_hand(mini):
    w, p, c = list(mini.w), list(mini.p), mini.c
    km = kern_messung(w, p, c)
    assert (km.kern_m, km.kern_k) == (5, 2)  # Fenster 3..7: k = 1 reicht nicht, k = 2 schon
    _, x = dp_loesung(w, p, c)
    assert kern_des_optimums(x) == (3, 5)  # erste Null bei 3, letzte Eins bei 5: zwei verschiedene Maße
    assert km.orakel == km.suche == 5 * (136 - 11 - 21 - 23 + 1) == 410  # Fenster 5 · (Restkapazität 81 + 1)
    assert km.runden == 1 and km.fenster_end == 5 and km.suche_wert == 185


def test_beispiel_a_aus_dem_modul():
    a = B.beispiel_a()
    assert (a.b, a.rundung, a.U, a.opt, a.knoten, a.zellen, a.kern_a, a.kern_b) == (5, 170, 189, 185, 26, 1096, 3, 5)
    assert a.kern.kern_m == 5


def test_beispiel_b_und_d_ueber_die_module(mini):
    w, p = list(mini.w), list(mini.p)
    wb, pb = sortiere_nach_effizienz(w, [30, 7, 41, 12, 38, 25, 9, 44])  # dieselben Gewichte, unkorrelierte Gewinne
    assert bb_knapsack(wb, pb, 136).knoten == 13 and dp_knapsack(wb, pb, 136) == (153, 1096)
    assert [bb_knapsack(w, p, c).knoten for c in (56, 67)] == [12, 40]
    assert [dp_knapsack(w, p, c)[1] for c in (56, 67)] == [8 * 57, 8 * 68]  # die DP wächst gleichmäßig


def test_beispiel_c_zwei_optima_zwei_kerne():
    c = B.beispiel_c()
    assert c.opt == 170
    assert c.kerne == ((0, 6), (1, 6))  # [0, 6] hat 7, [1, 6] hat 6 Gegenstände: die Kerngröße hängt vom gewählten Optimum ab
    assert c.kern_m == 7  # der Fenster-Kern ist eine Zahl


def test_beispiel_t_teilsumme():
    nein, ja = B.beispiel_t()
    assert (nein.ziel, nein.beste_summe, nein.knoten) == (197, 192, 293)  # nur Vielfache von 6 sind erreichbar
    assert (ja.ziel, ja.beste_summe, ja.knoten) == (198, 198, 1)


def test_beispiel_j_jeroslow_formel_und_zaehlung():
    assert [J.formel_lp_zulaessig(n) for n in (3, 5, 7, 9)] == [5, 19, 69, 251]
    assert [J.jeroslow_bb(n).lp_zulaessig for n in (3, 5, 7, 9)] == [5, 19, 69, 251]
    assert J.jeroslow_bb(5).ausgewertet == 1 + 2 * 19 == 39 and J.jeroslow_bb(7).ausgewertet == 139
    assert J.formel_lp_zulaessig(21) == 705431 and J.formel_ausgewertet(21) == 1410863
    assert not J.jeroslow_bb(7).loesung_gefunden


@pytest.mark.parametrize("n", [3, 5, 7])
def test_jeroslow_gegen_linprog(n):
    from itertools import product

    zulaessig = sum(U.lp_zulaessig(n, fest) for k in range(n + 1) for fest in product((0, 1), repeat=k))
    assert zulaessig == J.formel_lp_zulaessig(n) == J.zaehlung_je_tiefe(n)


def test_analysiere_prueft_den_bb_wert_gegen_die_dp(mini):
    a = A.analysiere_instanz(mini)
    assert a.geprueft and a.opt == 185 and a.bb.knoten == 26 and a.zellen == 1096 and a.U == 189 and a.rundung == 170 and a.b == 5


def test_kapazitaetskurve_hat_17_stufen_und_ist_geprueft():
    stufen, ok = A.kapazitaets_kurve(Settings("stark", 20, 1000, 50, 9000))
    assert ok and [x.f for x in stufen] == list(range(10, 91, 5)) and len(stufen) == 17
    assert all(x.knoten >= 1 for x in stufen)
