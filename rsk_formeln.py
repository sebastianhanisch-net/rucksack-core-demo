"""Feste Textblöcke der App, die auch in der README stehen (tests/test_claims.py vergleicht beide Fassungen):
Annahmen, Mathematische Formulierung (Markdown mit KaTeX; je Display-Gleichung ein $$-Block) und Literatur."""

from __future__ import annotations

import rsk_evaluation as E


def annahmen_markdown(z: dict) -> str:
    """Tabelle „Wo die Annahmen enden“; die Zahlen kommen aus den eingefrorenen Tabellen (z = rsk_texte.kern_zahlen)."""
    h = z["highs"]
    hs, hi = h[("stark", 60)], h[("invers_stark", 60)]
    return (
        "| Annahme | Was gilt außerhalb |\n"
        "|---|---|\n"
        "| **Das B&B ist die einfachste Form:** Tiefensuche mit Dantzig-Schranke, ohne Kern, Reduktion und Schnitte. | "
        f"Ein anderer Löser verhält sich anders: HiGHS löste die gemessenen stark korrelierten Instanzen (n = 60) im Median mit {E.zahl(hs['median'])} Knoten, "
        f"die invers stark korrelierten im Median mit {E.zahl(hi['median'])} Knoten ({hs['m']} Instanzen je Zelle, 5 Sekunden Grenze). „Schwer“ ist ein Paar aus Verfahren und Klasse. |\n"
        "| **Die Kernsuche ist die Tabellen-DP mit der einfachen Dantzig-Schranke.** | Kernverfahren mit Zustandslisten (Minknap, Combo) sind nicht gemessen; über sie sagt die Demo nichts. |\n"
        "| **Die Instanzen sind erfundene Zufallsinstanzen aus sechs Klassen** nach Pisinger (2005); die Kapazität ist anders gewählt als dort. | "
        "Echte Daten und weitere Klassen der Literatur (etwa Spanner- und mehrfach stark korrelierte Instanzen) sind nicht gemessen. |\n"
        "| **Das Raster:** n = 20, 40, 60, 80, 100, 150 und Wertebereich R = 100, 1 000, 10 000 bei Kapazität 50 % der Gewichtssumme, Kapazität 25 und 75 % nur bei R = 1 000; "
        "je Zelle 40 Instanzen (Kernmessung 30, Teilsumme-Reiter 20, HiGHS 10). | "
        "Die Kippstelle ist nur auf diesem Raster bestimmt: „60 bis 80“ ist Rasterauflösung, keine Schwelle. Für das B&B ist n > 150, für die Kernmessung n > 400 nicht gemessen. |\n"
        "| **Gezählt werden Knoten und DP-Zellen, nicht Rechenzeit.** | Sekunden hängen von Rechner, Sprache (hier Python) und Last ab. Knoten des einfachen B&B und Zellen der DP sind verschiedene Einheiten und stehen nie im Verhältnis. |\n"
        f"| **Das B&B bricht nach {E.zahl(E.KNOTENGRENZE)} Knoten ab.** | Dann ist der Wert eine Untergrenze („mindestens“); Mediane mit mindestens der Hälfte abgebrochener Instanzen sind in den Bildern hohl gezeichnet. |\n"
        "| **„Schwer“ heißt: Median der Knoten mindestens 10^4 oder mindestens die Hälfte der Instanzen abgebrochen.** | "
        "Eine einzelne Instanz kann weit darüber oder darunter liegen; darum steht neben jeder Einzelinstanz die Lage in der eingefrorenen Verteilung. |\n"
    )


FORMELN_MARKDOWN = r"""
**Das Problem.** Gegeben sind Gewichte $w_i$, Werte $p_i$ (ganze Zahlen) und die Kapazität $c$; gesucht ist $x \in \{0,1\}^n$ mit

$$\max \sum_{i=1}^{n} p_i x_i \quad\text{unter}\quad \sum_{i=1}^{n} w_i x_i \le c .$$

Die Gegenstände werden nach der Effizienz $p_i / w_i$ absteigend sortiert (bei Gleichstand der Gegenstand mit dem größeren Gewicht zuerst, dann der kleinere Index). Das **Bruchelement** $b$ ist der erste Gegenstand, der in der gierigen Füllung nicht mehr passt:

$$b = \min\Bigl\{ j : \sum_{i \le j} w_i > c \Bigr\} .$$

Die **Dantzig-Schranke** ist der Wert der linearen Relaxation, abgerundet (die Werte sind ganzzahlig):

$$U = \Bigl\lfloor \sum_{i < b} p_i + \bigl(c - \sum_{i < b} w_i\bigr)\,\frac{p_b}{w_b} \Bigr\rfloor .$$

Die **Rundungslösung** nimmt genau die Gegenstände $0, \dots, b-1$; das Optimum liegt zwischen ihrem Wert und $U$.

**Einfaches Branch-and-Bound.** Tiefensuche in Effizienzreihenfolge, erst „nehmen“, dann „weglassen“. Als Startlösung dient die Rundungslösung, aufgefüllt mit allem, was noch passt. Ein Knoten wird abgeschnitten, wenn die Dantzig-Schranke des Teilproblems den besten bekannten Wert nicht übersteigt. Gezählt werden die ausgewerteten Teilprobleme (Knoten); nach $10^6$ Knoten bricht die Suche ab.

**Tabellen-DP (Prüfer).** Mit $v_i(\gamma)$ als bestem Wert der Gegenstände $1, \dots, i$ bei Kapazität $\gamma$:

$$v_i(\gamma) = \max\bigl( v_{i-1}(\gamma),\; v_{i-1}(\gamma - w_i) + p_i \bigr) .$$

Sie füllt $n \cdot (c + 1)$ Zellen, in jeder Klasse nach derselben Formel; die Klasse wirkt nur über die Gewichtssumme und damit über $c$.

**Zwei Maße für den Kern (core).** Das **Fenster** $F_k = \{b-k, \dots, b+k\}$ lässt nur diese Gegenstände frei (davor alle gewählt, danach alle weggelassen). Der **Fenster-Kern** $m^*$ ist die Zahl der Gegenstände im kleinsten Fenster, dessen Optimum dem Gesamtoptimum gleicht. Der **Kern eines Optimums** $x^*$ ist $[a, b']$ mit

$$a = \min\{ i : x^*_i = 0 \}, \qquad b' = \max\{ i : x^*_i = 1 \} ,$$

und hängt davon ab, welches von mehreren Optima man wählt. Beide Maße beschreiben das Optimum erst im Nachhinein; die **Kernsuche** muss es beweisen.

**Kernsuche mit Beweis.** Sie löst die Fenster $k = 2, 4, 8, \dots$ nacheinander. Ein Fenster ist bewiesen, wenn für jede Festlegung außerhalb die Dantzig-Schranke des Teilproblems mit umgekehrter Festlegung den Fensterwert nicht übersteigt. Kosten: Fensterzahl mal (Restkapazität + 1) je Runde. „Suche“ ist die Summe über alle Runden (jede Runde neu gerechnet), „letzte Runde“ nur die letzte (eine Untergrenze für jede inkrementelle Tabellen-DP). Beides wird in DP-Zellen der vollen DP gemessen.

**Jeroslow-Parität.** Die Gleichung $2x_1 + \dots + 2x_n = n$ mit $x_i \in \{0,1\}$ und ungeradem $n$ hat keine Lösung. Ein einfaches B&B ohne Presolve beweist das erst, nachdem es allen Teilproblemen mit zulässiger LP-Relaxation nachgegangen ist:

$$\binom{n+1}{(n+1)/2} - 1 \quad\text{LP-zulässige Knoten} .$$

Ausgewertet werden $2\cdot\bigl(\binom{n+1}{(n+1)/2} - 1\bigr) + 1$ Teilprobleme.
"""

LITERATUR_MARKDOWN = """
**Literatur** (die verlinkten Fassungen wurden gelesen):
* D. Pisinger, „Where are the hard knapsack problems?“, Computers & Operations Research 32(9), 2005, S. 2271 bis 2284, gelesen in der Vorfassung als [DIKU-Bericht 03-08](https://di.ku.dk/forskning/Publikationer/tekniske_rapporter/tekniske-rapporter-2003/03-08.pdf): Instanzklassen und Kapazitätsregel. Die sechs Klassen hier folgen ihr, die Kapazität ist anders gewählt (dort h/(H+1) der Gewichtssumme mit H = 100 und h = Nummer der Instanz, hier f · Σw mit festem Anteil f).
* S. Martello, D. Pisinger, P. Toth, „New trends in exact algorithms for the 0-1 knapsack problem“, [DIKU-Bericht 97-10](https://di.ku.dk/forskning/Publikationer/tekniske_rapporter/tekniske-rapporter-1997/97-10.pdf) (1997), Abschnitt 3: der Kern (core) nach E. Balas und E. Zemel (Operations Research 28(5), 1980; nicht selbst gelesen).
* B. Krishnamoorthy, G. Pataki, „Column basis reduction and decomposable knapsack problems“, [arXiv:0807.1317](https://arxiv.org/abs/0807.1317), Beispiel 2: eine Vereinfachung der Paritätsinstanz von R. G. Jeroslow (Mathematical Programming 6, 1974; nicht selbst gelesen), hier als Beispielfamilie nachgerechnet.
"""
