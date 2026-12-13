"""Vergleich der neu gerechneten Rohdaten (daten/*.csv) mit den Rohdaten der Planung (rucksack-planung/vormessung/...), Zeile für Zeile (nur lokal).

Aufruf: tools/rsk_vergleich_plan.py <neu.csv> <alt.csv> <Schlüsselspalten,...> <Vergleichsspalten,...>
Gleiche Instanz = gleicher Schlüssel (Klasse, R, n, f, Instanznummer). Gibt aus, wie viele Zeilen in beiden stehen, in wie vielen die Vergleichsspalten gleich sind und welche abweichen.
Letzte Zeile: GESAMT: <n> Prüfungen, <m> Fehler (Fehler = Zeilen mit abweichender Vergleichsspalte; fehlende Zeilen werden gesondert gemeldet).
"""

from __future__ import annotations

import csv
import sys


def lade(pfad: str, schluessel: list[str]) -> dict:
    with open(pfad, encoding="utf-8") as fh:
        return {tuple(r[k] for k in schluessel): r for r in csv.DictReader(fh)}


def main() -> int:
    neu = lade(sys.argv[1], sys.argv[3].split(","))
    alt = lade(sys.argv[2], sys.argv[3].split(","))
    spalten = sys.argv[4].split(",")
    gemeinsam = sorted(set(neu) & set(alt))
    abw = [k for k in gemeinsam if any(neu[k][s] != alt[k][s] for s in spalten)]
    nur_neu, nur_alt = set(neu) - set(alt), set(alt) - set(neu)
    print(f"neu {len(neu)} Zeilen, alt {len(alt)} Zeilen, gemeinsam {len(gemeinsam)}, nur neu {len(nur_neu)}, nur alt {len(nur_alt)}")
    for k in abw[:10]:
        print("Abweichung", k, {s: (neu[k][s], alt[k][s]) for s in spalten if neu[k][s] != alt[k][s]})
    print(f"GESAMT: {len(gemeinsam)} Prüfungen, {len(abw)} Fehler (Zeilen mit abweichenden Spalten {','.join(spalten)})")
    return 1 if abw else 0


if __name__ == "__main__":
    raise SystemExit(main())
