# Symboles et appareils

Comme dans EPLAN, on distingue l'**appareil** (le relais `-K1`, avec son article) et ses **fonctions** (la bobine, les
contacts). Chaque fonction se dessine par un **symbole** sur une page. Un appareil peut donc apparaître sur plusieurs
pages ; les renvois croisés relient ses symboles (voir [Renvois croisés](08-renvois-croises.md)).

## Créer un appareil

**Insertion › Nouvel appareil…** :

- **Article** : tapez une référence, une désignation ou un fabricant ; la liste propose les articles du catalogue.
  La référence seule (`MCB-C10-1P` pour `volta:MCB-C10-1P`) suffit si un seul fabricant la porte ; sinon,
  le message liste les codes possibles.
- **Structure** : par exemple `=A1+S01`.
- **Repère** : laissez vide, le suivant libre est proposé (`-K2`).
- **Libellé** : le texte de fonction (« Pompe 1 »).

L'appareil reçoit les fonctions de son article : un relais a une bobine et des contacts, un disjoncteur ses pôles, un
automate ses entrées et sorties.

## Poser un symbole

1. Ouvrez l'onglet **Navigateurs** du panneau gauche : chaque appareil y montre ses fonctions. Une fonction posée
   montre les pages où elle se trouve (`/2`, `/4`) : un clic y mène.
2. Cliquez une fonction non posée. S'il y a plusieurs symboles possibles (ou une macro de symbole), la fenêtre
   « Sélection de symboles » vous fait choisir.
3. Cliquez sur la page pour poser le symbole. Avant de cliquer : <kbd>Tab</kbd> change de variante (A à H),
   <kbd>R</kbd> pivote, <kbd>M</kbd> retourne en miroir, <kbd>Échap</kbd> annule.

Vous pouvez aussi **glisser** une fonction du navigateur sur la page. Une fonction sans symbole se pose en
**boîte noire**.

Les points de connexion qui se font face sur une même ligne se relient tout seuls (voir
[Liaisons](05-liaisons-et-potentiels.md)).

### Repères d'alignement

Pendant que le symbole suit le pointeur, chacun de ses points de connexion porte un petit rond, et une **ligne
pointillée** le relie au point de la page aligné avec lui (même ligne ou même colonne) dans la direction où part sa
liaison : port d'un autre symbole, angle ou T, interruption, borne, point de boîte noire, potentiel, bout de ligne de
liaison.

- **Vert** : les deux points se font face et rien ne les sépare, ils **se relieront** dès le clic.
- **Rose** : simple alignement (le point visé ne regarde pas vers le symbole, ou un autre point est entre les deux).
- Pas de ligne : le point n'est aligné sur rien. Un point décalé de 2,5 mm ne se relie pas.

Tout près d'un alignement (quelques pixels, moins d'une demi-maille), le symbole s'y **accroche** : utile avec une
grille de 5 ou 10 mm. Ailleurs il suit la grille. <kbd>Alt</kbd> maintenu : grille seule, sans repères ni aimant
(<kbd>Alt</kbd> + clic pose quand même). Les repères valent aussi pour une macro, un angle, un T, une double
dérivation et une interruption à poser.

![Navigateur d'appareils et page de schéma](images/schema.jpg)

## Poser un symbole d'abord

Comme dans EPLAN, on peut aussi partir du **symbole** : l'appareil et sa fonction naissent à la pose.

1. **Insertion › Symbole…** (ou **Insertion › Centre d'insertion…**) ouvre l'onglet **Insertion** du panneau gauche :
   le centre d'insertion liste les **symboles** de la bibliothèque du type de la page, les **articles** et les
   **macros**, avec une recherche, un filtre par catégorie (définition de fonction, catégorie d'article, type de
   macro) et vos **favoris** (l'étoile ☆ devant chaque ligne).
2. Cliquez un symbole, puis la page. Avant de cliquer : <kbd>Tab</kbd>, <kbd>R</kbd> et <kbd>M</kbd> changent la
   variante, comme pour une fonction.
3. La fenêtre **Propriétés** s'ouvre avec le **repère proposé** par la numérotation : la lettre de la définition du
   symbole (une bobine : `K`), puis le numéro suivant libre dans la structure de la page (`=A1+S01-K3`). Modifiez-le
   si besoin et saisissez le texte de fonction ; **OK** pose le symbole.
4. L'outil reste armé : **chaque clic pose le même symbole avec le repère suivant** (`-K4`, `-K5`…). <kbd>Échap</kbd>
   termine.

Un **repère qui existe déjà** ajoute le symbole à cet appareil : un contact posé avec `-K1` devient un contact de
`-K1` (la fonction encore libre de son article si elle existe, sinon une fonction auxiliaire). Un **article** choisi
dans le centre crée l'appareil avec cet article et pose sa fonction principale ; une **macro** s'insère comme depuis
l'onglet **Macros**.

L'appareil, sa fonction et le symbole sont une seule opération : **Édition › Annuler** les retire ensemble. Si le
profil ne sait pas quelle lettre donner à la définition, le repère est à saisir. En ligne de commande :
`tableau symbole placer demo P1 21 100 50 --symbole bobine --texte "Pompe 1"` (sans repère : proposé).

## Modifier un symbole posé

Cliquez le symbole avec l'outil de sélection (<kbd>S</kbd>) :

- glisser : le déplacer (accroché à la grille), avec les mêmes [repères d'alignement](#reperes-d-alignement) et le
  même aimant qu'à la pose (<kbd>Alt</kbd> pendant le glisser : grille seule) ; une sélection de plusieurs objets se
  glisse d'un bloc, repères de tous ses points compris ;
- <kbd>R</kbd> pivoter, <kbd>M</kbd> miroir, <kbd>Tab</kbd> variante suivante (<kbd>Maj+Tab</kbd> la précédente) ;
- <kbd>Suppr</kbd> le supprimer (la fonction reste dans l'appareil, non placée) ;
- <kbd>Maj</kbd> + clic ajoute ou retire un objet de la sélection ; un rectangle tiré dans le vide sélectionne
  plusieurs objets.

Le clic droit sur le symbole donne le reste :

- « Propriétés… » : le panneau Propriétés (repère, type, article, renvois) ;
- « Propriétés de l'appareil… » : libellé, structure, propriétés libres, article ;
- « Renommer le repère… » (<kbd>F2</kbd>) : refusé si le repère est déjà pris ;
- « Changer d'article… » ;
- « Remplacer le symbole… » : un autre symbole de la même fonction (« Symbol austauschen ») ;
- « Variante » : A à H, selon ce que le symbole admet ;
- « Aller à » : les autres symboles du même appareil, son implantation, le navigateur ;
- « Représentation externe » : la fonction sort de la liste de liaisons, des contrôles et de la nomenclature (un
  appareil dessiné pour information, comme dans EPLAN) ;
- « Disposition des textes… » : référence d'article écrite ou non, texte vertical (lu de bas en haut), chacun
  « comme le standard », oui ou non ; « Remettre les textes à leur place par défaut » annule un décalage ;
- « Décaler les textes » : voir ci-dessous.

## Propriétés écrites près du symbole

Comme l'onglet « Anzeige » d'EPLAN, « Disposition des textes… » (clic droit sur un symbole) choisit quelles
propriétés de la fonction s'écrivent près du symbole, et dans quel ordre :

- repère, adresse et mnémonique automate, référence d'article, renvois croisés (le réglage par défaut) ;
- texte de fonction (dans la langue du projet ; sans texte propre, la fonction principale prend celui de l'appareil) ;
- caractéristiques techniques (la propriété `technique` de la fonction, sinon de l'appareil) ;
- désignations des points de connexion (`A1 A2`) ;
- toute propriété libre de la fonction ou de l'appareil, avec sa valeur dans la liste.

Cochez les propriétés à écrire et rangez-les avec ↑ ↓ (ou <kbd>Alt</kbd> + flèche). « Propriétés du standard »
cochée et la liste inchangée : le symbole suit le standard, et suivra ses changements. Une propriété vide n'écrit
rien ; un texte sur plusieurs lignes (saut de ligne ou `¶`) en écrit plusieurs.

Les propriétés forment un bloc : « Place du bloc » le met à droite du symbole (défaut), à gauche, au-dessus ou
au-dessous ; « Alignement des lignes » aligne les lignes à gauche, au centre ou à droite. Le PDF et le DXF reprennent
le bloc tel qu'il est à l'écran. Le réglage par défaut est celui du standard (`affichage.proprietes`,
`affichage.position`, `affichage.alignement`) ; une boîte noire suit toujours le standard.

## Textes qui se chevauchent

Le repère, l'article et les renvois d'un symbole s'écrivent à sa droite. Quand les symboles sont serrés, ces textes
peuvent se chevaucher ou passer sur un trait (une liaison, le symbole voisin) : le contrôle
« textes qui se chevauchent » les signale (voir [Contrôles](11-controles.md)).

**Édition › Décaler les textes** les replace automatiquement, comme on déplace l'agencement des propriétés dans
EPLAN : pour chaque symbole en conflit, tableau essaie des places autour de lui (à droite en glissant vers le bas ou
le haut, à gauche, au-dessus, au-dessous ; écrit verticalement pour une borne) et garde la plus proche qui ne touche
plus rien. Sans sélection, toute la page est traitée ; avec une sélection, seulement les symboles choisis. On le
trouve aussi au clic droit sur un symbole, une sélection, la page vide ou une page de l'arborescence. C'est une seule
opération : <kbd>Ctrl+Z</kbd> remet tous les textes d'un coup. Un texte qu'aucune place ne libère reste où il est ;
le compte des conflits restants s'affiche dans la barre d'état.

## Numéroter les repères

**Projet › Numéroter les repères…** donne des repères aux appareils selon la règle du profil (par page, par structure
ou dans l'ordre de lecture). Choisissez les pages (vide : tout le projet) et le mode :

- « seulement les repères à attribuer, hors syntaxe ou en double » ;
- « tous les repères (sauf ceux posés à la main) ».

Un aperçu montre chaque changement (`-K? → -K3`) avant de l'appliquer. Depuis le navigateur, le clic droit sur
quelques appareils numérote seulement ceux-là.

## Modifier plusieurs appareils à la fois

Dans le navigateur d'appareils, vue **Liste** : choisissez des lignes (<kbd>Ctrl</kbd> + clic),
puis **Édition › Édition en masse…**. Chaque champ montre la valeur commune ou « Différentes valeurs » ; seuls les
champs cochés s'écrivent, sur toutes les lignes.

## Copier, coller, dupliquer

<kbd>Ctrl+C</kbd> puis <kbd>Ctrl+V</kbd> colle au pointeur, <kbd>Ctrl+D</kbd> duplique sur place, <kbd>Ctrl+X</kbd>
coupe. On copie entre pages et entre projets du même profil. Ce que deviennent les repères des appareils collés se
règle par **Édition › Mode d'insertion…** :

- « Ne pas modifier » : le repère reste ;
- « Numéroter » : le premier repère libre (`-F1` devient `-F23`) ;
- « Numéroter avec marque « ? » » : `-F1` devient `-?F23`, à reprendre ensuite.

## Boîte noire et reprise du repère

- **Insertion › Boîte noire** (<kbd>B</kbd>) : une boîte de taille libre pour un appareil sans symbole. Une fois
  posée : <kbd>D</kbd> sa taille, <kbd>N</kbd> un nouveau point de connexion, <kbd>S</kbd> un symbole dans la boîte.
- **Insertion › Reprise du repère** (<kbd>H</kbd>) : un symbole sans repère reprend celui du symbole à sa gauche, ou
  de la boîte noire qui l'entoure.

## Automates

Une carte d'automate est un appareil (`-A1`). Clic droit sur l'appareil dans le navigateur › « Ouvrir la carte » :
la liste de ses points avec adresse, mnémonique et texte de fonction. « Adresser » donne les adresses à la suite,
« Station » règle la CPU, le châssis et l'emplacement, « Vue d'ensemble… » pose la vue d'ensemble de la carte sur une
page. Les ports de bus se relient depuis le navigateur de bus.

**Navigateur automate** (Fenêtre › Navigateurs, ou Projet › Automates) : tous les points automate du projet, toutes
cartes et toutes CPU, avec station, CPU, châssis, emplacement, adresse, mnémonique, texte de fonction, voie et
raccordement. Trier par carte, adresse, voie ou châssis donne les vues du navigateur SPS d'EPLAN ; double-clic sur un
point pour saisir son adresse, son mnémonique, son texte ou sa voie. Sur la sélection :

- **Mnémoniques automatiques** : depuis chaque point, tableau suit les liaisons à travers bornes et fiches jusqu'au
  capteur ou à l'actionneur raccordé et en fait le mnémonique. Le format prend `{nom}` (`B1`, défaut),
  `{identifiant}` (`-B1`), `{repere}`, `{point}`, `{adresse}`, `{carte}` ; les caractères spéciaux deviennent `_`.
  Un mnémonique déjà saisi est gardé (sauf « Remplacer »), un doublon dans la station est signalé sans être écrit.
- **Déplacer les E/S** (« SPS-Ein-/Ausgänge verschieben » d'EPLAN) : le mnémonique, le texte de fonction et les
  représentations du schéma passent sur un autre point de même type de signal (deux points choisis s'échangent) ;
  l'adresse et la voie restent au point physique, la vue d'ensemble garde la carte. « Toute la voie » déplace tous
  les points d'une voie vers une autre voie de même composition. Un point dessiné dans la boîte d'automate ne change
  pas de carte (dessinez-le seul, par son symbole).

**Liste d'affectation** (Projet › Automates) : « Exporter la liste d'affectation » écrit la liste pour le logiciel
d'automate en SDF, SEQ ou ASC (STEP 7) ou en csv ; « Importer une liste d'affectation » relit ces formats et
rapproche chaque ligne d'un point par son adresse (rapport appliqué / ignoré / conflit avant d'écrire). Exporter,
compléter dans le logiciel d'automate puis réimporter synchronise les mnémoniques et les textes. Dans les
formulaires de rapport, la collection `appareils` donne pour chaque appareil le point automate raccordé
(`point_automate`, `adresse_automate`, `mnemonique_automate`, `texte_automate`).

## Supprimer un appareil

<kbd>Suppr</kbd> sur un symbole ne supprime que ce symbole. Pour supprimer l'appareil entier, avec tous ses symboles :
clic droit sur l'appareil dans le navigateur › « Supprimer… ».
