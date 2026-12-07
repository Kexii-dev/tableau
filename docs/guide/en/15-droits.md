# Users and rights {#utilisateurs-et-droits}

Rights management follows that of EPLAN: **rights** (read, change, freeze a revision…) grouped into **roles** (the
user groups of EPLAN), given to **users**.

## The supplied roles {#les-roles-livres}

| Role | What it allows |
|---|---|
| Lecteur (Reader) | read projects |
| Projeteur (Designer) | read, change, create projects, freeze a revision |
| Responsable (Manager) | in addition: delete a project, sign off, check, approve, change the library, load and publish the standard, take over someone else's lock |
| Administrateur (Administrator) | everything, including managing users and roles |

A role is given **for everything**, **for a project**, or **for a structure of a project** (`=A1`: only there).
Administration, library and standard can only be given for everything.

As long as no administrator is declared, rights management is **inactive**: everyone can do everything, like the
unticked "Activate rights management" box of EPLAN. It becomes active as soon as an active user has the
administrator role for everything (an administrator role given for a single project does not count). From then on,
whoever writes must be a declared and active user.

The last active administrator cannot be removed, deactivated or deleted: first appoint another administrator.

## Setting up {#mettre-en-place}

```
uv run tableau --acteur dupont role initialiser
uv run tableau --acteur dupont utilisateur ajouter dupont --nom "Jean Dupont" --initiales JD --role administrateur
uv run tableau --acteur dupont utilisateur mot-de-passe dupont
uv run tableau --acteur dupont utilisateur ajouter paul --nom "Paul Martin" --role projeteur
uv run tableau --acteur dupont utilisateur ajouter lea --nom "Léa Roux"
uv run tableau --acteur dupont utilisateur affecter lea lecteur --projet DEMO --profil demo
uv run tableau api --ecriture --authentification mot_de_passe
```

Every command that writes requires `--acteur`. As long as rights management is inactive, any name is accepted;
afterwards, it must be that of a declared and active user.

The editor then asks for the user name and the password. **File › Sign out** closes the session. Signing in through
the company directory (OpenID Connect) is possible: see `tableau api --help`. The first sign-in links the user to their
directory account; if this account changes (directory migrated, account recreated), sign-in is refused until the
administrator removes the link: `uv run tableau --acteur admin utilisateur delier-oidc dupont`.

## Managing from the editor {#gerer-depuis-l-editeur}

**Tools › Users and roles…** (visible to an administrator, server started with `--ecriture`): the list of users,
their roles and the scope of each. "+ Role" gives a user a role, for everything, a project or a structure; "Remove"
takes it away. Users are declared on the command line (`tableau utilisateur ajouter`).

## Read-only {#lecture-seule}

Without the right to change (or if the server is not started with `--ecriture`), the editor opens **read-only**: the
status bar says so, the editing commands are greyed out and their tooltip says why. You can still read, navigate and
export the PDF.
