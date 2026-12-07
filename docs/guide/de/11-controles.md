# Prüfungen {#controles}

tableau prüft das Projekt laufend, wie die Projektprüfung von EPLAN: doppelte Betriebsmittelkennzeichen, offene
Anschlusspunkte, Kabel ohne zugeordnete Ader, Klemmen ohne Artikel, doppelte SPS-Adressen, sich überlappende
Montageaufbau-Objekte… Die Prüfungen **warnen**; sie hindern nicht am Zeichnen (ausser bei einem Fehler der
Online-Prüfung, siehe weiter unten).

## Die Meldungen lesen {#lire-les-messages}

Der Block **Prüfungen** im rechten Bereich, standardmässig eingeklappt (klicken Sie auf seinen Titel oder auf die
Anzahl in der Statusleiste), listet die Meldungen des Projekts. Ein Fehler ist rot, eine Warnung
orange. Die Statusleiste zeigt ihre Anzahl; ein Klick darauf öffnet die Liste. **Extras › Prüfungen und
Prüfschema…** führt ebenfalls dorthin.

- Ein Klick auf eine Meldung (oder <kbd>Eingabe</kbd>) führt zum betroffenen Objekt, auf seiner Seite, ausgewählt:
  die genannte Funktion (`-B1:2`), sonst das Betriebsmittel, der Schaltplan vor der Übersicht. Ein Betriebsmittel
  ohne Darstellung (oder ein Ort, `+S01`) öffnet den Betriebsmittel-Navigator, gefiltert auf sein Kennzeichen.
- Der Tooltip einer Meldung nennt die Regel, die sie erzeugt hat, und ihre Schwere.

## Überlappende Texte {#textes-qui-se-chevauchent}

Auf jeder Schaltplanseite meldet die Regel `schema.textes` (Warnung) Eigenschaftstexte (BMK, Artikel, Querverweise,
Anschlussbezeichnungen, Texte der Kabel und Potenziale, freie Texte), die sich überlappen, und solche, die eine
Linie kreuzt: eine Verbindung, die Linie eines Symbols, eine Grafiklinie. Eine Meldung pro Paar, zum Beispiel
«überlappende Texte: "=A1+S01-X1:1" und =A1+S01-X1 ":2"» oder «der Text =A1+S01-F1 "MCB-C10-1P" berührt eine
Verbindung». Ein Klick auf die Meldung öffnet die Seite und wählt das Symbol aus, dessen Text betroffen ist.
**Bearbeiten › Texte verschieben** ordnet sie neu an (siehe
[Symbole und Betriebsmittel](04-symboles-et-appareils.md)). Die Regel wird bei der Projektprüfung geprüft, nicht online.

## Das Prüfschema wählen {#choisir-le-schema-de-verification}

Die Liste «Prüfschema» wählt das **Prüfschema** des Profils (im Demoprofil: «Alle Prüfungen»,
«In Bearbeitung», «Vor der Lieferung»): Es legt fest, welche Regeln aktiv sind und mit welcher Schwere. Ein Projekt
in Bearbeitung duldet, was eine Lieferung ablehnt.

## Eine Meldung bearbeiten {#traiter-un-message}

Eine begründete Meldung (eine frei gelassene Reserveklemme, eine gewollte Abweichung) wird als **erledigt**
markiert: Setzen Sie ihr Häkchen, fügen Sie bei Bedarf einen Kommentar hinzu und geben Sie an, ob sie für alle
Prüfschemata oder nur für dieses erledigt ist. Die Meldung bleibt in der Liste, ausgegraut, mit Name und Zeitpunkt
der Erledigung; «Erledigte ausblenden» blendet sie aus. Entfernen Sie das Häkchen, um sie wieder zu öffnen.

## Online-Prüfung {#verification-en-ligne}

Manche Regeln werden schon bei der Eingabe geprüft: Ein Banner «Online-Prüfung» erscheint auf der Seite mit den
Meldungen der letzten Änderung. Je nach Prüfschema kann ein Fehler die Eingabe ablehnen («Eingabe verhindert»):
Nichts wird geschrieben; korrigieren Sie und versuchen Sie es erneut.

## In der Befehlszeile {#en-ligne-de-commande}

```
uv run tableau projet controler demo DEMO
uv run tableau projet controler demo DEMO --masquer-traites
uv run tableau regles lister
```
