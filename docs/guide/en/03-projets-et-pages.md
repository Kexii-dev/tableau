# Projects and pages {#projets-et-pages}

## Creating a project {#creer-un-projet}

**File › New project…** (<kbd>Ctrl+N</kbd>; in a web browser, which keeps <kbd>Ctrl+N</kbd> for a new window: <kbd>Alt+N</kbd>) asks for:

- the **profile**: the standard and the library to follow;
- the project **code** (letters, digits, `-`, `_`, `.`), for example `TC-02`;
- the **title**, shown in the title block;
- the **project language**: the language of the drawn texts (by default, the profile's);
- the first **structure identifiers**, for example `=A1+S01` (higher-level function `=A1`, mounting location `+S01`).

To start again from an existing project: **File › New project from a template…**. The chosen project is copied in
full under a new code (without its revisions). A project saved with **Project › Create basic project…**
is also offered there, like a basic project in EPLAN.

To open a project: **File › Open project…** (<kbd>Ctrl+O</kbd>), **File › Recent projects**, or
the start screen (**File › Home**).

## Project properties {#proprietes-du-projet}

**Project › Project properties…** shows the code, the profile and the language, and lets you change the title and the
user-defined properties (customer, job number, location…). The title block and the reports read them.

The **defined properties** of the profile's standard (like EPLAN's user-defined properties) show under their display
name, grouped by category, with the right field: yes/no, number, date (YYYY-MM-DD or DD.MM.YYYY), value list
(drop-down list, or suggested values when another value is allowed). A value of the wrong type or outside the list
is refused with the reason. The same goes for the page properties and, for devices, for bulk editing (the value
list is suggested under the value).

**Project › Project statistics…** (EPLAN "Statistics" tab) lists every page type, even one missing from the project:
number of pages, date of the last change (of the page or of an object on it) and frozen report pages; then the
created pages, the generated report pages, the total, the layout spaces (locations with a panel layout page) and the
number of devices. Command line: `tableau projet statistiques PROFIL PROJET`.

## Renaming or deleting a project {#renommer-ou-supprimer-un-projet}

Like the "Organize" menu of EPLAN's project management:

- **Project › Rename project…** (or right-click a project on the start screen) changes its **code**; it must stay
  unique in the profile. The title is changed in the project properties.
- **Project › Delete project…** (or right-click a project on the start screen) deletes the project **permanently**,
  with all its pages, devices, revisions and reports. The window says what will disappear and asks you to **type the
  project code again**: the deletion does not happen by mistake, and it cannot be undone. It takes the right "Delete a
  project" (administrator by default); if another user is working in the project (holding a page), the deletion is
  refused and names them. The log keeps a record of the deletion.

To keep a copy first: right-click › **Export project XML**.

## Switching to the active standard {#passer-au-standard-actif}

A project follows the version of its profile's standard that was active when it was created. When a newer version is
published, the project check reports it, and **Project › Switch to the active standard…** moves the project to it (like
synchronizing the master data in EPLAN). The window first shows the current and the new version, and what would block:
a title block, a title page or report form, or the project language missing from the new version. A missing check
scheme is only a warning: the standard's one then applies.

## Structure identifiers {#reperes-de-structure}

Structure identifiers follow the IEC 81346 standard, as in EPLAN: `==` functional assignment, `=` higher-level
function, `++` installation site, `+` mounting location, `&` document type, `#` user-defined. An enclosure is a
mounting location `+`.

**Project › Structure identifiers…** lists them with their description. "+ Structure identifier" adds one. Each
page and each device carries its structure; a device without a structure takes the one of its page.

In this list, as in EPLAN's structure identifier management:

- **↑** and **↓** change the **order** of an identifier among those of its aspect; **Sort** orders them by code (`A2`
  before `A10`). The page tree and the page order follow this order.
- **✎** renames the identifier (everywhere it is used) or changes its description.
- The **usage** of each identifier is shown (EPLAN "Check usage"): the number of pages, devices and objects that cite
  it (`3×`, details on hover), "unused", or "unused \*" when a subordinate identifier (`+S02.T1` under `+S02`) is used.
  Always current, nothing is stored; `tableau structure lister` gives it too.
- **✕** deletes an **unused** identifier (marked "unused"): no page, no device, no role and no structure box cites it.
  **Delete unused** removes them all, after the list.

Deleting or moving an identifier is undone with **Edit › Undo**.

## Structure box {#cadre-de-structure}

**Insert › Structure box** draws a dash-dot rectangle that carries a structure, like EPLAN's structure box: click two
corners, then enter the structure (`=A2+S02`, without `&`). A device **created** inside the box (placed symbol,
proposed identifier or one entered without a structure) takes this structure instead of the page's, for the given
aspects. You no longer enter the structure device by device when a page shows part of another plant or location.
<kbd>E</kbd> on the box changes its structure (devices already created keep theirs); renaming an identifier in the
structure list updates the box.

## Adding a page {#ajouter-une-page}

**File › New page…**, the "+ New page" button of the Project panel, or a right-click on a page in the
tree ("New page before…", "New page after…"). The window asks for:

- the page **number** (the next free one is suggested) and its **name**;
- its **structure**: the existing identifiers are suggested;
- its **type**:

| Type | Use |
|---|---|
| multi-line | the detailed schematic, with autoconnecting and cross-references |
| single-line | single-line overview (feeders, protective devices) |
| overview | overview of a device, of a PLC |
| graphics (free drawing) | drawing without electrical meaning |
| panel layout | enclosure, mounting panel, rails, to scale (see [Panel layout](10-implantation-3d-fabrication.md)) |
| topology (site plan) | network of cable routes between the enclosures, to scale (see [Topology](06-bornes-cables-fiches.md#topologie-entre-armoires)) |
| title page | the title page, based on a form from the profile |

A panel layout page also asks for its **scale** (1:5 for example) and its **view** (front, door, left side,
right side). Report pages are not created here: see [Reports](09-rapports-et-nomenclatures.md).

![A title page](images/garde.jpg)

## Renaming or deleting a page {#renommer-ou-supprimer-une-page}

Right-click the page in the tree:

- "Rename…" changes its name (the number and the structure stay);
- "Page properties…" opens the page properties window (see below); a report page, or a read-only page, shows in the
  Properties panel: name, type, structure, revision index;
- "Delete page…" (also **File › Delete page…**): the page and what is drawn on it. The devices
  stay in the project; their symbols become "not placed". <kbd>Ctrl+Z</kbd> undoes the deletion.

"Checked / approved…" (right-click in an empty area of the page, or the **Project › Revisions…** window): who
checked and approved the open page, and when.

## Page properties {#proprietes-de-la-page}

As in EPLAN's page properties, everything changes after creation: **number**, **structure** (all identifiers,
`=A1+S01&EFS`; empty: none), **name**, **type**, **plot frame** (title block of the standard), **form** of a title
page, **scale** and **view** of a panel layout page, **free properties** (`name=value; name=value`, an empty value
removes the property).

- The full page name (structure and number) stays unique in the project: a name already taken is refused.
- The **type** only changes on an empty page or one holding only free graphics: a placed symbol belongs to the page
  type it was placed on (multi-line, single-line, panel layout library…).
- **The page's devices follow its structure** (ticked by default): a device with the page's structure whose symbols
  are all on this page changes structure with it (`=A1-K1` → `=A2-K1`). A device also shown on another page keeps
  its own. If its tag is already taken in the new structure, nothing is written: the message names the tag.
- Cross-references, "page x/N" and the order of the pages are recalculated; <kbd>Ctrl+Z</kbd> undoes.
- **Last modification** (EPLAN's "Edited on / by"): date and author of the last change to the page or to an object on
  it, kept up to date by themselves. The title block and special text read them (`page.modifie_le`,
  `page.modifie_par`).

## Special text {#texte-special}

**Insert › Special text**, then a click on the page: a text that writes **the up-to-date value of a property** of the
project or the page, anywhere on the page and not only in the title block, like EPLAN's special text: page number,
"page x/N", number of pages, project title or code, structure, revision index and date, approvals, free properties of
the project and the page… The window lists the properties with their value on this page, then the height, angle and
alignment of the text. The text follows by itself (an added page changes "page x/N"); it is neither translated nor
typed: <kbd>E</kbd> or a double-click changes the property shown. Without a value nothing is printed; the editor then
shows the property in angle brackets (`‹projet.client›`). On the command line:
`tableau page dessin PROFILE PROJECT PAGE special X Y --texte page.page_x_sur_n`.

## Line arrows {#fleches-d-une-ligne}

A line or open polyline of free graphics can end in an **arrow**, like EPLAN's line: select it, <kbd>D</kbd>
(right-click › "Line…") › **Arrows**: none, at the start, at the end, at both ends. The filled head follows the axis
of the last segment; it goes unchanged into the PDF and the DXF. On the command line:
`tableau page dessin PROFILE PROJECT PAGE ligne X Y --x2 X --y2 Y --fleches fin`.

## Numbering pages {#numeroter-les-pages}

**Project › Number pages…**, or right-click a page or a structure level of the tree:

- **Pages**: the chosen pages (<kbd>Shift</kbd>+click in the tree to choose several), the structure clicked, or the
  whole project. Report pages are numbered by their report: they are left aside.
- **Start value** and **increment**: 1, 2, 3… or 10, 20, 30…
- **Keep interval**: the gaps stay (pages 1, 2, 3, 8 from 2 → 2, 3, 4, 9); the increment is ignored.
- **Keep text**: `A1` → `A5`; unticked, the text before the number goes (`5`).
- **Subpages** (`10a`, `10b`, `10.1`: same main number): retained (`3a`, `3b`), numbered consecutively in their style
  (`3a`, `3b`, `3c`; `3.1`, `3.2`) or converted into main pages (`3`, `4`).
- **Structure-oriented** (ticked): each structure starts again at the start value; unticked, numbering runs over
  the whole project.
- **Preview of result**: the list old → new. A name that would fall on another page is marked `*`: nothing is
  written while one remains (change the start value, the increment or the selection). A page whose name would
  change but that you cannot write (locked by a colleague, outside your rights) is marked `×` with the reason: the
  preview does not offer to write; its **Remove blocked pages** button redoes the preview without them. A locked page
  that keeps its name is no obstacle. In both cases the preview always shows, even when unticked.

## Copying or moving pages {#copier-ou-deplacer-des-pages}

In the tree, right-click a page (or several, chosen with <kbd>Shift</kbd>+click): **Copy pages** (<kbd>Ctrl+C</kbd>)
or **Cut pages** (<kbd>Ctrl+X</kbd>: they fade until pasted). Then right-click a structure level or a page: **Paste
pages…** (<kbd>Ctrl+V</kbd>). The "adapt structure" window asks for:

- the **target structure**: its identifiers replace those of each page (`=A2`: `=A1+S01/3` → `=A2+S01/…`);
- the **first number** (empty: copies are appended after the highest page of the target structure; moved pages keep
  their number if it is free), or the **numbers** page by page (`10, 10a, 11`);
- for a copy, the **insert mode** of device tags: renumber if the tag is taken (default), do not change, number,
  number with "?" marker (as in [Paste](04-symboles-et-appareils.md)).

The preview shows the target names (for a move, a page locked by a colleague is marked `×` and can be removed, as
when numbering). **Copy** recreates the content of the pages: symbols, connections, texts,
devices with their parts. In the same structure, a tag already taken is renumbered (`-K1` → `-K2`); in another
structure, it stays (`=A2-K1`). A device shown on several copied pages is created once. **Move** (cut, paste)
changes the structure and number of the pages; their devices follow, as in the page properties. A single
<kbd>Ctrl+Z</kbd> undoes a copy or a move.

**From one project to another**: copy the pages, open another project of the same profile (same parts and symbol
library), then **Paste pages…**: the same window copies them into this project, with their devices; the original
project is not changed. Cut pages are pasted only into their own project. On the command line:
`tableau page copier PROFILE TARGET_PROJECT PAGE… --depuis SOURCE_PROJECT`.

On the command line: `tableau page modifier`, `page numeroter`, `page copier`, `page deplacer` (see
[Command line](17-ligne-de-commande.md)).

## Importing {#importer}

- **File › Import › Project XML…** creates a project from a tableau exchange file.
- **File › Import › Merge an XML project…** adds to the open project what an exchange file brings
  (for example a batch drawn by a subcontractor).
- **File › Import › DXF into the page…** places a DXF drawing (a front view, a plan) as free drawing on the page.
