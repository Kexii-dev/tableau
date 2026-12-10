# Reports and parts lists {#rapports-et-nomenclatures}

As in EPLAN, the lists of the project are **reports**: pages generated from a **form** in the profile.
They are not drawn by hand; you update them when the schematic changes.

Common forms in the profile: table of contents, parts list, connection list, terminal diagram, cable diagram, plug
diagram, PLC input/output list, panel layout list, rails and wire ducts, list of routed wires, drilling
plans.

![The parts list, a report page](images/nomenclature.jpg)

## Adding a report {#ajouter-un-rapport}

**Project › Reports…** opens the reports window. Under "New report":

- **Form**: the list to produce;
- **First page**: the number of its first page (the following ones are numbered in sequence);
- **Page structure**: where to put the pages, for example `=A1&RAP`;
- **Data filter**: only part of the project, for example `+S01` for one enclosure.

"Add report" generates the pages at once.

## Updating {#actualiser}

Reports are not updated by themselves: as in EPLAN, you update them before printing.

- in the reports window, ↻ regenerates a report, × deletes it with its pages;
- "Update all" (at the bottom of the window, and in the toolbar on a report page) regenerates them all.

A click on a report in the list opens its first page. The report page itself cannot be edited: you correct
the schematic, then update.

## Freezing a report {#figer-un-rapport}

Like EPLAN's "Freeze report", ❄ in the reports window **freezes** a report: its pages keep their content (for example
the parts list handed to the customer) and no longer follow the project. "Update all" skips it and ↻ is greyed out;
the list marks it "frozen". A new click on ❄ **unfreezes** it: it is regenerated again. EPLAN deletes the report and
keeps its pages; tableau keeps the report marked frozen, so that it can be unfrozen without deleting pages by hand.

```
tableau --acteur DR rapport figer demo DEMO 2            # 2: rank of the report (rapport lister)
tableau --acteur DR rapport figer demo DEMO 2 --degeler
```

## Parts list {#nomenclature}

The parts list groups the parts of the project's devices (device tags, quantity, designation, manufacturer, part
number, supplier), accessories included, then the [project parts](#fournitures) (parts of the project without a
device). A function in **external representation** does not appear in it.

Each line carries an **item number** (EPLAN's "item number", column `numero_position` of the forms). As long as no
numbering was run, it is calculated: 1, 2, 3… in the order of the parts list, **the same for the same part**, like
EPLAN's setting "same number for identical devices". A discontinued part is marked in it (column `abandonne`).

It can also be calculated on the command line (the item number at the start of the line):

```
uv run tableau nomenclature demo DEMO --regrouper
```

### Numbering items {#numeroter-les-positions}

**Project › Number items…** (EPLAN's item numbering) sets the numbers:

- **Start value** and **increment** (`10, 20, 30…` with start 10 and increment 10);
- **Same number for identical parts** (checked by default); unchecked, each item (device tag and part) gets its own
  number;
- **Restart numbering**: not activated, at each structure (`=A1+S01`), at each plant (`=`) or at each mounting
  location (`+`): numbering starts again from the start value in each group;
- **Number**: all items, or only those without a stored number (the others keep theirs).

**Preview…** opens a second dialog, one line per item (current number, part, device tags): the proposed number can
still be edited, like the target column of EPLAN's preview. **Apply** stores the numbers with the project (**Undo**
removes them). Parts-list reports take them over at the next update. An item added later gets, when calculated, the
first free number of its group; numbering again (only items without a number) fixes it. The **Clear the stored
numbers** box (offered when numbers are stored) goes back to calculated numbers.

On the command line, the preview shows the key of each item, used to enter a number:

```
uv run tableau positions demo DEMO --depart 10 --pas 10 --simuler
uv run tableau --acteur DR positions demo DEMO --depart 10 --pas 10 --numero "|volta:RL-24-1W=5"
uv run tableau --acteur DR positions demo DEMO --reglage      # settings of the last numbering
uv run tableau --acteur DR positions demo DEMO --effacer      # back to calculated numbers
```

## Project parts {#fournitures}

As in EPLAN, a **project part** is a part of the profile added to the project without belonging to a device: parts to
be included with the delivery, general installation material (screws, labels, cable glands, cable bought by the
metre). It carries a part and a quantity; it has neither a device tag nor a structure. A given part is a project part
only once per project: you change its quantity.

- **Add**: in the bill of materials navigator, "Add project part" (or right-click › **Add project part…**): the
  part, chosen from the profile library, and the quantity (in metres for a cable part);
- **Edit**: right-click the project part › **Quantity…** (or double-click); **Exchange part…** keeps the quantity;
- **Delete**: right-click › **Delete project part…** (with confirmation).

Project parts close the parts list of the whole project (empty device tag, column `fourniture` of the forms);
in the grouped parts list they are added to the same parts carried by devices. A parts list filtered on
a structure (`+S01`) does not count them: they belong to the project, not to an enclosure. The project check reports
a project part whose part is discontinued. They follow the project in the XML exchange and in the revisions (the
comparison tells what comes in, changes and goes out), and can be undone like any edit.

```
tableau --acteur DR fourniture ajouter demo DEMO acme:PG-M20 --quantite 12
tableau --acteur DR fourniture modifier demo DEMO acme:PG-M20 --quantite 20
tableau fourniture lister demo DEMO
tableau --acteur DR fourniture supprimer demo DEMO acme:PG-M20
```

## Bill of materials navigator {#navigateur-de-nomenclature}

**Window › Navigators › Bill of materials navigator** (EPLAN's "Stückliste-Navigator") shows the parts of the project
as the parts list counts them, in two views:

- **Tree**, by part: each part with its total quantity; unfolded, its uses — the devices that carry it, the panel
  layout objects (rails, ducts, enclosure), the jumpers, the phase busbars and the project part. Last, the
  **devices without a part**;
- **List**, by device: one line per use (device tag, part, designation, quantity; structure, item, manufacturer,
  supplier, price as chosen under "Columns"), sorted by a click on a header and filtered. A project part has an
  empty device tag: the line says "Project part".

A click on a device goes to its symbol (not placed: to the device navigator). The right-click offers **Quantity…**
(also by double-click), **Exchange part…**, **Go to device**, **Add project part…** and, on a project part,
**Delete project part…**. A computed line (jumper, rail, duct, cable counted in metres, component of an assembly,
accessory) is changed where it lives (terminal strip, panel layout, cable length, part): its entries are greyed out.

## Lists for the spreadsheet {#listes-pour-le-tableur}

The profile can define export lists (parts list for purchasing, wire list for the wire processing machine).
They are found in **File › Export › Profile lists**, in spreadsheet format (XLSX or CSV depending on the list).
See [Exporting](13-exports.md).
