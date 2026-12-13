"""Einstellungen und erzeugte Instanz (Zufalls-Seed der Oberfläche = Seed-Basis, Einzelinstanz = Instanz 0 dieser Basis)."""

from __future__ import annotations

from dataclasses import dataclass

import rsk_gen as G
from rsk_sortieren import sortiere_nach_effizienz


@dataclass(frozen=True)
class Settings:
    klasse: str = "stark"
    n: int = 60
    R: int = 1000
    f: int = 50  # Kapazität c = ⌊f % · Σw⌋
    seed: int = 9023


@dataclass(frozen=True)
class Instanz:
    w: tuple[int, ...]  # nach Effizienz absteigend sortiert
    p: tuple[int, ...]
    c: int


def effektives_R(klasse: str, R: int) -> int:
    """„Fast stark“ gibt es erst ab R = 1000 (bei kleinerem R ist r = ⌊R/500⌋ klein, bei R = 100 sogar 0: dieselbe Verteilung wie stark)."""
    return max(R, G.FAST_STARK_AB_R) if klasse == "fast_stark" else R


def erzeuge(s: Settings, inst: int = 0) -> Instanz:
    """Instanz `inst` der Basis `s.seed` (Instanz 0 ist die Einzelinstanz der Oberfläche)."""
    w, p, c = G.instanz(s.klasse, s.n, effektives_R(s.klasse, s.R), s.f, s.seed, inst)
    ws, ps = sortiere_nach_effizienz(w, p)
    return Instanz(tuple(ws), tuple(ps), c)
