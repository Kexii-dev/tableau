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

## Point de coupure

Deux points alignés qui ne doivent **pas** être reliés (par exemple les contacts auxiliaires d'un disjoncteur moteur
posés l'un sous l'autre) : **Insertion › Point de coupure** (<kbd>Ctrl+B</kbd>), puis cliquez sur la liaison de
l'autoconnexion, entre ses deux points. La liaison disparaît et l'autoconnexion ne la refait plus, même quand le
schéma bouge ; inutile de décaler un symbole. Comme la commande « Verbindung unterbrechen » d'EPLAN, le point de
coupure n'a pas de point de connexion et **ne s'imprime pas** : l'éditeur le montre par une petite croix en
pointillé, pour pouvoir le sélectionner, le déplacer le long de la liaison ou le supprimer (la liaison revient).

Il ne coupe que l'autoconnexion : une ligne de liaison dessinée relie toujours ses deux bouts. Il se copie, se colle,
part dans les macros et dans l'échange XML comme les autres objets de la page. En ligne de commande :
`tableau liaisons couper PROFIL PROJET PAGE X Y` (`--retirer` pour l'enlever).

Les repères d'alignement tiennent compte des points de coupure : en posant ou en glissant un symbole, deux points face
à face séparés par une coupure n'ont qu'un repère gris (alignés), pas vert, puisqu'ils ne se relieront pas. Si l'on
déplace ou supprime ensuite un symbole, un point de coupure peut ne plus se trouver sur aucune liaison de
l'autoconnexion : il ne coupe plus rien, mais couperait la prochaine liaison tirée à cet endroit. Le contrôle du
projet le signale par l'avertissement `liaison.coupure_orpheline` (page et position du point) ; rien n'est supprimé
de lui-même, à vous de le déplacer ou de l'effacer.

## Interruptions

Une interruption porte une **clé** (souvent le nom du potentiel, `L1`, `24V`), demandée à la pose. Deux
interruptions de même clé sont reliées, même sur deux pages : chacune affiche le renvoi vers l'autre (`/12.3`). Pour
changer la clé : clic droit › « Renommer l'interruption… ». Comme « placer une interruption existante » d'EPLAN, le
champ de la clé propose les noms du projet : d'abord les interruptions encore **sans vis-à-vis** (avec leur page),
puis les autres interruptions, puis les potentiels. Le nom d'une définition de potentiel propose de même les noms de
potentiel du projet.

**Fenêtre › Navigateurs › Navigateur des interruptions** les liste toutes : nom, page, potentiel, renvois (en chaîne ou en étoile, tels que dessinés). Une
interruption sans vis-à-vis est soulignée. Un clic sélectionne l'interruption sur sa page ; clic droit › « Renommer
(toutes celles de ce nom)… » change la clé de toutes les interruptions du même nom en une seule opération.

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

**Insertion › Définition de liaison** (<kbd>L</kbd>), puis un clic sur un segment : numéro, couleur, section,
section alternative (`14 AWG`, `250 kcmil` : saisie à la main, hors gestion des articles, comme EPLAN), indice
de paire. Elle s'applique aux liaisons qui passent par ce segment et prime sur le potentiel. Clic droit ›
« Connexion externe » sort la connexion de la liste de liaisons et des contrôles de câble (elle reste dans le
bornier).

**Fenêtre › Navigateurs › Navigateur des connexions** liste les connexions du projet : numéro, de, vers, potentiel,
couleur, section, pages (colonnes au choix). Un clic va au graphique : le point de définition de la connexion est
sélectionné, ou, sans point, un repère passager marque son premier tronçon. Double-clic, ou clic droit › « Propriétés
de la connexion… » (plusieurs lignes choisies : « Modifier… ») : numéro, couleur, section, section alternative et type
de conducteur s'écrivent sur **tous** les points de définition de la connexion ; s'il n'y en a pas, un point est posé
sur son premier tronçon. Un numéro saisi ici devient manuel : la renumérotation le garde. Un point posé sur un
tronçon commun à plusieurs connexions (dérivation) vaut pour toutes, comme sur le dessin.

### Échanger source et cible

Une connexion va de sa **source** à sa **cible** (colonnes « de » et « vers »), dans l'ordre de lecture du schéma ou
dans l'ordre de câblage choisi au nœud. Pour la retourner, comme « Quelle und Ziel vertauschen » d'EPLAN : clic droit
sur le fil, sur sa ligne de liaison ou sur son point de définition › **Échanger source et cible**, ou dans le
navigateur des connexions (plusieurs lignes à la fois). Le sens est gardé sur la connexion : un point de définition de
liaison posé à la main sur un tronçon propre à la connexion le porte (⇄ à l'écran, rien à l'impression) ; s'il n'y en a
pas, un point est posé au tiers de son tronçon. Échanger à nouveau rend le sens calculé (le point qui ne porte plus rien
est retiré). Sur un tronçon commun à plusieurs connexions (dérivation), la commande est grisée : choisir un tronçon
propre, ou passer par le navigateur. Tout ce qui dépend d'un bout suit : liste de liaisons, navigateur, numérotation,
échange XML, le **tracé imposé ou dessiné** d'un fil routé (sa clé `de|vers` et son parcours, à l'envers) et le texte
de l'affectation d'un conducteur de câble. Un pont saisi au bornier ou une liaison par barre de phase n'a pas de sens à échanger ; un pont créé d'office par une
liaison du schéma (deux bornes d'un même bornier) garde le sens de sa liaison et s'échange comme elle.
En ligne de commande : `tableau liaisons echanger PROFIL PROJET -- DE VERS`.

Le bouton **Arbre** du navigateur range les connexions comme EPLAN : par structure (`=A1+S01`), puis par appareil, chaque
connexion sous **sa source et sous sa cible** (une seule fois si ses deux bouts sont sur le même appareil). Le filtre,
le clic (aller au graphique), le double-clic et le clic droit y font la même chose que dans la liste ; **Liste** revient
à la vue en colonnes. En ligne de commande : `tableau liaisons lister … --arbre`.

## Numéroter les liaisons

**Projet › Numéroter les liaisons…** pose les numéros selon le format du profil (par connexion, par potentiel, par
page et colonne, ou départ et arrivée). Deux modes :

- « seulement les liaisons sans numéro » ;
- « tout renuméroter (les numéros automatiques sont retirés) » : les numéros posés à la main restent.

Le champ **Pages** limite la numérotation aux connexions qui passent par ces pages (`21, 22` ; vide : tout le
projet) ; les numéros ne sont posés que sur ces pages, et « tout renuméroter » ne retire que les numéros automatiques
de ces pages. Le bouton **Aperçu** montre d'abord le résultat, connexion par connexion (de → vers, numéro avant →
après) ; « Appliquer » numérote.

Le profil règle aussi, comme EPLAN :

- le **nombre de points** posés par connexion (`points`) : un par connexion (défaut), un sur chaque tronçon, un par
  page, ou aux deux bouts ;
- la **remise à zéro du compteur** (`remise_a_zero` d'un format) : par structure, par page ou par colonne de la
  source. Le format doit porter le critère (`{page}.{n}` pour une remise par page), sinon les numéros se répéteraient :
  le contrôle du profil le signale.

## Liaison par barre de phase

Des disjoncteurs alimentés par un peigne ne sont pas câblés fil à fil. Comme la « Phasenschienenverbindung » d'EPLAN,
une **barre de phase** porte alors les connexions du schéma : dessinez l'alimentation commune comme d'habitude, puis
convertissez les connexions.

- Sélectionnez les appareils (<kbd>Maj</kbd>+clic sur la page, ou plusieurs lignes du navigateur des appareils), clic
  droit › **Convertir en barre de phase…** : toutes les connexions qui les relient entre eux passent sur la barre.
- Ou, dans le navigateur des connexions, choisissez les connexions, clic droit › **Convertir en barre de phase…**.

Le dialogue demande l'article de la barre (le peigne) et, si vous voulez, sa désignation (`BP1` proposée). Sur le
schéma, les liaisons portées par la barre se dessinent en **trait de barre** (épais), avec la désignation de la barre
une fois par page, dans l'éditeur comme au PDF et au DXF ; un trait qui porte aussi un fil (l'arrivée sur le premier
disjoncteur) reste un fil. Les connexions portées prennent le genre `barre` (colonne **Type** du navigateur des
connexions ; colonne **Barre de phase** à afficher) et :

- ne sont plus **routées** (ni dans l'armoire, ni dans la topologie) et n'entrent plus dans les câbles automatiques ;
- ne sont plus **numérotées** ; elles n'ont plus d'étiquette de fil ;
- restent dans la liste des liaisons, avec leur genre (`type` : `barre`) et la désignation de leur barre.

L'arrivée sur le premier disjoncteur reste un fil. L'article de la barre est compté une fois dans la nomenclature
(quantité réglable), sous le repère `=A1+S01 BP1`. Un point de connexion ne tient qu'à une barre.

Clic droit sur une connexion de genre `barre` : **Barre de phase…** (désignation, article, quantité) et **Retirer la
barre de phase** : ses connexions redeviennent des fils. <kbd>Ctrl+Z</kbd> annule chacune de ces opérations.

Contrôles : `barre_phase.vide` (avertissement) : la barre ne porte plus aucune connexion (appareils supprimés, schéma
modifié) ; `barre_phase.article` (information) : barre sans article, rien n'est compté.

En ligne de commande : `tableau barre-phase creer demo P1 --article volta:PK-3P-12 -- -F1 -F2 -F3`,
`tableau barre-phase lister demo P1`, `tableau barre-phase modifier demo P1 BP1 --retirer=-F3`,
`tableau barre-phase supprimer demo P1 BP1`.

## Schéma unifilaire

Sur une page unifilaire, un symbole représente plusieurs conducteurs (un départ moteur triphasé dessiné en un trait).
Sélectionnez le symbole et tapez <kbd>D</kbd> (ou clic droit › « Nombre de conducteurs… ») pour dire combien.
