"""Richtwerte für die Rechenzeit der Live-Rechnungen im ungünstigsten Fall (nur Ausgabe, nichts wird gespeichert; hängt von Rechner und Last ab).

Aufruf im Demo-Ordner mit dem Python des Test-venv und `< /dev/null`."""

import os
import sys
import time

DEMO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, DEMO)

import rsk_algorithm as A  # noqa: E402
import rsk_constants as C  # noqa: E402
from rsk_scenario import Settings  # noqa: E402


def zeit(f, *a):
    t = time.perf_counter()
    r = f(*a)
    return r, time.perf_counter() - t


print("Experiment 1, n = 150, R = 10000, Kapazität 50 %:")
for kl in C.KLASSEN:
    a, t = zeit(A.analysiere, Settings(kl, 150, 10000, 50, 9023))
    print(f"  {kl:13s} {t:6.2f} s  Knoten {a.bb.knoten}  abgebrochen {a.bb.abgebrochen}  Zellen {a.zellen}")
print("Experiment 3, n = 100, R = 1000, 15 Instanzen (Kernsatz):")
for kl in C.KLASSEN:
    (k, t) = zeit(A.kern_satz, Settings(kl, 100, 1000, 50, 9000))
    print(f"  {kl:13s} {t:6.2f} s  {k.verdikt.gesamt if k.verdikt else None}")
print("Experiment 3, n = 100, R = 1000, Kapazität 90 % (großes c):")
for kl in C.KLASSEN:
    (k, t) = zeit(A.kern_satz, Settings(kl, 100, 1000, 90, 9000))
    print(f"  {kl:13s} {t:6.2f} s")
print("Experiment 4, n = 40, R = 1000, 17 Stufen:")
for kl in C.KLASSEN:
    ((st, ok), t) = zeit(A.kapazitaets_kurve, Settings(kl, 40, 1000, 50, 9000))
    print(f"  {kl:13s} {t:6.2f} s  geprüft {ok}  größter Wert {max(s.knoten for s in st)}")
