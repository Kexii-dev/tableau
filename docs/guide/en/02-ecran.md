# The screen {#l-ecran}

The editor is laid out like a desktop application: a menu bar, a toolbar, a panel on the left, the page in the
centre, a panel on the right and a status bar at the bottom.

![The editor on a schematic page](images/schema.jpg)

## The title bar and the menus {#la-barre-de-titre-et-les-menus}

At the top left: the code and title of the project, then the open page. Clicking the project name opens its menu
(home, open, new project from a template, recent
projects, properties). The ◀ ▶ arrows go to the previous or next page.

The menus follow the usual order:

| Menu | What you find there |
|---|---|
| File | projects, pages, import, export |
| Edit | undo, clipboard, selection, delete on click, bulk edit, search |
| View | zoom, grid and its spacing, revision clouds, 3D view, language, theme |
| Insert | the drawing tools, the panel layout, a new device, a macro |
| Project | structure identifiers, revisions, reports, numbering, properties |
| Tools | checks, translation, revision comparison, users |
| Window | panels, navigators, page tabs |
| Help | keyboard shortcuts, this guide, version |

A greyed-out entry exists, but cannot be used right now: hover over it and the tooltip says why (read-only, page
locked, nothing selected…).

With the keyboard: <kbd>Alt</kbd> or <kbd>F10</kbd> moves the focus to the menu bar, the arrow keys move within it,
<kbd>Enter</kbd> chooses, <kbd>Esc</kbd> closes.

## Search {#la-recherche}

The field at the top right (<kbd>Ctrl+K</kbd>) finds a command, a page, a device tag or a project. Type a few letters
("parts", "-K1", "revis") and <kbd>Enter</kbd>. It is often the quickest way when you no longer remember which menu
a command is in.

A device found leads to its main function (the coil of a relay, for example): the page opens and the device is
selected. The last line, "Filter devices", filters the device navigator instead.

## Finding and replacing in the project {#rechercher-et-remplacer-dans-le-projet}

**Edit › Find in project…** (<kbd>Ctrl+F</kbd>) opens the **Results** tab of the left panel, like the EPLAN Find
command. Type the term and click **Find**: tableau searches device tags (and interruption point keys), function and
device texts in every language, free properties (devices, functions, pages, project), PLC addresses and symbolic
addresses, free texts, connection numbers, potential names, and page and revision descriptions. "Search in" limits the
search to some of these categories; "Open page only" to the page on screen.

The term is found anywhere in the text, ignoring case; tick "Match case" or "Whole word" if needed. EPLAN placeholders
work: `*` for several characters (`pomp*`), `?` for one (`-K?`); a `*` or `?` to be found as such goes in square
brackets (`[*]`).

Each line of the list gives the object (device tag or page), the property, the value found and the page. A click opens
the page and selects the object. A greyed value cannot be replaced: a frozen revision, or the description of a report
page.

"Sort by" orders the list by project order (pages in order, objects from top to bottom), by object, property, value
or page; "Reverse order" turns it round. Numbers follow their value (`-K2` before `-K10`). **Edit › Export results
(CSV)** (or the button of the tab) downloads the list in that order: object, property, value, page and, for a greyed
value, the reason; the file opens in Excel. On the command line:
`tableau rechercher demo P1 pompe --tri valeur --csv > resultats.csv`.

**Edit › Replace…** (<kbd>Ctrl+H</kbd>, or the button of the tab) asks for the term and the replacement text, then
replaces in the ticked results or in all of them. Only the term found changes, in the language where it was found:
translations do not move. It is a single operation: <kbd>Ctrl+Z</kbd> undoes the whole replacement. An object you
cannot change (page or device locked by a colleague, missing right, device tag refused by the standard or already
used) stays as it is and is listed at the top of the list with the reason.

The list follows the project: after <kbd>Ctrl+Z</kbd> or <kbd>Ctrl+Y</kbd>, or a change made by a colleague, the search
runs again by itself (ticked results that remain stay ticked), without moving the focus.

## The toolbar {#la-barre-d-outils}

From left to right: new page and open a project, undo and redo, selection, the page tools, zoom, then
on the right the main action (on a schematic: **Export PDF**). The tools change with the page type: on a panel layout
page, you have the enclosure, the mounting panel, the rails, the wire ducts. Hover over a button: the tooltip gives
its name and its key.

## The left panel {#le-panneau-gauche}

Five tabs:

- **Project**: the page tree, sorted by structure identifier, the "+ New page" button and the project views
  (panel layout, reports). "List" shows the pages as a table, like the list view of EPLAN's page navigator: one row
  per page (page, description, type; structure, number, form, scale to choose under "Columns"), sorted by clicking a
  column header and filtered; a click opens the page, a right click gives its menu. "Tree" goes back to the page
  tree; the choice is kept.
- **Navigators**: the devices (as a tree or a list), and depending on the page the panel layout navigator, then the
  bill of materials (parts of the project and project parts), cable, plug, bus and potential navigators.
- **Macros**: insert a macro from the profile and keep track of the macros already inserted.
- **Insert**: the insert center (symbols, parts, macros, favorites); see [Placing the symbol first](04-symboles-et-appareils.md#poser-un-symbole-d-abord).
- **Results**: find and replace in the project (see above).

**Window › Navigators** opens a navigator directly. **Window › Left panel** and
**Window › Right panel** collapse or reopen them; drag their edge to set their width.
**Window › Reset layout** puts everything back in place.

## The page and its tabs {#la-page-et-ses-onglets}

Each open page has its tab above the page. A click in the tree replaces the page of the active tab;
<kbd>Ctrl</kbd> + click or a middle click opens it in a new tab. Switch from one tab to another with
<kbd>Ctrl+Tab</kbd> and close with <kbd>Ctrl+W</kbd>. In a web browser that keeps these keys for itself, use
<kbd>Alt+PgDn</kbd>, <kbd>Alt+PgUp</kbd> and <kbd>Alt+W</kbd>. Right-clicking a tab also offers "Close other
tabs" and "Move left / Move right" (<kbd>Ctrl+Shift+←</kbd> / <kbd>Ctrl+Shift+→</kbd>).

To move around the page: the mouse wheel zooms around the pointer, the middle button or <kbd>Alt</kbd> + drag pans
the view, <kbd>PgUp</kbd> and
<kbd>PgDn</kbd> change the page. **View › Fit to window** shows the whole page.

## The right panel {#le-panneau-droit}

- **Properties**: what is selected (device tag, type, part, cross-references), or the page when nothing is.
- **Checks**: the messages of the project check. See [Checks](11-controles.md).

## The status bar {#la-barre-d-etat}

From left to right:

- the mode: "Editing" and your name, "Read-only", or the page locked by a colleague;
- the page and its position in the project (a click shows the pages);
- the pointer position in mm (in real mm on a panel layout);
- snap to grid (a click sets the grid and its spacing) and the zoom;
- the current tool and what it expects from you ("Click on the page to place…");
- the selection, the number of errors and warnings from the check;
- "Saved": each change goes to the server at once, there is no Save button;
- the interface language.

## Context menus {#menus-contextuels}

Right-clicking an object opens its menu: the object concerned at the top, the main action in bold (it is also the
double-click action), the key to the right of each entry, **Delete** last and in red. With the keyboard:
<kbd>Shift+F10</kbd> or the <kbd>Menu key</kbd>.

![Context menu of a relay](images/menu-contextuel.jpg)

## Theme and language {#theme-et-langue}

**View › Theme** chooses the light theme, the dark theme or the system theme. The page always stays a white
sheet. **View › Language** switches the interface to French, German or English; the language of the project texts
does not change (see [Translation](12-traduction.md)).

![The View menu](images/menu-affichage.jpg)

## Keyboard shortcuts {#raccourcis-clavier}

**Help › Keyboard shortcuts** gives the complete list, taken from the menus. The most useful ones:

| Key | Action |
|---|---|
| <kbd>Ctrl+Z</kbd> / <kbd>Ctrl+Y</kbd> | undo / redo |
| <kbd>Ctrl+X</kbd> <kbd>Ctrl+C</kbd> <kbd>Ctrl+V</kbd> <kbd>Ctrl+D</kbd> | cut, copy, paste, duplicate |
| <kbd>Del</kbd> | delete the selection |
| <kbd>Ctrl+A</kbd> | select everything on the page |
| <kbd>Ctrl+B</kbd> | break point (interrupt an autoconnect connection) |
| <kbd>Ctrl+K</kbd> | search |
| <kbd>Ctrl+F</kbd> / <kbd>Ctrl+H</kbd> | find / replace in the project |
| <kbd>S</kbd> | selection tool |
| <kbd>Esc</kbd> | leave the current tool |
| <kbd>R</kbd> / <kbd>M</kbd> | rotate / mirror the chosen object |
| <kbd>Tab</kbd> | next variant of the symbol |
| <kbd>F2</kbd> | rename the device tag of the chosen device |
| <kbd>PgUp</kbd> / <kbd>PgDn</kbd> | previous / next page |
| <kbd>F1</kbd> | this guide |

Single letters choose a drawing tool: <kbd>A</kbd> angle, <kbd>J</kbd> T junction, <kbd>F</kbd>
connection line, <kbd>B</kbd> black box, <kbd>W</kbd> cable, <kbd>I</kbd> interruption point, <kbd>P</kbd>
potential, <kbd>T</kbd> text… They are all in the **Insert** menu.
