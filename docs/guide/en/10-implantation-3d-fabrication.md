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

## Placing the devices {#placer-les-appareils}

**Window › Navigators › Panel layout navigator** lists the devices of the enclosure, placed or not. Click a device that
is not placed, then the page: on a rail, it snaps onto it; snapping also aligns it with the edges and centres of the
neighbouring devices (<kbd>Alt</kbd>: no snapping). A terminal strip is placed terminal by terminal, one after the
other. From the device navigator, right-click › "Place in the panel layout" does the same.

A placed device: drag it along the rail, <kbd>R</kbd> or <kbd>Tab</kbd> rotates it by a quarter turn
(<kbd>Shift+Tab</kbd> in the other direction). Right-click › "Show in the schematic" leads to its symbol; from the
schematic, "Go to" leads to its panel layout.

The panel layout navigator also sets the **scale**, the **dimensions** and the **view** of the page.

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

## Routing the wires {#router-les-fils}

**Project › Route wires…** computes the path of each wire and each cable through the wire ducts, from one connection
point to the other: length, wire ducts passed through. The result feeds the list of routed wires and wire
harness manufacturing. After a move, the routing is marked as outdated: route again.

- **View › Drawn tracks** shows on the page the tracks imposed by hand.
- **Insert › Panel layout › Draw routing track** imposes the path of a wire, point by point. The status bar describes
  the keys: click for a point, <kbd>Enter</kbd> to confirm, <kbd>Esc</kbd> to quit.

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
- the files of the chosen machine, in its coordinate system: ISO G-code, NC DXF, CSV, or a line template set in the
  standard. The native formats of Rittal Perforex and Steinhauer are not written; their software reads the DXF.

The fixings of a rail or a wire duct are spread evenly between the first and the last, placed at `bout` from the
ends, the `pas` of the template being the maximum spacing (400 mm wire duct: 30, 200, 370); `repartition: fixe` in
the template keeps a constant pitch, like EPLAN.

A restricted area reports any hole that cuts into it; those of a rail or a wire duct are moved just outside the area
when there is room.
