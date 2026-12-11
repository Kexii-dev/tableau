# Command line {#ligne-de-commande}

Everything the editor does can also be done with the `tableau` command: to prepare a database, automate a repetitive
task, or work without a browser. Each command has its own help:

```
uv run tableau --help
uv run tableau projet --help
uv run tableau projet creer --help
```

## Common options {#options-communes}

| Option | Purpose |
|---|---|
| `--db URL` | the database (otherwise the `TABLEAU_DB_URL` variable) |
| `--acteur NOM` | required for any command that writes: the name written in the log; as soon as rights management is active, a declared user whose rights are enforced |
| `--langue fr`, `de`, `en` | the language of the messages and of the help |

They go **before** the command: `tableau --acteur moi projet creer …`.

A device tag that starts with `-` goes after `--`, so that it is not read as an option:

```
uv run tableau --acteur moi symbole placer demo DEMO 1 100 60 --variante B -- -K1
```

## The commands {#les-commandes}

Each row gives a group and its subcommands (`tableau projet creer`, `tableau projet lister`…). The details of each
option are in `--help`.

### Database, profile and library {#base-profil-et-bibliotheque}

| Command | For |
|---|---|
| `db migrer` | create or update the tables |
| `profil verifier`, `charger` | check a profile on disk; load it into the database (standard and library) |
| `biblio verifier`, `charger` | check the library alone; reload it (profile already loaded) |
| `biblio chercher` | search for a part (part number, identifier, supplier part number) |
| `biblio importer` | convert a BMEcat or EDZ manufacturer catalogue into a parts file of the profile; the EDZ (zip or 7-Zip, the one from EPLAN Data Portal) can stay inside the zip downloaded from CADENAS PARTcommunity, whose STEP model is reported, to be meshed with `biblio step` |
| `biblio step` | mesh a manufacturer's STEP 3D model (requires the `step` extra) |
| `biblio articles` | parts management: all parts of the profile, hidden ones included, with their file and origin (`--filtre atelier\|fichier\|surcharge\|masque\|abandonne`, `--propriete "In>=10;fabricant=acme"`) |
| `biblio supprimer`, `masquer`, `afficher`, `original` | delete a workshop part or hide a part from another file (`--confirmer` if a project uses it); show it again; remove its override |
| `repere verifier`, `convertir` | check device tags against the standard; convert old device tags |
| `regles lister`, `schema` | the catalogue of check rules; the check scheme of a profile |
| `dictionnaire lister`, `exporter`, `tester`, `importer` | the translation dictionary (see [Translation](12-traduction.md)) |

### Projects {#projets}

| Command | For |
|---|---|
| `projet creer`, `lister`, `montrer`, `modifier` | create a project, list them, see its content, its properties |
| `projet renommer`, `supprimer` | change the project code; delete it permanently (`--confirmer CODE`) |
| `projet standard` | switch the project to the active version of the standard (`--simuler`: preview) |
| `projet base lister`, `nouveau`, `enregistrer` | the basic projects of the profile: start from one, write one |
| `projet controler`, `schema-controle` | check the project; see or change its check scheme |
| `message lister`, `traiter`, `rouvrir`, `nettoyer` | the check messages: mark as processed, reopen, clear markings whose object is gone |
| `projet exporter-xml`, `importer-xml`, `fusionner-xml` | XML exchange (see [Exporting](13-exports.md)) |
| `projet traduire` | fill in the missing languages from the dictionary |
| `projet retirer-traduction` | remove the translations of one or more languages (`--langue`, repeatable; not the project language; undoable) |
| `projet statistiques` | pages per page type (last change, frozen reports) and totals |
| `structure ajouter` | add a structure identifier |
| `structure lister`, `modifier`, `supprimer` | identifiers in their order; rename, describe; delete an unused one (`--inutilises`: all) |
| `structure deplacer`, `trier` | order of the identifiers of an aspect (the page order follows) |

### Schematic {#schema}

| Command | For |
|---|---|
| `page ajouter`, `lister` | create a page (multi-line, panel layout, title page…), list them |
| `page dessin` | place a free drawing (text, note, frame, line, rectangle, circle, ellipse, polyline) |
| `page verification` | checked / approved of the page |
| `page modifier`, `numeroter`, `copier`, `deplacer` | page properties (number, structure, type, frame…); number pages with preview (`--simuler`); copy pages with their content; move pages (structure, numbers) |
| `page dxf`, `importer-dxf` | export pages to DXF; place a DXF on a page |
| `appareil ajouter`, `article`, `modifier`, `supprimer` | devices; `modifier` does bulk editing (all or nothing) |
| `appareil numeroter` | number device tags according to the standard |
| `appareil importer` | import devices from a spreadsheet (CSV, XLSX) with a field assignment scheme |
| `appareil externe`, `representations`, `vue-ensemble` | external representation, pair cross-references, overview |
| `appareil representation`, `fonction`, `echanger`, `selection` | normal, external or graphical representation, unplaced function, exchange two tags, device selection |
| `appareil nouveau-repere` | find new device tag (next free counter of its letter) |
| `symbole placer`, `variante`, `variantes`, `remplacer` | place a symbol, change its variant (A to H), exchange it |
| `symbole reprendre`, `representation`, `renvois` | take over the neighbouring device tag, representation type, cross-reference display |
| `boite-noire poser`, `point`, `symbole`, `representation`, `supprimer` | black boxes and their connection points |
| `liaisons numeroter`, `lister`, `modifier`, `interruptions`, `dessiner`, `definir`, `noeud`, `interruption`, `couper`, `echanger`, `garder-fil` | numbers (preview, chosen pages), connection and interruption point navigators, connection lines, definition points, order at the node, interruption point cross-references (chain, star), break points, exchange source and target, keep a wire between two terminals of the same strip |
| `potentiel lister`, `modifier` | potentials |
| `macro lister`, `inserer`, `inserees`, `actualiser`, `changer` | insert a macro and track its insertions, swap their variant or value set (see [Macros](07-macros.md)) |
| `macro rattacher`, `oublier` | link a content to its macro, or detach it |
| `macro creer`, `bord`, `bord-objets`, `bords`, `generer` | create a macro from a page or from its macro boxes |

### Terminals, cables, plugs, PLCs {#bornes-cables-fiches-automates}

| Command | For |
|---|---|
| `bornier bornes`, `montrer`, `numeroter`, `deplacer` | add terminals, see the terminal strip, renumber, reorder |
| `bornier trier`, `decaler` | sort terminals (numeric, alphanumeric, page-based), shift designations by an offset |
| `bornier controler` | check terminal strip: the messages of the strip and its terminals |
| `bornier pont`, `reserve`, `principale` | jumpers, spare terminals, main terminal |
| `bornier article`, `modifier` | bulk editing of terminals |
| `bornier permuter`, `accessoire`, `retirer-accessoire`, `commuter`, `type-potentiel` | swap internal / external, alignable accessories, switching jumper, potential type of a level |
| `cable ajouter`, `regler`, `montrer` | create a cable, its settings, its conductors |
| `topologie point`, `cible`, `chemin`, `modifier`, `supprimer`, `router` | topology network between enclosures: routing points and paths, targets, Route command (`--etat`: without writing) |
| `implantation jeu-barres`, `implantation adaptateur`, `implantation poles` | busbar system (poles, centre distance, supports, current), adapter of a device placed on the bars, poles it takes (`L1`, `L2-L3`, `L1+N`; also `placer --poles`) |
| `barre-phase creer`, `lister`, `modifier`, `supprimer` | phase busbar connections: connections carried by a busbar |
| `cable generer`, `supprimer-automatiques` | generate cables automatically, delete the generated cables |
| `cable poser`, `blindage` | draw the cable definition and the shield on the page |
| `cable affecter`, `echanger`, `changer-article`, `article` | assign the conductors, exchange them, change the part, assembled cable part |
| `fiche ajouter`, `broches`, `montrer`, `apparier`, `enficher` | plugs and their pins |
| `fiche trier`, `deplacer` | sort pins, move a pin |
| `automate ajouter`, `regler`, `changer-article` | PLC cards |
| `automate station`, `stations`, `relier`, `delier`, `bus` | CPU, stations and bus topology |
| `automate points`, `point`, `adresser`, `montrer`, `vue-ensemble` | points, addresses, list of inputs and outputs |
| `automate aml`, `importer-aml`, `mnemoniques` | AutomationML exchange; symbolic address table as CSV, or SDF, SEQ, ASC assignment list |
| `automate liste-affectation`, `mnemoniques-auto`, `deplacer` | assignment list for the PLC software; symbolic addresses by target tracking; move PLC inputs/outputs |

### Panel layout and manufacturing {#implantation-et-fabrication}

| Command | For |
|---|---|
| `implantation regler`, `montrer` | scale of the page; panel layout navigator |
| `implantation objet`, `decoupe` | enclosure, mounting panel, rail, wire duct, door, cut-out, routing path, restricted area |
| `implantation chemin`, `passage`, `plage`, `trace` | routing settings: routing paths, wiring openings, routing ranges, imposed tracks |
| `implantation placer`, `tourner`, `deplacer`, `retirer` | place a device (or a terminal strip) and handle it |
| `implantation degagements` | mounting clearances of a placed device |
| `implantation serrer`, `dimensions` | line up without gaps on a rail; update the part dimensions of placements |
| `implantation zone` | scope of a restricted area: drilling, placement (locked area) or both |
| `implantation legende` | enclosure legend of a mounting panel: item numbers, window or page legend |
| `implantation poids` | total weight of each enclosure (placed parts, enclosure, mounting panel, profiles in proportion to their length) |
| `implantation thermique` | thermal design: power dissipation, temperature rise and cooling need of each enclosure |
| `implantation accessoires`, `accessoire` | suggested rail accessories; end stop, end plate, separator |
| `implantation router` | route the wires through the wire ducts: lengths, paths |
| `implantation usinages` | drilling plan, DXF, CSV, machine files, drilling template PDF 1:1 |
| `implantation fils-machine` | file of the routed wires for a wire processing machine |
| `implantation exporter-3d` | 3D model: glTF, STEP or JSON scene |

### Outputs {#sorties}

| Command | For |
|---|---|
| `nomenclature` | the computed bill of materials |
| `fourniture ajouter`, `lister`, `modifier`, `supprimer` | project parts: parts of the project without a device (see [Project parts](09-rapports-et-nomenclatures.md#fournitures)) |
| `positions` | number the items of the bill of materials (see [Numbering items](09-rapports-et-nomenclatures.md#numeroter-les-positions)) |
| `rapport ajouter`, `lister`, `generer`, `lignes`, `supprimer`, `figer`, `decouper` | reports as pages (see [Reports](09-rapports-et-nomenclatures.md)) |
| `rapport modele ajouter`, `depuis`, `lister`, `supprimer`, `exporter`, `importer`, `generer` | the report templates of the project (see [Report templates](09-rapports-et-nomenclatures.md#modeles-de-rapports)) |
| `rapport integrer`, `integres`, `retirer-integre` | reports embedded in a page (see [Embedded report](09-rapports-et-nomenclatures.md#rapport-integre-dans-une-page)) |
| `exporter` | a list based on an export template of the profile |
| `pdf` | the PDF of the project |

### Revisions, undo, multi-user work {#revisions-annulation-travail-a-plusieurs}

| Command | For |
|---|---|
| `revision creer`, `figer`, `viser`, `montrer` | open, freeze and sign off a revision; list them |
| `revision verifier`, `valider` | checked by and approved by, on a frozen revision or a page |
| `revision pages`, `nuages`, `comparer` | page revisions, clouds, comparison of two revisions or two projects |
| `revision decrire` | description and reason for change of a revised page |
| `commentaire ajouter`, `lister`, `modifier`, `repondre`, `supprimer`, `importer` | review comments; `importer` takes over the annotations of a reviewed PDF |
| `annuler`, `retablir`, `historique` | the undo stack (see [Undo and redo](16-annuler.md)) |
| `rechercher`, `remplacer` | find a text in the project, replace it in a single undoable operation (see [Finding and replacing in the project](02-ecran.md#rechercher-et-remplacer-dans-le-projet)) |
| `verrou lister`, `prendre`, `liberer`, `nettoyer` | locks; `prendre --forcer` takes over someone else's, `nettoyer` clears the expired ones |

### Users and server {#utilisateurs-et-serveur}

| Command | For |
|---|---|
| `utilisateur ajouter`, `lister`, `montrer`, `modifier` | declare, see, rename or deactivate a user |
| `utilisateur affecter`, `role`, `mot-de-passe` | give or remove a role; the sign-in password |
| `utilisateur delier-oidc` | remove the link with the identity provider account (OIDC): realm changed, account recreated |
| `role initialiser`, `lister`, `creer`, `modifier`, `supprimer` | roles (see [Rights](15-droits.md)) |
| `droit lister` | the catalogue of rights |
| `session lister`, `revoquer` | the sign-in sessions to the editor; close one, those of a user, or the expired ones |
| `api` | start the editor server |

## Examples {#exemples}

```
uv run tableau --acteur moi projet creer demo P1 "Projet un" --propriete client="Client exemple"
uv run tableau --acteur moi structure ajouter demo P1 =A1 --description "Commande"
uv run tableau --acteur moi page ajouter demo P1 1 --structure =A1+S01 --nom "Alimentation"
uv run tableau --acteur moi appareil ajouter demo P1 --structure =A1+S01 --article volta:RL-24-1W
uv run tableau --acteur moi appareil numeroter demo P1 --simuler
uv run tableau --acteur moi liaisons numeroter demo P1
uv run tableau projet controler demo P1
uv run tableau pdf demo P1 --sortie P1.pdf
```

`--simuler` shows what would change without writing anything: try it first for a numbering or an import.
