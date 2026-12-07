# Utilisateurs et droits

La gestion des droits suit celle d'EPLAN : des **droits** (lire, modifier, figer une révision…) réunis en **rôles**
(les groupes d'utilisateurs d'EPLAN), donnés aux **utilisateurs**.

## Les rôles livrés

| Rôle | Ce qu'il permet |
|---|---|
| Lecteur | lire les projets |
| Projeteur | lire, modifier, créer des projets, figer une révision |
| Responsable | en plus : supprimer un projet, viser, vérifier, valider, modifier la bibliothèque, charger et publier le standard, reprendre le verrou d'un autre |
| Administrateur | tout, y compris gérer les utilisateurs et les rôles |

Un rôle se donne **pour tout**, **pour un projet**, ou **pour une structure d'un projet** (`=A1` : seulement là).
Administration, bibliothèque et standard ne se donnent que pour tout.

Tant qu'aucun administrateur n'est déclaré, la gestion des droits est **inactive** : tout le monde peut tout faire,
comme la case « activer la gestion des droits » décochée d'EPLAN. Elle s'active dès qu'un utilisateur actif a le rôle
administrateur pour tout (un rôle administrateur donné pour un seul projet ne compte pas). Ensuite, tout acteur d'une
écriture doit être un utilisateur déclaré et actif.

Le dernier administrateur actif ne peut pas être retiré, désactivé ni supprimé : nommez d'abord un autre
administrateur.

## Mettre en place

```
uv run tableau --acteur dupont role initialiser
uv run tableau --acteur dupont utilisateur ajouter dupont --nom "Jean Dupont" --initiales JD --role administrateur
uv run tableau --acteur dupont utilisateur mot-de-passe dupont
uv run tableau --acteur dupont utilisateur ajouter paul --nom "Paul Martin" --role projeteur
uv run tableau --acteur dupont utilisateur ajouter lea --nom "Léa Roux"
uv run tableau --acteur dupont utilisateur affecter lea lecteur --projet DEMO --profil demo
uv run tableau api --ecriture --authentification mot_de_passe
```

Toute commande qui écrit demande `--acteur`. Tant que la gestion est inactive, n'importe quel nom est accepté ; ensuite,
il doit être celui d'un utilisateur déclaré et actif.

L'éditeur demande alors l'identifiant et le mot de passe. **Fichier › Déconnexion** ferme la session. Une connexion
par l'annuaire de l'entreprise (OpenID Connect) est possible : voir `tableau api --help`. La première connexion lie
l'utilisateur à son compte de l'annuaire ; si ce compte change (annuaire migré, compte recréé), la connexion est refusée
jusqu'à ce que l'administrateur défasse le lien : `uv run tableau --acteur admin utilisateur delier-oidc dupont`.

## Gérer depuis l'éditeur

**Outils › Utilisateurs et rôles…** (visible pour un administrateur, serveur lancé avec `--ecriture`) : la liste des
utilisateurs, leurs rôles et la portée de chacun. « + Rôle » donne un rôle à un utilisateur, pour tout, un projet ou une
structure ; « Retirer » l'enlève. Les utilisateurs se déclarent en ligne de commande (`tableau utilisateur ajouter`).

## Lecture seule

Sans le droit de modifier (ou si le serveur n'est pas lancé avec `--ecriture`), l'éditeur s'ouvre en **lecture
seule** : la barre d'état le dit, les commandes de modification sont grisées et leur info-bulle dit pourquoi. On peut
toujours lire, naviguer, exporter le PDF.
