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
- **Data filter**: only part of the project, for example `+S01` for one enclosure;
- **One block of pages per**: none, installation, location, or both (see [below](#un-bloc-de-pages-par-repere-de-structure)).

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

## One block of pages per structure identifier {#un-bloc-de-pages-par-repere-de-structure}

Like EPLAN's sorting of report pages by identifier, a report can be **split**: instead of a single set of pages, it
makes one per installation (`=`), per location (`+`), or per pair of installation and location. A terminal diagram
split by location puts the strips of enclosure `+S01` under `+S01`, those of `+S02` under `+S02`: each enclosure has
its lists with its schematics, without creating one report per enclosure.

- when adding: **One block of pages per**; on an existing report: the ▤ button of its row;
- each block keeps only the data of its identifier, and its pages go under the **page structure** of the report
  completed with that identifier (`=A1&RAP` and location `+S01`: `=A1+S01&RAP`);
- each block numbers its pages from the **first page** of the report (300, 301… in each enclosure);
- the split follows the **main identifier**: `+S01.R1` goes into the block of `+S01`;
- an identifier without data makes no page; the **data filter** bounds the blocks (`=A1`: the locations of `=A1`).

Whatever has no identifier for the split aspect (a device without a location, for example) is in no block: the check
`rapport.decoupage_sans_repere` (warning) says so. Without a split, nothing changes: existing reports stay as they are.

```
tableau --acteur DR rapport ajouter demo DEMO plan-bornier 300 --structure "=A1&RAP" --decoupage lieu
tableau --acteur DR rapport decouper demo DEMO 4 installation_lieu     # 4: rank of the report; "aucun" to undo
```

## Report templates {#modeles-de-rapports}

Like EPLAN's report templates, a **template** keeps under a name the settings of a report: form, data filter,
structure and first page, split. Templates are stored **in the project** ("Report templates" section of the reports
window):

- **New template…** creates one from scratch; ☆ on the row of a report makes a template of that report; without a
  name, the template is numbered `0001`, `0002`…;
- **Generate from templates** creates in one go the report of each template that has none, sets the others back to
  the settings of their template, and generates all their pages (tables of contents last). A frozen report is left
  as is; a report made by hand, without a template, is not touched;
- ✎ changes a template, × deletes it: its report and its pages stay;
- **Export…** writes the templates to an XML file, **Import…** takes them into another project. A template whose name
  already exists is left as is (the command line can replace it); a template whose form is missing from the project
  standard is not taken.

Templates follow the project in its exchange file: those of a **base project** are therefore taken over by every
project created from it. The house reports are prepared once in the base project, and in each new project one click
on "Generate from templates" produces them all. The sorting of rows remains that of the form.

```
tableau --acteur DR rapport modele ajouter demo DEMO plan-bornier 300 --nom Borniers --structure "=A1&RAP" --decoupage lieu
tableau --acteur DR rapport modele depuis demo DEMO 2 --nom Nomenclature     # 2: rank of the report (rapport lister)
tableau rapport modele lister demo DEMO
tableau --acteur DR rapport modele generer demo DEMO                       # all; or the wanted names after it
tableau rapport modele exporter demo DEMO modeles.xml
tableau --acteur DR rapport modele importer demo AUTRE modeles.xml --remplacer
tableau --acteur DR rapport modele supprimer demo DEMO Borniers
```

## Report embedded in a page {#rapport-integre-dans-une-page}

Like EPLAN's "embedded report" (manual placement), a report can be placed **inside a schematic page**, without
generating pages: the terminal list of a strip next to its schematic, the parts list of an enclosure on its layout page.

- **Insert › Embedded report**: click the top-left corner of the frame, then the opposite corner; choose the form and,
  if needed, a **filter** (`+S01`, `=A1+S01`) that keeps only the data of that structure;
- the table is drawn in the frame, across its full width. It is selected, moved, copied, pasted and deleted like a
  drawing object; undo and redo follow it;
- **E** (or right-click › Embedded report…) changes the form, the filter and the frame size;
- it is updated with "Update all", or alone with right-click › Update this report. The reports window lists the
  embedded reports of the project, with their page.

It is always an overall report, in one piece: when the form usually makes one page per terminal strip or per cable,
each group is announced by a title row in the table.

**When the table does not fit in the frame**, tableau writes only the rows that fit and ends with
"… n row(s) not shown"; the check `rapport.integre_tronque` (warning) reports it, and the frame turns orange in the
editor. Nothing overflows onto the schematic: enlarge the frame, narrow the filter, or make a report as pages. EPLAN's
help does not say what it does in that case; tableau chose never to cover the drawing and never to lose a row silently.

An embedded report is not frozen (as in EPLAN): a page of a frozen revision keeps the state it had.

```
tableau --acteur DR rapport integrer demo DEMO "=A1+S01/1" plan-bornier 220 170 --largeur 190 --hauteur 70 --filtre +S01
tableau rapport integres demo DEMO                         # rank, page, form, rows, rows outside the frame
tableau --acteur DR rapport retirer-integre demo DEMO 1    # 1: rank given by "rapport integres"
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
be included with the delivery, general installation material (screws, labels, cable glands, cable, rail or wire duct
bought by the metre). It carries a part and a quantity, no device tag, and optionally:

- a **structure** it is assigned to, usually a mounting location (`+S01`, or `=A1+S01`): the project part is then
  also counted in the parts list of that enclosure. Without a structure it belongs to the whole project. The structure
  must exist in the project (**Project › Structure identifiers…**); when it is renamed the project part follows, and
  an identifier named by a project part cannot be deleted;
- a free **remark** ("deliver loose"), carried into the parts list.

A given part is a project part only **once per structure** (once for the whole project, once for `+S01`, once for
`+S02`…): to count more at the same place, change the quantity.

It is counted **by the piece**, or **in metres** (unit `m`, decimal quantity: `2.5`) when its part is a
non-pre-assembled cable, a rail, a wire duct or a copper busbar (library categories `mecanique/rail`,
`mecanique/goulotte`, `mecanique/barre`) — the same profiles the parts list already counts by laid length in the
panel layout. The price of such a part is a **price per metre**: amount = price × metres. Its accessories (the end
stops of a rail supplied with them) are counted **once**, whatever the length, as for a laid rail.

- **Add**: in the bill of materials navigator, "Add project parts" (or right-click › **Add project parts…**): one
  part per line, chosen from the profile library (the list fills as you type), with its quantity and its remark; an
  empty line always follows the last filled one, for as many parts as needed. The structure is optional and applies
  to all lines. Everything is added at once, or nothing if a line is refused (the window stays open with the input);
  a single undo removes it all;
- **Edit**: right-click the project part › **Quantity…** (or double-click); **Exchange part…** keeps the quantity;
  **Structure and remark…** changes the assignment (empty: whole project) and the remark;
- **Delete**: right-click › **Delete project part…** (with confirmation).

Project parts close the parts list (empty device tag, columns `fourniture`, `structure` and `remarque` of the
forms); in the grouped parts list they are added to the same parts carried by devices. The parts list of the whole
project counts them all. A parts list filtered on a structure (`+S01`) counts those assigned to it, lower levels
included (`+S01.R1`), like devices; not those of the whole project. A project
part assigned to the location alone (`+S01`) also appears in the `=A1+S01` or `=A1` filter when that location exists
only under plant A1; if it exists under several plants, it does not appear there. The project check reports a project part whose
part is discontinued. They follow the project in the XML exchange and in the revisions (the comparison tells what
comes in, changes and goes out), and can be undone like any edit.

```
tableau --acteur DR fourniture ajouter demo DEMO acme:PG-M20 --quantite 12
tableau --acteur DR fourniture ajouter demo DEMO acme:TS35-7.5 acme:GT-40x60 --quantite 2.5 --structure +S01 --remarque "deliver loose"
tableau --acteur DR fourniture modifier demo DEMO acme:PG-M20 --quantite 20 --structure +S01
tableau --acteur DR fourniture modifier demo DEMO acme:TS35-7.5 --remarque ""
tableau fourniture lister demo DEMO
tableau nomenclature demo DEMO --structure +S01
tableau --acteur DR fourniture supprimer demo DEMO acme:PG-M20
```

When a part is a project part of several structures, `modifier` and `supprimer` designate it with `--dans`
(`--dans +S01`; `--dans ""`: the one of the whole project).

## Bill of materials navigator {#navigateur-de-nomenclature}

**Window › Navigators › Bill of materials navigator** (EPLAN's "Stückliste-Navigator") shows the parts of the project
as the parts list counts them, in two views:

- **Tree**, by part: each part with its total quantity; unfolded, its uses — the devices that carry it, the panel
  layout objects (rails, ducts, enclosure), the jumpers, the phase busbars and the project part. Last, the
  **devices without a part**;
- **List**, by device: one line per use (device tag, part, designation, quantity; structure, item, manufacturer,
  supplier, price, remark as chosen under "Columns"), sorted by a click on a header and filtered. A project part has
  an empty device tag: the line says "Project part", preceded by its structure if it has one ("+S01 Project part").

In both views a project part shows its structure and its remark (after the line in the tree, as a tooltip and in the
"Remark" column of the list). A click on a device goes to its symbol (not placed: to the device navigator). The
right-click offers **Quantity…** (also by double-click), **Exchange part…**, **Go to device**,
**Add project parts…** and, on a project part, **Structure and remark…** and **Delete project part…**. A computed line (jumper, rail, duct, cable counted in metres, component of an assembly,
accessory) is changed where it lives (terminal strip, panel layout, cable length, part): its entries are greyed out.

## Lists for the spreadsheet {#listes-pour-le-tableur}

The profile can define export lists (parts list for purchasing, wire list for the wire processing machine).
They are found in **File › Export › Profile lists**, in spreadsheet format (XLSX or CSV depending on the list).
See [Exporting](13-exports.md).
