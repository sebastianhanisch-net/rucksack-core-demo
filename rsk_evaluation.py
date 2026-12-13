"""Verdikte und Statistik als reine Funktionen (ohne Streamlit): jede Regel steht hier, jede Schwelle ist in tests/test_verdicts.py an Grenzfällen geprüft.

Alle Aussagen gelten für das **einfache B&B** (Tiefensuche, Dantzig-Schranke, ohne Kern und Schnitte), die **Tabellen-DP** und die gemessenen Zellen; zensierte Werte (Knotengrenze)
heißen Untergrenzen. Entscheidungsregeln, vor den Messläufen festgelegt (Abstimm-Seeds ab 9000, Mess-Seeds ab 100000):
 K1  Kippstelle einer Zelle (Klasse, f, R): kleinstes n des Rasters, dessen Zelle kippt = Median der Knoten >= 10^4 ODER Anteil abgebrochener Instanzen >= 0,5.
 K2  Größenverdikt (Kernsuche) je Zelle: „nichts“ (gemeint: spart nicht verlässlich, kein Urteil „kostet mehr als die volle DP“), wenn der Anteil der Instanzen mit Kosten > 1 (der vollen DP)
     mindestens 0,25 ist ODER die untere Grenze des 80-%-Bootstrap-Intervalls des Medians >= 0,5; „spart“, wenn der Anteil < 0,25 UND die obere Grenze < 0,5; sonst „offen“.
     Der Median der Kosten kann dabei unter 1 liegen (in 11 der 32 eingefrorenen Zellen der vier Klassen: 0,61 bis 0,88).
 K3  Gesamtverdikt aus (Suche S, letzte Runde E): E „nichts“ -> „spart nicht verlässlich, auch inkrementell nicht“; S und E „spart“ -> „spart“; S „nichts“ und E „spart“ -> „spart nur
     inkrementell“; S „nichts“ und E „offen“ -> „spart bei Neuberechnung nicht verlässlich, inkrementell offen“; S „offen“ -> „offen“; sonst „widersprüchlich“.
 K4  Kapazitätskurve einer Instanz: weniger als 3 nicht abgebrochene Stufen -> zensiert; größter ÷ kleinster Wert <= 2 -> flach (kein Effekt); sonst steigend, fallend (Gleichstände
     erlaubt) oder nicht monoton.
 K5  Kapazitätskurve der Mediane: Stufen mit Abbruchanteil >= 0,5 zählen nicht; flach, wenn größter ÷ kleinster Median < 5 (Rauschband); Anstieg oder Abfall zählt nur ab Faktor 5.
 K6  Teilsumme nach Dichte: „schwer für dieses B&B“, wenn Median der Knoten >= 10^4 oder Abbruchanteil >= 0,5.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np

from rsk_rng import SplitMix64

KIPP_KNOTEN = 10_000
KNOTENGRENZE = 1_000_000
BOOTSTRAP_ZIEHUNGEN = 1000
KERN_BOOTSTRAP_SEED = 100003
KIPP_BOOTSTRAP_SEED = 100001
RAUSCHBAND = 5.0
FLACH_FAKTOR = 2.0


def zahl(x) -> str:
    """Ganze Zahl mit Leerzeichen als Tausendertrenner (1 000 000)."""
    return f"{int(round(x)):,}".replace(",", " ")


def dezimal(x: float, stellen: int = 2) -> str:
    """Dezimalzahl mit Komma."""
    return f"{x:.{stellen}f}".replace(".", ",")


# ------------------------------------------------------------------ Experiment 1: Einzelinstanz

def verdikt_instanz(knoten: int, abgebrochen: bool, grenze: int = KNOTENGRENZE) -> tuple[str, str]:
    """(Streamlit-Art, Text) zur Knotenzahl des einfachen B&B an einer Instanz."""
    if abgebrochen:
        return "warning", f"**Abgebrochen:** nach {zahl(grenze)} Knoten ohne Beweis – dieses einfache B&B braucht mindestens so viele (Untergrenze): schwer für dieses Verfahren."
    if knoten <= 1:
        return "success", "**Ein Knoten:** die Startlösung (Rundung plus Auffüllen) erreicht schon die Schranke der Wurzel; das einfache B&B muss nicht suchen."
    if knoten < 1000:
        return "success", f"**Leicht:** {zahl(knoten)} Knoten (unter 10^3) für dieses einfache B&B."
    if knoten < KIPP_KNOTEN:
        return "info", f"**Mittel:** {zahl(knoten)} Knoten (10^3 bis unter 10^4) für dieses einfache B&B."
    return "warning", f"**Schwer:** {zahl(knoten)} Knoten (mindestens 10^4) für dieses einfache B&B."


def lage_in_zelle(knoten: int, zelle_knoten: list[int]) -> float:
    """Anteil der Instanzen der eingefrorenen Zelle mit weniger Knoten als `knoten`."""
    return float(np.mean([k < knoten for k in zelle_knoten])) if zelle_knoten else float("nan")


# ------------------------------------------------------------------ Experiment 2: Kippkurve

def zell_kipp(knoten: list[int], abgebrochen: list[int]) -> bool:
    """K1: Median >= 10^4 oder Abbruchanteil >= 0,5 (Gleichstand zählt als Kipp)."""
    return float(np.median(knoten)) >= KIPP_KNOTEN or float(np.mean(abgebrochen)) >= 0.5


def kipp_index(zellen_je_n: list[list[tuple[int, int]]]) -> int:
    """Index (im Raster) der ersten kippenden Zelle; len(Raster), wenn keine kippt."""
    for i, lst in enumerate(zellen_je_n):
        if zell_kipp([x[0] for x in lst], [x[1] for x in lst]):
            return i
    return len(zellen_je_n)


def kippstufen_bootstrap(zellen_je_n: list[list[tuple[int, int]]], seed: int = KIPP_BOOTSTRAP_SEED, ziehungen: int = BOOTSTRAP_ZIEHUNGEN) -> tuple[int, int, int]:
    """Beobachtete Kippstufe und 80-%-Intervall (p10 bis p90) der Kippstufe bei Ziehen mit Zurücklegen der Instanzen je Zelle. Stufe = Index im Raster (len = kein Kipp)."""
    rng = SplitMix64(seed)
    beob = kipp_index(zellen_je_n)
    stufen = []
    for _ in range(ziehungen):
        k = len(zellen_je_n)
        for i, lst in enumerate(zellen_je_n):
            m = len(lst)
            samp = [lst[rng.rint(0, m - 1)] for _ in range(m)]
            if zell_kipp([x[0] for x in samp], [x[1] for x in samp]):
                k = i
                break
        stufen.append(k)
    lo, hi = np.quantile(stufen, [0.1, 0.9])
    return beob, int(lo), int(hi)


def verdikt_kipp(lo: int, hi: int, raster: list[int]) -> tuple[str, str]:
    """(Art, Text) zur Kippstelle aus dem Bootstrap-Intervall der Stufen (Index im Raster; len(raster) = kein Kipp)."""
    nk = len(raster)
    if lo >= nk and hi >= nk:
        return "success", f"**Kein Kipp bis n = {raster[-1]}:** der Median bleibt unter 10^4 Knoten, und weniger als die Hälfte der Instanzen wird abgebrochen."
    if hi >= nk or hi - lo > 1:
        return "info", "**Kippstelle unsicher:** das 80-%-Intervall der Bootstrap-Ziehungen umfasst mehr als eine Rasterstufe oder teils gar keinen Kipp."
    if hi == lo:
        return "warning", f"**Kipp bei n = {raster[lo]}** (Median der Knoten mindestens 10^4 oder mindestens die Hälfte der Instanzen abgebrochen; Raster {raster[1] - raster[0] if nk > 1 else 0})."
    return "warning", f"**Kipp bei n = {raster[lo]} bis {raster[hi]}** (zwei benachbarte Rasterstufen; die Rasterbreite ist keine Schwelle)."


# ------------------------------------------------------------------ Experiment 3: Kern

def intervall_median(q: list[float], seed: int, ziehungen: int = BOOTSTRAP_ZIEHUNGEN) -> tuple[float, float]:
    """80-%-Bootstrap-Intervall (p10 bis p90) des Medians."""
    rng = SplitMix64(seed)
    m = len(q)
    meds = []
    for _ in range(ziehungen):
        meds.append(float(np.median([q[rng.rint(0, m - 1)] for _ in range(m)])))
    lo, hi = np.quantile(meds, [0.1, 0.9])
    return float(lo), float(hi)


class GroessenVerdikt(NamedTuple):
    art: str  # "nichts" | "spart" | "offen"
    median: float
    lo: float
    hi: float
    anteil_ueber_1: float


def verdikt_groesse(q: list[float], seed: int = KERN_BOOTSTRAP_SEED) -> GroessenVerdikt:
    """K2 für Kosten q (je Instanz Kosten ÷ volle DP)."""
    med = float(np.median(q))
    anteil = float(np.mean([x > 1.0 for x in q]))
    lo, hi = intervall_median(q, seed)
    if anteil >= 0.25 or lo >= 0.5:
        art = "nichts"
    elif hi < 0.5:
        art = "spart"
    else:
        art = "offen"
    return GroessenVerdikt(art, med, lo, hi, anteil)


def verdikt_gesamt(S: str, E: str) -> str:
    """K3."""
    if E == "nichts":
        return "spart nicht verlässlich, auch inkrementell nicht"
    if S == "spart" and E == "spart":
        return "spart"
    if S == "nichts" and E == "spart":
        return "spart nur inkrementell"
    if S == "nichts" and E == "offen":
        return "spart bei Neuberechnung nicht verlässlich, inkrementell offen"
    if S == "offen":
        return "offen"
    return "widersprüchlich"


KERN_ART = {
    "spart": "success",
    "spart nur inkrementell": "info",
    "spart bei Neuberechnung nicht verlässlich, inkrementell offen": "warning",
    "spart nicht verlässlich, auch inkrementell nicht": "warning",
    "offen": "info",
    "widersprüchlich": "error",
}


class KernVerdikt(NamedTuple):
    gesamt: str
    art: str
    S: GroessenVerdikt
    E: GroessenVerdikt
    text: str


def verdikt_kern(suche_q: list[float], ende_q: list[float], seed: int = KERN_BOOTSTRAP_SEED) -> KernVerdikt:
    """K2 und K3 für Instanzen einer Zelle; Kosten je Instanz relativ zur vollen DP (Suche: jede Runde neu; Ende: nur letzte Runde)."""
    S = verdikt_groesse(suche_q, seed)
    E = verdikt_groesse(ende_q, seed)
    gesamt = verdikt_gesamt(S.art, E.art)
    m = len(suche_q)
    text = (
        f"**Kernsuche {gesamt}** (einfache Dantzig-Schranke, Tabellen-DP, {m} Instanzen). "
        f"Suche, jede Runde neu: Median {dezimal(S.median)} der vollen DP [80-%-Intervall {dezimal(S.lo)} bis {dezimal(S.hi)}], Anteil über 1: {dezimal(S.anteil_ueber_1)}. "
        f"Letzte Runde allein: Median {dezimal(E.median)} [{dezimal(E.lo)} bis {dezimal(E.hi)}]."
    )
    if "nicht verlässlich" in gesamt:
        text += (
            " „Nicht verlässlich“ heißt hier (Regel K2): mindestens 25 % der Instanzen brauchen mehr Zellen als die volle DP oder die untere Grenze des Intervalls des Medians liegt bei mindestens 0,5; "
            "der Median selbst kann unter 1 liegen."
        )
    return KernVerdikt(gesamt, KERN_ART[gesamt], S, E, text)


# ------------------------------------------------------------------ Experiment 4: Kapazität

def verdikt_kapazitaet(werte: list[int], zensiert: list[bool]) -> tuple[str, str]:
    """K4. Rückgabe (Kennung, Text); Kennung: zensiert | flach | steigt | faellt | nicht_monoton."""
    ok = [v for v, z in zip(werte, zensiert) if not z]
    if len(ok) < 3:
        return "zensiert", "**Zensiert:** höchstens zwei Stufen wurden ohne Abbruch gelöst; über den Verlauf lässt sich nichts sagen."
    if max(ok) <= FLACH_FAKTOR * min(ok):
        return "flach", f"**Flach:** größter ÷ kleinster Knotenwert höchstens {int(FLACH_FAKTOR)} ({zahl(max(ok))} ÷ {zahl(min(ok))}): die Kapazität hat hier kaum Wirkung."
    if all(b >= a for a, b in zip(ok, ok[1:])):
        return "steigt", "**Steigt:** die Knotenzahl wächst mit der Kapazität (Gleichstände erlaubt), an dieser Instanz."
    if all(b <= a for a, b in zip(ok, ok[1:])):
        return "faellt", "**Fällt:** die Knotenzahl sinkt mit der Kapazität (Gleichstände erlaubt), an dieser Instanz."
    return "nicht_monoton", (
        f"**Nicht monoton:** zwischen {zahl(min(ok))} und {zahl(max(ok))} Knoten springt die Zahl hin und her – eine größere Kapazität ist an dieser Instanz weder verlässlich leichter noch schwerer."
    )


def verdikt_kapazitaet_median(med: list[float], abbruchanteil: list[float], band: float = RAUSCHBAND) -> tuple[str, str]:
    """K5 für Mediane über f. Rückgabe (Kennung, Text); die Zählung endet an der ersten Stufe mit Abbruchanteil >= 0,5 (zensiert)."""
    pts = []
    for m, c in zip(med, abbruchanteil):
        if c >= 0.5:
            break
        pts.append(m)
    if len(pts) < 3:
        return "zensiert", "**Zensiert:** die Zählung endet an der ersten Stufe, bei der mindestens die Hälfte der Instanzen abgebrochen ist, und davor liegen zu wenige Stufen; keine Aussage über den Verlauf (spätere Stufen können gemessen sein)."
    ip = int(np.argmax(pts))
    anstieg = pts[ip] / max(min(pts[:ip]), 1) if ip > 0 else 1.0
    abfall = pts[ip] / max(min(pts[ip + 1:]), 1) if ip < len(pts) - 1 else 1.0
    if max(pts) / max(min(pts), 1) < band:
        return "flach", f"**Flach:** die Mediane liegen innerhalb des Rauschbands (Faktor {dezimal(band, 0)}); kein Effekt der Kapazität nachweisbar."
    if anstieg >= band and abfall >= band:
        return "nicht_monoton", f"**Nicht monoton:** der Median steigt um den Faktor {dezimal(anstieg, 1)} bis zum Maximum und fällt danach um den Faktor {dezimal(abfall, 1)}."
    if anstieg >= band:
        return "steigt", f"**Steigt:** Anstieg um den Faktor {dezimal(anstieg, 1)}, danach kein Abfall über dem Rauschband."
    return "faellt", f"**Fällt:** Abfall um den Faktor {dezimal(abfall, 1)}, davor kein Anstieg über dem Rauschband."


# ------------------------------------------------------------------ Absatz-Reiter

def schwer_fuer_bb(median_knoten: float, abbruchanteil: float) -> bool:
    """K6."""
    return median_knoten >= KIPP_KNOTEN or abbruchanteil >= 0.5


def verdikt_teilsumme(zeilen: list[tuple[float, float, float]]) -> str:
    """zeilen: (d, Median der Knoten, Abbruchanteil) einer Zeile n, nach d aufsteigend. Gibt den Satz zur Dichte-Schwelle dieses n."""
    schwer = [d for d, m, c in zeilen if schwer_fuer_bb(m, c)]
    leicht = [d for d, m, c in zeilen if not schwer_fuer_bb(m, c)]
    if not schwer:
        return "bei keiner untersuchten Dichte schwer für dieses B&B"
    if not leicht:
        return "bei jeder untersuchten Dichte schwer für dieses B&B"
    if max(schwer) > min(leicht):
        return "nicht zusammenhängend: schwere und leichte Dichten wechseln sich ab (Rauschen)"
    return f"schwer für dieses B&B bei d ≤ {dezimal(max(schwer))}, leicht ab d ≥ {dezimal(min(leicht))}"


def verdikt_jeroslow(n: int, zulaessig: int, ausgewertet: int) -> str:
    """Satz zum Jeroslow-Beispiel (n ungerade): Knoten des einfachen B&B, ohne Aussage über andere Löser."""
    return (
        f"n = {n}: das einfache B&B ohne Presolve prüft {zahl(zulaessig)} Teilprobleme mit zulässiger LP-Relaxation ({zahl(ausgewertet)} ausgewertete Teilprobleme), "
        "bevor es die Unlösbarkeit beweist."
    )
