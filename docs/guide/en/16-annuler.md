# Undo and redo {#annuler-et-retablir}

**Edit › Undo** (<kbd>Ctrl+Z</kbd>) reverts the last operation; **Edit › Redo** (<kbd>Ctrl+Y</kbd>
or <kbd>Ctrl+Shift+Z</kbd>) does it again. The menu says what will be undone: "Undo: Move 3 objects",
"Redo: Paste 3 objects". The two arrow buttons of the toolbar do the same.

## What you need to know {#ce-qu-il-faut-savoir}

- The stack is **kept by the server**, per project and per user: it survives reloading the page and closing the
  browser.
- It keeps the **last 100 operations**. A new operation clears whatever was left to redo.
- One gesture counts as one operation: moving three objects together is undone in one go.
- If the operation affected another page, the editor opens that page to show you what comes back.
- You only undo **your own** operations. If a colleague has since changed an object of the operation, it can no
  longer be undone: the message says who changed it, nothing is changed, and the stack is cleared down to this
  operation (the older ones can no longer be undone either). A page locked by a colleague also refuses the undo.
- The following cannot be undone: creating or deleting a project (XML import and basic project included), anything
  affecting a revision (new revision, freeze, sign off, check, approve), changes to the profile library and to users,
  and a giant operation (more than 50,000 objects).

## Commands run outside the editor {#les-commandes-faites-hors-de-l-editeur}

The `tableau` commands that change a project (and merging an XML project, importing a DXF) join the same stack:
<kbd>Ctrl+Z</kbd> in the editor also undoes a command run under the same user name. Conversely, on the command line:

```
uv run tableau --acteur moi historique demo DEMO
uv run tableau --acteur moi annuler demo DEMO
uv run tableau --acteur moi annuler demo DEMO --nombre 3
uv run tableau --acteur moi retablir demo DEMO
```

`historique` shows what there is to undo and to redo, most recent first.
