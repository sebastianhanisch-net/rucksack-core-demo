"""Verdikte als reine Funktionen: jede Regel K1 bis K6 an ihren Grenzfällen (Gleichstand, „kein Effekt“, Rauschband), Texte nur dort, wo die Zahlen sie tragen."""

import pytest

import rsk_evaluation as E


# ---------------------------------------------------------------------------------------------------------------- Einzelinstanz
@pytest.mark.parametrize(
    "knoten, abgebrochen, art, wort",
    [
        (1, False, "success", "Ein Knoten"),
        (2, False, "success", "Leicht"),
        (999, False, "success", "Leicht"),
        (1000, False, "info", "Mittel"),  # Grenze 10^3 gehört zu „mittel“
        (9999, False, "info", "Mittel"),
        (10000, False, "warning", "Schwer"),  # Grenze 10^4 gehört zu „schwer“ (Gleichstand zählt als Kipp)
        (E.KNOTENGRENZE, False, "warning", "Schwer"),
        (E.KNOTENGRENZE + 1, True, "warning", "Abgebrochen"),
    ],
)
def test_verdikt_instanz_grenzen(knoten, abgebrochen, art, wort):
    a, text = E.verdikt_instanz(knoten, abgebrochen)
    assert a == art and wort in text


def test_verdikt_instanz_abbruch_nennt_untergrenze_und_zahl():
    _, text = E.verdikt_instanz(E.KNOTENGRENZE + 1, True)
    assert "1 000 000" in text and "mindestens" in text


def test_lage_in_zelle_zaehlt_streng_weniger():
    assert E.lage_in_zelle(5, [1, 5, 5, 9]) == 0.25  # nur 1 < 5
    assert E.lage_in_zelle(1, [1, 2]) == 0.0 and E.lage_in_zelle(10, [1, 2]) == 1.0
    assert E.lage_in_zelle(3, []) != E.lage_in_zelle(3, [])  # nan


# ---------------------------------------------------------------------------------------------------------------- K1 Kippstelle
def test_zell_kipp_gleichstand_median_und_abbruchanteil_zaehlen_als_kipp():
    assert E.zell_kipp([10_000] * 5, [0] * 5)  # Median genau 10^4
    assert not E.zell_kipp([9_999] * 5, [0] * 5)
    assert E.zell_kipp([1, 1, 1, 1], [1, 1, 0, 0])  # Abbruchanteil genau 0,5
    assert not E.zell_kipp([1, 1, 1, 1], [1, 0, 0, 0])  # 0,25


def test_kipp_index_erste_kippende_zelle_und_kein_kipp():
    leicht = [(5, 0)] * 4
    schwer = [(20_000, 0)] * 4
    assert E.kipp_index([leicht, leicht, schwer, schwer]) == 2
    assert E.kipp_index([schwer, leicht]) == 0
    assert E.kipp_index([leicht, leicht]) == 2  # = len: kein Kipp


RASTER = [20, 40, 60, 80, 100, 150]


@pytest.mark.parametrize(
    "lo, hi, art, teile",
    [
        (6, 6, "success", ["Kein Kipp bis n = 150"]),
        (2, 2, "warning", ["Kipp bei n = 60"]),
        (2, 3, "warning", ["Kipp bei n = 60 bis 80", "keine Schwelle"]),
        (1, 3, "info", ["unsicher"]),  # mehr als eine Rasterstufe
        (3, 6, "info", ["unsicher"]),  # teils gar kein Kipp
        (0, 0, "warning", ["Kipp bei n = 20"]),
    ],
)
def test_verdikt_kipp_alle_faelle(lo, hi, art, teile):
    a, text = E.verdikt_kipp(lo, hi, RASTER)
    assert a == art and all(t in text for t in teile)


def test_kippstufen_bootstrap_ist_deterministisch_und_trifft_klare_faelle():
    leicht = [(5, 0)] * 40
    schwer = [(50_000, 0)] * 40
    zellen = [leicht, leicht, schwer, schwer, schwer, schwer]
    assert E.kippstufen_bootstrap(zellen, ziehungen=50) == (2, 2, 2) == E.kippstufen_bootstrap(zellen, ziehungen=50)
    assert E.kippstufen_bootstrap([leicht] * 6, ziehungen=20) == (6, 6, 6)


# ---------------------------------------------------------------------------------------------------------------- K2 Größenverdikt
def test_groesse_spart_nichts_offen_und_rauschregel():
    assert E.verdikt_groesse([0.1] * 20).art == "spart"
    assert E.verdikt_groesse([0.6] * 20).art == "nichts"  # untere Grenze >= 0,5
    assert E.verdikt_groesse([0.5] * 20).art == "nichts"  # Gleichstand 0,5 zählt als „nichts“ (lo >= 0,5)
    assert E.verdikt_groesse([0.3] * 10 + [0.7] * 10).art == "offen"  # Median 0,5 mit breitem Intervall
    # Anteil über 1: genau 0,25 reicht für „nichts“, 0,2 nicht, auch wenn der Median klein ist
    assert E.verdikt_groesse([0.1] * 15 + [1.2] * 5).art == "nichts"
    assert E.verdikt_groesse([0.1] * 16 + [1.2] * 4).art == "spart"
    assert E.verdikt_groesse([1.0] * 20).anteil_ueber_1 == 0.0  # genau 1 ist nicht „über 1“


def test_groesse_gibt_median_und_intervall_zurueck():
    v = E.verdikt_groesse([0.2] * 20)
    assert (v.median, v.lo, v.hi, v.anteil_ueber_1) == (0.2, 0.2, 0.2, 0.0)


# ---------------------------------------------------------------------------------------------------------------- K3 Gesamtverdikt
@pytest.mark.parametrize(
    "S, Ee, gesamt",
    [
        ("spart", "spart", "spart"),
        ("nichts", "spart", "spart nur inkrementell"),
        ("nichts", "offen", "spart bei Neuberechnung nicht verlässlich, inkrementell offen"),
        ("nichts", "nichts", "spart nicht verlässlich, auch inkrementell nicht"),
        ("offen", "offen", "offen"),
        ("offen", "spart", "offen"),
        ("spart", "offen", "widersprüchlich"),
        ("offen", "nichts", "spart nicht verlässlich, auch inkrementell nicht"),  # E „nichts“ gilt für jede inkrementelle Suche
        ("spart", "nichts", "spart nicht verlässlich, auch inkrementell nicht"),
    ],
)
def test_verdikt_gesamt_tabelle(S, Ee, gesamt):
    assert E.verdikt_gesamt(S, Ee) == gesamt


def test_verdikt_kern_text_nennt_voraussetzungen_und_zahlen():
    v = E.verdikt_kern([0.9] * 15, [0.8] * 15)
    assert v.gesamt == "spart nicht verlässlich, auch inkrementell nicht" and v.art == "warning"
    assert "einfache Dantzig-Schranke" in v.text and "Tabellen-DP" in v.text and "15 Instanzen" in v.text
    # Median unter 1 und trotzdem „nicht verlässlich“ (Regel K2: Anteil über 1 mindestens 0,25): das Wort „nichts“ wäre falsch, der Text nennt die Regel
    v = E.verdikt_kern([0.6] * 10 + [1.5] * 5, [0.6] * 10 + [1.5] * 5)
    assert v.S.median == 0.6 and v.S.anteil_ueber_1 > 0.25 and v.S.art == "nichts"
    assert "nicht verlässlich" in v.gesamt and "spart nichts" not in v.text
    assert "mindestens 25 % der Instanzen brauchen mehr Zellen als die volle DP" in v.text and "Median selbst kann unter 1 liegen" in v.text
    assert "Regel K2" not in E.verdikt_kern([0.1] * 15, [0.1] * 15).text  # die Definition steht nur bei „nicht verlässlich“
    v = E.verdikt_kern([0.9] * 15, [0.1] * 15)
    assert v.gesamt == "spart nur inkrementell" and v.art == "info"
    assert E.verdikt_kern([0.1] * 15, [0.1] * 15).art == "success"
    assert E.verdikt_kern([0.5 + 0.0] * 3 + [0.2] * 12, [0.1] * 15).gesamt in E.KERN_ART


# ---------------------------------------------------------------------------------------------------------------- K4 Kapazität (eine Instanz)
def test_kapazitaet_zensiert_wenn_weniger_als_drei_stufen_ohne_abbruch():
    assert E.verdikt_kapazitaet([5, 6, 7, 8], [False, False, True, True])[0] == "zensiert"
    assert E.verdikt_kapazitaet([5, 6, 7], [False, False, False])[0] != "zensiert"


@pytest.mark.parametrize(
    "werte, kennung",
    [
        ([10, 20, 15], "flach"),  # größter ÷ kleinster = 2 genau: flach (Gleichstand)
        ([10, 21, 15], "nicht_monoton"),
        ([10, 30, 100], "steigt"),
        ([10, 10, 30], "steigt"),  # Gleichstände erlaubt
        ([100, 30, 10], "faellt"),
        ([100, 100, 10], "faellt"),
        ([10, 100, 10], "nicht_monoton"),
        ([7, 7, 7], "flach"),  # kein Effekt
    ],
)
def test_kapazitaet_verdikt_klassen(werte, kennung):
    assert E.verdikt_kapazitaet(werte, [False] * len(werte))[0] == kennung


def test_kapazitaet_zensierte_stufen_zaehlen_nicht():
    k, text = E.verdikt_kapazitaet([10, 90, 1_000_001, 40, 1_000_001], [False, False, True, False, True])
    assert k == "nicht_monoton" and "1 000 001" not in text  # der zensierte Wert geht nicht in die Aussage ein


def test_kapazitaet_nie_ein_urteil_ueber_groessere_kapazitaet_ist_leichter():
    for werte in ([10, 30, 100], [100, 30, 10], [10, 100, 10]):
        text = E.verdikt_kapazitaet(werte, [False] * 3)[1]
        assert "an dieser Instanz" in text or "springt" in text


# ---------------------------------------------------------------------------------------------------------------- K5 Kapazität (Mediane)
@pytest.mark.parametrize(
    "med, ab, kennung",
    [
        ([10, 20, 30, 40], [0, 0, 0, 0], "flach"),  # Faktor 4 < 5
        ([10, 20, 30, 49.9], [0, 0, 0, 0], "flach"),
        ([10, 20, 30, 50], [0, 0, 0, 0], "steigt"),  # Faktor genau 5: Anstieg zählt
        ([10, 100, 10, 10], [0, 0, 0, 0], "nicht_monoton"),
        ([100, 50, 10, 10], [0, 0, 0, 0], "faellt"),
        ([10, 100, 10, 10], [0, 0, 0.5, 0.5], "zensiert"),  # nur zwei Stufen vor dem Abbruch
        ([10, 100, 20, 30], [0, 0, 0, 0.6], "nicht_monoton"),  # die Stufe mit Abbruch 0,6 zählt nicht, der Rest schon
        ([1, 1, 1, 1], [0, 0, 0, 0], "flach"),
    ],
)
def test_kapazitaet_median_verdikt(med, ab, kennung):
    assert E.verdikt_kapazitaet_median(med, ab)[0] == kennung


def test_kapazitaet_median_flach_nennt_den_faktor_und_kein_effekt_nur_im_rauschband():
    k, text = E.verdikt_kapazitaet_median([10, 20, 30, 40], [0] * 4)
    assert k == "flach" and "Faktor 5" in text and "kein Effekt der Kapazität nachweisbar" in text


# ---------------------------------------------------------------------------------------------------------------- K6 Teilsumme
def test_schwer_fuer_bb_grenzen():
    assert E.schwer_fuer_bb(10_000, 0.0) and not E.schwer_fuer_bb(9_999, 0.49) and E.schwer_fuer_bb(1, 0.5)


def test_verdikt_teilsumme_alle_faelle():
    assert "keiner" in E.verdikt_teilsumme([(1.0, 50, 0.0), (2.0, 20, 0.0)])
    assert "jeder" in E.verdikt_teilsumme([(1.0, 50_000, 0.0), (2.0, 20_000, 0.0)])
    assert E.verdikt_teilsumme([(1.0, 50_000, 0.0), (1.5, 20_000, 0.0), (2.0, 20, 0.0), (3.0, 10, 0.0)]) == "schwer für dieses B&B bei d ≤ 1,50, leicht ab d ≥ 2,00"
    assert "nicht zusammenhängend" in E.verdikt_teilsumme([(1.0, 50_000, 0.0), (1.5, 20, 0.0), (2.0, 20_000, 0.0)])


# ---------------------------------------------------------------------------------------------------------------- Jeroslow, Format
def test_verdikt_jeroslow_nennt_beide_zaehleinheiten_und_die_grenze_des_verfahrens():
    text = E.verdikt_jeroslow(21, 705431, 1410863)
    assert "705 431" in text and "1 410 863" in text and "n = 21" in text and "einfache B&B" in text


def test_zahlenformat_leerzeichen_und_komma():
    assert E.zahl(1234567) == "1 234 567" and E.zahl(0) == "0" and E.dezimal(0.5) == "0,50" and E.dezimal(2.0, 0) == "2"
