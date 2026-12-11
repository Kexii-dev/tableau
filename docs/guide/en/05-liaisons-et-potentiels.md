# Connections and potentials {#liaisons-et-potentiels}

## Autoconnecting {#l-autoconnexion}

As in EPLAN, a connection comes from **alignment**: two connection points facing each other, on the same row or the
same column, with no other point between them, are connected. There is no wire to draw between two aligned symbols.
Move a symbol: its connections follow or disappear with the alignment. While placing and moving,
[alignment guides](04-symboles-et-appareils.md#reperes-d-alignement) show the aligned points, in green
when the connection will be made.

To change direction or branch off, place **connection symbols** (**Insert** menu):

| Tool | Key | Use |
|---|---|---|
| Angle | <kbd>A</kbd> | a 90° bend |
| T junction | <kbd>J</kbd> | one feed to two targets |
| Double junction | <kbd>X</kbd> | a connected crossing |
| Interruption point | <kbd>I</kbd> | the wire continues on another page |

Before clicking, <kbd>R</kbd> rotates the symbol. On a placed T, <kbd>O</kbd> changes the **wiring order** (which
target is wired first) and <kbd>D</kbd> its representation (as a T or as a dot).

## Connection line {#ligne-de-liaison}

When two points are not aligned, **Insert › Connection line** (<kbd>F</kbd>): click the first connection
point, click elsewhere to make bends, then click the second point. A double-click or
<kbd>Enter</kbd> finishes; <kbd>Esc</kbd> cancels. The line follows its point when the symbol moves.

## Break point {#point-de-coupure}

Two aligned points that must **not** be joined (for example the auxiliary contacts of a motor protection breaker
placed one under the other): **Insert › Break point** (<kbd>Ctrl+B</kbd>), then click on the autoconnect connection,
between its two points. The connection disappears and autoconnect does not make it again, even when the schematic
changes; no symbol needs to be moved. Like EPLAN's "Interrupt connection" command, the break point has no connection
point and **is not printed**: the editor shows it as a small dashed cross, so that it can be selected, moved along the
connection or deleted (the connection comes back).

It only interrupts autoconnect: a drawn connection line always joins its two ends. It is copied, pasted, carried in
macros and in the XML exchange like the other objects of the page. Command line:
`tableau liaisons couper PROFILE PROJECT PAGE X Y` (`--retirer` to remove it).

The alignment guides take break points into account: when placing or dragging a symbol, two facing points with a
break point between them only get a grey guide (aligned), not a green one, since they will not be joined. If a symbol
is then moved or deleted, a break point may no longer lie on any autoconnect connection: it interrupts nothing, but it
would interrupt the next connection made there. The project check reports it with the warning
`liaison.coupure_orpheline` (page and position of the point); nothing is deleted automatically, you move or delete it.

## Interruption points {#interruptions}

An interruption point carries a **key** (often the name of the potential, `L1`, `24V`), asked for when it is placed.
Two interruption points with the same key are connected, even on two pages: each one shows the cross-reference to the
other (`/12.3`). To change the key: right-click › "Rename interruption point…". Like EPLAN's "Place existing
interruption point", the key field offers the project's names: first the interruption points **without a
counterpart** (with their page), then the others, then the potentials. The name of a potential definition likewise
offers the project's potential names.

**Window › Navigators › Interruption point navigator** lists them all: name, page, potential, cross-references (chain or star, as drawn). An
interruption point without a counterpart is underlined. A click selects the interruption point on its page;
right-click › "Rename (all with this name)…" changes the key of all interruption points of the same name in a single
operation.

## Potentials {#potentiels}

**Insert › Potential definition point** (<kbd>P</kbd>), then a click on a connection. The window asks for the name
(empty: computed), the voltage (`+24VDC`, `230VAC`), the nature, the role (`L1`, `N`, `PE`, plus, minus, signal…), the
colour (`RD`, `BU`, `BK`…) and the cross-section. The potential propagates to everything connected, through the
terminals and the feed-through contacts.

- **Window › Navigators › Potential navigator** lists them with their nature, their terminals and the pages
  they pass through; a click takes you to the page. The ✎ button edits a potential (name, type, voltage, colour,
  cross-section).
- Right-click a wire › "Highlight potential": all the wires of the potential light up in the selection colour (blue).
  <kbd>Esc</kbd> clears it.

## Connection definition points {#definitions-de-liaison}

**Insert › Connection definition point** (<kbd>L</kbd>), then a click on a segment: number, colour, cross-section,
alternative cross-section (`14 AWG`, `250 kcmil`: entered by hand, outside parts management, as in EPLAN), pair index. It applies to the connections that pass through this segment and takes precedence over the potential.
Right-click › "External connection" leaves the connection out of the connection list and of the cable checks (it
stays in the terminal strip).

**Window › Navigators › Connection navigator** lists the project's connections: number, source, target, potential,
colour, cross-section, pages (columns to choose). A click goes to the graphic: the connection's definition point is
selected or, without a point, a short-lived marker shows its first section. Double-click, or right-click ›
"Connection properties…" (several rows chosen: "Edit…"): number, colour, cross-section, alternative cross-section and
wire type are written to **all** the connection's definition points; if there is none, a point is placed on its first section. A
number entered here becomes manual: renumbering keeps it. A point on a section shared by several connections (branch)
applies to all of them, as in the drawing.

### Exchange source and target {#echanger-source-et-cible}

A connection runs from its **source** to its **target** (columns "source" and "target"), in the reading order of the
schematic or in the wiring order chosen at the node. To reverse it, like EPLAN's "Exchange source and target":
right-click the wire, its connection line or its definition point › **Exchange source and target**, or in the
connection navigator (several rows at once). The direction is kept on the connection: a connection definition point
placed by hand on a segment of its own carries it (⇄ on screen, nothing in print); if there is none, a point is placed
at a third of its segment. Exchanging again restores the computed direction (a point that carries nothing more is
removed). On a segment shared by several connections (branch), the command is greyed out: choose a segment of its
own, or use the navigator. Everything that depends on an end follows: connection list, navigator, numbering, XML
exchange, the **prescribed or drawn route** of a routed wire (its key `de|vers` and its path, reversed) and the text of
a cable conductor assignment. A jumper entered in the terminal strip or a busbar connection has no direction to exchange; an automatic jumper
created from a schematic connection (two terminals of the same strip) keeps its connection's direction and is
exchanged like it. Command line:
`tableau liaisons echanger PROFILE PROJECT -- FROM TO`.

The navigator's **Tree** button arranges the connections as EPLAN does: by structure (`=A1+S01`), then by device, each
connection under **its source and under its target** (only once when both ends are on the same device). The filter,
the click (go to the graphic), the double-click and the right-click do the same as in the list; **List** goes back to
the column view. On the command line: `tableau liaisons lister … --arbre`.

## Numbering connections {#numeroter-les-liaisons}

**Project › Number connections…** sets the numbers according to the profile's format (per connection, per potential,
per page and column, or source and target). Two modes:

- "only connections without a number";
- "renumber everything (automatic numbers are removed)": the numbers set manually stay.

The **Pages** field limits numbering to the connections that pass through these pages (`21, 22`; empty: the whole
project); numbers are only placed on these pages, and "renumber everything" only removes the automatic numbers of
these pages. The **Preview** button first shows the result, connection by connection (source → target, number before
→ after); "Apply" numbers.

The profile also sets, as in EPLAN:

- the **number of points** placed per connection (`points`): one per connection (default), one on every section, one
  per page, or at both ends;
- the **counter reset range** (`remise_a_zero` of a format): per structure, page or column of the source. The format
  must carry the criterion (`{page}.{n}` for a reset per page), otherwise numbers would repeat: the profile check
  reports it.

## Phase busbar connection {#liaison-par-barre-de-phase}

Circuit breakers fed by a phase busbar (comb) are not wired wire by wire. As with EPLAN's phase busbar connection, a
**phase busbar** then carries the connections of the schematic: draw the common supply as usual, then convert the
connections.

- Select the devices (<kbd>Shift</kbd>+click on the page, or several rows of the device navigator), right-click ›
  **Convert to phase busbar…**: all the connections between them move onto the busbar.
- Or, in the connection navigator, choose the connections, right-click › **Convert to phase busbar…**.

The dialog asks for the part of the phase busbar and, if you wish, its designation (`BP1` is suggested). The
schematic draws the connections carried by the busbar as a **busbar line** (thick), with the designation of the
busbar once per page, in the editor as in PDF and DXF; a line that also carries a wire (the supply to the first circuit
breaker) stays a wire. The carried connections take the kind `barre` (column **Type** of the connection navigator;
column **Phase busbar** can be shown) and:

- are no longer **routed** (neither in the enclosure nor in the topology) and no longer enter the automatic cables;
- are no longer **numbered**; they have no wire label;
- stay in the connection list, with their kind (`type`: `barre`) and the designation of their busbar.

The supply to the first breaker stays a wire. The part of the busbar is counted once in the bill of materials
(adjustable quantity), under the tag `=A1+S01 BP1`. A connection point belongs to one busbar only.

Right-click a connection of kind `barre`: **Phase busbar…** (designation, part, quantity) and **Remove the phase
busbar**: its connections become wires again. <kbd>Ctrl+Z</kbd> undoes each of these operations.

Checks: `barre_phase.vide` (warning): the busbar no longer carries any connection (devices deleted, schematic
changed); `barre_phase.article` (information): busbar without a part, nothing is counted.

On the command line: `tableau barre-phase creer demo P1 --article volta:PK-3P-12 -- -F1 -F2 -F3`,
`tableau barre-phase lister demo P1`, `tableau barre-phase modifier demo P1 BP1 --retirer=-F3`,
`tableau barre-phase supprimer demo P1 BP1`.

## Single-line diagram {#schema-unifilaire}

On a single-line page, one symbol represents several conductors (a three-phase motor feeder drawn as a single line).
Select the symbol and press <kbd>D</kbd> (or right-click › "Number of conductors…") to say how many.
