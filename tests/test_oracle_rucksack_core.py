"""Orakel-Tests (DEMO-PLAYBOOK §12): jede Kernroutine gegen einen unabhängigen Rechenweg (Aufzählung aller Teilmengen, Rekursion, Stapel, Bruchzahlen, linprog).

Die Zufallsinstanzen kommen aus `random` mit festem Zufalls-Seed, nicht aus der Zufallsquelle der Demo: so teilen Erzeuger und Prüfer keinen Code."""

import random

import pytest

import unabhaengig as U
from rsk_bb import bb_knapsack
from rsk_dp import dp_knapsack, dp_loesung, dp_wert
from rsk_kern import core_search, kern_des_optimums, kern_messung, window_dp
from rsk_sortieren import dantzig, sortiere_nach_effizienz


def _zufallsinstanzen(anzahl, n_max, seed):
    zufall = random.Random(seed)
    for t in range(anzahl):
        n = zufall.randint(2, n_max)
        w = [zufall.randint(1, 40) for _ in range(n)]
        typ = t % 4
        p = [zufall.randint(1, 40) for _ in range(n)] if typ == 0 else ([x + 4 for x in w] if typ == 1 else (list(w) if typ == 2 else [max(1, x - 3) for x in w]))
        c = max(1, sum(w) * zufall.randint(1, 9) // 10)
        ws, ps = sortiere_nach_effizienz(w, p)
        yield ws, ps, c


def test_sortierung_gleich_unabhaengiger_sortierung():
    for ws, ps, c in _zufallsinstanzen(100, 12, 1):
        w0, p0 = list(reversed(ws)), list(reversed(ps))
        assert sortiere_nach_effizienz(w0, p0) == U.sortiere(w0, p0)


def test_bb_gleich_aufzaehlung_und_gleiche_knoten_wie_rekursion_und_stapel():
    for ws, ps, c in _zufallsinstanzen(200, 11, 20261213):
        opt, _ = U.aufzaehlung(ws, ps, c)
        r = bb_knapsack(ws, ps, c)
        assert not r.abgebrochen and r.wert == opt
        assert (r.wert, r.knoten) == U.bb_rekursiv(ws, ps, c) == U.bb_stapel(ws, ps, c)


def test_dp_gleich_aufzaehlung_und_dp_loesung_ist_ein_optimum():
    for ws, ps, c in _zufallsinstanzen(200, 11, 7):
        opt, optima = U.aufzaehlung(ws, ps, c)
        assert dp_knapsack(ws, ps, c) == (opt, len(ws) * (c + 1))
        o, x = dp_loesung(ws, ps, c)
        assert o == opt and tuple(x) in optima


def test_optimum_hoechstens_dantzig_schranke_und_mindestens_rundung():
    for ws, ps, c in _zufallsinstanzen(200, 11, 11):
        opt, _ = U.aufzaehlung(ws, ps, c)
        Uu, b, W, P = dantzig(ws, ps, c)
        bu, rund, Uref = U.dantzig(ws, ps, c)
        assert (b, P[b], Uu) == (bu, rund, Uref)
        assert rund <= opt <= Uu


def test_fenster_optimum_gleich_aufzaehlung_und_monoton_in_k():
    for ws, ps, c in _zufallsinstanzen(120, 10, 5):
        Uu, b, W, P = dantzig(ws, ps, c)
        if b >= len(ws):
            continue
        letzter = -1
        for k in range(0, max(b, len(ws) - 1 - b) + 1):
            wert, zellen, lo, hi = window_dp(ws, ps, W, P, c, b, k)
            ref, lo2, hi2 = U.fenster_optimum(ws, ps, c, b, k)
            assert (wert, lo, hi) == (ref, lo2, hi2)
            assert zellen == (hi - lo + 1) * (c - W[lo] + 1)
            assert wert >= letzter  # größere Fenster enthalten die kleineren
            letzter = wert


def test_fenster_kern_gleich_unabhaengigem_und_kern_des_optimums_gleich_definition():
    for ws, ps, c in _zufallsinstanzen(120, 10, 3):
        km = kern_messung(ws, ps, c)
        if km is None:
            continue
        m, k, lo, hi = U.kern_fenster(ws, ps, c)
        assert (km.kern_m, km.kern_k) == (m, k)
        opt, optima = U.aufzaehlung(ws, ps, c)
        o, x = dp_loesung(ws, ps, c)
        assert kern_des_optimums(x) == U.kern_aposteriori(x)
        a, bb = kern_des_optimums(x)
        assert 0 <= a and bb < len(ws) and opt == km.opt


def test_kernsuche_trifft_das_dp_optimum_und_kostet_hoechstens_summe_der_runden():
    for ws, ps, c in _zufallsinstanzen(200, 11, 13):
        Uu, b, W, P = dantzig(ws, ps, c)
        if b >= len(ws):
            continue
        s = core_search(ws, ps, W, P, c, b)
        assert s.wert == U.dp_wert(ws, ps, c) == dp_wert(ws, ps, c)
        assert s.zellen_ende <= s.zellen_suche and s.runden >= 1


def test_jeroslow_lp_zulaessigkeit_gleich_linprog_je_knoten():
    from itertools import product

    n = 5
    for k in range(n + 1):
        for fest in product((0, 1), repeat=k):
            s = sum(fest)
            assert U.lp_zulaessig(n, fest) == (2 * s <= n <= 2 * (s + n - k))  # die geschlossene Form aus rsk_jeroslow


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_ungepflanzte_instanzen_mit_gleichstand_in_effizienz(seed):
    """Viele gleiche Effizienzen (p = 2w): Aufzählung, DP und B&B stimmen trotzdem überein."""
    zufall = random.Random(seed)
    for _ in range(40):
        n = zufall.randint(3, 11)
        w = [zufall.randint(1, 12) for _ in range(n)]
        p = [2 * x for x in w]
        c = max(1, sum(w) // 2)
        ws, ps = sortiere_nach_effizienz(w, p)
        opt, _ = U.aufzaehlung(ws, ps, c)
        assert bb_knapsack(ws, ps, c).wert == dp_knapsack(ws, ps, c)[0] == opt
