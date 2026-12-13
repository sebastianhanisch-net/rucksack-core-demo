"""Jeroslow-Parität: 2·x₁ + … + 2·xₙ = n mit n ungerade und xᵢ ∈ {0, 1} hat keine Lösung (links gerade, rechts ungerade).

Ein einfaches Branch-and-Bound ohne Presolve (Verzweigung in Indexreihenfolge, Tiefensuche) beweist das erst, nachdem es C(n+1, (n+1)/2) − 1 Teilproblemen mit zulässiger
LP-Relaxation (Gleichung mit 0 ≤ x ≤ 1 lösbar) nachgegangen ist. Zulässigkeit eines Knotens mit k fixierten Variablen und s Einsen: 2s ≤ n ≤ 2(s + n − k).
Zähleinheit: **LP-zulässige Knoten**; **ausgewertete Teilprobleme** = alle geprüften Knoten = 2 · (LP-zulässige) + 1, denn jeder LP-zulässige innere Knoten wertet zwei Kinder aus
(die Formel gilt hier, weil jedes Blatt unzulässig ist). Das zeigt die Grenze dieses einfachen Verfahrens, keine Eigenschaft moderner Löser.
"""

from __future__ import annotations

from math import comb
from typing import NamedTuple


class JeroslowZahlen(NamedTuple):
    lp_zulaessig: int
    ausgewertet: int
    loesung_gefunden: bool


def jeroslow_bb(n: int) -> JeroslowZahlen:
    """Tiefensuche über die Variablen 1..n; Zulässigkeit der LP-Relaxation in geschlossener Form. n muss ungerade sein."""
    if n < 1 or n % 2 == 0:
        raise ValueError("n muss ungerade und mindestens 1 sein")
    zulaessig = 0
    ausgewertet = 1  # die Wurzel
    gefunden = False
    stapel = [(0, 0)]  # (k fixierte Variablen, s Einsen)
    while stapel:
        k, s = stapel.pop()
        zulaessig += 1
        if k == n:
            if 2 * s == n:
                gefunden = True
            continue
        for ds in (1, 0):
            s2, k2 = s + ds, k + 1
            ausgewertet += 1
            if 2 * s2 <= n and n <= 2 * (s2 + n - k2):
                stapel.append((k2, s2))
    return JeroslowZahlen(zulaessig, ausgewertet, gefunden)


def formel_lp_zulaessig(n: int) -> int:
    """C(n+1, (n+1)/2) − 1."""
    if n < 1 or n % 2 == 0:
        raise ValueError("n muss ungerade und mindestens 1 sein")
    return comb(n + 1, (n + 1) // 2) - 1


def formel_ausgewertet(n: int) -> int:
    """2 · (LP-zulässige Knoten) + 1."""
    return 2 * formel_lp_zulaessig(n) + 1


def zaehlung_je_tiefe(n: int) -> int:
    """LP-zulässige Knoten ohne Durchlaufen: Summe über Tiefe k und Einsen s von C(k, s) (zweites Zählverfahren, schnell auch für große n)."""
    if n < 1 or n % 2 == 0:
        raise ValueError("n muss ungerade und mindestens 1 sein")
    gesamt = 0
    for k in range(0, n + 1):
        for s in range(0, k + 1):
            if 2 * s <= n and n <= 2 * (s + n - k):
                gesamt += comb(k, s)
    return gesamt
