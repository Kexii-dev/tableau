# Aufbau, 3D und Fertigung {#implantation-3d-et-fabrication}

Der Montageaufbau ist der massstäbliche Aufbau des Schaltschranks, wie der Montageaufbau (interaktiv) von EPLAN:
Gehäuse, Montageplatte, Tragschienen, Kabelkanäle, Betriebsmittel in ihren echten Abmessungen. Daraus entstehen die
Aufbauliste, die Drahtlängen, das 3D-Modell und die Bohrbilder.

![Eine Montageaufbau-Seite](images/implantation.jpg)

## Die Seite anlegen {#creer-la-page}

**Datei › Neue Seite…**, Typ **Montageaufbau**: Wählen Sie das Strukturkennzeichen des Schaltschranks (`=A1+S01`), den
Massstab (1:5) und die Ansicht (vorne, Tür, links, rechts). Tür und Seitenwände sind weitere Seiten desselben
Schaltschranks. Die Ansicht «Schrankaufbau» im Projektbereich führt dorthin.

## Gehäuse, Montageplatte und Tragschienen setzen {#poser-l-armoire-la-plaque-les-rails}

Die Werkzeuge liegen unter **Einfügen › Montageaufbau** und in der Symbolleiste, wenn eine Montageaufbau-Seite geöffnet ist:

| Werkzeug | Was man anklickt |
|---|---|
| Gehäuse | die linke obere Ecke, dann den Artikel (oder die Grösse) |
| Montageplatte | **im Gehäuse**: Die Platte wird automatisch zentriert; ausserhalb eines Gehäuses ihre linke obere Ecke; dann den Artikel (oder die Grösse) |
| Tür | die linke obere Ecke; sie übernimmt die Abmessungen des Gehäuses am Ort oder ihres Artikels |
| Tragschiene, Kabelkanal, Routingpfad | den Anfang, dann die vorgeschlagene Länge und den Artikel; <kbd>R</kbd> wechselt vor dem Klick zwischen waagrecht und senkrecht |
| Ausbruch, Sperrfläche, Verdrahtungsdurchbruch, Verlegebereich | die linke obere Ecke, dann die Grösse (ein Ausbruch kann rund sein oder eine freie Kontur haben) |
| Kabeleinführung | die Mitte der Kabelverschraubung |

**Fangen und Hilfslinien** (wie das Fangen in EPLAN Pro Panel). Beim Setzen folgt die Vorschau des Objekts dem
Mauszeiger und rastet an den Kanten und Mitten benachbarter Objekte ein (Gehäuse, Montageplatte, Tragschienen,
Kabelkanäle, Betriebsmittel), sobald sie in die Nähe kommt: Eine **gestrichelte Linie** zeigt die gefundene
Ausrichtung, eine **Bemassung** den Abstand zum nächsten Nachbarn oder zum Rand der Platte. Das Ziehen eines
gesetzten Objekts (oder einer Auswahl) rastet genauso ein. Mit gedrückter <kbd>Alt</kbd>-Taste setzen oder
verschieben Sie ohne Fangen (nur das Raster der Statusleiste bleibt); ausserhalb des Setzens verschiebt
<kbd>Alt</kbd> + Ziehen die Ansicht, wie die mittlere Maustaste.

**Tragschienen, Kabelkanäle, Pfade.** Der Anfang rastet am Rand der Platte, am Ende oder an der Kante eines
vorhandenen Profils ein: Drei Tragschienen beginnen nicht mehr bei 549,5, 552,5 und 555,5 mm. Die Vorschau schlägt
die Länge bis zum gegenüberliegenden Rand der Platte vor, oder bis zur ersten Tragschiene oder zum ersten Kabelkanal
im Weg («438,5 mm → P1»): Ein senkrechter Kabelkanal unter einem waagrechten reicht bis zum nächsten. Der Klick
öffnet das Fenster mit dieser Länge und dem **Abstand zum vorherigen Profil** (dem oberen, bei einem senkrechten
dem linken): Sie korrigieren das eine oder das andere über die Tastatur, <kbd>Eingabe</kbd> bestätigt. Ohne Platte
oder Profil davor ist die vorgeschlagene Länge die zuletzt eingegebene.

**Zentrieren, ausrichten, verteilen.** Rechtsklick auf eine Montageplatte › «Im Gehäuse zentrieren» zentriert eine
nach Augenmass gesetzte Platte neu (was darauf liegt, folgt). Mehrere Objekte ausgewählt (<kbd>Umschalt</kbd> +
Klick oder ein Rechteck): Rechtsklick › «Ausrichten und verteilen» oder **Bearbeiten › Ausrichten und verteilen**:
links, rechts, oben oder unten ausrichten, horizontal oder vertikal zentrieren (am Rechteck, das die Auswahl
umschliesst), horizontal oder vertikal verteilen (die beiden äussersten bleiben, die Abstände werden gleich;
mindestens drei Objekte). Eine Tragschiene nimmt ihre Betriebsmittel mit. Jeder Befehl ist ein einziger Vorgang:
<kbd>Strg+Z</kbd> macht ihn auf einmal rückgängig.

Nach dem Setzen bleibt das Objekt ausgewählt und das Werkzeug schliesst sich, wie bei einem im Schaltplan gesetzten
Symbol. Bei einem ausgewählten Objekt: Ziehen verschiebt es, <kbd>D</kbd> stellt seine Länge oder Grösse ein,
<kbd>N</kbd> setzt Zubehör auf eine Tragschiene (Endhalter, Abschlussplatte), <kbd>Entf</kbd> löscht es.
<kbd>R</kbd> oder <kbd>Tab</kbd> dreht eine Tragschiene, einen Kabelkanal oder einen Pfad um seinen Anfang zwischen
waagrecht und senkrecht; eine Tragschiene nimmt ihre Betriebsmittel und ihr Zubehör mit, die sich mit ihr drehen.
Gehäuse, Montageplatte und Ausbruch lassen sich nicht drehen, und nichts wird gespiegelt (<kbd>M</kbd>).
«Vorgeschlagenes Zubehör…» (Rechtsklick) setzt das Zubehör, das der Artikel vorsieht.

Der Artikel lässt sich nach dem Setzen ändern, wie in den Objekteigenschaften von EPLAN Pro Panel: Der Bereich
**Eigenschaften** eines ausgewählten Objekts zeigt seinen Typ, seine Grösse und seinen Artikel, und die
Schaltfläche **Artikel tauschen…** (auch per Rechtsklick) öffnet dieselbe Artikelauswahl wie beim Setzen; ein leeres
Feld entfernt den Artikel. Die Abmessungen folgen dem Artikel wie beim Setzen: Eine Tragschiene oder ein Kabelkanal
übernimmt die Profilbreite des Artikels (Länge und Achse bleiben, ebenso die Betriebsmittel); Gehäuse, Montageplatte
und Tür übernehmen seine Grösse, die linke obere Ecke bleibt. Wird der Artikel entfernt, bleibt die Grösse.
<kbd>Strg+Z</kbd> macht den Wechsel rückgängig. Eine ohne Artikel gesetzte Tragschiene bohrt nichts: Erhält sie
ihren Artikel (zum Beispiel `TS35-7.5`), erscheinen ihre Gewindebohrungen in den Bearbeitungen, ohne sie neu zu
setzen. Ein Pfad, ein Verlegebereich und eine Sperrfläche haben keinen Artikel.

### Sammelschienensysteme {#jeux-de-barres}

Ein **Sammelschienensystem** (wie in EPLAN Pro Panel) wird wie eine Tragschiene gesetzt: **Einfügen › Montageaufbau ›
Sammelschienensystem**, ein Klick für den Anfang, dann Länge, Anzahl Pole (1 bis 5, Standard 3) und Artikel der
Schiene. <kbd>R</kbd> stellt es senkrecht. Es lässt sich nur auf einer Frontansicht setzen. Es wird Pol für Pol
gezeichnet (`L1`, `L2`, `L3`, `N`, `PE`), auf seinen Trägern, und trägt die Bezeichnung `JB1`, `JB2`…

<kbd>D</kbd> auf dem ausgewählten Sammelschienensystem (oder die Schaltfläche **Abmessungen…** im Bereich
Eigenschaften) öffnet seine Einstellungen:

| Einstellung | Bedeutung | Standard |
|---|---|---|
| Länge | Länge der Schienen (mm), variabel wie bei einer Tragschiene | die beim Setzen |
| Pole | Anzahl Schienen, 1 bis 5 | 3 |
| Mittenabstand | Abstand zwischen den Achsen zweier Schienen (mm) | 60 |
| Träger | Anzahl Träger | automatisch: einer alle 500 mm, mindestens zwei |
| Artikel der Träger | Artikel, einmal pro Träger gezählt | keiner |
| Betriebsstrom | Strom (A) für die Berechnung der Verlustleistung | leer: Verlustleistung nicht gezählt |

Der **Artikel** des Sammelschienensystems ist der der Schiene (**Artikel tauschen…**): seine Abmessungen `hauteur` und
`profondeur` geben Höhe und Dicke einer Schiene; ohne Artikel 30 × 10 mm. Die Breite des Systems auf der Seite folgt
der Polzahl und dem Mittenabstand; seine Achse bleibt.

**Ein Betriebsmittel auf die Schienen setzen.** Ein Betriebsmittel wird auf ein Sammelschienensystem gesetzt wie auf
eine Tragschiene: das Betriebsmittel im Montageaufbau-Navigator anklicken, dann die Schienen. Es gleitet entlang der
Schienen und folgt ihnen, wenn sie verschoben werden; **Lückenlos zum Schienenanfang / Schienenende aufreihen** gilt
ebenfalls. Rechtsklick auf das Betriebsmittel › **Sammelschienenadapter und Pole…** gibt ihm den Artikel seines Adapters
und die **belegten Pole**. In 3D steht das Betriebsmittel vor den Schienen, um die Tiefe des Adapters angehoben.

**Belegte Pole.** Wie der Adapter in Pro Panel, der auf den Schienen sitzt, die er anschliesst, belegt ein Betriebsmittel
Pole des Systems: ein 1-poliger Leitungsschutzschalter `L1`, ein 2-poliger `L2-L3`, ein 3-poliger `L1-L3`. Die Pole
müssen nicht aufeinanderfolgen: ein Leitungsschutzschalter Phase + Neutralleiter belegt `L1+N` auf einem System
L1-L2-L3-N, ein anderer `L1+L3+N`. Ein zusammenhängender Bereich wird mit Bindestrich geschrieben (`L2-L3`), nicht
aufeinanderfolgende Pole mit `+` (`L1+N`); bei der Eingabe lassen sich beide verbinden (`L1-L2+N`, umgeschrieben zu
`L1+L2+N`). Ein doppelter Pol (`L1+L1`) oder einer ausserhalb des Systems wird abgewiesen. Das Betriebsmittel wird quer
auf seinen Polen zentriert, wenn sie aufeinanderfolgen (`L2-L3`: zwischen L2 und L3); sonst wird es auf den **ersten**
ausgerichtet (`L1+N`: auf L1, wie der reale Adapter), auf der Seite, in 3D, im PDF und im DXF. Im Dialog ist das Feld der Pole frei und schlägt
darunter die Bereiche und danach die nicht aufeinanderfolgenden Kombinationen des Systems vor; leer: Vorgabe. Vorgabe («Vorgabe» im Dialog): seine
eigene Polzahl (Attribut `nb_poles` seines Artikels, sonst seines Adapters) ab `L1`; ist sie unbekannt oder gleich der
des Systems, wird das Betriebsmittel auf dem ganzen System zentriert. Die Pole heissen `L1`, `L2`, `L3`, `N`, `PE`, von
oben nach unten bei einem waagrechten, von links nach rechts bei einem senkrechten System. Die gewählten Pole bleiben,
wenn das Betriebsmittel gleitet und wenn das System verschoben, gedreht oder in der Polzahl geändert wird.

**Stückliste.** Die Schiene wird in Metern gezählt: Pole × Länge (ein dreipoliges System von 600 mm: 1,8 m). Die Träger
werden stückweise gezählt, jeder Adapter mit seinem Betriebsmittel, solange es auf den Schienen sitzt.

**Verlustleistung.** Mit einem Betriebsstrom geht die Verlustleistung der Schienen in die thermische Auslegung des
Schranks ein (Zeile «Sammelschienensystem» der Verlustleistung). Pro Meter Schiene: das Attribut `P_dissipee_m` des
Artikels (W/m bei `I_admissible`), auf das Quadrat des Stroms umgerechnet; sonst `resistance_lineique` (mΩ/m) × I²;
sonst der spezifische Widerstand von Kupfer bei 65 °C über den Querschnitt der Schiene. Höchstens drei Pole sind
belastet (Neutralleiter und PE zählen nicht).

**Prüfungen.** `implantation.jeu_barres` (Warnung): ein Betriebsmittel ragt über das Ende der Schienen hinaus;
`implantation.adaptateur` (Hinweis): ein Betriebsmittel sitzt ohne Adapter auf den Schienen;
`implantation.jeu_barres_poles` (Warnung): ein Betriebsmittel belegt Pole, die das System nicht hat (es hat Pole
verloren), oder weniger Pole, als es selbst hat.

Auf der Kommandozeile: `tableau implantation objet demo P1 31 jeu_barres 50 100 --longueur 600 --article acme:CU-30x10`,
`tableau implantation jeu-barres demo P1 31 JB1 --poles 4 --entraxe 40 --courant 400`,
`tableau implantation placer demo P1 31 --rail JB1 --adaptateur acme:SV-AD-63 -- -F1`,
`tableau implantation adaptateur demo P1 31 -- -F1 acme:SV-AD-63`, `tableau implantation poles demo P1 31 -- -F1 L3` (ohne Pole: zurück zur Vorgabe).

Eine gebogene Kupferschiene (freie Form, Biegung) gibt es nicht: das Sammelschienensystem ist gerade.

## Betriebsmittel platzieren {#placer-les-appareils}

**Fenster › Navigatoren › Montageaufbau-Navigator** listet die Betriebsmittel des Schaltschranks, platzierte und nicht
platzierte. Klicken Sie ein nicht platziertes Betriebsmittel an, dann die Seite: Auf einer Tragschiene rastet es
ein; das Fangen richtet es auch an den Kanten und Mitten benachbarter Betriebsmittel aus (<kbd>Alt</kbd>: ohne
Fangen). Eine Klemmleiste wird Klemme für Klemme platziert, eine nach der anderen.
Im Betriebsmittel-Navigator tut Rechtsklick › «Im Montageaufbau platzieren» dasselbe.

Ein platziertes Betriebsmittel: entlang der Tragschiene ziehen, <kbd>R</kbd> oder <kbd>Tab</kbd> dreht es um eine
Vierteldrehung (<kbd>Umschalt+Tab</kbd> in die andere Richtung). Rechtsklick › «Im Schaltplan zeigen» führt zu
seinem Symbol; vom Schaltplan aus führt «Gehe zu» zu seinem Aufbau.

**Lückenlos aufreihen.** Rechtsklick auf eine Tragschiene (oder ein Betriebsmittel darauf) › **Lückenlos zum
Schienenanfang aufreihen** oder **zum Schienenende aufreihen** (auch unter **Bearbeiten › Ausrichten und verteilen**):
Betriebsmittel und Zubehör der Schiene rücken in ihrer Reihenfolge lückenlos an das gewählte Ende. Einbauabstände
bleiben (zwischen zwei Nachbarn der grössere der beiden); ein Endhalter behält seinen Platz in der Reihe. Über die
Befehlszeile: `tableau implantation serrer PROFIL PROJEKT R1` (`--vers fin`: zum Ende).

**Artikelabmessungen aktualisieren.** Ändern sich die Abmessungen des Artikels eines Betriebsmittels (Bibliothek
aktualisiert, Artikel getauscht), meldet es die Prüfung «Abmessungen ersatzweise übernommen». **Bearbeiten ›
Artikelabmessungen aktualisieren** setzt die ausgewählten Betriebsmittel, sonst alle der Seite, auf die aktuellen
Abmessungen ihres Artikels (Rechtsklick auf ein Betriebsmittel: nur dieses). Auf einer Tragschiene behält es seinen Platz
entlang der Schiene, frei platziert seine Mitte. Ein mit eingegebenen Abmessungen platziertes Betriebsmittel (Artikel
ohne Abmessungen) bleibt unverändert. Über die Befehlszeile: `tableau implantation dimensions PROFIL PROJEKT 31` (gefolgt von `-- -K1` für ein einzelnes Betriebsmittel).

Der Montageaufbau-Navigator stellt auch **Massstab**, **Bemassung** und **Ansicht** der Seite ein.

Mit der **Bemassung**, wie die automatische Bemassung von EPLAN: jede Tragschiene erhält eine Kettenbemassung ihrer
Betriebsmittel (nach jeder Lücke neu begonnen), und die **ausserhalb einer Schiene** platzierten Betriebsmittel (auf der
Montageplatte, der Tür) eine **Koordinatenbemassung** ab der linken unteren Ecke ihrer Montagefläche, dem Nullpunkt
des Bohrbilds: linke und rechte Kante entlang der Unterkante der Platte, untere und obere Kante entlang ihrer rechten
Seite.

**Artikel ohne Abmessungen.** Wie der Abmessungsdialog von EPLAN: Klicken Sie im Navigator das Betriebsmittel
«Artikel ohne Abmessungen» an (oder Rechtsklick › **Abmessungen eingeben und platzieren…**), geben Sie Breite × Höhe
ein (vor der Drehung) und klicken Sie dann die Seite. Die Platzierung behält diese Abmessungen; der Artikel selbst
erhält sie nicht (ergänzen Sie ihn in der Artikelwerkstatt für andere Projekte). In der Befehlszeile:
`tableau implantation placer … --largeur 20 --hauteur 30 -- -X2`.

### Gesperrte Bereiche {#zones-verrouillees}

Eine **Sperrfläche** (Einfügen › Montageaufbau › Sperrfläche) hat einen Geltungsbereich: **Bohrung** (keine
Bearbeitung darf hineinfallen, der Standard), **Platzierung von Betriebsmitteln** (der gesperrte Bereich von EPLAN:
für ein Dachkühlgerät, ein von der anderen Seite montiertes Betriebsmittel, eine Reserve) oder **beides**. Der
Geltungsbereich wird beim Setzen gewählt und mit <kbd>D</kbd> an der markierten Fläche geändert. Eine Fläche für die
Platzierung ist durchkreuzt; ein Betriebsmittel, das hineinragen würde, wird beim Platzieren, Ziehen oder Drehen mit
einer Meldung abgelehnt. Was auf anderem Weg hineingerät (Tragschiene oder Platte verschoben, Fläche nachträglich
gezeichnet), meldet die Prüfung «Betriebsmittel im gesperrten Bereich» (`implantation.zone_verrouillee`). In der
Befehlszeile: `tableau implantation zone PROFIL PROJEKT SEITE Z1 --portee placement`.

### Schaltschranklegende {#legende-d-armoire}

Im Massstab eines A3-Blatts wird das vollständige BMK eines kleinen Betriebsmittels unlesbar. Wie die
Schaltschranklegende von EPLAN: Rechtsklick auf eine Montageplatte (oder eine Tür) › **Schaltschranklegende…**:

- **Fensterlegende**: Jedes Betriebsmittel der Platte trägt eine **Positionsnummer** (1, 2… von oben nach unten, dann
  von links nach rechts) statt seines BMK, und eine Tabelle Position, BMK, Artikel, Bezeichnung wird rechts der Platte
  auf die Seite gezeichnet (oder an der eingegebenen Position X, Y, in realen mm). Sie wird mit der Seite gedruckt, in
  der Sprache des Projekts;
- **Seitenlegende**: nur die Nummern; die Legende entsteht als Auswertung (**Projekt › Auswertungen**, Formular
  «Schaltschranklegende» des Demoprofils: eine Seite pro Platte, Sammlung `legende`);
- **keine**: die BMK werden beschriftet, wie bisher.

Die Nummern folgen dem Aufbau: Das Verschieben eines Betriebsmittels kann sie ändern (EPLAN hält sie bis zu einer
Neunummerierung fest). In der Befehlszeile: `tableau implantation legende PROFIL PROJEKT SEITE P1 --mode fenetre`
(ohne Option: die Liste der Positionen).

### Einbauabstände {#degagements-de-montage}

Ein Artikel kann freien Raum um sich verlangen (oben, unten, links, rechts, in mm), für die Wärme oder den Zugang:
das sind seine **Einbauabstände**, aus den Herstellerdaten (EDZ) übernommen oder in der Artikelwerkstatt erfasst. Im
Montageaufbau:

- **Ansicht › Einbauabstände** zeigt oder verbirgt das blau schraffierte Band um die Betriebsmittel, die welche haben
  (nur im Editor, nicht gedruckt). Beim Platzieren zeigt die gestrichelte Linie die des zu platzierenden
  Betriebsmittels.
- **Beim Platzieren** auf einer Tragschiene setzt sich ein Betriebsmittel hinter das letzte, im Abstand des grösseren
  der beiden gegenüberliegenden Einbauabstände; das Fangen rastet ein Betriebsmittel auch am Rand des Einbauabstands
  seines Nachbarn ein. Ragt ein Nachbar oder ein Kabelkanal in einen Einbauabstand, werden beide rot umrandet und die
  Statusleiste sagt es.
- **Die Prüfung** «Betriebsmittel im Einbauabstand» (`implantation.degagement`, einstellbar unter **Extras ›
  Prüfungen und Prüfschema…**) meldet ein Betriebsmittel, ein Schienenzubehör oder einen Kabelkanal im Einbauabstand eines
  Betriebsmittels. Zwei Einbauabstände dürfen sich überlappen: der freie Raum wird geteilt.
- Rechtsklick auf ein platziertes Betriebsmittel › **Einbauabstände…**: eigene Einbauabstände dieser Platzierung, in
  der Vorderansicht vor der Drehung (sie drehen sich mit), oder die des Artikels (Kästchen angekreuzt).
  <kbd>Strg+Z</kbd> macht es rückgängig.
- **3D-Ansicht**: die Schaltfläche **Einbauabstände** zeigt sie als transparente blaue Körper.

In der Befehlszeile: `tableau implantation degagements PROFIL PROJEKT SEITE --haut 20 --gauche 10 -- -K1`.

### Betriebsmittel aus einer Tabelle importieren {#importer-des-appareils-d-un-tableur}

Eine Betriebsmittelliste eines Kunden, eines Planungsbüros oder einer anderen Software wird wie mit « Gerätedaten
importieren » von EPLAN importiert: **Datei › Importieren › Betriebsmittel aus einer Tabelle…**, dann die Datei (CSV
oder TXT, Trennzeichen `;`, `,` oder Tabulator erkannt; Arbeitsmappe XLSX oder XLSM, erstes Tabellenblatt). Der Dialog
zeigt jedes **Feld** der Datei (jede Spalte, benannt durch die erste Zeile) und die **Eigenschaft**, die es erhält: das
**Feldzuordnungsschema**. Es wird nach den Namen vorgeschlagen (« BMK », « Repère », « Device tag », « Artikelnummer »,
« Text », « Klemme »…); Unpassendes ändern oder « (ignoriert) » lassen.

- **BMK** (Pflicht): das vollständige BMK, `=A1+S01-K5`;
- **Artikel**: `Hersteller:Bestellnummer`, oder nur die Nummer, wenn ein einziger Artikel sie trägt; der Artikel gibt
  die Funktionen des Betriebsmittels, wie beim Anlegen von Hand;
- **Funktionsdefinition**: für ein Betriebsmittel ohne Artikel;
- **Klemmenbezeichnung**: mehrere Zeilen mit demselben BMK und einem Klemmenartikel ergeben eine Klemmleiste mit ihren
  Klemmen;
- **Text des Betriebsmittels**; und in der Kommandozeile `propriete:NAME` für eine freie Eigenschaft.

Ein vorhandenes Betriebsmittel wird **übernommen** (Kästchen « Text übernehmen », um seinen Text zu aktualisieren);
sein Artikel wird nie geändert. Ein unbekannter Artikel oder eine unbekannte Funktionsdefinition, ein vom Standard
abgelehntes BMK, eine doppelte Zeile sind **Konflikte**: nichts wird geschrieben, die Liste erscheint, und
**Konfliktfreie Zeilen schreiben** importiert den Rest. Die erzeugten Betriebsmittel sind **unplatziert**: sie warten im
Aufbau-Navigator ihres Einbauorts. <kbd>Strg+Z</kbd> macht den Import rückgängig. Ein Schema kann **im Projekt
gespeichert** und beim nächsten Import wieder gewählt werden.

In der Kommandozeile: `tableau appareil importer PROFIL PROJET liste.xlsx --champ BMK=repere --champ Artikel=article
--enregistrer Kunde` (`--entetes 2`, wenn die Feldnamen in der zweiten Zeile stehen, `--simuler`, um ohne Schreiben zu
sehen).

## Drähte routen {#router-les-fils}

**Projekt › Drähte routen…** berechnet den Weg jedes Drahts und jedes Kabels durch die Kabelkanäle, von Anschluss
zu Anschluss: Länge, durchlaufene Kabelkanäle. Das Ergebnis dient der Liste der gerouteten Drähte und der
Konfektionierung. Nach einer Verschiebung wird das Routing als veraltet markiert: Routen Sie neu.

- **Ansicht › Gezeichnete Strecken** zeigt auf der Seite die von Hand vorgegebenen Strecken.
- **Einfügen › Montageaufbau › Verlegestrecke zeichnen** gibt den Weg eines Drahts Punkt für Punkt vor. Die Statusleiste
  beschreibt die Tasten: Klick für einen Punkt, <kbd>Eingabe</kbd> zum Bestätigen, <kbd>Esc</kbd> zum Beenden.

**Drahtkonfektionierung.** **Datei › Exportieren › Drähte für eine Drahtkonfektionierung…** schreibt eine Datei pro
Drahtmaschine des Standards (`routage.machines_fils`), eine Zeile pro gerouteten Draht: Spalten, Trennzeichen und
Zeichensatz der Maschine. Wie in EPLAN wird ein Draht, der kürzer als die Mindestlänge der Maschine ist, mit dieser
Länge ausgegeben; ein zu langer Draht, ein Querschnitt ausserhalb der Grenzen oder ein nicht gerouteter Draht wird
nicht ausgegeben, die Prüfung meldet ihn (`implantation.fil_machine`). Jeder Draht trägt bis zu drei
**Beschriftungstexte** für seine Markierer: am Quell-, am Zielende und in der Mitte (`routage.reperes`; standardmässig
am Quellende das Ziel des Drahts). Sie stehen auch in der Liste der gerouteten Drähte (`repere_de`, `repere_vers`,
`repere_milieu`). Befehlszeile: `tableau implantation fils-machine PROFIL PROJEKT --machine NAME`. Die eigenen Formate
von Komax, Schleuniger oder CadCabel werden nicht geschrieben (nicht veröffentlicht); ein Rittal Wire Terminal liest
das CSV über eine Importvorlage.

## Thermische Auslegung {#conception-thermique}

Wie die thermische Auslegung von EPLAN Pro Panel addiert tableau die **Verlustleistung** der Betriebsmittel jedes
Schaltschranks und leitet daraus die **Erwärmung** der Innenluft ab (Verfahren der IEC/TR 60890, das von Rittal Therm):

- die Leistung eines Betriebsmittels ist das Attribut **`P_dissipee`** seines Artikels (in W, aus den EDZ-Daten
  importiert oder in der Artikelwerkstatt erfasst), mal seine Menge und mal den **Gleichzeitigkeitsfaktor** (0 bis 1:
  der Zeitanteil, in dem es wirklich wärmt). Nur **platzierte** Betriebsmittel zählen; ohne Wert platzierte werden
  aufgelistet;
- der Schaltschrank ist der Einbauort der Aufbauseite (`+S01`); seine **Abmessungen** sind die des Artikels des in der
  Vorderansicht platzierten Gehäuses (Breite, Höhe, Tiefe). Ohne Tiefe wird nur die Leistung angegeben.

**Projekt › Thermische Auslegung…** zeigt die Bilanz jedes Schaltschranks: Gesamtleistung, wirksame Oberfläche `A`,
Erwärmung, Innentemperatur und die **vorzusehende Kühlleistung**, wenn die zulässige Temperatur überschritten wird.
Rechtsklick auf das Gehäuse › **Thermische Auslegung…** stellt seine **Aufstellungsart** ein (Einzelgehäuse, Wandanbau,
Anfangs- oder Mittelgehäuse: die kühlende Oberfläche ändert sich), die Aussentemperatur (35 °C Standard), die zulässige
Innentemperatur (40 °C) und den Gleichzeitigkeitsfaktor des Schaltschranks (1). Rechtsklick auf ein platziertes
Betriebsmittel › **Gleichzeitigkeitsfaktor…** gibt ihm einen eigenen.

Die Prüfung « Schaltschrank zu warm » (`implantation.thermique`) meldet eine Innentemperatur über der zulässigen. Die
Auswertungen haben die Sammlungen `thermique` (eine Zeile je Schaltschrank) und `dissipation` (eine Zeile je
Betriebsmittel). Es sind Richtwerte, wie bei EPLAN: der Schaltschrankhersteller prüft die Klimatisierung. Verluste von
Schienen und Drähten werden nicht gezählt.

**Hotspots.** **Ansicht › Verlustleistungsdichte** färbt die platzierten Betriebsmittel nach ihrer Verlustleistung je
Fläche (W/dm²) in fünf Stufen von grün bis rot ein, bezogen auf das dichteste der Seite (die Ansicht
« Verlustleistungsdichte » von EPLAN; mit der Maus über einem Betriebsmittel stehen seine Werte). Die Bilanz nennt den
**Hotspot** und gibt die Verluste der **oberen** und der **unteren Hälfte** des Schaltschranks mit der Höhe des
Verlustleistungsschwerpunkts. Hat der Schaltschrank thermische Einstellungen, meldet die Prüfung « ungleiche
Verlustleistungsverteilung » (`implantation.thermique_repartition`, die P026099 von EPLAN) eine Hälfte, die 25 % mehr
abgibt als die andere: Betriebsmittel umplatzieren oder Luftführung vorsehen. Die thermischen Einstellungen des
Schaltschranks werden in Makros übernommen und zählen in den Revisionen.

In der Kommandozeile: `tableau implantation thermique PROFIL PROJET --installation mural --t-ext 30 --detail`
(`--appareil=-G1=0.5` für den Faktor eines Betriebsmittels).

## Gewicht der Schaltschränke {#poids-des-armoires}

Wie das Gesamtgewicht von EPLAN Pro Panel addiert tableau das **Gewicht** (Artikelattribut `poids`, in kg oder g; der
Import der EPLAN-Kataloge füllt es aus `P_ARTICLE_WEIGHT`) dessen, was in jedem Schaltschrank (Einbauort) montiert
ist: die **platzierten** Betriebsmittel (mit der Menge des Artikels), das Gehäuse selbst, die Montageplatte, die
Tragschienen und Verdrahtungskanäle **anteilig nach ihrer Länge** (eine Tragschiene von 300 mm aus einer Stange von
2 m mit 0,6 kg wiegt 0,09 kg) und das Tragschienenzubehör. Artikel ohne Gewicht werden aufgelistet: die Summe ist
dann unvollständig. Drähte und Kabel werden nicht gezählt.

**Projekt › Gewicht der Schaltschränke…** zeigt die Summe jedes Schaltschranks; Rechtsklick auf das Gehäuse ›
**Gewicht des Schaltschranks…** zeigt zusätzlich die gezählten Artikel. Die Berichte haben die Sammlung `poids` (eine
Zeile je Schaltschrank). In der Kommandozeile: `tableau implantation poids PROFIL PROJET --detail`.

## 3D-Ansicht {#vue-3d}

**Ansicht › 3D-Ansicht des Schaltschranks** öffnet den Schaltschrank in 3D: Ziehen dreht, Rechtsklick oder
<kbd>Umschalt</kbd> + Ziehen verschiebt, das Mausrad zoomt. Die Schaltflächen öffnen die Tür, zeigen die gerouteten
Drähte, zeichnen eine Strecke und exportieren das Modell (glTF `.glb` oder STEP `.step`). <kbd>Esc</kbd> schliesst
die Ansicht.

Ein Betriebsmittel auf einer Tragschiene sitzt auf der Vorderseite seiner Schiene, in der Tiefe seines Artikels
(über der Schiene gemessen). Sein 3D-Modell, falls vorhanden, kann mit seinem Haken in die Schiene hineinragen: Das
ist normal und keine Kollision (Kollisionen werden aus den Abmessungen des Artikels berechnet). Siehe
[Artikel erstellen und importieren](19-atelier-articles.md).

![Der Schaltschrank in 3D](images/vue-3d.jpg)

## Bearbeitungen und Bohrbild {#usinages-et-plan-de-percage}

**Ansicht › Bearbeitungen…** (oder **Datei › Exportieren › Bearbeitungen…**) zeigt die Bohrungen,
Gewindebohrungen und Ausbrüche jedes Bauteils (Montageplatte, Tür, Seitenwände), bemasst ab der linken unteren Ecke.
Ausgegeben werden:

- das DXF des Bauteils, ein CSV, oder alles in einer `.zip`;
- die **Bohrschablone als PDF 1:1** (Schaltfläche «Bohrschablone PDF 1:1»): das Bohrbild des Bauteils in
  Originalgrösse, in «tatsächlicher Grösse» drucken (nicht an die Seite anpassen) und auf das Blech legen; in der
  Befehlszeile `--pdf DATEI` (eine Seite pro Bauteil);
- die Dateien der gewählten Maschine, in ihrem Koordinatensystem: ISO-G-Code, NC-DXF, CSV oder eine im Standard
  einstellbare Zeilenvorlage. Die eigenen Formate von Rittal Perforex und Steinhauer werden nicht geschrieben; deren
  Software liest das DXF ein. Für eine DXF-Maschine stellt der Standard Bohrungen und Gewinde wie die Registerkarten
  «Bohrungen» und «Gewinde» von EPLAN ein (`dxf` der Maschine): Punkt im Mittelpunkt, Durchmessertext mit Präfix
  (`D5.5`), Gewinde mit Kernloch (M5 → 4,2 mm) oder Nenndurchmesser.

Die Befestigungen einer Tragschiene oder eines Kabelkanals werden gleichmässig zwischen der ersten und der letzten
verteilt, die im Abstand `bout` von den Enden sitzen; der `pas` der Vorlage ist der grösste Abstand (Kabelkanal von
400 mm: 30, 200, 370); `repartition: fixe` in der Vorlage hält einen festen Abstand ein, wie EPLAN.

**Montageprüfung** (wie EPLAN): Ein Betriebsmittel, das ohne Tragschiene direkt auf einem NC-relevanten Bauteil
(Montageplatte, Tür) sitzt und dessen Artikel kein Bohrbild hat, wird als Information gemeldet
(`implantation.usinage_sans_gabarit`): nichts befestigt es, nichts wird ausgeschnitten. Dem Artikel ein Bohrbild geben
oder das Betriebsmittel auf eine Tragschiene setzen.

Eine Sperrfläche meldet jede Bohrung, die in sie hineinreicht; die einer Tragschiene oder eines Kabelkanals werden
knapp aus der Fläche hinaus verschoben, wenn Platz ist.
