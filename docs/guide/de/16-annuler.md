# Rückgängig und Wiederherstellen {#annuler-et-retablir}

**Bearbeiten › Rückgängig** (<kbd>Strg+Z</kbd>) macht den letzten Vorgang rückgängig; **Bearbeiten › Wiederherstellen**
(<kbd>Strg+Y</kbd> oder <kbd>Strg+Umschalt+Z</kbd>) führt ihn erneut aus. Das Menü zeigt, was rückgängig gemacht wird:
«Rückgängig: Verschieben 3 Objekte», «Wiederherstellen: Einfügen 3 Objekte». Die beiden Pfeilschaltflächen der
Symbolleiste tun dasselbe.

## Was Sie wissen müssen {#ce-qu-il-faut-savoir}

- Der Stapel wird **vom Server gespeichert**, pro Projekt und pro Benutzer: Er bleibt nach dem Neuladen der Seite und
  nach dem Schliessen des Browsers erhalten.
- Er speichert die **letzten 100 Vorgänge**. Ein neuer Vorgang leert, was noch wiederherzustellen war.
- Eine Geste zählt als ein Vorgang: Drei gemeinsam verschobene Objekte werden auf einmal rückgängig gemacht.
- Betraf der Vorgang eine andere Seite, öffnet der Editor diese Seite, damit Sie sehen, was zurückkommt.
- Sie machen nur **Ihre eigenen** Vorgänge rückgängig. Hat ein Kollege seither ein Objekt des Vorgangs geändert, lässt
  er sich nicht mehr rückgängig machen: Die Meldung nennt, wer es geändert hat, nichts wird verändert, und der Stapel
  wird bis zu diesem Vorgang geleert (auch die älteren lassen sich nicht mehr rückgängig machen). Eine von einem
  Kollegen gesperrte Seite verweigert das Rückgängigmachen ebenfalls.
- Nicht rückgängig machen lassen sich: das Anlegen oder Löschen eines Projekts (XML-Import und Basisprojekt
  inbegriffen), alles, was eine Revision betrifft (neue Revision, abschliessen, Visum setzen, prüfen, freigeben), die
  Änderungen an der Bibliothek des Profils und an den Benutzern sowie ein riesiger Vorgang (mehr als 50 000 Objekte).

## Befehle ausserhalb des Editors {#les-commandes-faites-hors-de-l-editeur}

Die `tableau`-Befehle, die ein Projekt ändern (sowie das Zusammenführen eines XML-Projekts und der Import einer DXF),
kommen auf denselben Stapel: <kbd>Strg+Z</kbd> im Editor macht auch einen Befehl rückgängig, der unter demselben
Benutzernamen ausgeführt wurde. Umgekehrt in der Befehlszeile:

```
uv run tableau --acteur moi historique demo DEMO
uv run tableau --acteur moi annuler demo DEMO
uv run tableau --acteur moi annuler demo DEMO --nombre 3
uv run tableau --acteur moi retablir demo DEMO
```

`historique` zeigt, was rückgängig gemacht und wiederhergestellt werden kann, den neuesten Vorgang zuerst.
