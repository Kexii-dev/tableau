# Cross-references {#renvois-croises}

Cross-references are calculated by themselves: you have nothing to enter. They follow the frame of the page (columns,
or rows for a horizontal frame as in NFPA). An object placed **outside the frame** (in the margin) has no column: its
cross-reference gives only the page (`/12`), as in EPLAN.

## Coil and contacts {#bobine-et-contacts}

When the coil of `-K1` is on page 2 and one of its contacts on page 4:

- below the coil, the **contact image** lists the contacts of `-K1` with the page and the column where each one is
  drawn (`/4.3`);
- next to the contact, the cross-reference shows where the coil is (`/2.5`).

The contact image follows the device's part and the form provided by the coil symbol.

## Setting the display of a cross-reference {#regler-l-affichage-d-un-renvoi}

Select the symbol and press <kbd>Q</kbd> (or right-click › "Cross-references…"): the cross-reference display
(automatic, always, never) and the displayed device tag.

## Pair cross-reference {#renvoi-de-paire}

A function can be drawn a second time for readability, for example a contact repeated on the page of the
motor. Select this second symbol and press <kbd>V</kbd> ("Pair cross-reference"): it refers to the wired
representation, which refers back to it. It creates neither a connection nor a second line in the parts list.

## Interruption points {#interruptions}

Two interruption points with the same key refer to each other (see [Connections](05-liaisons-et-potentiels.md#interruptions)).
When a key appears on more than two pages, there are two cross-reference types, as in EPLAN:

- **Chain** (default): the points pair up in page order, then from left to right — the first with the second, the
  third with the fourth… A last one left alone refers to the one before it.
- **Star**: right-click an interruption point › "Star source". It lists all the others, which refer only to it. One
  star source per key: if there are several, the first counts and the `schema.interruption_etoile` check reports the
  others. Clearing the box makes a chain again.

"Display all cross-references" (same menu) makes a point list all the others of its key, whatever the type — useful
on the first arrow of a chain. On the command line:
`tableau liaisons interruption PROFILE PROJECT PAGE X Y --etoile oui|non --tous oui|non` (with `--cle`, places the
point if it does not exist) shows the cross-references of the whole key.

Projects created before this version keep their "all to all" cross-references: their interruption points whose key
appears more than twice have received "Display all cross-references".

## Navigating through cross-references {#naviguer-par-les-renvois}

- Right-click a symbol › "Go to": all the representations of the device, with their page, then
  the panel layout and the navigator.
- In the device navigator, the page numbers next to a function (`/2 /4`) lead to each symbol.
- In the exported PDF, cross-references are clickable links (see [Exporting](13-exports.md)).

## Overviews {#vues-d-ensemble}

A page of type **overview** shows a whole device (a PLC, a motor) in the "overview"
representation: it refers to the pages where each point is wired, and vice versa, without creating a connection.
For a PLC, "Overview…" in the card window places it on a page.
