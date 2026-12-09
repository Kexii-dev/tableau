# Exportieren {#exporter}

Alles finden Sie unter **Datei › Exportieren**. Die Schaltfläche «PDF exportieren» der Symbolleiste (ausser auf einer
Montageaufbau-Seite) erzeugt das PDF des Projekts.

## PDF des Projekts {#pdf-du-projet}

**Datei › Exportieren › PDF des Projekts** öffnet seine Einstellungen (sie bleiben für das nächste Mal gespeichert):

- **Lesezeichen der Seiten**: nach Struktur, nach Seitentyp oder flach;
- **Lesezeichen pro Betriebsmittel**: ein Lesezeichen zu jeder Darstellung jedes Betriebsmittels;
- **Zoom beim Springen verwenden** und die Zoomstufe in mm: ein Klick auf einen Querverweis zoomt auf das Zielobjekt;
- **Extern verknüpfte Dokumente neben das PDF kopieren**: eine `.zip`-Datei mit dem PDF und den verknüpften
  Datenblättern;
- **Archivierungsformat PDF/A** (PDF/A-2b), für die Langzeitarchivierung (ohne kopierte verknüpfte Dokumente);
- **Ausgabe**: farbig, **Schwarz-Weiss** (alles schwarz auf weiss; sehr helle Hintergründe bleiben weiss) oder
  **Graustufen** (wie «Ausgabe» in EPLAN). Bilder (Fotos, Pixel-Logos) behalten ihre Farben, wie in EPLAN. Die einzelne
  Seite als SVG kennt dieselbe Einstellung (`/pages/{id}.svg?couleur=noir_blanc`);
- **Ausgabesprache**: die Projektsprache oder eine andere seiner Sprachen («PDF-Ausgabesprache» von EPLAN). Die
  mehrsprachigen Texte (Seitennamen, Betriebsmittelbeschriftungen, Funktionstexte, freie Texte, Schriftfeld,
  Lesezeichen) erscheinen in dieser Sprache; ein Text ohne Übersetzung bleibt in der Projektsprache (zuerst
  **Extras › Projekt übersetzen**, siehe [Übersetzung](12-traduction.md)). Die Datei erhält das Sprachkürzel
  (`P1-de.pdf`). Auswertungsseiten werden für das PDF in dieser Sprache neu berechnet (Titel, Bezeichnungen,
  Beschriftungen, Dezimaltrennzeichen), ohne das Projekt zu ändern; eine **eingefrorene** Auswertung, oder eine, deren
  Seitenzahl sich seit der Erzeugung geändert hat (zu aktualisieren), behält ihren Inhalt.

Im PDF bleiben die Querverweise und das Inhaltsverzeichnis **anklickbar** (jede Sprungzone trägt eine Quickinfo: die Zielseite oder die Adresse des Links), und es zeigt die Revisionswolken, wenn sie
eingeblendet sind.

Für nur einen Teil:

- **Datei › Exportieren › PDF der Seite**: die geöffnete Seite;
- Rechtsklick auf eine Seite im Baum › «Exportieren» › «PDF der Struktur»: alle Seiten ihrer
  Struktur.

## DXF {#dxf}

**Datei › Exportieren › DXF der Seite**: die geöffnete Seite als DXF, für eine andere CAD-Software. In der Befehlszeile
exportiert `tableau page dxf` mehrere Seiten auf einmal.

## Listen des Profils {#listes-du-profil}

**Datei › Exportieren › Listen des Profils**: die Listen, die das Profil festlegt (Stückliste für den Einkauf,
Drahtliste für den Konfektionierautomaten…), im Tabellenformat.

## 3D-Modell und Bearbeitungen {#modele-3d-et-usinages}

Auf einer Montageaufbau-Seite:

- **Datei › Exportieren › 3D-Modell glTF (.glb)**: für einen 3D-Viewer;
- **Datei › Exportieren › 3D-Modell STEP (.step)**: für eine mechanische CAD-Software;
- **Datei › Exportieren › Bearbeitungen…**: Bohrpläne als DXF, CSV und Maschinendateien (siehe
  [Aufbau](10-implantation-3d-fabrication.md#usinages-et-plan-de-percage)).

## Projekt-XML {#projet-xml}

Die XML-Austauschdatei enthält das ganze Projekt (Seiten, Betriebsmittel, Kabel, Aufbau, Auswertungen). Sie dient zum
Archivieren, zur Weitergabe an einen Kollegen mit einer anderen Datenbank oder als Vorlage für ein Projekt. Die
abgeschlossenen Revisionen kommen mit `projet exporter-xml --revisions` dazu.

- Exportieren: auf der Startseite Rechtsklick auf das Projekt › «Projekt-XML exportieren».
- Importieren: **Datei › Importieren › Projekt-XML…** (siehe [Projekte und Seiten](03-projets-et-pages.md#importer)).

## In der Befehlszeile {#en-ligne-de-commande}

```
uv run tableau pdf demo DEMO --sortie DEMO.pdf
uv run tableau pdf demo DEMO --structure +S01 --pdfa --sortie S01.pdf
uv run tableau projet exporter-xml demo DEMO --sortie DEMO.xml
uv run tableau projet importer-xml demo DEMO2 DEMO.xml
```
