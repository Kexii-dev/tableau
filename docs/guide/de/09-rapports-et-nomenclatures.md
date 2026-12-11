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
- **Filter der Daten**: nur ein Teil des Projekts, zum Beispiel `+S01` für einen Schaltschrank;
- **Ein Seitenblock je**: keine Aufteilung, Anlage, Ort oder beides (siehe [weiter unten](#un-bloc-de-pages-par-repere-de-structure)).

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

## Ein Seitenblock je Strukturkennzeichen {#un-bloc-de-pages-par-repere-de-structure}

Wie die Sortierung der Auswertungsseiten nach Kennzeichen in EPLAN lässt sich eine Auswertung **aufteilen**: Statt
eines einzigen Seitenpakets erzeugt sie eines je Anlage (`=`), je Ort (`+`) oder je Paar aus Anlage und Ort. Ein nach
Ort aufgeteilter Klemmenplan legt die Klemmenleisten des Schranks `+S01` unter `+S01` ab, jene von `+S02` unter `+S02`:
Jeder Schrank hat seine Listen bei seinen Schaltplänen, ohne eine Auswertung je Schrank anzulegen.

- beim Hinzufügen: **Ein Seitenblock je**; bei einer bestehenden Auswertung: die Schaltfläche ▤ ihrer Zeile;
- jeder Block behält nur die Daten seines Kennzeichens, und seine Seiten kommen unter die **Struktur der Seiten** der
  Auswertung, ergänzt um dieses Kennzeichen (`=A1&RAP` und der Ort `+S01`: `=A1+S01&RAP`);
- jeder Block nummeriert seine Seiten ab der **ersten Seite** der Auswertung (300, 301… in jedem Schrank);
- die Aufteilung folgt dem **Hauptkennzeichen**: `+S01.R1` gehört zum Block von `+S01`;
- ein Kennzeichen ohne Daten erzeugt keine Seite; der **Filter der Daten** begrenzt die Blöcke (`=A1`: die Orte von `=A1`).

Was für den aufgeteilten Aspekt kein Kennzeichen hat (zum Beispiel ein Betriebsmittel ohne Ort), steht in keinem
Block: Die Prüfung `rapport.decoupage_sans_repere` (Warnung) meldet es. Ohne Aufteilung ändert sich nichts: Bestehende
Auswertungen bleiben, wie sie sind.

```
tableau --acteur DR rapport ajouter demo DEMO plan-bornier 300 --structure "=A1&RAP" --decoupage lieu
tableau --acteur DR rapport decouper demo DEMO 4 installation_lieu     # 4: Rang der Auswertung; «aucun» hebt es auf
```

## Auswertungsvorlagen {#modeles-de-rapports}

Wie die Auswertungsvorlagen von EPLAN hält eine **Vorlage** unter einem Namen die Einstellungen einer Auswertung fest:
Formular, Filter der Daten, Struktur und erste Seite, Aufteilung. Die Vorlagen liegen **im Projekt** (Abschnitt
«Auswertungsvorlagen» des Auswertungsfensters):

- **Neue Vorlage…** legt sie neu an; ☆ in der Zeile einer Auswertung macht aus dieser Auswertung eine Vorlage; ohne
  Namen wird die Vorlage `0001`, `0002`… nummeriert;
- **Aus Vorlagen generieren** erstellt in einem Zug die Auswertung jeder Vorlage, die noch keine hat, setzt die
  anderen auf die Einstellungen ihrer Vorlage und erzeugt alle ihre Seiten (Inhaltsverzeichnisse zuletzt). Eine
  eingefrorene Auswertung bleibt unverändert; eine von Hand angelegte Auswertung ohne Vorlage wird nicht angerührt;
- ✎ ändert eine Vorlage, × löscht sie: Ihre Auswertung und deren Seiten bleiben;
- **Exportieren…** schreibt die Vorlagen in eine XML-Datei, **Importieren…** übernimmt sie in ein anderes Projekt.
  Eine Vorlage, deren Name schon vergeben ist, bleibt unverändert (die Befehlszeile kann sie ersetzen); eine Vorlage,
  deren Formular im Standard des Projekts fehlt, wird nicht übernommen.

Die Vorlagen folgen dem Projekt in seiner Austauschdatei: Jene eines **Basisprojekts** übernimmt also jedes daraus
erstellte Projekt. Man bereitet die Auswertungen des Hauses einmal im Basisprojekt vor, und in jedem neuen Projekt
erzeugt ein Klick auf «Aus Vorlagen generieren» alle. Die Sortierung der Zeilen bleibt jene des Formulars.

```
tableau --acteur DR rapport modele ajouter demo DEMO plan-bornier 300 --nom Borniers --structure "=A1&RAP" --decoupage lieu
tableau --acteur DR rapport modele depuis demo DEMO 2 --nom Nomenclature     # 2: Rang der Auswertung (rapport lister)
tableau rapport modele lister demo DEMO
tableau --acteur DR rapport modele generer demo DEMO                       # alle; oder die gewünschten Namen dahinter
tableau rapport modele exporter demo DEMO modeles.xml
tableau --acteur DR rapport modele importer demo AUTRE modeles.xml --remplacer
tableau --acteur DR rapport modele supprimer demo DEMO Borniers
```

## In eine Seite eingebettete Auswertung {#rapport-integre-dans-une-page}

Wie die «eingebettete Auswertung» von EPLAN (manuelle Platzierung) lässt sich eine Auswertung **in eine Schaltplanseite**
setzen, ohne Seiten zu erzeugen: die Klemmenliste einer Klemmenleiste neben ihrem Schaltplan, die Stückliste eines
Schranks auf seiner Aufbauseite.

- **Einfügen › Eingebettete Auswertung**: die linke obere Ecke des Rahmens anklicken, dann die gegenüberliegende Ecke;
  das Formular und bei Bedarf einen **Filter** (`+S01`, `=A1+S01`) wählen, der nur die Daten dieser Struktur behält;
- die Tabelle wird im Rahmen über seine ganze Breite gezeichnet. Sie lässt sich wie ein Zeichenobjekt auswählen,
  verschieben, kopieren, einfügen und löschen; Rückgängig und Wiederherstellen folgen ihr;
- **E** (oder Rechtsklick › Eingebettete Auswertung…) ändert Formular, Filter und Rahmengrösse;
- sie wird mit «Alle aktualisieren» aktualisiert, oder einzeln per Rechtsklick › Diese Auswertung aktualisieren. Das
  Auswertungsfenster listet die eingebetteten Auswertungen des Projekts mit ihrer Seite.

Es ist immer eine Gesamtauswertung in einem Stück: Erzeugt das Formular sonst eine Seite je Klemmenleiste oder je Kabel,
kündigt eine Titelzeile in der Tabelle jede Gruppe an.

**Passt die Tabelle nicht in den Rahmen**, schreibt tableau nur die Zeilen, die Platz haben, und endet mit
«… n Zeile(n) nicht angezeigt»; die Prüfung `rapport.integre_tronque` (Warnung) meldet es, und der Rahmen wird im
Editor orange. Nichts läuft über den Schaltplan: Rahmen vergrössern, Filter enger fassen oder eine Auswertung als
Seiten anlegen. Die EPLAN-Hilfe sagt nicht, was in diesem Fall geschieht; tableau überdeckt die Zeichnung nie und
verliert keine Zeile, ohne es zu sagen.

Eine eingebettete Auswertung wird nicht eingefroren (wie in EPLAN): Die Seite einer abgeschlossenen Revision behält
ihren damaligen Stand.

```
tableau --acteur DR rapport integrer demo DEMO "=A1+S01/1" plan-bornier 220 170 --largeur 190 --hauteur 70 --filtre +S01
tableau rapport integres demo DEMO                         # Rang, Seite, Formular, Zeilen, Zeilen ausserhalb des Rahmens
tableau --acteur DR rapport retirer-integre demo DEMO 1    # 1: Rang aus «rapport integres»
```

## Stückliste {#nomenclature}

Die Stückliste fasst die Artikel der Betriebsmittel des Projekts zusammen (BMK, Menge, Bezeichnung, Hersteller,
Artikelnummer, Lieferant), Zubehör inbegriffen, danach die [Projektartikel](#fournitures) (Artikel des Projekts ohne
Betriebsmittel). Eine Funktion in **Darstellungsart extern** erscheint darin nicht.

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

## Projektartikel {#fournitures}

Wie in EPLAN ist ein **Projektartikel** ein Artikel des Profils, der dem Projekt hinzugefügt wird, ohne zu einem
Betriebsmittel zu gehören: Beistellteile, allgemeines Installationsmaterial (Schrauben, Etiketten,
Kabelverschraubungen, Kabel, Tragschiene oder Verdrahtungskanal als Meterware). Er trägt einen Artikel und eine
Stückzahl, kein BMK, und bei Bedarf:

- eine **Struktur**, der er zugeordnet ist, in der Regel ein Einbauort (`+S01` oder `=A1+S01`): der Projektartikel
  wird dann auch in der Stückliste dieses Schranks gezählt. Ohne Struktur gehört er zum gesamten Projekt. Die Struktur
  muss im Projekt vorhanden sein (**Projekt › Strukturkennzeichen…**); wird sie umbenannt, folgt der Projektartikel,
  und ein Kennzeichen, das ein Projektartikel nennt, lässt sich nicht löschen;
- eine freie **Bemerkung** («lose liefern»), die in die Stückliste übernommen wird.

Derselbe Artikel ist nur **einmal pro Struktur** Projektartikel (einmal für das gesamte Projekt, einmal für `+S01`,
einmal für `+S02`…): für mehr am selben Ort ändert man die Stückzahl.

Gezählt wird **in Stück** oder **in Metern** (Einheit `m`, Dezimalmenge: `2,5`), wenn der Artikel ein nicht
konfektioniertes Kabel, eine Tragschiene, ein Verdrahtungskanal oder eine Kupferschiene ist (Kategorien
`mecanique/rail`, `mecanique/goulotte`, `mecanique/barre` der Bibliothek) — dieselben Profile, die die Stückliste im
Montageaufbau bereits nach verlegter Länge zählt. Der Preis eines solchen Artikels ist ein **Meterpreis**: Betrag =
Preis × Meter. Sein Zubehör (die Endhalter einer mitgelieferten Tragschiene) zählt **einmal**, unabhängig von der
Länge, wie bei einer verlegten Tragschiene.

- **Hinzufügen**: im Stücklisten-Navigator «Projektartikel hinzufügen» (oder Rechtsklick ›
  **Projektartikel hinzufügen…**): ein Artikel pro Zeile, aus der Bibliothek des Profils gewählt (die Liste füllt sich
  beim Tippen), mit Stückzahl und Bemerkung; nach der letzten ausgefüllten Zeile folgt immer eine leere, für beliebig
  viele Artikel. Die Struktur ist optional und gilt für alle Zeilen. Alles wird auf einmal hinzugefügt, oder nichts,
  wenn eine Zeile abgelehnt wird (das Fenster bleibt mit der Eingabe offen); ein einziges Rückgängig entfernt alles;
- **Ändern**: Rechtsklick auf den Projektartikel › **Stückzahl…** (oder Doppelklick); **Artikel austauschen…**
  behält die Stückzahl; **Struktur und Bemerkung…** ändert die Zuordnung (leer: gesamtes Projekt) und die Bemerkung;
- **Löschen**: Rechtsklick › **Projektartikel löschen…** (mit Rückfrage).

Die Projektartikel stehen am Ende der Stückliste (BMK leer, Spalten `fourniture`, `structure` und `remarque` der
Formulare); in der zusammengefassten Stückliste werden sie zu denselben Artikeln der Betriebsmittel addiert. Die
Stückliste des gesamten Projekts zählt alle. Eine auf eine Struktur (`+S01`) gefilterte Stückliste zählt die ihr
zugeordneten, untergeordnete Ebenen eingeschlossen (`+S01.R1`), wie bei den Betriebsmitteln; nicht die des gesamten
Projekts. Ein nur dem Einbauort (`+S01`) zugeordneter Projektartikel erscheint auch im Filter `=A1+S01` oder `=A1`,
wenn dieser Einbauort nur unter der Anlage A1 vorkommt; kommt er unter mehreren Anlagen vor, erscheint er dort nicht. Der Prüflauf meldet einen Projektartikel, dessen Artikel ausgelaufen ist. Sie folgen dem Projekt im
XML-Austausch und in den Revisionen (der Vergleich zeigt, was hinzukommt, sich ändert und wegfällt) und lassen sich
wie jede Eingabe rückgängig machen.

```
tableau --acteur DR fourniture ajouter demo DEMO acme:PG-M20 --quantite 12
tableau --acteur DR fourniture ajouter demo DEMO acme:TS35-7.5 acme:GT-40x60 --quantite 2,5 --structure +S01 --remarque "lose liefern"
tableau --acteur DR fourniture modifier demo DEMO acme:PG-M20 --quantite 20 --structure +S01
tableau --acteur DR fourniture modifier demo DEMO acme:TS35-7.5 --remarque ""
tableau fourniture lister demo DEMO
tableau nomenclature demo DEMO --structure +S01
tableau --acteur DR fourniture supprimer demo DEMO acme:PG-M20
```

Ist ein Artikel Projektartikel mehrerer Strukturen, bezeichnen `modifier` und `supprimer` ihn mit `--dans`
(`--dans +S01`; `--dans ""`: der des gesamten Projekts).

## Stücklisten-Navigator {#navigateur-de-nomenclature}

**Fenster › Navigatoren › Stücklisten-Navigator** (der «Stückliste-Navigator» von EPLAN) zeigt die Artikel des
Projekts so, wie die Stückliste sie zählt, in zwei Ansichten:

- **Baum**, artikelorientiert: jeder Artikel mit seiner Gesamtmenge; aufgeklappt seine Verwendungen — die
  Betriebsmittel, die ihn tragen, die Objekte des Montageaufbaus (Schienen, Kanäle, Schrank), die Brücken, die
  Phasenschienen und der Projektartikel. Zuletzt die **Betriebsmittel ohne Artikel**;
- **Liste**, betriebsmittelorientiert: eine Zeile pro Verwendung (BMK, Artikel, Bezeichnung, Stückzahl; Struktur,
  Position, Hersteller, Lieferant, Preis, Bemerkung nach Wahl unter «Spalten»), per Klick auf eine Spaltenüberschrift
  sortiert und gefiltert. Ein Projektartikel hat ein leeres BMK: die Zeile zeigt «Projektartikel», davor seine
  Struktur, wenn er eine hat («+S01 Projektartikel»).

In beiden Ansichten zeigt ein Projektartikel seine Struktur und seine Bemerkung (im Baum hinter der Zeile, als
Tooltip und in der Spalte «Bemerkung» der Liste). Ein Klick auf ein Betriebsmittel geht zu seinem Symbol (nicht
platziert: zum Betriebsmittel-Navigator). Der Rechtsklick bietet **Stückzahl…** (auch per Doppelklick),
**Artikel austauschen…**, **Gehe zu Betriebsmittel**, **Projektartikel hinzufügen…** und, auf einem Projektartikel,
**Struktur und Bemerkung…** und **Projektartikel löschen…**. Eine berechnete Zeile
(Brücke, Schiene, Kanal, in Metern gezähltes Kabel, Bestandteil einer Baugruppe, Zubehör) wird dort geändert, wo sie
entsteht (Klemmenleiste, Montageaufbau, Kabellänge, Artikel): ihre Einträge sind ausgegraut.

## Listen für die Tabellenkalkulation {#listes-pour-le-tableur}

Das Profil kann Exportlisten festlegen (Stückliste für den Einkauf, Drahtliste für den Konfektionierautomaten).
Sie stehen unter **Datei › Exportieren › Listen des Profils**, im Format der Tabellenkalkulation (XLSX oder CSV je
nach Liste). Siehe [Exportieren](13-exports.md).
