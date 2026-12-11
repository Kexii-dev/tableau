# Klemmen, Kabel und Stecker {#bornes-cables-et-fiches}

## Klemmleisten und Klemmen {#borniers-et-bornes}

Wie in EPLAN ist eine Klemmleiste ein Betriebsmittel (`-X1`) und jede Klemme eine ihrer Funktionen, bezeichnet durch
ihre Nummer: `-X1:1`, `-X1:2`… Eine Klemme wird wie jedes andere Symbol aus dem Betriebsmittelnavigator platziert.

- **Klemmen erzeugen**: im Navigator die Schaltfläche «+ Klemmen» einer Klemmleiste (oder Rechtsklick › «Klemmen
  hinzufügen…»); wählen Sie den Klemmenartikel und die Anzahl. Eine Klemmleiste, die noch nicht existiert, wird mit
  **Einfügen › Neues Betriebsmittel…** und einem Klemmenartikel erzeugt.
- **Klemmleiste öffnen**: die Schaltfläche «Klemmleiste» im Navigator oder Rechtsklick › «Klemmleiste öffnen».
- **Klemme löschen** (oder einen mit «+ Pins» hinzugefügten Pin): Rechtsklick auf die Klemme, im Navigator oder im
  Klemmleistenfenster › «Klemme löschen…»; sie wird vollständig entfernt (alle Etagen) mit ihren Symbolen und Brücken,
  Strg+Z stellt sie wieder her. Was aus dem Artikel des Betriebsmittels stammt (Spule, Pins eines Steckers aus einem
  Artikel), bleibt.

![Die Klemmleiste -X1](images/bornier.jpg)

Das Klemmleistenfenster zeigt die Klemmen der Reihe nach, mit ihrem Artikel, der externen und der internen Seite, dem
Potenzial und den Brücken. In jeder Zeile:

- «Reserve» kennzeichnet eine Reserveklemme;
- «Brücke ↓» brückt die Klemme mit der nächsten;
- ↑ und ↓ verschieben die Klemme innerhalb der Klemmleiste.

Oben: «Nummerieren» nummeriert die Klemmen in ihrer Reihenfolge neu; «Artikel der markierten Klemmen» und
«Eigenschaften der markierten Klemmen» ändern mehrere Klemmen auf einmal. Der Rechtsklick auf eine Klemme bietet
ausserdem «Hauptklemme» (für eine Etagenklemme), «Reserveklemme», «Nach oben», «Nach unten».

Klemmen mit mehreren Etagen stammen aus ihrem Artikel: Jede Etage ist eine Funktion, die Hauptetage trägt den
Artikel.

### Reihe, Kategorien und Nummerierung {#rangee-categories-et-numerotation}

Wie der Klemmleisteneditor von EPLAN verwaltet das Klemmleistenfenster auch:

- **Aneinanderreihbares Zubehör** (Abschlussplatte, Endklammer, Trennplatte): «Zubehör…» oben oder Rechtsklick auf
  eine Klemme › «Zubehör hinzufügen…» setzt das Zubehör vor oder nach jede markierte Klemme. Es erscheint als graue
  Zeile in der Reihe, folgt seiner Klemme beim Verschieben und zählt in der Stückliste und im Klemmenplan. Rechtsklick
  auf die Zeile › «An andere Klemme anhängen…» oder «Zubehör entfernen». Der Artikel muss ein Zubehör sein
  (Kategorie `accessoire/…`). Eine steckbare oder geschraubte Brücke führt weder über ein Zubehör noch auf eine
  Schutzleiterklemme: Setzen Sie eine Drahtbrücke.
- **Innen / aussen vertauschen**: «Innen/aussen vertauschen» (oder Rechtsklick) tauscht die beiden Seiten der
  markierten Klemmen (⇄ in der Spalte «Kategorie»).
- **Klemmenkategorie** (Durchgang, Trennklemme, Schaltklemme, Diode, Sicherung, Schutzleiter, Neutralleiter…):
  «Eigenschaften der markierten Klemmen». Ohne Wahl stammt sie aus dem Artikel. Eine **Trennklemme** kann
  **geöffnet** werden (Rechtsklick › «Klemme geöffnet»): Das Potenzial geht nicht mehr von einer Seite zur anderen.
  Die **Schaltsperre** verhindert das Öffnen oder Schliessen.
- **Brücken**: steckbar, geschraubt (Sattelbrücke), Draht, allgemein oder **Schaltbrücke**; eine Schaltbrücke wird
  mit ihrer Schaltfläche ⇌ / ⊘ geöffnet und geschlossen.
- **Automatisch erzeugte Brücke**, wie in EPLAN: Eine im Schaltplan gezeichnete (oder per Autoconnecting entstandene)
  Verbindung zwischen zwei Klemmen derselben Klemmleiste auf derselben Etage ist kein zu verdrahtender Draht.
  **Benachbarte** Klemmen in der Reihe (ohne Zubehör dazwischen), beide sattelbrückenfähig → **Sattelbrücke**; sonst →
  **Drahtbrücke**; zwei Klemmen **PE oder PEN** (Potenzialtyp) → **direkte Verbindung**, ohne Draht und ohne Brücke.
  Diese Brücken erscheinen in der Spalte «Brücken» (Vermerk «automatisch», ohne Löschschaltfläche: löschen Sie die
  Verbindung im Schaltplan) und im Klemmenplan; sie stehen weder in der Liste der verlegten Drähte noch auf Etiketten
  (ausser der Drahtbrücke, die ein Draht ist), und die Verbindungsnummerierung überspringt sie, solange der Standard
  Brücken ausschliesst (`exclure_types`). Jede Klemme ist sattelbrückenfähig ausser einer Schutzleiterklemme; für das
  Gegenteil geben Sie ihr die Eigenschaft `pont_etrier` = `non` («Eigenschaften der markierten Klemmen» › freie
  Eigenschaften) oder ihrem Artikel das Attribut `pont_etrier`. Die Regel wird bei jeder Berechnung neu angewendet:
  bestehende Projekte werden ohne Migration umgestellt. Eine Verbindung, die eine Kabelader oder eine Sammelschiene
  trägt, bleibt, was sie ist.
- **Ader behalten**: Um eine solche Verbindung trotzdem zu verdrahten (Ader in der Verbindungsliste, nummeriert, wie
  zuvor), aktivieren Sie **Ader behalten (keine Brücke)** im Kontextmenü der Verbindung, der Verbindungslinie oder des
  Verbindungsdefinitionspunkts oder einer Verbindung im Verbindungs-Navigator (der Eintrag erscheint nur für eine
  Verbindung zwischen zwei Klemmen derselben Klemmleiste; Ctrl+Z macht es rückgängig). Die Wahl wird an einem
  Verbindungsdefinitionspunkt auf einem eigenen Abschnitt der Verbindung gespeichert, bei Bedarf neu gesetzt, und am
  Bildschirm mit **≠** markiert (Tooltip «Ader behalten (keine Brücke)»; nichts im Druck oder im DXF); Deaktivieren
  entfernt ihn, wenn er sonst nichts trägt. Abgelehnt, wenn der ganze Verlauf der Verbindung mit anderen Verbindungen
  einer Abzweigung geteilt ist (kein eigener Abschnitt). Befehlszeile:
  `tableau liaisons garder-fil PROFIL PROJET [--retirer] -- DE VERS`.
- **SPS-Adresse**: Die Spalte «SPS-Adresse» zeigt die Adresse des SPS-Anschlusses hinter der Klemme (zuerst die
  interne Seite). Eine in «Eigenschaften der markierten Klemmen» eingegebene Adresse hat Vorrang (`-`: wieder
  ermittelt).
- **Potenzialtyp** (L, N, PE, PEN, M, +, −, SH), wie in EPLAN einer pro Etage: Spalte «Potenzialtyp» (kursiv, wenn er
  aus der Kategorie stammt: Eine Schutzleiterklemme ist PE, eine Neutralleiterklemme N). Rechtsklick auf die Zeile
  einer Etage › «Potenzialtyp der Etage…» ändert nur diese Etage; «Eigenschaften der markierten Klemmen» schreibt ihn
  auf alle Etagen. Ein eingegebener Typ N, PE, PEN, + oder − gibt seine Rolle dem Potenzial, das keine hat (die Farbe
  folgt); die Prüfung `borne.type_potentiel` meldet eine Etage, deren Typ nicht zum Potenzial passt (PE-Etage auf
  L1), oder zwei unverträgliche Typen auf demselben Potenzial.
- **Sortieren**: «Sortieren…» ordnet die Klemmen nach einem Kriterium, ohne ihre Bezeichnungen zu ändern.
  *Numerisch*: nur Klemmen, deren Bezeichnung mit einer Ziffer beginnt, wechseln den Platz
  (`4, 12, A2, PE, 1` → `1, 4, A2, PE, 12`); *alphanumerisch*: zuerst die Zahlen, dann die Texte
  (`1, 4, 12, A2, PE`); *seitenorientiert*: Reihenfolge im Schaltplan (Seite, dann von oben nach unten und von links
  nach rechts), unplatzierte Klemmen zuerst. Mit markierten Klemmen werden nur diese sortiert, zwischen ihren
  Plätzen. Eine Etagenklemme bleibt zusammen, ihr Zubehör folgt ihr.
- **Verschieben**: «Verschieben…» addiert einen Wert (negativ: subtrahiert) zur Nummer der ersten markierten Klemme
  (oder der des Kontextmenüs) und aller folgenden bis zum Ende der Klemmleiste, in der angezeigten Reihenfolge: eine
  Lücke in der Nummerierung öffnet oder schliesst sich (`X07` → `X09`; `PE` bleibt). Nach einem Sortieren wird eine
  weiter oben stehende Klemme, deren Nummer erreicht wird (18 zuoberst, wenn 17 zu 18 wird), ebenfalls verschoben.
  Abgelehnt, wenn eine Nummer negativ wird oder beim Zurückschieben auf die einer anderen Klemme fällt. Die
  Reihenfolge der Klemmen bleibt.
- **Klemmleiste prüfen**: die Schaltfläche des Klemmleistenfensters oder der Rechtsklick auf die Klemmleiste im
  Betriebsmittelnavigator öffnet die Prüfungen, beschränkt auf die Meldungen der Klemmleiste und ihrer Klemmen
  («Bereich: -X1»; «Gesamtes Projekt» zeigt wieder alles). Auf der Befehlszeile:
  `tableau bornier controler demo P1 -- =A1+S01-X1` oder `tableau projet controler --appareil` (wiederholbar).
- **Nummerierungsschemas**: «Nummerieren» nimmt ein Präfix und eine Schrittweite (`X10`, `X20`…), behält Reserve-
  oder Schutzleiterklemmen bei oder folgt einem Schema: einer Tabelle von Bezeichnungen, die der Reihe nach vergeben
  werden (`L1;L2;L3;N;PE`, Bereiche `1-12`, `A1-A8`). Mit markierten Klemmen werden nur diese neu nummeriert.
  «+ Klemmen» nimmt dasselbe Muster, um pro Bezeichnung eine Klemme anzulegen.

In der Befehlszeile: `tableau bornier accessoire`, `retirer-accessoire`, `permuter`, `commuter`, `type-potentiel`
(eine Etage mit `--niveau`), `tableau bornier modifier --type-potentiel` sowie die Optionen
`--schema`, `--prefixe`, `--pas`, `--garder-terre` von `tableau bornier numeroter`, `tableau bornier trier` und `tableau bornier decaler` (siehe
[Befehlszeile](17-ligne-de-commande.md)).

### Klemmentexte im Schaltplan {#textes-des-bornes-sur-le-schema}

Wie in EPLAN bilden Klemmen derselben Klemmleiste, die nebeneinander platziert sind (gleiche Zeile, weniger als 15 mm
Abstand, nichts anderes dazwischen), eine **Folge**: Nur die erste trägt das vollständige BMK (`=A1+S01-X1:1`), die
folgenden nur ihre Nummer (`:2`, `:3`). Die Artikelnummer der Klemme steht nicht im Schaltplan (sie steht in der
Klemmleiste und in der Stückliste). Die Pins eines Steckers folgen derselben Regel.

Bei einer Klemme zeigt Rechtsklick › «Eigenschaftsanordnung…» den Artikel an oder schreibt den Text senkrecht. Der
Standard kann diese Einstellungen für das ganze Projekt ändern (Schlüssel `affichage.bornes`: BMK an der ersten oder
an allen Klemmen, Artikel, senkrechter Text). Klemmen, die für ihre Texte zu eng stehen, lassen sich mit
**Bearbeiten › Texte verschieben** ordnen (siehe [Symbole und Betriebsmittel](04-symboles-et-appareils.md)).

## Kabel {#cables}

Ein Kabel ist ebenfalls ein Betriebsmittel (`-W1`), erzeugt aus einem Kabelartikel: Seine Adern (Farben oder Nummern,
Querschnitt, Schirm) stammen aus dem Artikel.

1. Erzeugen Sie das Kabel: **Einfügen › Neues Betriebsmittel…** mit einem Kabelartikel.
2. Klicken Sie im Navigator auf die Zeile «Kabel» des Betriebsmittels: Das Werkzeug **Kabel** (<kbd>W</kbd>) ist
   bereit.
3. Klicken Sie zwei Punkte auf der Seite, quer über die zu schneidenden Verbindungen: Die Kabeldefinition wird
   gezeichnet.
4. Die Adern werden den geschnittenen Verbindungen selbständig **zugeordnet** (eine blaue Ader geht an den
   Neutralleiter, die grün-gelbe an PE, gemäss der eingestellten Reihenfolge).

Der Rechtsklick auf den Kabelstrich oder «Kabel öffnen» zeigt das **Kabelfeld** in den Eigenschaften: Adern und ihre
Anschlüsse, Zuordnungsreihenfolge und die Schaltflächen:

- «Zuordnen»: die Zuordnung neu ausführen (nur freie Adern oder alle);
- «Artikel tauschen»: ein anderes Kabel, wobei mögliche Zuordnungen erhalten bleiben;
- «Schirm»: zwei Punkte klicken, um den Schirm und seinen Schirmanschluss zu zeichnen;
- «Einstellungen…»: mehrere PE, Eintritt in den Schaltschrank, Länge ausserhalb des Schaltschranks, **alternativer
  Querschnitt** (`14 AWG`, `250 kcmil`, neben den mm²; auch für jede Ader), Kästchen «Automatisch erzeugt»;
- «Artikel erzeugen…»: ein konfektionierter Kabelartikel, der ins Profil geschrieben wird.

**Fenster › Navigatoren › Kabel-Navigator** listet die Kabel des Projekts mit ihren Adern und den Seiten auf, über
die sie laufen.

### Automatisch erzeugte Kabel {#cables-automatiques}

**Projekt › Kabel automatisch erzeugen…** verkabelt in einem Durchgang die Verbindungen, die **den Einbauort
wechseln** (von einem Schaltschrank `+S01` ins Feld `+FELD`), auf den angegebenen Seiten oder im ganzen Projekt:

- die Verbindungen zwischen denselben zwei Betriebsmitteln kommen in **ein Kabel**; ein vorhandenes Kabel zwischen
  ihnen mit genug freien Adern wird vervollständigt (Kästchen «Nur vorhandene Kabel vervollständigen»: es wird nichts
  erzeugt);
- der **Artikel** ist der angegebene, sonst das kleinste Kabel des Profils mit genug Adern (grün-gelb für PE,
  ausreichender Querschnitt; ein Kabel ohne PE, wenn keine Verbindung PE ist);
- das Kabel erhält das nächste freie Kennzeichen (`-W3`) in der Struktur der Seite, eine schräge **Kabeldefinitionslinie**
  wird quer über seine Verbindungen gezeichnet und die Adern werden zugeordnet;
- eine Verbindung, die keine Linie allein schneiden kann (mit anderen Verbindungen geteiltes oder zu kurzes Segment),
  wird ausgelassen: die Meldung nennt sie, setzen Sie dieses Kabel von Hand.

Erzeugte Kabel sind als **automatisch** markiert. **Projekt › Automatisch erzeugte Kabel löschen…** entfernt sie (mit
Linien und Adern), um die Erzeugung anders neu zu starten; ein Kabel, bei dem man in den Einstellungen «Automatisch
erzeugt» abwählt, wird manuell und bleibt. Alles wird in einem Schritt rückgängig gemacht (<kbd>Strg+Z</kbd>).
Befehlszeile: `tableau cable generer` und `tableau cable supprimer-automatiques`.

## Topologie zwischen Schränken {#topologie-entre-armoires}

Wie das Modul Topologie von EPLAN trägt eine **Topologieseite** (Seitentyp «Topologie (Lageplan)», massstäblich:
ohne Angabe 1:100) das **Netz**, durch das Kabel und Drähte zwischen den Schränken und dem Feld laufen. Die Kabellänge
ergibt sich daraus von selbst.

1. Legen Sie die Seite an (**+ Seite**, Typ Topologie). Ein Hintergrundplan wird als DXF importiert
   (**Datei › Importieren › DXF in die Seite…**).
2. **Einfügen › Topologie** (oder die Werkzeugleiste der Seite):
   - **Strukturroutingpunkt**: klicken Sie den Ort eines Schranks oder Einbauorts und wählen Sie die Struktur (`+S01`).
     Er gilt für alle Betriebsmittel dieser Struktur (der genaueste gewinnt: `+S01.R1` vor `+S01`);
   - **Ziel (Feldgerät)**: klicken Sie den Ort und geben Sie das Betriebsmittel an; oder ziehen Sie es aus dem
     Navigator. Das Ziel geht dem Strukturpunkt seines Ortes vor;
   - **Routingpunkt**: ein Knoten des Netzes (Kreuzung, Knick); auf eine Strecke gesetzt, teilt er sie;
   - **Topologie-Routingstrecke**: klicken Sie ihre Eckpunkte; ein Klick auf einen Punkt oder ein Ziel, ein Doppelklick
     oder <kbd>Eingabe</kbd> beendet sie. Ein freies Ende erhält einen Routingpunkt.
3. Doppelklick auf ein Objekt (oder Rechtsklick › **Eigenschaften des Topologieobjekts…**): Bezeichnung (`PR1`,
   `CR1`…), eingegebene **Routinglänge** in Metern (leer: gezeichnete Länge × Massstab), **Streckentyp** (Rohr, Kanal,
   Kabelpritsche…) und **Nutzquerschnitt** der Strecke (mm², für den Füllgrad).
4. **Projekt › Topologie routen**: jede Verbindung des Schaltplans, deren beide Enden an zwei Stellen des Netzes
   liegen, nimmt den **kürzesten Weg**. Ein Ziel ohne Strecke erhält eine generierte Strecke (gestrichelt) zum nächsten
   Routingpunkt.

**Längen.** Die Länge einer Verbindung ist die der durchlaufenen Strecken und Punkte, dazu die Zusatzlänge des
Standards (`routage.longueur_supplementaire`) für einen Draht ausserhalb eines Kabels. Ein **Kabel** folgt dem
gemeinsamen Weg seiner Adern; seine vorgeschlagene Länge ist: im Abgangsschrank gerouteter Teil + Netz + im
Ankunftsschrank gerouteter Teil, auf den nächsten Dezimeter aufgerundet. Sie wird in die Kabellänge geschrieben,
ausser Sie haben eine von Hand eingegeben. Die in den Kabeleinstellungen eingegebene **Länge ausserhalb des Schranks**
bleibt möglich: sie ersetzt dann die des Netzes.

**Fenster › Navigatoren › Topologie-Navigator** zeigt den Stand des Routings (aktuell, veraltet: erneut routen), das
Netz (Enden, Länge und Füllgrad jeder Strecke) und die gerouteten Kabel und Verbindungen (durchlaufene Strecken, Länge;
«kein Ende im Netz»: es fehlt ein Ziel oder ein Strukturpunkt; «kein Weg zwischen den Enden»). Ein Klick springt zum
Objekt auf der Seite. Die Prüfungen melden eine Strecke mit einem unverbundenen Ende (`topologie.chemin`) und ein
veraltetes Routing (`topologie.routage_perime`). Der Füllgrad wird angezeigt, nicht geprüft.

Auswertungen: Sammlungen `chemins_topologie` und `routes_topologie`. Das Netz folgt dem XML-Export und -Import, den
Makros, der Seitenkopie und dem Rückgängig; das Routing wird neu berechnet (Routen). Zwei Topologieseiten sind nicht
miteinander verbunden. Befehlszeile: `tableau topologie point`, `cible`, `chemin`, `modifier`, `supprimer`, `router`
(`--etat`: ansehen, ohne zu schreiben).

## Stecker (Steckverbinder) {#fiches-connecteurs}

Ein Stecker ist ein Betriebsmittel (`-X3`), dessen Funktionen **Pins** sind: Stift, Buchse oder durchgehendes Paar
Stift-Buchse (das Potenzial läuft durch, wie bei einer Klemme). Die Pins stammen aus dem Artikel oder werden mit
«+ Pins» hinzugefügt.

Rechtsklick › «Stecker öffnen»: die Liste der Pins mit externer Seite, interner Seite, Kabelader und Potenzial.
«Paaren…» ordnet einen Stiftstecker einem Buchsenstecker mit einem anderen BMK zu; «Stecken…» steckt den Stecker
eines konfektionierten Kabels in eine Einbaubuchse. «Sortieren…» ordnet die Pins numerisch, alphanumerisch oder
seitenorientiert, wie bei den Klemmen. Befehlszeile: `tableau fiche trier` und `tableau fiche deplacer` (ein Pin an
einen gegebenen Rang).

**Fenster › Navigatoren › Stecker-Navigator** listet alle auf.

## Auswertungen {#rapports}

Der Klemmenplan, der Kabelplan, die Kabelliste und der Steckerplan sind Auswertungen: siehe
[Auswertungen und Stücklisten](09-rapports-et-nomenclatures.md).
