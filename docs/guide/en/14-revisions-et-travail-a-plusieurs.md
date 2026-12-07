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

## Revision of each page {#revision-de-chaque-page}

Each page has its own **index**: it goes up when the page has been changed since the last frozen revision. The title
block displays it. Under "Page revision": the history of the page, "Check the page", "Approve the page", and
"Checked / approved…" to correct these entries by hand.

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

## On the command line {#en-ligne-de-commande}

```
uv run tableau --acteur moi revision creer demo DEMO "Modification client" --evenement validation
uv run tableau --acteur moi revision figer demo DEMO
uv run tableau revision comparer demo DEMO --de 1.0 --a 1.1
```

The first approved revision has the number 1.0, the next one 1.1: the comparison therefore needs two frozen
revisions. Without `--evenement`, the revision is a draft (0.1, 0.2…).
