"""Gemeinsame Module der Rucksack-Familie (rsk_rng, rsk_gen, rsk_dp): Kopier-Test, eingefrorene Werte, Handwerte, Orakel gegen die Definition.

Die eingefrorenen Werte stammen aus `tools/rsk_pruefe_gegen_messbasis.py --werte` (Vergleich mit dem unabhängigen Code der Messreihen: 0 Fehler).
Die Stücke 2 bis 5 kopieren die Module; ihre Kopier-Tests prüfen dieselben Werte.
"""

from __future__ import annotations

import hashlib
import itertools
import random
from fractions import Fraction

import pytest

import rsk_dp
import rsk_gen
import rsk_rng

# ----------------------------------------------------------------------------------------------- rsk_rng

VORLAGE_SHA256 = "d69b2b2fd67c1234cc0d79249676a662a2189d02803eea7d2edfb04b7a505a3f"
TRENNER = "\n\n# " + "-" * 117 + "\n# Ergänzungen der Rucksack-Familie"


def test_kopier_test_vorlage_unveraendert():
    """Alles oberhalb der Trennlinie ist byte-gleich die Vorlage `tools/templates/rng_splitmix64_exact.py` der Website (Prüfsumme eingefroren)."""
    with open(rsk_rng.__file__, "rb") as fh:
        text = fh.read().decode("utf-8")
    assert TRENNER in text
    kopf = text.split(TRENNER, 1)[0]
    assert hashlib.sha256(kopf.encode("utf-8")).hexdigest() == VORLAGE_SHA256


def test_splitmix64_bekannte_folge_zum_zufalls_seed_null():
    r = rsk_rng.SplitMix64(0)
    assert [r.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]


def test_random_anker_bitgleich():
    r = rsk_rng.SplitMix64(42)
    assert [r.random().hex() for _ in range(2)] == ["0x1.7bae644c5fd6dp-1", "0x1.477f199d93378p-3"]


def test_eingefrorene_werte_der_ergaenzungen():
    assert rsk_rng.SplitMix64(0).next_u64() == 16294208416658607535
    assert rsk_rng.mix_seed(1, 2, 3) == 18257785809785240901
    assert rsk_rng.mix_seed(51000, 20, 20, 0) == 17025858816996470170
    assert rsk_rng.rand_bits(rsk_rng.SplitMix64(7), 40) == 980748996055
    assert rsk_rng.rand_bits(rsk_rng.SplitMix64(7), 130) == 1026559861361422220608656650738297022978
    assert rsk_gen.seed_of(9000, 2, 1000, 60, 50, 0) == 16895042793758699645


def test_rint_ist_lo_plus_below():
    a, b = rsk_rng.SplitMix64(777), rsk_rng.SplitMix64(777)
    for _ in range(200):
        assert a.rint(5, 15) == 5 + b.below(11)
    r = rsk_rng.SplitMix64(1)
    assert {r.randint(-1, 1) for _ in range(200)} == {-1, 0, 1}
    assert rsk_rng.SplitMix64(3).rint(4, 4) == 4


def test_rand_bits_bereich_und_alle_werte():
    r = rsk_rng.SplitMix64(4242)
    werte = [rsk_rng.rand_bits(r, 5) for _ in range(2000)]
    assert min(werte) >= 1 and max(werte) <= 31 and len(set(werte)) == 31
    r = rsk_rng.SplitMix64(4243)
    gross = [rsk_rng.rand_bits(r, 130) for _ in range(200)]
    assert all(1 <= v < 2**130 for v in gross) and max(v.bit_length() for v in gross) == 130
    assert rsk_rng.rand_bits(rsk_rng.SplitMix64(1), 1) == 1


# ----------------------------------------------------------------------------------------------- rsk_gen: eingefrorene Instanzen (aus der Messbasis)

EINGEFROREN = [
    ("stark", 8, 100, 50, 9000, [63, 68, 21, 4, 51, 47, 51, 50], [73, 78, 31, 14, 61, 57, 61, 60], 177, 227),
    ("unkorreliert", 6, 100, 50, 9000, [76, 84, 7, 4, 74, 33], [98, 28, 52, 2, 20, 48], 139, 200),
    ("schwach", 6, 100, 50, 9001, [77, 39, 37, 55, 67, 87], [86, 47, 31, 58, 70, 81], 181, 191),
    ("invers_stark", 6, 100, 50, 9000, [37, 60, 76, 42, 109, 110], [27, 50, 66, 32, 99, 100], 217, 182),
    ("fast_stark", 6, 1000, 50, 9000, [490, 756, 42, 259, 460, 151], [590, 857, 140, 357, 560, 252], 1079, 1354),
    ("teilsumme", 6, 100, 50, 9000, [61, 71, 64, 5, 60, 99], [61, 71, 64, 5, 60, 99], 180, 175),
]


@pytest.mark.parametrize("klasse,n,R,f,basis,w_soll,p_soll,c_soll,opt_soll", EINGEFROREN)
def test_eingefrorene_instanzen_und_optimum(klasse, n, R, f, basis, w_soll, p_soll, c_soll, opt_soll):
    w, p, c = rsk_gen.instanz(klasse, n, R, f, basis)
    assert (w, p, c) == (w_soll, p_soll, c_soll)
    assert rsk_dp.dp_wert(w, p, c) == opt_soll


def test_stark_60_zufalls_seed_9023():
    w, p, c = rsk_gen.instanz("stark", 60, 1000, 50, 9023)
    assert (sum(w), c) == (26578, 13289)
    assert rsk_dp.dp_wert(w, p, c) == 17689
    assert rsk_dp.dp_knapsack(w, p, c) == (17689, 797400)


def test_teilsumme_dichte_instanz():
    w, p, c, R = rsk_gen.teilsumme_dichte_instanz(530000, 20, 1.25, 4)
    assert R == 65536 == 2**16
    assert p == w and c == 379628 == sum(w) // 2
    assert w[:4] == [35140, 32223, 27318, 48871]


# ----------------------------------------------------------------------------------------------- rsk_gen: Definition der Klassen (Eigenschaften, nicht eingefroren)

@pytest.mark.parametrize("R", [20, 100, 1000, 10000])
def test_klassen_gleichungen(R):
    d = R // 10
    r = R // 500
    for n in (1, 5, 50):
        rng = rsk_rng.SplitMix64(R + n)
        w, p = rsk_gen.erzeuge_gegenstaende("stark", n, R, rng)
        assert all(1 <= a <= R and b == a + d for a, b in zip(w, p))
        w, p = rsk_gen.erzeuge_gegenstaende("invers_stark", n, R, rng)
        assert all(1 <= b <= R and a == b + d for a, b in zip(w, p))
        w, p = rsk_gen.erzeuge_gegenstaende("teilsumme", n, R, rng)
        assert w == p and all(1 <= a <= R for a in w)
        w, p = rsk_gen.erzeuge_gegenstaende("unkorreliert", n, R, rng)
        assert all(1 <= a <= R and 1 <= b <= R for a, b in zip(w, p))
        w, p = rsk_gen.erzeuge_gegenstaende("schwach", n, R, rng)
        assert all(1 <= a <= R and max(1, a - d) <= b <= a + d for a, b in zip(w, p))
        w, p = rsk_gen.erzeuge_gegenstaende("fast_stark", n, R, rng)
        assert all(1 <= a <= R and a + d - r <= b <= a + d + r for a, b in zip(w, p))


def test_fast_stark_bei_r_100_ist_stark():
    """Bei R = 100 ist r = ⌊R/500⌋ = 0: fast stark ist dann dieselbe Verteilung wie stark (darum bietet die Oberfläche die Klasse erst ab R = 1000 an)."""
    w, p = rsk_gen.erzeuge_gegenstaende("fast_stark", 30, 100, rsk_rng.SplitMix64(5))
    assert all(b == a + 10 for a, b in zip(w, p))  # p = w + d ohne Rauschen
    w, p = rsk_gen.erzeuge_gegenstaende("fast_stark", 300, 1000, rsk_rng.SplitMix64(5))
    assert {b - a - 100 for a, b in zip(w, p)} == {-2, -1, 0, 1, 2}  # r = 2 ab R = 1000
    assert not rsk_gen.fast_stark_angeboten(100) and not rsk_gen.fast_stark_angeboten(999) and rsk_gen.fast_stark_angeboten(1000)


def test_erzeugung_ist_deterministisch_und_zufalls_seed_wirkt():
    a = rsk_gen.instanz("schwach", 30, 1000, 50, 9000, 0)
    assert a == rsk_gen.instanz("schwach", 30, 1000, 50, 9000, 0)
    assert a != rsk_gen.instanz("schwach", 30, 1000, 50, 9001, 0)
    assert a != rsk_gen.instanz("schwach", 30, 1000, 50, 9000, 1)
    assert a != rsk_gen.instanz("stark", 30, 1000, 50, 9000, 0)


def test_kapazitaet_handwerte_und_raender():
    assert rsk_gen.kapazitaet([11, 21, 23, 29, 36, 44, 53, 55], 50) == 136  # Handbeispiel A: Σw = 272
    assert rsk_gen.kapazitaet([1], 10) == 1  # mindestens 1
    assert rsk_gen.kapazitaet([7, 8], 100) == 15
    assert rsk_gen.kapazitaet([7, 9], 33) == 5  # ⌊0,33 · 16⌋
    with pytest.raises(ValueError):
        rsk_gen.kapazitaet([1], 101)


def test_ungueltige_eingaben():
    rng = rsk_rng.SplitMix64(1)
    with pytest.raises(ValueError):
        rsk_gen.erzeuge_gegenstaende("gibt-es-nicht", 3, 100, rng)
    with pytest.raises(ValueError):
        rsk_gen.erzeuge_gegenstaende("stark", 0, 100, rng)
    with pytest.raises(ValueError):
        rsk_gen.erzeuge_gegenstaende("stark", 3, 0, rng)


def test_alle_klassen_alle_raender_laufen():
    for klasse in rsk_gen.KLASSEN:
        for n, R, f in ((1, 1, 10), (1, 100, 90), (2, 20, 50), (200, 10000, 10)):
            w, p, c = rsk_gen.instanz(klasse, n, R, f, 9000)
            assert len(w) == len(p) == n and c >= 1 and all(a >= 1 for a in w) and all(b >= 1 for b in p)


# ----------------------------------------------------------------------------------------------- rsk_dp: Orakel gegen die Definition (Aufzählung)

def aufzaehlung(w, p, c):
    best = 0
    for x in itertools.product((0, 1), repeat=len(w)):
        if sum(a * b for a, b in zip(x, w)) <= c:
            best = max(best, sum(a * b for a, b in zip(x, p)))
    return best


def test_dp_handbeispiel_a():
    w = [11, 21, 23, 29, 36, 44, 53, 55]
    p = [a + 10 for a in w]
    assert rsk_dp.dp_wert(w, p, 136) == 185
    assert rsk_dp.dp_knapsack(w, p, 136) == (185, 1096)
    assert rsk_dp.zellen(8, 136) == 1096
    opt, x = rsk_dp.dp_loesung(w, p, 136)
    assert opt == 185 and sum(x) == 5 and sum(a * b for a, b in zip(x, w)) == 135


def test_dp_beispiel_b_und_c():
    w = [11, 21, 23, 29, 36, 44, 53, 55]
    assert rsk_dp.dp_wert(w, [30, 7, 41, 12, 38, 25, 9, 44], 136) == 153
    wc = [15, 23, 32, 33, 35, 38, 42, 43]
    assert rsk_dp.dp_wert(wc, [a + 10 for a in wc], 130) == 170


def test_dp_gegen_aufzaehlung_zufall():
    zufall = random.Random(20261213)
    for t in range(300):
        n = zufall.randint(1, 11)
        w = [zufall.randint(1, 30) for _ in range(n)]
        p = [zufall.randint(0, 40) for _ in range(n)]
        c = zufall.randint(0, sum(w) + 3)
        soll = aufzaehlung(w, p, c)
        assert rsk_dp.dp_wert(w, p, c) == soll
        opt, x = rsk_dp.dp_loesung(w, p, c)
        assert opt == soll
        assert sum(a * b for a, b in zip(x, w)) <= c and sum(a * b for a, b in zip(x, p)) == soll
        assert rsk_dp.dp_knapsack(w, p, c) == (soll, n * (c + 1))


def test_dp_gegen_aufzaehlung_auf_erzeugten_instanzen():
    for klasse in rsk_gen.KLASSEN:
        for inst in range(4):
            w, p, c = rsk_gen.instanz(klasse, 10, 100, 50, 9100, inst)
            assert rsk_dp.dp_wert(w, p, c) == aufzaehlung(w, p, c)


def test_dp_raender():
    assert rsk_dp.dp_wert([], [], 5) == 0  # keine Gegenstände
    assert rsk_dp.dp_wert([3], [9], 2) == 0  # nichts passt
    assert rsk_dp.dp_wert([3], [9], 3) == 9  # passt genau
    assert rsk_dp.dp_wert([2, 2, 2], [5, 5, 5], 100) == 15  # alles passt
    assert rsk_dp.dp_wert([1, 1], [4, 6], 1) == 6  # c = 1
    assert rsk_dp.dp_wert([5, 5], [7, 7], 5) == 7  # Gleichstand zweier Optima
    assert rsk_dp.dp_wert([0, 4], [3, 5], 0) == 3  # Gewicht 0 passt in Kapazität 0
    assert rsk_dp.dp_wert([4], [0], 9) == 0  # Gewinn 0
    assert rsk_dp.dp_loesung([5, 5], [7, 7], 5) == (7, [1, 0])  # Gleichstandsregel: vom letzten Gegenstand her, nur bei strikter Verbesserung
    assert rsk_dp.knap01([7, 7], [5, 5], 5) == 7


def test_dp_eingabefehler():
    with pytest.raises(ValueError):
        rsk_dp.dp_wert([1, 2], [1], 5)
    with pytest.raises(ValueError):
        rsk_dp.dp_wert([1], [1], -1)
    with pytest.raises(ValueError):
        rsk_dp.dp_wert([-1], [1], 5)
    with pytest.raises(ValueError):
        rsk_dp.dp_wert([1], [1 << 62], 5)
    with pytest.raises(ValueError):
        rsk_dp.dp_loesung([1] * 10, [1] * 10, 10**7)


def test_zellen_haengen_nur_an_n_und_c():
    """Dieselbe Formel n · (c + 1) für alle Klassen (Zähleinheit DP-Zellen, nie ins Verhältnis zu B&B-Knoten gesetzt)."""
    for klasse in rsk_gen.KLASSEN:
        w, p, c = rsk_gen.instanz(klasse, 25, 100, 50, 9000)
        assert rsk_dp.dp_knapsack(w, p, c)[1] == 25 * (c + 1)
    assert Fraction(rsk_dp.zellen(8, 136), 1) == 1096
