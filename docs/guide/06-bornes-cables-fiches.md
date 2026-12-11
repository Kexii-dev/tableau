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

### Rangée, catégories et numérotation

Comme l'éditeur de bornier d'EPLAN, la fenêtre du bornier gère aussi :

- **Accessoires alignables** (plaque d'extrémité, butée, cloison) : « Accessoire… » en haut, ou clic droit sur une
  borne › « Ajouter un accessoire… », pose l'accessoire avant ou après chaque borne cochée. Il apparaît en ligne
  grisée dans la rangée, suit sa borne quand elle se déplace, compte dans la nomenclature et le plan de bornes. Clic
  droit sur la ligne › « Attacher à une autre borne… » ou « Retirer l'accessoire ». L'article doit être un accessoire
  (catégorie `accessoire/…`). Un pont enfichable ou à vis ne passe pas par-dessus un accessoire, ni sur une borne de
  terre : posez un pont câblé.
- **Permuter intérieur / extérieur** : « Permuter int./ext. » (ou clic droit) échange les deux côtés des bornes
  cochées (⇄ dans la colonne « Catégorie »).
- **Catégorie de borne** (passage, sectionnable, commutation, diode, fusible, terre, neutre…) : « Propriétés des
  bornes cochées ». Sans choix, elle vient de l'article. Une borne **sectionnable** peut être **ouverte** (clic droit
  › « Borne ouverte ») : le potentiel ne passe plus d'un côté à l'autre. Le **verrou de commutation** empêche de
  l'ouvrir ou de la fermer.
- **Ponts** : enfichable, à vis (à étrier), câblé, général ou **commutable** ; un pont commutable s'ouvre et se ferme
  par son bouton ⇌ / ⊘.
- **Pont créé d'office**, comme dans EPLAN : une liaison dessinée (ou autoconnectée) sur le schéma entre deux bornes
  du même bornier, au même niveau, n'est pas un fil à câbler. Bornes **voisines** dans la rangée (sans accessoire
  entre elles) et toutes deux aptes au pont à étrier → **pont à étrier** ; sinon → **pont câblé** ; deux bornes **PE
  ou PEN** (type de potentiel) → **liaison directe**, sans fil ni pont. Ces ponts apparaissent dans la colonne
  « Ponts » (mention « d'office », sans bouton de suppression : supprimez la liaison du schéma) et dans le plan de
  bornes ; ils ne sont ni dans la liste de fils routés ni étiquetés (sauf le pont câblé, qui est un fil), et la
  numérotation des liaisons les saute tant que le standard exclut les ponts (`exclure_types`). Une borne est apte au
  pont à étrier sauf une borne de terre ; pour dire le contraire, donnez-lui la propriété `pont_etrier` = `non`
  (« Propriétés des bornes cochées » › propriétés libres) ou l'attribut `pont_etrier` à son article. La règle est
  rejouée à chaque calcul : les projets existants sont convertis sans migration. Une liaison qu'un conducteur de
  câble ou une barre de phase porte reste ce qu'elle est.
- **Garder un fil** : pour câbler malgré tout une telle connexion (fil dans la liste de liaisons, numéroté, comme
  avant), cochez **Garder un fil (pas de pont)** dans le menu contextuel du fil, de la ligne de liaison ou du point de
  définition de liaison, ou d'une connexion du navigateur des connexions (entrée présente seulement pour une connexion
  entre deux bornes d'un même bornier ; Ctrl+Z annule). Le choix est gardé sur un point de définition de liaison posé
  sur un tronçon propre à la connexion, créé au besoin, et marqué **≠** à l'écran (infobulle « Garder un fil (pas de
  pont) » ; rien à l'impression ni dans le DXF) ; décocher le retire s'il ne porte plus rien. Refusé quand tout le
  tracé de la connexion est partagé avec d'autres connexions d'une dérivation (aucun tronçon propre). Ligne de
  commande : `tableau liaisons garder-fil PROFIL PROJET [--retirer] -- DE VERS`.
- **Adresse automate** : la colonne « Adresse API » montre l'adresse du point d'automate raccordé derrière la borne
  (côté intérieur d'abord). Une adresse saisie dans « Propriétés des bornes cochées » l'emporte (`-` : la recherche
  revient).
- **Type de potentiel** (L, N, PE, PEN, M, +, −, SH), un par étage comme dans EPLAN : colonne « Type de potentiel »
  (en italique quand il vient de la catégorie : une borne de terre est PE, une borne de neutre N). Clic droit sur la
  ligne d'un étage › « Type de potentiel de l'étage… » ne change que cet étage ; « Propriétés des bornes cochées »
  l'écrit sur tous les étages. Un type saisi N, PE, PEN, + ou − donne son rôle au potentiel qui n'en a pas (sa couleur
  suit) ; le contrôle `borne.type_potentiel` signale un étage dont le type ne convient pas au potentiel (étage PE sur
  L1) ou deux types incompatibles sur un même potentiel.
- **Schémas de numérotation** : « Renuméroter » accepte un préfixe et un pas (`X10`, `X20`…), garde les bornes de
  réserve ou de terre, ou suit un schéma : une table de désignations remises dans l'ordre (`L1;L2;L3;N;PE`, plages
  `1-12`, `A1-A8`). Avec des bornes cochées, seules elles sont renumérotées. « + bornes » accepte le même motif pour
  créer une borne par désignation.

- **Trier** (« Sortieren » d'EPLAN) : « Trier… » remet les bornes dans l'ordre d'un critère, sans changer leurs
  désignations. *Numérique* : seules les bornes dont la désignation commence par un chiffre changent de place
  (`4, 12, A2, PE, 1` → `1, 4, A2, PE, 12`) ; *alphanumérique* : les nombres d'abord, puis les textes
  (`1, 4, 12, A2, PE`) ; *selon la page* : l'ordre du schéma (page, puis de haut en bas et de gauche à droite), les
  bornes non placées d'abord. Avec des bornes cochées, seules elles sont triées, entre les places qu'elles occupent.
  Une borne à étages reste d'un bloc, ses accessoires la suivent.
- **Décaler** (« Verschieben » d'EPLAN) : « Décaler… » ajoute un écart (négatif : retire) au numéro de la première
  borne cochée (ou de celle du clic droit) et de toutes les suivantes jusqu'au bout du bornier, dans l'ordre affiché :
  un trou s'ouvre ou se referme dans la numérotation (`X07` → `X09` ; `PE` ne change pas). Après un tri, une borne
  placée plus haut dont le numéro est atteint (18 en tête, quand 17 devient 18) est poussée elle aussi. Refusé si un
  numéro devient négatif ou, en reculant, rejoint celui d'une autre borne. L'ordre des bornes ne change pas.
- **Contrôler le bornier** (« Klemmleiste prüfen » d'EPLAN) : le bouton de la fenêtre du bornier, ou le clic droit sur
  le bornier dans le navigateur d'appareils, ouvre les contrôles limités aux messages du bornier et de ses bornes
  (« Portée : -X1 » ; « Tout le projet » rend la liste entière). En ligne de commande :
  `tableau bornier controler demo P1 -- =A1+S01-X1`, ou `tableau projet controler --appareil` (répétable).

En ligne de commande : `tableau bornier accessoire`, `retirer-accessoire`, `permuter`, `commuter`, `type-potentiel`
(un étage avec `--niveau`), `tableau bornier modifier --type-potentiel`, et les options
`--schema`, `--prefixe`, `--pas`, `--garder-terre` de `tableau bornier numeroter`, `tableau bornier trier` et `tableau bornier decaler` (voir
[Ligne de commande](17-ligne-de-commande.md)).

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
- « Réglages… » : PE multiples, entrée dans l'armoire, longueur hors de l'armoire, **section alternative** (`14 AWG`,
  `250 kcmil`, à côté des mm² ; aussi pour chaque conducteur), case « Généré automatiquement » ;
- « Créer l'article… » : un article de câble confectionné, écrit dans le profil.

**Fenêtre › Navigateurs › Navigateur de câbles** liste les câbles du projet, avec leurs conducteurs et les pages
où ils passent.

### Câbles automatiques

**Projet › Générer les câbles…** (« Kabel automatisch erzeugen » d'EPLAN) câble en une fois les connexions qui
**changent de lieu de montage** (d'une armoire `+S01` vers le terrain `+FELD`), sur les pages données ou dans tout le
projet :

- les connexions entre les deux mêmes appareils vont dans **un seul câble** ; un câble existant entre eux qui a assez de
  conducteurs libres est complété (case « Seulement compléter les câbles existants » : rien n'est créé) ;
- l'**article** est celui donné, sinon le plus petit câble du profil qui a assez de conducteurs (vert-jaune pour le PE,
  section suffisante ; un câble sans PE quand aucune connexion n'est PE) ;
- le câble prend le prochain repère libre (`-W3`) dans la structure de la page, un **trait** oblique est tracé en
  travers de ses connexions et les conducteurs sont affectés ;
- une connexion qu'aucun trait ne peut couper seule (segment partagé avec d'autres connexions, trop court) est laissée :
  le message la nomme, posez ce câble à la main.

Les câbles générés sont marqués **automatiques**. **Projet › Supprimer les câbles automatiques…** les retire (traits et
conducteurs compris) pour relancer la génération autrement ; un câble dont on décoche « Généré automatiquement » dans
ses réglages devient manuel et reste. Tout s'annule d'un coup (<kbd>Ctrl+Z</kbd>). En ligne de commande :
`tableau cable generer` et `tableau cable supprimer-automatiques`.

## Topologie entre armoires

Comme le module Topologie d'EPLAN, une **page de topologie** (type « topologie (plan de situation) », à l'échelle :
1:100 à défaut) porte le **réseau** par où passent les câbles et les fils entre les armoires et le terrain. La longueur
des câbles en sort toute seule.

1. Créez la page (**+ Page**, type topologie). Un plan de fond s'importe en DXF (**Fichier › Importer › DXF dans la page…**).
2. **Insertion › Topologie** (ou la barre d'outils de la page) :
   - **Point de routage de structure** : cliquez l'endroit d'une armoire ou d'un lieu, puis choisissez la structure
     (`+S01`). Il vaut pour tous les appareils de cette structure (le plus précis l'emporte : `+S01.R1` avant `+S01`) ;
   - **Cible (appareil de terrain)** : cliquez l'endroit, puis donnez l'appareil ; ou glissez l'appareil depuis le
     navigateur. La cible passe avant le point de structure de son lieu ;
   - **Point de routage** : un nœud du réseau (croisement, coude) ; posé sur un chemin, il le coupe en deux ;
   - **Chemin de routage de topologie** : cliquez ses sommets ; un clic sur un point ou une cible, un double-clic ou
     <kbd>Entrée</kbd> le termine. Un bout laissé dans le vide reçoit un point de routage.
3. Double-clic sur un objet (ou clic droit › **Propriétés de l'objet de topologie…**) : désignation (`PR1`, `CR1`…),
   **longueur de routage** saisie en mètres (vide : longueur dessinée × échelle), **type de chemin** (tube, goulotte,
   chemin de câbles…) et **section utile** du chemin (mm², pour le taux de remplissage).
4. **Projet › Router la topologie** : chaque connexion du schéma dont les deux bouts tombent à deux endroits du réseau
   prend le **plus court trajet**. Une cible reliée à aucun chemin reçoit un chemin généré (en tirets) vers le point de
   routage le plus proche.

**Longueurs.** La longueur d'une connexion est celle des chemins et des points traversés, plus la longueur
supplémentaire du standard (`routage.longueur_supplementaire`) pour un fil hors câble. Un **câble** suit le trajet
commun de ses conducteurs ; sa longueur proposée est : partie routée dans l'armoire de départ + réseau + partie routée
dans l'armoire d'arrivée, arrondie au décimètre supérieur. Elle est écrite dans la longueur du câble, sauf si vous en
avez saisi une à la main. La **longueur hors de l'armoire** saisie dans les réglages du câble reste possible : elle
remplace alors celle du réseau.

**Fenêtre › Navigateurs › Navigateur de topologie** montre l'état du routage (à jour, périmé : relancer Router), le
réseau (bouts, longueur et remplissage de chaque chemin) et les câbles et connexions routés (chemins parcourus,
longueur ; « sans bout dans le réseau » : il manque une cible ou un point de structure ; « aucun chemin entre les
bouts »). Un clic va à l'objet sur la page. Les contrôles signalent un chemin dont un bout n'est relié à rien
(`topologie.chemin`) et un routage périmé (`topologie.routage_perime`). Le taux de remplissage est affiché, pas
contrôlé.

Rapports : collections `chemins_topologie` et `routes_topologie`. Le réseau suit l'export et l'import XML, les macros,
la copie de page et l'annulation ; le routage, lui, se recalcule (Router). Deux pages de topologie ne sont pas reliées
entre elles. Ligne de commande : `tableau topologie point`, `cible`, `chemin`, `modifier`, `supprimer`, `router`
(`--etat` : voir sans écrire).

## Fiches (connecteurs)

Une fiche est un appareil (`-X3`) dont les fonctions sont des **broches** : mâle, femelle, ou paire mâle-femelle
traversante (le potentiel passe, comme une borne). Les broches viennent de l'article, ou s'ajoutent par « + broches ».

Clic droit › « Ouvrir la fiche » : la liste des broches avec le côté extérieur, le côté intérieur, le conducteur du
câble et le potentiel. « Apparier… » associe une fiche mâle à une fiche femelle d'un autre repère ;
« Enficher… » enfiche la fiche d'un câble confectionné dans une embase. « Trier… » remet les broches dans l'ordre
numérique, alphanumérique ou selon la page, comme pour les bornes. En ligne de commande :
`tableau fiche trier` et `tableau fiche deplacer` (une broche à un rang donné).

**Fenêtre › Navigateurs › Navigateur de fiches** les liste toutes.

## Rapports

Le plan de bornes, le plan de câbles, la liste de câbles et le plan de fiches sont des rapports : voir
[Rapports et nomenclatures](09-rapports-et-nomenclatures.md).
