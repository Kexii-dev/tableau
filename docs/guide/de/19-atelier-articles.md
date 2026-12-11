# Artikel erstellen und importieren {#creer-et-importer-des-articles}

Ein Betriebsmittel wird nur dann in seinen echten Abmessungen, mit seinen Anschlusspunkten und seinem 3D-Modell
platziert, wenn sein Artikel vollständig ist. Die **Artikelwerkstatt** baut die Artikeldatenbank des Profils im Editor
auf, wie die Artikelverwaltung von EPLAN, und geht weiter, wenn Sie **keine Herstellerdatei** haben: Sie zeichnen den
Artikel in 3D, mit wenigen Parametern oder indem Sie sein Seitenprofil zeichnen.

Sie öffnen sie über **Extras › Artikelwerkstatt…**, mit oder ohne geöffnetes Projekt (ohne Projekt: das erste Profil der
Datenbank). Das Fenster hat drei Spalten:

- links die **Artikelverwaltung**: alle Artikel des Profils, aus welcher Datei auch immer (Suche nach Bestellnummer
  oder Bezeichnung, Filter nach Herkunft), mit ihren Befehlen per Rechtsklick (siehe
  [Artikel verwalten](#gerer-les-articles-modifier-supprimer-masquer));
- in der Mitte die **3D-Vorschau** und, bei einem gezeichneten Profil, der Editor des Seitenprofils;
- rechts das **Datenblatt** des Artikels mit fünf Registern: Form, Artikel, Anschlüsse, Bohrbild, Zubehör; unten
  «Prüfen» und «Im Profil speichern».

Unter dem Titel sagt ein blaues Band, was gerade geschehen ist: Datei hinzugefügt, neuer Artikel, Format abgelehnt (in
Rot). Es bleibt bis zur nächsten Meldung stehen.

## Wohin mit einer Datei {#ou-mettre-un-fichier}

Zwei Arten von Dateien, zwei Orte:

| Sie haben… | Wohin damit | Was geschieht |
|---|---|---|
| das **3D-Modell** eines Betriebsmittels (STEP `.stp` oder `.step`, glb, STL) | Register **Form**, Abschnitt **3D-Modell**: «3D-Datei wählen…», oder die Datei im gestrichelten Rahmen ablegen | der **geöffnete Artikel** übernimmt dieses Modell; seine Abmessungen werden am Modell gelesen |
| eine **Herstellerdatei** (EDZ, BMEcat, EPLAN-XML, CADENAS-Paket `.zip`) | **Neuer Artikel ▾ › Aus einer Herstellerdatei (EDZ, BMEcat)…** | ein **neuer Artikel** öffnet sich mit den Daten der Datei |

Sie können eine Datei auch irgendwo auf dem Fenster ablegen. Während Sie sie ziehen, erinnert ein Rahmen an die Regel:
Ein 3D-Modell geht an den geöffneten Artikel, eine Herstellerdatei öffnet einen neuen Artikel. Eine andere Datei (PDF,
Bild…) wird abgelehnt; die Meldung nennt die akzeptierten Formate.

Nichts wird ins Profil geschrieben, bevor Sie «Im Profil speichern» wählen.

### Der Abschnitt 3D-Modell {#la-section-modele-3d}

Er steht oben im Register Form. Er zeigt:

- die **Datei** des Artikels: ihren Namen, ihre Grösse, ihre Art (STEP des Herstellers, glb, STL) und ob sie schon
  gespeichert ist oder noch nicht;
- **3D-Datei wählen…** (oder **Datei ersetzen…**) und den Rahmen «oder die 3D-Datei hier ablegen»;
- **Drehung (Vierteldrehungen)**: x, y oder z + 90°, um ein liegendes Modell aufzurichten (siehe weiter unten);
- **Modell entfernen**: Der Artikel hat kein 3D-Modell mehr; beim Speichern wird er als Quader in seinen Abmessungen
  gezeichnet.

Ohne Modell sagt es der Abschnitt: Der Artikel ist ein **Quader in seinen Abmessungen**. Wählen Sie dann die 3D-Datei
des Herstellers oder eine **Vorlage**, die das Modell zeichnet (Liste «Vorlage» direkt darunter). Eine gewählte
3D-Datei ersetzt die Vorlage.

### Das Menü Neuer Artikel ▾ {#le-menu-nouvel-article}

- **Leer**: ein Quader in den Abmessungen, Datenblatt ausfüllen;
- **Aus einer Herstellerdatei (EDZ, BMEcat)…**: siehe [Eine Herstellerdatei importieren](#importer-un-fichier-du-fabricant);
- **Aus einem 3D-Modell (STEP, glb, STL)…**: ein neuer Artikel in den Abmessungen des Modells;
- **Geöffneten Artikel kopieren**: gleiche Daten und gleiches 3D-Modell; Sie geben eine neue Bestellnummer ein (Register
  Artikel) und speichern: ein neuer Artikel, vom geöffneten abgeleitet;
- dann die **Vorlagen** (siehe [Einen Artikel ohne Datei zeichnen](#dessiner-un-article-sans-fichier)).

## Wo der Artikel gespeichert wird {#ou-l-article-est-ecrit}

Die Werkstatt schreibt in den **Profilordner**, den mit `tableau profil charger` gewählten (wie ein erstelltes Makro,
siehe [Makros](07-macros.md)):

- den Artikel in `bibliotheque/articles/atelier.yaml` (ein neuer Hersteller wird dort hinzugefügt);
- sein 3D-Modell in `bibliotheque/modeles_3d/atelier/<fabricant>-<référence>.glb` (oder die importierte Datei);
- die Zeichenparameter in `bibliotheque/articles/atelier.json`, um ihn wieder zu öffnen und neu zu zeichnen.

Dann wird die Bibliothek **neu geladen**: Der Artikel lässt sich sofort in einem Schaltplan oder einem Aufbau platzieren,
und die 3D-Ansicht des Schaltschranks zeigt sein Modell. Diese Dateien gehören wie der Rest des Profils in die
Versionsverwaltung.

Sicherheitsregeln:

- Der Editor muss mit Schreibrecht gestartet sein (`tableau api --ecriture`) und der Benutzer das Recht
  `bibliotheque.ecrire` haben; sonst ist die Schaltfläche ausgegraut, und ihr Tooltip sagt warum (Profilordner
  unbekannt, fehlt oder schreibgeschützt);
- der Artikel wird **vor dem Schreiben geprüft**; lädt die Bibliothek nicht neu, wird alles zurückgesetzt;
- ein Artikel, der schon in `atelier.yaml` steht, wird erst nach Bestätigung ersetzt;
- ein Artikel, der in **einer anderen Datei** des Profils definiert ist (von Hand erfasst, aus einem Katalog
  importiert): diese Datei wird **nie überschrieben**; die Änderung wird als **Überschreibung** in `atelier.yaml`
  gespeichert (siehe unten).

## Artikel verwalten: ändern, löschen, ausblenden {#gerer-les-articles-modifier-supprimer-masquer}

Wie die Artikelverwaltung von EPLAN zeigt die linke Liste **alle** Artikel des Profils, und jeder öffnet sich zum
Bearbeiten, woher er auch stammt. Ein Kennzeichen nennt die Herkunft: **Werkstatt** (von der Werkstatt geschrieben),
**überschrieben** (Artikel aus einer anderen Datei, hier geändert), **ausgeblendet** (durchgestrichen),
**ausgelaufen** (Bestellnummer durchgestrichen). Der Tooltip nennt die Datei. Die Liste **Filter** darüber zeigt nur
die Artikel der Werkstatt, die aus anderen Dateien, die überschriebenen, die ausgeblendeten oder die ausgelaufenen.

**Eigenschaftsfilter** (unter dem Filter): Bedingungen `Name Operator Wert`, durch `;` getrennt, alle erfüllt, wie die
Filter der Artikelverwaltung von EPLAN. `Name` ist eine Eigenschaft des Artikels (`fabricant`, `reference`,
`categorie`, `fixation`, `classe_etim`, `classe_eclass`, `abandonne`, `masque`, `remplacant`) oder eine
technische Eigenschaft (`In`, `Un`, `couleur`…); `Operator` ist `=`, `!=`, `<`, `<=`, `>`, `>=` oder `~` (enthält).
Beispiele: `In>=16` (numerisch, die Einheit wird übergangen), `fabricant=acme;couleur=GY`, `Un~230`, `abandonne=oui`.
Das Kriterium `fonction` («Funktionsschablone» von EPLAN) sucht in der Funktionsschablone des Artikels: Code,
Beschriftung oder Name einer seiner Funktionen (`fonction=contact_no`, `fonction~bobine`, `fonction!=borne`;
Operatoren `=`, `!=`, `~`).

**Filterschema** (unter dem Eigenschaftsfilter): **+** speichert Suche, Herkunftsfilter und Eigenschaftsfilter unter
einem Namen; ein Schema in der Liste wählen stellt sie wieder her; **✕** löscht es. Wie die Filterschemas von EPLAN
werden sie für den Benutzer gespeichert (in seinem Browser), je Profil.

Rechtsklick auf einen Artikel (oder **Umschalt+F10**, Menütaste; **Entf** zum Löschen):

| Befehl | Wirkung |
|---|---|
| **Öffnen** (Doppelklick) | öffnet das Datenblatt zum Bearbeiten |
| **Kopieren** | öffnet das Datenblatt als neuen Artikel, unter einer anderen Bestellnummer zu speichern |
| **Zum Original zurückkehren…** | überschriebener Artikel: entfernt die Überschreibung; die Definition seiner Datei gilt wieder |
| **Wieder einblenden** | ausgeblendeter Artikel: wird wieder zur Auswahl angeboten |
| **Löschen…** / **Ausblenden…** | siehe unten (immer zuletzt, in Rot) |

Dieselben Befehle stehen oben im geöffneten Datenblatt, das auch die Herkunft des Artikels nennt.

**Einen Artikel aus einer anderen Datei ändern.** Öffnen, ändern, speichern. Die Werkstatt fragt nach: Die
Ursprungsdatei bleibt unberührt, der geänderte Artikel wird vollständig in `atelier.yaml` geschrieben (Liste
`surcharges`) und ersetzt das Original beim Laden, überall wo der Artikel verwendet wird. Ändert sich das Original
später (Katalog neu importiert, Datei korrigiert), meldet das Laden es («das Original wurde seit der Überschreibung
geändert»): Überschreibung prüfen oder zum Original zurückkehren.

**Löschen.** Ein Artikel der Werkstatt wird aus `atelier.yaml` entfernt, mit seinem 3D-Modell und seiner Zeichnung.
Ein Artikel aus einer anderen Datei kann dort nicht entfernt werden: Der Befehl heisst **Ausblenden…**; der Artikel
kommt in die Liste `masques` von `atelier.yaml`. Er bleibt geladen, wird aber **nicht mehr angeboten**: weder in der
Artikelsuche noch in «Artikel tauschen» noch in `tableau biblio chercher`. **Wieder einblenden** macht es rückgängig.

**Von einem Projekt verwendeter Artikel.** Vor dem Ausblenden oder Löschen prüft die Werkstatt, ob Projekte ihn
verwenden (Betriebsmittel, Klemme, Brücke, Objekt oder Zubehör des Aufbaus). Wenn ja, nennt sie diese und fragt ein
zweites Mal nach. Die Projekte gehen nicht kaputt: Der Artikel bleibt für sie in der Datenbank, ausgeblendet.

In der Befehlszeile:

```
tableau biblio articles demo --filtre surcharge          # die Liste, mit der Datei jedes Artikels
tableau biblio articles demo --filtre abandonne          # die Auslaufartikel (und ihr Ersatz)
tableau biblio articles demo --propriete "In>=16;fabricant=acme"
tableau --acteur DR biblio masquer demo acme:TB-2.5-PE --confirmer
tableau --acteur DR biblio afficher demo acme:TB-2.5-PE
tableau --acteur DR biblio supprimer demo maison:BP-ESSAI
tableau --acteur DR biblio original demo acme:TB-2.5-GR  # Überschreibung entfernen
```

Das Format dieser beiden Listen beschreibt das Profilformat (`docs/architecture/format-profil.md` im Repository).

### Auslaufartikel und Ersatzartikel {#article-abandonne-et-article-de-remplacement}

Wie der «Auslaufartikel» von EPLAN wird ein nicht mehr lieferbarer Artikel im Register Artikel als **Auslaufartikel**
markiert, mit seinem **Ersatzartikel** (`Hersteller:Typ`), falls es einen gibt. Der Artikel bleibt verwendbar und die
Projekte, die ihn verwenden, ändern sich nicht, aber:

- die Projektprüfung meldet jedes Betriebsmittel, das ihn trägt (Prüfung `appareil.article_abandonne`, Warnung, wie
  die Prüfung 007024 von EPLAN), mit dem Ersatzartikel, wenn er bekannt ist;
- **Artikel tauschen…** (Rechtsklick auf das Betriebsmittel) schlägt den Ersatzartikel vor;
- die Stückliste kennzeichnet ihn (Spalte `abandonne` der Formulare, «ausgelaufen» in `tableau nomenclature`);
- die Prüfung der Bibliothek kontrolliert die Ersatzartikel wie EPLAN (502044 bis 502047): Ersatz unbekannt oder im
  Kreis (Fehler), Ersatz bei einem Artikel, der nicht ausgelaufen ist (Warnung), Auslaufartikel ohne Ersatz
  (Information).

In einer Artikeldatei sind es die Felder `abandonne: true` und `remplacant: Hersteller:Typ`.

## Das Datenblatt ausfüllen {#remplir-la-fiche}

**Register Artikel**: Hersteller (aus der Liste gewählt, oder «Neuer Hersteller…» mit Kürzel und Name),
Bestellnummer, Bezeichnungen auf Französisch, Deutsch und Englisch, Kategorie (die des Profils werden vorgeschlagen;
ihr erstes Segment ergibt den Kennbuchstaben des BMK, siehe [Symbole und Betriebsmittel](04-symboles-et-appareils.md)),
Befestigung (Tragschiene 35, geschraubt, Tür…), Abmessungen, Abstände, Eigenschaften (`In` = `16 A`, `Un` = `230 V AC`…),
Auslaufartikel und Ersatzartikel (siehe oben) und Bemerkungen.

**Register Anschlüsse**: die **Anschlusspunkte** (Bezeichnung und Lage in mm: `x` von links, `y` von der Unterkante der
Front, Tiefe hinter ihr) und die **Funktionsschablone**: für jede Funktion ihre Definition (Klemme, Hauptstrompol,
Kontakt, Spule…) und für jeden logischen Punkt der Definition die Bezeichnung des Anschlusspunkts. Eine Funktion ist die
Hauptfunktion.

**Register Bohrbild**: das Bohrbild des Artikels (Bohrungen, Gewinde, runde oder rechteckige Ausbrüche), in mm von der
unteren linken Ecke des Artikels in Vorderansicht; bei einer Tragschiene oder einem Kabelkanal die Teilung der
Wiederholung.

**Register Zubehör**: Artikel, die mit ihm in die Stückliste kommen (Abschlussplatte, Endhalter…) und beim Platzieren auf
einer Tragschiene vorgeschlagen werden.

«Prüfen» prüft den Artikel wie beim Laden des Profils (Schema, dann Prüfungen der Bibliothek) und zeigt das YAML, das
geschrieben würde, ohne etwas zu schreiben.

## Einen Artikel ohne Datei zeichnen {#dessiner-un-article-sans-fichier}

«Neuer Artikel ▾» bietet unter «Mit einer Vorlage zeichnen» **Fachvorlagen** an; im Register Form wechselt die Liste
«Vorlage» die des geöffneten Artikels. Jede zeichnet das 3D-Modell direkt und schlägt vor, was sie weiss:
Bezeichnungen, Abmessungen, Befestigung, Kategorie, Anschlusspunkte, Funktionen und Bohrbild; alles bleibt im
Datenblatt änderbar. Die vorgeschlagene Bezeichnung folgt den Parametern (Typ des Reiheneinbaugeräts oder des Tasters,
Spannung der Stromversorgung…) in jeder Sprache, ausser einer selbst eingegebenen, die bleibt.

| Vorlage | Parameter |
|---|---|
| Reihenklemme | Breite, Höhe, Tiefe, Anzahl Punkte oben und unten, Farben; Punkte 1 oben, 2 unten, dann die zusätzlichen Leiter (Hilfsfunktion, wie in EPLAN) |
| Reiheneinbaugerät DIN | Anzahl Teilungseinheiten zu 17,5 oder 18 mm, Höhe 85 oder 90, Tiefe, Typ (Leitungsschutzschalter, FI-Schutzschalter, Lastschalter, Schütz, Hilfsblock), Klemmen oben und unten; ein Pol je Teilungseinheit |
| Geschraubtes Gehäuse | Abmessungen, Befestigungslöcher (Ø, Randabstand), Klemmen; Bohrbild der vier Löcher |
| Hutschienen-Netzteil | Abmessungen, Ausgangsspannung und -strom; Klemmen L, N, PE oben, + und − unten (die AC/DC-Stromversorgung des Profils, falls vorhanden, sonst nur + und −) |
| Taster oder Leuchtmelder Ø 22 | Drucktaster, Leuchtmelder oder Not-Halt, Frontring, Kontaktblöcke (13-14, 23-24…); Ausbruch Ø 22,3 in der Tür |
| Kabelverschraubung | M12 bis M63, Gewindelänge; Durchbruch |
| Tragschiene | Länge, Profil 35 × 7,5, 35 × 15 oder 15 × 5,5; wiederholte Befestigungsgewinde |
| Kabelkanal | Länge, Breite, Tiefe, Fingerteilung; nutzbarer Querschnitt für das Routing |
| Gezeichnetes Profil | siehe unten |

Die Abmessungen eines gezeichneten Artikels kommen aus der Zeichnung: Ändern Sie die Parameter im Register Form, nicht
die Masse.

### Gezeichnetes Profil {#profil-dessine}

Für ein Betriebsmittel, das die Vorlagen nicht abdecken, zeichnen Sie sein **Seitenprofil**, das anschliessend über die Breite
extrudiert wird: Die «Stufenform» eines Reiheneinbaugeräts mit der Schienenaussparung auf der Rückseite entsteht aus der
angebotenen Vorlage DIN 43880.

- links die Rückseite (die Schiene ist gestrichelt gezeichnet), rechts die Front; Raster in mm, Fang auf 0,5 mm
  (auf 0,1 mm mit gedrückter Alt-Taste);
- Ziehen verschiebt einen Eckpunkt; ein Klick auf eine Seite fügt einen Eckpunkt ein; ein Doppelklick löscht ihn; die
  Pfeiltasten verschieben ihn um 0,5 mm; seine Koordinaten geben Sie unter der Zeichnung ein;
- jede Seite trägt ihre Länge, das Profil seine Gesamttiefe und Gesamthöhe;
- «DIN-Vorlage», «Rechteck», «Neue Kontur» (Eckpunkte anklicken, dann den ersten, um zu schliessen) und
  «Oben/unten spiegeln»;
- eine Kontur, die sich selbst schneidet, wird abgelehnt, mit Angabe der betroffenen Seiten.

Breite, Farbe, Farbe der Front, ein Kipphebel und die Befestigung werden im Register Form eingestellt.

## Punkte und Bohrungen am Modell setzen {#poser-les-points-et-les-percages-sur-le-modele}

In der 3D-Vorschau: Ziehen dreht die Ansicht, Rechtsklick oder Umschalt + Ziehen verschiebt sie, das Mausrad zoomt;
«Vorne», «Oben», «Seite», «Iso» und «Einpassen» geben die Normansichten. «Bemassung», «Schiene», «Punkte» und
«Bohrungen» blenden die Gesamtmasse, die Tragschiene 35 (und die Montageplatte) hinter dem Betriebsmittel, die benannten
Anschlusspunkte und das Bohrbild (rot, in der Montageebene) ein oder aus.

- «Punkt setzen»: Jeder Klick auf das Modell setzt den im Register Anschlüsse gewählten Anschlusspunkt (oder den
  nächsten), mit Fang auf 0,5 mm; die Klicks folgen aufeinander, <kbd>Esc</kbd> beendet.
- «Bohrung setzen»: Die Ansicht wechselt auf Vorderansicht, das Modell wird durchscheinend; jeder Klick in die
  Montageebene setzt eine Bearbeitung.

## Eine Herstellerdatei importieren {#importer-un-fichier-du-fabricant}

**Neuer Artikel ▾ › Aus einer Herstellerdatei (EDZ, BMEcat)…**, oder die Datei auf dem Fenster ablegen. Formate: EDZ
(EPLAN Data Portal), CADENAS-Paket (das `.zip`, das die EDZ enthält), BMEcat oder XML der Artikelverwaltung von EPLAN.

- Ein **neuer Artikel** öffnet sich mit dem ersten Artikel der Datei: Bezeichnung, Abmessungen, Eigenschaften,
  Anschlusspunkte und Funktionen, falls vorhanden, ein neuer Hersteller inbegriffen. Das Band sagt es:
  «Neuer Artikel aus WAGO.….edz: wago:…».
- **Funktionen einer EDZ**, wie in EPLAN: Die Geräteanschlusspunkte gehen nach ihrer Beschreibung (`L`, `N`, `PE`,
  `DC+`, `DC-`) an die Hauptfunktion; ein Hutschienen-Netzteil wird eine Funktion **AC/DC-Stromversorgung** (Eingang
  L, N, PE, Ausgang + und −). Die übrigen Anschlüsse (`DI+`, `DO-`…) kommen auf eine **Black Box** des Geräts. Ein
  Anschluss heisst wie in EPLAN, mit Gerätestecker: `X1:1`, `X2:1`. Eine Funktion, die das Profil nicht kennt, wird
  ausgelassen, das Band sagt es; die übrigen bleiben.
- Die **Lage der Anschlusspunkte** (Register Anschlüsse) kommt aus dem 3D-Makro der EDZ, wenn es sie enthält; sonst
  setzen Sie sie von Hand.
- Die übrigen Artikel der Datei erscheinen **oben in der Liste**, unter «Artikel aus …»; ein Klick öffnet einen davon.
- Das **3D-Modell wird nicht** aus der Herstellerdatei **übernommen**. Fügen Sie es danach unter **Form › 3D-Modell**
  hinzu. Bei einem CADENAS-Paket nennt der Abschnitt die STEP-Datei des Pakets: Entpacken Sie sie aus dem Zip, dann
  «3D-Datei wählen…».
- Ergänzen Sie das Datenblatt, dann «Im Profil speichern».

Um einen ganzen Katalog auf einmal in eine eigene Datei zu importieren, bleibt die Befehlszeile der Weg:
`tableau biblio importer`.

## Das 3D-Modell eines Artikels hinzufügen {#ajouter-le-modele-3d-d-un-article}

Unter **Form › 3D-Modell**: «3D-Datei wählen…», oder die Datei im gestrichelten Rahmen (oder auf dem Fenster) ablegen.
Formate: STEP (`.stp`, `.step`), glb, STL.

- Der **geöffnete Artikel** übernimmt dieses Modell, anstelle seiner Vorlage oder seiner bisherigen Datei. Das Band sagt
  es: «3D-Modell ‹…› zu acme:… hinzugefügt».
- Seine Abmessungen werden am umschliessenden Quader des Modells gelesen.
- **Drehung (Vierteldrehungen)** richtet das Modell auf: Ein STEP des Herstellers hat seine Achsen oft anders. Die
  Drehung eines schon gespeicherten Modells ändern Sie nur, indem Sie die Datei erneut wählen.
- Ein STEP hat nur eine Vorschau, wenn die OpenCASCADE-Umwandlung auf dem Server installiert ist (Extra `step`, wie
  `tableau biblio step`); ohne sie wird die Datei unverändert behalten, und der Artikel bleibt ein Quader.
- **Modell entfernen** entfernt das Modell: Nach dem Speichern hat der Artikel keines mehr.

Für einen Artikel, den es noch nicht gibt: **Neuer Artikel ▾ › Aus einem 3D-Modell (STEP, glb, STL)…**.

Die Datei wird mit dem Artikel geschrieben, unter `bibliotheque/modeles_3d/atelier/`.

### Betriebsmittel auf Tragschiene: die Tiefe über der Schiene {#appareil-sur-rail-din-la-profondeur-au-dessus-du-rail}

Bei einem Artikel auf Tragschiene (Befestigung «Tragschiene 35» oder «Tragschiene 15») zählt die Tiefe im Datenblatt
**über der Schiene**: von der Vorderkante der Schiene bis zur Front des Betriebsmittels, wie im Datenblatt des Herstellers. Das
Feld heisst dann «Tiefe über der Schiene». Das 3D-Modell eines aufgeschnappten Betriebsmittels hat aber einen Haken, der in das
Schienenprofil greift: Es ist insgesamt tiefer als das Betriebsmittel über der Schiene (zum Beispiel 35 mm gesamt bei 28 mm
über der Schiene).

Beim Import und bei jeder Vierteldrehung sucht die Werkstatt deshalb im Modell seine **Auflagefläche**: die grösste
ebene Fläche, die nach hinten zeigt, in den letzten Millimetern des Modells (die Profiltiefe, 7,5 mm bei einer Schiene
35, 5,5 mm bei einer Schiene 15, plus 3 mm Spielraum), vor der Rückseite. Eine Zeile unter den Abmessungen sagt, was
gewählt wurde:

- Auflagefläche gefunden: Die vorgeschlagene Tiefe reicht von der Front bis zu dieser Fläche; in der Vorschau greift
  der Haken in die eingeblendete Schiene, die auf der Höhe des Hakens liegt;
- keine Auflagefläche (ein Modell mit flacher Rückseite, eine Abschlussplatte, die die Schiene nicht berührt…): Nichts
  wird erzwungen. Die Tiefe des Datenblatts bleibt, wenn es eine hat, sonst gilt die des Modellquaders; prüfen Sie sie
  im Datenblatt des Herstellers.

Breite und Höhe bleiben die des Modellquaders. Die Tiefe bleibt änderbar; eine von Hand eingegebene Tiefe wird nicht
mehr ersetzt (weder bei der Vierteldrehung noch beim Wechsel der Befestigung): Die Werkstatt zeigt den Wert, den sie
vorschlägt, und eine Schaltfläche «… mm übernehmen», um ihn zu übernehmen.

Bei der Prüfung gibt ein Modell, das tiefer als der Artikel ist, keine Warnung, solange es nur um die Profiltiefe nach
hinten übersteht (höchstens 15 mm bei einer Schiene 35, 5,5 mm bei einer Schiene 15, plus eine kleine Toleranz). Die
Kollisionen der 3D-Ansicht werden am Artikel berechnet, der auf der Vorderkante seiner Schiene sitzt: Der Haken zählt
nicht.
