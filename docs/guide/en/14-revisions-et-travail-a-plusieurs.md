# Revisions and multi-user work {#revisions-et-travail-a-plusieurs}

## Project revisions {#revisions-du-projet}

A **revision** is a dated and named state of the project (1.0 "First edition", 1.1 "Customer change"). You open it,
work, then **freeze** it: its content no longer changes and remains available for viewing and comparison.

**Project › Revisions…** opens the revisions window.

![The revisions window](images/dialogue-revisions.jpg)

Under "Project revision":

- the list of revisions, frozen or in progress;
- "New revision" opens the next one;
- "Freeze the revision" freezes the current one (this requires the right to freeze);
- "Sign off…" adds a sign-off (created, checked, approved…, depending on the profile);
- "Check the revision" and "Approve the revision" record who checked and approved, and when.

When freezing, the window asks for the **reason for change** of the revised pages (optional), like the "Description
of page modification" window of EPLAN.

The index follows the rule of the profile: 0.1, 0.2… for drafts, then 1.0, 1.1… The profile can also count in
**letters** (A, B, C… Z, AA, like spreadsheet columns, or with its own letters) and drop the number after the point:
with the format `{majeur}` alone, each approved revision takes the next letter and a draft has no published index
(see "Revision" in the profile format).

## Revision of each page {#revision-de-chaque-page}

Each page has its own **index**: it goes up when the page has been changed since the last frozen revision. The title
block displays it. Under "Page revision": the history of the page, "Check the page", "Approve the page", and
"Checked / approved…" to correct these entries by hand.

"Description of page modification…" gives the page its own **description** and **reason for change** in its last
frozen revision ("terminal strip X2 changed to 2.5 mm²", "customer request"). Without a description, the page takes
that of the revision. Both can be corrected later; the index no longer changes. The title block shows them
(`page.revision.description`, `page.revision.motif`), and so does the list of page revisions.

## Revision clouds {#nuages-de-revision}

"Show revision clouds" (or **View › Revision clouds**) surrounds everything that has changed since the last frozen
revision with a cloud, together with the index of the revision. The clouds also go into the PDF.

## Comparing two revisions {#comparer-deux-revisions}

Under "Compare" (or **Tools › Compare revisions…**): choose "From" and "To" (a frozen revision, or the current state),
then "Compare". The table lists each difference: kind (addition, deletion, change), object type, object, property,
value before and after.

## Working with several people {#travailler-a-plusieurs}

Several designers can open the same project at the same time, each in their own browser.

- **The open page is reserved for you.** A colleague who opens it sees it read-only: the status bar says
  "Locked by" and your name. As soon as you switch page or close the tab, it becomes free again.
- **Other people's changes** arrive on their own: a message reports what has changed, and "Reload" updates the screen
  when needed.
- If two people touch the same object, the **Multi-user conflict** window says who holds it and since when. With the
  right to take over a lock, "Take over and save" overrides it; otherwise, close: the page opens read-only.
- Everyone **undoes only their own operations** (see [Undo and redo](16-annuler.md)).

To reserve a project or a page for longer (here 720 minutes, one night):

```
uv run tableau --acteur paul verrou prendre demo DEMO --page =A1+S01/3 --duree 720 --note "reprise du départ"
uv run tableau verrou lister demo DEMO
uv run tableau --acteur paul verrou liberer demo DEMO --page =A1+S01/3
```

## Review comments {#commentaires-de-relecture}

A **comment** is a remark placed on a page: it is not part of the schematic (no cloud, no new index, nothing in the
reports or in the PDF). **Insert › Comment** offers three shapes:

- **Comment**: click where to place it, then type the text;
- **Rectangle comment**: click two corners, then type the text (optional);
- **Polygon comment**: click the vertices, double-click or press Enter to finish.

The comment shows as an orange bubble; it turns green once accepted or completed, grey if rejected or cancelled. Hover
it to read its text and replies; double-click it for its **properties**: author, creation and modification dates,
text, **review state** (no state, in progress, accepted, rejected, cancelled, completed) and a **reply** to add. The
context menu also offers "Reply…", the review state and "Delete comment". Like any change, a comment is undone with
Ctrl+Z.

**Tools › Comments › Comments…** lists all comments of the project, filtered by state. A click opens the page of the
comment, a double-click its properties. "Delete comments…" deletes those of the chosen state (or all) at once, for
example at the end of a review.

### Review by PDF {#relecture-par-pdf}

A reviewer without tableau can annotate the PDF of the project:

1. export the project as PDF (**File › Export › Project PDF**) and send it;
2. the reviewer adds notes, rectangles, highlights or polygons in a PDF reader (Acrobat Reader, Okular, the Firefox
   reader…), then sends the file back;
3. **Tools › Comments › Comments from a reviewed PDF…** (or **File › Import**) takes over the annotations as comments,
   on the right page, with their author, replies and review state.

Each page of a PDF exported by tableau carries the reference of its page: the import finds it even if pages have been
added since. A PDF from another program is read page by page in the order of the project. A second import of the same
PDF skips what was already imported; if the project already has comments imported from a PDF, tableau asks whether to
overwrite them or add the new ones.

## On the command line {#en-ligne-de-commande}

```
uv run tableau --acteur moi revision creer demo DEMO "Modification client" --evenement validation
uv run tableau --acteur moi revision figer demo DEMO
uv run tableau revision comparer demo DEMO --de 1.0 --a 1.1
```

The first approved revision has the number 1.0, the next one 1.1: the comparison therefore needs two frozen
revisions. Without `--evenement`, the revision is a draft (0.1, 0.2…).

Description and reason for change of a revised page, comments:

```
uv run tableau --acteur moi revision figer demo DEMO --motif "customer request"
uv run tableau --acteur moi revision decrire demo DEMO =A1+S01/2 --description "terminal strip X2 in 2.5 mm²"
uv run tableau --acteur moi commentaire ajouter demo DEMO =A1+S01/2 "check the cross-section" --x 120 --y 80
uv run tableau commentaire lister demo DEMO --statut en_cours
uv run tableau --acteur moi commentaire importer demo DEMO reviewed-project.pdf
uv run tableau --acteur moi commentaire supprimer demo DEMO --statut termine
```
