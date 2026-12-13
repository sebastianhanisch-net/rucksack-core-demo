"""Herkunftsnachweis der gemeinsamen Module: rsk_rng, rsk_gen, rsk_dp gegen die Messbasis der Planung (nur lokal, überspringt sich ohne die Planungsordner).

Die Messbasis `rucksack-planung/vormessung/ep/v01_basis.py` ist der unabhängig geschriebene Code, mit dem die Messreihen des Plans gerechnet wurden. Die Module der
Demo müssen dieselben Instanzen und dieselben Optima liefern (bitgleich). Die eingefrorenen Werte in `tests/test_gemeinsame_module.py` stammen aus diesem Lauf.

Aufruf (im Demo-Ordner): <Python des Test-venv> -X utf8 -B tools/rsk_pruefe_gegen_messbasis.py --werte < /dev/null
  --werte  gibt zusätzlich die Werte aus, die in den Test eingefroren sind.
Letzte Zeile: GESAMT: <n> Prüfungen, <m> Fehler.
"""

from __future__ import annotations

import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
DEMO = os.path.dirname(HIER)
MESS = os.path.join(os.path.dirname(DEMO), "rucksack-planung", "vormessung", "ep")
sys.path.insert(0, DEMO)

pruef = 0
fehler = 0


def pruefe(bed: bool, text: str) -> None:
    global pruef, fehler
    pruef += 1
    if not bed:
        fehler += 1
        print("FEHLER:", text)


def main() -> int:
    if not os.path.isdir(MESS):
        print("Planungsordner nicht gefunden: übersprungen")
        return 0
    sys.path.insert(0, MESS)
    import v01_basis as mb  # noqa: PLC0415

    import rsk_dp
    import rsk_gen
    import rsk_rng

    werte = "--werte" in sys.argv

    # Folge und Ganzzahlziehung
    for seed in (0, 1, 12345, 2**63 + 5, rsk_gen.seed_of(9000, 2, 1000, 60, 50, 0)):
        a, b = rsk_rng.SplitMix64(seed), mb.SplitMix64(seed)
        pruefe(all(a.next_u64() == b.next_u64() for _ in range(200)), f"Folge gleich, Zufalls-Seed {seed}")
    a, b = rsk_rng.SplitMix64(777), mb.SplitMix64(777)
    pruefe(all(a.rint(1, 1000) == b.rint(1, 1000) and a.randint(-5, 5) == b.rint(-5, 5) for _ in range(300)), "rint = randint = Messbasis")
    pruefe(rsk_gen.seed_of(9000, 2, 1000, 60, 50, 0) == mb.seed_of(9000, 2, 1000, 60, 50, 0), "seed_of gleich")

    # Instanzen: alle Klassen, mehrere Zellen
    zaehl = 0
    for kl in rsk_gen.KLASSEN:
        for R in (100, 1000, 10000):
            for n in (1, 7, 60):
                for f in (10, 50, 90):
                    for inst in (0, 3):
                        w, p, c = rsk_gen.instanz(kl, n, R, f, 9000, inst)
                        rng = mb.SplitMix64(mb.seed_of(9000, mb.KLASSEN.index(kl), R, n, f, inst))
                        w2, p2 = mb.gen_knapsack(kl, n, R, rng)
                        zaehl += 1
                        pruefe(w == w2 and p == p2 and c == mb.kapazitaet(w2, f), f"Instanz {kl} R={R} n={n} f={f} inst={inst}")
    pruefe(mb.KLASSEN == list(rsk_gen.KLASSEN), "gleiche Klassenreihenfolge")

    # DP gegen Messbasis-DP und gegen Aufzählung/Rückverfolgung
    for kl in rsk_gen.KLASSEN:
        for n in (5, 12, 40):
            w, p, c = rsk_gen.instanz(kl, n, 100, 50, 9001, 1)
            o1, z1 = rsk_dp.dp_knapsack(w, p, c)
            o2, z2 = mb.dp_knapsack(w, p, c)
            pruefe((o1, z1) == (o2, z2), f"DP gleich {kl} n={n}")
            o3, x = rsk_dp.dp_loesung(w, p, c)
            pruefe(o3 == o1 and sum(a * b for a, b in zip(x, w)) <= c and sum(a * b for a, b in zip(x, p)) == o1, f"Rückverfolgung {kl} n={n}")

    # Teilsumme nach Dichte
    w, p, c, R = rsk_gen.teilsumme_dichte_instanz(530000, 20, 1.25, 4)
    rng = mb.SplitMix64(mb.seed_of(530000, 20, int(1.25 * 100), 4))
    w2, p2 = mb.gen_knapsack("teilsumme", 20, int(2 ** (20 / 1.25)), rng)
    pruefe(w == w2 and R == 65536 and c == mb.kapazitaet(w2, 50), "Teilsumme-Dichte-Instanz gleich")

    if werte:
        r = rsk_rng
        print("W u64_seed0 =", r.SplitMix64(0).next_u64())
        print("W mix_seed_1_2_3 =", r.mix_seed(1, 2, 3))
        print("W mix_seed_51000_20_20_0 =", r.mix_seed(51000, 20, 20, 0))
        print("W rand_bits_7_40 =", r.rand_bits(r.SplitMix64(7), 40))
        print("W rand_bits_7_130 =", r.rand_bits(r.SplitMix64(7), 130))
        print("W seed_of_9000_2_1000_60_50_0 =", rsk_gen.seed_of(9000, 2, 1000, 60, 50, 0))
        for kl, n, R, f, s in (("stark", 8, 100, 50, 9000), ("unkorreliert", 6, 100, 50, 9000), ("schwach", 6, 100, 50, 9001), ("invers_stark", 6, 100, 50, 9000),
                               ("fast_stark", 6, 1000, 50, 9000), ("teilsumme", 6, 100, 50, 9000)):
            w, p, c = rsk_gen.instanz(kl, n, R, f, s)
            print(f"W instanz({kl}, n={n}, R={R}, f={f}, basis={s}) = w {w} p {p} c {c} dp {rsk_dp.dp_wert(w, p, c)}")
        w, p, c = rsk_gen.instanz("stark", 60, 1000, 50, 9023)
        print("W stark60 9023: Σw", sum(w), "c", c, "dp", rsk_dp.dp_wert(w, p, c), "zellen", rsk_dp.zellen(60, c))
        w, p, c, R = rsk_gen.teilsumme_dichte_instanz(530000, 20, 1.25, 4)
        print("W teilsumme_dichte(530000, 20, 1.25, 4) = R", R, "c", c, "w", w)

    print(f"GESAMT: {pruef} Prüfungen, {fehler} Fehler (Folge, Instanzen aller Klassen gegen die Messbasis, DP, Rückverfolgung)")
    return 1 if fehler else 0


if __name__ == "__main__":
    raise SystemExit(main())
