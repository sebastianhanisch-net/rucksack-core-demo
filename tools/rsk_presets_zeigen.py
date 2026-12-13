"""Zeigt für jede Voreinstellung die Kennzahlen, die ihr Name und Hilfetext behaupten (nur Ausgabe; die Behauptungen prüft tests/test_claims.py)."""

import os
import sys

import numpy as np

DEMO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, DEMO)

import rsk_algorithm as A  # noqa: E402
import rsk_constants as C  # noqa: E402
import rsk_daten as D  # noqa: E402
import rsk_evaluation as E  # noqa: E402
from rsk_scenario import Settings, effektives_R  # noqa: E402

for name, p in C.PRESETS.items():
    s = Settings(p["klasse"], p["n"], p["R"], p["f"], p["seed"])
    a = A.analysiere(s)
    print(f"== {name}: Knoten {a.bb.knoten}, abgebrochen {a.bb.abgebrochen}, Zellen {a.zellen}, opt {a.opt}, U {a.U}, c {a.inst.c} | {E.verdikt_instanz(a.bb.knoten, a.bb.abgebrochen)[1]}")
    z = D.zelle(s.klasse, s.f, effektives_R(s.klasse, s.R), s.n)
    if z:
        kn = [x[0] for x in z]
        print(f"   Zelle: Anteil weniger {E.lage_in_zelle(a.bb.knoten, kn):.3f}, Median {np.median(kn)}, p25 {np.quantile(kn, 0.25)}, p75 {np.quantile(kn, 0.75)}")
    if name.startswith("Kern"):
        k = A.kern_satz(s)
        print("   Kern:", k.verdikt.gesamt, "| S", [round(x, 3) for x in (k.verdikt.S.median, k.verdikt.S.lo, k.verdikt.S.hi)], "| E", [round(x, 3) for x in (k.verdikt.E.median, k.verdikt.E.lo, k.verdikt.E.hi)], "| Instanzen", len(k.zeilen))
    if name.startswith("Kapazität"):
        st, ok = A.kapazitaets_kurve(s)
        kn = [x.knoten for x in st]
        print("   Kurve:", list(zip([x.f for x in st], kn)), E.verdikt_kapazitaet(kn, [x.abgebrochen for x in st]))
        nm = 0
        for sd in range(9000, 9020):
            st2, _ = A.kapazitaets_kurve(Settings(s.klasse, s.n, s.R, s.f, sd))
            nm += E.verdikt_kapazitaet([x.knoten for x in st2], [x.abgebrochen for x in st2])[0] == "nicht_monoton"
        print("   Zufalls-Seeds 9000 bis 9019 nicht monoton:", nm, "von 20")
