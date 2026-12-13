"""Randfälle: n = 1 und 2, alles passt, nichts passt, Gleichstände, c = 1, Reglerränder, „fast stark“ nur ab R = 1000."""

import pytest

import rsk_algorithm as A
import rsk_constants as C
import rsk_gen as G
import unabhaengig as U
from rsk_bb import bb_knapsack
from rsk_dp import dp_knapsack, dp_loesung
from rsk_kern import kern_des_optimums, kern_messung
from rsk_scenario import Instanz, Settings, effektives_R, erzeuge
from rsk_sortieren import dantzig, sortiere_nach_effizienz


def test_ein_gegenstand_der_passt():
    assert dantzig([5], [7], 10)[:2] == (7, 1)  # alles passt: Bruchelement = n
    r = bb_knapsack([5], [7], 10)
    assert (r.wert, r.knoten, r.abgebrochen) == (7, 1, False)
    assert kern_messung([5], [7], 10) is None  # kein Bruchelement, nichts zu suchen
    assert dp_knapsack([5], [7], 10) == (7, 1 * 11)


def test_ein_gegenstand_der_nicht_passt():
    r = bb_knapsack([5], [7], 3)
    assert (r.wert, r.abgebrochen) == (0, False)
    assert (r.wert, r.knoten) == U.bb_rekursiv([5], [7], 3)
    assert dp_knapsack([5], [7], 3) == (0, 4)
    assert dantzig([5], [7], 3)[0] == 3 * 7 // 5  # die Schranke 4 liegt über dem Optimum 0


def test_zwei_gegenstaende_alle_vier_teilmengen():
    for c in range(0, 12):
        w, p = sortiere_nach_effizienz([4, 6], [5, 9])
        opt, _ = U.aufzaehlung(w, p, c)
        assert bb_knapsack(w, p, c).wert == dp_knapsack(w, p, c)[0] == opt


def test_alles_passt_hat_kein_bruchelement_und_ein_knoten():
    w, p = sortiere_nach_effizienz([3, 5, 7], [4, 6, 8])
    assert dantzig(w, p, 100)[:2] == (18, 3)
    assert bb_knapsack(w, p, 100).knoten == 1 and kern_messung(w, p, 100) is None


def test_nichts_passt_aber_c_ist_positiv():
    w, p = sortiere_nach_effizienz([10, 12, 15], [10, 13, 17])
    assert bb_knapsack(w, p, 9).wert == 0 == dp_knapsack(w, p, 9)[0]
    km = kern_messung(w, p, 9)
    assert km is not None and km.opt == 0 and km.suche_wert == 0


def test_kapazitaet_eins():
    w, p = sortiere_nach_effizienz([1, 1, 2, 3], [5, 5, 9, 1])
    opt, _ = U.aufzaehlung(w, p, 1)
    assert opt == 5 and bb_knapsack(w, p, 1).wert == 5 and dp_knapsack(w, p, 1) == (5, 4 * 2)


def test_gleichstaende_in_der_effizienz_aendern_den_optimalwert_nicht():
    w, p = sortiere_nach_effizienz([6, 3, 9, 3, 6, 12], [12, 6, 18, 6, 12, 24])  # alle p/w = 2
    assert w == sorted(w, reverse=True)  # Gleichstand: größeres Gewicht zuerst
    for c in range(1, 40):
        assert bb_knapsack(w, p, c).wert == dp_knapsack(w, p, c)[0] == U.aufzaehlung(w, p, c)[0]


def test_zwei_optima_dp_loesung_waehlt_die_feste_regel():
    # zwei gleich gute Mengen; die DP-Rückverfolgung nimmt einen Gegenstand nur bei strikter Verbesserung
    assert dp_loesung([7, 7], [5, 5], 7) == (5, [1, 0])
    assert kern_des_optimums([1, 0]) == (1, 0)  # a = erste Null = 1, b = letzte Eins = 0: der Kern ist „leer“ (a > b)
    assert kern_des_optimums([1, 1]) == (2, 1) and kern_des_optimums([0, 0]) == (0, -1)


def test_fast_stark_gibt_es_erst_ab_r_1000():
    assert effektives_R("fast_stark", 100) == 1000 and effektives_R("fast_stark", 1000) == 1000 and effektives_R("fast_stark", 10000) == 10000
    assert effektives_R("stark", 100) == 100
    s100 = Settings("fast_stark", 30, 100, 50, 9000)
    s1000 = Settings("fast_stark", 30, 1000, 50, 9000)
    assert erzeuge(s100) == erzeuge(s1000)  # bei R = 100 wird mit R = 1000 gerechnet: dieselbe Instanz
    assert G.instanz("fast_stark", 30, 1000, 50, 9000)[0] and not G.fast_stark_angeboten(100) and G.fast_stark_angeboten(1000)


@pytest.mark.parametrize("klasse", C.KLASSEN)
def test_untere_reglerraender_alle_klassen(klasse):
    s = Settings(klasse, C.N_MIN, C.R_WERTE[0], C.F_MIN, 0)
    a = A.analysiere(s)
    assert a.geprueft and len(a.inst.w) == C.N_MIN and a.bb.knoten >= 1


@pytest.mark.parametrize("klasse", C.KLASSEN)
def test_obere_reglerraender_alle_klassen_bleiben_geprueft(klasse):
    s = Settings(klasse, C.N_MAX, C.R_WERTE[-1], C.F_MAX, C.SEED_MAX)
    a = A.analysiere(s)
    assert a.geprueft and a.bb.knoten <= C.KNOTENGRENZE + 1 and a.zellen == C.N_MAX * (a.inst.c + 1)


def test_kapazitaet_ist_mindestens_eins_und_hoechstens_die_gewichtssumme():
    for klasse in C.KLASSEN:
        for f in (C.F_MIN, 50, C.F_MAX):
            inst = erzeuge(Settings(klasse, C.N_MIN, 100, f, 5))
            assert 1 <= inst.c <= sum(inst.w)


def test_instanz_ist_nach_effizienz_sortiert():
    inst = erzeuge(Settings("unkorreliert", 40, 1000, 50, 9001))
    eff = [p / w for w, p in zip(inst.w, inst.p)]
    assert eff == sorted(eff, reverse=True) and isinstance(inst, Instanz)


def test_gleicher_zufalls_seed_gleiche_instanz_anderer_seed_andere_instanz():
    a = erzeuge(Settings("stark", 30, 1000, 50, 9023))
    assert a == erzeuge(Settings("stark", 30, 1000, 50, 9023)) and a != erzeuge(Settings("stark", 30, 1000, 50, 9024))


def test_kapazitaet_100_prozent_passt_alles_und_kern_messung_gibt_none():
    w, p, c = G.instanz("unkorreliert", 6, 100, 100, 9000)
    ws, ps = sortiere_nach_effizienz(w, p)
    assert kern_messung(ws, ps, c) is None
