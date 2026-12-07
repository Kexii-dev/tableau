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
- «Einstellungen…»: mehrere PE, Eintritt in den Schaltschrank, Länge ausserhalb des Schaltschranks;
- «Artikel erzeugen…»: ein konfektionierter Kabelartikel, der ins Profil geschrieben wird.

**Fenster › Navigatoren › Kabel-Navigator** listet die Kabel des Projekts mit ihren Adern und den Seiten auf, über
die sie laufen.

## Stecker (Steckverbinder) {#fiches-connecteurs}

Ein Stecker ist ein Betriebsmittel (`-X3`), dessen Funktionen **Pins** sind: Stift, Buchse oder durchgehendes Paar
Stift-Buchse (das Potenzial läuft durch, wie bei einer Klemme). Die Pins stammen aus dem Artikel oder werden mit
«+ Pins» hinzugefügt.

Rechtsklick › «Stecker öffnen»: die Liste der Pins mit externer Seite, interner Seite, Kabelader und Potenzial.
«Paaren…» ordnet einen Stiftstecker einem Buchsenstecker mit einem anderen BMK zu; «Stecken…» steckt den Stecker
eines konfektionierten Kabels in eine Einbaubuchse.

**Fenster › Navigatoren › Stecker-Navigator** listet alle auf.

## Auswertungen {#rapports}

Der Klemmenplan, der Kabelplan, die Kabelliste und der Steckerplan sind Auswertungen: siehe
[Auswertungen und Stücklisten](09-rapports-et-nomenclatures.md).
