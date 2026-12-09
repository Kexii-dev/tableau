# Exporting {#exporter}

Everything is in **File › Export**. The **Export PDF** button of the toolbar (except on a panel layout page) makes
the PDF of the project.

## Project PDF {#pdf-du-projet}

**File › Export › Project PDF** opens its settings (remembered for the next time):

- **Page bookmarks**: by structure, by page type, or flat;
- **Bookmarks per device**: a bookmark to each representation of each device;
- **Use zoom when jumping to an object** and the height of the view in mm: clicking a cross-reference zooms onto the
  target object;
- **Copy linked documents next to the PDF**: a `.zip` with the PDF and the linked data sheets;
- **Archiving format PDF/A** (PDF/A-2b), for long-term archiving (without copied linked documents);
- **Output**: colour, **black and white** (everything black on white; very light backgrounds stay white) or
  **grayscale** (EPLAN "Output"). Images (photos, pixel logos) keep their colours, as in EPLAN. The single page as SVG
  takes the same setting (`/pages/{id}.svg?couleur=noir_blanc`);
- **Output language**: the project language, or another of its languages (EPLAN's PDF output language). The
  multilingual texts (page names, device labels, function texts, free texts, title block, bookmarks) are written in
  it; a text without a translation keeps the project language (**Tools › Translate the project** first, see
  [Translation](12-traduction.md)). The file gets the language suffix (`P1-de.pdf`). Report pages are recalculated in
  that language for the PDF (titles, designations, labels, decimal separator), without changing the project; a
  **frozen** report, or one whose page count changed since it was generated (to be updated), keeps its content.

The PDF keeps the cross-references and the table of contents **clickable** (each jump area carries a tooltip: the target page or the address of the link), and shows the revision clouds if they are
displayed.

For one part only:

- **File › Export › Page PDF**: the open page;
- right-click a page in the tree › "Export" › "PDF of the structure": all the pages of its
  structure.

## DXF {#dxf}

**File › Export › Page DXF**: the open page as DXF, for another CAD software. On the command line, `tableau page dxf`
exports several pages at once.

## Profile lists {#listes-du-profil}

**File › Export › Profile lists**: the lists that the profile defines (bill of materials for purchasing, wire list for
the wire processing machine…), in spreadsheet format.

## 3D model and machining {#modele-3d-et-usinages}

On a panel layout page:

- **File › Export › glTF 3D model (.glb)**: for a 3D viewer;
- **File › Export › STEP 3D model (.step)**: for a mechanical CAD software;
- **File › Export › Machining…**: drilling plans as DXF, CSV, and machine files (see
  [Panel layout](10-implantation-3d-fabrication.md#usinages-et-plan-de-percage)).

## Project XML {#projet-xml}

The XML exchange file contains the whole project (pages, devices, cables, panel layout, reports). It is used to
archive, to hand over to a colleague on another database, or to make a template project. The frozen revisions are
added with `projet exporter-xml --revisions`.

- Export: on the start screen, right-click the project › "Export project XML".
- Import: **File › Import › Project XML…** (see [Projects and pages](03-projets-et-pages.md#importer)).

## On the command line {#en-ligne-de-commande}

```
uv run tableau pdf demo DEMO --sortie DEMO.pdf
uv run tableau pdf demo DEMO --structure +S01 --pdfa --sortie S01.pdf
uv run tableau projet exporter-xml demo DEMO --sortie DEMO.xml
uv run tableau projet importer-xml demo DEMO2 DEMO.xml
```
