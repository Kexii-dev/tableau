# Checks {#controles}

tableau checks the project continuously, like the project check runs of EPLAN: duplicate device tags, open
connection points, cables without an assigned conductor, terminals without a part, duplicate PLC addresses,
overlapping panel layout objects… The checks **warn**; they do not stop you from drawing (except for an error of the
online check, see below).

## Reading the messages {#lire-les-messages}

The **Checks** block of the right panel, collapsed by default (click its title or the count in the status bar),
lists the messages of the project. An error is shown in red, a warning in
orange. The status bar gives their number; clicking it opens the list. **Tools › Checks and check scheme…** also
leads there.

- Clicking a message (or <kbd>Enter</kbd>) takes you to the object concerned, on its page, selected: the named
  function (`-B1:2`), otherwise the device, the schematic before the overview. A device without a representation (or a
  location, `+S01`) opens the device navigator filtered on its tag.
- The tooltip of a message gives the rule that produced it and its severity.

## Limiting the list {#limiter-la-liste}

Like the EPLAN check run on part of the project:

- right-click a page in the page tree › "Check these pages" (the pages chosen with <kbd>Shift</kbd>+click if it is
  one of them), or a structure level (all its pages): the list keeps only the messages that concern these pages,
  those of the page and those of the devices shown on it. A "Scope" line at the top of the list says so; its
  "Entire project" button brings the whole list back. Messages of the entire project (standard, revision) and those
  of a device shown nowhere belong to no page;
- the "Limit to selection" box keeps only the messages of the devices selected on the page or in the list of the
  device navigator; without a selection,
  those of the pages chosen in the page tree, otherwise those of the open page. The list follows the selection.

The count in the status bar stays the one of the entire project.

## Overlapping texts {#textes-qui-se-chevauchent}

On each schematic page, the rule `schema.textes` (warning) reports property texts (device tag, part,
cross-references, connection point designations, cable and potential texts, free texts) that overlap, and those
crossed by a line: a connection, the line of a symbol, a graphic line. One message per pair, for example
"overlapping texts: "=A1+S01-X1:1" and =A1+S01-X1 ":2"" or "text =A1+S01-F1 "MCB-C10-1P" touches a
connection". Clicking the message opens the page and selects the symbol whose text is concerned. **Edit › Shift
texts** rearranges them (see [Symbols and devices](04-symboles-et-appareils.md)). The rule is checked when the project
is checked, not online.

## Choosing the check scheme {#choisir-le-schema-de-verification}

The "Scheme" list chooses the **check scheme** of the profile (in the demo profile: "All checks",
"Design in progress", "Before delivery"): it states which rules are active and with which severity. A project in the
design phase tolerates what a delivery rejects.

## Processing a message {#traiter-un-message}

A justified message (a spare terminal left free, an intended deviation) is **processed**: tick its box, add a
comment if you wish, and state whether it is processed for all check schemes or only for this one. The message stays
in the list, greyed out, with who processed it and when; "Hide processed" hides them. Untick the box to reopen it.

## Online check {#verification-en-ligne}

Some rules are checked at the moment of input: an "Online check" banner appears on the page with the messages of the
last change. Depending on the check scheme, an error can reject the input ("input refused"): nothing is written;
correct it, then try again.

## On the command line {#en-ligne-de-commande}

```
uv run tableau projet controler demo DEMO
uv run tableau projet controler demo DEMO --masquer-traites
uv run tableau projet controler demo DEMO --structure +S01 --page =A1+S02/3
uv run tableau regles lister
```
