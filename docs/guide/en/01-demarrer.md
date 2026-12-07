# Getting started {#demarrer}

tableau runs as a small server. You then work in the web browser, at the address the server displays. There is
nothing to install on the designers' workstations: only the server needs the program.

## What you need {#ce-qu-il-faut}

- Python 3.12 and the `uv` tool on the server machine.
- A database: a simple **SQLite** file to try things out or to work alone, **PostgreSQL** to work with several
  people.
- A **profile** loaded into the database: the standard and the library of your organization (symbols, parts, title
  blocks, report forms, device tag rules). It plays the role of the basic project and the master data in EPLAN. The
  `exemples/profil-demo` folder is an example.

In the program folder, install the dependencies once:

```
uv sync --all-extras
```

## Trying it with the demo project {#essayer-avec-le-projet-de-demonstration}

The shortest way: a ready-made SQLite database, with a complete control box (schematic, PLC, terminals, cables,
panel layout, reports, revisions).

```
uv run python exemples/demo_editeur.py demo.db
uv run tableau --db sqlite:///demo.db --acteur demo api --ecriture
```

Then open <http://127.0.0.1:8000/editeur/> in the browser. The start screen shows the `DEMO` project: click its tile
to open it.

![Start screen](images/accueil.jpg)

- `--ecriture` allows changes. Without this option, the editor opens read-only.
- `--acteur demo` is the name written to the log for each change (without password login).
- `--port 8080` changes the port; `--hote 0.0.0.0 --hote-autorise serveur.atelier` makes the server reachable from the other workstations under this name (without `--hote-autorise`, only localhost, 127.0.0.1 and [::1] are accepted). Without password login, anyone who reaches the port acts under the name given by `--acteur`.

## Preparing your own database {#preparer-sa-propre-base}

1. Choose the database. For SQLite, a file path; for PostgreSQL, the address of the database server:

   ```
   export TABLEAU_DB_URL=sqlite:///atelier.db
   export TABLEAU_DB_URL=postgresql+psycopg://tableau:motdepasse@serveur:5432/tableau
   ```

   Without this variable, each command accepts `--db` with the same address.

2. Create or update the tables (repeat after each program update):

   ```
   uv run tableau db migrer
   ```

3. Load your profile and publish its version of the standard:

   ```
   uv run tableau --acteur moi profil verifier exemples/profil-demo
   uv run tableau --acteur moi profil charger exemples/profil-demo --publier
   ```

4. Start the server with write access:

   ```
   uv run tableau --acteur moi api --ecriture
   ```

When the database is not up to date, the program says so and suggests `tableau db migrer`.

## Working with several people {#travailler-a-plusieurs}

For several designers, use PostgreSQL and password login: everyone works under their own name, with their own rights.
See [Users and rights](15-droits.md) and [Revisions and multi-user work](14-revisions-et-travail-a-plusieurs.md).

```
uv run tableau api --ecriture --authentification mot_de_passe
```

## What next {#et-ensuite}

- [The screen](02-ecran.md) to find your way around.
- [Projects and pages](03-projets-et-pages.md) to create your first project.
