# Bornes, câbles et fiches

## Borniers et bornes

Comme dans EPLAN, un bornier est un appareil (`-X1`) et chaque borne une de ses fonctions, désignée par son numéro :
`-X1:1`, `-X1:2`… Une borne se pose comme n'importe quel symbole, depuis le navigateur d'appareils.

- **Créer des bornes** : dans le navigateur, le bouton « + bornes » d'un bornier (ou clic droit › « Ajouter des
  bornes… ») ; choisissez l'article de borne et le nombre. Un bornier qui n'existe pas encore se crée avec
  **Insertion › Nouvel appareil…** et un article de borne.
- **Ouvrir le bornier** : le bouton « bornier » du navigateur, ou clic droit › « Ouvrir le bornier ».
- **Supprimer une borne** (ou une broche ajoutée par « + broches ») : clic droit sur la borne, dans le navigateur ou
  la fenêtre du bornier › « Supprimer la borne… » ; elle part entière (tous ses étages) avec ses symboles et ses ponts,
  Ctrl+Z la rend. Ce qui vient de l'article de l'appareil (bobine, broches d'une fiche tirée d'un article) reste.

![Le bornier -X1](images/bornier.jpg)

La fenêtre du bornier montre les bornes dans l'ordre, avec leur article, le côté extérieur et le côté intérieur, le
potentiel et les ponts. Sur chaque ligne :

- « Réserve » marque une borne de réserve ;
- « Pont ↓ » ponte la borne avec la suivante ;
- ↑ et ↓ déplacent la borne dans le bornier.

En haut : « Renuméroter » renumérote les bornes dans leur ordre ; « Article des bornes cochées » et
« Propriétés des bornes cochées » modifient plusieurs bornes à la fois. Le clic droit sur une borne propose aussi
« Borne principale » (pour une borne à étages), « Borne de réserve », « Monter », « Descendre ».

Les bornes à plusieurs étages viennent de leur article : chaque étage est une fonction, l'étage principal porte
l'article.

### Textes des bornes sur le schéma

Comme dans EPLAN, des bornes du même bornier posées côte à côte (même ligne, moins de 15 mm entre deux, rien
d'autre entre elles) forment une **suite** : seule la première porte le repère complet (`=A1+S01-X1:1`), les
suivantes leur numéro seul (`:2`, `:3`). La référence d'article de la borne n'est pas écrite sur le schéma (elle
est dans le bornier et la nomenclature). Les broches d'une fiche suivent la même règle.

Pour une borne, clic droit › « Disposition des textes… » montre l'article ou écrit le texte verticalement. Le
standard peut changer ces réglages pour tout le projet (clé `affichage.bornes` : repère à la première borne ou à
toutes, article, texte vertical). Des bornes trop serrées pour leurs textes se règlent avec
**Édition › Décaler les textes** (voir [Symboles et appareils](04-symboles-et-appareils.md)).

## Câbles

Un câble est aussi un appareil (`-W1`), créé depuis un article de câble : ses conducteurs (couleurs ou numéros,
section, blindage) viennent de l'article.

1. Créez le câble : **Insertion › Nouvel appareil…** avec un article de câble.
2. Dans le navigateur, cliquez la ligne « câble » de l'appareil : l'outil **Câble** (<kbd>W</kbd>) est prêt.
3. Cliquez deux points sur la page, en travers des liaisons à couper : la définition de câble est tracée.
4. Les conducteurs sont **affectés** tout seuls aux liaisons coupées (un conducteur bleu va au neutre, le vert-jaune
   au PE, selon l'ordre réglé).

Le clic droit sur le trait de câble ou « Ouvrir le câble » montre le **panneau du câble** dans les propriétés :
conducteurs et leurs connexions, ordre d'affectation, et les boutons :

- « Affecter » : refaire l'affectation (seulement les conducteurs libres, ou tout) ;
- « Changer l'article » : un autre câble, en gardant les affectations possibles ;
- « Blindage » : cliquer deux points pour dessiner le blindage et son point de raccordement ;
- « Réglages… » : PE multiples, entrée dans l'armoire, longueur hors de l'armoire ;
- « Créer l'article… » : un article de câble confectionné, écrit dans le profil.

**Fenêtre › Navigateurs › Navigateur de câbles** liste les câbles du projet, avec leurs conducteurs et les pages
où ils passent.

## Fiches (connecteurs)

Une fiche est un appareil (`-X3`) dont les fonctions sont des **broches** : mâle, femelle, ou paire mâle-femelle
traversante (le potentiel passe, comme une borne). Les broches viennent de l'article, ou s'ajoutent par « + broches ».

Clic droit › « Ouvrir la fiche » : la liste des broches avec le côté extérieur, le côté intérieur, le conducteur du
câble et le potentiel. « Apparier… » associe une fiche mâle à une fiche femelle d'un autre repère ;
« Enficher… » enfiche la fiche d'un câble confectionné dans une embase.

**Fenêtre › Navigateurs › Navigateur de fiches** les liste toutes.

## Rapports

Le plan de bornes, le plan de câbles, la liste de câbles et le plan de fiches sont des rapports : voir
[Rapports et nomenclatures](09-rapports-et-nomenclatures.md).
