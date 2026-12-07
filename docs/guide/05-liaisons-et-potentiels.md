# Liaisons et potentiels

## L'autoconnexion

Comme dans EPLAN, une liaison naît de l'**alignement** : deux points de connexion face à face, sur la même ligne ou la
même colonne, sans autre point entre eux, sont reliés. Il n'y a pas de fil à tirer entre deux symboles alignés.
Déplacez un symbole : ses liaisons suivent ou disparaissent avec l'alignement. Pendant la pose et le déplacement,
des [repères d'alignement](04-symboles-et-appareils.md#reperes-d-alignement) montrent les points alignés, en vert
quand la liaison se fera.

Pour changer de direction ou dériver, posez des **symboles de liaison** (menu **Insertion**) :

| Outil | Touche | Usage |
|---|---|---|
| Angle | <kbd>A</kbd> | un coude à 90° |
| Dérivation en T | <kbd>J</kbd> | un départ vers deux cibles |
| Double dérivation | <kbd>X</kbd> | un croisement relié |
| Interruption | <kbd>I</kbd> | le fil continue sur une autre page |

Avant de cliquer, <kbd>R</kbd> tourne le symbole. Sur un T posé, <kbd>O</kbd> change l'**ordre de câblage** (quelle
cible est câblée en premier) et <kbd>D</kbd> sa représentation (en T ou en point).

## Ligne de liaison

Quand deux points ne sont pas alignés, **Insertion › Ligne de liaison** (<kbd>F</kbd>) : cliquez le premier point
de connexion, cliquez ailleurs pour faire des coudes, puis cliquez le second point. Un double-clic ou
<kbd>Entrée</kbd> termine ; <kbd>Échap</kbd> abandonne. La ligne suit son point quand le symbole bouge.

## Interruptions

Une interruption porte une **clé** (souvent le nom du potentiel, `L1`, `24V`), demandée à la pose. Deux
interruptions de même clé sont reliées, même sur deux pages : chacune affiche le renvoi vers l'autre (`/12.3`). Pour
changer la clé : clic droit › « Renommer l'interruption… ».

## Potentiels

**Insertion › Définition de potentiel** (<kbd>P</kbd>), puis un clic sur une liaison. La fenêtre demande le nom
(vide : calculé), la tension (`+24VDC`, `230VAC`), la nature, le rôle (`L1`, `N`, `PE`, plus, moins, signal…), la
couleur (`RD`, `BU`, `BK`…) et la section. Le potentiel se propage à tout ce qui est relié, à travers les bornes et
les contacts traversants.

- **Fenêtre › Navigateurs › Navigateur des potentiels** les liste avec leur nature, leurs bornes et les pages
  traversées ; un clic mène à la page. Le bouton ✎ modifie un potentiel (nom, type, tension, couleur, section).
- Clic droit sur un fil › « Surligner le potentiel » : tous les fils du potentiel s'allument dans la couleur de la sélection (bleu).
  <kbd>Échap</kbd> efface.

## Définitions de liaison

**Insertion › Définition de liaison** (<kbd>L</kbd>), puis un clic sur un segment : numéro, couleur, section, indice
de paire. Elle s'applique aux liaisons qui passent par ce segment et prime sur le potentiel. Clic droit ›
« Connexion externe » sort la connexion de la liste de liaisons et des contrôles de câble (elle reste dans le
bornier).

## Numéroter les liaisons

**Projet › Numéroter les liaisons…** pose les numéros selon le format du profil (par connexion, par potentiel, par
page et colonne, ou départ et arrivée). Deux modes :

- « seulement les liaisons sans numéro » ;
- « tout renuméroter (les numéros automatiques sont retirés) » : les numéros posés à la main restent.

## Schéma unifilaire

Sur une page unifilaire, un symbole représente plusieurs conducteurs (un départ moteur triphasé dessiné en un trait).
Sélectionnez le symbole et tapez <kbd>D</kbd> (ou clic droit › « Nombre de conducteurs… ») pour dire combien.
