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

On peut aussi **glisser** une ligne du centre d'insertion sur la page : le symbole (ou l'article) se pose sous le
pointeur, la fenêtre Propriétés s'ouvre, puis l'outil reste armé comme après un clic. <kbd>Entrée</kbd> sur une ligne
vaut un clic. L'entrée **Tout** du choix « Afficher » cherche dans les symboles, les articles et les macros à la fois.

La recherche comprend les **opérateurs** du centre d'insertion d'EPLAN (casse et accents ignorés) :

- `relais 24` : les lignes qui contiennent « relais » **et** « 24 » ;
- `bobine | voyant` : « bobine » **ou** « voyant » ;
- `relais -48` : « relais » **sans** « 48 » ;
- `RL-*-1W`, `RL-2?-1W` : jokers, `*` une suite de caractères, `?` un seul caractère ;
- `"contact"` : le mot exact (« contact NO », pas « contacteur »).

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
- « Renommer le repère… » (<kbd>F2</kbd>) : refusé si le repère est déjà pris ; le bouton « Trouver un nouveau
  repère » du champ (Ctrl+N d'EPLAN, raccourci réservé par les navigateurs) y met le prochain numéro libre de sa
  lettre dans sa structure (`-K1` → `-K4` si `-K2` et `-K3` existent) ; en ligne de commande
  `tableau appareil nouveau-repere demo P1 -- -K1` (`--renommer` pour l'appliquer) ;
- « Changer d'article… » ;
- « Remplacer le symbole… » : un autre symbole de la même fonction (« Symbol austauschen ») ;
- « Variante » : A à H, selon ce que le symbole admet ;
- « Aller à » : les autres symboles du même appareil, son implantation, le navigateur ;
- « Représentation externe » : la fonction sort de la liste de liaisons, des contrôles et de la nomenclature (un
  appareil dessiné pour information, comme dans EPLAN) ;
- « Représentation graphique » : un simple dessin, évalué comme une représentation externe (hors liste de liaisons,
  contrôles et nomenclature) ; le navigateur la marque « graph. ». En ligne de commande :
  `tableau appareil representation demo P1 -- -K1 graphique` (ou `normale`, `externe`) ;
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
- toute propriété libre de la fonction ou de l'appareil, avec sa valeur dans la liste ;
- les **propriétés de bloc** du standard (« Bloc … » dans la liste), comme les « Blockeigenschaften » d'EPLAN :
  plusieurs propriétés mises en forme ensemble sur une ligne (par exemple « 24VDC / IP54 » : tension de commande et
  indice de protection). Elles se définissent dans le profil.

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

## Échanger les repères de deux appareils

Comme « BMK tauschen » d'EPLAN : choisissez **deux appareils** dans le navigateur (<kbd>Ctrl</kbd> + clic), ou deux
symboles de deux appareils sur la page (<kbd>Maj</kbd> + clic), puis clic droit › « Échanger les repères ». Chacun
prend le **repère complet** de l'autre (structure comprise) : pas besoin de passer par un repère provisoire. Les
repères subordonnés suivent leur appareil (`-K1-X1` devient `-K2-X1`) ; les deux repères deviennent « posés à la
main », la numérotation ne défait donc pas l'échange. Une seule opération : **Édition › Annuler** la défait. Un
appareil imbriqué dans une boîte noire (son repère suit celui de la boîte) ne s'échange pas. En ligne de commande :
`tableau appareil echanger demo P1 -- -K1 -K2`.

## Ajouter une fonction non placée

Clic droit sur un appareil du navigateur › « Nouvelle fonction… » (« Neu » du navigateur d'EPLAN) : choisissez la
**définition de fonction** (contact NO, voyant, pôle…), un nom et une désignation facultatifs. La fonction s'ajoute à
l'appareil **sans symbole** ; posez-la ensuite comme les autres (glisser, « Placer sur la page »). Elle est principale
si sa définition l'est et que l'appareil n'en a pas encore, sinon auxiliaire. Les bornes, conducteurs et broches ont
leur propre commande (« Ajouter des bornes… », éditeur de câble, de fiche). En ligne de commande :
`tableau appareil fonction demo P1 --designation 2 -- -K1 contact_no`.

## Sélection d'appareils

Clic droit sur un appareil (navigateur ou symbole) › « Sélection d'appareils… » (« Geräteauswahl » d'EPLAN) : la liste
des **articles qui conviennent aux fonctions déjà là**, les plus proches d'abord :

- « mêmes fonctions » : le modèle de fonctions de l'article a exactement ces définitions (une bobine et un inverseur) ;
- « +n fonction(s) libre(s) » : il les a toutes, et d'autres en plus, à poser plus tard ;
- « même groupe » : à défaut, mêmes types de fonction (un autre contact NO).

L'article choisi s'affecte comme par « Changer d'article… » : les fonctions de l'appareil reprennent celles du modèle.
Les articles masqués de l'atelier ne sont pas proposés. En ligne de commande : `tableau appareil selection demo P1 -- -K1`.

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

**Marqué pour suppression** (« Zum Löschen markiert » d'EPLAN) : l'import AutomationML ne supprime rien ; une carte ou
un point du projet absent du fichier est marqué. Le navigateur automate le barre (colonne « À supprimer »), la liste
d'affectation l'indique et le contrôle `automate.a_supprimer` le signale. Supprimez-le, ou clic droit › **Garder
(démarquer)** ; un import qui le contient de nouveau le démarque. En ligne de commande : `tableau automate point …
-A1:Q1 --a-supprimer non` (`automate regler … --a-supprimer` pour une carte).

**Liste d'affectation** (Projet › Automates) : « Exporter la liste d'affectation » écrit la liste pour le logiciel
d'automate en SDF, SEQ ou ASC (STEP 7) ou en csv ; « Importer une liste d'affectation » relit ces formats et
rapproche chaque ligne d'un point par son adresse (rapport appliqué / ignoré / conflit avant d'écrire). Exporter,
compléter dans le logiciel d'automate puis réimporter synchronise les mnémoniques et les textes. Dans les
formulaires de rapport, la collection `appareils` donne pour chaque appareil le point automate raccordé
(`point_automate`, `adresse_automate`, `mnemonique_automate`, `texte_automate`).

## Supprimer un appareil

<kbd>Suppr</kbd> sur un symbole ne supprime que ce symbole. Pour supprimer l'appareil entier, avec tous ses symboles :
clic droit sur l'appareil dans le navigateur › « Supprimer… ».

## Éditeur de symboles

Un symbole de la bibliothèque se dessine dans l'éditeur, sans écrire de SVG ni de YAML, comme dans l'éditeur de
symboles d'EPLAN. Il s'ouvre par **Outils › Éditeur de symboles…**, avec ou sans projet ouvert (sans projet : le
premier profil de la base). La fenêtre a trois colonnes :

- à gauche, la **bibliothèque de symboles** du profil (recherche par code ou par nom) : un clic ouvre le symbole, le
  clic droit propose de l'ouvrir, de le copier sous un nouveau code, de le supprimer ou de revenir à l'original ;
- au centre, le **dessin** sur la grille du symbole (2,5 mm par défaut) : la croix marque le point d'insertion
  (0 ; 0), le cadre en tirets est le cadre du symbole, les ports sont en vert avec leur direction ;
- à droite, les **propriétés** : celles de la sélection, la **variante** montrée, puis celles du symbole (code,
  définition de fonction, nom dans chaque langue du profil, référence IEC 60617, représentation, grille, variantes
  admises A à H, cadre) et la table des points de connexion.

**Dessiner.** Les outils sont dans la barre d'outils et le menu Insertion de la fenêtre, chacun avec sa touche :
ligne (G), rectangle (U), cercle (C), ellipse (E), arc de cercle (A), polyligne (Y), courbe libre (B), texte (T) et
point de connexion (P) ; S revient à la sélection. Une ligne, un rectangle, un cercle et une ellipse (son centre, puis
un coin du rectangle qui l'entoure) se tracent en deux clics ou en glissant ; un arc en trois clics (centre, début,
fin, dans le sens des aiguilles d'une montre) ; une polyligne sommet par sommet, terminée par un double-clic ou
Entrée, fermée par un clic sur le premier sommet. Une **courbe libre** se trace de même, point de passage par point
de passage : l'éditeur en fait une courbe de Bézier lisse, dont les poignées règlent ensuite la forme. Les points s'accrochent à une fraction de la
grille, choisie dans la barre d'état. La molette zoome ; le bouton du milieu, ou Alt en glissant, déplace la vue.

**Modifier.** Un clic sélectionne, Maj + clic ajoute, un glisser dans le vide encadre. La sélection se déplace à la
souris ou aux flèches, se copie, se duplique et se supprime (<kbd>Suppr</kbd>) ; les poignées d'une forme seule
changent ses points, et ses cotes se saisissent à droite (trait continu, tireté, pointillé ou mixte ; plein ou
vide). Une courbe libre montre deux sortes de poignées : rondes, ses points de passage (qui emmènent leurs points de
contrôle) ; carrées, ses points de contrôle, reliés par un tireté au point qu'ils orientent. <kbd>Ctrl+Z</kbd> annule
et <kbd>Ctrl+Y</kbd> rétablit chaque modification, propriétés comprises. La barre d'état dit « Modifié » tant que le
symbole diffère de ce qui est enregistré : annuler jusqu'à l'état enregistré la remet à « Enregistré ». Le clic droit
ouvre le menu de l'objet visé. Les ellipses et les tracés de Bézier d'un symbole existant (écrit à la main, importé)
s'ouvrent en formes modifiables. Un élément que l'éditeur ne sait pas redessiner (groupe, transformation, tracé en
plusieurs morceaux ou mêlant arcs et courbes) est gardé tel quel : il se déplace et se supprime.

**Variantes.** Un symbole se pose en huit variantes, comme dans EPLAN : A à D tournées de 0, 90, 180 et 270°, E à H
les mêmes en miroir ; les cases « Variantes admises » disent lesquelles. La liste « Variante montrée » du panneau de
droite (ou le menu **Variante**) choisit celle que l'on voit :

- **A** est le dessin de base, celui que l'on dessine ;
- une autre variante montre par défaut le **dessin de base tourné et retourné**, en lecture (grisé) : c'est ce que
  la page affichera. « Créer un dessin propre » en fait un dessin à part, que l'on retouche librement (un texte remis
  droit, un détail déplacé) ; « Retirer le dessin propre » revient au dessin de base transformé ;
- les points de connexion restent ceux de la variante A : sur une autre variante ils sont montrés à leur place
  orientée, et ne se posent ni ne se déplacent ;
- le **point de transformation** d'une variante (x ; y depuis le point d'insertion) est le point qui reste en place
  quand un symbole posé prend cette variante ; un losange le marque sur le dessin ;
- **Image des contacts** est le petit dessin du contact (cadre de 2,5 mm de haut) montré devant ses désignations dans
  l'image des contacts d'une bobine ; « Créer un dessin propre » en commence une.

Décocher une variante admise retire son dessin propre et son point de transformation (Ctrl+Z les rend).

**Points de connexion.** L'outil P pose un port sur la grille ; il prend le premier point logique encore libre de
la définition de fonction, et la direction du côté du dessin où il se trouve. Son nom, sa position, sa direction
(haut, bas, gauche, droite : le côté d'où arrive la liaison) et son point logique se changent à droite ou au clic
droit. C'est par ses ports que le symbole posé se relie aux autres.

**Enregistrer.** « Vérifier » contrôle le symbole comme au chargement de la bibliothèque et montre le YAML qui sera
écrit. « Enregistrer dans le profil » l'écrit dans `bibliotheque/symboles/editeur.yaml` du profil et recharge la
bibliothèque : le symbole se pose aussitôt, et les pages qui l'emploient suivent. Un symbole défini dans un autre
fichier du profil n'est jamais réécrit : après confirmation, la version de l'éditeur le **remplace** (badge
« remplacé » dans la liste), et « Revenir à l'original… » la retire. Supprimer un symbole posé dans des projets
demande une confirmation. Sans le droit d'écrire la bibliothèque, ou sur un profil en lecture seule, l'éditeur
s'ouvre en lecture.

La référence IEC 60617 n'est qu'un numéro : dessiner le symbole reste à votre charge, le dessin normatif n'est pas
fourni. Limite actuelle : dans le dessin propre d'une variante tournée, un texte garde son sens de lecture (sur la
page, sans dessin propre, il tourne avec le symbole).
