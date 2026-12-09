# Übersetzung {#traduction}

Zwei Sprachen dürfen nicht verwechselt werden:

- die **Sprache der Oberfläche** (Menüs, Meldungen): **Ansicht › Sprache**, für jeden Benutzer eigen;
- die **Projektsprache**: die der auf den Seiten gezeichneten Texte, der Auswertungen und des PDF. Sie wird beim
  Anlegen des Projekts gewählt.

Die Texte des Projekts (Seitennamen, Bezeichnungen der Betriebsmittel, freie Texte) sind **mehrsprachig**, wie in
EPLAN: Jeder kann einen Wert auf Französisch, Deutsch und Englisch tragen. Die Seite zeigt den Wert in der
Projektsprache.

## Das Projekt übersetzen {#traduire-le-projet}

**Extras › Projekt übersetzen** füllt die fehlenden Sprachen aus dem **Wörterbuch des Profils**. Das Fenster fragt
nach:

- dem **Segment**: den gesamten Eintrag, Satz für Satz oder Wort für Wort übersetzen (standardmässig: die
  Einstellung des Standards);
- der **Gross-/Kleinschreibung der Übersetzung**: gemäss Wörterbuch, in Grossbuchstaben, in Kleinbuchstaben oder
  erster Buchstabe gross;
- «Gross-/Kleinschreibung beachten» bei der Suche im Wörterbuch.

Die abschliessende Meldung nennt die Zahl der übersetzten Texte und der Segmente, die nicht im Wörterbuch stehen. Die
Schaltfläche «Übersetzen» im Block Prüfungen tut dasselbe.

## Übersetzung entfernen {#retirer-une-traduction}

**Extras › Übersetzung entfernen…** (wie in EPLAN): eine oder mehrere Sprachen ankreuzen; ihre Texte werden aus
allen Texten des Projekts entfernt (Strukturen, Betriebsmittel, Funktionen, Seitennamen, freie Texte der Zeichnung),
auch aus den nicht angezeigten. Die Projektsprache wird nicht angeboten. **Bearbeiten › Rückgängig** stellt sie wieder
her. Die Sprachen bleiben die des Profils: **Projekt übersetzen** würde sie wieder aus dem Wörterbuch füllen.
Befehlszeile: `tableau projet retirer-traduction PROFIL PROJET --langue de [--simuler]`.

## Bei Eingabe übersetzen {#traduire-a-la-saisie}

**Extras › Bei Eingabe übersetzen** (Kontrollkästchen): Jeder eingegebene Text erhält sofort seine anderen Sprachen,
wenn er im Wörterbuch steht («Bei Eingabe übersetzen» von EPLAN).

**Extras › Testeingabe…** («Testeingabe» von EPLAN): Ein eingegebener Text wird mit den Einstellungen des Projekts
(Segment, Gross-/Kleinschreibung) in jede Übersetzungssprache des Projekts übersetzt, ohne etwas zu schreiben; eine
Sprache ohne Übersetzung zeigt die im Wörterbuch fehlenden Wörter. Das Fenster bleibt offen, um einen anderen Text zu
versuchen. Befehlszeile: `tableau dictionnaire tester demo DEMO "Arrêt d'urgence" --langue de`.

## Das Wörterbuch ergänzen {#completer-le-dictionnaire}

Die im Wörterbuch fehlenden Texte werden als CSV exportiert, ergänzt (von einem Übersetzer, in einer
Tabellenkalkulation) und kommen dann ins Wörterbuch des Profils zurück:

```
uv run tableau dictionnaire exporter demo DEMO --fichier a-traduire.csv --langue de
uv run tableau dictionnaire importer exemples/profil-demo a-traduire.csv
uv run tableau --acteur moi projet traduire demo DEMO
```

Importoptionen (die des Wörterbuchs von EPLAN): `--existantes completer` (Standard: die Sprachen der Datei ersetzen
dieselben Sprachen, die anderen bleiben), `--existantes ecraser` (alle Sprachen des Stichworts werden durch die der
Datei ersetzt) oder `--existantes garder` (eine vorhandene Übersetzung wird nie geändert, nur fehlende Sprachen kommen
hinzu); `--sans-nouvelles` fügt kein neues Stichwort hinzu.

Laden Sie nach dem Import das Profil neu (`uv run tableau --acteur moi profil charger exemples/profil-demo`), damit das Wörterbuch in der Datenbank aktuell ist.
