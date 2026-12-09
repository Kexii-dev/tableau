# Symbole und Betriebsmittel {#symboles-et-appareils}

Wie in EPLAN unterscheidet man das **Betriebsmittel** (das Relais `-K1`, mit seinem Artikel) und seine **Funktionen** (die
Spule, die Kontakte). Jede Funktion wird durch ein **Symbol** auf einer Seite dargestellt. Ein Betriebsmittel kann also
auf mehreren Seiten erscheinen; die Querverweise verbinden seine Symbole (siehe [Querverweise](08-renvois-croises.md)).

## Ein Betriebsmittel anlegen {#creer-un-appareil}

**Einfügen › Neues Betriebsmittel…**:

- **Artikel**: Geben Sie eine Artikelnummer, eine Bezeichnung oder einen Hersteller ein; die Liste schlägt die Artikel
  des Katalogs vor. Die Artikelnummer allein (`MCB-C10-1P` für `volta:MCB-C10-1P`) genügt, wenn nur ein Hersteller sie
  führt; sonst listet die Meldung die möglichen Codes auf.
- **Struktur**: zum Beispiel `=A1+S01`.
- **BMK**: Lassen Sie das Feld leer, das nächste freie wird vorgeschlagen (`-K2`).
- **Bezeichnung**: der Funktionstext («Pumpe 1»).

Das Betriebsmittel erhält die Funktionen seines Artikels: Ein Relais hat eine Spule und Kontakte, ein
Leitungsschutzschalter seine Pole, eine SPS ihre Ein- und Ausgänge.

## Ein Symbol platzieren {#poser-un-symbole}

1. Öffnen Sie die Registerkarte **Navigatoren** im linken Bereich: Jedes Betriebsmittel zeigt dort seine Funktionen. Eine
   platzierte Funktion zeigt die Seiten, auf denen sie steht (`/2`, `/4`): Ein Klick führt dorthin.
2. Klicken Sie auf eine nicht platzierte Funktion. Gibt es mehrere mögliche Symbole (oder ein Symbolmakro), lässt Sie
   das Fenster «Symbolauswahl» wählen.
3. Klicken Sie auf die Seite, um das Symbol zu platzieren. Vor dem Klick: <kbd>Tab</kbd> wechselt die Variante (A bis H),
   <kbd>R</kbd> dreht, <kbd>M</kbd> spiegelt, <kbd>Esc</kbd> bricht ab.

Sie können eine Funktion auch aus dem Navigator auf die Seite **ziehen**. Eine Funktion ohne Symbol wird als
**Black Box** platziert.

Anschlusspunkte, die sich auf derselben Linie gegenüberstehen, verbinden sich von selbst (siehe
[Verbindungen](05-liaisons-et-potentiels.md)).

### Hilfslinien zum Ausrichten {#reperes-d-alignement}

Während das Symbol dem Mauszeiger folgt, trägt jeder seiner Anschlusspunkte einen kleinen Kreis, und eine **gestrichelte
Linie** verbindet ihn mit dem fluchtenden Punkt der Seite (gleiche Zeile oder gleiche Spalte) in der Richtung, in die
seine Verbindung abgeht: Anschluss eines anderen Symbols, Winkel oder T, Unterbrechungspunkt, Klemme, Anschluss einer
Black Box, Potenzial, Ende einer Verbindungslinie.

- **Grün**: Die beiden Punkte stehen sich gegenüber und nichts trennt sie, sie **verbinden sich** beim Klick.
- **Rosa**: blosse Ausrichtung (der Zielpunkt zeigt nicht zum Symbol, oder ein anderer Punkt liegt dazwischen).
- Keine Linie: Der Punkt fluchtet mit nichts. Ein um 2,5 mm versetzter Punkt verbindet sich nicht.

Ganz nahe an einer Flucht (wenige Pixel, weniger als eine halbe Rasterweite) **rastet** das Symbol dort ein: nützlich
bei einem Raster von 5 oder 10 mm. Sonst folgt es dem Raster. <kbd>Alt</kbd> gedrückt: nur Raster, ohne Hilfslinien
und Fangen (<kbd>Alt</kbd> + Klick platziert trotzdem). Die Hilfslinien gelten auch für ein Makro, einen Winkel, ein T,
einen Doppelabzweig und einen Unterbrechungspunkt, die platziert werden.

![Betriebsmittel-Navigator und Schaltplanseite](images/schema.jpg)

## Zuerst das Symbol platzieren {#poser-un-symbole-d-abord}

Wie in EPLAN kann man auch vom **Symbol** ausgehen: Betriebsmittel und Funktion entstehen beim Platzieren.

1. **Einfügen › Symbol…** (oder **Einfügen › Einfügezentrum…**) öffnet die Registerkarte **Einfügen** im linken
   Fenster: das Einfügezentrum listet die **Symbole** der Bibliothek des Seitentyps, die **Artikel** und die
   **Makros**, mit Suche, Filter nach Kategorie (Funktionsdefinition, Artikelkategorie, Makrotyp) und Ihren
   **Favoriten** (der Stern ☆ vor jeder Zeile).
2. Ein Symbol anklicken, dann die Seite. Vor dem Klick: <kbd>Tab</kbd>, <kbd>R</kbd> und <kbd>M</kbd> ändern die
   Variante, wie bei einer Funktion.
3. Das Fenster **Eigenschaften** öffnet sich mit dem von der Nummerierung **vorgeschlagenen BMK**: der Kennbuchstabe
   der Funktionsdefinition des Symbols (eine Spule: `K`), dann die nächste freie Nummer in der Struktur der Seite
   (`=A1+S01-K3`). Bei Bedarf ändern und den Funktionstext eingeben; **OK** platziert das Symbol.
4. Das Werkzeug bleibt aktiv: **jeder Klick platziert dasselbe Symbol mit dem nächsten BMK** (`-K4`, `-K5`…).
   <kbd>Esc</kbd> beendet.

Ein **bereits bestehendes BMK** fügt das Symbol diesem Betriebsmittel hinzu: ein mit `-K1` platzierter Kontakt wird
ein Kontakt von `-K1` (die noch freie Funktion seines Artikels, falls vorhanden, sonst eine Hilfsfunktion). Ein im
Einfügezentrum gewählter **Artikel** erzeugt das Betriebsmittel mit diesem Artikel und platziert seine Hauptfunktion;
ein **Makro** wird wie aus der Registerkarte **Makros** eingefügt.

Betriebsmittel, Funktion und Symbol sind ein einziger Vorgang: **Bearbeiten › Rückgängig** entfernt sie zusammen.
Weiss das Profil nicht, welchen Kennbuchstaben die Definition erhält, ist das BMK einzugeben. In der Befehlszeile:
`tableau symbole placer demo P1 21 100 50 --symbole bobine --texte "Pumpe 1"` (ohne BMK: vorgeschlagen).

Eine Zeile des Einfügezentrums lässt sich auch auf die Seite **ziehen**: das Symbol (oder der Artikel) wird unter
dem Mauszeiger platziert, das Fenster Eigenschaften öffnet sich, danach bleibt das Werkzeug aktiv wie nach einem Klick.
<kbd>Eingabe</kbd> auf einer Zeile wirkt wie ein Klick. Der Eintrag **Alle** der Auswahl «Anzeigen» sucht gleichzeitig in
Symbolen, Artikeln und Makros.

Die Suche kennt die **Operatoren** des Einfügezentrums von EPLAN (Gross-/Kleinschreibung und Akzente egal):

- `relais 24`: Zeilen mit «relais» **und** «24»;
- `bobine | voyant`: «bobine» **oder** «voyant»;
- `relais -48`: «relais» **ohne** «48»;
- `RL-*-1W`, `RL-2?-1W`: Platzhalter, `*` beliebig viele Zeichen, `?` ein Zeichen;
- `"contact"`: genauer Begriff («contact NO», nicht «contacteur»).

## Ein platziertes Symbol ändern {#modifier-un-symbole-pose}

Klicken Sie das Symbol mit dem Auswahlwerkzeug (<kbd>S</kbd>) an:

- ziehen: es verschieben (am Raster gefangen), mit denselben [Hilfslinien](#reperes-d-alignement) und demselben Fangen
  wie beim Platzieren (<kbd>Alt</kbd> beim Ziehen: nur Raster); eine Auswahl mehrerer Objekte wird als Block gezogen,
  mit den Hilfslinien aller ihrer Punkte;
- <kbd>R</kbd> drehen, <kbd>M</kbd> spiegeln, <kbd>Tab</kbd> nächste Variante (<kbd>Umschalt+Tab</kbd> die vorherige);
- <kbd>Entf</kbd> es löschen (die Funktion bleibt im Betriebsmittel, nicht platziert);
- <kbd>Umschalt</kbd> + Klick fügt ein Objekt zur Auswahl hinzu oder entfernt es; ein im leeren Bereich aufgezogenes
  Rechteck wählt mehrere Objekte aus.

Der Rechtsklick auf das Symbol bietet den Rest:

- «Eigenschaften…»: der Bereich Eigenschaften (BMK, Typ, Artikel, Querverweise);
- «Betriebsmitteleigenschaften…»: Bezeichnung, Struktur, freie Eigenschaften, Artikel;
- «Kennzeichen umbenennen…» (<kbd>F2</kbd>): abgelehnt, wenn das BMK bereits vergeben ist; die Schaltfläche «Neues
  BMK ermitteln» des Felds (Strg+N in EPLAN, im Browser reserviert) setzt den nächsten freien Zähler seines
  Kennbuchstabens in seiner Struktur ein (`-K1` → `-K4`, wenn `-K2` und `-K3` bestehen); Befehlszeile
  `tableau appareil nouveau-repere demo P1 -- -K1` (`--renommer` wendet es an);
- «Artikel tauschen…»;
- «Symbol tauschen…»: ein anderes Symbol derselben Funktion (wie «Symbol austauschen» in EPLAN);
- «Variante»: A bis H, je nachdem, was das Symbol zulässt;
- «Gehe zu»: die anderen Symbole desselben Betriebsmittels, sein Aufbau, der Navigator;
- «Darstellungsart grafisch»: eine reine Zeichnung, ausgewertet wie eine externe Darstellung (ausserhalb von
  Verbindungsliste, Prüfungen und Stückliste); der Navigator markiert sie mit «graf.». Befehlszeile:
  `tableau appareil representation demo P1 -- -K1 graphique` (oder `normale`, `externe`);
- «Darstellungsart extern»: Die Funktion fällt aus der Verbindungsliste, den Prüfungen und der Stückliste heraus (ein
  nur zur Information gezeichnetes Betriebsmittel, wie in EPLAN);
- «Eigenschaftsanordnung…»: Artikelnummer geschrieben oder nicht, vertikaler Text (von unten nach oben gelesen), jeweils
  «wie im Standard», ja oder nein; «Texte an ihre Standardposition zurücksetzen» hebt eine Verschiebung auf;
- «Texte verschieben»: siehe unten.

## Beim Symbol angezeigte Eigenschaften {#proprietes-ecrites-pres-du-symbole}

Wie die Registerkarte «Anzeige» von EPLAN wählt «Eigenschaftsanordnung…» (Rechtsklick auf ein Symbol), welche
Eigenschaften der Funktion beim Symbol geschrieben werden, und in welcher Reihenfolge:

- BMK, SPS-Adresse und symbolische Adresse, Artikelnummer, Querverweise (die Voreinstellung);
- Funktionstext (in der Projektsprache; ohne eigenen Text übernimmt die Hauptfunktion den des Betriebsmittels);
- technische Kenngrössen (die Eigenschaft `technique` der Funktion, sonst des Betriebsmittels);
- Anschlussbezeichnungen (`A1 A2`);
- jede freie Eigenschaft der Funktion oder des Betriebsmittels, mit ihrem Wert in der Liste;
- die **Blockeigenschaften** des Standards («Block …» in der Liste), wie in EPLAN: mehrere Eigenschaften zusammen auf
  einer Zeile formatiert (etwa «24VDC / IP54»: Steuerspannung und Schutzart). Sie werden im Profil definiert.

Kreuzen Sie die anzuzeigenden Eigenschaften an und ordnen Sie sie mit ↑ ↓ (oder <kbd>Alt</kbd> + Pfeil). Ist
«Eigenschaften aus dem Standard» angekreuzt und die Liste unverändert, folgt das Symbol dem Standard und auch dessen
späteren Änderungen. Eine leere Eigenschaft schreibt nichts; ein mehrzeiliger Text (Zeilenumbruch oder `¶`) schreibt
mehrere Zeilen.

Die Eigenschaften bilden einen Block: «Position des Blocks» setzt ihn rechts vom Symbol (Voreinstellung), links,
oberhalb oder unterhalb; «Ausrichtung der Zeilen» richtet die Zeilen links, zentriert oder rechts aus. PDF und DXF
übernehmen den Block so, wie er am Bildschirm steht. Die Voreinstellung kommt aus dem Standard
(`affichage.proprietes`, `affichage.position`, `affichage.alignement`); eine Black Box folgt immer dem Standard.

## Überlappende Texte {#textes-qui-se-chevauchent}

BMK, Artikel und Querverweise eines Symbols werden rechts davon geschrieben. Wenn die Symbole eng stehen, können sich
diese Texte überlappen oder über eine Linie laufen (eine Verbindung, das Nachbarsymbol): Die Prüfung
«Überlappende Texte» meldet sie (siehe [Prüfungen](11-controles.md)).

**Bearbeiten › Texte verschieben** ordnet sie automatisch neu an, so wie man in EPLAN die Eigenschaftsanordnung
verschiebt: Für jedes Symbol im Konflikt probiert tableau Plätze um das Symbol herum aus (rechts, nach unten oder oben
gleitend, links, darüber, darunter; bei einer Klemme vertikal geschrieben) und behält den nächstgelegenen, der nichts
mehr berührt. Ohne Auswahl wird die ganze Seite bearbeitet; mit einer Auswahl nur die gewählten Symbole. Man findet
den Befehl auch im Rechtsklick auf ein Symbol, eine Auswahl, die leere Seite oder eine Seite im Baum. Es ist ein
einziger Vorgang: <kbd>Strg+Z</kbd> setzt alle Texte auf einmal zurück. Ein Text, für den kein Platz frei wird, bleibt
wo er ist; die Zahl der verbleibenden Konflikte erscheint in der Statusleiste.

## Kennzeichen zweier Betriebsmittel tauschen {#echanger-les-reperes-de-deux-appareils}

Wie «BMK tauschen» in EPLAN: **zwei Betriebsmittel** im Navigator wählen (<kbd>Strg</kbd> + Klick) oder zwei Symbole
zweier Betriebsmittel auf der Seite (<kbd>Umschalt</kbd> + Klick), dann Rechtsklick › «BMK tauschen». Jedes erhält das
**vollständige Kennzeichen** des anderen (Struktur inbegriffen), ohne Umweg über ein provisorisches Kennzeichen.
Untergeordnete Kennzeichen folgen ihrem Betriebsmittel (`-K1-X1` wird `-K2-X1`); beide Kennzeichen gelten danach als
«manuell vergeben», die Nummerierung macht den Tausch also nicht rückgängig. Ein einziger Schritt: **Bearbeiten ›
Rückgängig** macht ihn rückgängig. Ein in eine Black Box geschachteltes Betriebsmittel wird nicht getauscht.
Befehlszeile: `tableau appareil echanger demo P1 -- -K1 -K2`.

## Eine nicht platzierte Funktion hinzufügen {#ajouter-une-fonction-non-placee}

Rechtsklick auf ein Betriebsmittel im Navigator › «Neue Funktion…» («Neu» des Navigators in EPLAN): die
**Funktionsdefinition** wählen (Schliesser, Meldeleuchte, Pol…), dazu optional Name und Bezeichnung. Die Funktion
kommt **ohne Symbol** zum Betriebsmittel; danach wie die anderen platzieren (ziehen, «Auf der Seite platzieren»). Sie
ist Hauptfunktion, wenn ihre Definition es ist und das Betriebsmittel noch keine hat, sonst Hilfsfunktion. Klemmen,
Adern und Stifte haben ihren eigenen Befehl. Befehlszeile: `tableau appareil fonction demo P1 --designation 2 -- -K1 contact_no`.

## Geräteauswahl {#selection-d-appareils}

Rechtsklick auf ein Betriebsmittel (Navigator oder Symbol) › «Geräteauswahl…»: die **Artikel, die zu den vorhandenen
Funktionen passen**, die nächsten zuerst:

- «gleiche Funktionen»: die Funktionsschablone des Artikels hat genau diese Definitionen;
- «+n freie Funktion(en)»: sie hat alle und weitere, später zu platzieren;
- «gleiche Gruppe»: sonst gleiche Funktionsarten (ein anderer Schliesser).

Der gewählte Artikel wird wie mit «Artikel ändern…» zugewiesen. In der Artikelverwaltung ausgeblendete Artikel werden
nicht angeboten. Befehlszeile: `tableau appareil selection demo P1 -- -K1`.

## Betriebsmittel nummerieren {#numeroter-les-reperes}

**Projekt › Betriebsmittel nummerieren…** vergibt BMK an die Betriebsmittel nach der Regel des Profils (pro Seite, pro
Struktur oder in Lesereihenfolge). Wählen Sie die Seiten (leer: das ganze Projekt) und den Modus:

- «nur zu vergebende BMK, ausserhalb der Syntax oder doppelt»;
- «alle BMK (ausser manuell gesetzten)».

Eine Vorschau zeigt jede Änderung (`-K? → -K3`), bevor sie angewendet wird. Im Navigator nummeriert der Rechtsklick auf
einige Betriebsmittel nur diese.

## Mehrere Betriebsmittel gleichzeitig ändern {#modifier-plusieurs-appareils-a-la-fois}

Im Betriebsmittel-Navigator, Ansicht **Liste**: Wählen Sie Zeilen aus (<kbd>Strg</kbd> + Klick),
dann **Bearbeiten › Massenbearbeitung…**. Jedes Feld zeigt den gemeinsamen Wert oder «Verschiedene Werte»; nur die
markierten Felder werden geschrieben, in alle Zeilen.

## Kopieren, einfügen, duplizieren {#copier-coller-dupliquer}

<kbd>Strg+C</kbd> und dann <kbd>Strg+V</kbd> fügt am Mauszeiger ein, <kbd>Strg+D</kbd> dupliziert an Ort und Stelle,
<kbd>Strg+X</kbd> schneidet aus. Man kopiert zwischen Seiten und zwischen Projekten desselben Profils. Was aus den BMK
der eingefügten Betriebsmittel wird, stellen Sie unter **Bearbeiten › Einfügemodus…** ein:

- «Nicht verändern»: das BMK bleibt;
- «Nummerieren»: das erste freie BMK (`-F1` wird zu `-F23`);
- «Nummerieren mit Merker »?«»: `-F1` wird zu `-?F23`, später nachzubearbeiten.

## Black Box und BMK-Übernahme {#boite-noire-et-reprise-du-repere}

- **Einfügen › Black Box** (<kbd>B</kbd>): eine Box frei wählbarer Grösse für ein Betriebsmittel ohne Symbol. Einmal
  platziert: <kbd>D</kbd> ihre Grösse, <kbd>N</kbd> ein neuer Anschlusspunkt, <kbd>S</kbd> ein Symbol in der Box.
- **Einfügen › BMK-Übernahme** (<kbd>H</kbd>): Ein Symbol ohne BMK übernimmt das des Symbols links davon oder das der
  Black Box, die es umgibt.

## SPS {#automates}

Eine SPS-Karte ist ein Betriebsmittel (`-A1`). Rechtsklick auf das Betriebsmittel im Navigator › «Karte öffnen»:
die Liste ihrer Anschlüsse mit Adresse, symbolischer Adresse und Funktionstext. «Adressieren» vergibt die Adressen
fortlaufend, «Station» stellt CPU, Baugruppenträger und Steckplatz ein, «Übersicht…» setzt die Übersicht der Karte
auf eine Seite. Die Busports werden im Bus-Navigator verbunden.

**SPS-Navigator** (Fenster › Navigatoren, oder Projekt › SPS): alle SPS-Anschlüsse des Projekts, aller Karten und
aller CPUs, mit Station, CPU, Baugruppenträger, Steckplatz, Adresse, symbolischer Adresse, Funktionstext, Kanal und
Verbindung. Sortieren nach Karte, Adresse, Kanal oder Baugruppenträger ergibt die Ansichten des SPS-Navigators von
EPLAN; Doppelklick auf einen Anschluss, um Adresse, symbolische Adresse, Text oder Kanal einzugeben. Auf der Auswahl:

- **Automatische symbolische Adressen**: von jedem Anschluss aus verfolgt tableau die Verbindungen über Klemmen und
  Stecker bis zum angeschlossenen Sensor oder Aktor und macht daraus die symbolische Adresse. Das Format nimmt
  `{nom}` (`B1`, Vorgabe), `{identifiant}` (`-B1`), `{repere}`, `{point}`, `{adresse}`, `{carte}`; Sonderzeichen werden
  zu `_`. Eine schon eingegebene symbolische Adresse bleibt (ausser «Ersetzen»), ein Duplikat in der Station wird
  gemeldet und nicht geschrieben.
- **SPS-Ein-/Ausgänge verschieben**: symbolische Adresse, Funktionstext und die Darstellungen im Schaltplan gehen auf
  einen anderen Anschluss gleichen Signaltyps über (zwei gewählte Anschlüsse werden getauscht); Adresse und Kanal
  bleiben am physischen Anschluss, die Übersicht behält die Karte. «Ganzer Kanal» verschiebt alle Anschlüsse eines
  Kanals in einen gleich aufgebauten Kanal. Ein im SPS-Kasten dargestellter Anschluss wechselt nicht die Karte
  (einzeln über sein Symbol darstellen).

**Zum Löschen markiert** (wie EPLAN): der AutomationML-Import löscht nichts; eine Karte oder ein Anschluss des
Projekts, der in der Datei fehlt, wird markiert. Der SPS-Navigator streicht ihn durch (Spalte «Zum Löschen markiert»),
die Zuordnungsliste zeigt ihn an und die Prüfung `automate.a_supprimer` meldet ihn. Löschen Sie ihn, oder Rechtsklick ›
**Behalten (Markierung entfernen)**; ein Import, der ihn wieder enthält, entfernt die Markierung. In der
Kommandozeile: `tableau automate point … -A1:Q1 --a-supprimer non` (`automate regler … --a-supprimer` für eine Karte).

**Zuordnungsliste** (Projekt › SPS): «Zuordnungsliste exportieren» schreibt die Liste für das SPS-Programm als SDF,
SEQ oder ASC (STEP 7) oder als CSV; «Zuordnungsliste importieren» liest diese Formate und gleicht jede Zeile über ihre
Adresse mit einem Anschluss ab (Bericht angewendet / ignoriert / Konflikt vor dem Schreiben). Exportieren, im
SPS-Programm ergänzen und wieder importieren synchronisiert symbolische Adressen und Texte. In den
Auswertungsformularen liefert die Sammlung `appareils` für jedes Betriebsmittel den angeschlossenen SPS-Anschluss
(`point_automate`, `adresse_automate`, `mnemonique_automate`, `texte_automate`).

## Ein Betriebsmittel löschen {#supprimer-un-appareil}

<kbd>Entf</kbd> auf einem Symbol löscht nur dieses Symbol. Um das ganze Betriebsmittel mit allen seinen Symbolen zu
löschen: Rechtsklick auf das Betriebsmittel im Navigator › «Löschen…».

## Symboleditor {#editeur-de-symboles}

Ein Symbol der Bibliothek zeichnen Sie im Editor, ohne SVG oder YAML zu schreiben, wie im Symboleditor von EPLAN. Er
öffnet sich über **Extras › Symboleditor…**, mit oder ohne geöffnetes Projekt (ohne Projekt: das erste Profil der
Datenbank). Das Fenster hat drei Spalten:

- links die **Symbolbibliothek** des Profils (Suche nach Code oder Name): ein Klick öffnet das Symbol, der Rechtsklick
  bietet an, es zu öffnen, unter neuem Code zu kopieren, zu löschen oder zum Original zurückzukehren;
- in der Mitte die **Zeichnung** auf dem Raster des Symbols (Standard 2,5 mm): das Kreuz markiert den Einfügepunkt
  (0 ; 0), der gestrichelte Rahmen ist der Symbolrahmen, die Anschlüsse sind grün mit ihrer Richtung;
- rechts die **Eigenschaften**: die der Auswahl, die angezeigte **Variante**, dann die des Symbols (Code,
  Funktionsdefinition, Name in jeder Sprache des Profils, Referenz IEC 60617, Darstellung, Raster, zulässige
  Varianten A bis H, Rahmen) und die Tabelle der Anschlusspunkte.

**Zeichnen.** Die Werkzeuge stehen in der Symbolleiste und im Menü Einfügen des Fensters, jedes mit seiner Taste:
Linie (G), Rechteck (U), Kreis (C), Ellipse (E), Kreisbogen (A), Polylinie (Y), freie Kurve (B), Text (T) und
Anschlusspunkt (P); S kehrt zur Auswahl zurück. Linie, Rechteck, Kreis und Ellipse (ihr Mittelpunkt, dann eine Ecke
des umschliessenden Rechtecks) entstehen mit zwei Klicks oder durch Ziehen; ein Bogen mit drei Klicks (Mittelpunkt,
Anfang, Ende, im Uhrzeigersinn); eine Polylinie Punkt für Punkt, beendet mit Doppelklick oder Enter, geschlossen
durch einen Klick auf den ersten Punkt. Eine **freie Kurve** entsteht ebenso, Stützpunkt für Stützpunkt: der Editor
macht daraus eine glatte Bézierkurve, deren Griffe danach die Form einstellen. Die Punkte rasten auf einem Bruchteil des Rasters ein, wählbar in
der Statusleiste. Das Mausrad zoomt; die mittlere Taste, oder Alt beim Ziehen, verschiebt die Ansicht.

**Ändern.** Ein Klick markiert, Umschalt + Klick fügt hinzu, Ziehen im Leeren zieht einen Rahmen auf. Die Auswahl
lässt sich mit der Maus oder den Pfeiltasten verschieben, kopieren, duplizieren und löschen (<kbd>Entf</kbd>); die
Griffe einer einzelnen Form ändern ihre Punkte, und ihre Masse geben Sie rechts ein (Linie durchgezogen, gestrichelt,
gepunktet oder strichpunktiert; gefüllt oder leer). Eine freie Kurve zeigt zwei Arten von Griffen: runde, ihre
Stützpunkte (die ihre Kontrollpunkte mitnehmen); eckige, ihre Kontrollpunkte, gestrichelt mit dem Punkt verbunden,
den sie ausrichten. <kbd>Strg+Z</kbd> macht jede Änderung rückgängig und <kbd>Strg+Y</kbd> stellt sie wieder her,
Eigenschaften eingeschlossen. Die Statusleiste zeigt «Geändert», solange das Symbol vom gespeicherten Stand abweicht:
Rückgängig bis zum gespeicherten Stand setzt sie wieder auf «Gespeichert». Der Rechtsklick öffnet das Menü des
Objekts. Ellipsen und Bézierpfade eines bestehenden Symbols (von Hand geschrieben, importiert) öffnen sich als
änderbare Formen. Ein Element, das der Editor nicht neu zeichnen kann (Gruppe, Transformation, mehrteiliger Pfad oder
Pfad mit Bögen und Kurven gemischt), bleibt unverändert: es lässt sich verschieben und löschen.

**Varianten.** Ein Symbol wird in acht Varianten platziert, wie in EPLAN: A bis D um 0, 90, 180 und 270° gedreht, E
bis H dieselben gespiegelt; die Kästchen «Zulässige Varianten» legen fest, welche. Die Liste «Angezeigte Variante»
rechts (oder das Menü **Variante**) wählt, welche Sie sehen:

- **A** ist die Grundgrafik, die Sie zeichnen;
- eine andere Variante zeigt standardmässig die **gedrehte und gespiegelte Grundgrafik**, nur lesbar (abgeblendet): so
  zeigt sie die Seite. «Eigene Grafik anlegen» macht daraus eine eigene Grafik, die Sie frei nachbearbeiten (ein Text
  wieder aufrecht, ein Detail verschoben); «Eigene Grafik entfernen» kehrt zur transformierten Grundgrafik zurück;
- die Anschlusspunkte bleiben jene der Variante A: auf einer anderen Variante werden sie an ihrem ausgerichteten Platz
  gezeigt und lassen sich weder setzen noch verschieben;
- der **Transformationspunkt** einer Variante (x ; y ab dem Einfügepunkt) ist der Punkt, der an seinem Platz bleibt,
  wenn ein platziertes Symbol diese Variante annimmt; eine Raute markiert ihn in der Grafik;
- **Kontaktspiegel** ist die kleine Grafik des Kontakts (Rahmen 2,5 mm hoch), die vor seinen Bezeichnungen im
  Kontaktspiegel einer Spule steht; «Eigene Grafik anlegen» beginnt eine.

Eine zulässige Variante abzuwählen entfernt ihre eigene Grafik und ihren Transformationspunkt (Strg+Z bringt sie
zurück).

**Anschlusspunkte.** Das Werkzeug P setzt einen Anschluss auf das Raster; er erhält den ersten noch freien logischen
Punkt der Funktionsdefinition und die Richtung der Seite der Zeichnung, auf der er liegt. Name, Position, Richtung
(oben, unten, links, rechts: die Seite, von der die Verbindung kommt) und logischer Punkt lassen sich rechts oder per
Rechtsklick ändern. Über seine Anschlüsse verbindet sich das platzierte Symbol mit den anderen.

**Speichern.** «Prüfen» kontrolliert das Symbol wie beim Laden der Bibliothek und zeigt das YAML, das geschrieben
wird. «Im Profil speichern» schreibt es in `bibliotheque/symboles/editeur.yaml` des Profils und lädt die Bibliothek
neu: das Symbol lässt sich sofort platzieren, und die Seiten, die es verwenden, folgen. Ein Symbol, das in einer
anderen Datei des Profils definiert ist, wird nie überschrieben: nach Bestätigung **ersetzt** es die Fassung des
Editors (Kennzeichen «ersetzt» in der Liste), und «Zum Original zurückkehren…» entfernt sie. Das Löschen eines in
Projekten platzierten Symbols verlangt eine Bestätigung. Ohne das Recht, die Bibliothek zu schreiben, oder bei einem
schreibgeschützten Profil öffnet sich der Editor nur lesend.

Die Referenz IEC 60617 ist nur eine Nummer: das Symbol zeichnen Sie selbst, die normative Zeichnung wird nicht
mitgeliefert. Aktuelle Grenze: in der eigenen Grafik einer gedrehten Variante behält ein Text seine Leserichtung (auf
der Seite, ohne eigene Grafik, dreht er sich mit dem Symbol).
