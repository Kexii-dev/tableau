# Terminals, cables and plugs {#bornes-cables-et-fiches}

## Terminal strips and terminals {#borniers-et-bornes}

As in EPLAN, a terminal strip is a device (`-X1`) and each terminal is one of its functions, designated by its number:
`-X1:1`, `-X1:2`… A terminal is placed like any other symbol, from the device navigator.

- **Creating terminals**: in the navigator, the "+ terminals" button of a terminal strip (or right-click › "Add
  terminals…"); choose the terminal part and the number. A terminal strip that does not exist yet is created with
  **Insert › New device…** and a terminal part.
- **Opening the terminal strip**: the "terminal strip" button in the navigator, or right-click › "Open terminal strip".
- **Deleting a terminal** (or a pin added with "+ pins"): right-click the terminal, in the navigator or
  the terminal strip window › "Delete terminal…"; it goes entirely (all its levels) with its symbols and its jumpers,
  Ctrl+Z brings it back. What comes from the device's part (coil, pins of a plug taken from a part) stays.

![The terminal strip -X1](images/bornier.jpg)

The terminal strip window shows the terminals in order, with their part, the external side and the internal side, the
potential and the jumpers. On each row:

- "Spare" marks a spare terminal;
- "Jumper ↓" jumpers the terminal to the next one;
- ↑ and ↓ move the terminal within the terminal strip.

At the top: "Renumber" renumbers the terminals in their order; "Part of the checked terminals" and
"Properties of the checked terminals" change several terminals at once. Right-clicking a terminal also offers
"Main terminal" (for a multi-level terminal), "Spare terminal", "Move up", "Move down".

Multi-level terminals come from their part: each level is a function, the main level carries the
part.

### Row, categories and numbering {#rangee-categories-et-numerotation}

Like EPLAN's terminal strip editor, the terminal strip window also handles:

- **Alignable accessories** (end plate, end clamp, partition): "Accessory…" at the top, or right-click a terminal ›
  "Add an accessory…", puts the accessory before or after each checked terminal. It shows as a shaded row in the
  strip, follows its terminal when it moves, and counts in the bill of materials and the terminal diagram.
  Right-click the row › "Attach to another terminal…" or "Remove the accessory". The part must be an accessory
  (category `accessoire/…`). A plug-in or screw jumper does not pass over an accessory, nor onto a ground terminal:
  use a wire jumper.
- **Swap internal / external**: "Swap int./ext." (or right-click) exchanges the two sides of the checked terminals
  (⇄ in the "Category" column).
- **Terminal category** (feed-through, isolating, switching, diode, fuse, ground, neutral…): "Properties of the
  checked terminals". Without a choice it comes from the part. An **isolating** terminal can be **opened**
  (right-click › "Terminal opened"): the potential no longer passes from one side to the other. The **switching
  lock** prevents opening or closing it.
- **Jumpers**: plug-in, screw (saddle), wire, general or **switching**; a switching jumper opens and closes with its
  ⇌ / ⊘ button.
- **Automatic jumper**, as in EPLAN: a connection drawn (or autoconnected) on the schematic between two terminals of
  the same terminal strip, on the same level, is not a wire to install. **Neighbouring** terminals in the row (no
  accessory between them), both able to take a saddle jumper → **saddle jumper**; otherwise → **wire jumper**; two
  **PE or PEN** terminals (potential type) → **direct connection**, with neither wire nor jumper. These jumpers appear
  in the "Jumpers" column (marked "automatic", without a delete button: delete the connection on the schematic) and
  in the terminal diagram; they are neither in the routed wire list nor labelled (except the wire jumper, which is a
  wire), and connection numbering skips them as long as the standard excludes jumpers (`exclure_types`). Every
  terminal can take a saddle jumper except a ground terminal; to say otherwise, give it the property `pont_etrier` =
  `non` ("Properties of the checked terminals" › free properties) or give its article the attribute `pont_etrier`.
  The rule is applied again at every calculation: existing projects are converted without a migration. A connection
  carried by a cable conductor or a busbar stays what it is.
- **Keep a wire**: to wire such a connection anyway (a wire in the connection list, numbered, as before), check
  **Keep a wire (no jumper)** in the context menu of the wire, the connection line or the connection definition point,
  or of a connection in the connection navigator (the entry only appears for a connection between two terminals of
  the same terminal strip; Ctrl+Z undoes it). The choice is kept on a connection definition point placed on a segment
  of the connection's own, created if needed, and marked **≠** on screen (tooltip "Keep a wire (no jumper)"; nothing
  in print or in the DXF); unchecking removes it when it carries nothing else. Refused when the whole path of the
  connection is shared with other connections of a branch (no segment of its own). Command line:
  `tableau liaisons garder-fil PROFIL PROJET [--retirer] -- DE VERS`.
- **PLC address**: the "PLC address" column shows the address of the PLC connection point behind the terminal
  (internal side first). An address entered in "Properties of the checked terminals" wins (`-`: determined again).
- **Potential type** (L, N, PE, PEN, M, +, −, SH), one per level as in EPLAN: "Potential type" column (in italics
  when it comes from the category: a ground terminal is PE, a neutral terminal N). Right-click on a level's row ›
  "Potential type of the level…" changes only that level; "Properties of the checked terminals" writes it on all
  levels. An entered type N, PE, PEN, + or − gives its role to a potential that has none (its colour follows); the
  `borne.type_potentiel` check reports a level whose type does not fit the potential (PE level on L1) or two
  incompatible types on the same potential.
- **Sort**: "Sort…" puts the terminals in the order of a criterion without changing their designations.
  *Numeric*: only terminals whose designation starts with a digit change place
  (`4, 12, A2, PE, 1` → `1, 4, A2, PE, 12`); *alphanumeric*: numbers first, then texts (`1, 4, 12, A2, PE`);
  *page-based*: the schematic order (page, then top to bottom and left to right), unplaced terminals first. With
  checked terminals only these are sorted, between the places they hold. A multi-level terminal stays together, its
  accessories follow it.
- **Move with offset**: "Move with offset…" adds a value (negative: subtracts) to the number of the first checked
  terminal (or the right-clicked one) and of all following ones to the end of the strip, in the displayed order: a gap
  in the numbering opens or closes (`X07` → `X09`; `PE` stays). After a sort, a terminal higher up whose number is
  reached (18 at the top, when 17 becomes 18) is moved as well. Refused if a number becomes negative or, when moving
  down, meets another terminal's. The order of the terminals does not change.
- **Check terminal strip**: the button of the strip window, or a right-click on the strip in the device navigator,
  opens the checks limited to the messages of the strip and its terminals ("Scope: -X1"; "Entire project" shows the
  whole list again). On the command line: `tableau bornier controler demo P1 -- =A1+S01-X1`, or
  `tableau projet controler --appareil` (repeatable).
- **Numbering schemes**: "Renumber" takes a prefix and a step (`X10`, `X20`…), keeps spare or ground terminals, or
  follows a scheme: a table of designations handed out in order (`L1;L2;L3;N;PE`, ranges `1-12`, `A1-A8`). With
  checked terminals, only those are renumbered. "+ terminals" takes the same pattern to create one terminal per
  designation.

On the command line: `tableau bornier accessoire`, `retirer-accessoire`, `permuter`, `commuter`, `type-potentiel`
(one level with `--niveau`), `tableau bornier modifier --type-potentiel`, and the options
`--schema`, `--prefixe`, `--pas`, `--garder-terre` of `tableau bornier numeroter`, `tableau bornier trier` and `tableau bornier decaler` (see
[Command line](17-ligne-de-commande.md)).

### Terminal texts on the schematic {#textes-des-bornes-sur-le-schema}

As in EPLAN, terminals of the same terminal strip placed side by side (same row, less than 15 mm between two, nothing
else between them) form a **sequence**: only the first one carries the full device tag (`=A1+S01-X1:1`), the
following ones only their number (`:2`, `:3`). The part number of the terminal is not written on the schematic (it
is in the terminal strip and the parts list). The pins of a plug follow the same rule.

For a terminal, right-click › "Text arrangement…" shows the part or writes the text vertically. The
standard can change these settings for the whole project (key `affichage.bornes`: device tag on the first terminal or
on all, part, vertical text). Terminals too close together for their texts are sorted out with
**Edit › Shift texts** (see [Symbols and devices](04-symboles-et-appareils.md)).

## Cables {#cables}

A cable is also a device (`-W1`), created from a cable part: its conductors (colours or numbers,
cross-section, shield) come from the part.

1. Create the cable: **Insert › New device…** with a cable part.
2. In the navigator, click the device's "cable" line: the **Cable** tool (<kbd>W</kbd>) is ready.
3. Click two points on the page, across the connections to be cut: the cable definition is drawn.
4. The conductors are **assigned** by themselves to the cut connections (a blue conductor goes to the neutral, the
   green-yellow one to PE, according to the set order).

Right-clicking the cable line or "Open cable" shows the **cable panel** in the properties:
conductors and their connections, assignment order, and the buttons:

- "Assign": redo the assignment (only the free conductors, or everything);
- "Change part": another cable, keeping the assignments that are still possible;
- "Shield": click two points to draw the shield and its connection point;
- "Settings…": multiple PE, entry into the enclosure, length outside the enclosure, **alternative cross-section**
  (`14 AWG`, `250 kcmil`, beside the mm²; also for each conductor), "Automatically generated" box;
- "Create part…": a part for a prefabricated cable, written to the profile.

**Window › Navigators › Cable navigator** lists the cables of the project, with their conductors and the pages
they pass through.

### Automatic cables {#cables-automatiques}

**Project › Generate cables…** cables in one go the connections that **change mounting location** (from an enclosure
`+S01` to the field `+FELD`), on the given pages or in the whole project:

- the connections between the same two devices go into **one cable**; an existing cable between them with enough free
  conductors is completed (box "Only complete existing cables": nothing is created);
- the **part** is the one given, otherwise the smallest cable of the profile with enough conductors (green-yellow for
  PE, sufficient cross-section; a cable without PE when no connection is PE);
- the cable takes the next free tag (`-W3`) in the structure of the page, an oblique **definition line** is drawn
  across its connections and the conductors are assigned;
- a connection that no line can cut alone (segment shared with other connections, too short) is left out: the message
  names it, place that cable by hand.

Generated cables are marked **automatic**. **Project › Delete automatic cables…** removes them (lines and conductors
included) to run the generation again differently; a cable whose "Automatically generated" box is cleared in its
settings becomes manual and stays. Everything is undone in one step (<kbd>Ctrl+Z</kbd>). Command line:
`tableau cable generer` and `tableau cable supprimer-automatiques`.

## Topology between enclosures {#topologie-entre-armoires}

Like the EPLAN Topology module, a **topology page** (page type "topology (site plan)", to scale: 1:100 by default)
carries the **network** through which cables and wires run between the enclosures and the field. Cable lengths follow
from it.

1. Create the page (**+ Page**, type topology). A background plan can be imported as DXF (**File › Import › DXF into the page…**).
2. **Insert › Topology** (or the toolbar of the page):
   - **Structure routing point**: click the place of an enclosure or location, then choose the structure (`+S01`). It
     stands for all the devices of that structure (the most specific wins: `+S01.R1` before `+S01`);
   - **Target (field device)**: click the place, then give the device; or drag the device from the navigator. The
     target comes before the structure point of its location;
   - **Routing point**: a node of the network (crossing, bend); placed on a path, it splits it;
   - **Topology routing path**: click its vertices; a click on a point or a target, a double-click or <kbd>Enter</kbd>
     ends it. An end left free gets a routing point.
3. Double-click an object (or right-click › **Topology object properties…**): designation (`PR1`, `CR1`…), entered
   **routing length** in metres (empty: drawn length × scale), **path type** (conduit, duct, cable tray…) and **usable
   cross-section** of the path (mm², for the fill rate).
4. **Project › Route the topology**: every connection of the schematic whose two ends fall at two places of the
   network takes the **shortest route**. A target attached to no path gets a generated path (dashed) to the nearest
   routing point.

**Lengths.** The length of a connection is that of the paths and points it runs through, plus the additional length of
the standard (`routage.longueur_supplementaire`) for a wire outside a cable. A **cable** follows the common route of
its conductors; its proposed length is: part routed in the departure enclosure + network + part routed in the arrival
enclosure, rounded up to the decimetre. It is written to the cable length unless you entered one by hand. The **length
outside the enclosure** entered in the cable settings remains possible: it then replaces that of the network.

**Window › Navigators › Topology navigator** shows the state of the routing (up to date, out of date: route again),
the network (ends, length and fill of each path) and the routed cables and connections (paths run through, length;
"no end in the network": a target or a structure point is missing; "no path between the ends"). A click goes to the
object on the page. The checks report a path with an unattached end (`topologie.chemin`) and an out-of-date routing
(`topologie.routage_perime`). The fill rate is displayed, not checked.

Reports: collections `chemins_topologie` and `routes_topologie`. The network follows XML export and import, macros,
page copy and undo; the routing itself is recomputed (Route). Two topology pages are not linked to each other. Command
line: `tableau topologie point`, `cible`, `chemin`, `modifier`, `supprimer`, `router` (`--etat`: look without
writing).

## Plugs (connectors) {#fiches-connecteurs}

A plug is a device (`-X3`) whose functions are **pins**: male, female, or a feed-through male-female
pair (the potential passes through, like a terminal). The pins come from the part, or are added with "+ pins".

Right-click › "Open plug": the list of pins with the external side, the internal side, the cable conductor
and the potential. "Pair…" pairs a male plug with a female plug of another device tag;
"Plug in…" plugs the plug of a prefabricated cable into a socket. "Sort…" puts the pins in numeric, alphanumeric or
page-based order, as for terminals. Command line: `tableau fiche trier` and `tableau fiche deplacer` (one pin to a
given rank).

**Window › Navigators › Plug navigator** lists them all.

## Reports {#rapports}

The terminal diagram, the cable diagram, the cable list and the plug diagram are reports: see
[Reports and parts lists](09-rapports-et-nomenclatures.md).
