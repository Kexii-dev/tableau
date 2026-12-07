# Projekte und Seiten {#projets-et-pages}

## Ein Projekt anlegen {#creer-un-projet}

**Datei › Neues Projekt…** (<kbd>Strg+N</kbd>; in einem Webbrowser, der <kbd>Strg+N</kbd> für ein neues Fenster behält: <kbd>Alt+N</kbd>) fragt nach:

- dem **Profil**: der Norm und den Stammdaten, denen das Projekt folgt;
- dem **Projektcode** (Buchstaben, Ziffern, `-`, `_`, `.`), zum Beispiel `TC-02`;
- dem **Titel**, den das Schriftfeld übernimmt;
- der **Projektsprache**: der Sprache der gezeichneten Texte (standardmässig die des Profils);
- den ersten **Strukturkennzeichen**, zum Beispiel `=A1+S01` (Anlage `=A1`, Einbauort `+S01`).

Um von einem bestehenden Projekt auszugehen: **Datei › Neues Projekt aus Vorlage…**. Das gewählte Projekt wird
vollständig unter einem neuen Code kopiert (ohne seine Revisionen). Ein mit **Projekt › Basisprojekt erstellen…**
gespeichertes Projekt wird dort ebenfalls angeboten, wie ein Basisprojekt in EPLAN.

Um ein Projekt zu öffnen: **Datei › Projekt öffnen…** (<kbd>Strg+O</kbd>), **Datei › Zuletzt geöffnete Projekte** oder
die Startseite (**Datei › Startseite**).

## Projekteigenschaften {#proprietes-du-projet}

**Projekt › Projekteigenschaften…** zeigt Code, Profil und Sprache und erlaubt, den Titel und die freien
Eigenschaften (Kunde, Auftragsnummer, Ort…) zu ändern. Das Schriftfeld und die Auswertungen lesen sie.

## Strukturkennzeichen {#reperes-de-structure}

Die Strukturkennzeichen folgen der Norm IEC 81346, wie in EPLAN: `==` Funktionale Zuordnung, `=` Anlage,
`++` Aufstellungsort, `+` Einbauort, `&` Dokumentenart, `#` Benutzerdefiniert. Ein Schaltschrank ist ein Einbauort
`+`.

**Projekt › Strukturkennzeichen…** listet sie mit ihrer Beschreibung auf. «+ Strukturkennzeichen» fügt eines hinzu.
Jede Seite und jedes Betriebsmittel trägt seine Struktur; ein Betriebsmittel ohne Struktur übernimmt die seiner Seite.

## Eine Seite hinzufügen {#ajouter-une-page}

**Datei › Neue Seite…**, die Schaltfläche «+ Neue Seite» im Bereich Projekt oder Rechtsklick auf eine Seite im
Baum («Neue Seite davor…», «Neue Seite danach…»). Das Fenster fragt nach:

- der **Seitennummer** (die nächste freie wird vorgeschlagen) und dem **Seitennamen**;
- ihrer **Struktur**: die bestehenden Kennzeichen werden vorgeschlagen;
- ihrem **Seitentyp**:

| Seitentyp | Verwendung |
|---|---|
| allpolig | der Stromlaufplan, mit Autoconnecting und Querverweisen |
| einpolig | Übersicht in einer Linie (Abgänge, Schutzorgane) |
| Übersicht | Übersichtsdarstellung eines Betriebsmittels, einer SPS |
| Grafik (freies Zeichnen) | Zeichnung ohne elektrische Bedeutung |
| Montageaufbau | Schaltschrank, Montageplatte, Tragschienen, massstäblich (siehe [Aufbau](10-implantation-3d-fabrication.md)) |
| Deckblatt | die Titelseite, nach einem Formular des Profils |

Eine Montageaufbau-Seite verlangt zusätzlich ihren **Massstab** (zum Beispiel 1:5) und ihre **Ansicht** (vorne, Tür,
links, rechts). Auswertungsseiten werden nicht hier angelegt: siehe [Auswertungen](09-rapports-et-nomenclatures.md).

![Ein Deckblatt](images/garde.jpg)

## Eine Seite umbenennen oder löschen {#renommer-ou-supprimer-une-page}

Rechtsklick auf die Seite im Baum:

- «Umbenennen…» ändert ihren Namen (Nummer und Struktur bleiben);
- «Seiteneigenschaften…» zeigt die Seite im Bereich Eigenschaften: Name, Typ, Struktur, Revisionsindex;
- «Seite löschen…» (auch **Datei › Seite löschen…**): die Seite und alles, was darauf gezeichnet ist. Die
  Betriebsmittel bleiben im Projekt; ihre Symbole werden «nicht platziert». Das Löschen lässt sich mit <kbd>Strg+Z</kbd> rückgängig machen.

«Geprüft / freigegeben…» (Rechtsklick in einen leeren Bereich der Seite oder Fenster **Projekt › Revisionen…**): wer
die geöffnete Seite geprüft und freigegeben hat, und wann.

## Importieren {#importer}

- **Datei › Importieren › Projekt-XML…** legt ein Projekt aus einer Austauschdatei von tableau an.
- **Datei › Importieren › XML-Projekt zusammenführen…** fügt dem geöffneten Projekt hinzu, was eine Austauschdatei
  mitbringt (zum Beispiel ein von einem Unterauftragnehmer gezeichnetes Los).
- **Datei › Importieren › DXF in die Seite…** setzt eine DXF-Zeichnung (eine Front, einen Plan) als Grafik auf die Seite.
