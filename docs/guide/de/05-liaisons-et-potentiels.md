# Verbindungen und Potenziale {#liaisons-et-potentiels}

## Autoconnecting {#l-autoconnexion}

Wie in EPLAN entsteht eine Verbindung durch **Ausrichtung**: Zwei Anschlusspunkte, die sich auf derselben Zeile oder
derselben Spalte gegenüberstehen, ohne einen anderen Punkt dazwischen, werden verbunden. Zwischen zwei ausgerichteten
Symbolen muss kein Draht gezogen werden. Verschieben Sie ein Symbol: Seine Verbindungen folgen oder verschwinden mit
der Ausrichtung. Beim Platzieren und Verschieben zeigen
[Ausrichtungshilfen](04-symboles-et-appareils.md#reperes-d-alignement) die ausgerichteten Punkte, grün, wenn die
Verbindung entsteht.

Um die Richtung zu ändern oder abzuzweigen, setzen Sie **Verbindungssymbole** (Menü **Einfügen**):

| Werkzeug | Taste | Verwendung |
|---|---|---|
| Winkel | <kbd>A</kbd> | ein 90°-Knick |
| T-Verbindung | <kbd>J</kbd> | ein Abgang zu zwei Zielen |
| Doppelabzweig | <kbd>X</kbd> | eine verbundene Kreuzung |
| Unterbrechung | <kbd>I</kbd> | der Draht geht auf einer anderen Seite weiter |

Vor dem Klicken dreht <kbd>R</kbd> das Symbol. Bei einem gesetzten T ändert <kbd>O</kbd> die **Verdrahtungsreihenfolge**
(welches Ziel zuerst verdrahtet wird) und <kbd>D</kbd> seine Darstellung (als T oder als Punkt).

## Verbindungslinie {#ligne-de-liaison}

Wenn zwei Punkte nicht ausgerichtet sind: **Einfügen › Verbindungslinie** (<kbd>F</kbd>). Klicken Sie auf den ersten
Anschlusspunkt, klicken Sie an anderen Stellen, um Knicke zu setzen, und klicken Sie dann auf den zweiten Punkt. Ein
Doppelklick oder <kbd>Eingabe</kbd> beendet; <kbd>Esc</kbd> bricht ab. Die Linie folgt ihrem Punkt, wenn das Symbol
verschoben wird.

## Unterbrechungspunkte {#interruptions}

Ein Unterbrechungspunkt trägt einen **Schlüssel** (oft den Potenzialnamen, `L1`, `24V`), der beim Setzen abgefragt
wird. Zwei Unterbrechungspunkte mit demselben Schlüssel sind verbunden, auch über zwei Seiten hinweg: Jeder zeigt den
Querverweis auf den anderen (`/12.3`). Um den Schlüssel zu ändern: Rechtsklick › «Unterbrechungspunkt umbenennen…».
Wie «Vorhandenen Unterbrechungspunkt platzieren» in EPLAN schlägt das Feld die Namen des Projekts vor: zuerst die
Unterbrechungspunkte **ohne Gegenstück** (mit ihrer Seite), dann die übrigen, dann die Potenziale. Der Name einer
Potenzialdefinition schlägt ebenso die Potenzialnamen des Projekts vor.

**Fenster › Navigatoren › Unterbrechungspunkt-Navigator** listet sie alle auf: Name, Seite, Potenzial, Querverweise (Kette oder Stern, wie gezeichnet).
Ein Unterbrechungspunkt ohne Gegenstück ist unterstrichen. Ein Klick wählt den Unterbrechungspunkt auf seiner Seite
aus; Rechtsklick › «Umbenennen (alle mit diesem Namen)…» ändert den Schlüssel aller gleichnamigen Unterbrechungspunkte
in einem einzigen Vorgang.

## Potenziale {#potentiels}

**Einfügen › Potenzialdefinitionspunkt** (<kbd>P</kbd>), dann ein Klick auf eine Verbindung. Das Fenster fragt nach
dem Namen (leer: berechnet), der Spannung (`+24VDC`, `230VAC`), der Art, der Rolle (`L1`, `N`, `PE`, plus, minus,
Signal…), der Farbe (`RD`, `BU`, `BK`…) und dem Querschnitt. Das Potenzial breitet sich auf alles Verbundene aus,
auch durch Klemmen und durchgehende Kontakte.

- **Fenster › Navigatoren › Potenzial-Navigator** listet sie mit ihrer Art, ihren Klemmen und den durchlaufenen
  Seiten auf; ein Klick führt zur Seite. Die Schaltfläche ✎ bearbeitet ein Potenzial (Name, Typ, Spannung, Farbe,
  Querschnitt).
- Rechtsklick auf einen Draht › «Potenzial hervorheben»: Alle Drähte des Potenzials leuchten in der Auswahlfarbe (blau) auf.
  <kbd>Esc</kbd> hebt die Hervorhebung auf.

## Verbindungsdefinitionspunkte {#definitions-de-liaison}

**Einfügen › Verbindungsdefinitionspunkt** (<kbd>L</kbd>), dann ein Klick auf ein Segment: Nummer, Farbe,
Querschnitt, alternativer Querschnitt (`14 AWG`, `250 kcmil`: von Hand eingegeben, ausserhalb der
Artikelverwaltung, wie in EPLAN), Paarindex. Er gilt für die Verbindungen, die über dieses Segment laufen, und hat Vorrang vor dem
Potenzial. Rechtsklick › «Externe Verbindung» nimmt die Verbindung aus der Verbindungsliste und aus den Kabelprüfungen
heraus (sie bleibt in der Klemmleiste).

**Fenster › Navigatoren › Verbindungs-Navigator** listet die Verbindungen des Projekts auf: Nummer, Quelle, Ziel,
Potenzial, Farbe, Querschnitt, Seiten (Spalten wählbar). Ein Klick führt zur Grafik: Der Definitionspunkt der
Verbindung wird ausgewählt, oder, ohne Punkt, markiert eine kurze Markierung ihren ersten Abschnitt. Doppelklick oder
Rechtsklick › «Verbindungseigenschaften…» (mehrere Zeilen gewählt: «Bearbeiten…»): Nummer, Farbe, Querschnitt,
alternativer Querschnitt und Leitertyp werden auf **alle** Definitionspunkte der Verbindung geschrieben; gibt es keinen, wird ein Punkt auf
ihren ersten Abschnitt gesetzt. Eine hier eingegebene Nummer wird manuell: Die Neunummerierung behält sie. Ein Punkt
auf einem Abschnitt, den mehrere Verbindungen teilen (Abzweig), gilt für alle, wie in der Zeichnung.

Die Schaltfläche **Baum** des Navigators ordnet die Verbindungen wie EPLAN: nach Struktur (`=A1+S01`), dann nach
Betriebsmittel, jede Verbindung unter **ihrer Quelle und unter ihrem Ziel** (nur einmal, wenn beide Enden am selben
Betriebsmittel liegen). Filter, Klick (zur Grafik), Doppelklick und Rechtsklick wirken wie in der Liste; **Liste**
kehrt zur Spaltenansicht zurück. In der Befehlszeile: `tableau liaisons lister … --arbre`.

## Verbindungen nummerieren {#numeroter-les-liaisons}

**Projekt › Verbindungen nummerieren…** vergibt die Nummern nach dem Format des Profils (pro Anschluss, pro Potenzial,
pro Seite und Spalte oder Quelle und Ziel). Zwei Modi:

- «nur Verbindungen ohne Nummer»;
- «alles neu nummerieren (automatische Nummern werden entfernt)»: Von Hand gesetzte Nummern bleiben.

Das Feld **Seiten** beschränkt die Nummerierung auf die Verbindungen, die über diese Seiten laufen (`21, 22`; leer:
das ganze Projekt); die Nummern werden nur auf diesen Seiten gesetzt, und «alles neu nummerieren» entfernt nur die
automatischen Nummern dieser Seiten. Die Schaltfläche **Vorschau** zeigt zuerst das Ergebnis, Verbindung für
Verbindung (Quelle → Ziel, Nummer vorher → nachher); «Anwenden» nummeriert.

Das Profil regelt ausserdem, wie EPLAN:

- die **Anzahl der Punkte** pro Verbindung (`points`): einer pro Verbindung (Standard), einer auf jedem Abschnitt,
  einer pro Seite oder an beiden Enden;
- den **Zählerrücksetzbereich** (`remise_a_zero` eines Formats): nach Struktur, Seite oder Spalte der Quelle. Das
  Format muss das Kriterium enthalten (`{page}.{n}` für eine Rücksetzung pro Seite), sonst wiederholten sich die
  Nummern: Die Profilprüfung meldet es.

## Einpoliger Schaltplan {#schema-unifilaire}

Auf einer einpoligen Seite steht ein Symbol für mehrere Leiter (ein dreiphasiger Motorabgang, mit einem Strich
gezeichnet). Markieren Sie das Symbol und drücken Sie <kbd>D</kbd> (oder Rechtsklick › «Anzahl Leiter…»), um die
Anzahl anzugeben.
