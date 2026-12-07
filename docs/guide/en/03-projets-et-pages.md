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

## Structure identifiers {#reperes-de-structure}

Structure identifiers follow the IEC 81346 standard, as in EPLAN: `==` functional assignment, `=` higher-level
function, `++` installation site, `+` mounting location, `&` document type, `#` user-defined. An enclosure is a
mounting location `+`.

**Project › Structure identifiers…** lists them with their description. "+ Structure identifier" adds one. Each
page and each device carries its structure; a device without a structure takes the one of its page.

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
| title page | the title page, based on a form from the profile |

A panel layout page also asks for its **scale** (1:5 for example) and its **view** (front, door, left side,
right side). Report pages are not created here: see [Reports](09-rapports-et-nomenclatures.md).

![A title page](images/garde.jpg)

## Renaming or deleting a page {#renommer-ou-supprimer-une-page}

Right-click the page in the tree:

- "Rename…" changes its name (the number and the structure stay);
- "Page properties…" shows the page in the Properties panel: name, type, structure, revision index;
- "Delete page…" (also **File › Delete page…**): the page and what is drawn on it. The devices
  stay in the project; their symbols become "not placed". <kbd>Ctrl+Z</kbd> undoes the deletion.

"Checked / approved…" (right-click in an empty area of the page, or the **Project › Revisions…** window): who
checked and approved the open page, and when.

## Importing {#importer}

- **File › Import › Project XML…** creates a project from a tableau exchange file.
- **File › Import › Merge an XML project…** adds to the open project what an exchange file brings
  (for example a batch drawn by a subcontractor).
- **File › Import › DXF into the page…** places a DXF drawing (a front view, a plan) as free drawing on the page.
