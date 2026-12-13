"""Teilsumme (Wert = Gewicht) als Prüfer für den Absatz-Reiter „Teilsumme nach Dichte“: größte erreichbare Summe bis c per Meet-in-the-middle.

**Dichte** d = n ÷ log₂ R (Wertebereich R = ⌊2^(n/d)⌋): kleine Dichte heißt wenige, sehr große Zahlen. Das Ziel ist hier c = ⌊Σw ÷ 2⌋ (nicht gepflanzt); die Definition von
„Erfolg“ und „Dichte“ für gepflanzte Ziele und Gitterverfahren gehört der Demo `teilsumme-gitter-demo` (Stück 5 der Reihe), nicht diesem Stück.
"""

from __future__ import annotations

import numpy as np

MITM_N_MAX = 40


def _summen(ws: list[int]) -> np.ndarray:
    a = np.zeros(1, dtype=np.int64)
    for x in ws:
        a = np.concatenate([a, a + x])
    return a


def mitm_best(w: list[int], c: int) -> int:
    """Größte Teilsumme der Gewichte, die höchstens c beträgt (Meet-in-the-middle; n <= 40, Summen < 2^62)."""
    n = len(w)
    if n > MITM_N_MAX:
        raise ValueError("Meet-in-the-middle hier nur bis n = 40")
    if sum(w) >= (1 << 62):
        raise ValueError("Summen zu groß für int64")
    h = n // 2
    links = _summen(w[:h])
    rechts = np.sort(_summen(w[h:]))
    ziel = c - links
    ok = ziel >= 0
    idx = np.searchsorted(rechts, ziel[ok], side="right") - 1
    kand = links[ok] + rechts[idx]
    return int(kand.max()) if kand.size else 0
