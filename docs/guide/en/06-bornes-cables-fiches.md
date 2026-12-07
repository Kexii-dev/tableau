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
- "Settings…": multiple PE, entry into the enclosure, length outside the enclosure;
- "Create part…": a part for a prefabricated cable, written to the profile.

**Window › Navigators › Cable navigator** lists the cables of the project, with their conductors and the pages
they pass through.

## Plugs (connectors) {#fiches-connecteurs}

A plug is a device (`-X3`) whose functions are **pins**: male, female, or a feed-through male-female
pair (the potential passes through, like a terminal). The pins come from the part, or are added with "+ pins".

Right-click › "Open plug": the list of pins with the external side, the internal side, the cable conductor
and the potential. "Pair…" pairs a male plug with a female plug of another device tag;
"Plug in…" plugs the plug of a prefabricated cable into a socket.

**Window › Navigators › Plug navigator** lists them all.

## Reports {#rapports}

The terminal diagram, the cable diagram, the cable list and the plug diagram are reports: see
[Reports and parts lists](09-rapports-et-nomenclatures.md).
