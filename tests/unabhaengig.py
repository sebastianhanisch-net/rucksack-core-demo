"""Unabhängiger Rechenweg für die Orakel-Tests: Aufzählung, Rekursion und Stapel, Bruchzahlen statt Gleitkomma, LP per linprog.

Bewusst ohne Import aus den Modulen der Demo (nur dieselbe Zufallsquelle fehlt hier: Zufallsinstanzen kommen aus `random`). Herkunft: Handbeispiele des Plans (`handbeispiele_01.py`, 253 Prüfungen);
Kopie mit denselben Definitionen, damit die Tests ohne den Plan-Ordner laufen.
"""

from fractions import Fraction
from itertools import product

import numpy as np
from scipy.optimize import linprog


def sortiere(w, p):
    """Absteigend nach p/w (exakt mit Bruchzahlen); Gleichstand: größeres Gewicht zuerst, dann Index."""
    idx = sorted(range(len(w)), key=lambda i: (-Fraction(p[i], w[i]), -w[i], i))
    return [w[i] for i in idx], [p[i] for i in idx]


def aufzaehlung(w, p, c):
    """Alle 2^n Teilmengen. Rückgabe (bester Wert, Liste der optimalen Vektoren x als Tupel)."""
    best, sol = -1, []
    for x in product((0, 1), repeat=len(w)):
        if sum(a * b for a, b in zip(x, w)) <= c:
            v = sum(a * b for a, b in zip(x, p))
            if v > best:
                best, sol = v, [x]
            elif v == best:
                sol.append(x)
    return best, sol


def dantzig(w, p, c):
    """(Bruchelement b, Rundungswert, Schranke U = abgerundeter LP-Wert) für sortierte Daten, mit Bruchzahlen gerechnet."""
    cap, val = c, 0
    for i in range(len(w)):
        if w[i] <= cap:
            cap -= w[i]
            val += p[i]
        else:
            return i, val, int(val + Fraction(cap * p[i], w[i]))
    return len(w), val, val


def greedy_start(w, p, c):
    b, val, _ = dantzig(w, p, c)
    cap = c - sum(w[:b])
    for j in range(b, len(w)):
        if w[j] <= cap:
            cap -= w[j]
            val += p[j]
    return val


def schranke(w, p, i, cap):
    """Abgerundeter Dantzig-Wert der Gegenstände i..n-1 bei Kapazität cap, mit Bruchzahlen."""
    val = 0
    for j in range(i, len(w)):
        if w[j] <= cap:
            cap -= w[j]
            val += p[j]
        else:
            return int(val + Fraction(cap * p[j], w[j]))
    return val


def bb_rekursiv(w, p, c):
    """B&B als Rekursion (erst nehmen, dann weglassen). Knoten = Aufrufe. Rückgabe (Optimum, Knoten)."""
    n = len(w)
    _, _, root = dantzig(w, p, c)
    zustand = {"best": greedy_start(w, p, c), "knoten": 0, "stop": False}
    if zustand["best"] >= root:
        return zustand["best"], 1

    def rek(i, cap, val):
        if zustand["stop"]:
            return
        zustand["knoten"] += 1
        if val > zustand["best"]:
            zustand["best"] = val
            if val >= root:
                zustand["stop"] = True
                return
        if i == n:
            return
        if val + schranke(w, p, i, cap) <= zustand["best"]:
            return
        if w[i] <= cap:
            rek(i + 1, cap - w[i], val + p[i])
        rek(i + 1, cap, val)

    rek(0, c, 0)
    return zustand["best"], zustand["knoten"]


def bb_stapel(w, p, c):
    """Dasselbe B&B mit einem Stapel statt Rekursion."""
    n = len(w)
    _, _, root = dantzig(w, p, c)
    best = greedy_start(w, p, c)
    if best >= root:
        return best, 1
    stapel = [(0, c, 0)]
    knoten = 0
    while stapel:
        i, cap, val = stapel.pop()
        knoten += 1
        if val > best:
            best = val
            if val >= root:
                break
        if i == n:
            continue
        if val + schranke(w, p, i, cap) <= best:
            continue
        stapel.append((i + 1, cap, val))
        if w[i] <= cap:
            stapel.append((i + 1, cap - w[i], val + p[i]))
    return best, knoten


def fenster_optimum(w, p, c, b, k):
    """Bestes Ergebnis, wenn nur die Gegenstände b-k..b+k frei sind; davor alle 1, danach alle 0, per Aufzählung."""
    n = len(w)
    lo, hi = max(0, b - k), min(n - 1, b + k)
    fest_gew, fest_wert = sum(w[:lo]), sum(p[:lo])
    if fest_gew > c:
        return -1, lo, hi
    best = -1
    for x in product((0, 1), repeat=hi - lo + 1):
        gew = fest_gew + sum(a * w[lo + j] for j, a in enumerate(x))
        if gew <= c:
            best = max(best, fest_wert + sum(a * p[lo + j] for j, a in enumerate(x)))
    return best, lo, hi


def kern_fenster(w, p, c):
    """Kleinstes symmetrisches Fenster, dessen Optimum dem Gesamtoptimum entspricht. Rückgabe (m*, k*, lo, hi)."""
    b, _, _ = dantzig(w, p, c)
    opt, _ = aufzaehlung(w, p, c)
    for k in range(0, len(w)):
        z, lo, hi = fenster_optimum(w, p, c, b, k)
        if z == opt:
            return hi - lo + 1, k, lo, hi
    raise AssertionError("kein Fenster gefunden")


def kern_aposteriori(x):
    """Kern [a, b] eines Optimums: a = kleinster Index mit x = 0, b = größter Index mit x = 1."""
    n = len(x)
    return min((i for i in range(n) if x[i] == 0), default=n), max((i for i in range(n) if x[i] == 1), default=-1)


def dp_wert(w, p, c):
    t = [0] * (c + 1)
    for wi, pi in zip(w, p):
        for cap in range(c, wi - 1, -1):
            t[cap] = max(t[cap], t[cap - wi] + pi)
    return t[c]


def lp_zulaessig(n, fest):
    """LP-Relaxation der Gleichung 2·Summe(x) = n mit festen Werten für die ersten len(fest) Variablen, übrige in [0, 1]; per linprog."""
    k = len(fest)
    if k == n:
        return 2 * sum(fest) == n
    res = linprog(c=np.zeros(n - k), A_eq=[[2.0] * (n - k)], b_eq=[n - 2 * sum(fest)], bounds=[(0, 1)] * (n - k), method="highs")
    return res.status == 0
