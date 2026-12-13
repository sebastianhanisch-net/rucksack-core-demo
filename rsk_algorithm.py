"""Rechnungen der Oberfläche: Einzelinstanz (B&B und DP), Kern an einer Instanz und an 15 Instanzen, Kapazitätskurve.

Jede Rechnung wird vor der Anzeige geprüft: der B&B-Wert muss dem DP-Optimum gleichen (bei Abbruch höchstens), die Kernsuche muss das DP-Optimum treffen.
"""

from __future__ import annotations

from typing import NamedTuple

import rsk_evaluation as E
import rsk_gen as G
from rsk_bb import KNOTENGRENZE, BBErgebnis, bb_knapsack
from rsk_dp import dp_knapsack, dp_loesung
from rsk_kern import KernMessung, kern_des_optimums, kern_messung
from rsk_scenario import Instanz, Settings, effektives_R, erzeuge
from rsk_sortieren import dantzig, sortiere_nach_effizienz

KERN_INSTANZEN = 15
KAPAZITAETS_STUFEN = tuple(range(10, 91, 5))


class Analyse(NamedTuple):
    inst: Instanz
    U: int  # abgerundete Dantzig-Schranke
    b: int  # Bruchelement (Index; n, wenn alles passt)
    rundung: int  # Wert der Rundungslösung
    opt: int  # DP-Optimum (Prüfer)
    zellen: int  # DP-Zellen n·(c+1)
    bb: BBErgebnis
    geprueft: bool  # B&B-Wert gleich DP-Optimum (bei Abbruch höchstens)


def analysiere(s: Settings, knotengrenze: int = KNOTENGRENZE) -> Analyse:
    inst = erzeuge(s)
    return analysiere_instanz(inst, knotengrenze)


def analysiere_instanz(inst: Instanz, knotengrenze: int = KNOTENGRENZE) -> Analyse:
    w, p = list(inst.w), list(inst.p)
    U, b, W, P = dantzig(w, p, inst.c)
    opt, zellen = dp_knapsack(w, p, inst.c)
    bb = bb_knapsack(w, p, inst.c, knotengrenze)
    geprueft = (bb.wert == opt) if not bb.abgebrochen else (bb.wert <= opt)
    return Analyse(inst, U, b, P[b], opt, zellen, bb, geprueft)


class KernAnalyse(NamedTuple):
    messung: KernMessung | None  # None: alles passt, kein Bruchelement
    kern_a: int  # Kern des Optimums [a, b]
    kern_b: int
    geprueft: bool


def kern_an_instanz(inst: Instanz) -> KernAnalyse:
    w, p = list(inst.w), list(inst.p)
    m = kern_messung(w, p, inst.c)
    opt, x = dp_loesung(w, p, inst.c)
    a, b = kern_des_optimums(x)
    return KernAnalyse(m, a, b, m is None or m.suche_wert == m.opt == opt)


class KernSatz(NamedTuple):
    zeilen: tuple[KernMessung, ...]  # je Instanz (ohne Instanzen, in die alles passt)
    verdikt: E.KernVerdikt | None
    geprueft: bool


def kern_satz(s: Settings, m: int = KERN_INSTANZEN) -> KernSatz:
    """m Instanzen der Basis s.seed (Instanzen 0..m−1) derselben Zelle; Verdikt nach K2 und K3."""
    zeilen = []
    for i in range(m):
        inst = erzeuge(s, i)
        km = kern_messung(list(inst.w), list(inst.p), inst.c)
        if km is not None:
            zeilen.append(km)
    if not zeilen:
        return KernSatz((), None, True)
    ok = all(z.suche_wert == z.opt and z.kern_m <= s.n and z.ende <= z.suche for z in zeilen)
    v = E.verdikt_kern([z.suche / z.voll for z in zeilen], [z.ende / z.voll for z in zeilen])
    return KernSatz(tuple(zeilen), v, ok)


class KapStufe(NamedTuple):
    f: int
    c: int
    knoten: int
    abgebrochen: bool


def kapazitaets_kurve(s: Settings, stufen=KAPAZITAETS_STUFEN, knotengrenze: int = KNOTENGRENZE) -> tuple[list[KapStufe], bool]:
    """Dieselben Gegenstände (Instanz 0 der Basis), Kapazität c = ⌊f % · Σw⌋ für jede Stufe f. Rückgabe (Stufen, alle B&B-Werte geprüft)."""
    w0, p0, _ = G.instanz(s.klasse, s.n, effektives_R(s.klasse, s.R), s.f, s.seed, 0)
    ws, ps = sortiere_nach_effizienz(w0, p0)
    out = []
    ok = True
    for f in stufen:
        c = G.kapazitaet(w0, f)
        opt, _ = dp_knapsack(ws, ps, c)
        r = bb_knapsack(ws, ps, c, knotengrenze)
        ok = ok and ((r.wert == opt) if not r.abgebrochen else (r.wert <= opt))
        out.append(KapStufe(f, c, r.knoten, r.abgebrochen))
    return out, ok
