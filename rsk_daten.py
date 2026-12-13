"""Zugriff auf die eingefrorenen Messdaten (`daten/*.csv`, erzeugt von tools/rsk_mess.py) und die daraus abgeleiteten Tabellen (`daten/rsk_tabellen.json`, tools/rsk_make_tables.py).

Alle Funktionen lesen nur; der Cache ist je Prozess. Zellen = (Klasse, f, R, n) mit je 40 Instanzen (Mess-Seeds 510000 ff. bzw. 100000 ff. bei der Wiederholung).
"""

from __future__ import annotations

import csv
import json
from functools import lru_cache
from pathlib import Path

DATEN = Path(__file__).resolve().parent / "daten"
_TEXT = {"klasse", "status", "presolve"}
_FLOAT = {"d", "sekunden"}

KLASSEN_DATEIEN = ("klassen_f50", "klassen_f25_75")


@lru_cache(maxsize=None)
def zeilen(name: str) -> tuple[dict, ...]:
    """Zeilen einer CSV-Datei (ohne Endung) als Wörterbücher; Zahlen sind umgewandelt."""
    out = []
    with open(DATEN / f"{name}.csv", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            out.append({k: (v if k in _TEXT else float(v) if k in _FLOAT else int(v)) for k, v in r.items()})
    return tuple(out)


@lru_cache(maxsize=None)
def zellen_knoten(namen: tuple[str, ...] = KLASSEN_DATEIEN) -> dict[tuple[str, int, int, int], list[tuple[int, int]]]:
    """{(Klasse, f_pct, R, n): [(Knoten, abgebrochen)] nach Instanznummer} aus den Klassen-Läufen."""
    z: dict = {}
    for name in namen:
        for r in zeilen(name):
            z.setdefault((r["klasse"], r["f_pct"], r["R"], r["n"]), []).append((r["inst"], r["knoten"], r["abgebrochen"]))
    return {k: [(kn, ab) for _, kn, ab in sorted(v)] for k, v in z.items()}


def zelle(klasse: str, f: int, R: int, n: int) -> list[tuple[int, int]] | None:
    return zellen_knoten().get((klasse, f, R, n))


@lru_cache(maxsize=1)
def kapazitaets_zellen() -> dict[tuple[str, int, int], list[tuple[int, int]]]:
    """{(Klasse, n, f_pct): [(Knoten, abgebrochen)]} aus dem Kapazitätslauf (R = 1000)."""
    z: dict = {}
    for r in zeilen("kapazitaet_f"):
        z.setdefault((r["klasse"], r["n"], r["f_pct"]), []).append((r["inst"], r["knoten"], r["abgebrochen"]))
    return {k: [(kn, ab) for _, kn, ab in sorted(v)] for k, v in z.items()}


def kern_zeilen() -> tuple[dict, ...]:
    """Alle Kernmessungen (Original, Basis 520000, und Wiederholung, Basis 100000), je Zeile mit Feld `satz`."""
    return tuple({**r, "satz": "orig"} for r in zeilen("kern_orig")) + tuple({**r, "satz": "replik"} for r in zeilen("kern_replik"))


@lru_cache(maxsize=1)
def tabellen() -> dict:
    with open(DATEN / "rsk_tabellen.json", encoding="utf-8") as fh:
        return json.load(fh)
