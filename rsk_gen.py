"""Instanzgenerator der Rucksack-Familie: Klassen nach Pisinger (2005), eine Definition für alle Stücke.

Besitzer ist `rucksack-core-demo` (Stück 1); die Stücke 2 bis 5 kopieren diese Datei nur, soweit sie sie brauchen (als `<präfix>_gen.py`,
gleiche Datei bis auf den Modulnamen der Zufallsquelle in der Importzeile und diese Kopfzeile).
Die Klassen sind an der Vorfassung DIKU-Bericht 03-08 geprüft; die Kapazitätsregel ist eine andere (dort h/(H+1) der Gewichtssumme, h = Nummer der Instanz). Alle Instanzen sind erfunden.

Klassen (d = ⌊R/10⌋, Gewicht w in 1..R):
  unkorreliert  p unabhängig in 1..R             schwach       p in max(1, w − d) .. w + d
  stark         p = w + d                        invers_stark  w = p + d  (p in 1..R)
  fast_stark    p in w + d − r .. w + d + r mit r = ⌊R/500⌋ (erst ab R = 1000 verschieden von „stark“: bei R < 500 ist r = 0)
  teilsumme     p = w
Kapazität c = ⌊f · Σw⌋ mit f = f_pct / 100, mindestens 1. Ganze Zahl in lo..hi = lo + below(hi − lo + 1) (bitgleich mit den Messreihen).
"""

from __future__ import annotations

from rsk_rng import MASK, SplitMix64

KLASSEN = ("unkorreliert", "schwach", "stark", "invers_stark", "fast_stark", "teilsumme")

KLASSEN_ANZEIGE = {
    "unkorreliert": "unkorreliert",
    "schwach": "schwach korreliert",
    "stark": "stark korreliert",
    "invers_stark": "invers stark korreliert",
    "fast_stark": "fast stark korreliert",
    "teilsumme": "Teilsumme (Wert = Gewicht)",
}

# Ab diesem R unterscheidet sich „fast stark“ (r = ⌊R/500⌋ >= 2) spürbar von „stark“; die Oberfläche bietet die Klasse erst ab hier an.
FAST_STARK_AB_R = 1000


def seed_of(*teile: int) -> int:
    """Zufalls-Seed aus mehreren Ganzzahlen, wie in den Messreihen der Pläne (nicht `mix_seed` aus rsk_rng)."""
    s = 0x1234567
    for x in teile:
        s = ((s * 1000003) ^ (int(x) + 0x9E37)) & MASK
    return s


def instanz_seed(basis: int, klasse: str, R: int, n: int, f_pct: int, inst: int = 0) -> int:
    """Zufalls-Seed der Instanz `inst` der Basis `basis` in der Zelle (Klasse, R, n, f)."""
    return seed_of(basis, KLASSEN.index(klasse), R, n, f_pct, inst)


def fast_stark_angeboten(R: int) -> bool:
    return R >= FAST_STARK_AB_R


def erzeuge_gegenstaende(klasse: str, n: int, R: int, rng: SplitMix64) -> tuple[list[int], list[int]]:
    """n Gegenstände (Gewichte, Gewinne), nicht sortiert, in der Reihenfolge der Ziehung."""
    if klasse not in KLASSEN:
        raise ValueError(f"unbekannte Klasse: {klasse!r}")
    if n < 1 or R < 1:
        raise ValueError("n und R müssen mindestens 1 sein")
    d = R // 10
    r = R // 500
    w: list[int] = []
    p: list[int] = []
    for _ in range(n):
        if klasse == "unkorreliert":
            wi = rng.rint(1, R)
            pi = rng.rint(1, R)
        elif klasse == "schwach":
            wi = rng.rint(1, R)
            pi = rng.rint(max(1, wi - d), wi + d)
        elif klasse == "stark":
            wi = rng.rint(1, R)
            pi = wi + d
        elif klasse == "invers_stark":
            pi = rng.rint(1, R)
            wi = pi + d
        elif klasse == "fast_stark":
            wi = rng.rint(1, R)
            pi = rng.rint(wi + d - r, wi + d + r)
        else:  # teilsumme
            wi = rng.rint(1, R)
            pi = wi
        w.append(wi)
        p.append(pi)
    return w, p


def kapazitaet(w: list[int], f_pct: int) -> int:
    """c = ⌊f · Σw⌋ mit f = f_pct / 100, mindestens 1."""
    if not 0 <= f_pct <= 100:
        raise ValueError("f_pct muss in 0..100 liegen")
    return max(1, (sum(w) * f_pct) // 100)


def instanz(klasse: str, n: int, R: int, f_pct: int, basis: int, inst: int = 0) -> tuple[list[int], list[int], int]:
    """Instanz `inst` der Basis `basis` (Zufalls-Seed der Oberfläche = Basis, Einzelinstanz = Instanz 0). Rückgabe (w, p, c), unsortiert."""
    rng = SplitMix64(instanz_seed(basis, klasse, R, n, f_pct, inst))
    w, p = erzeuge_gegenstaende(klasse, n, R, rng)
    return w, p, kapazitaet(w, f_pct)


def teilsumme_R(n: int, d: float) -> int:
    """Wertebereich R = ⌊2^(n/d)⌋ zur Dichte d = n / log2 R (Teilsumme nach Dichte, Stück 1; die Dichte-Definition für Stück 5 gehört Stück 5)."""
    return int(2 ** (n / d))


def teilsumme_dichte_instanz(basis: int, n: int, d: float, inst: int = 0) -> tuple[list[int], list[int], int, int]:
    """Teilsumme-Instanz zur Dichte d: Gewichte in 1..R mit R = ⌊2^(n/d)⌋, p = w, Ziel c = ⌊Σw / 2⌋ (nicht gepflanzt). Rückgabe (w, p, c, R)."""
    R = teilsumme_R(n, d)
    rng = SplitMix64(seed_of(basis, n, int(d * 100), inst))
    w, p = erzeuge_gegenstaende("teilsumme", n, R, rng)
    return w, p, kapazitaet(w, 50), R
