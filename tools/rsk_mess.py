"""Messläufe zu den Befunden der Demo (alles mit den Modulen der Demo und SplitMix64; Rohdaten nach daten/*.csv).

Aufruf (im Demo-Ordner, Python des Test-venv, `< /dev/null`, OMP_NUM_THREADS=1):
  tools/rsk_mess.py klassen <csv> --R 100,1000,10000 --n 20,40,60,80,100,150 --klassen alle --reps 40 --f 50 --basis 510000
  tools/rsk_mess.py kern <csv> --R 1000,10000 --n 50,100,200,400 --klassen alle --reps 15 --f 50 --basis 520000
  tools/rsk_mess.py fest <csv>                      eine feste Instanz je Klasse, Kapazität in 181 Schritten
  tools/rsk_mess.py dichte <csv> --n 20,30,40 --d 0.8,1,1.25,1.5,2,3,4 --reps 20 --basis 530000
  tools/rsk_mess.py highs <csv>                     HiGHS (highspy, threads = 1) an denselben Instanzen wie `klassen` (R = 1000, f = 50, Basis 510000)
  tools/rsk_mess.py jeroslow <csv>                  HiGHS an der Jeroslow-Parität, Presolve an und aus
Jede Zeile wird nachgeprüft (B&B-Wert gegen DP, Kernsuche gegen DP, Teilsumme gegen Meet-in-the-middle); die letzte Zeile heißt `GESAMT: <n> Prüfungen, <m> Fehler`.

Entscheidungsregeln stehen in rsk_evaluation.py (Kopf) und im Kopf der Auswertung (tools/rsk_make_tables.py); Seed-Basen: Messreihen 510000, 520000, 530000, 540000 (Plan),
Wiederholung mit neuen Zufalls-Seeds 100000, Abstimmung (Voreinstellungen) ab 9000. Sekunden sind nur Richtwerte und stehen nicht in den Rohdaten, außer bei HiGHS.
"""

from __future__ import annotations

import argparse
import os
import sys
import time

DEMO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, DEMO)

import numpy as np  # noqa: E402

import rsk_gen as G  # noqa: E402
import rsk_kern as K  # noqa: E402
from rsk_bb import bb_knapsack  # noqa: E402
from rsk_dp import dp_knapsack  # noqa: E402
from rsk_rng import SplitMix64  # noqa: E402
from rsk_sortieren import praefix_summen, sortiere_nach_effizienz  # noqa: E402
from rsk_teilsumme import mitm_best  # noqa: E402

LIMIT = 1_000_000
pruef = 0
fehler = 0


def pruefe(bed: bool, text: str) -> None:
    global pruef, fehler
    pruef += 1
    if not bed:
        fehler += 1
        print("FEHLER:", text, flush=True)


def selbsttest(anzahl: int = 300) -> None:
    """B&B, Kernsuche und Meet-in-the-middle gegen die DP auf kleinen Instanzen aller Klassen (vor jedem Lauf)."""
    for ki, kl in enumerate(G.KLASSEN):
        for inst in range(anzahl // len(G.KLASSEN)):
            n = 6 + inst % 15
            R = (20, 100, 1000)[inst % 3]
            f = (20, 50, 80)[(inst // 3) % 3]
            w, p, c = G.instanz(kl, n, R, f, 999, inst)
            ws, ps = sortiere_nach_effizienz(w, p)
            opt, _ = dp_knapsack(ws, ps, c)
            r = bb_knapsack(ws, ps, c, 10**7)
            pruefe(not r.abgebrochen and r.wert == opt, f"Selbsttest B&B {kl} {inst}")
            km = K.kern_messung(ws, ps, c)
            if km is not None:
                pruefe(km.suche_wert == opt, f"Selbsttest Kernsuche {kl} {inst}")
            if kl == "teilsumme":
                pruefe(mitm_best(ws, c) == opt, f"Selbsttest MITM {inst}")


def liste(text: str, art=int) -> list:
    return [art(x) for x in text.split(",")]


def schreibe(pfad: str, kopf: str, zeilen) -> None:
    with open(pfad, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(kopf + "\n")
        for z in zeilen:
            fh.write(z + "\n")


def lauf_klassen(a) -> None:
    kls = list(G.KLASSEN) if a.klassen == "alle" else a.klassen.split(",")
    zeilen = []
    for kl in kls:
        for f in liste(a.f):
            for R in liste(a.R):
                for n in liste(a.n):
                    for inst in range(a.reps):
                        w, p, c = G.instanz(kl, n, R, f, a.basis, inst)
                        ws, ps = sortiere_nach_effizienz(w, p)
                        opt, zellen = dp_knapsack(ws, ps, c)
                        r = bb_knapsack(ws, ps, c, LIMIT)
                        pruefe((not r.abgebrochen and r.wert == opt) or (r.abgebrochen and r.wert <= opt), f"B&B gegen DP {kl} R={R} n={n} f={f} inst={inst}")
                        zeilen.append(f"{kl},{R},{n},{f},{inst},{c},{opt},{zellen},{r.wert},{r.knoten},{int(r.abgebrochen)}")
        print(f"{kl} fertig", flush=True)
    schreibe(a.csv, "klasse,R,n,f_pct,inst,c,opt_dp,zellen,bb_best,knoten,abgebrochen", zeilen)


def lauf_kern(a) -> None:
    kls = list(G.KLASSEN) if a.klassen == "alle" else a.klassen.split(",")
    zeilen = []
    for kl in kls:
        for R in liste(a.R):
            for n in liste(a.n):
                for inst in range(a.reps):
                    w, p, c = G.instanz(kl, n, R, a.f, a.basis, inst)
                    ws, ps = sortiere_nach_effizienz(w, p)
                    m = K.kern_messung(ws, ps, c)
                    if m is None:
                        continue
                    pruefe(m.suche_wert == m.opt and m.kern_m <= n and m.ende <= m.suche, f"Kernsuche gegen DP {kl} R={R} n={n} inst={inst}")
                    if m.kern_k > 0:  # Minimalität: das Fenster k*−1 erreicht das Optimum nicht
                        W, P = praefix_summen(ws, ps)
                        pruefe(K.window_dp(ws, ps, W, P, c, m.b, m.kern_k - 1)[0] < m.opt, f"Minimalität {kl} R={R} n={n} inst={inst}")
                    zeilen.append(
                        f"{kl},{R},{n},{a.f},{inst},{m.c},{m.b},{m.opt},{m.voll},{m.kern_m},{m.kern_k},{m.orakel},{m.suche},{m.ende},{m.runden},{m.fenster_end},{m.pruefungen},{m.suche_wert}"
                    )
        print(f"{kl} fertig", flush=True)
    schreibe(a.csv, "klasse,R,n,f_pct,inst,c,b,opt,voll,kern_m,kern_k,orakel,suche,ende,runden,fenster_end,tests,suche_wert", zeilen)


def lauf_fest(a) -> None:
    zeilen = []
    n, R = 50, 1000
    for kl in ("stark", "unkorreliert", "invers_stark"):
        rng = SplitMix64(G.seed_of(540000, G.KLASSEN.index(kl), n, R))
        w, p = G.erzeuge_gegenstaende(kl, n, R, rng)
        ws, ps = sortiere_nach_effizienz(w, p)
        for ft in range(50, 951, 5):  # Promille
            c = max(1, (sum(w) * ft) // 1000)
            opt, _ = dp_knapsack(ws, ps, c)
            r = bb_knapsack(ws, ps, c, LIMIT)
            pruefe((not r.abgebrochen and r.wert == opt) or (r.abgebrochen and r.wert <= opt), f"fest {kl} {ft}")
            zeilen.append(f"{kl},{n},{R},{sum(w)},{ft},{c},{r.knoten},{int(r.abgebrochen)}")
    schreibe(a.csv, "klasse,n,R,summe_w,f_promille,c,knoten,abgebrochen", zeilen)


def lauf_dichte(a) -> None:
    zeilen = []
    for n in liste(a.n):
        for d in liste(a.d, float):
            for inst in range(a.reps):
                w, p, c, R = G.teilsumme_dichte_instanz(a.basis, n, d, inst)
                ws, ps = sortiere_nach_effizienz(w, p)
                wahr = mitm_best(ws, c)
                r = bb_knapsack(ws, ps, c, LIMIT)
                pruefe((not r.abgebrochen and r.wert == wahr) or (r.abgebrochen and r.wert <= wahr), f"Dichte n={n} d={d} inst={inst}")
                zeilen.append(f"{n},{d},{R},{inst},{c},{wahr},{int(wahr == c)},{r.knoten},{int(r.abgebrochen)},{r.wert}")
        print(f"n={n} fertig", flush=True)
    schreibe(a.csv, "n,d,R,inst,c,mitm,exakt,knoten,abgebrochen,bb_best", zeilen)


def lauf_highs(a) -> None:
    import highspy  # noqa: PLC0415

    def loese(w, p, c, limit_s):
        n = len(w)
        h = highspy.Highs()
        h.setOptionValue("output_flag", False)
        h.setOptionValue("threads", 1)
        h.setOptionValue("mip_rel_gap", 0.0)
        h.setOptionValue("mip_abs_gap", 0.0)
        h.setOptionValue("time_limit", float(limit_s))
        for _ in range(n):
            h.addVar(0.0, 1.0)
        h.changeColsIntegrality(n, np.arange(n, dtype=np.int32), np.array([highspy.HighsVarType.kInteger] * n))
        h.changeColsCost(n, np.arange(n, dtype=np.int32), np.array([-float(x) for x in p]))
        h.addRow(-highspy.kHighsInf, float(c), n, np.arange(n, dtype=np.int32), np.array([float(x) for x in w]))
        t0 = time.perf_counter()
        h.run()
        dt = time.perf_counter() - t0
        status = h.modelStatusToString(h.getModelStatus())
        xi = [int(round(v)) for v in np.array(h.getSolution().col_value)]
        return status, int(h.getInfo().mip_node_count), dt, xi

    zeilen = []
    for kl in ("unkorreliert", "stark", "invers_stark"):
        for n in (60, 100):
            for inst in range(10):
                w, p, c = G.instanz(kl, n, 1000, 50, 510000, inst)
                ws, ps = sortiere_nach_effizienz(w, p)
                opt, _ = dp_knapsack(ws, ps, c)
                status, kn, dt, xi = loese(ws, ps, c, 5)
                gew = sum(x * y for x, y in zip(xi, ws))
                wert = sum(x * y for x, y in zip(xi, ps))
                pruefe(gew <= c, f"HiGHS zulässig {kl} {n} {inst}")
                pruefe((status == "Optimal" and wert == opt) or (status != "Optimal" and wert <= opt), f"HiGHS Wert {kl} {n} {inst}")
                zeilen.append(f"{kl},{n},{inst},{status},{kn},{int(status == 'Optimal')},{dt:.4f}")
        print(f"{kl} fertig", flush=True)
    schreibe(a.csv, "klasse,n,inst,status,knoten,optimal,sekunden", zeilen)


def lauf_jeroslow(a) -> None:
    import highspy  # noqa: PLC0415

    def lauf(n, presolve):
        h = highspy.Highs()
        h.setOptionValue("output_flag", False)
        h.setOptionValue("threads", 1)
        h.setOptionValue("presolve", "on" if presolve else "off")
        h.setOptionValue("mip_rel_gap", 0.0)
        for _ in range(n):
            h.addVar(0.0, 1.0)
        h.changeColsIntegrality(n, np.arange(n, dtype=np.int32), np.array([highspy.HighsVarType.kInteger] * n))
        h.addRow(float(n), float(n), n, np.arange(n, dtype=np.int32), np.full(n, 2.0))
        h.run()
        return h.modelStatusToString(h.getModelStatus()), int(h.getInfo().mip_node_count)

    zeilen = []
    for n in (9, 15, 21, 27, 41):
        for presolve in (True, False):
            for lauf_nr in range(5):
                status, kn = lauf(n, presolve)
                pruefe(status == "Infeasible", f"Jeroslow n={n} presolve={presolve}")
                zeilen.append(f"{n},{'an' if presolve else 'aus'},{lauf_nr},{status},{kn}")
    schreibe(a.csv, "n,presolve,lauf,status,knoten", zeilen)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("art", choices=["klassen", "kern", "fest", "dichte", "highs", "jeroslow"])
    ap.add_argument("csv")
    ap.add_argument("--R", default="1000")
    ap.add_argument("--n", default="60")
    ap.add_argument("--klassen", default="alle")
    ap.add_argument("--reps", type=int, default=40)
    ap.add_argument("--f", default="50")
    ap.add_argument("--d", default="1")
    ap.add_argument("--basis", type=int, default=510000)
    a = ap.parse_args()
    t0 = time.perf_counter()
    selbsttest()
    print(f"Selbsttest: {pruef} Prüfungen, {fehler} Fehler", flush=True)
    if a.art == "kern":
        a.f = int(a.f)
    {"klassen": lauf_klassen, "kern": lauf_kern, "fest": lauf_fest, "dichte": lauf_dichte, "highs": lauf_highs, "jeroslow": lauf_jeroslow}[a.art](a)
    print(f"GESAMT: {pruef} Prüfungen, {fehler} Fehler ({a.art}: Selbsttest und Zeilenprüfung gegen DP, Meet-in-the-middle bzw. Löserstatus)")
    print(f"Laufzeit {time.perf_counter() - t0:.1f} s")
    return 1 if fehler else 0


if __name__ == "__main__":
    raise SystemExit(main())
