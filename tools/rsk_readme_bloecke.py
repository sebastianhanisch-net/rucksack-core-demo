"""Gibt die Textblöcke aus, die in App und README wortgleich stehen (Kernbotschaft, Annahmentabelle), damit sie in die README übernommen werden (tests/test_claims.py vergleicht beide)."""

import os
import sys

DEMO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, DEMO)

import rsk_daten as D  # noqa: E402
import rsk_formeln as F  # noqa: E402
import rsk_texte as T  # noqa: E402

z = T.kern_zahlen(D.tabellen())
print("=== KERNBOTSCHAFT")
print(T.kernbotschaft(z))
print("=== ANNAHMEN")
print(F.annahmen_markdown(z))
print("=== ENDE")
