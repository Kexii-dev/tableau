# Creating and importing parts {#creer-et-importer-des-articles}

A device is placed at its real dimensions, with its connection points and its 3D model, only if its part is
complete. The **part workshop** builds up the parts database of the profile from the editor, like the parts
management of EPLAN, and goes further when you have **no file from the manufacturer**: you draw the part, in 3D, with
a few parameters or by tracing its side profile.

It opens with **Tools › Part workshop…**, with or without an open project (without a project: the first profile of
the database). The window has three columns:

- on the left, the **parts** of the profile (search by part number or description);
- in the centre, the **3D preview** and, for a drawn profile, the side profile editor;
- on the right, the **data** of the part in five tabs: Shape, Part, Connections, Drilling, Accessories; at the
  bottom, "Check" and "Save to the profile".

Below the title, a blue banner says what has just happened: file added, new part, format refused (in red). It stays
displayed until the next message.

## Where to put a file {#ou-mettre-un-fichier}

Two kinds of files, two places:

| You have… | Where to put it | What happens |
|---|---|---|
| the **3D model** of a device (STEP `.stp` or `.step`, glb, STL) | **Shape** tab, **3D model** section: "Choose a 3D file…", or drop the file into the dotted frame | the **open part** takes this model; its dimensions are read from the model |
| a **manufacturer file** (EDZ, BMEcat, EPLAN XML, CADENAS `.zip` package) | **New part ▾ › From a manufacturer file (EDZ, BMEcat)…** | a **new part** opens with the data of the file |

You can also drop a file anywhere on the window. While you drag it, a frame recalls the rule: a 3D model goes to the
open part, a manufacturer file opens a new part. Any other file (PDF, image…) is refused; the message gives the list
of accepted formats.

Nothing is written to the profile before "Save to the profile".

### The 3D model section {#la-section-modele-3d}

It is at the top of the Shape tab. It shows:

- the **file** of the part: its name, its size, its kind (manufacturer STEP, glb, STL) and whether it is already saved
  or not yet;
- **Choose a 3D file…** (or **Replace the file…**) and the "or drop the 3D file here" frame;
- **Rotation (quarter turns)**: x, y or z + 90°, to straighten a model lying on its side (see below);
- **Remove the model**: the part no longer has a 3D model; when saved, it is drawn as a box with its dimensions.

Without a model, the section says so: the part is a **box with its dimensions**. You then choose the manufacturer's 3D
file, or a **template** that draws the model ("Template" list just below). A 3D file chosen replaces the template.

### The New part ▾ menu {#le-menu-nouvel-article}

- **Empty**: a box with the dimensions, data to fill in;
- **From a manufacturer file (EDZ, BMEcat)…**: see [Importing a manufacturer file](#importer-un-fichier-du-fabricant);
- **From a 3D model (STEP, glb, STL)…**: a new part with the dimensions of the model;
- **Copy the open part**: same data and same 3D model; type a new part number (Part tab), then save. This is the way
  to derive a part from another file of the profile;
- then the **templates** (see [Drawing a part without a file](#dessiner-un-article-sans-fichier)).

## Where the part is written {#ou-l-article-est-ecrit}

The workshop writes to the **profile folder**, the one recorded by `tableau profil charger` (like a created macro, see
[Macros](07-macros.md)):

- the part in `bibliotheque/articles/atelier.yaml` (a new manufacturer is added there);
- its 3D model in `bibliotheque/modeles_3d/atelier/<fabricant>-<référence>.glb` (or the imported file);
- the drawing parameters in `bibliotheque/articles/atelier.json`, to reopen and redraw it.

Then the library is **reloaded**: the part can be placed right away in a schematic or a panel layout, and the 3D view
of the enclosure shows its model. These files are to be versioned with the rest of the profile.

Safety rules:

- the editor must be started in write mode (`tableau api --ecriture`) and the user must have the
  `bibliotheque.ecrire` right; otherwise the button is greyed out and its tooltip says why (profile folder unknown,
  missing or write-protected);
- the part is **validated before being written**; if the library does not reload, everything is restored;
- a part already in `atelier.yaml` is replaced only after confirmation;
- a part defined in **another file** of the profile (entered by hand, imported from a catalogue) is **never
  rewritten** from the workshop: its data opens read-only; save it under another part number to derive a new part
  from it.

## Filling in the data {#remplir-la-fiche}

**Part tab**: manufacturer (chosen from the list, or "New manufacturer…" with its code and name), part number,
descriptions in French, German and English, category (those of the profile are offered; its first segment gives the
letter of the device tag, see [Symbols and devices](04-symboles-et-appareils.md)), mounting (DIN rail 35, screwed,
door…), dimensions, clearances, attributes (`In` = `16 A`, `Un` = `230 V AC`…) and notes.

**Connections tab**: the **connection points** (designation and position in mm: `x` from the left, `y` from the
bottom of the front face, depth behind it) and the **function template**: for each function, its definition
(terminal, power pole, contact, coil…) and, for each logical point of the definition, the designation of the
connection point. One function is the main one.

**Drilling tab**: the drilling template of the part (holes, tapped holes, round or rectangular cut-outs), in mm from
the bottom left corner of the part seen from the front; for a rail or a wire duct, the repeat pitch.

**Accessories tab**: parts added to the bill of materials with it (end plate, end stop…), and suggested when it is
placed on a rail.

"Check" checks the part as when the profile is loaded (schema, then library checks) and shows the YAML that will be
written, without writing anything.

## Drawing a part without a file {#dessiner-un-article-sans-fichier}

"New part ▾" offers, under "Draw with a template", **trade templates**; in the Shape tab, the "Template" list
changes the one of the open part. Each one draws the 3D model live and suggests what it knows: dimensions, mounting,
category, connection points, functions and drilling; everything remains editable in the data.

| Template | Parameters |
|---|---|
| Rail terminal block | width, height, depth, number of points at the top and at the bottom, colours; points 1 at the top, 2 at the bottom, then the additional conductors (auxiliary function, like EPLAN) |
| DIN modular device | number of 17.5 or 18 mm modules, height 85 or 90, depth, type (circuit breaker, RCD, switch disconnector, contactor, auxiliary block), terminals at the top and at the bottom; one pole per module |
| Screwed housing | dimensions, fixing holes (Ø, edge distance), terminals; drilling template for the four holes |
| DIN rail power supply | dimensions, output voltage and current; terminals L, N, PE at the top, + and − at the bottom |
| Ø 22 push button or pilot light | push button, pilot light or emergency stop, bezel, contact blocks (13-14, 23-24…); Ø 22.3 cut-out in the door |
| Cable gland | M12 to M63, thread length; through cut-out |
| DIN rail | length, profile 35 × 7.5, 35 × 15 or 15 × 5.5; repeated tapped fixing holes |
| Wire duct | length, width, depth, finger pitch; usable cross-section for routing |
| Drawn profile | see below |

The dimensions of a drawn part come from the drawing: you change the parameters in the Shape tab, not the dimensions.

### Drawn profile {#profil-dessine}

For a device that the templates do not cover, you draw its **side profile**, which is then extruded over the width:
the "stepped" shape of a modular device, with the rail notch at the back, starts from the suggested DIN 43880 template.

- on the left the back (the rail is drawn dotted), on the right the front face; grid in mm, snapping to 0.5 mm
  (to 0.1 mm while holding Alt);
- dragging a vertex moves it; a click on a side adds a vertex; a double-click deletes it; the arrow keys move it by
  0.5 mm; its coordinates are entered below the drawing;
- each side shows its length, the profile its overall depth and height;
- "DIN template", "Rectangle", "New outline" (click the vertices, then the first one to close) and
  "Mirror top/bottom";
- a self-intersecting outline is refused, with the sides concerned.

The width, the colour, the colour of the front face, a toggle and the mounting are set in the Shape tab.

## Placing the points and the drillings on the model {#poser-les-points-et-les-percages-sur-le-modele}

In the 3D preview: dragging rotates the view, right-click or Shift + drag pans it, the wheel zooms; "Front", "Top",
"Side", "Iso" and "Fit" give the standard views. "Dimensions", "Ghost rail", "Points" and "Drillings" show or hide
the overall dimensions, the DIN rail 35 (and the panel) behind the device, the named connection points and the
drilling template (in red, in the mounting plane).

- "Place a point": each click on the model places the connection point chosen in the Connections tab (or the next
  one), snapped to 0.5 mm; the clicks follow one another, Esc ends.
- "Place a drilling": the view switches to the front, the model becomes translucent; each click in the mounting plane
  places a machining.

## Importing a manufacturer file {#importer-un-fichier-du-fabricant}

**New part ▾ › From a manufacturer file (EDZ, BMEcat)…**, or the file dropped on the window. Formats: EDZ (EPLAN
Data Portal), CADENAS package (the `.zip` that contains the EDZ), BMEcat or EPLAN parts management XML.

- A **new part** opens with the first part of the file: description, dimensions, attributes, connection points and
  functions if there are any, new manufacturer included. The banner says so:
  "New part from WAGO.….edz: wago:…".
- The other parts of the file are shown **at the top of the list**, under "Parts in …"; a click opens one.
- The **3D model is not taken over** from the manufacturer file. You add it afterwards in **Shape › 3D model**. For a
  CADENAS package, the section names the STEP file of the package: extract it from the zip, then "Choose a 3D file…".
- Complete the data, then "Save to the profile".

To import a whole catalogue at once into its own file, the command line is still the way:
`tableau biblio importer`.

## Adding the 3D model of a part {#ajouter-le-modele-3d-d-un-article}

In **Shape › 3D model**: "Choose a 3D file…", or the file dropped into the dotted frame (or on the window). Formats:
STEP (`.stp`, `.step`), glb, STL.

- The **open part** takes this model, in place of its template or its former file. The banner says so:
  "3D model “…” added to acme:…".
- Its dimensions are read from the bounding box of the model.
- **Rotation (quarter turns)** straightens the model: a manufacturer's STEP often has its axes elsewhere. The rotation
  of a model already saved can only be changed by choosing the file again.
- A STEP file only has a preview if the OpenCASCADE conversion is installed on the server (`step` extra, like
  `tableau biblio step`); without it, the file is kept as is and the part keeps its box.
- **Remove the model** removes the model: when saved, the part no longer has one.

For a part that does not exist yet: **New part ▾ › From a 3D model (STEP, glb, STL)…**.

The file is written with the part, under `bibliotheque/modeles_3d/atelier/`.

### Device on a DIN rail: the depth above the rail {#appareil-sur-rail-din-la-profondeur-au-dessus-du-rail}

For a part mounted on a rail ("DIN rail 35" or "DIN rail 15" mounting), the depth in the data is counted **above the
rail**: from the front face of the rail to the front face of the device, as on the manufacturer's data sheet. The
field is then called "Depth above the rail". Yet the 3D model of a clip-on device has a hook that goes into the rail
profile: it is deeper overall than the device above the rail (for example 35 mm overall for 28 mm above the rail).

On import and at each quarter turn, the workshop therefore looks in the model for its **seating face**: the largest
flat face facing backwards, within the last millimetres of the model (the depth of the profile, 7.5 mm for a 35 rail,
5.5 mm for a 15 rail, plus a 3 mm margin), in front of the back. A line below the dimensions says what was
retained:

- seating face found: the suggested depth is that from the front face to this face; in the preview, the hook goes
  into the ghost rail, placed at the height of the hook;
- no seating face (a model with a flat back, an end plate that does not touch the rail…): nothing is forced. The
  depth in the data is kept if it has one, otherwise it is that of the model's box, to be checked against the
  manufacturer's data sheet.

The width and the height remain those of the model's box. The depth remains editable; a depth typed by hand is no
longer replaced (neither on a quarter turn nor when the mounting changes): the workshop shows the value it suggests
and a "Use … mm" button to take it over.

On checking, a model deeper than the part gives no warning as long as it only protrudes backwards by the depth of the
profile (at most 15 mm for a 35 rail, 5.5 mm for a 15 rail, plus a small tolerance). The collisions of the 3D view are
computed on the part, placed on the front face of its rail: the hook does not count.
