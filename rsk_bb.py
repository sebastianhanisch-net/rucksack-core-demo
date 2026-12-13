"""Einfaches Branch-and-Bound (B&B) für den 0/1-Rucksack: Tiefensuche, Dantzig-Schranke, ohne Kern und ohne Schnitte.

Zähleinheit **Knoten** = ausgewertete Teilprobleme (jeder aus dem Stapel genommene Zustand zählt einmal). Erst „nehmen“, dann „weglassen“; Startlösung = Rundungslösung plus
gieriges Auffüllen; Abbruch, sobald der beste Wert die Schranke der Wurzel erreicht. Erreicht die Zahl der Knoten die **Knotengrenze**, wird abgebrochen: der Wert ist dann nur
eine Untergrenze des Optimums, und die Knotenzahl eine Untergrenze der nötigen Knoten.
"""

from __future__ import annotations

import time
from bisect import bisect_right
from typing import NamedTuple

from rsk_sortieren import dantzig

KNOTENGRENZE = 1_000_000


class BBErgebnis(NamedTuple):
    wert: int
    knoten: int
    abgebrochen: bool
    sekunden: float


def startloesung(w: list[int], p: list[int], c: int, W: list[int], P: list[int], b: int) -> int:
    """Rundungslösung (Präfix 0..b−1), danach jeden späteren Gegenstand, der noch passt, gierig dazunehmen."""
    wert = P[b]
    rest = c - W[b]
    for j in range(b, len(w)):
        if w[j] <= rest:
            wert += p[j]
            rest -= w[j]
    return wert


def bb_knapsack(w: list[int], p: list[int], c: int, knotengrenze: int = KNOTENGRENZE) -> BBErgebnis:
    """B&B auf nach Effizienz sortierten Daten. Rückgabe (Wert, Knoten, abgebrochen, Sekunden); bei Abbruch ist der Wert eine Untergrenze."""
    n = len(w)
    t0 = time.perf_counter()
    wurzel, b, W, P = dantzig(w, p, c)
    best = startloesung(w, p, c, W, P, b)
    if best >= wurzel:
        return BBErgebnis(best, 1, False, time.perf_counter() - t0)
    knoten = 0
    stapel = [(0, c, 0)]
    pop = stapel.pop
    push = stapel.append
    suche = bisect_right
    abgebrochen = False
    while stapel:
        i, cap, wert = pop()
        knoten += 1
        if knoten > knotengrenze:
            abgebrochen = True
            break
        if wert > best:
            best = wert
            if best >= wurzel:
                break
        if i == n:
            continue
        Wi = W[i]
        k = suche(W, cap + Wi) - 1
        if k >= n:
            schranke = wert + P[n] - P[i]
        else:
            schranke = wert + P[k] - P[i] + (cap - (W[k] - Wi)) * p[k] // w[k]
        if schranke <= best:
            continue
        push((i + 1, cap, wert))  # weglassen (wird nach „nehmen“ bearbeitet)
        if w[i] <= cap:
            push((i + 1, cap - w[i], wert + p[i]))  # nehmen
    return BBErgebnis(best, knoten, abgebrochen, time.perf_counter() - t0)
