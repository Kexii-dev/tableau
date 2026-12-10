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

Die vom Standard des Profils **definierten Eigenschaften** (wie die benutzerdefinierten Eigenschaften in EPLAN)
erscheinen unter ihrem Anzeigenamen, nach Kategorie geordnet, mit dem passenden Feld: ja/nein, Zahl, Datum
(JJJJ-MM-TT oder TT.MM.JJJJ), Auswahlliste (Klappliste, oder vorgeschlagene Werte, wenn ein anderer Wert erlaubt
ist). Ein Wert ausserhalb des Typs oder der Liste wird mit Begründung abgelehnt. Dasselbe gilt in den
Seiteneigenschaften und, für Betriebsmittel, in der Massenbearbeitung (die Auswahlliste wird unter dem Wert
vorgeschlagen).

**Projekt › Projektstatistik…** (Registerkarte «Statistik» von EPLAN) listet jeden Seitentyp, auch wenn er im Projekt
fehlt: Anzahl Seiten, Datum der letzten Änderung (der Seite oder eines Objekts darauf) und eingefrorene
Auswertungsseiten; dann die erstellten Seiten, die generierten Auswertungsseiten, die Gesamtzahl, die Bauräume (Orte
mit einer Montageaufbau-Seite) und die Anzahl Betriebsmittel. Befehlszeile: `tableau projet statistiques PROFIL PROJET`.

## Ein Projekt umbenennen oder löschen {#renommer-ou-supprimer-un-projet}

Wie das Menü «Organisieren» der Projektverwaltung von EPLAN:

- **Projekt › Projekt umbenennen…** (oder Rechtsklick auf ein Projekt der Startseite) ändert seinen **Code**; er muss
  im Profil eindeutig bleiben. Der Titel wird in den Projekteigenschaften geändert.
- **Projekt › Projekt löschen…** (oder Rechtsklick auf ein Projekt der Startseite) löscht das Projekt **endgültig**,
  mit allen Seiten, Betriebsmitteln, Revisionen und Auswertungen. Das Fenster zeigt, was verschwindet, und verlangt,
  den **Projektcode erneut einzugeben**: Das Löschen geschieht nicht aus Versehen und lässt sich nicht rückgängig
  machen. Nötig ist das Recht «Projekt löschen» (standardmässig Administrator); arbeitet ein anderer Benutzer im
  Projekt (er hält eine Seite), wird das Löschen unter Nennung seines Namens abgelehnt. Das Protokoll hält das Löschen
  fest.

Um vorher eine Kopie zu behalten: Rechtsklick › **Projekt-XML exportieren**.

## Auf den aktiven Standard umstellen {#passer-au-standard-actif}

Ein Projekt folgt der Version des Standards seines Profils, die bei seiner Erstellung aktiv war. Wird eine neuere
Version veröffentlicht, meldet es die Projektprüfung, und **Projekt › Auf aktiven Standard umstellen…** stellt das
Projekt um (wie das Synchronisieren der Stammdaten in EPLAN). Das Fenster zeigt zuerst die aktuelle und die neue
Version und was blockieren würde: ein Schriftfeld, ein Formular für Deckblatt oder Auswertung oder die Projektsprache,
die in der neuen Version fehlen. Ein fehlendes Prüfschema ist nur eine Warnung: dann gilt das des Standards.

## Strukturkennzeichen {#reperes-de-structure}

Die Strukturkennzeichen folgen der Norm IEC 81346, wie in EPLAN: `==` Funktionale Zuordnung, `=` Anlage,
`++` Aufstellungsort, `+` Einbauort, `&` Dokumentenart, `#` Benutzerdefiniert. Ein Schaltschrank ist ein Einbauort
`+`.

**Projekt › Strukturkennzeichen…** listet sie mit ihrer Beschreibung auf. «+ Strukturkennzeichen» fügt eines hinzu.
Jede Seite und jedes Betriebsmittel trägt seine Struktur; ein Betriebsmittel ohne Struktur übernimmt die seiner Seite.

In dieser Liste, wie in der Strukturkennzeichenverwaltung von EPLAN:

- **↑** und **↓** ändern die **Reihenfolge** eines Kennzeichens unter denen seines Aspekts; **Sortieren** ordnet sie
  nach Code (`A2` vor `A10`). Der Seitenbaum und die Reihenfolge der Seiten folgen dieser Reihenfolge.
- **✎** benennt das Kennzeichen um (überall, wo es verwendet wird) oder ändert seine Beschreibung.
- Die **Verwendung** jedes Kennzeichens wird angezeigt («Verwendung prüfen» von EPLAN): die Zahl der Seiten,
  Betriebsmittel und Objekte, die es nennen (`3×`, Einzelheiten beim Darüberfahren), «nicht verwendet» oder «nicht
  verwendet \*», wenn ein untergeordnetes Kennzeichen (`+S02.T1` unter `+S02`) verwendet ist. Immer aktuell, nichts
  wird gespeichert; `tableau structure lister` gibt sie ebenfalls aus.
- **✕** löscht ein **nicht verwendetes** Kennzeichen (markiert «nicht verwendet»): keine Seite, kein Betriebsmittel,
  keine Rolle und kein Strukturkasten nennt es. **Nicht verwendete löschen** entfernt sie alle, nach der Liste.

Löschen oder Verschieben eines Kennzeichens lässt sich mit **Bearbeiten › Rückgängig** zurücknehmen.

## Strukturkasten {#cadre-de-structure}

**Einfügen › Strukturkasten** zeichnet ein strichpunktiertes Rechteck, das eine Struktur trägt, wie der Strukturkasten
von EPLAN: zwei Ecken klicken, dann die Struktur eingeben (`=A2+S02`, ohne `&`). Ein im Kasten **erzeugtes**
Betriebsmittel (gesetztes Symbol, vorgeschlagenes oder ohne Struktur eingegebenes Kennzeichen) erhält diese Struktur
statt derjenigen der Seite, für die angegebenen Aspekte. So muss die Struktur nicht Betriebsmittel für Betriebsmittel
eingegeben werden, wenn eine Seite einen Teil einer anderen Anlage oder eines anderen Orts zeigt. <kbd>E</kbd> auf dem
Kasten ändert seine Struktur (bereits erzeugte Betriebsmittel behalten ihre); ein in der Strukturliste umbenanntes
Kennzeichen wird im Kasten nachgeführt.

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
| Topologie (Lageplan) | Netz der Kabelwege zwischen den Schränken, massstäblich (siehe [Topologie](06-bornes-cables-fiches.md#topologie-entre-armoires)) |
| Deckblatt | die Titelseite, nach einem Formular des Profils |

Eine Montageaufbau-Seite verlangt zusätzlich ihren **Massstab** (zum Beispiel 1:5) und ihre **Ansicht** (vorne, Tür,
links, rechts). Auswertungsseiten werden nicht hier angelegt: siehe [Auswertungen](09-rapports-et-nomenclatures.md).

![Ein Deckblatt](images/garde.jpg)

## Eine Seite umbenennen oder löschen {#renommer-ou-supprimer-une-page}

Rechtsklick auf die Seite im Baum:

- «Umbenennen…» ändert ihren Namen (Nummer und Struktur bleiben);
- «Seiteneigenschaften…» öffnet das Fenster der Seiteneigenschaften (siehe unten); eine Auswertungsseite oder eine
  schreibgeschützte Seite wird im Bereich Eigenschaften gezeigt: Name, Typ, Struktur, Revisionsindex;
- «Seite löschen…» (auch **Datei › Seite löschen…**): die Seite und alles, was darauf gezeichnet ist. Die
  Betriebsmittel bleiben im Projekt; ihre Symbole werden «nicht platziert». Das Löschen lässt sich mit <kbd>Strg+Z</kbd> rückgängig machen.

«Geprüft / freigegeben…» (Rechtsklick in einen leeren Bereich der Seite oder Fenster **Projekt › Revisionen…**): wer
die geöffnete Seite geprüft und freigegeben hat, und wann.

## Seiteneigenschaften {#proprietes-de-la-page}

Wie in den Seiteneigenschaften von EPLAN lässt sich nach dem Anlegen alles ändern: **Nummer**, **Struktur** (alle
Strukturkennzeichen, `=A1+S01&EFS`; leer: keine), **Name**, **Seitentyp**, **Plotrahmen** (Schriftfeld des Standards),
**Formular** einer Titelseite, **Massstab** und **Ansicht** einer Montageaufbauseite, **freie Eigenschaften**
(`Name=Wert; Name=Wert`, ein leerer Wert entfernt die Eigenschaft).

- Der vollständige Seitenname (Struktur und Nummer) bleibt im Projekt eindeutig: ein schon vergebener Name wird
  abgelehnt.
- Der **Seitentyp** wechselt nur auf einer leeren Seite oder einer Seite mit freier Grafik: ein platziertes Symbol
  gehört zum Seitentyp, auf dem es platziert wurde (Bibliothek allpolig, einpolig, Montageaufbau…).
- **Die Betriebsmittel der Seite folgen ihrer Struktur** (standardmässig angekreuzt): ein Betriebsmittel mit der
  Struktur der Seite, dessen Symbole alle auf dieser Seite liegen, wechselt die Struktur mit ihr (`=A1-K1` →
  `=A2-K1`). Ein Betriebsmittel, das auch auf einer anderen Seite dargestellt ist, behält seine. Ist sein
  Kennzeichen in der neuen Struktur schon vergeben, wird nichts geschrieben: die Meldung nennt das Kennzeichen.
- Querverweise, «Seite x/N» und die Reihenfolge der Seiten werden neu berechnet; <kbd>Strg+Z</kbd> macht rückgängig.
- **Letzte Änderung** («Bearbeitet am / von» in EPLAN): Datum und Autor der letzten Änderung der Seite oder eines
  Objekts darauf, von selbst nachgeführt. Schriftfeld und Sondertext lesen sie (`page.modifie_le`, `page.modifie_par`).

## Sondertext {#texte-special}

**Einfügen › Sondertext**, dann ein Klick auf die Seite: ein Text, der **den aktuellen Wert einer Eigenschaft** des
Projekts oder der Seite schreibt, irgendwo auf der Seite und nicht nur im Schriftfeld, wie der Sondertext von EPLAN:
Seitennummer, «Seite x/N», Seitenanzahl, Titel oder Code des Projekts, Struktur, Revisionsindex und -datum, Visa,
freie Eigenschaften des Projekts und der Seite… Das Fenster listet die Eigenschaften mit ihrem Wert auf dieser Seite,
dann Höhe, Winkel und Ausrichtung des Textes. Der Text folgt von selbst (eine hinzugefügte Seite ändert «Seite x/N»);
er wird weder übersetzt noch eingegeben: <kbd>E</kbd> oder ein Doppelklick ändert die angezeigte Eigenschaft. Ohne
Wert wird nichts gedruckt; der Editor zeigt dann die Eigenschaft in Winkeln (`‹projet.client›`). In der Befehlszeile:
`tableau page dessin PROFIL PROJET SEITE special X Y --texte page.page_x_sur_n`.

## Pfeile einer Linie {#fleches-d-une-ligne}

Eine Linie oder offene Polylinie der freien Grafik kann wie die Linie von EPLAN in einem **Pfeil** enden: markieren,
<kbd>D</kbd> (Rechtsklick › «Linie…») › **Pfeile**: keine, am Anfang, am Ende, an beiden Enden. Die gefüllte Spitze
folgt der Achse des letzten Segments; sie geht unverändert ins PDF und ins DXF. In der Befehlszeile:
`tableau page dessin PROFIL PROJET SEITE ligne X Y --x2 X --y2 Y --fleches fin`.

## Seiten nummerieren {#numeroter-les-pages}

**Projekt › Seiten nummerieren…** oder Rechtsklick auf eine Seite oder eine Strukturebene im Baum:

- **Seiten**: die gewählten Seiten (<kbd>Umschalt</kbd>+Klick im Baum, um mehrere zu wählen), die gezeigte Struktur
  oder das ganze Projekt. Auswertungsseiten werden durch ihre Auswertung nummeriert: sie bleiben aussen vor.
- **Startwert** und **Schrittweite**: 1, 2, 3… oder 10, 20, 30…
- **Intervall beibehalten**: die Abstände bleiben (Seiten 1, 2, 3, 8 ab 2 → 2, 3, 4, 9); die Schrittweite wird
  ignoriert.
- **Text beibehalten**: `A1` → `A5`; nicht angekreuzt fällt der Text vor der Nummer weg (`5`).
- **Unterseiten** (`10a`, `10b`, `10.1`: dieselbe Hauptnummer): beibehalten (`3a`, `3b`), fortlaufend in ihrem Stil
  nummeriert (`3a`, `3b`, `3c`; `3.1`, `3.2`) oder in Hauptseiten umgewandelt (`3`, `4`).
- **Strukturorientiert** (angekreuzt): jede Struktur beginnt beim Startwert; sonst läuft die Nummerierung über das
  ganze Projekt.
- **Vorschau des Ergebnisses**: die Liste alt → neu. Ein Name, der auf eine andere Seite fiele, ist mit `*`
  markiert: nichts wird geschrieben, solange einer bleibt (Startwert, Schrittweite oder Auswahl ändern). Eine Seite,
  deren Name sich ändern würde, die Sie aber nicht schreiben können (von einer Kollegin gesperrt, ausserhalb Ihrer
  Rechte), ist mit `×` und dem Grund markiert: die Vorschau bietet das Schreiben nicht an, ihre Schaltfläche
  **Gesperrte Seiten entfernen** zeigt die Vorschau ohne sie neu. Eine gesperrte Seite, deren Name bleibt, stört
  nicht. In beiden Fällen erscheint die Vorschau immer, auch wenn sie abgewählt ist.

## Seiten kopieren oder verschieben {#copier-ou-deplacer-des-pages}

Im Baum Rechtsklick auf eine Seite (oder mehrere, mit <kbd>Umschalt</kbd>+Klick gewählt): **Seiten kopieren**
(<kbd>Strg+C</kbd>) oder **Seiten ausschneiden** (<kbd>Strg+X</kbd>: sie werden bis zum Einfügen blass). Dann
Rechtsklick auf eine Strukturebene oder eine Seite: **Seiten einfügen…** (<kbd>Strg+V</kbd>). Das Fenster «Struktur
anpassen» fragt:

- die **Zielstruktur**: ihre Kennzeichen ersetzen die jeder Seite (`=A2`: `=A1+S01/3` → `=A2+S01/…`);
- die **erste Seitennummer** (leer: Kopien werden an die höchste Seite der Zielstruktur angehängt; verschobene
  Seiten behalten ihre Nummer, wenn sie frei ist) oder die **Nummern** Seite für Seite (`10, 10a, 11`);
- bei einer Kopie den **Einfügemodus** der Betriebsmittelkennzeichen: neu nummerieren, wenn vergeben (Standard),
  nicht verändern, nummerieren, nummerieren mit Merker «?» (wie [Einfügen](04-symboles-et-appareils.md)).

Die Vorschau zeigt die Zielnamen (beim Verschieben ist eine von einer Kollegin gesperrte Seite mit `×` markiert und
kann wie beim Nummerieren entfernt werden). **Kopieren** erzeugt den Inhalt der Seiten neu: Symbole, Verbindungen, Texte,
Betriebsmittel mit ihren Artikeln. In derselben Struktur wird ein schon vergebenes Kennzeichen neu nummeriert
(`-K1` → `-K2`); in einer anderen Struktur bleibt es (`=A2-K1`). Ein Betriebsmittel, das auf mehreren kopierten
Seiten dargestellt ist, wird nur einmal erzeugt. **Verschieben** (ausschneiden, einfügen) ändert Struktur und Nummer
der Seiten; ihre Betriebsmittel folgen wie in den Seiteneigenschaften. Eine Kopie oder ein Verschieben macht ein
einziges <kbd>Strg+Z</kbd> rückgängig.

**Von einem Projekt in ein anderes**: Seiten kopieren, ein anderes Projekt desselben Profils öffnen (gleiche
Artikel- und Symbolbibliothek), dann **Seiten einfügen…**: dasselbe Fenster kopiert sie mit ihren Betriebsmitteln in
dieses Projekt; das Ursprungsprojekt bleibt unverändert. Ausgeschnittene Seiten werden nur in ihr Projekt eingefügt.
In der Befehlszeile: `tableau page copier PROFIL ZIELPROJEKT SEITE… --depuis QUELLPROJEKT`.

In der Befehlszeile: `tableau page modifier`, `page numeroter`, `page copier`, `page deplacer` (siehe
[Befehlszeile](17-ligne-de-commande.md)).

## Importieren {#importer}

- **Datei › Importieren › Projekt-XML…** legt ein Projekt aus einer Austauschdatei von tableau an.
- **Datei › Importieren › XML-Projekt zusammenführen…** fügt dem geöffneten Projekt hinzu, was eine Austauschdatei
  mitbringt (zum Beispiel ein von einem Unterauftragnehmer gezeichnetes Los).
- **Datei › Importieren › DXF in die Seite…** setzt eine DXF-Zeichnung (eine Front, einen Plan) als Grafik auf die Seite.
