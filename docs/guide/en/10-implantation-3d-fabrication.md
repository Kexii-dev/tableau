# Panel layout, 3D and manufacturing {#implantation-3d-et-fabrication}

The panel layout is the enclosure assembly drawn to scale, like the 2D panel layout of EPLAN and Pro Panel: enclosure,
mounting panel, rails, wire ducts, devices at their real dimensions. It yields the layout list, the wire lengths,
the 3D model and the drilling plans.

![A panel layout page](images/implantation.jpg)

## Creating the page {#creer-la-page}

**File › New page…**, type **panel layout**: choose the structure of the enclosure (`=A1+S01`), the scale (1:5) and
the view (front, door, left side, right side). The door and the sides are further pages of the same enclosure. The
"Panel layout" view of the Project panel leads there.

## Placing the enclosure, the mounting panel, the rails {#poser-l-armoire-la-plaque-les-rails}

The tools are in **Insert › Panel layout** and in the toolbar when a panel layout page is open:

| Tool | What you click |
|---|---|
| Enclosure | the top left corner, then the part (or the size) |
| Mounting panel | **inside the enclosure**: the panel is centred in it automatically; outside an enclosure, its top left corner; then the part (or the size) |
| Door | the top left corner; it takes the dimensions of the enclosure at that location, or of its part |
| Rail, Wire duct, Routing path | the start, then the suggested length and the part; <kbd>R</kbd> switches between horizontal and vertical before the click |
| Cut-out, Restricted area, Wiring opening, Routing range | the top left corner, then the size (a cut-out can be round or a free outline) |
| Cable entry | the centre of the cable gland |

**Snap and guides** (like snapping in EPLAN Pro Panel). While placing, the preview of the object follows the pointer
and snaps to the edges and centres of neighbouring objects (enclosure, mounting panel, rails, wire ducts, devices)
as soon as it comes close: a **dotted line** shows the alignment found, a **dimension** the gap to the nearest
neighbour or to the edge of the panel. Dragging a placed object (or a selection) snaps in the same way. Hold
<kbd>Alt</kbd> to place or move without snapping (only the grid of the status bar remains); when not placing,
<kbd>Alt</kbd> + drag pans the view, like the middle button.

**Rails, wire ducts, routing paths.** The start snaps to the edge of the panel, to the end or the edge of an existing
profile: three rails no longer start at 549.5, 552.5 and 555.5 mm. The preview suggests the length up to the opposite
edge of the panel, or up to the first rail or wire duct in the way ("438.5 mm → P1"): a vertical wire duct placed
below a horizontal one reaches the next one. The click opens the window with this length, and the **gap to the
previous profile** (the one above, or on the left for a vertical one): correct either one with the keyboard,
<kbd>Enter</kbd> confirms. With no panel or profile ahead, the suggested length is the last one entered.

**Centre, align, distribute.** Right-click a mounting panel › **Centre in the enclosure** re-centres a panel placed
by eye (whatever is on it follows). Several objects selected (<kbd>Shift</kbd> + click, or a rectangle): right-click
› **Align and distribute**, or **Edit › Align and distribute**: align left, right, top, bottom, centre horizontally
or vertically (on the rectangle that encloses the selection), distribute horizontally or vertically (the two
outermost stay, the gaps become equal; at least three objects). A rail takes its devices with it. Each command is a
single operation: <kbd>Ctrl+Z</kbd> undoes it in one go.

Once placed, the object stays selected and the tool closes, like a symbol placed in the schematic. With an object
selected: dragging moves it, <kbd>D</kbd> sets its length or size, <kbd>N</kbd> places an accessory on a rail (end
stop, end plate), <kbd>Del</kbd> deletes it. <kbd>R</kbd> or <kbd>Tab</kbd> switches a rail, a wire duct or a
routing path between horizontal and vertical around its start; a rail takes its devices and accessories with it, and
they rotate with it. An enclosure, a mounting panel, a cut-out cannot be rotated, and nothing is mirrored
(<kbd>M</kbd>). "Suggested accessories…" (right-click) places those that the part provides for.

The part can be changed after placing, as in the object properties of EPLAN Pro Panel: the **Properties** panel of a
selected object shows its type, its size and its part, and the **Change part…** button (also on right-click) opens
the same part selection as when placing; an empty field removes the part. The dimensions follow the part as when
placing: a rail or a wire duct takes the profile width of the part (its length and axis stay, and so do its
devices); an enclosure, a mounting panel, a door take its size, keeping the top left corner. Removing the part keeps
the size. <kbd>Ctrl+Z</kbd> undoes the change. A rail placed without a part drills nothing: giving it its part
(`TS35-7.5`, for example) makes its tapped holes appear in the machining, without placing it again. A routing path,
a routing range, a restricted area have no part.

### Busbar systems {#jeux-de-barres}

A **busbar system** (as in EPLAN Pro Panel) is placed like a rail: **Insert › Panel layout › Busbar system**, one
click for its start, then its length, its number of poles (1 to 5, 3 by default) and the part of the bar. <kbd>R</kbd>
makes it vertical. It can only be placed on a front view. It is drawn pole by pole (`L1`, `L2`, `L3`, `N`, `PE`) on
its supports and carries the designation `JB1`, `JB2`…

<kbd>D</kbd> on the selected busbar system (or the **Size…** button of the Properties panel) opens its settings:

| Setting | Meaning | Default |
|---|---|---|
| Length | length of the bars (mm), variable like that of a rail | the one given when placing |
| Poles | number of bars, 1 to 5 | 3 |
| Centre distance | distance between the axes of two bars (mm) | 60 |
| Supports | number of supports | automatic: one every 500 mm, at least two |
| Part of the supports | part counted once per support | none |
| Operating current | current (A) used to compute the losses | empty: losses not counted |

The **part** of the busbar system is that of the bar (**Change part…**): its dimensions `hauteur` and `profondeur`
give the height and thickness of a bar; without a part, 30 × 10 mm. The width of the system on the page follows the
number of poles and the centre distance; its axis does not move.

**Placing a device on the bars.** A device is placed on a busbar system as on a rail: click the device in the panel
layout navigator, then the bars. It slides along the bars and follows them when they move; **Line up without gaps to
the rail start / end** applies as well. Right-click the device › **Busbar adapter and poles…** gives it the part of its
adapter and the **poles it takes**. In 3D the device stands in front of the bars, raised by the depth of the adapter.

**Poles taken.** Like the Pro Panel adapter, placed on the bars it connects, a device takes poles of the system: a
1P circuit breaker on `L1`, a 2P on `L2-L3`, a 3P on `L1-L3`. The poles need not be consecutive: a phase + neutral
circuit breaker takes `L1+N` on an L1-L2-L3-N system, another one `L1+L3+N`. A consecutive range is written with a dash
(`L2-L3`), non-consecutive poles with `+` (`L1+N`); both can be combined when typing (`L1-L2+N`, rewritten `L1+L2+N`).
A repeated pole (`L1+L1`) or one beyond the system is refused. The device is centred across its poles when
they are consecutive (`L2-L3`: between L2 and L3); otherwise it is aligned on the **first** one (`L1+N`: on L1, like
the real adapter), on the page, in 3D, in
PDF and DXF. In the dialog the poles field is free text and lists the ranges, then the non-consecutive sets of the
system below it; empty: default. By default (“Default” in the dialog) it takes its own number of poles (attribute `nb_poles` of its
part, otherwise of its adapter) from `L1`; if that is unknown, or equals the system's, the device is centred on the
whole system. Poles are named `L1`, `L2`, `L3`, `N`, `PE`, top to bottom on a horizontal system, left to right on a
vertical one. The chosen poles stay when the device slides, when the system moves, turns or changes its number of poles.

**Bill of materials.** The bar is counted in metres: poles × length (a three-pole system of 600 mm: 1.8 m). The
supports are counted per piece, and each adapter with its device as long as the device sits on the bars.

**Losses.** With an operating current, the losses of the bars enter the thermal design of the enclosure (line
“busbar system” of the dissipation). Per metre of bar: the attribute `P_dissipee_m` of the part (W/m at
`I_admissible`), scaled by the square of the current; otherwise `resistance_lineique` (mΩ/m) × I²; otherwise the
resistivity of copper at 65 °C over the cross-section of the bar. At most three poles are loaded (neutral and PE do
not count).

**Checks.** `implantation.jeu_barres` (warning): a device overhangs the end of the bars; `implantation.adaptateur`
(information): a device sits on the bars without an adapter; `implantation.jeu_barres_poles` (warning): a device
takes poles the system does not have (it lost poles), or fewer poles than it has itself.

On the command line: `tableau implantation objet demo P1 31 jeu_barres 50 100 --longueur 600 --article acme:CU-30x10`,
`tableau implantation jeu-barres demo P1 31 JB1 --poles 4 --entraxe 40 --courant 400`,
`tableau implantation placer demo P1 31 --rail JB1 --adaptateur acme:SV-AD-63 -- -F1`,
`tableau implantation adaptateur demo P1 31 -- -F1 acme:SV-AD-63`, `tableau implantation poles demo P1 31 -- -F1 L3` (without poles: back to the default).

A bent copper bar (free shape, bending) does not exist: the busbar system is straight.

## Placing the devices {#placer-les-appareils}

**Window › Navigators › Panel layout navigator** lists the devices of the enclosure, placed or not. Click a device that
is not placed, then the page: on a rail, it snaps onto it; snapping also aligns it with the edges and centres of the
neighbouring devices (<kbd>Alt</kbd>: no snapping). A terminal strip is placed terminal by terminal, one after the
other. From the device navigator, right-click › "Place in the panel layout" does the same.

A placed device: drag it along the rail, <kbd>R</kbd> or <kbd>Tab</kbd> rotates it by a quarter turn
(<kbd>Shift+Tab</kbd> in the other direction). Right-click › "Show in the schematic" leads to its symbol; from the
schematic, "Go to" leads to its panel layout.

**Line up without gaps.** Right-click a rail (or a device placed on it) › **Line up without gaps to the rail start** or
**to the rail end** (also in **Edit › Align and distribute**): its devices and accessories close up against the chosen
end, in their order, with no gap. Mounting clearances stay (between two neighbours, the larger of the two); an end stop
keeps its place in the row. From the command line: `tableau implantation serrer PROFILE PROJECT R1` (`--vers fin`: to the end).

**Update part dimensions.** When the part of a device changes size (library updated, part exchanged), the check
"dimensions taken by default" reports it. **Edit › Update part dimensions** sets the selected devices, otherwise all
those of the page, to the current dimensions of their part (right-click a device: that one only). On a rail, the device
keeps its place along the rail; placed freely, it keeps its centre. A device placed with entered dimensions (part
without dimensions) does not change. From the command line: `tableau implantation dimensions PROFILE PROJECT 31` (followed by `-- -K1` for a single device).

The panel layout navigator also sets the **scale**, the **dimensions** and the **view** of the page.

With **dimensions**, as with EPLAN's automatic dimensioning: each rail gets a chain dimension of its devices (restarted
after each gap), and devices placed **off a rail** (on the mounting panel, the door) get **ordinate dimensions** from
the bottom left corner of their mounting surface, the origin of the drilling plan: left and right edges along the
bottom of the panel, bottom and top edges along its right side.

**Part without dimensions.** Like the dimensions dialog of EPLAN: click the device "part without dimensions" in the
navigator (or right-click › **Enter dimensions and place…**), enter width × height (before rotation), then click the
page. The placement keeps these dimensions; the part itself does not get them (complete it in the parts workshop for
other projects). On the command line: `tableau implantation placer … --largeur 20 --hauteur 30 -- -X2`.

### Locked areas {#zones-verrouillees}

A **restricted area** (Insert › Panel layout › Restricted area) has a scope: **drilling** (no machining may fall in
it, the default), **placing devices** (the locked area of EPLAN: for a roof cooler, a device mounted from the other
side, a reserve) or **both**. The scope is chosen when placing and changed with <kbd>D</kbd> on the selected area. A
placement area is crossed out; placing, dragging or rotating a device that would cut into it is refused with a
message. Whatever gets in otherwise (rail or panel moved, area drawn afterwards) is reported by the check "device
within a locked area" (`implantation.zone_verrouillee`). On the command line:
`tableau implantation zone PROFILE PROJECT PAGE Z1 --portee placement`.

### Enclosure legend {#legende-d-armoire}

At the scale of an A3 sheet, the full device tag of a small device becomes unreadable. Like the enclosure legend of
EPLAN, right-click a mounting panel (or a door) › **Enclosure legend…**:

- **window legend**: each device of the panel shows an **item number** (1, 2… from top to bottom, then from left to
  right) instead of its device tag, and a table item, device tag, part, description is drawn on the page, right of the
  panel (or at the X, Y entered, in real mm). It is printed with the page, in the language of the project;
- **page legend**: the numbers only; the legend comes out as a report (**Project › Reports**, form "Enclosure legend"
  of the demo profile: one page per panel, collection `legende`);
- **none**: the device tags are written, as before.

The numbers follow the layout: moving a device can change them (EPLAN keeps them until a renumbering). On the command
line: `tableau implantation legende PROFILE PROJECT PAGE P1 --mode fenetre` (without option: the list of items).

### Mounting clearances {#degagements-de-montage}

A part can ask for free space around it (top, bottom, left, right, in mm), for heat or access: these are its
**mounting clearances** (EPLAN's "Einbauabstände"), taken from the manufacturer data (EDZ) or entered in the part
workshop. In the panel layout:

- **View › Mounting clearances** shows or hides the blue hatched band around the devices that have some (editor
  display, not printed). While placing, the dashed outline of the device being placed shows its own.
- **When placing** on a rail, a device goes after the last one at the distance of the larger of the two facing
  clearances; snapping also catches a device on the edge of its neighbour's clearance. If a neighbour or a wire duct
  enters a clearance, both are outlined in red and the status bar says so.
- **The check** "device within a mounting clearance" (`implantation.degagement`, adjustable in **Tools › Checks and check scheme…**)
  reports a device, a rail accessory or a wire duct within the clearance of a device. Two clearances may overlap: the
  free space is shared.
- Right-click a placed device › **Mounting clearances…**: clearances of this placement only, front view before rotation
  (they turn with the device), or those of the part (box ticked). <kbd>Ctrl+Z</kbd> undoes it.
- **3D view**: the **Clearances** button shows them as transparent blue volumes.

On the command line: `tableau implantation degagements PROFILE PROJECT PAGE --haut 20 --gauche 10 -- -K1`.

### Importing devices from a spreadsheet {#importer-des-appareils-d-un-tableur}

A device list from a customer, an engineering office or another program is imported as with EPLAN's « Import device
data »: **File › Import › Devices from a spreadsheet…**, then the file (CSV or TXT, separator `;`, `,` or tab detected;
XLSX or XLSM workbook, first sheet). The dialog shows each **field** of the file (each column, named by the first row)
and the **property** it receives: the **field assignment scheme**. It is proposed from the names (« Device tag »,
« BMK », « Repère », « Part number », « Artikelnummer », « Text », « Terminal »…); change what does not fit, or leave
« (ignored) ».

- **device tag** (required): the full tag, `=A1+S01-K5`;
- **part**: `manufacturer:reference`, or the reference alone when a single part carries it; the part gives the
  functions of the device, as when it is created by hand;
- **function definition**: for a device without a part;
- **terminal designation**: several rows with the same tag and a terminal part give a terminal strip and its terminals;
- **device text**; and on the command line, `propriete:NAME` for a free property.

A device already present is **kept** (tick « take their text » to update its text); its part is never changed. An
unknown part or function definition, a tag refused by the standard, a duplicate row are **conflicts**: nothing is
written, the list is shown, and **Write the rows without conflict** imports the rest. Created devices are **unplaced**:
they wait in the panel layout navigator of their mounting location. <kbd>Ctrl+Z</kbd> undoes the import. A scheme can
be **kept in the project** under a name and chosen again at the next import.

On the command line: `tableau appareil importer PROFIL PROJET list.xlsx --champ BMK=repere --champ Artikel=article
--enregistrer Customer` (`--entetes 2` when the field names are on the second row, `--simuler` to see without writing).

## Routing the wires {#router-les-fils}

**Project › Route wires…** computes the path of each wire and each cable through the wire ducts, from one connection
point to the other: length, wire ducts passed through. The result feeds the list of routed wires and wire
harness manufacturing. After a move, the routing is marked as outdated: route again.

- **View › Drawn tracks** shows on the page the tracks imposed by hand.
- **Insert › Panel layout › Draw routing track** imposes the path of a wire, point by point. The status bar describes
  the keys: click for a point, <kbd>Enter</kbd> to confirm, <kbd>Esc</kbd> to quit.

**Wire processing.** **File › Export › Wires for a wire processing machine…** writes one file per wire machine of the
standard (`routage.machines_fils`), one line per routed wire: columns, separator and character set of the machine.
As in EPLAN, a wire shorter than the minimum length of the machine goes out at that length; a wire that is too long,
has a cross-section outside the limits or is not routed is not written, and the check reports it
(`implantation.fil_machine`). Each wire carries up to three **labeling texts** for its markers: at the source end, at
the target end and in the centre (`routage.reperes`; by default, the source end shows where the wire goes). They are
also in the list of routed wires (`repere_de`, `repere_vers`, `repere_milieu`). Command line:
`tableau implantation fils-machine PROFILE PROJECT --machine NAME`. The native formats of Komax, Schleuniger or
CadCabel are not written (not published); a Rittal Wire Terminal reads the CSV through an import template.

## Thermal design {#conception-thermique}

Like the thermal design of EPLAN Pro Panel, tableau adds up the **power dissipation** of the devices of each enclosure
and derives the **temperature rise** of the inside air (method of IEC/TR 60890, that of Rittal Therm):

- the power of a device is the **`P_dissipee`** attribute of its part (in W, imported from EDZ data or entered in the
  parts workshop), times its quantity and the **simultaneity factor** (0 to 1: the share of time it really heats).
  Only **placed** devices count; those placed without a value are listed;
- the enclosure is the mounting location of the panel layout page (`+S01`); its **dimensions** are those of the part
  of the enclosure placed in the front view (width, height, depth). Without depth, only the power is given.

**Project › Thermal design…** shows the balance of each enclosure: total power, effective surface `A`, temperature
rise, inside temperature, and the **cooling power to plan** when the permitted temperature is exceeded. Right-click the
enclosure › **Thermal design…** sets its **installation** (single, wall-mounted, first, last or middle of a row: the
cooling surface changes), the outside temperature (35 °C by default), the permitted inside temperature (40 °C) and the
simultaneity factor of the enclosure (1). Right-click a placed device › **Simultaneity factor…** gives it its own.

The check « enclosure too hot » (`implantation.thermique`) reports an inside temperature above the permitted one.
Reports have the collections `thermique` (one row per enclosure) and `dissipation` (one row per device). These are
reference values, as with EPLAN: the enclosure maker checks the climate control. Losses of bars and wires are not
counted.

**Hot spots.** **View › Power dissipation density** colours the placed devices by their power dissipation per area
(W/dm²), in five levels from green to red relative to the densest of the page (EPLAN's power dissipation density view;
hover a device for its values). The report names the **hot spot** and gives the losses of the **upper** and **lower
half** of the enclosure with the height of the dissipation centre. When the enclosure has thermal settings, the check
« unequal dissipation layout » (`implantation.thermique_repartition`, EPLAN's P026099) reports a half that dissipates
25 % more than the other: rearrange devices or add air guidance. The thermal settings of the enclosure follow in macros
and count in revisions.

On the command line: `tableau implantation thermique PROFIL PROJET --installation mural --t-ext 30 --detail`
(`--appareil=-G1=0.5` for the factor of one device).

## Enclosure weights {#poids-des-armoires}

Like the total weight of EPLAN Pro Panel, tableau adds up the **weight** (part attribute `poids`, in kg or g; the
import of EPLAN catalogues fills it from `P_ARTICLE_WEIGHT`) of what is mounted in each enclosure (mounting location):
the **placed** devices (with the quantity of the part), the enclosure itself, the mounting panel, the rails and wire
ducts **in proportion to their length** (a 300 mm rail cut from a 2 m bar of 0.6 kg weighs 0.09 kg) and the rail
accessories. Parts without weight are listed: the total is then incomplete. Wires and cables are not counted.

**Project › Enclosure weights…** shows the total of each enclosure; right-click the enclosure › **Enclosure
weight…** also lists the counted parts. Reports have the `poids` collection (one row per enclosure). On the command
line: `tableau implantation poids PROFIL PROJET --detail`.

## 3D view {#vue-3d}

**View › 3D view of the enclosure** opens the enclosure in 3D: drag to rotate, right-click or <kbd>Shift</kbd> + drag
to pan, wheel to zoom. The buttons open the door, show the routed wires, draw a track and export the model (glTF
`.glb` or STEP `.step`). <kbd>Esc</kbd> closes the view.

A device on a rail sits on the front face of its rail, at the depth of its part (measured above the rail). Its 3D
model, if it has one, may go into the rail with its hook: this is normal, and it is not a collision (collisions are
computed from the dimensions of the part). See [Creating and importing parts](19-atelier-articles.md).

![The enclosure in 3D](images/vue-3d.jpg)

## Machining and drilling plan {#usinages-et-plan-de-percage}

**View › Machining…** (or **File › Export › Machining…**) shows the holes, tapped holes and cut-outs of each part
(mounting panel, door, sides), dimensioned from the bottom left corner. You can output:

- the DXF of the part, a CSV, or everything in a `.zip`;
- the **drilling template as a PDF at 1:1** ("Drilling template PDF 1:1" button): the drilling plan of the part at
  actual size, to print at "actual size" (not fitted to the page) and lay on the sheet metal; on the command line,
  `--pdf FILE` (one page per part);
- the files of the chosen machine, in its coordinate system: ISO G-code, NC DXF, CSV, or a line template set in the
  standard. The native formats of Rittal Perforex and Steinhauer are not written; their software reads the DXF.
  For a DXF machine, the standard sets holes and threads like EPLAN's "Bohrungen" and "Gewinde" tabs (`dxf` of the
  machine): a point at the centre, the diameter text with a prefix (`D5.5`), a thread written at its core hole
  (M5 → 4.2 mm) or at its nominal diameter.

The fixings of a rail or a wire duct are spread evenly between the first and the last, placed at `bout` from the
ends, the `pas` of the template being the maximum spacing (400 mm wire duct: 30, 200, 370); `repartition: fixe` in
the template keeps a constant pitch, like EPLAN.

**Mounting check** (as in EPLAN): a device placed directly on an NC-relevant part (mounting panel, door), off any rail,
whose part has no drilling pattern is reported as information (`implantation.usinage_sans_gabarit`): nothing fixes it
or cuts it out of the sheet. Give the part a drilling pattern, or place the device on a rail.

A restricted area reports any hole that cuts into it; those of a rail or a wire duct are moved just outside the area
when there is room.
