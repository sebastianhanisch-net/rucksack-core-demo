"""Der Kern (core) des Rucksacks: Fenster um das Bruchelement, Kernsuche mit Beweis, Kern eines Optimums.

Zwei Maße (nie verwechseln):
* **Fenster-Kern m\\***: Zahl der Gegenstände im kleinsten symmetrischen Fenster b−k..b+k, dessen exaktes Optimum (außerhalb auf die Rundungslösung festgelegt: davor alle 1,
  danach alle 0) dem Gesamtoptimum gleicht. Unabhängig davon, welches von mehreren Optima man wählt.
* **Kern eines Optimums [a, b]**: a = erste Null, b = letzte Eins eines gewählten Optimums (Festlegung dieser Demo; die Literatur bildet den Kern als Gegenstände um den Bruchgegenstand, vgl. Martello, Pisinger, Toth, DIKU-Bericht 97-10, Abschnitt 3); hängt von der Wahl des Optimums ab.

Kernsuche: Fenster k = 2, 4, 8, … nacheinander exakt lösen (DP über die Kapazität), bis alle Festlegungen außerhalb durch die einfache Dantzig-Schranke bewiesen sind.
Kosten in DP-Zellen (Fensterzahl · (Restkapazität + 1)); „Suche“ rechnet jede Runde neu, „letzte Runde“ ist die Untergrenze jeder inkrementellen Tabellen-DP.
Gemessen ist nur diese Tabellen-DP mit der einfachen Schranke (Minknap und Combo mit Zustandslisten sind nicht gemessen).
"""

from __future__ import annotations

from bisect import bisect_right
from typing import NamedTuple

import numpy as np

from rsk_dp import dp_knapsack
from rsk_sortieren import dantzig, praefix_summen


def window_dp(w, p, W, P, c: int, b: int, k: int) -> tuple[int, int, int, int]:
    """Optimum, wenn nur die Gegenstände b−k..b+k frei sind (davor alle 1, danach alle 0). Rückgabe (Wert, Zellen, lo, hi)."""
    n = len(w)
    lo = max(0, b - k)
    hi = min(n - 1, b + k)
    cap = c - W[lo]
    dp = np.zeros(cap + 1, dtype=np.int64)
    for j in range(lo, hi + 1):
        wj = w[j]
        if wj <= cap:
            dp[wj:] = np.maximum(dp[wj:], dp[: cap + 1 - wj] + p[j])
    return P[lo] + int(dp[cap]), (hi - lo + 1) * (cap + 1), lo, hi


def ub_skip(w, p, W, P, skip: int, cap: int):
    """Abgerundete Dantzig-Schranke über alle Gegenstände außer `skip` bei Kapazität cap; cap < 0 gibt None zurück."""
    n = len(w)
    if cap < 0:
        return None
    if W[skip] > cap:
        k = bisect_right(W, cap) - 1
        return P[k] + (cap - W[k]) * p[k] // w[k]
    k = bisect_right(W, cap + w[skip]) - 1
    if k >= n:
        return P[n] - p[skip]
    return P[k] - p[skip] + (cap + w[skip] - W[k]) * p[k] // w[k]


class KernSuche(NamedTuple):
    wert: int
    zellen_suche: int  # Summe über alle Runden
    pruefungen: int  # Beweisprüfungen mit der Dantzig-Schranke
    runden: int
    fenster_ende: int  # Gegenstände im Endfenster
    zellen_ende: int  # Zellen der letzten Runde allein


def core_search(w, p, W, P, c: int, b: int) -> KernSuche:
    """Kernsuche mit Beweis (b < n). Der Beweis: Für jede Festlegung außerhalb des Fensters darf die Schranke des Teilproblems mit umgekehrter Festlegung den Fensterwert nicht übersteigen."""
    n = len(w)
    kmax = max(b, n - 1 - b)
    k = 2
    zellen = 0
    tests = 0
    runden = 0
    while True:
        runden += 1
        z, cl, lo, hi = window_dp(w, p, W, P, c, b, k)
        zellen += cl
        ok = True
        if lo > 0 or hi < n - 1:
            for j in range(0, lo):
                tests += 1
                u = ub_skip(w, p, W, P, j, c)
                if u is not None and u > z:
                    ok = False
                    break
            if ok:
                for j in range(hi + 1, n):
                    tests += 1
                    u = ub_skip(w, p, W, P, j, c - w[j])
                    if u is not None and u + p[j] > z:
                        ok = False
                        break
        if ok or k >= kmax:
            return KernSuche(z, zellen, tests, runden, hi - lo + 1, cl)
        k = min(2 * k, kmax)


class KernMessung(NamedTuple):
    c: int
    b: int
    opt: int
    voll: int  # volle DP: n·(c+1)
    kern_m: int  # Fenster-Kern m*
    kern_k: int
    orakel: int  # Zellen des Fensters bei k* (Kern gratis bekannt)
    suche: int
    ende: int
    runden: int
    fenster_end: int
    pruefungen: int
    suche_wert: int


def kern_fenster(w, p, W, P, c: int, b: int, opt: int) -> tuple[int, int, int]:
    """Kleinstes k*, dessen Fenster das Optimum erreicht (Bisektion; die Fenster sind geschachtelt). Rückgabe (k*, m*, Zellen des Fensters)."""
    n = len(w)
    lo_k, hi_k = 0, max(b, n - 1 - b)
    while lo_k < hi_k:
        mid = (lo_k + hi_k) // 2
        if window_dp(w, p, W, P, c, b, mid)[0] == opt:
            hi_k = mid
        else:
            lo_k = mid + 1
    z, zellen, lo_w, hi_w = window_dp(w, p, W, P, c, b, lo_k)
    return lo_k, hi_w - lo_w + 1, zellen


def kern_messung(w, p, c: int):
    """Alle Kernzahlen einer nach Effizienz sortierten Instanz; None, wenn alles in den Rucksack passt (kein Bruchelement)."""
    U, b, W, P = dantzig(w, p, c)
    if b >= len(w):
        return None
    opt, voll = dp_knapsack(w, p, c)
    kstar, m, orakel = kern_fenster(w, p, W, P, c, b, opt)
    s = core_search(w, p, W, P, c, b)
    return KernMessung(c, b, opt, voll, m, kstar, orakel, s.zellen_suche, s.zellen_ende, s.runden, s.fenster_ende, s.pruefungen, s.wert)


def kern_des_optimums(x) -> tuple[int, int]:
    """Kern [a, b] eines Optimums x (0/1 in Effizienzreihenfolge): a = Index der ersten Null, b = Index der letzten Eins (a = n bzw. b = −1, wenn es keine gibt)."""
    n = len(x)
    a = min((i for i in range(n) if x[i] == 0), default=n)
    b = max((i for i in range(n) if x[i] == 1), default=-1)
    return a, b
