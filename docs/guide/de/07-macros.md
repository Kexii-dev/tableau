# Makros {#macros}

Ein Makro ist ein wiederverwendbares Stück Schaltplan aus dem Profil: ein Motorabgang, ein Sensoranschluss. Wie in
EPLAN kann es **Varianten** (A, B…) und **Wertesätze** (24 V, 230 V) haben, die seine Texte und Artikel
ausfüllen.

## Ein Makro einfügen {#inserer-une-macro}

1. **Einfügen › Makro einfügen…** öffnet die Registerkarte **Makros** im linken Bereich.
2. Wählen Sie das **Makro**, seine **Variante** (Feld «Variante»), seinen **Wertesatz**, die **Drehung** und
   bei Bedarf «Spiegeln (Makro gespiegelt)».
3. Optionen: «Makrokasten mit einfügen» (der Rahmen des Makros bleibt auf der Seite) und «SPS-Adressen
   übernehmen».
4. «Einfügen», dann ein Klick auf die Seite: Das Makro wird ab seinem Einfügepunkt platziert.
   <kbd>Esc</kbd> bricht ab.

BMK, die im Projekt schon vergeben sind, werden beim Einfügen **neu nummeriert** (`-K1` wird `-K2`), und die
Meldung sagt es.

## Eingefügte Makros verfolgen {#suivre-les-macros-inserees}

Jede Einfügung behält ihre Verbindung zu ihrem Makro. Die Liste «Eingefügte Makros» der Registerkarte Makros zeigt,
ob sie aktuell oder veraltet ist (das Makro im Profil hat sich seither geändert). Rechtsklick auf eine Einfügung:

- «Gehe zur Seite»;
- «Aktualisieren»: fügt das neue Makro an derselben Stelle neu ein;
- «Variante und Wertesatz…»: **tauscht die Variante** (eine andere mit gleicher Darstellungsart, etwa senkrecht gegen
  waagerecht), wählt einen **anderen Wertesatz** (24 V → 48 V) oder ändert die **Werte der Variablen**, wie das
  Platzhalterobjekt und «Variante tauschen» in EPLAN. Das Makro wird an derselben Stelle neu platziert; BMK und Ihre
  Änderungen im Projekt bleiben (bei einem Konflikt lässt Sie dasselbe Fenster wie beim Aktualisieren wählen). Ein
  anderer Wertesatz verwirft die beim Einfügen eingegebenen Werte, ausser denen, die Sie im selben Fenster ändern;
- «Lösen…»: Der Inhalt bleibt, die Verbindung wird vergessen.

«Makros aktualisieren» aktualisiert alle veralteten Einfügungen.

**Platzhalterobjekte auf der Seite.** Ein Fenster- oder Symbolmakro, dessen Makro Wertesätze oder Variablen hat, zeigt
auf seiner Seite einen grünen **Anker** links oberhalb seines Einfügepunkts, wie das Platzhalterobjekt von EPLAN. Ein
Klick auf den Anker **wählt die zugehörigen Objekte aus** (die vom Makro platzierten, die noch vorhanden sind); ein
Doppelklick öffnet «Variante und Wertesatz…», um ihm **einen anderen Wertesatz zuzuweisen**; der Rechtsklick bietet
auch «Aktualisieren» und «Lösen…» (der Anker verschwindet, der Inhalt bleibt). Der Anker ist ein Bearbeitungsobjekt:
Er wird weder gedruckt noch exportiert, und **Ansicht › Platzhalterobjekte** blendet ihn aus oder ein (wie die Ebene
der Platzhalterobjekte von EPLAN). In der Befehlszeile: `tableau macro inserees … --remplacements`.

## Ein Makro erstellen {#creer-une-macro}

1. **Einfügen › Makrokasten** (<kbd>K</kbd>): Klicken Sie zwei Ecken um den zu übernehmenden Schaltplan, dann den
   Einfügepunkt.
2. Wählen Sie den Makrokasten: <kbd>E</kbd> gibt ihm Namen und Variante, <kbd>O</kbd> fügt Objekte von Hand hinzu
   oder entfernt sie.
3. <kbd>Eingabe</kbd> (oder Rechtsklick › «Makro erstellen») erstellt das Makro. Das Fenster, das sich öffnet, bietet
   «Im Profil speichern» oder «Herunterladen» der Makrodatei an.

Ein Inhalt, der vor dem Makro von Hand platziert wurde, kann ihm zugeordnet werden: Wählen Sie ihn aus, Rechtsklick ›
«Einem Makro zuordnen…».

## Symbolmakros {#macros-de-symbole}

Ein Artikel kann **Symbolmakros** anbieten (ein gezeichnetes Betriebsmittel mit seinen Texten und Anschlüssen). Sie
erscheinen im Fenster «Symbolauswahl», wenn Sie eine Funktion dieses Artikels platzieren.
