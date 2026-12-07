# Cross-references {#renvois-croises}

Cross-references are calculated by themselves: you have nothing to enter. They follow the frame of the page (columns,
or rows for a horizontal frame as in NFPA).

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

## Navigating through cross-references {#naviguer-par-les-renvois}

- Right-click a symbol › "Go to": all the representations of the device, with their page, then
  the panel layout and the navigator.
- In the device navigator, the page numbers next to a function (`/2 /4`) lead to each symbol.
- In the exported PDF, cross-references are clickable links (see [Exporting](13-exports.md)).

## Overviews {#vues-d-ensemble}

A page of type **overview** shows a whole device (a PLC, a motor) in the "overview"
representation: it refers to the pages where each point is wired, and vice versa, without creating a connection.
For a PLC, "Overview…" in the card window places it on a page.
