"""Erzeugt `daten/rsk_tabellen.json` aus den Rohdaten `daten/*.csv` (Auswertung der Messläufe von tools/rsk_mess.py).

Aufruf (im Demo-Ordner, Python des Test-venv, `< /dev/null`):
  tools/rsk_make_tables.py            schreibt daten/rsk_tabellen.json
  tools/rsk_make_tables.py --check    rechnet neu und vergleicht mit der Datei (Exit 1 bei Abweichung); die Rohdaten werden nicht neu gemessen

ENTSCHEIDUNGSREGELN (vor den Läufen festgelegt, Wortlaut und Schwellen in rsk_evaluation.py):
 K1 Kippstelle: kleinstes n mit Median der Knoten >= 10^4 oder Abbruchanteil >= 0,5; Bootstrap 1000 Ziehungen der Instanzen je n-Zelle (Zufalls-Seed 100001), 80-%-Intervall.
    „fast stark“ zählt nur ab R = 1000; die Zelle fast stark bei R = 100 ist wegen r = 0 dieselbe Verteilung wie stark und dient nur als Zwillingszelle für das Rauschen.
 K2/K3 Kernverdikt je Zelle (Klasse x R x n) über 30 Instanzen (15 Original + 15 Wiederholung, getrennt ausgewiesen); Bootstrap-Zufalls-Seed 100003.
 K4/K5 Kapazität: Mediane je f; Rauschband Faktor 5.   K6 Teilsumme: schwer, wenn Median >= 10^4 oder Abbruchanteil >= 0,5.
 Wiederholung bestätigt die Kippstelle einer Klasse (R = 1000, f = 50 %), wenn sie um höchstens eine Rasterstufe abweicht; das Rauschen zweier Mediane aus je 40 Instanzen derselben Verteilung
 ist der größte beobachtete Quotient (Wiederholung gegen Original, Zwillingszelle). Wiederholung bestätigt das S-Verdikt der Kernmessung, wenn es in mindestens 44 von 48 Zellen gleich ist.
Letzte Zeile: GESAMT: <n> Prüfungen, <m> Fehler.
"""

from __future__ import annotations

import json
import os
import sys
from collections import defaultdict

import numpy as np

DEMO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, DEMO)

import rsk_daten as D  # noqa: E402
import rsk_evaluation as E  # noqa: E402
import rsk_gen as G  # noqa: E402

RASTER = [20, 40, 60, 80, 100, 150]
PFAD = os.path.join(DEMO, "daten", "rsk_tabellen.json")
pruef = 0
fehler = 0


def pruefe(bed: bool, text: str) -> None:
    global pruef, fehler
    pruef += 1
    if not bed:
        fehler += 1
        print("FEHLER:", text, flush=True)


def r6(x) -> float:
    return round(float(x), 6)


def zellstat(lst: list[tuple[int, int]]) -> dict:
    kn = np.array([x[0] for x in lst], dtype=float)
    ab = [x[1] for x in lst]
    q = np.quantile(kn, [0.1, 0.25, 0.5, 0.75, 0.9])
    return {
        "p10": r6(q[0]), "p25": r6(q[1]), "median": r6(q[2]), "p75": r6(q[3]), "p90": r6(q[4]),
        "abbruch": r6(np.mean(ab)), "anteil_kipp": r6(np.mean(kn >= E.KIPP_KNOTEN)), "m": len(lst),
    }


def tab_kipp() -> dict:
    z = D.zellen_knoten()
    zr = D.zellen_knoten(("klassen_replik",))
    kipp = []
    schluessel = sorted({(k, f, R) for (k, f, R, n) in z}, key=lambda t: (G.KLASSEN.index(t[0]), t[1], t[2]))
    for (kl, f, R) in schluessel:
        je_n = [z[(kl, f, R, n)] for n in RASTER]
        zwilling = kl == "fast_stark" and R == 100
        eintrag = {"klasse": kl, "f": f, "R": R, "n": RASTER, "zellen": [zellstat(x) for x in je_n], "zwilling": zwilling}
        if not zwilling:
            beob, lo, hi = E.kippstufen_bootstrap(je_n)
            eintrag.update({"beob": beob, "lo": lo, "hi": hi, "text": E.verdikt_kipp(lo, hi, RASTER)[1]})
        kipp.append(eintrag)
    # Streuung p90/p10 (Zellen n >= 60)
    streuung = {}
    for kl in G.KLASSEN:
        g = a = 0
        for e in kipp:
            if e["klasse"] != kl or e["zwilling"]:
                continue
            for n, s in zip(e["n"], e["zellen"]):
                if n >= 60:
                    g += 1
                    a += int(s["p90"] / max(s["p10"], 1.0) >= 100)
        streuung[kl] = [a, g]
    # Wiederholung (R = 1000, f = 50)
    replik = {}
    quot = []
    for kl in ("stark", "invers_stark", "fast_stark"):
        zo = [z[(kl, 50, 1000, n)] for n in RASTER]
        zp = [zr[(kl, 50, 1000, n)] for n in RASTER]
        bo, bp = E.kippstufen_bootstrap(zo), E.kippstufen_bootstrap(zp)
        pool = [a + b for a, b in zip(zo, zp)]
        bpool = E.kippstufen_bootstrap(pool)
        qs = []
        for i in range(len(RASTER)):
            ma, mb = float(np.median([x[0] for x in zo[i]])), float(np.median([x[0] for x in zp[i]]))
            qs.append(r6(max(ma, mb) / min(ma, mb)))
        quot.extend(qs)
        replik[kl] = {"orig": list(bo), "replik": list(bp), "pool": list(bpool), "abweichung": abs(bo[0] - bp[0]), "quotienten": qs,
                      "zellen_replik": [zellstat(x) for x in zp], "anteil_kipp_pool": [r6(np.mean([x[0] >= E.KIPP_KNOTEN for x in p])) for p in pool]}
    zw = []
    for n in RASTER:
        a = float(np.median([x[0] for x in z[("stark", 50, 100, n)]]))
        b = float(np.median([x[0] for x in z[("fast_stark", 50, 100, n)]]))
        zw.append(r6(max(a, b) / min(a, b)))
    rauschen = {"zwilling": zw, "replik_zellen_ueber_5": int(sum(q > E.RAUSCHBAND for q in quot)), "replik_zellen": len(quot),
                "max": r6(max(max(zw), max(quot))), "max_replik": r6(max(quot)), "max_zwilling": r6(max(zw))}
    return {"kipp": kipp, "streuung": streuung, "replik": replik, "rauschen": rauschen}


def tab_kern() -> dict:
    zellen = {"orig": defaultdict(list), "replik": defaultdict(list), "pool": defaultdict(list)}
    for r in D.kern_zeilen():
        zellen[r["satz"]][(r["klasse"], r["R"], r["n"])].append(r)
        zellen["pool"][(r["klasse"], r["R"], r["n"])].append(r)
        pruefe(r["suche_wert"] == r["opt"] and r["kern_m"] <= r["n"] and r["ende"] <= r["suche"], f"Kernzeile {r['klasse']} {r['R']} {r['n']}")
    keys = sorted(zellen["pool"], key=lambda k: (G.KLASSEN.index(k[0]), k[1], k[2]))
    pruefe(len(keys) == 48, "48 Kernzellen")
    out = []
    gleich = 0
    for k in keys:
        lst = zellen["pool"][k]
        pruefe(len(zellen["orig"][k]) == 15 and len(zellen["replik"][k]) == 15, f"je 15 Instanzen {k}")
        v = E.verdikt_kern([r["suche"] / r["voll"] for r in lst], [r["ende"] / r["voll"] for r in lst])
        so = E.verdikt_groesse([r["suche"] / r["voll"] for r in zellen["orig"][k]]).art
        sr = E.verdikt_groesse([r["suche"] / r["voll"] for r in zellen["replik"][k]]).art
        gleich += int(so == sr)
        out.append({
            "klasse": k[0], "R": k[1], "n": k[2], "m": len(lst), "gesamt": v.gesamt,
            "S": [v.S.art, r6(v.S.median), r6(v.S.lo), r6(v.S.hi), r6(v.S.anteil_ueber_1)],
            "E": [v.E.art, r6(v.E.median), r6(v.E.lo), r6(v.E.hi), r6(v.E.anteil_ueber_1)],
            "S_orig": so, "S_replik": sr,
            "kern_m_median": r6(np.median([r["kern_m"] for r in lst])), "kern_m_max": max(r["kern_m"] for r in lst),
            "orakel_median": r6(np.median([r["orakel"] / r["voll"] for r in lst])),
            "suche_ueber_voll": sum(r["suche"] > r["voll"] for r in lst), "ende_ueber_voll": sum(r["ende"] > r["voll"] for r in lst),
        })
    # Kerngröße je Klasse und n (R gebündelt, 60 Instanzen)
    gebuendelt = {}
    for kl in G.KLASSEN:
        gebuendelt[kl] = {}
        for n in (50, 100, 200, 400):
            m = [r["kern_m"] for k in keys if k[0] == kl and k[2] == n for r in zellen["pool"][k]]
            gebuendelt[kl][str(n)] = {"median": r6(np.median(m)), "max": max(m), "instanzen": len(m)}
    return {"kern": out, "kern_gebuendelt": gebuendelt, "kern_s_gleich_orig_replik": gleich}


def tab_kapazitaet() -> dict:
    z = D.kapazitaets_zellen()
    out = []
    for kl in ("unkorreliert", "stark", "invers_stark"):
        for n in (60, 100):
            fs = sorted(f for (k, nn, f) in z if k == kl and nn == n)
            med = [float(np.median([x[0] for x in z[(kl, n, f)]])) for f in fs]
            ab = [float(np.mean([x[1] for x in z[(kl, n, f)]])) for f in fs]
            kennung, text = E.verdikt_kapazitaet_median(med, ab)
            out.append({"klasse": kl, "n": n, "f": fs, "median": [r6(m) for m in med], "abbruch": [r6(a) for a in ab], "kennung": kennung, "text": text})
    fest = []
    for kl in ("stark", "unkorreliert", "invers_stark"):
        rows = [r for r in D.zeilen("kapazitaet_fest") if r["klasse"] == kl]
        kn = np.array([r["knoten"] for r in rows])
        d = np.diff(kn)
        imax, imin = int(np.argmax(kn)), int(np.argmin(kn))
        fest.append({
            "klasse": kl, "schritte": len(rows), "abgebrochen": int(sum(r["abgebrochen"] for r in rows)), "summe_w": rows[0]["summe_w"],
            "min": int(kn.min()), "min_f": rows[imin]["f_promille"] / 10, "max": int(kn.max()), "max_f": rows[imax]["f_promille"] / 10, "median": r6(np.median(kn)),
            "steigend": int((d > 0).sum()), "fallend": int((d < 0).sum()), "gleich": int((d == 0).sum()),
            "lokale_max": int(sum(1 for i in range(1, len(kn) - 1) if kn[i] > kn[i - 1] and kn[i] >= kn[i + 1])),
        })
    return {"kapazitaet_median": out, "kapazitaet_fest": fest}


def tab_dichte() -> dict:
    z = defaultdict(list)
    for r in D.zeilen("teilsumme_dichte"):
        z[(r["n"], r["d"])].append(r)
        pruefe(r["knoten"] <= E.KNOTENGRENZE + 1 and (r["abgebrochen"] or r["bb_best"] == r["mitm"]), f"Dichtezeile {r['n']} {r['d']}")
    out = []
    for n in sorted({k[0] for k in z}):
        zeilen = []
        for d in sorted({k[1] for k in z if k[0] == n}):
            lst = z[(n, d)]
            kn = np.array([r["knoten"] for r in lst], dtype=float)
            ab = float(np.mean([r["abgebrochen"] for r in lst]))
            mit = [r["knoten"] for r in lst if r["exakt"]]
            ohne = [r["knoten"] for r in lst if not r["exakt"]]
            q = np.quantile(kn, [0.1, 0.5, 0.9])
            zeilen.append({
                "d": d, "R": lst[0]["R"], "exakt": len(mit), "m": len(lst), "median": r6(q[1]), "p10": r6(q[0]), "p90": r6(q[2]), "abbruch": r6(ab),
                "median_mit": r6(np.median(mit)) if mit else None, "k_mit": len(mit), "median_ohne": r6(np.median(ohne)) if ohne else None, "k_ohne": len(ohne),
                "schwer": bool(E.schwer_fuer_bb(q[1], ab)),
            })
        out.append({"n": n, "zeilen": zeilen, "satz": E.verdikt_teilsumme([(x["d"], x["median"], x["abbruch"]) for x in zeilen])})
    return {"dichte": out}


def tab_highs() -> dict:
    z = defaultdict(list)
    for r in D.zeilen("highs_rucksack"):
        z[(r["klasse"], r["n"])].append(r)
    out = []
    for kl in ("unkorreliert", "stark", "invers_stark"):
        for n in (60, 100):
            lst = z[(kl, n)]
            kn = np.array([r["knoten"] for r in lst], dtype=float)
            out.append({
                "klasse": kl, "n": n, "m": len(lst), "median": r6(np.median(kn)), "p10": r6(np.quantile(kn, 0.1)), "p90": r6(np.quantile(kn, 0.9)), "max": int(kn.max()),
                "nicht_optimal": int(sum(1 - r["optimal"] for r in lst)), "sekunden_median": r6(np.median([r["sekunden"] for r in lst])),
            })
    jer = []
    zj = defaultdict(list)
    for r in D.zeilen("highs_jeroslow"):
        zj[(r["n"], r["presolve"])].append(r)
    for (n, pre), lst in sorted(zj.items(), key=lambda t: (t[0][0], t[0][1] != "an")):
        jer.append({"n": n, "presolve": pre, "laeufe": len(lst), "infeasible": sum(r["status"] == "Infeasible" for r in lst),
                    "knoten_min": min(r["knoten"] for r in lst), "knoten_max": max(r["knoten"] for r in lst)})
    return {"highs": out, "jeroslow_highs": jer}


def alles() -> dict:
    t: dict = {}
    for teil in (tab_kipp, tab_kern, tab_kapazitaet, tab_dichte, tab_highs):
        t.update(teil())
    # Rohprüfung: B&B-Wert gleich DP, wenn nicht abgebrochen; sonst höchstens DP
    for name in ("klassen_f50", "klassen_f25_75", "klassen_replik", "kapazitaet_f"):
        for r in D.zeilen(name):
            pruefe((not r["abgebrochen"] and r["bb_best"] == r["opt_dp"]) or (r["abgebrochen"] and r["bb_best"] <= r["opt_dp"]), f"B&B gegen DP {name} {r['klasse']} {r['n']}")
    return json.loads(json.dumps(t, ensure_ascii=False))


def main() -> int:
    neu = alles()
    if "--check" in sys.argv:
        with open(PFAD, encoding="utf-8") as fh:
            alt = json.load(fh)
        gleich = alt == neu
        pruefe(gleich, "daten/rsk_tabellen.json weicht von der Neuberechnung ab")
        if not gleich:
            for k in neu:
                if alt.get(k) != neu[k]:
                    print("  Abschnitt weicht ab:", k)
    else:
        with open(PFAD, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(neu, fh, ensure_ascii=False, indent=1, sort_keys=True)
            fh.write("\n")
        print("geschrieben:", PFAD)
    print(f"GESAMT: {pruef} Prüfungen, {fehler} Fehler (Rohdaten gegen DP, Zellenzahlen, Neuberechnung der Tabellen)")
    return 1 if fehler else 0


if __name__ == "__main__":
    raise SystemExit(main())
