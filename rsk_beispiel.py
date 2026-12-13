"""Die kleinen Handbeispiele der App (von Hand nachrechenbar; erfundene Zahlen): A (stark korreliert, n = 8), C (zwei Optima, zwei Kerne), T (Teilsumme, unerreichbares Ziel).

Alle Zahlen werden mit den Modulen der Demo gerechnet; tests/test_handbeispiele.py rechnet sie mit einem zweiten Verfahren (Aufzählung, Rekursion) nach.
"""

from __future__ import annotations

from typing import NamedTuple

from rsk_bb import bb_knapsack
from rsk_dp import dp_loesung
from rsk_kern import KernMessung, kern_des_optimums, kern_messung
from rsk_sortieren import dantzig, sortiere_nach_effizienz

W_A = (11, 21, 23, 29, 36, 44, 53, 55)
P_A = tuple(w + 10 for w in W_A)  # stark korreliert mit R = 100: p = w + R/10
C_A = sum(W_A) // 2  # Kapazität = die Hälfte der Gewichtssumme

W_C = (15, 23, 32, 33, 35, 38, 42, 43)
P_C = tuple(w + 10 for w in W_C)
C_C = 130

W_T = (12, 18, 24, 30, 36, 42, 48, 54, 60, 66)  # alle durch 6 teilbar: nur Vielfache von 6 sind als Summe erreichbar
ZIELE_T = (197, 198)


class BeispielA(NamedTuple):
    w: tuple[int, ...]
    p: tuple[int, ...]
    c: int
    b: int  # Bruchelement
    rundung: int
    U: int
    opt: int
    x: tuple[int, ...]  # das (eindeutige) Optimum
    knoten: int
    zellen: int
    kern: KernMessung
    kern_a: int
    kern_b: int


def beispiel_a() -> BeispielA:
    w, p = sortiere_nach_effizienz(list(W_A), list(P_A))
    U, b, W, P = dantzig(w, p, C_A)
    opt, x = dp_loesung(w, p, C_A)
    bb = bb_knapsack(w, p, C_A)
    km = kern_messung(w, p, C_A)
    a, bk = kern_des_optimums(x)
    return BeispielA(tuple(w), tuple(p), C_A, b, P[b], U, opt, tuple(x), bb.knoten, km.voll, km, a, bk)


class BeispielC(NamedTuple):
    opt: int
    kerne: tuple[tuple[int, int], ...]  # Kerne [a, b] der beiden Optima (nach a sortiert)
    kern_m: int  # Fenster-Kern m*


def beispiel_c() -> BeispielC:
    """Zwei verschiedene Optima mit verschieden großen Kernen [a, b]; der Fenster-Kern m* ist eine Zahl. Die Optima kommen aus der Aufzählung aller 256 Teilmengen."""
    w, p = sortiere_nach_effizienz(list(W_C), list(P_C))
    n = len(w)
    best, optima = -1, []
    for mask in range(1 << n):
        x = [(mask >> i) & 1 for i in range(n)]
        if sum(a * b for a, b in zip(x, w)) <= C_C:
            v = sum(a * b for a, b in zip(x, p))
            if v > best:
                best, optima = v, [x]
            elif v == best:
                optima.append(x)
    kerne = tuple(sorted(kern_des_optimums(x) for x in optima))
    return BeispielC(best, kerne, kern_messung(w, p, C_C).kern_m)


class BeispielT(NamedTuple):
    ziel: int
    beste_summe: int
    knoten: int


def beispiel_t() -> tuple[BeispielT, BeispielT]:
    w, p = sortiere_nach_effizienz(list(W_T), list(W_T))
    out = []
    for ziel in ZIELE_T:
        r = bb_knapsack(w, p, ziel)
        out.append(BeispielT(ziel, r.wert, r.knoten))
    return out[0], out[1]
