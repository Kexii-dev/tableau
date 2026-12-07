# Démarrer

tableau tourne comme un petit serveur. Vous travaillez ensuite dans le navigateur web, à l'adresse que le serveur
affiche. Il n'y a rien à installer sur les postes des dessinateurs : seul le serveur a besoin du programme.

## Ce qu'il faut

- Python 3.12 et l'outil `uv` sur la machine du serveur.
- Une base de données : un simple fichier **SQLite** pour essayer ou travailler seul, **PostgreSQL** pour travailler
  à plusieurs.
- Un **profil** chargé dans la base : c'est le standard et la bibliothèque de votre organisation (symboles,
  articles, cartouches, formulaires de rapports, règles de repérage). Il joue le rôle du projet de base et des
  données de base d'EPLAN. Le dossier `exemples/profil-demo` en est un exemple.

Dans le dossier du programme, installez une fois les dépendances :

```
uv sync --all-extras
```

## Essayer avec le projet de démonstration

Le plus court chemin : une base SQLite toute prête, avec un coffret complet (schéma, automate, bornes, câbles,
implantation, rapports, révisions).

```
uv run python exemples/demo_editeur.py demo.db
uv run tableau --db sqlite:///demo.db --acteur demo api --ecriture
```

Ouvrez ensuite <http://127.0.0.1:8000/editeur/> dans le navigateur. L'écran d'accueil montre le projet `DEMO` :
cliquez sa vignette pour l'ouvrir.

![Écran d'accueil](images/accueil.jpg)

- `--ecriture` permet de modifier. Sans cette option, l'éditeur s'ouvre en lecture seule.
- `--acteur demo` est le nom écrit dans le journal pour chaque modification (sans connexion par mot de passe).
- `--port 8080` change le port ; `--hote 0.0.0.0 --hote-autorise serveur.atelier` rend le serveur joignable depuis les autres postes sous ce nom (sans `--hote-autorise`, seuls localhost, 127.0.0.1 et [::1] sont acceptés). Sans connexion par mot de passe, quiconque atteint le port agit sous le nom de `--acteur`.

## Préparer sa propre base

1. Choisissez la base. Pour SQLite, un chemin de fichier ; pour PostgreSQL, l'adresse du serveur de base :

   ```
   export TABLEAU_DB_URL=sqlite:///atelier.db
   export TABLEAU_DB_URL=postgresql+psycopg://tableau:motdepasse@serveur:5432/tableau
   ```

   Sans cette variable, chaque commande accepte `--db` avec la même adresse.

2. Créez ou mettez à jour les tables (à refaire après chaque mise à jour du programme) :

   ```
   uv run tableau db migrer
   ```

3. Chargez votre profil et publiez sa version du standard :

   ```
   uv run tableau --acteur moi profil verifier exemples/profil-demo
   uv run tableau --acteur moi profil charger exemples/profil-demo --publier
   ```

4. Lancez le serveur avec l'écriture :

   ```
   uv run tableau --acteur moi api --ecriture
   ```

Quand la base n'est pas à jour, le programme le dit et propose `tableau db migrer`.

## Travailler à plusieurs

Pour plusieurs dessinateurs, prenez PostgreSQL et la connexion par mot de passe : chacun travaille sous son nom, avec
ses droits. Voir [Utilisateurs et droits](15-droits.md) et [Révisions et travail à plusieurs](14-revisions-et-travail-a-plusieurs.md).

```
uv run tableau api --ecriture --authentification mot_de_passe
```

## Et ensuite

- [L'écran](02-ecran.md) pour vous repérer.
- [Projets et pages](03-projets-et-pages.md) pour créer votre premier projet.
