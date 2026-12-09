# Symbols and devices {#symboles-et-appareils}

As in EPLAN, a distinction is made between the **device** (the relay `-K1`, with its part) and its **functions** (the
coil, the contacts). Each function is drawn as a **symbol** on a page. A device can therefore appear on several
pages; cross-references link its symbols (see [Cross-references](08-renvois-croises.md)).

## Creating a device {#creer-un-appareil}

**Insert › New device…**:

- **Part**: type a part number, a designation or a manufacturer; the list offers the parts of the catalogue.
  The part number alone (`MCB-C10-1P` for `volta:MCB-C10-1P`) is enough if only one manufacturer uses it; otherwise,
  the message lists the possible codes.
- **Structure**: for example `=A1+S01`.
- **Device tag**: leave it empty, the next free one is suggested (`-K2`).
- **Label**: the function text ("Pump 1").

The device receives the functions of its part: a relay has a coil and contacts, a circuit breaker its poles, a PLC
its inputs and outputs.

## Placing a symbol {#poser-un-symbole}

1. Open the **Navigators** tab of the left panel: each device shows its functions there. A placed function
   shows the pages where it is (`/2`, `/4`): a click takes you there.
2. Click a function that is not placed. If there are several possible symbols (or a symbol macro), the
   "Symbol selection" window lets you choose.
3. Click on the page to place the symbol. Before clicking: <kbd>Tab</kbd> changes the variant (A to H),
   <kbd>R</kbd> rotates, <kbd>M</kbd> mirrors, <kbd>Esc</kbd> cancels.

You can also **drag** a function from the navigator onto the page. A function without a symbol is placed as a
**black box**.

Connection points that face each other on the same line connect by themselves (see
[Connections](05-liaisons-et-potentiels.md)).

### Alignment guides {#reperes-d-alignement}

While the symbol follows the pointer, each of its connection points carries a small circle, and a **dotted
line** links it to the point on the page aligned with it (same row or same column) in the direction in which its
connection leaves: port of another symbol, angle or T, interruption point, terminal, black box point, potential, end of
a connection line.

- **Green**: the two points face each other and nothing separates them, they **will connect** as soon as you click.
- **Pink**: simple alignment (the target point does not face the symbol, or another point lies between the two).
- No line: the point is aligned with nothing. A point offset by 2.5 mm does not connect.

Very close to an alignment (a few pixels, less than half a grid step), the symbol **snaps** to it: useful with a
5 or 10 mm grid. Elsewhere it follows the grid. Holding <kbd>Alt</kbd>: grid only, without guides or snapping
(<kbd>Alt</kbd> + click still places). The guides also apply to a macro, an angle, a T, a double
junction and an interruption point being placed.

![Device navigator and schematic page](images/schema.jpg)

## Placing the symbol first {#poser-un-symbole-d-abord}

As in EPLAN, you can also start from the **symbol**: the device and its function are created on placement.

1. **Insert › Symbol…** (or **Insert › Insert center…**) opens the **Insert** tab of the left panel: the insert
   center lists the **symbols** of the library for the page type, the **parts** and the **macros**, with a search, a
   filter by category (function definition, part category, macro type) and your **favorites** (the star ☆ in front of
   each line).
2. Click a symbol, then the page. Before clicking: <kbd>Tab</kbd>, <kbd>R</kbd> and <kbd>M</kbd> change the variant,
   as for a function.
3. The **Properties** window opens with the DT **proposed** by numbering: the letter of the symbol's function
   definition (a coil: `K`), then the next free number in the page's structure (`=A1+S01-K3`). Change it if needed
   and enter the function text; **OK** places the symbol.
4. The tool stays armed: **each click places the same symbol with the next DT** (`-K4`, `-K5`…). <kbd>Esc</kbd> ends.

A **DT that already exists** adds the symbol to that device: a contact placed with `-K1` becomes a contact of `-K1`
(the still free function of its part if there is one, otherwise an auxiliary function). A **part** chosen in the
center creates the device with that part and places its main function; a **macro** is inserted as from the
**Macros** tab.

The device, its function and the symbol are one operation: **Edit › Undo** removes them together. If the profile
does not know which letter to give the definition, the DT must be entered. On the command line:
`tableau symbole placer demo P1 21 100 50 --symbole bobine --texte "Pump 1"` (without DT: proposed).

You can also **drag** a line of the insert center onto the page: the symbol (or part) is placed under the pointer,
the Properties window opens, then the tool stays armed as after a click. <kbd>Enter</kbd> on a line is the same as a
click. The **All** entry of the "Show" choice searches symbols, parts and macros at once.

The search understands the **operators** of EPLAN's insert center (case and accents ignored):

- `relais 24`: lines that contain "relais" **and** "24";
- `bobine | voyant`: "bobine" **or** "voyant";
- `relais -48`: "relais" **without** "48";
- `RL-*-1W`, `RL-2?-1W`: placeholders, `*` any characters, `?` a single character;
- `"contact"`: the exact term ("contact NO", not "contacteur").

## Changing a placed symbol {#modifier-un-symbole-pose}

Click the symbol with the selection tool (<kbd>S</kbd>):

- drag: move it (snapped to the grid), with the same [alignment guides](#reperes-d-alignement) and the
  same snapping as when placing (<kbd>Alt</kbd> while dragging: grid only); a selection of several objects is
  dragged as a block, with the guides of all its points;
- <kbd>R</kbd> rotate, <kbd>M</kbd> mirror, <kbd>Tab</kbd> next variant (<kbd>Shift+Tab</kbd> the previous one);
- <kbd>Del</kbd> delete it (the function stays in the device, not placed);
- <kbd>Shift</kbd> + click adds an object to or removes it from the selection; a rectangle dragged in empty space
  selects several objects.

Right-clicking the symbol gives the rest:

- "Properties…": the Properties panel (device tag, type, part, cross-references);
- "Device properties…": label, structure, user-defined properties, part;
- "Rename device tag…" (<kbd>F2</kbd>): refused if the device tag is already taken; the field's "Find new device tag"
  button (Ctrl+N in EPLAN, reserved by browsers) puts in the next free counter of its letter in its structure (`-K1` →
  `-K4` if `-K2` and `-K3` exist); command line `tableau appareil nouveau-repere demo P1 -- -K1` (`--renommer`
  applies it);
- "Change part…";
- "Exchange symbol…": another symbol of the same function (EPLAN's "Exchange symbol");
- "Variant": A to H, depending on what the symbol allows;
- "Go to": the other symbols of the same device, its panel layout, the navigator;
- "Graphical representation": a mere drawing, evaluated like an external representation (out of the connection
  list, checks and parts list); the navigator marks it "graph.". Command line:
  `tableau appareil representation demo P1 -- -K1 graphique` (or `normale`, `externe`);
- "External representation": the function is left out of the connection list, the checks and the parts list (a
  device drawn for information, as in EPLAN);
- "Text arrangement…": part number written or not, vertical text (read from bottom to top), each
  "as in the standard", yes or no; "Put the texts back in their default place" cancels an offset;
- "Shift texts": see below.

## Properties written next to the symbol {#proprietes-ecrites-pres-du-symbole}

Like the EPLAN "Display" tab, "Text arrangement…" (right click on a symbol) chooses which properties of the function
are written next to the symbol, and in which order:

- device tag, PLC address and symbolic address, part number, cross-references (the default);
- function text (in the project language; without its own text, the main function takes the device's);
- technical characteristics (the `technique` property of the function, otherwise of the device);
- connection point designations (`A1 A2`);
- any free property of the function or the device, with its value in the list;
- the **block properties** of the standard ("Block …" in the list), like EPLAN's block properties: several properties
  formatted together on one line (e.g. "24VDC / IP54": control voltage and degree of protection). They are defined in
  the profile.

Tick the properties to write and order them with ↑ ↓ (or <kbd>Alt</kbd> + arrow). With "Properties from the
standard" ticked and the list unchanged, the symbol follows the standard, and its later changes. An empty property
writes nothing; a text on several lines (line break or `¶`) writes several lines.

The properties form a block: "Block position" puts it right of the symbol (default), left, above or below; "Line
alignment" aligns the lines left, centred or right. The PDF and the DXF take the block as it is on screen. The default
comes from the standard (`affichage.proprietes`, `affichage.position`, `affichage.alignement`); a black box always
follows the standard.

## Overlapping texts {#textes-qui-se-chevauchent}

The device tag, the part and the cross-references of a symbol are written to its right. When symbols are close
together, these texts can overlap or run over a line (a connection, the neighbouring symbol): the
"overlapping texts" check reports them (see [Checks](11-controles.md)).

**Edit › Shift texts** repositions them automatically, the way you move the property arrangement in
EPLAN: for each symbol in conflict, tableau tries places around it (to the right, sliding down or
up, to the left, above, below; written vertically for a terminal) and keeps the nearest one that no longer touches
anything. Without a selection, the whole page is processed; with a selection, only the chosen symbols. It is
also available by right-clicking a symbol, a selection, the empty page or a page in the tree. It is a single
operation: <kbd>Ctrl+Z</kbd> restores all the texts at once. A text for which no free place is found stays where it
is; the number of remaining conflicts is shown in the status bar.

## Exchanging the tags of two devices {#echanger-les-reperes-de-deux-appareils}

As EPLAN's "Exchange DT": choose **two devices** in the navigator (<kbd>Ctrl</kbd> + click), or two symbols of two
devices on the page (<kbd>Shift</kbd> + click), then right-click › "Exchange device tags". Each takes the **full DT**
of the other (structure included), with no temporary tag. Subordinate tags follow their device (`-K1-X1` becomes
`-K2-X1`); both tags then count as "set by hand", so numbering does not undo the exchange. One operation: **Edit ›
Undo** reverses it. A device nested in a black box is not exchanged. Command line: `tableau appareil echanger demo P1 -- -K1 -K2`.

## Adding an unplaced function {#ajouter-une-fonction-non-placee}

Right-click a device in the navigator › "New function…" (EPLAN's navigator "New"): choose the **function definition**
(NO contact, indicator light, pole…), an optional name and designation. The function is added to the device **without
a symbol**; place it afterwards like the others (drag, "Place on the page"). It is the main function if its definition
is and the device has none yet, otherwise auxiliary. Terminals, cores and pins have their own command. Command line:
`tableau appareil fonction demo P1 --designation 2 -- -K1 contact_no`.

## Device selection {#selection-d-appareils}

Right-click a device (navigator or symbol) › "Device selection…": the **parts that match the functions already
there**, closest first:

- "same functions": the part's function template has exactly these definitions;
- "+n free function(s)": it has them all, plus others to place later;
- "same group": failing that, the same function types (another NO contact).

The chosen part is assigned as with "Change part…". Parts hidden in the parts workshop are not offered. Command line:
`tableau appareil selection demo P1 -- -K1`.

## Numbering device tags {#numeroter-les-reperes}

**Project › Number device tags…** gives device tags to the devices according to the profile's rule (per page, per
structure or in reading order). Choose the pages (empty: the whole project) and the mode:

- "only device tags to assign, off-syntax or duplicated";
- "all device tags (except manually set ones)".

A preview shows each change (`-K? → -K3`) before applying it. From the navigator, right-clicking a few devices
numbers only those.

## Changing several devices at once {#modifier-plusieurs-appareils-a-la-fois}

In the device navigator, **List** view: choose rows (<kbd>Ctrl</kbd> + click),
then **Edit › Bulk edit…**. Each field shows the common value or <<Different values>>; only the
checked fields are written, on all the rows.

## Copy, paste, duplicate {#copier-coller-dupliquer}

<kbd>Ctrl+C</kbd> then <kbd>Ctrl+V</kbd> pastes at the pointer, <kbd>Ctrl+D</kbd> duplicates in place, <kbd>Ctrl+X</kbd>
cuts. You can copy between pages and between projects of the same profile. What happens to the device tags of the
pasted devices is set with **Edit › Insert mode…**:

- "Do not change": the device tag stays;
- "Number": the first free device tag (`-F1` becomes `-F23`);
- "Number with “?” flag": `-F1` becomes `-?F23`, to be reworked later.

## Black box and device tag adoption {#boite-noire-et-reprise-du-repere}

- **Insert › Black box** (<kbd>B</kbd>): a box of any size for a device without a symbol. Once
  placed: <kbd>D</kbd> its size, <kbd>N</kbd> a new connection point, <kbd>S</kbd> a symbol in the box.
- **Insert › Adopt device tag** (<kbd>H</kbd>): a symbol without a device tag adopts the one of the symbol to its left,
  or of the black box around it.

## PLCs {#automates}

A PLC card is a device (`-A1`). Right-click the device in the navigator › "Open card":
the list of its points with address, symbolic address and function text. "Address" assigns the addresses in sequence,
"Station" sets the CPU, the rack and the slot, "Overview…" places the overview of the card on a
page. Bus ports are connected from the bus navigator.

**PLC navigator** (Window › Navigators, or Project › PLC): every PLC point of the project, all cards and all CPUs,
with station, CPU, rack, slot, address, symbolic address, function text, channel and connection. Sorting by card,
address, channel or rack gives the views of the EPLAN PLC navigator; double-click a point to enter its address,
symbolic address, text or channel. On the selection:

- **Automatic symbolic addresses**: from each point, tableau follows the connections through terminals and plugs to
  the connected sensor or actuator and makes its symbolic address from it. The format takes `{nom}` (`B1`, default),
  `{identifiant}` (`-B1`), `{repere}`, `{point}`, `{adresse}`, `{carte}`; special characters become `_`. A symbolic
  address already entered is kept (unless "Replace"), a duplicate in the station is reported and not written.
- **Move PLC inputs/outputs**: the symbolic address, the function text and the schematic representations go to
  another point of the same signal type (two chosen points are swapped); the address and the channel stay with the
  physical point, the overview keeps the card. "Whole channel" moves every point of a channel to another channel of
  the same make-up. A point drawn in the PLC box does not change card (draw it alone, with its symbol).

**Marked for deletion** (as in EPLAN): the AutomationML import deletes nothing; a card or point of the project missing
from the file is marked. The PLC navigator strikes it through (column "Marked for deletion"), the assignment list shows
it and the check `automate.a_supprimer` reports it. Delete it, or right-click › **Keep (clear the mark)**; an import
that contains it again clears the mark. On the command line: `tableau automate point … -A1:Q1 --a-supprimer non`
(`automate regler … --a-supprimer` for a card).

**Assignment list** (Project › PLC): "Export the assignment list" writes the list for the PLC software as SDF, SEQ
or ASC (STEP 7) or as CSV; "Import an assignment list" reads these formats and matches each line to a point by its
address (applied / ignored / conflict report before writing). Exporting, completing in the PLC software and
importing again synchronizes symbolic addresses and texts. In report forms, the `appareils` collection gives each
device its connected PLC point (`point_automate`, `adresse_automate`, `mnemonique_automate`, `texte_automate`).

## Deleting a device {#supprimer-un-appareil}

<kbd>Del</kbd> on a symbol deletes only that symbol. To delete the whole device, with all its symbols:
right-click the device in the navigator › "Delete…".

## Symbol editor {#editeur-de-symboles}

A library symbol is drawn in the editor, without writing SVG or YAML, as in the symbol editor of EPLAN. It opens with
**Tools › Symbol editor…**, with or without an open project (without a project: the first profile of the database).
The window has three columns:

- on the left, the **symbol library** of the profile (search by code or name): a click opens the symbol, a right-click
  offers to open it, copy it under a new code, delete it or revert to the original;
- in the centre, the **drawing** on the grid of the symbol (2.5 mm by default): the cross marks the insertion point
  (0 ; 0), the dashed frame is the symbol frame, ports are green with their direction;
- on the right, the **properties**: those of the selection, the **variant** shown, then those of the symbol (code,
  function definition, name in each language of the profile, IEC 60617 reference, representation, grid, allowed
  variants A to H, frame) and the table of connection points.

**Drawing.** The tools are in the toolbar and in the Insert menu of the window, each with its key: line (G),
rectangle (U), circle (C), ellipse (E), circular arc (A), polyline (Y), free curve (B), text (T) and connection
point (P); S returns to selection. A line, a rectangle, a circle and an ellipse (its centre, then a corner of the
enclosing rectangle) take two clicks or a drag; an arc takes three clicks (centre, start, end, clockwise); a polyline
is drawn vertex by vertex, finished with a double-click or Enter, closed by clicking the first vertex. A **free
curve** is drawn the same way, anchor point by anchor point: the editor turns it into a smooth Bézier curve, whose
handles then set its shape. Points snap to a fraction of the grid, chosen in the status bar. The wheel zooms; the middle button, or Alt
while dragging, pans the view.

**Editing.** A click selects, Shift + click adds, dragging on empty space box-selects. The selection is moved with
the mouse or the arrow keys, copied, duplicated and deleted (<kbd>Del</kbd>); the handles of a single shape change
its points, and its dimensions are entered on the right (solid, dashed, dotted or dash-dot line; filled or empty).
A free curve shows two kinds of handles: round ones, its anchor points (which carry their control points along);
square ones, its control points, linked by a dashed line to the point they steer. <kbd>Ctrl+Z</kbd> undoes and
<kbd>Ctrl+Y</kbd> redoes each change, properties included. The status bar says "Modified" as long as the symbol
differs from what is saved: undoing back to the saved state returns it to "Saved". A right-click opens the menu of
the object under the pointer. Ellipses and Bézier paths of an existing symbol (hand-written, imported) open as
editable shapes. An element the editor cannot redraw (group, transform, multi-part path or path mixing arcs and
curves) is kept as is: it can be moved and deleted.

**Variants.** A symbol is placed in eight variants, as in EPLAN: A to D rotated by 0, 90, 180 and 270°, E to H the
same mirrored; the "Allowed variants" boxes say which. The "Variant shown" list in the right panel (or the
**Variant** menu) picks the one you see:

- **A** is the base drawing, the one you draw;
- another variant shows by default the **base drawing rotated and mirrored**, read-only (dimmed): this is what the
  page will display. "Create its own drawing" turns it into a separate drawing that you retouch freely (a text set
  upright again, a detail moved); "Remove its own drawing" returns to the transformed base drawing;
- the connection points remain those of variant A: on another variant they are shown at their oriented place, and
  can be neither placed nor moved;
- the **transformation point** of a variant (x ; y from the insertion point) is the point that stays in place when a
  placed symbol takes this variant; a diamond marks it on the drawing;
- **Contact image** is the small drawing of the contact (frame 2.5 mm high) shown before its designations in the
  contact image of a coil; "Create its own drawing" starts one.

Unticking an allowed variant removes its own drawing and its transformation point (Ctrl+Z brings them back).

**Connection points.** Tool P places a port on the grid; it takes the first logical point of the function definition
that is still free, and the direction of the side of the drawing where it sits. Its name, position, direction (up,
down, left, right: the side the connection comes from) and logical point are changed on the right or with a
right-click. The placed symbol connects to the others through its ports.

**Saving.** "Check" verifies the symbol as when the library is loaded and shows the YAML that will be written. "Save
to profile" writes it to `bibliotheque/symboles/editeur.yaml` of the profile and reloads the library: the symbol can
be placed right away, and the pages that use it follow. A symbol defined in another file of the profile is never
rewritten: after confirmation, the editor version **overrides** it ("overridden" badge in the list), and "Revert to
the original…" removes it. Deleting a symbol placed in projects asks for confirmation. Without the right to write the
library, or on a read-only profile, the editor opens read-only.

The IEC 60617 reference is only a number: drawing the symbol is up to you, the normative drawing is not supplied.
Current limit: in the own drawing of a rotated variant, a text keeps its reading direction (on the page, without an
own drawing, it rotates with the symbol).
