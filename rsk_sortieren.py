"""Sortierung nach Effizienz, Präfixsummen und Dantzig-Schranke (0/1-Rucksack, ganze Zahlen).

Begriffe (Einsteiger): Die **Effizienz** eines Gegenstands ist Gewinn ÷ Gewicht. Füllt man den Rucksack in dieser Reihenfolge, bis der nächste Gegenstand nicht mehr
passt, ist das **Bruchelement b** erreicht. Nimmt man vom Bruchelement noch den passenden Bruchteil mit, ergibt sich der Wert der stetigen Relaxation; abgerundet ist das die
**Dantzig-Schranke U** (kein ganzzahliger Rucksack kann mehr wert sein). Die **Rundungslösung** ist das Präfix 0..b−1.
"""

from __future__ import annotations

from bisect import bisect_right
from fractions import Fraction


def sortiere_nach_effizienz(w: list[int], p: list[int]) -> tuple[list[int], list[int]]:
    """Absteigend nach p/w (exakt mit Bruchzahlen); Gleichstand: größeres Gewicht zuerst, dann der frühere Index."""
    idx = sorted(range(len(w)), key=lambda i: (-Fraction(p[i], w[i]), -w[i], i))
    return [w[i] for i in idx], [p[i] for i in idx]


def praefix_summen(w: list[int], p: list[int]) -> tuple[list[int], list[int]]:
    """W[i] = Gewicht der ersten i Gegenstände, P[i] = ihr Gewinn (W[0] = P[0] = 0)."""
    n = len(w)
    W = [0] * (n + 1)
    P = [0] * (n + 1)
    for i in range(n):
        W[i + 1] = W[i] + w[i]
        P[i + 1] = P[i] + p[i]
    return W, P


def dantzig(w: list[int], p: list[int], c: int) -> tuple[int, int, list[int], list[int]]:
    """Rückgabe (U, b, W, P) für nach Effizienz sortierte Daten: U = abgerundete Dantzig-Schranke, b = Bruchelement (n, wenn alles passt)."""
    n = len(w)
    W, P = praefix_summen(w, p)
    k = bisect_right(W, c) - 1
    if k >= n:
        return P[n], n, W, P
    rest = c - W[k]
    return P[k] + rest * p[k] // w[k], k, W, P


def schranke_teilproblem(w: list[int], p: list[int], W: list[int], P: list[int], i: int, cap: int) -> int:
    """Abgerundeter Dantzig-Wert der Gegenstände i..n−1 bei Restkapazität cap (die Schranke eines B&B-Knotens ohne den bisherigen Gewinn)."""
    n = len(w)
    k = bisect_right(W, cap + W[i]) - 1
    if k >= n:
        return P[n] - P[i]
    return P[k] - P[i] + (cap - (W[k] - W[i])) * p[k] // w[k]
