# Projets et pages

## Créer un projet

**Fichier › Nouveau projet…** (<kbd>Ctrl+N</kbd> ; dans un navigateur web, qui garde <kbd>Ctrl+N</kbd> pour une nouvelle fenêtre : <kbd>Alt+N</kbd>) demande :

- le **profil** : le standard et la bibliothèque à suivre ;
- le **code** du projet (lettres, chiffres, `-`, `_`, `.`), par exemple `TC-02` ;
- le **titre**, repris par le cartouche ;
- la **langue du projet** : celle des textes dessinés (par défaut, celle du profil) ;
- les premiers **repères de structure**, par exemple `=A1+S01` (installation `=A1`, lieu de montage `+S01`).

Pour repartir d'un projet existant : **Fichier › Nouveau projet depuis un modèle…**. Le projet choisi est copié en
entier sous un nouveau code (sans ses révisions). Un projet enregistré par **Projet › Créer un projet de base…**
est aussi proposé là, comme un projet de base d'EPLAN.

Pour ouvrir un projet : **Fichier › Ouvrir un projet…** (<kbd>Ctrl+O</kbd>), **Fichier › Projets récents**, ou
l'écran d'accueil (**Fichier › Accueil**).

## Propriétés du projet

**Projet › Propriétés du projet…** montre le code, le profil, la langue, et permet de changer le titre et les
propriétés libres (client, numéro d'affaire, lieu…). Le cartouche et les rapports les lisent.

## Repères de structure

Les repères de structure suivent la norme IEC 81346, comme dans EPLAN : `==` fonction supérieure, `=` installation,
`++` lieu d'installation, `+` lieu de montage, `&` documentation, `#` champ libre. Une armoire est un lieu de montage
`+`.

**Projet › Repères de structure…** les liste avec leur description. « + Repère de structure » en ajoute un. Chaque
page et chaque appareil porte sa structure ; un appareil sans structure prend celle de sa page.

## Ajouter une page

**Fichier › Nouvelle page…**, le bouton « + Nouvelle page » du panneau Projet, ou le clic droit sur une page de
l'arborescence (« Nouvelle page avant… », « Nouvelle page après… »). La fenêtre demande :

- le **numéro** de la page (le suivant libre est proposé) et son **nom** ;
- sa **structure** : les repères existants sont proposés ;
- son **type** :

| Type | Usage |
|---|---|
| multipolaire | le schéma développé, avec autoconnexion et renvois |
| unifilaire | vue d'ensemble en un trait (départs, protections) |
| vue d'ensemble | vue d'ensemble d'un appareil, d'un automate |
| graphique (dessin libre) | dessin sans valeur électrique |
| implantation | armoire, plaque, rails, à l'échelle (voir [Implantation](10-implantation-3d-fabrication.md)) |
| page de garde | la page de titre, d'après un formulaire du profil |

Une page d'implantation demande en plus son **échelle** (1:5 par exemple) et sa **vue** (face, porte, côté gauche,
côté droit). Les pages de rapport ne se créent pas ici : voir [Rapports](09-rapports-et-nomenclatures.md).

![Une page de garde](images/garde.jpg)

## Renommer ou supprimer une page

Clic droit sur la page dans l'arborescence :

- « Renommer… » change son nom (le numéro et la structure restent) ;
- « Propriétés de la page… » montre la page dans le panneau Propriétés : nom, type, structure, indice de révision ;
- « Supprimer la page… » (aussi **Fichier › Supprimer la page…**) : la page et ce qui y est dessiné. Les appareils
  restent dans le projet ; leurs symboles deviennent « non placés ». La suppression s'annule par <kbd>Ctrl+Z</kbd>.

« Vérifié / validé… » (clic droit dans une zone vide de la page, ou fenêtre **Projet › Révisions…**) : qui a vérifié
et validé la page ouverte, et quand.

## Importer

- **Fichier › Importer › Projet XML…** crée un projet depuis un fichier d'échange de tableau.
- **Fichier › Importer › Fusionner un projet XML…** ajoute dans le projet ouvert ce qu'un fichier d'échange apporte
  (par exemple un lot dessiné par un sous-traitant).
- **Fichier › Importer › DXF dans la page…** pose un dessin DXF (une façade, un plan) en dessin libre sur la page.
