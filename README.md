# IFC Barrierefrei Checker

Automatisierte IFC-Prüfung für barrierefreies Bauen.

## 1. Projektziel

Das Programm untersucht digitale Gebäudemodelle im IFC-Format anhand vordefinierter und individuell erstellter Prüfregeln.

Die Prüfergebnisse werden in einem interaktiven Dashboard dargestellt, im 3D-Gebäudemodell visualisiert und können als Excel-Datei exportiert werden.

## 2. Programmablauf

1. IFC-Modelle importieren
2. Prüfregeln auswählen oder erstellen
3. Bauteildaten und Raumgeometrien auslesen
4. Ausgewählte Prüfmethoden ausführen
5. IST-Werte mit SOLL-Werten vergleichen
6. Prüfergebnisse darstellen
7. Ergebnisse exportieren

## 3. Ordnerstruktur

| Ordner | Inhalt |
|---|---|
| 01_ifc_modelle | IFC-Gebäudemodelle |
| 02_pruefregeln | Excel-Regeldatenbank |
| 03_ergebnisse | Lokale Prüfergebnisse |
| ifc_daten | IFC-Datenauslesung und Raumgeometrie |
| pruefmethoden | Einzelne Prüfmethoden |
| regeldatenbank | Verwaltung und Erstellung von Prüfregeln |
| darstellung | 3D-Visualisierung und Excel-Export |
| tests | Testprogramme und IFC-Analysen |

## 4. Zentrale Python-Skripte

| Skript | Funktion |
|---|---|
| dashboard.py | Benutzeroberfläche |
| pruefsteuerung.py | Koordination der Prüfmethoden |
| konfiguration.py | Einlesen der Projekteinstellungen |
| bauteildaten.py | IFC-Datenauslesung und Geschosszuordnung |
| raumgeometrie.py | Geometrische Raumberechnungen |
| grundlagen.py | Gemeinsame Vergleichsfunktionen |
| tueren.py | Türprüfung |
| korridore.py | Korridorprüfung |
| sanitaerraeume.py | Sanitärraumprüfung |
| eigene_regeln.py | Ausführung persönlicher Prüfregeln |
| standardregeln.py | Einlesen der Excel-Prüfregeln |
| pruefkatalog.py | Definition verfügbarer Prüfbereiche |
| regeleditor.py | Erstellen persönlicher Prüfregeln |
| speicher.py | Speicherung persönlicher Prüfregeln |
| gebaeudemodell.py | Interaktive 3D-Darstellung |
| excel_export.py | Export von Prüfergebnissen |

## 5. Verfügbare Prüfmethoden

- R001 – Türgesamtbreite
- R002 – Korridorbreite
- R003 – Raumhöhe von Korridoren
- Persönliche IFC-Attributprüfungen
- Persönliche Prüfung der Netto-Bodenfläche von Sanitärräumen

Weitere Prüfmethoden befinden sich in Entwicklung.

## 6. Prüfstatus

- Vorprüfung bestanden
- Vorprüfung nicht bestanden
- Nicht prüfbar

Die automatisierten Prüfungen stellen Vorprüfungen dar. Eine vollständige Normkonformität nach SIA 500 kann daraus nicht automatisch abgeleitet werden.

## 7. Programm starten

Python-Umgebung unter Windows aktivieren:

`.\hsluenv\Scripts\Activate.ps1`

Benötigte Bibliotheken installieren:

`python -m pip install -r requirements.txt`

Dashboard starten:

`python -m streamlit run dashboard.py`

## 8. Weiterentwicklung

Jede Prüfart besitzt ein eigenes Python-Skript. Allgemeine Funktionen zur IFC-Datenauslesung, Raumgeometrie und zum numerischen Vergleich können gemeinsam verwendet werden.

Dadurch lassen sich weitere Prüfmethoden unabhängig entwickeln und über die zentrale Prüfsteuerung in das Dashboard integrieren.