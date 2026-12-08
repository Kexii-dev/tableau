# Revisionen und Mehrbenutzerbetrieb {#revisions-et-travail-a-plusieurs}

## Projektrevision {#revisions-du-projet}

Eine **Revision** ist ein datierter und benannter Stand des Projekts (1.0 «Erstausgabe», 1.1 «Kundenänderung»). Sie
eröffnen sie, arbeiten, und **schliessen** sie dann **ab**: ihr Inhalt ändert sich nicht mehr und bleibt einsehbar und
vergleichbar.

**Projekt › Revisionen…** öffnet das Fenster der Revisionen.

![Das Fenster der Revisionen](images/dialogue-revisions.jpg)

Unter «Projektrevision»:

- die Liste der Revisionen, abgeschlossen oder in Bearbeitung;
- «Neue Revision» eröffnet die nächste;
- «Revision abschliessen» schliesst die laufende ab (dafür braucht es das Recht zum Abschliessen);
- «Visum setzen…» setzt ein Visum (erstellt, geprüft, freigegeben…, je nach Profil);
- «Revision prüfen» und «Revision freigeben» halten fest, wer geprüft und freigegeben hat, und wann.

Beim Abschliessen fragt das Fenster nach dem **Änderungsgrund** der revidierten Seiten (freiwillig), wie das Fenster
«Beschreibung der Seitenänderung» von EPLAN.

Der Index folgt der Regel des Profils: 0.1, 0.2… als Entwurf, dann 1.0, 1.1… Das Profil kann auch in **Buchstaben**
zählen (A, B, C… Z, AA, wie die Spalten einer Tabellenkalkulation, oder mit eigenen Buchstaben) und auf die Zahl nach
dem Punkt verzichten: mit dem Format `{majeur}` allein erhält jede freigegebene Revision den nächsten Buchstaben, ein
Entwurf hat keinen veröffentlichten Index (siehe «Revision» im Format des Profils).

## Seitenrevision {#revision-de-chaque-page}

Jede Seite hat ihren eigenen **Index**: er steigt, wenn die Seite seit der letzten abgeschlossenen Revision geändert
wurde. Das Schriftfeld zeigt ihn an. Unter «Seitenrevision»: die Historie der Seite, «Seite prüfen»,
«Seite freigeben» und «Geprüft / freigegeben…», um diese Vermerke von Hand zu korrigieren.

«Beschreibung der Seitenänderung…» gibt der Seite in ihrer letzten abgeschlossenen Revision eine eigene
**Beschreibung** und einen **Änderungsgrund** («Klemmleiste X2 auf 2,5 mm² geändert», «Kundenwunsch»). Ohne
Beschreibung übernimmt die Seite die der Revision. Beides lässt sich später korrigieren; der Index ändert sich nicht
mehr. Das Schriftfeld zeigt sie an (`page.revision.description`, `page.revision.motif`), ebenso die Liste der
Seitenrevisionen.

## Revisionswolken {#nuages-de-revision}

«Revisionswolken anzeigen» (oder **Ansicht › Revisionswolken**) umgibt alles, was sich seit der letzten
abgeschlossenen Revision geändert hat, mit einer Wolke und dem Index der Revision. Die Wolken kommen auch ins PDF.

## Zwei Revisionen vergleichen {#comparer-deux-revisions}

Unter «Vergleichen» (oder **Extras › Revisionen vergleichen…**): wählen Sie «Von» und «Bis» (eine abgeschlossene
Revision oder den aktuellen Stand), dann «Vergleichen». Die Tabelle listet jeden Unterschied auf: Art (hinzugefügt,
gelöscht, geändert), Objekttyp, Objekt, Eigenschaft, Wert vorher und nachher.

## Mehrbenutzerbetrieb {#travailler-a-plusieurs}

Mehrere Zeichner können dasselbe Projekt gleichzeitig öffnen, jeder in seinem Webbrowser.

- **Die geöffnete Seite ist für Sie reserviert.** Ein Kollege, der sie öffnet, sieht sie nur lesend: die Statusleiste
  zeigt «Gesperrt von» und Ihren Namen. Sobald Sie die Seite wechseln oder den Tab schliessen, ist sie wieder frei.
- Die **Änderungen der anderen** kommen von selbst an: eine Meldung zeigt, was sich geändert hat, und «Aktualisieren»
  bringt den Bildschirm auf den neuesten Stand, wenn nötig.
- Wenn zwei Personen dasselbe Objekt bearbeiten, zeigt das Fenster **Mehrbenutzer-Konflikt**, wer es hält und seit
  wann. Mit dem Recht, eine Sperre zu übernehmen, setzt sich «Übernehmen und speichern» darüber hinweg; sonst
  schliessen Sie: die Seite öffnet sich nur lesend.
- Jeder **macht nur seine eigenen Vorgänge rückgängig** (siehe [Rückgängig und Wiederherstellen](16-annuler.md)).

Um ein Projekt oder eine Seite länger zu reservieren (hier 720 Minuten, eine Nacht):

```
uv run tableau --acteur paul verrou prendre demo DEMO --page =A1+S01/3 --duree 720 --note "reprise du départ"
uv run tableau verrou lister demo DEMO
uv run tableau --acteur paul verrou liberer demo DEMO --page =A1+S01/3
```

## Kommentare {#commentaires-de-relecture}

Ein **Kommentar** ist eine Bemerkung auf einer Seite: er gehört nicht zum Schaltplan (keine Wolke, kein neuer Index,
nichts in den Auswertungen und im PDF). **Einfügen › Kommentar** bietet drei Formen:

- **Kommentar**: klicken, wo er hin soll, dann den Text eingeben;
- **Kommentar als Rechteck**: zwei Ecken klicken, dann den Text eingeben (freiwillig);
- **Kommentar als Polygon**: die Eckpunkte klicken, mit Doppelklick oder Enter beenden.

Der Kommentar erscheint als orange Sprechblase; angenommen oder abgeschlossen wird er grün, abgelehnt oder abgebrochen
grau. Mit der Maus darüber lesen Sie Text und Antworten; ein Doppelklick öffnet seine **Eigenschaften**: Autor,
Erstellungs- und Änderungsdatum, Text, **Status** (kein Status, in Bearbeitung, angenommen, abgelehnt, abgebrochen,
abgeschlossen) und eine **Antwort**. Das Kontextmenü bietet auch «Antworten…», den Status und «Kommentar löschen».
Wie jede Änderung lässt sich ein Kommentar mit Ctrl+Z rückgängig machen.

**Extras › Kommentare › Kommentare…** listet alle Kommentare des Projekts, nach Status gefiltert. Ein Klick öffnet die
Seite des Kommentars, ein Doppelklick seine Eigenschaften. «Kommentare löschen…» löscht alle des gewählten Status (oder
alle) auf einmal, zum Beispiel am Ende einer Prüfung.

### Prüfung per PDF {#relecture-par-pdf}

Ein Prüfer ohne tableau kann das PDF des Projekts kommentieren:

1. das Projekt als PDF exportieren (**Datei › Exportieren › PDF des Projekts**) und verschicken;
2. der Prüfer setzt Notizen, Rechtecke, Hervorhebungen oder Polygone in seinem PDF-Leser (Acrobat Reader, Okular, den
   PDF-Leser von Firefox…) und schickt die Datei zurück;
3. **Extras › Kommentare › Kommentare aus einem geprüften PDF…** (oder **Datei › Importieren**) übernimmt seine
   Kommentare auf der richtigen Seite, mit Autor, Antworten und Status.

Jede Seite des von tableau exportierten PDF trägt den Verweis auf ihre Seite: der Import findet sie auch, wenn seither
Seiten hinzugekommen sind. Ein PDF aus einem anderen Programm wird Seite für Seite in der Reihenfolge des Projekts
gelesen. Ein zweiter Import desselben PDF überspringt bereits Importiertes; hat das Projekt schon aus einem PDF
importierte Kommentare, fragt tableau, ob sie überschrieben oder die neuen hinzugefügt werden sollen.

## In der Befehlszeile {#en-ligne-de-commande}

```
uv run tableau --acteur moi revision creer demo DEMO "Modification client" --evenement validation
uv run tableau --acteur moi revision figer demo DEMO
uv run tableau revision comparer demo DEMO --de 1.0 --a 1.1
```

Die erste freigegebene Revision trägt die Nummer 1.0, die nächste 1.1: der Vergleich verlangt also zwei
abgeschlossene Revisionen. Ohne `--evenement` ist die Revision ein Entwurf (0.1, 0.2…).

Beschreibung und Änderungsgrund einer revidierten Seite, Kommentare:

```
uv run tableau --acteur moi revision figer demo DEMO --motif "Kundenwunsch"
uv run tableau --acteur moi revision decrire demo DEMO =A1+S01/2 --description "Klemmleiste X2 in 2,5 mm²"
uv run tableau --acteur moi commentaire ajouter demo DEMO =A1+S01/2 "Querschnitt prüfen" --x 120 --y 80
uv run tableau commentaire lister demo DEMO --statut en_cours
uv run tableau --acteur moi commentaire importer demo DEMO projekt-geprueft.pdf
uv run tableau --acteur moi commentaire supprimer demo DEMO --statut termine
```
