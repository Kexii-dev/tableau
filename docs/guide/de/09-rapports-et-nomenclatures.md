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

Jede Zeile trägt eine **Positionsnummer** (wie in EPLAN, Spalte `numero_position` der Formulare): 1, 2, 3… in der
Reihenfolge der Stückliste, **dieselbe für denselben Artikel**, wie die Einstellung «gleiche Nummer für gleiche
Geräte» von EPLAN. Sie wird bei jeder Erzeugung berechnet, nicht eingegeben: kein Dialog zum Neunummerieren
(Startwert, Schrittweite, Neubeginn je Struktur). Ein Auslaufartikel ist darin gekennzeichnet (Spalte `abandonne`).

Sie lässt sich auch in der Befehlszeile berechnen (die Positionsnummer am Zeilenanfang):

```
uv run tableau nomenclature demo DEMO --regrouper
```

## Listen für die Tabellenkalkulation {#listes-pour-le-tableur}

Das Profil kann Exportlisten festlegen (Stückliste für den Einkauf, Drahtliste für den Konfektionierautomaten).
Sie stehen unter **Datei › Exportieren › Listen des Profils**, im Format der Tabellenkalkulation (XLSX oder CSV je
nach Liste). Siehe [Exportieren](13-exports.md).
