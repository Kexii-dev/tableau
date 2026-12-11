# Der Bildschirm {#l-ecran}

Der Editor ist wie ein Desktop-Programm aufgebaut: eine Menüleiste, eine Symbolleiste, ein Bereich links, die Seite in
der Mitte, ein Bereich rechts und unten eine Statusleiste.

![Der Editor auf einer Schaltplanseite](images/schema.jpg)

## Titelleiste und Menüs {#la-barre-de-titre-et-les-menus}

Oben links: Kürzel und Titel des Projekts, dann die geöffnete Seite. Ein Klick auf den Projektnamen öffnet sein Menü
(Startseite, öffnen, neues Projekt aus Vorlage, zuletzt geöffnete
Projekte, Eigenschaften). Die Pfeile ◀ ▶ wechseln zur vorherigen oder nächsten Seite.

Die Menüs folgen der gewohnten Reihenfolge:

| Menü | Was Sie dort finden |
|---|---|
| Datei | Projekte, Seiten, importieren, exportieren |
| Bearbeiten | rückgängig, Zwischenablage, Auswahl, Löschen per Klick, Massenbearbeitung, Suche |
| Ansicht | Zoom, Raster und Rasterabstand, Revisionswolken, 3D-Ansicht, Sprache, Farbschema |
| Einfügen | die Zeichenwerkzeuge, der Aufbau, ein neues Betriebsmittel, ein Makro |
| Projekt | Strukturkennzeichen, Revisionen, Auswertungen, Nummerierung, Eigenschaften |
| Extras | Prüfungen, Übersetzung, Revisionsvergleich, Benutzer |
| Fenster | Bereiche, Navigatoren, Seitentabs |
| Hilfe | Tastenkürzel, dieses Handbuch, Version |

Ein ausgegrauter Eintrag existiert, ist aber im Moment nicht verwendbar: Fahren Sie mit der Maus darüber, der Tooltip
sagt warum (nur lesen, Seite gesperrt, nichts ausgewählt…).

Mit der Tastatur: <kbd>Alt</kbd> oder <kbd>F10</kbd> gibt die Steuerung an die Menüleiste, die Pfeiltasten bewegen
sich darin, <kbd>Eingabe</kbd> wählt, <kbd>Esc</kbd> schliesst.

## Die Suche {#la-recherche}

Das Feld oben rechts (<kbd>Strg+K</kbd>) findet einen Befehl, eine Seite, ein Betriebsmittelkennzeichen oder ein
Projekt. Tippen Sie ein paar Buchstaben («Stückl», «-K1», «Revis») und <kbd>Eingabe</kbd>. Das ist oft der schnellste
Weg, wenn man nicht mehr weiss, in welchem Menü ein Befehl steht.

Ein gefundenes Betriebsmittel führt zu seiner Hauptfunktion (zum Beispiel der Spule eines Relais): Die Seite öffnet
sich und das Betriebsmittel ist ausgewählt. Die letzte Zeile, «Betriebsmittel filtern», filtert stattdessen den
Betriebsmittelnavigator.

## Im Projekt suchen und ersetzen {#rechercher-et-remplacer-dans-le-projet}

**Bearbeiten › Im Projekt suchen…** (<kbd>Strg+F</kbd>) öffnet die Registerkarte **Suchergebnisse** im linken Bereich,
wie die Suche in EPLAN. Geben Sie den Begriff ein und klicken Sie auf **Suchen**: tableau durchsucht die
Betriebsmittelkennzeichen (und die Schlüssel der Unterbrechungspunkte), die Funktions- und Betriebsmitteltexte in jeder
Sprache, die freien Eigenschaften (Betriebsmittel, Funktionen, Seiten, Projekt), die SPS-Adressen und symbolischen
Adressen, die freien Texte, die Verbindungsnummern, die Potenzialnamen sowie die Beschreibungen der Seiten und
Revisionen. «Suchen in» beschränkt die Suche auf einige dieser Kategorien, «Nur geöffnete Seite» auf die angezeigte
Seite.

Der Begriff wird an beliebiger Stelle im Text gefunden, ohne Gross-/Kleinschreibung zu beachten; kreuzen Sie bei Bedarf
«Gross-/Kleinschreibung beachten» oder «Nur ganze Wörter» an. Die Platzhalter von EPLAN funktionieren: `*` für mehrere
Zeichen (`pomp*`), `?` für ein Zeichen (`-K?`); ein `*` oder `?`, das als solches gesucht wird, steht in eckigen
Klammern (`[*]`).

Jede Zeile der Liste nennt das Objekt (BMK oder Seite), die Eigenschaft, den gefundenen Wert und die Seite. Ein Klick
öffnet die Seite und wählt das Objekt aus. Ein grau dargestellter Wert lässt sich nicht ersetzen: eine abgeschlossene
Revision oder die Beschreibung einer Auswertungsseite.

„Sortieren nach“ ordnet die Liste nach Projektreihenfolge (Seiten der Reihe nach, Objekte von oben nach unten), nach
Objekt, Eigenschaft, Wert oder Seite; „Umgekehrte Reihenfolge“ dreht sie um. Nummern folgen ihrem Wert (`-K2` vor
`-K10`). **Bearbeiten › Suchergebnisse exportieren (CSV)** (oder die Schaltfläche der Registerkarte) lädt die Liste in
dieser Reihenfolge herunter: Objekt, Eigenschaft, Wert, Seite und bei einem grauen Wert der Grund; die Datei öffnet
sich in Excel. In der Befehlszeile: `tableau rechercher demo P1 pompe --tri valeur --csv > resultats.csv`.

**Bearbeiten › Ersetzen…** (<kbd>Strg+H</kbd>, oder die Schaltfläche der Registerkarte) fragt nach dem Begriff und dem
Ersatztext und ersetzt dann in den angekreuzten Ergebnissen oder in allen. Nur der gefundene Begriff ändert sich, in
der Sprache, in der er gefunden wurde: Übersetzungen bleiben unverändert. Das ist ein einziger Vorgang:
<kbd>Strg+Z</kbd> macht das ganze Ersetzen rückgängig. Ein Objekt, das Sie nicht ändern dürfen (Seite oder
Betriebsmittel von einer Kollegin gesperrt, fehlendes Recht, BMK vom Standard abgelehnt oder bereits vergeben), bleibt
unverändert und erscheint mit dem Grund oben in der Liste.

Die Liste folgt dem Projekt: nach <kbd>Strg+Z</kbd> oder <kbd>Strg+Y</kbd> oder einer Änderung durch eine Kollegin wird
die Suche von selbst neu ausgeführt (angekreuzte Ergebnisse, die bleiben, bleiben angekreuzt), ohne den Fokus zu
verschieben.

## Die Symbolleiste {#la-barre-d-outils}

Von links nach rechts: neue Seite und Projekt öffnen, rückgängig und wiederherstellen, die Auswahl, die Werkzeuge der
Seite, der Zoom, dann rechts die Hauptaktion (auf einem Schaltplan: **PDF exportieren**). Die Werkzeuge ändern sich mit
dem Seitentyp: Auf einer Aufbauseite haben Sie Gehäuse, Montageplatte, Tragschienen, Kabelkanäle. Fahren Sie mit der
Maus über eine Schaltfläche: Der Tooltip nennt ihren Namen und ihre Taste.

## Der linke Bereich {#le-panneau-gauche}

Fünf Registerkarten:

- **Projekt**: der Seitenbaum, gegliedert nach Strukturkennzeichen, die Schaltfläche «+ Neue Seite» und die Ansichten
  des Projekts (Schaltschrankaufbau, Auswertungen). «Liste» zeigt die Seiten als Tabelle, wie die Listenansicht des
  Seitennavigators von EPLAN: eine Zeile pro Seite (Seite, Beschreibung, Typ; Struktur, Nummer, Formular, Massstab
  wählbar unter «Spalten»), mit Klick auf eine Spaltenüberschrift sortiert und filterbar; ein Klick öffnet die Seite,
  der Rechtsklick ihr Menü. «Baum» kehrt zum Seitenbaum zurück; die Wahl bleibt gespeichert.
- **Navigatoren**: die Betriebsmittel (als Baum oder als Liste), je nach Seite der Aufbaunavigator, dann die
  Navigatoren für die Stückliste (Artikel des Projekts und Projektartikel), Kabel, Stecker, Busse und Potenziale.
- **Makros**: ein Makro aus dem Profil einfügen und die bereits eingefügten Makros verfolgen.
- **Einfügen**: das Einfügezentrum (Symbole, Artikel, Makros, Favoriten); siehe [Zuerst das Symbol platzieren](04-symboles-et-appareils.md#poser-un-symbole-d-abord).
- **Suchergebnisse**: im Projekt suchen und ersetzen (siehe oben).

**Fenster › Navigatoren** öffnet direkt einen Navigator. **Fenster › Linker Bereich** und
**Fenster › Rechter Bereich** blenden sie aus oder wieder ein; ihre Breite stellen Sie durch Ziehen am Rand ein.
**Fenster › Anordnung zurücksetzen** stellt alles wieder her.

## Die Seite und ihre Tabs {#la-page-et-ses-onglets}

Jede geöffnete Seite hat ihren Tab über der Seite. Ein Klick im Seitenbaum ersetzt die Seite des aktiven Tabs;
<kbd>Strg</kbd> + Klick oder die mittlere Maustaste öffnet sie in einem neuen Tab. Wechseln Sie mit
<kbd>Strg+Tab</kbd> zwischen den Tabs und schliessen Sie mit <kbd>Strg+W</kbd>. In einem Webbrowser, der diese Tasten
für sich behält, nehmen Sie <kbd>Alt+Bild↓</kbd>, <kbd>Alt+Bild↑</kbd> und <kbd>Alt+W</kbd>. Der Rechtsklick auf einen
Tab bietet auch «Andere Tabs schliessen» und «Nach links / Nach rechts verschieben» (<kbd>Strg+Umschalt+←</kbd> /
<kbd>Strg+Umschalt+→</kbd>).

Bewegen auf der Seite: Das Mausrad zoomt um den Mauszeiger, die mittlere Maustaste oder <kbd>Alt</kbd> + Ziehen verschiebt
die Ansicht, <kbd>Bild↑</kbd> und
<kbd>Bild↓</kbd> wechseln die Seite. **Ansicht › Ins Fenster einpassen** zeigt die ganze Seite.

## Der rechte Bereich {#le-panneau-droit}

- **Eigenschaften**: das Ausgewählte (Betriebsmittelkennzeichen, Typ, Artikel, Querverweise), oder die Seite, wenn
  nichts ausgewählt ist.
- **Prüfungen**: die Meldungen der Projektprüfung. Siehe [Prüfungen](11-controles.md).

## Die Statusleiste {#la-barre-d-etat}

Von links nach rechts:

- der Modus: «Schreiben» und Ihr Name, «Nur lesen», oder die von einem Kollegen gesperrte Seite;
- die Seite und ihre Position im Projekt (ein Klick zeigt die Seiten);
- die Position des Mauszeigers in mm (auf einem Aufbau in realen mm);
- der Fang am Raster (ein Klick stellt Raster und Rasterabstand ein) und der Zoom;
- das aktive Werkzeug und was es von Ihnen erwartet («Auf die Seite klicken, um … zu platzieren»);
- die Auswahl, die Anzahl Fehler und Warnungen der Prüfung;
- «Gespeichert»: Jede Änderung geht sofort an den Server, es gibt keine Schaltfläche Speichern;
- die Sprache der Oberfläche.

## Kontextmenüs {#menus-contextuels}

Der Rechtsklick auf ein Objekt öffnet sein Menü: das betroffene Objekt zuoberst, die Hauptaktion fett (sie ist auch die
des Doppelklicks), die Taste rechts neben jedem Eintrag, **Löschen** zuletzt und in Rot. Mit der Tastatur:
<kbd>Umschalt+F10</kbd> oder die <kbd>Menütaste</kbd>.

![Kontextmenü eines Relais](images/menu-contextuel.jpg)

## Farbschema und Sprache {#theme-et-langue}

**Ansicht › Farbschema** wählt das helle, das dunkle oder das Farbschema des Systems. Die Seite bleibt immer ein weisses
Blatt. **Ansicht › Sprache** stellt die Oberfläche auf Französisch, Deutsch oder Englisch um; die Sprache der
Projekttexte ändert sich nicht (siehe [Übersetzung](12-traduction.md)).

![Das Menü Ansicht](images/menu-affichage.jpg)

## Tastenkürzel {#raccourcis-clavier}

**Hilfe › Tastenkürzel** zeigt die vollständige Liste, aus den Menüs erzeugt. Die nützlichsten:

| Taste | Aktion |
|---|---|
| <kbd>Strg+Z</kbd> / <kbd>Strg+Y</kbd> | rückgängig / wiederherstellen |
| <kbd>Strg+X</kbd> <kbd>Strg+C</kbd> <kbd>Strg+V</kbd> <kbd>Strg+D</kbd> | ausschneiden, kopieren, einfügen, duplizieren |
| <kbd>Entf</kbd> | Auswahl löschen |
| <kbd>Strg+A</kbd> | alles auf der Seite auswählen |
| <kbd>Strg+B</kbd> | Verbindungsunterbrechung (eine Autoconnecting-Verbindung unterbrechen) |
| <kbd>Strg+K</kbd> | suchen |
| <kbd>Strg+F</kbd> / <kbd>Strg+H</kbd> | im Projekt suchen / ersetzen |
| <kbd>S</kbd> | Auswahlwerkzeug |
| <kbd>Esc</kbd> | aktives Werkzeug verlassen |
| <kbd>R</kbd> / <kbd>M</kbd> | gewähltes Objekt drehen / spiegeln |
| <kbd>Tab</kbd> | nächste Variante des Symbols |
| <kbd>F2</kbd> | Betriebsmittelkennzeichen des gewählten Betriebsmittels umbenennen |
| <kbd>Bild↑</kbd> / <kbd>Bild↓</kbd> | vorherige / nächste Seite |
| <kbd>F1</kbd> | dieses Handbuch |

Einzelne Buchstaben wählen ein Zeichenwerkzeug: <kbd>A</kbd> Winkel, <kbd>J</kbd> T-Knoten, <kbd>F</kbd>
Verbindung, <kbd>B</kbd> Black Box, <kbd>W</kbd> Kabel, <kbd>I</kbd> Unterbrechungspunkt, <kbd>P</kbd> Potenzial,
<kbd>T</kbd> Text… Sie stehen alle im Menü **Einfügen**.
