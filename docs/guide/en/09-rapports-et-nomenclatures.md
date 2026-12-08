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
number, supplier), accessories included. A function in **external representation** does not appear in it.

Each line carries an **item number** (EPLAN's "item number", column `numero_position` of the forms): 1, 2, 3… in the
order of the parts list, **the same for the same part**, like EPLAN's setting "same number for identical devices". It
is calculated at each generation, not entered: there is no renumbering dialog (start value, increment, restart per
structure). A discontinued part is marked in it (column `abandonne`).

It can also be calculated on the command line (the item number at the start of the line):

```
uv run tableau nomenclature demo DEMO --regrouper
```

## Lists for the spreadsheet {#listes-pour-le-tableur}

The profile can define export lists (parts list for purchasing, wire list for the wire processing machine).
They are found in **File › Export › Profile lists**, in spreadsheet format (XLSX or CSV depending on the list).
See [Exporting](13-exports.md).
