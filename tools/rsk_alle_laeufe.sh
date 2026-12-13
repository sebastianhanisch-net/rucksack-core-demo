#!/bin/sh
# Alle Messläufe der Demo nacheinander (ein Rechenprozess zur Zeit). Aufruf im Demo-Ordner: sh tools/rsk_alle_laeufe.sh < /dev/null
# Rohdaten nach daten/*.csv, Protokolle nach daten/lauf_*.txt (letzte Zeilen: GESAMT und Laufzeit).
export OMP_NUM_THREADS=1
PY="C:/Users/sebas/Claude Code Projects/_venvs/test/Scripts/python.exe"
m() { "$PY" -X utf8 -B tools/rsk_mess.py "$@" < /dev/null; }
rm -f daten/lauf_fertig.txt
m klassen daten/klassen_f50.csv --R 100,1000,10000 --n 20,40,60,80,100,150 --klassen alle --reps 40 --f 50 --basis 510000 > daten/lauf_klassen_f50.txt 2>&1
m klassen daten/klassen_f25_75.csv --R 1000 --n 20,40,60,80,100,150 --klassen alle --reps 40 --f 25,75 --basis 510000 > daten/lauf_klassen_f25_75.txt 2>&1
m klassen daten/klassen_replik.csv --R 1000 --n 20,40,60,80,100,150 --klassen stark,invers_stark,fast_stark --reps 40 --f 50 --basis 100000 > daten/lauf_klassen_replik.txt 2>&1
m klassen daten/kapazitaet_f.csv --R 1000 --n 60,100 --klassen stark,unkorreliert,invers_stark --reps 40 --f 10,20,30,40,50,60,70,80,90 --basis 510000 > daten/lauf_kapazitaet_f.txt 2>&1
m fest daten/kapazitaet_fest.csv > daten/lauf_kapazitaet_fest.txt 2>&1
m dichte daten/teilsumme_dichte.csv --n 20,30,40 --d 0.8,1,1.25,1.5,2,3,4 --reps 20 --basis 530000 > daten/lauf_teilsumme_dichte.txt 2>&1
m jeroslow daten/highs_jeroslow.csv > daten/lauf_highs_jeroslow.txt 2>&1
m highs daten/highs_rucksack.csv > daten/lauf_highs_rucksack.txt 2>&1
m kern daten/kern_orig.csv --R 1000,10000 --n 50,100,200,400 --klassen alle --reps 15 --f 50 --basis 520000 > daten/lauf_kern_orig.txt 2>&1
m kern daten/kern_replik.csv --R 1000,10000 --n 50,100,200,400 --klassen alle --reps 15 --f 50 --basis 100000 > daten/lauf_kern_replik.txt 2>&1
echo FERTIG > daten/lauf_fertig.txt
