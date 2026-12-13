"""Gibt die Kennzahlen aus daten/rsk_tabellen.json lesbar aus (Hilfe beim Schreiben der README; ändert nichts)."""

import json
import os
import sys

DEMO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, DEMO)

import rsk_texte as T  # noqa: E402

with open(os.path.join(DEMO, "daten", "rsk_tabellen.json"), encoding="utf-8") as fh:
    tab = json.load(fh)

print("== Kippstellen (Klasse, f, R): beob lo hi text")
for e in tab["kipp"]:
    if e["zwilling"]:
        print(e["klasse"], e["f"], e["R"], "ZWILLING", [round(z["median"]) for z in e["zellen"]])
    else:
        print(e["klasse"], e["f"], e["R"], e["beob"], e["lo"], e["hi"], "|", e["text"].replace("**", ""), "| Median", [round(z["median"]) for z in e["zellen"]], "Abbr", [round(z["abbruch"], 2) for z in e["zellen"]])
print("== Streuung", tab["streuung"])
print("== Rauschen", {k: v for k, v in tab["rauschen"].items()})
for kl, v in tab["replik"].items():
    print("== Replik", kl, v["orig"], v["replik"], v["pool"], v["abweichung"], v["quotienten"])
print("== Kern gebündelt")
for kl, v in tab["kern_gebuendelt"].items():
    print(kl, {n: (x["median"], x["max"]) for n, x in v.items()})
print("== Kern Gesamtverdikte je Klasse")
from collections import Counter  # noqa: E402

for kl in tab["kern_gebuendelt"]:
    c = Counter(x["gesamt"] for x in tab["kern"] if x["klasse"] == kl)
    print(kl, dict(c))
print("== Kern S-Verdikt je Klasse", {kl: dict(Counter(x["S"][0] for x in tab["kern"] if x["klasse"] == kl)) for kl in tab["kern_gebuendelt"]})
print("== Kern E-Verdikt je Klasse", {kl: dict(Counter(x["E"][0] for x in tab["kern"] if x["klasse"] == kl)) for kl in tab["kern_gebuendelt"]})
print("== S orig/replik gleich:", tab["kern_s_gleich_orig_replik"], "von", len(tab["kern"]))
print("== Orakel min/max über Zellen", min(x["orakel_median"] for x in tab["kern"]), max(x["orakel_median"] for x in tab["kern"]))
for x in tab["kern"]:
    if x["klasse"] in ("unkorreliert", "teilsumme"):
        print(x["klasse"], x["R"], x["n"], x["gesamt"], x["S"], x["E"])
print("== Kapazität Median")
for e in tab["kapazitaet_median"]:
    print(e["klasse"], e["n"], e["kennung"], e["text"], e["median"], e["abbruch"])
print("== Kapazität fest", tab["kapazitaet_fest"])
print("== Dichte")
for e in tab["dichte"]:
    print(e["n"], e["satz"])
    for z in e["zeilen"]:
        print("  ", z["d"], z["R"], z["median"], z["abbruch"], z["exakt"], z["median_mit"], z["k_mit"], z["median_ohne"], z["k_ohne"])
print("== HiGHS", tab["highs"])
print("== Jeroslow HiGHS", tab["jeroslow_highs"])
print("== kern_zahlen")
z = T.kern_zahlen(tab)
for k, v in z.items():
    if k not in ("highs",):
        print(k, v)
print(T.kernbotschaft(z))
