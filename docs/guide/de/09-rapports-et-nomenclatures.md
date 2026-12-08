# Auswertungen und Stücklisten {#rapports-et-nomenclatures}

Wie in EPLAN sind die Listen des Projekts **Auswertungen**: Seiten, die nach einem **Formular** des Profils erzeugt
werden. Sie werden nicht von Hand gezeichnet; man aktualisiert sie, wenn sich der Schaltplan ändert.

Übliche Formulare des Profils: Inhaltsverzeichnis, Stückliste, Verbindungsliste, Klemmenplan, Kabelplan,
Steckerplan, SPS-Ein-/Ausgangsliste, Aufbauliste, Tragschienen und Kabelkanäle, Liste der gerouteten Drähte,
Bohrpläne.

![Die Stückliste, eine Auswertungsseite](images/nomenclature.jpg)

## Eine Auswertung hinzufügen {#ajouter-un-rapport}

**Projekt › Auswertungen…** öffnet das Fenster der Auswertungen. Unter «Neue Auswertung»:

- **Formular**: die zu erzeugende Liste;
- **Erste Seite**: die Nummer ihrer ersten Seite (die folgenden werden fortlaufend nummeriert);
- **Struktur der Seiten**: wo die Seiten abgelegt werden, zum Beispiel `=A1&RAP`;
- **Filter der Daten**: nur ein Teil des Projekts, zum Beispiel `+S01` für einen Schaltschrank.

«Auswertung hinzufügen» erzeugt die Seiten sofort.

## Aktualisieren {#actualiser}

Auswertungen aktualisieren sich nicht von selbst: Wie in EPLAN aktualisiert man sie vor dem Drucken.

- im Fenster der Auswertungen erzeugt ↻ eine Auswertung neu, × löscht sie mit ihren Seiten;
- «Alle aktualisieren» (unten im Fenster und in der Symbolleiste auf einer Auswertungsseite) erzeugt alle neu.

Ein Klick auf eine Auswertung der Liste öffnet ihre erste Seite. Die Auswertungsseite selbst lässt sich nicht
ändern: Man korrigiert den Schaltplan und aktualisiert dann.

## Eine Auswertung einfrieren {#figer-un-rapport}

Wie «Auswertung einfrieren» von EPLAN **friert** ❄ im Auswertungsfenster eine Auswertung **ein**: Ihre Seiten behalten
ihren Inhalt (zum Beispiel die dem Kunden übergebene Stückliste) und folgen dem Projekt nicht mehr. «Alle
aktualisieren» überspringt sie, ↻ ist ausgegraut; die Liste kennzeichnet sie als «eingefroren». Ein erneuter Klick
auf ❄ **taut** sie **auf**: Sie wird wieder neu erzeugt. EPLAN löscht die Auswertung und behält ihre Seiten; tableau
behält die Auswertung als eingefroren markiert, damit man sie auftauen kann, ohne Seiten von Hand zu löschen.

```
tableau --acteur DR rapport figer demo DEMO 2            # 2: Rang der Auswertung (rapport lister)
tableau --acteur DR rapport figer demo DEMO 2 --degeler
```

## Stückliste {#nomenclature}

Die Stückliste fasst die Artikel der Betriebsmittel des Projekts zusammen (BMK, Menge, Bezeichnung, Hersteller,
Artikelnummer, Lieferant), Zubehör inbegriffen. Eine Funktion in **Darstellungsart extern** erscheint darin nicht.

Jede Zeile trägt eine **Positionsnummer** (wie in EPLAN, Spalte `numero_position` der Formulare). Solange nicht
nummeriert wurde, wird sie berechnet: 1, 2, 3… in der Reihenfolge der Stückliste, **dieselbe für denselben Artikel**,
wie die Einstellung «gleiche Nummer für gleiche Geräte» von EPLAN. Ein Auslaufartikel ist darin gekennzeichnet
(Spalte `abandonne`).

Sie lässt sich auch in der Befehlszeile berechnen (die Positionsnummer am Zeilenanfang):

```
uv run tableau nomenclature demo DEMO --regrouper
```

### Positionen nummerieren {#numeroter-les-positions}

**Projekt › Positionen nummerieren…** (Positionsnummerierung von EPLAN) legt die Nummern fest:

- **Startwert** und **Schrittweite** (`10, 20, 30…` mit Startwert 10 und Schrittweite 10);
- **Gleiche Nummer für gleiche Artikel** (standardmässig aktiviert); deaktiviert erhält jede Position (BMK und
  Artikel) ihre eigene Nummer;
- **Neubeginn der Nummerierung**: nicht aktiviert, bei jeder Struktur (`=A1+S01`), bei jeder Anlage (`=`) oder bei
  jedem Einbauort (`+`): die Nummerierung beginnt in jeder Gruppe wieder beim Startwert;
- **Nummerieren**: alle Positionen oder nur jene ohne gespeicherte Nummer (die anderen behalten ihre).

**Vorschau…** öffnet einen zweiten Dialog, eine Zeile je Position (aktuelle Nummer, Artikel, BMK): die vorgeschlagene
Nummer bleibt änderbar, wie die Zielspalte der Vorschau von EPLAN. **Anwenden** speichert die Nummern mit dem Projekt
(**Rückgängig** entfernt sie). Die Stücklisten-Auswertungen übernehmen sie beim nächsten Aktualisieren. Eine später
hinzugefügte Position erhält bei der Berechnung die erste freie Nummer ihrer Gruppe; neu nummerieren (nur Positionen
ohne Nummer) legt sie fest. Das Kästchen **Gespeicherte Nummern löschen** (angeboten, wenn Nummern gespeichert sind)
kehrt zu den berechneten Nummern zurück.

In der Befehlszeile zeigt die Vorschau den Schlüssel jeder Position, mit dem man eine Nummer eingibt:

```
uv run tableau positions demo DEMO --depart 10 --pas 10 --simuler
uv run tableau --acteur DR positions demo DEMO --depart 10 --pas 10 --numero "|volta:RL-24-1W=5"
uv run tableau --acteur DR positions demo DEMO --reglage      # Einstellungen der letzten Nummerierung
uv run tableau --acteur DR positions demo DEMO --effacer      # zurück zu den berechneten Nummern
```

## Listen für die Tabellenkalkulation {#listes-pour-le-tableur}

Das Profil kann Exportlisten festlegen (Stückliste für den Einkauf, Drahtliste für den Konfektionierautomaten).
Sie stehen unter **Datei › Exportieren › Listen des Profils**, im Format der Tabellenkalkulation (XLSX oder CSV je
nach Liste). Siehe [Exportieren](13-exports.md).
