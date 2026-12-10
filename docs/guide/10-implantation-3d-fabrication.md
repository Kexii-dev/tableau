# Implantation, 3D et fabrication

L'implantation est le montage de l'armoire à l'échelle, comme l'implantation 2D d'EPLAN et Pro Panel : armoire,
plaque de montage, rails, goulottes, appareils à leurs vraies dimensions. Elle donne la liste d'implantation, la
longueur des fils, le modèle 3D et les plans de perçage.

![Une page d'implantation](images/implantation.jpg)

## Créer la page

**Fichier › Nouvelle page…**, type **implantation** : choisissez la structure de l'armoire (`=A1+S01`), l'échelle
(1:5) et la vue (face, porte, côté gauche, côté droit). La porte et les côtés sont d'autres pages de la même armoire.
La vue « Implantation de l'armoire » du panneau Projet y mène.

## Poser l'armoire, la plaque, les rails

Les outils sont dans **Insertion › Implantation** et dans la barre d'outils quand une page d'implantation est ouverte :

| Outil | Ce qu'on clique |
|---|---|
| Armoire | le coin haut gauche, puis l'article (ou la taille) |
| Plaque | **dans l'armoire** : la plaque s'y centre d'office ; hors d'une armoire, son coin haut gauche ; puis l'article (ou la taille) |
| Porte | le coin haut gauche ; elle prend les dimensions de l'armoire du lieu, ou de son article |
| Rail, Goulotte, Chemin de routage | le début, puis la longueur proposée et l'article ; <kbd>R</kbd> passe d'horizontal à vertical avant le clic |
| Découpe, Zone interdite, Passage de câblage, Plage de routage | le coin haut gauche, puis la taille (une découpe peut être ronde ou en contour libre) |
| Entrée de câble | le centre du presse-étoupe |

**Aimant et repères** (comme l'accrochage d'EPLAN Pro Panel). Pendant la pose, l'aperçu de l'objet suit le pointeur et
s'accroche aux bords et aux milieux des objets voisins (armoire, plaque, rails, goulottes, appareils) dès qu'il en
passe près : une **ligne pointillée** montre l'alignement trouvé, une **cote** l'écart au voisin le plus proche ou au
bord de la plaque. Le glisser d'un objet posé (ou d'une sélection) s'accroche de même. Maintenir <kbd>Alt</kbd> pose
ou déplace sans aimant (seule la grille de la barre d'état reste) ; hors d'une pose, <kbd>Alt</kbd> + glisser déplace
la vue, comme le bouton du milieu.

**Rails, goulottes, chemins.** Le début s'accroche au bord de la plaque, au bout ou au bord d'un profilé existant :
trois rails ne commencent plus à 549,5, 552,5 et 555,5 mm. L'aperçu propose la longueur jusqu'au bord opposé de la
plaque, ou jusqu'au premier rail ou goulotte rencontré (« 438,5 mm → P1 ») : une goulotte verticale posée sous une
goulotte horizontale va toucher la suivante. Le clic ouvre la fenêtre avec cette longueur, et l'**écart au profilé
précédent** (celui du dessus, ou de gauche pour un vertical) : on corrige l'un ou l'autre au clavier, <kbd>Entrée</kbd>
valide. Sans plaque ni profilé devant, la longueur proposée est la dernière saisie.

**Centrer, aligner, répartir.** Clic droit sur une plaque › **Centrer dans l'armoire** recentre une plaque posée à
l'œil (ce qui est dessus suit). Plusieurs objets sélectionnés (<kbd>Maj</kbd> + clic, ou un rectangle) : clic droit ›
**Aligner et répartir**, ou **Édition › Aligner et répartir** : aligner à gauche, à droite, en haut, en bas, centrer
horizontalement ou verticalement (sur le rectangle qui englobe la sélection), répartir horizontalement ou
verticalement (les deux extrêmes restent, les écarts deviennent égaux ; trois objets au moins). Un rail emmène ses
appareils. Chaque commande est une seule opération : <kbd>Ctrl+Z</kbd> l'annule d'un coup.

Posé, l'objet reste sélectionné et l'outil se referme, comme un symbole posé dans le schéma. Un objet sélectionné :
glisser le déplace, <kbd>D</kbd> règle sa longueur ou sa taille, <kbd>N</kbd> pose un accessoire sur un rail (butée,
plaque d'extrémité), <kbd>Suppr</kbd> le supprime. <kbd>R</kbd> ou <kbd>Tab</kbd> fait passer un rail, une goulotte
ou un chemin d'horizontal à vertical autour de son début ; un rail emmène ses appareils et ses accessoires, qui
tournent avec lui. Une armoire, une plaque, une découpe ne se tournent pas, et rien ne se retourne en miroir
(<kbd>M</kbd>). « Accessoires proposés… » (clic droit) pose ceux que l'article prévoit.

L'article se change après la pose, comme dans les propriétés de l'objet d'EPLAN Pro Panel : le panneau
**Propriétés** d'un objet sélectionné montre son type, sa taille et son article, et le bouton **Changer l'article…**
(aussi au clic droit) ouvre le même choix d'articles qu'à la pose ; un champ vide retire l'article. Les dimensions
suivent l'article comme à la pose : un rail ou une goulotte prend la largeur de profil de l'article (sa longueur et
son axe restent, ses appareils aussi) ; une armoire, une plaque, une porte prennent sa taille, coin haut gauche
gardé. Retirer l'article garde la taille. <kbd>Ctrl+Z</kbd> annule le changement. Un rail posé sans article
ne perce rien : lui donner son article (`TS35-7.5`, par exemple) fait paraître ses taraudages dans les usinages, sans
le reposer. Un chemin, une plage de routage, une zone interdite n'ont pas d'article.

### Jeux de barres

Un **jeu de barres** (« Sammelschienensystem » d'EPLAN Pro Panel) se pose comme un rail : **Insertion › Implantation ›
Jeu de barres**, un clic pour son début, puis sa longueur, son nombre de pôles (1 à 5, 3 par défaut) et l'article de
la barre. <kbd>R</kbd> le met vertical. Il se pose sur une vue de face seulement. Il est dessiné pôle par pôle (`L1`,
`L2`, `L3`, `N`, `PE`) sur ses supports, et porte la désignation `JB1`, `JB2`…

<kbd>D</kbd> sur le jeu de barres sélectionné (ou le bouton **Dimensions…** du panneau Propriétés) ouvre ses réglages :

| Réglage | Sens | Défaut |
|---|---|---|
| Longueur | longueur des barres (mm), variable comme celle d'un rail | celle de la pose |
| Pôles | nombre de barres, 1 à 5 | 3 |
| Entraxe | distance entre les axes de deux barres (mm) | 60 |
| Supports | nombre de supports | automatique : un tous les 500 mm, deux au moins |
| Article des supports | article compté une fois par support | aucun |
| Courant d'emploi | courant (A) qui sert au calcul des pertes | vide : pertes non comptées |

L'**article** du jeu de barres est celui de la barre (**Changer l'article…**) : ses dimensions `hauteur` et
`profondeur` donnent la hauteur et l'épaisseur d'une barre ; sans article, 30 × 10 mm. La largeur du jeu de barres sur
la page suit le nombre de pôles et l'entraxe ; son axe ne bouge pas.

**Poser un appareil sur les barres.** Un appareil se pose sur un jeu de barres comme sur un rail : cliquez l'appareil
du navigateur d'implantation, puis les barres. Il glisse le long des barres et les suit quand elles se déplacent ;
**Aligner sans écart vers le début / la fin du rail** vaut aussi. Clic droit sur l'appareil › **Adaptateur et pôles de
jeu de barres…** lui donne l'article de son adaptateur et les **pôles qu'il prend**. En 3D, l'appareil est devant les
barres, rehaussé de la profondeur de l'adaptateur.

**Pôles pris.** Comme l'adaptateur de Pro Panel, posé sur les barres qu'il raccorde, un appareil prend des pôles
du jeu : un disjoncteur 1P sur `L1`, un 2P sur `L2-L3`, un 3P sur `L1-L3`. Les pôles ne sont pas forcément consécutifs :
un disjoncteur phase + neutre prend `L1+N` sur un jeu L1-L2-L3-N, un autre `L1+L3+N`. Une plage consécutive s'écrit
avec un tiret (`L2-L3`), des pôles non consécutifs avec `+` (`L1+N`) ; les deux se combinent à la saisie (`L1-L2+N`,
réécrit `L1+L2+N`). Un pôle répété (`L1+L1`) ou au-delà du jeu est refusé. L'appareil se centre en travers sur
ses pôles s'ils se suivent (`L2-L3` : entre L2 et L3) ; s'ils ne se suivent pas, il s'aligne sur le **premier**
(`L1+N` : sur L1, comme l'adaptateur réel), dans la page, en 3D, au PDF et au DXF. Dans le dialogue, le champ des pôles est libre et propose sous lui les
plages puis les ensembles non consécutifs du jeu ; vide : par défaut. Par défaut (« Par défaut » dans le dialogue), il prend son nombre de pôles
(attribut `nb_poles` de son article, sinon de son adaptateur) à partir de `L1` ; s'il n'est pas connu, ou s'il égale
celui du jeu, l'appareil est centré sur tout le jeu. Les pôles se nomment `L1`, `L2`, `L3`, `N`, `PE`, de haut en bas
d'un jeu horizontal, de gauche à droite d'un jeu vertical. Les pôles choisis restent quand l'appareil glisse, quand le
jeu bouge, tourne ou change de nombre de pôles.

**Nomenclature.** La barre est comptée en mètres : pôles × longueur (un jeu tripolaire de 600 mm : 1,8 m). Les supports
sont comptés à la pièce, et chaque adaptateur avec son appareil, tant que l'appareil est sur les barres.

**Pertes.** Avec un courant d'emploi, les pertes des barres entrent dans la conception thermique de l'armoire (ligne
« jeu de barres » de la dissipation). Par mètre de barre : l'attribut `P_dissipee_m` de l'article (W/m à
`I_admissible`), ramené au carré du courant ; sinon `resistance_lineique` (mΩ/m) × I² ; sinon la résistivité du cuivre
à 65 °C sur la section de la barre. Trois pôles au plus sont chargés (le neutre et le PE ne comptent pas).

**Contrôles.** `implantation.jeu_barres` (avertissement) : un appareil dépasse du bout des barres ;
`implantation.jeu_barres_poles` (avertissement) : un appareil prend des pôles que le jeu n'a pas (le jeu a perdu des
pôles), ou moins de pôles qu'il n'en a lui-même ; `implantation.adaptateur` (information) : un appareil est posé sur
les barres sans adaptateur.

En ligne de commande : `tableau implantation objet demo P1 31 jeu_barres 50 100 --longueur 600 --article acme:CU-30x10`,
`tableau implantation jeu-barres demo P1 31 JB1 --poles 4 --entraxe 40 --courant 400`,
`tableau implantation placer demo P1 31 --rail JB1 --adaptateur acme:SV-AD-63 --poles L2 -- -F1`,
`tableau implantation adaptateur demo P1 31 -- -F1 acme:SV-AD-63`, `tableau implantation poles demo P1 31 -- -F1 L3`
(sans pôles : retour au défaut).

Une barre cuivre cintrée (forme libre, cintrage) n'existe pas : le jeu de barres est droit.

## Placer les appareils

**Fenêtre › Navigateurs › Navigateur d'implantation** liste les appareils de l'armoire, placés ou non. Cliquez un
appareil non placé, puis la page : sur un rail, il s'y accroche ; l'aimant l'aligne aussi sur les bords et les milieux
des appareils voisins (<kbd>Alt</kbd> : sans aimant). Un bornier se place borne par borne, à la suite.
Depuis le navigateur d'appareils, clic droit › « Placer sur l'implantation » fait de même.

Un appareil placé : glisser le long du rail, <kbd>R</kbd> ou <kbd>Tab</kbd> le tourne d'un quart de tour
(<kbd>Maj+Tab</kbd> dans l'autre sens). Clic droit › « Voir dans le schéma » mène à son
symbole ; depuis le schéma, « Aller à » mène à son implantation.

**Aligner sans écart.** Clic droit sur un rail (ou sur un appareil posé dessus) › **Aligner sans écart vers le début du
rail** ou **vers la fin du rail** (aussi dans **Édition › Aligner et répartir**) : ses appareils et ses accessoires se
serrent contre le bout choisi, dans leur ordre, sans trou. Les dégagements de montage restent (entre deux voisins, le
plus grand des deux) ; une butée suit sa place dans la rangée. En ligne de commande :
`tableau implantation serrer PROFIL PROJET R1` (`--vers fin` : vers la fin).

**Mettre à jour les dimensions.** Quand l'article d'un appareil change de cotes (bibliothèque mise à jour, article
échangé), le contrôle « dimensions reprises par défaut » le signale. **Édition › Mettre à jour les dimensions** remet
aux cotes actuelles de leur article les appareils sélectionnés, sinon tous ceux de la page (clic droit sur un appareil :
lui seul). Sur un rail, l'appareil garde sa place le long du rail ; libre, il garde son centre. Un appareil posé aux
dimensions saisies (article sans dimensions) ne change pas. En ligne de commande :
`tableau implantation dimensions PROFIL PROJET 31` (suivi de `-- -K1` pour un seul appareil).

Le navigateur d'implantation règle aussi l'**échelle**, les **cotes** et la **vue** de la page.

Avec les **cotes**, comme la cotation automatique d'EPLAN : chaque rail reçoit une cote chaînée de ses appareils
(reprise après chaque vide), et les appareils posés **hors rail** (sur la plaque, la porte) des **cotes ordonnées**
depuis le coin bas gauche de leur surface de montage, l'origine du plan de perçage : bords gauche et droit le long du
bas de la plaque, bords bas et haut le long de sa droite.

**Article sans dimensions.** Comme le dialogue des dimensions d'EPLAN : cliquez l'appareil « article sans dimensions »
du navigateur (ou clic droit › **Saisir les dimensions et placer…**), saisissez largeur × hauteur (avant rotation), puis
cliquez la page. Le placement garde ces dimensions ; l'article, lui, n'en reçoit pas (complétez-le dans l'atelier des
articles pour les autres projets). En ligne de commande : `tableau implantation placer … --largeur 20 --hauteur 30 -- -X2`.

### Zones verrouillées

Une **zone interdite** (Insertion › Implantation › Zone interdite) a une portée : **le perçage** (aucun usinage n'y
tombe, le défaut), **le placement d'appareils** (la zone verrouillée d'EPLAN : pour un climatiseur de toit, un
appareil monté de l'autre côté, une réserve) ou **les deux**. La portée se choisit à la pose et se change avec
<kbd>D</kbd> sur la zone sélectionnée. Une zone de placement est barrée d'une croix ; poser, glisser ou tourner un
appareil qui l'entamerait est refusé avec un message. Ce qui y entre autrement (rail ou plaque déplacés, zone posée
après) est signalé par le contrôle « appareil dans une zone verrouillée » (`implantation.zone_verrouillee`). En ligne
de commande : `tableau implantation zone PROFIL PROJET PAGE Z1 --portee placement`.

### Légende d'armoire

À l'échelle d'un A3, le repère complet d'un petit appareil devient illisible. Comme la légende d'armoire d'EPLAN, clic
droit sur une plaque (ou une porte) › **Légende d'armoire…** :

- **légende de fenêtre** : chaque appareil de la plaque porte un **numéro de position** (1, 2… de haut en bas, puis de
  gauche à droite) à la place de son repère, et un tableau position, repère, article, désignation est dessiné sur la
  page, à droite de la plaque (ou à la position X, Y saisie, en mm réels). Il est imprimé avec la page, dans la langue
  du projet ;
- **légende de page** : les numéros seulement ; la légende sort en rapport (**Projet › Rapports**, formulaire
  « Légende d'armoire » du profil de démonstration : une page par plaque, collection `legende`) ;
- **aucune** : les repères sont écrits, comme avant.

Les numéros suivent l'implantation : déplacer un appareil peut les changer (EPLAN les fige jusqu'à une
renumérotation). En ligne de commande : `tableau implantation legende PROFIL PROJET PAGE P1 --mode fenetre` (sans
option : la liste des positions).

### Dégagements de montage

Un article peut demander de l'espace libre autour de lui (haut, bas, gauche, droite, en mm), pour la chaleur ou
l'accès : ce sont ses **dégagements de montage** (les « Einbauabstände » d'EPLAN), repris des données du fabricant
(EDZ) ou saisis dans l'atelier des articles. En implantation :

- **Affichage › Dégagements de montage** montre ou cache la bande hachurée en bleu autour des appareils qui en ont
  (affichage de l'éditeur, pas imprimé). Pendant la pose, le tireté de l'appareil à poser montre les siens.
- **À la pose** sur un rail, un appareil se met après le dernier à l'écart du plus grand des deux dégagements en
  regard ; l'aimant accroche aussi un appareil au bord du dégagement de son voisin. Si un voisin ou une goulotte entre
  dans un dégagement, les deux sont cerclés en rouge et la barre d'état le dit.
- **Le contrôle** « appareil dans un dégagement de montage » (`implantation.degagement`, réglable dans **Outils ›
  Contrôles et schéma de vérification…**) signale un appareil, un accessoire de rail ou une goulotte dans le dégagement d'un appareil. Deux
  dégagements peuvent se recouvrir : l'espace libre se partage.
- Clic droit sur un appareil placé › **Dégagements de montage…** : des dégagements propres à ce placement, vus de face
  avant rotation (ils tournent avec l'appareil), ou ceux de l'article (case cochée). <kbd>Ctrl+Z</kbd> annule.
- **Vue 3D** : le bouton **Dégagements** les montre en volumes bleus transparents.

En ligne de commande : `tableau implantation degagements PROFIL PROJET PAGE --haut 20 --gauche 10 -- -K1`.

### Importer des appareils d'un tableur

Une liste d'appareils venue d'un client, d'un bureau d'études ou d'un autre logiciel s'importe comme avec « Gerätedaten
importieren » d'EPLAN : **Fichier › Importer › Appareils d'un tableur…**, puis le fichier (CSV ou TXT, séparateur `;`,
`,` ou tabulation reconnu ; classeur XLSX ou XLSM, première feuille). Le dialogue montre chaque **champ** du fichier
(chaque colonne, nommée par la première ligne) et la **propriété** qu'il reçoit : c'est le **schéma d'affectation des
champs**. Il est proposé d'après les noms (« Repère », « BMK », « Device tag », « Article », « Artikelnummer », « Texte »,
« Borne »…) ; changez ce qui ne convient pas, ou laissez « (ignoré) ».

- **repère** (obligatoire) : le repère complet, `=A1+S01-K5` ;
- **article** : `fabricant:référence`, ou la référence seule si un seul article la porte ; l'article donne les fonctions
  de l'appareil, comme quand on le crée à la main ;
- **définition de fonction** : pour un appareil sans article ;
- **désignation de borne** : plusieurs lignes au même repère avec un article de borne donnent un bornier et ses bornes ;
- **texte de l'appareil** ; et en ligne de commande, `propriete:NOM` pour une propriété libre.

Un appareil déjà présent est **repris** (case « reprendre leur texte » pour mettre son texte à jour) ; son article
n'est jamais changé. Un article ou une définition inconnus, un repère refusé par le standard, une ligne en double sont
des **conflits** : rien n'est écrit, la liste s'affiche, et **Écrire les lignes sans conflit** importe le reste. Les
appareils créés sont **non placés** : ils attendent dans le navigateur d'implantation de leur lieu de montage.
<kbd>Ctrl+Z</kbd> annule l'import. Un schéma peut être **gardé dans le projet** sous un nom et repris au prochain import.

En ligne de commande : `tableau appareil importer PROFIL PROJET liste.xlsx --champ BMK=repere --champ Artikel=article
--enregistrer Client` (`--entetes 2` si les noms de champs sont sur la deuxième ligne, `--simuler` pour voir sans
écrire).

## Router les fils

**Projet › Router les fils…** calcule le chemin de chaque fil et de chaque câble dans les goulottes, d'un raccordement
à l'autre : longueur, goulottes traversées. Le résultat sert à la liste des fils routés et à la confection.
Après un déplacement, le routage est marqué périmé : routez à nouveau.

- **Affichage › Tracés dessinés** montre sur la page les tracés imposés à la main.
- **Insertion › Implantation › Dessiner le tracé** impose le chemin d'un fil, point par point. La barre d'état décrit
  les touches : clic pour un point, <kbd>Entrée</kbd> pour valider, <kbd>Échap</kbd> pour quitter.

**Confection des fils.** **Fichier › Exporter › Fils pour une machine de confection…** écrit un fichier par machine
de fils du standard (`routage.machines_fils`), une ligne par fil routé : colonnes, séparateur et encodage de la
machine. Comme EPLAN, un fil plus court que la longueur minimale de la machine sort à cette longueur ; un fil trop
long, d'une section hors limites ou non routé n'est pas écrit et le contrôle le signale (`implantation.fil_machine`).
Chaque fil porte jusqu'à trois **textes de repérage**, à imprimer sur ses repères : au bout source, au bout cible et
au milieu (`routage.reperes` ; par défaut, au bout source le point où va le fil). On les retrouve aussi dans la liste
des fils routés (`repere_de`, `repere_vers`, `repere_milieu`). Ligne de commande :
`tableau implantation fils-machine PROFIL PROJET --machine NOM`. Les formats propres de Komax, Schleuniger ou
CadCabel ne sont pas écrits (non publiés) ; un Rittal Wire Terminal relit le CSV par un modèle d'import.

## Conception thermique

Comme la conception thermique d'EPLAN Pro Panel, tableau additionne la **puissance dissipée** des appareils de chaque
armoire et en tire l'**échauffement** de l'air intérieur (méthode de l'IEC/TR 60890, celle de Rittal Therm) :

- la puissance d'un appareil est l'attribut **`P_dissipee`** de son article (en W, importé des données EDZ ou saisi
  dans l'atelier des articles), multiplié par sa quantité et par le **facteur de simultanéité** (de 0 à 1 : la part du
  temps où il chauffe vraiment). Seuls les appareils **placés** comptent ; ceux placés sans valeur sont listés ;
- l'armoire est le lieu de montage de la page d'implantation (`+S01`) ; ses **dimensions** sont celles de l'article de
  l'armoire posée en vue de face (largeur, hauteur, profondeur). Sans profondeur, seule la puissance est donnée.

**Projet › Conception thermique…** montre le bilan de chaque armoire : puissance totale, surface effective `A`,
échauffement, température intérieure, et la **puissance de refroidissement à prévoir** quand la température admise est
dépassée. Clic droit sur l'armoire › **Conception thermique…** règle son **installation** (seule, contre un mur, en bout
ou au milieu d'une rangée : la surface qui refroidit change), la température extérieure (35 °C par défaut), la
température intérieure admise (40 °C) et le facteur de simultanéité de l'armoire (1). Clic droit sur un appareil placé
› **Facteur de simultanéité…** lui en donne un propre.

Le contrôle « armoire trop chaude » (`implantation.thermique`) signale une température intérieure au-dessus de
l'admise. Les rapports ont les collections `thermique` (une ligne par armoire) et `dissipation` (une ligne par
appareil). Ce sont des valeurs indicatives, comme chez EPLAN : le fabricant de l'armoire vérifie la climatisation. Les
pertes des barres et des fils ne sont pas comptées.

**Points chauds.** **Affichage › Densité de puissance** colore les appareils placés selon leur puissance dissipée
rapportée à leur surface (W/dm²), en cinq niveaux du vert au rouge relatifs au plus dense de la page (la vue
« Verlustleistungsdichte » d'EPLAN ; survolez un appareil pour ses valeurs). Le bilan nomme le **point chaud** et donne
les pertes de la **moitié haute** et de la **moitié basse** de l'armoire avec la hauteur du centre de dissipation. Quand
l'armoire a des réglages thermiques, le contrôle « pertes mal réparties » (`implantation.thermique_repartition`, le
P026099 d'EPLAN) signale une moitié qui dissipe 25 % de plus que l'autre : déplacez des appareils ou guidez l'air.
Les réglages thermiques de l'armoire suivent dans les macros et comptent dans les révisions.

En ligne de commande : `tableau implantation thermique PROFIL PROJET --installation mural --t-ext 30 --detail`
(`--appareil=-G1=0.5` pour le facteur d'un appareil).

## Poids des armoires

Comme le poids total d'EPLAN Pro Panel, tableau additionne le **poids** (attribut `poids` de l'article, en kg ou en g ;
l'import des catalogues EPLAN le remplit depuis `P_ARTICLE_WEIGHT`) de ce qui est monté dans chaque armoire (lieu de
montage) : les appareils **placés** (avec la quantité de l'article), l'armoire elle-même, la plaque, les rails et les
goulottes **au prorata de leur longueur** (un rail de 300 mm pris dans une barre de 2 m de 0,6 kg pèse 0,09 kg) et les
accessoires de rail. Les articles sans poids sont listés : le total est alors incomplet. Les fils et les câbles ne sont
pas comptés.

**Projet › Poids des armoires…** montre le total de chaque armoire ; clic droit sur l'armoire › **Poids de
l'armoire…** donne aussi le détail des articles comptés. Les rapports ont la collection `poids` (une ligne par armoire).
En ligne de commande : `tableau implantation poids PROFIL PROJET --detail`.

## Vue 3D

**Affichage › Vue 3D de l'armoire** ouvre l'armoire en 3D : glisser pour tourner, clic droit ou <kbd>Maj</kbd> +
glisser pour déplacer, molette pour zoomer. Les boutons ouvrent la porte, montrent les fils routés, dessinent un tracé
et exportent le modèle (glTF `.glb` ou STEP `.step`). <kbd>Échap</kbd> ferme la vue.

Un appareil sur rail est posé sur la face avant de son rail, à la profondeur de son article (comptée au-dessus du
rail). Son modèle 3D, s'il en a un, peut entrer dans le rail par son crochet : c'est normal, et ce n'est pas une
collision (les collisions se calculent sur les dimensions de l'article). Voir
[Créer et importer des articles](19-atelier-articles.md).

![L'armoire en 3D](images/vue-3d.jpg)

## Usinages et plan de perçage

**Affichage › Usinages…** (ou **Fichier › Exporter › Usinages…**) montre les perçages, taraudages et découpes de
chaque pièce (plaque, porte, côtés), cotés depuis le coin bas gauche. On en sort :

- le DXF de la pièce, un CSV, ou tout dans un `.zip` ;
- le **gabarit de perçage PDF 1:1** (bouton « Gabarit PDF 1:1 ») : le plan de la pièce à l'échelle réelle, à imprimer
  en « taille réelle » (sans ajuster à la page) et à poser sur la tôle ; en ligne de commande, `--pdf FICHIER` (une
  page par pièce) ;
- les fichiers de la machine choisie, dans son repère : G-code ISO, DXF NC, CSV, ou un gabarit de lignes réglable dans
  le standard. Les formats propres de Rittal Perforex et de Steinhauer ne sont pas écrits ; leur logiciel relit le DXF.
  Pour une machine DXF, le standard règle les trous et taraudages comme les onglets « Bohrungen » et « Gewinde »
  d'EPLAN (`dxf` de la machine) : point au centre, texte du diamètre avec un préfixe (`D5.5`), taraudage écrit à son
  trou de noyau (M5 → 4,2 mm) ou à son diamètre nominal.

Les fixations d'un rail ou d'une goulotte se répartissent régulièrement entre la première et la dernière, posées à
`bout` des extrémités, le `pas` du gabarit étant l'écart maximal (goulotte de 400 mm : 30, 200, 370) ;
`repartition: fixe` dans le gabarit garde un pas constant, comme EPLAN.

**Contrôle de montage** (comme EPLAN) : un appareil posé à même une pièce usinée (plaque, porte), hors rail, dont
l'article n'a pas de gabarit de perçage est signalé en information (`implantation.usinage_sans_gabarit`) : rien ne le
fixe ni ne le découpe dans la tôle. Donnez un gabarit à l'article, ou posez l'appareil sur un rail.

Une zone interdite signale tout perçage qui l'entame ; ceux d'un rail ou d'une goulotte sont déplacés juste hors de la
zone quand il y a la place.
