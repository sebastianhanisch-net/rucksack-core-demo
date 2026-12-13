"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Voreinstellungen.

Komplexität am Reglermaximum (n = 150, R = 10^4): B&B höchstens 10^6 Knoten (Knotengrenze), DP n·(c+1) bis etwa 7·10^7 Zellen (numpy); gemessen mit tools/rsk_zeit.py bis 0,49 s je Klasse (fünf Wiederholungen;
belasteter Rechner bis 0,78 s; Richtwert bis etwa 1 s, hängt von Rechner und Last ab). Kernsuche live nur bis n = 100 und R = 1000 (15 Instanzen, je DP und Fensterrunden, bis 0,31 s gemessen, belastet 0,37 s);
Kapazitätskurve live nur bis n = 40 (17 Stufen, je B&B und DP, bis 0,13 s gemessen, belastet 0,20 s).
"""

import rsk_gen as G

KLASSEN = G.KLASSEN
KLASSEN_ANZEIGE = G.KLASSEN_ANZEIGE
R_WERTE = (100, 1000, 10000)
N_MIN, N_MAX, DEFAULT_N = 6, 150, 60
F_MIN, F_MAX, F_SCHRITT, DEFAULT_F = 10, 90, 5, 50
SEED_MAX, DEFAULT_SEED = 999999, 9023
DEFAULT_KLASSE, DEFAULT_R = "stark", 1000

KERN_LIVE_N_MAX = 100  # darüber (und bei R > 1000) nur eingefrorene Zellen
KERN_LIVE_R_MAX = 1000
KAP_LIVE_N_MAX = 40
JEROSLOW_N_MAX = 21  # n ungerade; ab hier nur Formel
KNOTENGRENZE = 1_000_000

COLOR_KLASSE = {
    "unkorreliert": "#4c78a8",
    "schwach": "#72b7b2",
    "stark": "#e45756",
    "invers_stark": "#b279a2",
    "fast_stark": "#f58518",
    "teilsumme": "#7f7f7f",
}
COLOR_FENSTER = "#2F6B65"
COLOR_AUSSEN = "rgba(150,150,150,0.55)"
COLOR_LINIE = "#4c78a8"

# Voreinstellungen; der Zufalls-Seed ist die Seed-Basis der Oberfläche (Abstimm-Seeds ab 9000, getrennt von den Mess-Seeds ab 100000). Jede ist in tests/test_presets.py nachgerechnet.
PRESETS = {
    "Stark korreliert, n = 60": {"klasse": "stark", "n": 60, "R": 1000, "f": 50, "seed": 9023},
    "Gegenstück: unkorreliert, n = 60": {"klasse": "unkorreliert", "n": 60, "R": 1000, "f": 50, "seed": 9023},
    "Mini-Instanz: stark, n = 8": {"klasse": "stark", "n": 8, "R": 100, "f": 50, "seed": 9000},
    "Kern: schwach, n = 100": {"klasse": "schwach", "n": 100, "R": 1000, "f": 50, "seed": 9000},
    "Kern: stark, n = 100": {"klasse": "stark", "n": 100, "R": 1000, "f": 50, "seed": 9000},
    "Kern: unkorreliert, n = 100": {"klasse": "unkorreliert", "n": 100, "R": 1000, "f": 50, "seed": 9000},
    "Kern: Teilsumme, n = 100": {"klasse": "teilsumme", "n": 100, "R": 1000, "f": 50, "seed": 9000},
    "Kapazität: stark, n = 40": {"klasse": "stark", "n": 40, "R": 1000, "f": 50, "seed": 9000},
}
PRESET_HELP = {
    "Stark korreliert, n = 60": "Eine stark korrelierte Instanz (Wert = Gewicht + Konstante) mit 60 Gegenständen: für das einfache B&B schwer (mindestens 10^4 Knoten).",
    "Gegenstück: unkorreliert, n = 60": "Derselbe Zufalls-Seed und dieselbe Größe, aber Wert und Gewicht unabhängig: für das einfache B&B leicht (unter 10^3 Knoten).",
    "Mini-Instanz: stark, n = 8": "Acht Gegenstände: klein genug, um Bruchelement, Kern und Kosten von Hand nachzurechnen.",
    "Kern: schwach, n = 100": "Kernsuche an 15 schwach korrelierten Instanzen: die Suche, die jede Runde neu rechnet, spart nicht verlässlich, und die letzte Runde allein auch nicht.",
    "Kern: stark, n = 100": "Kernsuche an 15 stark korrelierten Instanzen: die Suche, die jede Runde neu rechnet, spart nicht verlässlich; ob die letzte Runde allein (inkrementell) spart, bleibt offen.",
    "Kern: unkorreliert, n = 100": "Kernsuche an 15 unkorrelierten Instanzen: offen, die 15 Instanzen reichen für ein Urteil nicht. In eingefrorenen Zellen mit größerem n spart die Kernsuche hier.",
    "Kern: Teilsumme, n = 100": "Kernsuche an 15 Teilsumme-Instanzen (Wert = Gewicht): hier spart die Kernsuche.",
    "Kapazität: stark, n = 40": "Dieselben 40 Gegenstände, Kapazität von 10 bis 90 %: die Knotenzahl springt hin und her und steigt nicht einfach mit der Kapazität.",
}
