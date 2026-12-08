# Querverweise {#renvois-croises}

Querverweise werden von selbst berechnet: Sie müssen nichts eingeben. Sie folgen dem Rahmen der Seite (Spalten, oder
Zeilen bei einem horizontalen Rahmen wie bei NFPA). Ein Objekt **ausserhalb des Rahmens** (im Rand) hat keine
Spalte: sein Querverweis nennt nur die Seite (`/12`), wie in EPLAN.

## Spule und Kontakte {#bobine-et-contacts}

Wenn die Spule von `-K1` auf Seite 2 steht und einer ihrer Kontakte auf Seite 4:

- unter der Spule listet der **Kontaktspiegel** die Kontakte von `-K1` mit der Seite und der Spalte, in der jeder
  gezeichnet ist (`/4.3`);
- neben dem Kontakt zeigt der Querverweis, wo die Spule steht (`/2.5`).

Der Kontaktspiegel folgt dem Artikel des Betriebsmittels und der Form, die das Symbol der Spule vorsieht.

## Die Anzeige eines Querverweises einstellen {#regler-l-affichage-d-un-renvoi}

Wählen Sie das Symbol aus und drücken Sie <kbd>Q</kbd> (oder Rechtsklick › «Querverweise…»): die Anzeige der
Querverweise (automatisch, immer, nie) und das angezeigte Kennzeichen.

## Paarverweis {#renvoi-de-paire}

Eine Funktion kann zur besseren Lesbarkeit ein zweites Mal gezeichnet werden, zum Beispiel ein Kontakt, der auf der
Seite des Motors wiederholt wird. Wählen Sie dieses zweite Symbol aus und drücken Sie <kbd>V</kbd> («Paarverweis»):
Es verweist auf die verdrahtete Darstellung, die zurückverweist. Es erzeugt weder eine Verbindung noch eine zweite
Stücklistenzeile.

## Unterbrechungspunkte {#interruptions}

Zwei Unterbrechungspunkte mit demselben Namen verweisen aufeinander (siehe [Verbindungen](05-liaisons-et-potentiels.md#interruptions)).
Kommt ein Name auf mehr als zwei Seiten vor, gibt es wie in EPLAN zwei Querverweisarten:

- **Kettenquerverweis** (Standard): die Unterbrechungspunkte bilden Paare in der Reihenfolge der Seiten, dann von
  links nach rechts — der erste mit dem zweiten, der dritte mit dem vierten… Ein letzter ohne Partner verweist auf den
  vorhergehenden.
- **Sternquerverweis**: Rechtsklick auf einen Unterbrechungspunkt › «Sternquelle». Er listet alle anderen auf, die
  nur noch auf ihn verweisen. Eine Sternquelle pro Name: gibt es mehrere, zählt die erste, und die Prüfung
  `schema.interruption_etoile` meldet die anderen. Abwählen ergibt wieder die Kette.

«Alle Querverweise anzeigen» (gleiches Menü) lässt einen Unterbrechungspunkt alle anderen seines Namens auflisten,
unabhängig von der Art — nützlich am ersten Pfeil einer Kette. In der Befehlszeile:
`tableau liaisons interruption PROFIL PROJET PAGE X Y --etoile oui|non --tous oui|non` (mit `--cle` wird der Punkt
gesetzt, wenn er fehlt) zeigt die Querverweise des ganzen Namens.

Vor dieser Version erstellte Projekte behalten ihre Querverweise «alle auf alle»: ihre Unterbrechungspunkte, deren
Name mehr als zweimal vorkommt, haben «Alle Querverweise anzeigen» erhalten.

## Über die Querverweise navigieren {#naviguer-par-les-renvois}

- Rechtsklick auf ein Symbol › «Gehe zu»: alle Darstellungen des Betriebsmittels mit ihrer Seite, dann der Aufbau und
  der Navigator.
- Im Betriebsmittel-Navigator führen die Seitennummern neben einer Funktion (`/2 /4`) zu jedem Symbol.
- Im exportierten PDF sind die Querverweise anklickbare Links (siehe [Exportieren](13-exports.md)).

## Übersichten {#vues-d-ensemble}

Eine Seite vom Typ **Übersicht** zeigt ein Betriebsmittel vollständig (eine SPS, einen Motor) in der Darstellungsart
«Übersicht»: Sie verweist auf die Seiten, auf denen jeder Anschluss verdrahtet ist, und umgekehrt, ohne eine
Verbindung zu erzeugen. Bei einer SPS platziert «Übersicht…» im Fenster der Karte sie auf einer Seite.
