# 🧩 Wo wird der Rucksack schwer? Instanzklassen und der Kern (core)

Interaktive Konzept-Demo zum **0/1-Rucksack** (knapsack): Aus Gegenständen mit Gewicht und Wert soll die Auswahl mit dem größten Gesamtwert gewählt werden, die in den Rucksack passt. Die Demo ist ein Stück der Reihe „Rucksack-Familie“ von [Sebastian Hanisch](https://sebastianhanisch.net). Die App läuft unter `https://sebastianhanisch-rucksack-core-demo.streamlit.app/`, sobald sie bereitgestellt ist; der Quelltext liegt unter `github.com/sebastianhanisch-net/rucksack-core-demo`.

Sie beantwortet zwei Fragen. **Erstens:** Wann wird die Aufgabe für ein *einfaches* Branch-and-Bound (B&B) schwer, und was hat das mit der Kopplung von Wert und Gewicht zu tun? **Zweitens:** Der Kern (core), die wenigen Gegenstände, auf die es beim Optimum ankommt, ist im Median klein. Ist deshalb auch seine Suche billig? Alle Instanzen sind erfunden (Zufallsinstanzen aus sechs Klassen). Es geht um ein Verfahren und seine Zähleinheiten (Knoten, Tabellenzellen), nicht um Rechenzeit.

## Kernfrage und Kernbotschaft

**Wann wird ein Rucksack für ein einfaches B&B schwer, und was kostet die Suche nach dem Kern?** Die Antwort in einem Absatz (derselbe Text steht in der App):

**Ob ein Rucksack für ein einfaches Branch-and-Bound (B&B: Dantzig-Schranke, ohne Kern und Schnitte) schwer wird, hängt stark daran, wie eng Wert und Gewicht gekoppelt sind; bei enger Kopplung wächst der Aufwand zusätzlich mit der Zahl der Gegenstände.** Bei „Wert = Gewicht + Konstante“ (stark, invers stark und fast stark korreliert) liegt der Median der Knoten bei n = 60 (R = 1000, Kapazität 50 %) über 10^4 (stark 33 853, invers stark 15 109, fast stark 34 108); in den 14 gemessenen Zellen aus Wertebereich R und Kapazität kippt er bei n = 60 in 10 und bei n = 80 in 4 Zellen (Kipp: Median mindestens 10^4 oder mindestens die Hälfte der Instanzen abgebrochen; Raster 20 bis 150, 40 Instanzen je Zelle). Bei unabhängigen und schwach gekoppelten Werten bleibt der Median in allen gemessenen Zellen bis n = 150 unter 2 300. Der **Kern** (core), die Gegenstände, auf die es ankommt, ist im Median klein (5 bis 42 Gegenstände bei n = 50 bis 400; bei schwach korrelierten Instanzen streut er stark, größter Wert einer Instanz 395 bei n = 400), sein Beweis nicht: Mit der einfachen Dantzig-Schranke und der Tabellen-DP spart die Kernsuche in schwach, stark, invers stark und fast stark in keiner der 32 Zellen verlässlich, wenn jede Runde neu gerechnet wird (in allen 32 Zellen brauchen mindestens 30 % der Instanzen mehr DP-Zellen als die volle DP; Median der Kosten 0,61 bis 1,79 der vollen DP); ob eine inkrementelle Suche spart, ist in 17 von 32 Zellen offen (in 15 bleibt auch die letzte Runde allein unentschieden, in 2 spart sie zwar, ist aber nur eine Untergrenze). **Gegenlage:** Das gilt für Verteilungen und dieses Verfahren. Bei den gekoppelten Klassen streut eine Einzelinstanz um Größenordnungen (p90 ÷ p10 mindestens 100 in 50 von 56 Zellen mit n ≥ 60; schwach 1 von 20, unkorreliert 0 von 20), HiGHS löst stark korrelierte Instanzen (n = 60 und 100) im Median mit 1 Knoten (10 Instanzen je Zelle), invers stark korrelierte nicht (Median 9 203 Knoten bei n = 60), und Kernsuchen mit Zustandslisten sind nicht gemessen.

Was die Aussagen **nicht** sagen: keine Rangfolge der gekoppelten Klassen (die Mediane zweier Reihen aus je 40 Instanzen derselben Verteilung unterscheiden sich bis zum 22,7-Fachen), nichts über andere Löser als das beschriebene einfache B&B, nichts über Kernverfahren mit Zustandslisten (Minknap, Combo), nichts über Instanzen mit n > 150 (B&B) bzw. n > 400 (Kern).

## Modell

* **Aufgabe:** maximiere $\sum p_i x_i$ unter $\sum w_i x_i \le c$, $x_i \in \{0,1\}$; ganze Zahlen. Die Gegenstände werden nach p/w absteigend sortiert (Gleichstand: größeres Gewicht zuerst, dann kleinerer Index).
* **Bruchelement b** = erster Gegenstand, der in der gierigen Füllung nicht mehr passt; **Dantzig-Schranke U** = abgerundeter Wert der linearen Relaxation; **Rundungslösung** = die Gegenstände 0 bis b−1.
* **Klassen** (nach Pisinger 2005, geprüft an der Vorfassung DIKU-Bericht 03-08, siehe Literatur; die Kapazität ist anders gewählt als dort; d = ⌊R/10⌋, Gewicht w in 1 bis R, bei invers stark p in 1 bis R und w = p + d, also w in d + 1 bis R + d): *unkorreliert* (p unabhängig in 1 bis R), *schwach* (p in max(1, w−d) bis w+d), *stark* (p = w + d), *invers stark* (w = p + d), *fast stark* (p in w+d−r bis w+d+r mit r = ⌊R/500⌋; die App bietet sie erst ab R = 1000 an, weil bei R = 100 r = 0 ist und sie dann dieselbe Verteilung wie *stark* hat), *Teilsumme* (p = w; Ziel c = ⌊Σw/2⌋, **nicht gepflanzt**).
* **Kapazität** c = ⌊Anteil · Σw⌋ (mindestens 1), Regler 10 bis 90 % in Schritten von 5 %. **Zufalls-Seed:** Zufalls-Seed der Oberfläche = Seed-Basis, die Einzelinstanz ist Instanz 0 dieser Basis. Messreihen: Basen 510000 bis 540000 und, für die Wiederholung, 100000; Voreinstellungen: ab 9000.
* **Zähleinheiten:** B&B-**Knoten** (geprüfte Teilprobleme, Tiefensuche, erst „nehmen“, Startlösung = Rundung plus Auffüllen, Grenze 10^6: Abbruch macht Werte zu Untergrenzen), **DP-Zellen** n·(c+1) und Fenster-Zellen der Kernsuche. **Knoten und Zellen stehen nie im Verhältnis.**
* **Kern (core), zwei Maße:** (1) der **Fenster-Kern** m\*: Zahl der Gegenstände im kleinsten symmetrischen Fenster b−k bis b+k, dessen Optimum (außerhalb festgelegt: davor alle gewählt, danach alle weggelassen) dem Gesamtoptimum gleicht; (2) der **Kern eines Optimums** [a, b]: a = erste Null, b = letzte Eins eines gewählten Optimums; er hängt davon ab, welches von mehreren Optima man wählt.
* **Kernsuche mit Beweis:** Fenster k = 2, 4, 8, … nacheinander mit Tabellen-DP lösen, bis die einfache Dantzig-Schranke jede Festlegung außerhalb beweist. Kosten in DP-Zellen als Anteil der vollen DP: **Orakel** (der Kern wäre gratis bekannt), **Suche** (jede Runde neu gerechnet), **letzte Runde** (Untergrenze jeder inkrementellen Tabellen-DP).
* Formeln stehen im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

* **Verdikte** sind reine Funktionen in `rsk_evaluation.py`; Regeln und Schwellen wurden vor den Messläufen festgelegt (Abstimm-Seeds ab 9000, Mess-Seeds ab 100000):
  * *Kippstelle* einer Zelle (Klasse, Kapazität, R): kleinstes n des Rasters, dessen Zelle kippt (Median der Knoten ≥ 10^4 oder Anteil abgebrochener Instanzen ≥ 0,5); Gleichstand zählt als Kipp. Unsicherheit: Bootstrap mit 1 000 Ziehungen der Instanzen je Zelle (80-%-Intervall, Zufalls-Seed 100001).
  * *Kernsuche je Zelle:* „nichts“ (gemeint: spart nicht verlässlich; der Median der Kosten kann dabei unter der vollen DP liegen), wenn mindestens 25 % der Instanzen mehr Zellen brauchen als die volle DP oder die untere Grenze des 80-%-Bootstrap-Intervalls des Medians mindestens 0,5 ist; „spart“, wenn der Anteil unter 25 % und die obere Grenze unter 0,5 liegt; sonst „offen“ (Zufalls-Seed 100003). Gesamtverdikt aus Suche (S) und letzter Runde (E): E „nichts“ gibt „spart nicht verlässlich, auch inkrementell nicht“; S und E „spart“ gibt „spart“; S „nichts“ und E „spart“ gibt „spart nur inkrementell“; S „nichts“ und E „offen“ gibt „spart bei Neuberechnung nicht verlässlich, inkrementell offen“; S „offen“ gibt „offen“.
  * *Kapazität (eine Instanz):* weniger als drei nicht abgebrochene Stufen: zensiert; größter ÷ kleinster Wert ≤ 2: flach; sonst steigt, fällt (Gleichstände erlaubt) oder nicht monoton. *Mediane über Stufen:* Rauschband Faktor 5, zensierte Stufen (Abbruchanteil ≥ 0,5) zählen nicht.
  * *Teilsumme:* „schwer für dieses B&B“, wenn der Median der Knoten ≥ 10^4 oder mindestens die Hälfte abgebrochen ist.
* **Prüfer:** Die Tabellen-DP bestätigt in jeder Rechnung den Wert des B&B und der Kernsuche; die Rohdatenläufe prüfen jede Zeile (B&B-Wert gleich DP-Optimum, bei Abbruch höchstens; Kernsuche trifft das DP-Optimum; Meet-in-the-middle für die Teilsumme).
* **Zufallsquelle:** SplitMix64 (`rsk_rng.py`, wörtliche Kopie der Vorlage plus drei Ergänzungen), mit Zufallszahlen ohne die C-Bibliothek des Rechners: Instanzen sind auf jeder Plattform gleich.
* **HiGHS** (Gegenprobe, 5 Sekunden, ein Thread, mip_rel_gap = 0) lief nur beim Messen (`tools/rsk_mess.py highs`); die App importiert es nicht.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen dieser Tabelle werden in `tests/test_claims.py` aus den Rohdaten (`daten/*.csv`) mit numpy neu gezählt (Zahl → Test). Die Rohdaten sind eingefroren; ihre Bedingungen stehen in jeder Zeile.

| Befund (Bedingung) | Zahl | Test |
|---|---|---|
| Median der Knoten bei n = 60, R = 1000, Kapazität 50 %, 40 Instanzen | stark 33 853, invers stark 15 109, fast stark 34 108 | `test_median_bei_n_60_ueber_zehntausend_in_den_drei_gekoppelten_klassen` |
| Kippstelle in den 14 Zellen (stark 5, invers stark 5, fast stark 4; Raster 20, 40, 60, 80, 100, 150) | n = 60 in 10 Zellen, n = 80 in 4 (stark 5 mal 60; invers stark 2 mal 60, 3 mal 80; fast stark 3 mal 60, 1 mal 80) | `test_kippstellen_14_zellen_10_bei_n_60_und_4_bei_n_80` |
| unkorreliert, schwach, Teilsumme: kein Kipp bis n = 150 in allen 5 Zellen; größter Zellenmedian von unkorreliert und schwach | 2 221,5 (unter 2 300) | `test_leichte_klassen_bleiben_in_allen_zellen_unter_2300_und_kippen_nie` |
| Wiederholung mit neuen Zufalls-Seeds (R = 1000, Kapazität 50 %, 40 Instanzen) | dieselbe Kippstelle n = 60 in allen drei gekoppelten Klassen | `test_wiederholung_trifft_dieselbe_kippstelle_in_allen_drei_gekoppelten_klassen` |
| Rauschen: stark gegen „fast stark“ bei R = 100 (dort r = 0, dieselbe Verteilung), Verhältnis der Mediane | bis 22,7 (n = 80); in der Wiederholung bis 5,8 (1 von 18 Zellen über 5) | `test_rauschen_zwillingszellen_bis_22_7_und_wiederholung_bis_5_8` |
| Einzelinstanz: p90 ÷ p10 mindestens 100, Zellen mit n ≥ 60 (bei Abbruch Untergrenze) | stark 17 von 20, invers stark 18 von 20, fast stark 15 von 16 (gekoppelte Klassen zusammen 50 von 56); schwach 1 von 20, unkorreliert 0 von 20 | `test_einzelinstanz_streut_in_den_gekoppelten_klassen_in_50_von_56_zellen` |
| DP-Zellen bei n = 100, R = 1000, Kapazität 50 % | Klassenmedian 2,50 bis 3,01 Millionen, je Instanz 2,21 bis 3,29 Millionen, in allen sechs Klassen (dieselbe Formel n·(c+1)) | `test_dp_zellen_bei_n_100_klassenmedian_2_50_bis_3_01_millionen_je_instanz_2_21_bis_3_29` |
| Median stark gegen unkorreliert bei n = 100, R = 1000, Kapazität 50 % | mindestens 3 034 (stark: abgebrochen bei 10^6, Untergrenze; unkorreliert 329,5) | `test_verhaeltnis_stark_zu_unkorreliert_bei_n_100_untergrenze_3034` |
| Fenster-Kern m\*, Median je Klasse bei n = 50 / 100 / 200 / 400 (R gebündelt, 30 Instanzen je Zelle) | unkorreliert 5/7/11/14, schwach 16/13/20/16, stark 13/15/19/23, invers stark 11/13/18/24, fast stark 15/21/29/42, Teilsumme 15/15/17/25; größter Wert einer Instanz 395 (schwach, n = 400): der Median beschreibt die Verteilung nicht | `test_kern_je_zelle_30_instanzen_und_kerngroesse_median_5_bis_42` |
| Kernsuche mit Neuberechnung, einfache Schranke, Tabellen-DP: Zellen der Klassen schwach, stark, invers stark, fast stark | spart in keiner der 32 Zellen verlässlich: Anteil der Instanzen mit mehr Zellen als die volle DP mindestens 0,30 in allen 32 Zellen; Median der Kosten 0,61 bis 1,79 der vollen DP, in 11 der 32 Zellen unter 1 (0,61 bis 0,88) | `test_kernsuche_spart_nicht_verlaesslich_in_32_von_32_zellen_der_vier_klassen` |
| Dieselben 32 Zellen, letzte Runde allein (Untergrenze jeder inkrementellen Tabellen-DP) | 15 „nichts“ (Regel in der Methodik), 15 offen, 2 „spart“ | `test_letzte_runde_15_zellen_nichts_15_offen_2_spart` |
| Gesamtverdikte je Klasse (8 Zellen: R = 1000 und 10 000 mal n = 50, 100, 200, 400) | Teilsumme „spart“ 8; unkorreliert „spart“ 5, „offen“ 1, „bei Neuberechnung nicht verlässlich, inkrementell offen“ 2; schwach „nicht verlässlich, auch inkrementell nicht“ 7 und „inkrementell offen“ 1; stark „bei Neuberechnung nicht verlässlich, inkrementell offen“ 8; invers stark „nicht verlässlich, auch inkrementell nicht“ 8; fast stark „inkrementell offen“ 6 und „spart nur inkrementell“ 2 | `test_gesamtverdikte_je_klasse_wie_in_der_readme` |
| Gegenprobe zu „spart nicht verlässlich“: Teilsumme und unkorreliert | Teilsumme 8 von 8 „spart“; unkorreliert „spart“ bei R = 1000 mit n = 200, 400 und R = 10 000 mit n = 50, 100, 400, nicht im Live-Bereich der App (R = 1000, n ≤ 100) | `test_gegenprobe_kernsuche_spart_in_teilsumme_und_unkorreliert` |
| Kosten des Orakel-Kerns (gratis bekannt), Zellenmedian der vier Klassen | 0,002 bis 0,15 der vollen DP | `test_orakel_kern_kostet_in_allen_48_zellenmedianen_hoechstens_0_17_der_vollen_dp` |
| Zwei unabhängige Zufalls-Seed-Sätze (je 15 Instanzen): dasselbe Suche-Verdikt | 42 von 48 Zellen; die vorab festgelegte Schwelle 44 ist **nicht erreicht**, die 6 Abweichungen liegen in unkorreliert und fast stark | `test_zwei_seed_saetze_gleiches_suche_verdikt_in_42_von_48_zellen_unter_der_schwelle_44` |
| Kapazität, Median stark, n = 60, R = 1000, f = 10, 20, …, 90 %, 40 Instanzen je Stufe | 3 013 / 15 479 / 16 924 / 36 414 / 33 853 / 131 807 / 49 249 / 15 720 / 43 126; Verdikt „nicht monoton“ (Anstieg 43,7, Abfall 8,4); unkorreliert „flach“; invers stark n = 60 „nicht monoton“; bei n = 100 stark ab f = 40 % zensiert (Abbruchanteil mindestens 0,5), invers stark nur bei f = 20 %; bei f = 30 bis 90 % ist der Abbruchanteil unter 0,5 und der Median gemessen (569 342 bei 30 %, 1 096 bei 90 %); die Zählung der Methodik endet an der ersten zensierten Stufe | `test_kapazitaet_median_stark_n_60_und_die_verdikte` |
| Eine feste stark korrelierte Instanz, n = 50, R = 1000, 181 Kapazitätsschritte zu 0,5 % | Minimum 70 Knoten (11,5 %), Maximum mindestens 1 000 000 (51 %, abgebrochen); 142 steigend, 36 fallend, 2 gleich | `test_feste_instanz_minimum_70_maximum_abgebrochen_142_steigend_36_fallend` |
| Teilsumme nach Dichte d = n ÷ log₂ R, Ziel Σw/2 nicht gepflanzt, 20 Instanzen je Zelle | schwer für dieses B&B bei d ≤ 1,25 (n = 20), ≤ 1,5 (n = 30), ≤ 2,0 (n = 40), leicht ab d ≥ 3 (n = 40; n = 20 ab 1,5, n = 30 ab 2); exakte Lösung vorhanden bei d = 1,0 in 3, 3, 1 von 20; n = 20, d = 1,0: Median 64 291 bei 17 Instanzen ohne gegen 6 361 bei 3 mit Lösung | `test_teilsumme_dichte_schwelle_wandert_mit_n_nach_oben` |
| Jeroslow-Parität, einfaches B&B ohne Presolve | n = 21: 705 431 LP-zulässige und 1 410 863 ausgewertete Teilprobleme (Formel C(n+1, (n+1)/2) − 1, geprüft per `linprog` für n = 3, 5, 7) | `test_jeroslow_n_21_705431_und_1410863_und_highs_50_von_50`, `test_jeroslow_gegen_linprog` |
| HiGHS (highspy 1.16.1) an dieser Parität, n = 9, 15, 21, 27, 41, je fünf Läufe | „unzulässig“ in 50 von 50 Läufen, 0 Knoten mit Presolve, 1 Knoten ohne (Ursache nicht untersucht) | `test_jeroslow_n_21_705431_und_1410863_und_highs_50_von_50` |
| HiGHS an Rucksackinstanzen (R = 1000, Kapazität 50 %, 10 Instanzen je Zelle, 5 s) | unkorreliert und stark (n = 60, 100): Median 1 Knoten; invers stark n = 60: Median 9 203, 1 von 10 nicht bewiesen; n = 100: Median 6 353, 4 von 10 nicht bewiesen (Wert hängt von Zeitlimit und Rechner ab: ein Neulauf bei der Prüfung ergab 7 383) | `test_highs_zeilen_median_1_bei_stark_9203_bei_invers_stark_n_60` |

Die zehn Messläufe meldeten zusammen 20 543 Prüfungen und 0 Fehler (Summe der Zeilen `GESAMT` in `daten/lauf_*.txt`; `tests/test_daten.py` zählt sie nach).

**Nicht in den Tests, nur in dieser README:** die Laufzeit-Richtwerte der App (`tools/rsk_zeit.py`: am Reglermaximum bis etwa 1 s je Live-Rechnung, gemessen bis 0,49 s bei fünf Wiederholungen, bis 0,78 s auf einem belasteten Rechner bei der Prüfung; Sekunden sind rechner- und lastabhängig).

## Beispiele zum Nachrechnen (in der App im Kasten „So funktioniert die Demo“)

* **Beispiel A** (stark korreliert, n = 8, p = w + 10, Gewichte 11, 21, 23, 29, 36, 44, 53, 55, Kapazität c = 136 = Hälfte der Gewichtssumme): Rundungslösung 170, **Dantzig-Schranke 189**, **Optimum 185**, das einfache B&B braucht **26 Knoten**, die DP **1 096 Zellen** (8 · 137). Fenster-Kern **m\* = 5**, Kern des Optimums **[3, 5]**: zwei verschiedene Maße. Die Kernsuche kommt in der ersten Runde zum Ziel (410 Zellen). Bei acht Gegenständen deckt das Fenster 5 davon ab: das erklärt die Begriffe und belegt keine Kosten.
* **Beispiel C** (Gewichte 15, 23, 32, 33, 35, 38, 42, 43, p = w + 10, c = 130): Optimum 170 mit zwei Mengen; Kerne [0, 6] und [1, 6]: **die Kerngröße hängt vom gewählten Optimum ab**, m\* = 7.
* **Beispiel T** (Teilsumme, Gewichte 12, 18, …, 66): Ziel 197 ist nicht erreichbar (293 Knoten), Ziel 198 schon (1 Knoten).
* Die Handwerte A bis D, T und J (Beispiel B: unkorrelierte Gewinne 30, 7, 41, 12, 38, 25, 9, 44, Optimum 153 mit 13 Knoten; Beispiel D: Kapazität 56 und 67 gleiche Gegenstände mit 12 und 40 Knoten; Jeroslow n = 5 und 7: 19 und 69 LP-zulässige Knoten) prüft `tests/test_algorithm.py` gegen die Module und `tests/unabhaengig.py` (Aufzählung, Rekursion, Stapel, Bruchzahlen, `linprog`).

## Ehrliche Grenzen

Die Annahmen und was außerhalb von ihnen gilt (derselbe Text steht in der App unter „🚧 Wo die Annahmen enden“):

| Annahme | Was gilt außerhalb |
|---|---|
| **Das B&B ist die einfachste Form:** Tiefensuche mit Dantzig-Schranke, ohne Kern, Reduktion und Schnitte. | Ein anderer Löser verhält sich anders: HiGHS löste die gemessenen stark korrelierten Instanzen (n = 60) im Median mit 1 Knoten, die invers stark korrelierten im Median mit 9 203 Knoten (10 Instanzen je Zelle, 5 Sekunden Grenze). „Schwer“ ist ein Paar aus Verfahren und Klasse. |
| **Die Kernsuche ist die Tabellen-DP mit der einfachen Dantzig-Schranke.** | Kernverfahren mit Zustandslisten (Minknap, Combo) sind nicht gemessen; über sie sagt die Demo nichts. |
| **Die Instanzen sind erfundene Zufallsinstanzen aus sechs Klassen** nach Pisinger (2005); die Kapazität ist anders gewählt als dort. | Echte Daten und weitere Klassen der Literatur (etwa Spanner- und mehrfach stark korrelierte Instanzen) sind nicht gemessen. |
| **Das Raster:** n = 20, 40, 60, 80, 100, 150 und Wertebereich R = 100, 1 000, 10 000 bei Kapazität 50 % der Gewichtssumme, Kapazität 25 und 75 % nur bei R = 1 000; je Zelle 40 Instanzen (Kernmessung 30, Teilsumme-Reiter 20, HiGHS 10). | Die Kippstelle ist nur auf diesem Raster bestimmt: „60 bis 80“ ist Rasterauflösung, keine Schwelle. Für das B&B ist n > 150, für die Kernmessung n > 400 nicht gemessen. |
| **Gezählt werden Knoten und DP-Zellen, nicht Rechenzeit.** | Sekunden hängen von Rechner, Sprache (hier Python) und Last ab. Knoten des einfachen B&B und Zellen der DP sind verschiedene Einheiten und stehen nie im Verhältnis. |
| **Das B&B bricht nach 1 000 000 Knoten ab.** | Dann ist der Wert eine Untergrenze („mindestens“); Mediane mit mindestens der Hälfte abgebrochener Instanzen sind in den Bildern hohl gezeichnet. |
| **„Schwer“ heißt: Median der Knoten mindestens 10^4 oder mindestens die Hälfte der Instanzen abgebrochen.** | Eine einzelne Instanz kann weit darüber oder darunter liegen; darum steht neben jeder Einzelinstanz die Lage in der eingefrorenen Verteilung. |

Außerdem: Die Live-Rechnung der Kernsuche läuft nur bis n = 100 und R = 1000 (15 Instanzen je Klick), die Kapazitätskurve nur bis n = 40; darüber zeigt die App die eingefrorenen Zellen. Das Kern-Verdikt der 15 Live-Instanzen kann vom Verdikt der 30 eingefrorenen Instanzen einer Zelle abweichen (Rauschen; zwei Zufalls-Seed-Sätze stimmen in 42 von 48 Zellen überein). Literatur siehe unten.

## Befunde und Korrekturen gegenüber dem Plan

Der Plan (Vormessung und Handbeispiele) wurde im Bau mit den eigenen Modulen vollständig neu gemessen. **Alle 11 940 verglichenen Rohzeilen sind zeilenweise gleich den Planmessungen** (Klassen 4 320 + 2 880, Wiederholung 720, Kapazität 2 160, Kern 720 + 720, Teilsumme-Dichte 420; Knoten, Zellen, Optima, Kernzahlen; `tools/rsk_vergleich_plan.py`, 0 Abweichungen). Abweichungen gibt es nur in Auswertung und Randdaten:

* **Orakel-Kern:** Der Plan nennt 0,007 bis 0,043 der vollen DP; die Zellenmediane der vier Klassen liegen bei 0,002 bis 0,15. Der Satz „der Kern ist im Median klein und billig“ gilt weiter, die Spanne ist größer als im Plan.
* **Verhältnis stark zu unkorreliert (n = 100):** mindestens 3 034, nicht 3 035 (Untergrenze 1 000 001 ÷ 329,5 = 3 034,9; der Plan hatte aufgerundet).
* **HiGHS, invers stark, n = 100:** Median 6 353 statt 7 548 Knoten (mit dem Zeitlimit von 5 Sekunden; 4 von 10 nicht bewiesen wie im Plan). Die HiGHS-Zeilen sind Messungen auf einem anderen Rechner und nicht neu rechenbar.
* **Voreinstellung „Kern: stark, n = 100“:** Die 15 Live-Instanzen (Zufalls-Seed 9000) ergeben „spart bei Neuberechnung nicht verlässlich, inkrementell offen“ (der Plan erwartete „auch inkrementell nicht“). Das passt zu den 8 von 8 eingefrorenen stark-Zellen und steht so im Hilfetext. Die anderen drei Kern-Voreinstellungen bestätigen die Plan-Verdikte (schwach „auch inkrementell nicht“, unkorreliert „offen“, Teilsumme „spart“).
* **Voreinstellung „Kapazität: stark, n = 40“:** Maximum 56 126 Knoten bei 50 % wie im Plan, aber das Minimum liegt bei 143 Knoten (f = 10 %), nicht bei 58; der Verlauf ist an 20 von 20 Zufalls-Seeds (9000 bis 9019) „nicht monoton“ (Schritt 5 %). Die Ursache der Abweichung beim Minimum wurde nicht untersucht.
* **Zwei Seed-Sätze:** 42 von 48 Zellen mit gleichem Suche-Verdikt, Schwelle 44: wie im Plan **nicht bestätigt**.
* **Bootstrap:** Jeder Aufruf zieht aus einem eigenen Strom (Zufalls-Seed 100001 bzw. 100003) statt aus einem gemeinsamen; alle Zählungen (Kippstellen, Kernverdikte) stimmen trotzdem mit dem Plan überein.
* **Umfang:** HiGHS steht nur in `tools/` (keine Modul-Abhängigkeit der App; `requirements.txt` bleibt bei streamlit, numpy, plotly); das Handbeispiel A ist ein live gerechneter Erklärkasten statt einer Voreinstellung; der Regler n beginnt bei 6 (Plan: 20), damit die Mini-Instanz einstellbar ist. Zusätzlich gemessen: Streuung bei unkorreliert (0 von 20) und Teilsumme.

## Tests

`tests/` (Anzahl und Laufzeit siehe unten): Handwerte der Beispiele A bis D, T, J; **Orakel-Tests** gegen die Aufzählung aller Teilmengen, Rekursion, Stapel, Bruchzahlen und `linprog` (Zufallsinstanzen aus `random`, nicht aus der Zufallsquelle der Demo); Eigenschaftstests (B&B gleich DP in 200 Zufallsinstanzen, Optimum höchstens Dantzig-Schranke, Fenster monoton in k, Kernsuche gleich DP-Wert); Randfälle (n = 1 und 2, alles passt, nichts passt, Gleichstände, c = 1, Reglerränder aller Klassen); Verdikte an allen Grenzfällen; Kopier-Tests der gemeinsamen Module (`rsk_rng.py` byte-gleich der Vorlage); Neu-Rechnen einer Stichprobe der Rohdaten; Claims-Tests (jede Zahl der README mit Zählung und Gegenprobe); AppTest (Voreinstellungen, Reglerränder, jeder Auswahlwert, Permalink). `scipy` wird nur von den Tests gebraucht.

```
python -m pytest tests -q
```

239 Tests, alle grün; die Laufzeit liegt bei etwa 38 Sekunden auf dem Entwicklungsrechner (ein Lauf: 37,6 s; plattformabhängig). Zusammensetzung (gesammelte Tests je Datei): Verdikte 55, Claims 57, gemeinsame Module 30, Randfälle 25, Layout 17, Daten 15, Handbeispiele und Algorithmus 12, Orakel 11, Voreinstellungen 7, Oberfläche (AppTest) 7, Fußzeile 2, Laufzeit-Importe 1. Einzelne Tests sind parametrisiert (zum Beispiel je Klasse).

## Dateistruktur

| Datei | Inhalt |
|---|---|
| `app.py` | Oberfläche: vier Experimente, zwei Reiter, Annahmen, Formeln |
| `rsk_rng.py`, `rsk_gen.py`, `rsk_dp.py` | gemeinsame Module der Rucksack-Familie (Zufallsquelle, Instanzgenerator, Tabellen-DP); unveränderlich, durch Kopier-Tests gesichert |
| `rsk_sortieren.py`, `rsk_bb.py`, `rsk_kern.py`, `rsk_jeroslow.py`, `rsk_teilsumme.py` | Sortierung und Dantzig-Schranke, einfaches B&B, Fenster und Kernsuche, Jeroslow-Zählung, Meet-in-the-middle (Prüfer) |
| `rsk_evaluation.py` | Verdikte als reine Funktionen (Regeln K1 bis K6 im Kopf) |
| `rsk_scenario.py`, `rsk_algorithm.py` | Einstellungen und Instanz, Rechnungen der Oberfläche mit Prüfung gegen die DP |
| `rsk_daten.py`, `rsk_texte.py`, `rsk_formeln.py`, `rsk_beispiel.py` | Zugriff auf die eingefrorenen Daten, Texte mit Zahlen aus den Daten, feste Textblöcke, Handbeispiele |
| `rsk_constants.py`, `rsk_presets.py`, `rsk_visualization.py`, `rsk_layout.py` | Konstanten und Voreinstellungen, Permalink, Abbildungen, fester Kopf |
| `daten/*.csv`, `daten/rsk_tabellen.json`, `daten/lauf_*.txt` | Rohdaten der Messläufe (ohne Zeitspalten, außer HiGHS), daraus abgeleitete Tabellen, Protokolle der Läufe |
| `tools/rsk_mess.py`, `tools/rsk_alle_laeufe.sh`, `tools/rsk_make_tables.py` | Messläufe (inklusive HiGHS, braucht `highspy`), alle Läufe nacheinander, Tabellen |
| `tools/rsk_pruefe_gegen_messbasis.py`, `tools/rsk_vergleich_plan.py` | Vergleich der Module mit der Messbasis der Planung und der neuen Rohdaten mit den Rohdaten der Planung |
| `tools/rsk_zeit.py`, `tools/rsk_presets_zeigen.py`, `tools/rsk_zeige_zahlen.py`, `tools/rsk_seite_zeigen.py`, `tools/rsk_readme_bloecke.py` | Hilfen: Laufzeiten, Voreinstellungen, Kennzahlen, Seitentexte, Textblöcke für die README |
| `tests/` | Tests (siehe oben) |

## Bewusst nicht umgesetzt

Kein Löser außer dem einfachen B&B und der Tabellen-DP in der App (HiGHS nur als eingefrorene Gegenprobe); keine Kernverfahren mit Zustandslisten; keine Instanzen mit n > 150 (B&B) bzw. n > 400 (Kern); keine weiteren Instanzklassen der Literatur; keine echten Daten; keine Rechenzeitmessung in der App.

## Literatur

Die verlinkten Fassungen wurden gelesen.

* D. Pisinger, „Where are the hard knapsack problems?“, Computers & Operations Research 32(9), 2005, S. 2271 bis 2284, gelesen in der Vorfassung als [DIKU-Bericht 03-08](https://di.ku.dk/forskning/Publikationer/tekniske_rapporter/tekniske-rapporter-2003/03-08.pdf): Instanzklassen und Kapazitätsregel. Die sechs Klassen hier folgen ihr, die Kapazität ist anders gewählt (dort h/(H+1) der Gewichtssumme mit H = 100 und h = Nummer der Instanz, hier f · Σw mit festem Anteil f).
* S. Martello, D. Pisinger, P. Toth, „New trends in exact algorithms for the 0-1 knapsack problem“, [DIKU-Bericht 97-10](https://di.ku.dk/forskning/Publikationer/tekniske_rapporter/tekniske-rapporter-1997/97-10.pdf) (1997), Abschnitt 3: der Kern (core) nach E. Balas und E. Zemel (Operations Research 28(5), 1980; nicht selbst gelesen).
* B. Krishnamoorthy, G. Pataki, „Column basis reduction and decomposable knapsack problems“, [arXiv:0807.1317](https://arxiv.org/abs/0807.1317), Beispiel 2: eine Vereinfachung der Paritätsinstanz von R. G. Jeroslow (Mathematical Programming 6, 1974; nicht selbst gelesen), hier als Beispielfamilie nachgerechnet.

## Lokal ausführen

```
pip install -r requirements.txt
streamlit run app.py
```

Die Tests brauchen zusätzlich `pip install -r requirements-dev.txt`. Die Messläufe (`tools/rsk_alle_laeufe.sh`) brauchen außerdem `highspy`.

## Urheberschaft

Idee, Modell, Code und Erklärtexte sind KI-gestützt entstanden (Claude Code von Anthropic). Die Prüfung ist automatisiert (Tests, Neu-Rechnen gegen unabhängige Verfahren) und durch Stichproben des Autors ergänzt; die Texte sind nicht von einem Fachleser geprüft.

Gebaut mit Streamlit, Plotly und NumPy.

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
