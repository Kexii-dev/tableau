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

## Seitenrevision {#revision-de-chaque-page}

Jede Seite hat ihren eigenen **Index**: er steigt, wenn die Seite seit der letzten abgeschlossenen Revision geändert
wurde. Das Schriftfeld zeigt ihn an. Unter «Seitenrevision»: die Historie der Seite, «Seite prüfen»,
«Seite freigeben» und «Geprüft / freigegeben…», um diese Vermerke von Hand zu korrigieren.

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

## In der Befehlszeile {#en-ligne-de-commande}

```
uv run tableau --acteur moi revision creer demo DEMO "Modification client" --evenement validation
uv run tableau --acteur moi revision figer demo DEMO
uv run tableau revision comparer demo DEMO --de 1.0 --a 1.1
```

Die erste freigegebene Revision trägt die Nummer 1.0, die nächste 1.1: der Vergleich verlangt also zwei
abgeschlossene Revisionen. Ohne `--evenement` ist die Revision ein Entwurf (0.1, 0.2…).
