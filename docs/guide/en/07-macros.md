# Macros {#macros}

A macro is a reusable piece of schematic from the profile: a motor feeder, a sensor connection. As in
EPLAN, it can have **variants** (A, B…) and **value sets** (24 V, 230 V) that fill in its
texts and its parts.

## Inserting a macro {#inserer-une-macro}

1. **Insert › Insert macro…** opens the **Macros** tab of the left panel.
2. Choose the **macro**, its **variant**, its **value set**, the **rotation** and, if needed, "Mirror
   (macro flipped)".
3. Options: "Also insert the macro box" (the frame of the macro stays on the page) and "Adopt PLC
   addresses".
4. "Insert", then a click on the page: the macro is placed from its insertion point.
   <kbd>Esc</kbd> cancels.

Device tags already used in the project are **renumbered** on insertion (`-K1` becomes `-K2`), and the message says so.

## Keeping track of inserted macros {#suivre-les-macros-inserees}

Each insertion keeps its link to its macro. The "Inserted macros" list in the Macros tab says whether it is up to
date or outdated (the macro in the profile has changed since). Right-click an insertion:

- "Go to the page";
- "Update": redoes the insertion with the new macro;
- "Variant and value set…": **swaps the variant** (another one of the same representation type, e.g. vertical for
  horizontal), chooses **another value set** (24 V → 48 V) or changes the **values of the variables**, like the
  placeholder object and "Swap variant" in EPLAN. The macro is placed again at the same spot; device tags and what you
  changed in the project stay (on a conflict, the same window as the update lets you choose). Another value set drops
  the values typed at insertion, except those you change in the same window;
- "Detach…": the content stays, the link is dropped.

"Update macros" updates all the outdated insertions.

**Placeholder objects on the page.** A window or symbol macro whose macro has value sets or variables shows a green
**anchor** on its page, above and to the left of its insertion point, like EPLAN's placeholder object. A click on the
anchor **selects the associated objects** (those the macro placed that are still there); a double-click opens
"Variant and value set…" to **assign another value set**; the right-click also offers "Update" and "Detach…" (the
anchor goes, the content stays). The anchor is an editing object: it is neither printed nor exported, and
**View › Placeholder objects** hides or shows it (like EPLAN's placeholder object layer). On the command line:
`tableau macro inserees … --remplacements`.

## Creating a macro {#creer-une-macro}

1. **Insert › Macro box** (<kbd>K</kbd>): click two corners around the schematic to be reused, then the insertion
   point.
2. Select the macro box: <kbd>E</kbd> gives it its name and its variant, <kbd>O</kbd> adds or removes objects
   manually.
3. <kbd>Enter</kbd> (or right-click › "Create the macro") creates the macro. The window that opens offers
   "Save in the profile" or "Download" for the macro file.

Content placed manually before the macro can be attached to it: select it, right-click › "Attach to a
macro…".

## Symbol macros {#macros-de-symbole}

A part can offer **symbol macros** (a device drawn with its texts and its terminals). They
appear in the "Symbol selection" window when you place a function of this part.
