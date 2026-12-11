# Créer et importer des articles

Un appareil ne se pose à ses vraies dimensions, avec ses points de raccordement et son modèle 3D, que si son article
est complet. L'**atelier d'articles** monte la base d'articles du profil depuis l'éditeur, comme la gestion des
articles d'EPLAN, et va plus loin quand on n'a **aucun fichier du fabricant** : on dessine l'article, en 3D, en quelques
paramètres ou en traçant son profil de côté.

Il s'ouvre par **Outils › Atelier d'articles…**, avec ou sans projet ouvert (sans projet : le premier profil de la
base). La fenêtre a trois colonnes :

- à gauche, la **gestion des articles** : tous les articles du profil, quel que soit leur fichier (recherche par
  référence ou désignation, filtre par origine), avec leurs commandes au clic droit (voir
  [Gérer les articles](#gerer-les-articles-modifier-supprimer-masquer)) ;
- au centre, l'**aperçu 3D** et, pour un profil dessiné, l'éditeur du profil de côté ;
- à droite, la **fiche** de l'article en cinq onglets : Forme, Article, Raccordement, Perçage, Accessoires ; en bas,
  « Vérifier » et « Enregistrer dans le profil ».

Sous le titre, un bandeau bleu dit ce qui vient de se passer : fichier ajouté, nouvel article, format refusé (en
rouge). Il reste affiché jusqu'au message suivant.

## Où mettre un fichier

Deux sortes de fichiers, deux endroits :

| Vous avez… | Où le mettre | Ce qui se passe |
|---|---|---|
| le **modèle 3D** d'un appareil (STEP `.stp` ou `.step`, glb, STL) | onglet **Forme**, section **Modèle 3D** : « Choisir un fichier 3D… », ou déposer le fichier dans le cadre pointillé | l'**article ouvert** prend ce modèle ; ses dimensions sont lues sur le modèle |
| un **fichier du fabricant** (EDZ, BMEcat, XML d'EPLAN, paquet CADENAS `.zip`) | **Nouvel article ▾ › Depuis un fichier fabricant (EDZ, BMEcat)…** | un **nouvel article** s'ouvre avec la fiche du fichier |

On peut aussi déposer un fichier n'importe où sur la fenêtre. Pendant qu'on le glisse, un cadre rappelle la règle :
un modèle 3D va à l'article ouvert, un fichier du fabricant ouvre un nouvel article. Un autre fichier (PDF, image…)
est refusé ; le message donne la liste des formats acceptés.

Rien n'est écrit dans le profil avant « Enregistrer dans le profil ».

### La section Modèle 3D

Elle est en tête de l'onglet Forme. Elle montre :

- le **fichier** de l'article : son nom, sa taille, son genre (STEP du fabricant, glb, STL) et s'il est déjà
  enregistré ou pas encore ;
- **Choisir un fichier 3D…** (ou **Remplacer le fichier…**) et le cadre « ou déposez le fichier 3D ici » ;
- **Rotation (quarts de tour)** : x, y ou z + 90°, pour redresser un modèle couché (voir plus bas) ;
- **Retirer le modèle** : l'article n'a plus de modèle 3D ; à l'enregistrement, il est dessiné comme une boîte à ses
  dimensions.

Sans modèle, la section le dit : l'article est une **boîte à ses dimensions**. On choisit alors le fichier 3D du
fabricant, ou un **gabarit** qui dessine le modèle (liste « Gabarit » juste en dessous). Un fichier 3D choisi remplace
le gabarit.

### Le menu Nouvel article ▾

- **Vide** : une boîte aux dimensions, fiche à remplir ;
- **Depuis un fichier fabricant (EDZ, BMEcat)…** : voir [Importer un fichier du fabricant](#importer-un-fichier-du-fabricant) ;
- **Depuis un modèle 3D (STEP, glb, STL)…** : un nouvel article aux dimensions du modèle ;
- **Copier l'article ouvert** : même fiche et même modèle 3D ; on tape une nouvelle référence (onglet Article), puis
  on enregistre : un nouvel article, dérivé de l'article ouvert ;
- puis les **gabarits** (voir [Dessiner un article sans fichier](#dessiner-un-article-sans-fichier)).

## Où l'article est écrit

L'atelier écrit dans le **dossier du profil**, celui retenu par `tableau profil charger` (comme une macro créée, voir
[Macros](07-macros.md)) :

- l'article dans `bibliotheque/articles/atelier.yaml` (un fabricant nouveau y est ajouté) ;
- son modèle 3D dans `bibliotheque/modeles_3d/atelier/<fabricant>-<référence>.glb` (ou le fichier importé) ;
- les paramètres du dessin dans `bibliotheque/articles/atelier.json`, pour le rouvrir et le redessiner.

Puis la bibliothèque est **rechargée** : l'article se pose aussitôt sur un schéma ou une implantation, et la vue 3D de
l'armoire montre son modèle. Ces fichiers sont à versionner avec le reste du profil.

Règles de sûreté :

- l'éditeur doit être lancé en écriture (`tableau api --ecriture`) et l'utilisateur avoir le droit
  `bibliotheque.ecrire` ; sinon le bouton est grisé et son info-bulle dit pourquoi (dossier du profil inconnu,
  absent ou protégé en écriture) ;
- l'article est **validé avant d'être écrit** ; si la bibliothèque ne se recharge pas, tout est remis en l'état ;
- un article déjà dans `atelier.yaml` n'est remplacé qu'après confirmation ;
- un article défini dans **un autre fichier** du profil (saisi à la main, importé d'un catalogue) : ce fichier n'est
  **jamais réécrit** ; la modification s'enregistre en **surcharge** dans `atelier.yaml` (voir ci-dessous).

## Gérer les articles : modifier, supprimer, masquer

Comme la gestion des articles d'EPLAN, la liste de gauche donne **tous** les articles du profil, et chacun s'ouvre en
modification, d'où qu'il vienne. Une pastille dit son origine : **atelier** (écrit par l'atelier), **surcharge**
(article d'un autre fichier, modifié ici), **masqué** (barré), **abandonné** (référence barrée). Le survol donne son
fichier. La liste **Filtre** au-dessus ne montre que les articles de l'atelier, ceux d'autres fichiers, les surchargés,
les masqués ou les abandonnés.

**Filtre par propriété** (sous le filtre) : des conditions `nom op valeur` séparées par `;`, toutes vraies, comme les
filtres de la gestion des articles d'EPLAN. `nom` est une propriété de l'article (`fabricant`, `reference`,
`categorie`, `fixation`, `classe_etim`, `classe_eclass`, `abandonne`, `masque`, `remplacant`) ou un attribut (`In`,
`Un`, `couleur`…) ; `op` est `=`, `!=`, `<`, `<=`, `>`, `>=` ou `~` (contient). Exemples : `In>=16` (attribut
numérique, l'unité est ignorée), `fabricant=acme;couleur=GY`, `Un~230`, `abandonne=oui`. Le critère `fonction`
(« modèle de fonction » d'EPLAN) cherche dans le modèle de fonctions de l'article : code, libellé ou nom d'une de ses
fonctions (`fonction=contact_no`, `fonction~bobine`, `fonction!=borne` ; opérateurs `=`, `!=`, `~`).

**Schéma de filtre** (sous le filtre par propriété) : **+** enregistre sous un nom la recherche, le filtre par origine
et le filtre par propriété ; choisir un schéma dans la liste les remet ; **✕** le supprime. Comme les schémas de
filtre d'EPLAN, ils sont gardés pour l'utilisateur (dans son navigateur), par profil.

Clic droit sur un article (ou **Maj+F10**, touche Menu ; **Suppr** pour supprimer) :

| Commande | Ce qu'elle fait |
|---|---|
| **Ouvrir** (double-clic) | ouvre la fiche, en modification |
| **Copier** | ouvre la fiche comme nouvel article, à enregistrer sous une autre référence |
| **Revenir à l'original…** | article surchargé : retire la surcharge ; la définition de son fichier reprend effet |
| **Afficher à nouveau** | article masqué : de nouveau proposé à la sélection |
| **Supprimer…** / **Masquer…** | voir ci-dessous (toujours en dernier, en rouge) |

Les mêmes commandes sont en tête de la fiche ouverte, qui dit aussi d'où vient l'article.

**Modifier un article d'un autre fichier.** On l'ouvre, on le change, on enregistre. L'atelier demande confirmation :
le fichier d'origine n'est pas touché, l'article modifié est écrit en entier dans `atelier.yaml` (liste `surcharges`)
et l'emporte au chargement, partout où l'article est employé. Si l'original change ensuite (catalogue réimporté,
fichier corrigé), le chargement le signale (« l'original a changé depuis la surcharge ») : on revoit la surcharge, ou
on revient à l'original.

**Supprimer.** Un article de l'atelier est retiré de `atelier.yaml`, avec son modèle 3D et son dessin. Un article d'un
autre fichier ne peut pas en être retiré : la commande s'appelle **Masquer…** ; l'article est ajouté à la liste
`masques` de `atelier.yaml`. Il reste chargé, mais il n'est **plus proposé** : ni dans la recherche des articles, ni
dans « Changer d'article », ni dans `tableau biblio chercher`. **Afficher à nouveau** l'annule.

**Article employé par un projet.** Avant de masquer ou de supprimer, l'atelier vérifie si des projets l'emploient
(appareil, borne, pont, objet ou accessoire d'implantation). Si oui, il les nomme et demande une seconde
confirmation. Les projets ne cassent pas : l'article reste dans la base pour eux, masqué.

En ligne de commande :

```
tableau biblio articles demo --filtre surcharge          # la liste, avec le fichier de chaque article
tableau biblio articles demo --filtre abandonne          # les articles abandonnés (et leur remplacement)
tableau biblio articles demo --propriete "In>=16;fabricant=acme"
tableau --acteur DR biblio masquer demo acme:TB-2.5-PE --confirmer
tableau --acteur DR biblio afficher demo acme:TB-2.5-PE
tableau --acteur DR biblio supprimer demo maison:BP-ESSAI
tableau --acteur DR biblio original demo acme:TB-2.5-GR  # retirer la surcharge
```

Le format de ces deux listes est décrit dans le format du profil (`docs/architecture/format-profil.md` du dépôt).

### Article abandonné et article de remplacement

Comme l'« article abandonné » d'EPLAN (« Auslaufartikel »), un article qui n'est plus livré se marque **Article
abandonné** dans l'onglet Article, avec, s'il y en a un, son **Article de remplacement** (`fabricant:référence`).
L'article reste employable et les projets qui l'emploient ne changent pas, mais :

- le contrôle du projet signale chaque appareil qui le porte (règle `appareil.article_abandonne`, avertissement,
  comme le contrôle 007024 d'EPLAN), avec le remplacement s'il est connu ;
- **Changer d'article…** (clic droit sur l'appareil) propose d'office l'article de remplacement ;
- la nomenclature le marque (colonne `abandonne` des formulaires, « abandonné » dans `tableau nomenclature`) ;
- la vérification de la bibliothèque contrôle les remplacements comme EPLAN (502044 à 502047) : remplacement inconnu
  ou en cercle (erreur), remplacement donné à un article qui n'est pas abandonné (avertissement), article abandonné
  sans remplacement (information).

Dans un fichier d'articles, ce sont les champs `abandonne: true` et `remplacant: fabricant:référence`.

## Remplir la fiche

**Onglet Article** : fabricant (choisi dans la liste, ou « Nouveau fabricant… » avec son code et son nom), référence,
désignations en français, allemand et anglais, catégorie (celles du profil sont proposées ; son premier segment donne
la lettre du repère, voir [Symboles et appareils](04-symboles-et-appareils.md)), fixation (rail DIN 35, vissé, porte…),
dimensions, dégagements, attributs (`In` = `16 A`, `Un` = `230 V AC`…), article abandonné et article de remplacement
(voir plus haut) et notes.

**Onglet Raccordement** : les **points de raccordement** (marquage et position en mm : `x` depuis la gauche, `y` depuis
le bas de la face avant, retrait derrière elle) et le **modèle de fonctions** : pour chaque fonction, sa définition
(borne, pôle de puissance, contact, bobine…) et, pour chaque point logique de la définition, le marquage du point de
raccordement. Une fonction est la principale.

**Onglet Perçage** : le gabarit de perçage de l'article (trous, taraudages, découpes rondes ou rectangulaires), en mm
depuis le coin bas gauche de l'article vu de face ; pour un rail ou une goulotte, le pas de répétition.

**Onglet Accessoires** : articles ajoutés à la nomenclature avec lui (plaque d'extrémité, butée…), et proposés à la
pose sur un rail.

« Vérifier » contrôle l'article comme au chargement du profil (schéma, puis contrôles de la bibliothèque) et montre le
YAML qui sera écrit, sans rien écrire.

## Dessiner un article sans fichier

« Nouvel article ▾ » propose, sous « Dessiner avec un gabarit », des **gabarits de métier** ; dans l'onglet Forme, la
liste « Gabarit » change celui de l'article ouvert. Chacun dessine le modèle 3D en direct et propose ce qu'il
sait : désignations, dimensions, fixation, catégorie, points de raccordement, fonctions et perçage ; tout reste
modifiable dans la fiche. La désignation proposée suit les paramètres (type de l'appareil modulaire ou du bouton,
tension de l'alimentation…) dans chaque langue, sauf celle que vous avez tapée vous-même, qui reste.

| Gabarit | Paramètres |
|---|---|
| Borne sur rail | largeur, hauteur, profondeur, nombre de points en haut et en bas, couleurs ; points 1 en haut, 2 en bas, puis les conducteurs supplémentaires (fonction auxiliaire, comme EPLAN) |
| Appareil modulaire DIN | nombre de modules de 17,5 ou 18 mm, hauteur 85 ou 90, profondeur, type (disjoncteur, différentiel, interrupteur, contacteur, bloc auxiliaire), bornes en haut et en bas ; un pôle par module |
| Boîtier vissé | dimensions, trous de fixation (Ø, entraxe au bord), bornier ; gabarit de perçage des quatre trous |
| Alimentation sur rail | dimensions, tension et courant de sortie ; bornes L, N, PE en haut, + et − en bas (fonction alimentation AC/DC du profil s'il en a une, sinon + et − seuls) |
| Bouton ou voyant Ø 22 | poussoir, voyant ou arrêt d'urgence, collerette, blocs de contacts (13-14, 23-24…) ; découpe Ø 22,3 de la porte |
| Presse-étoupe | M12 à M63, longueur filetée ; découpe de passage |
| Rail DIN | longueur, profil 35 × 7,5, 35 × 15 ou 15 × 5,5 ; taraudages de fixation répétés |
| Goulotte | longueur, largeur, profondeur, pas des doigts ; section utile pour le routage |
| Profil dessiné | voir ci-dessous |

Les dimensions d'un article dessiné viennent du dessin : on change les paramètres de l'onglet Forme, pas les cotes.

### Profil dessiné

Pour un appareil que les gabarits ne couvrent pas, on dessine son **profil de côté**, extrudé ensuite sur la largeur :
la forme « en marches » d'un appareil modulaire, avec l'encoche du rail au dos, part du modèle DIN 43880 proposé.

- à gauche le dos (le rail est dessiné en pointillé), à droite la face avant ; grille en mm, accrochage au 0,5 mm
  (au 0,1 mm en tenant Alt) ;
- glisser un sommet le déplace ; un clic sur un côté ajoute un sommet ; un double-clic le supprime ; les flèches le
  déplacent de 0,5 mm ; ses cotes se saisissent sous le dessin ;
- chaque côté porte sa longueur, le profil sa profondeur et sa hauteur hors tout ;
- « Modèle DIN », « Rectangle », « Nouveau contour » (cliquer les sommets, puis le premier pour fermer) et
  « Symétrie haut/bas » ;
- un contour qui se croise est refusé, avec les côtés en cause.

La largeur, la couleur, la couleur de la face avant, une manette et la fixation se règlent dans l'onglet Forme.

## Poser les points et les perçages sur le modèle

Dans l'aperçu 3D : glisser tourne la vue, clic droit ou Maj + glisser la déplace, la molette zoome ; « Face »,
« Dessus », « Côté », « Iso » et « Ajuster » donnent les vues normalisées. « Cotes », « Rail fantôme », « Points » et
« Perçages » affichent ou masquent les cotes hors tout, le rail DIN 35 (et la plaque) derrière l'appareil, les points de
raccordement nommés et le gabarit de perçage (en rouge, dans le plan de montage).

- « Placer un point » : chaque clic sur le modèle pose le point de raccordement choisi dans l'onglet Raccordement
  (ou le suivant), accroché au 0,5 mm ; les clics s'enchaînent, Échap termine.
- « Placer un perçage » : la vue passe de face, le modèle devient translucide ; chaque clic dans le plan de montage
  pose un usinage.

## Importer un fichier du fabricant

**Nouvel article ▾ › Depuis un fichier fabricant (EDZ, BMEcat)…**, ou le fichier déposé sur la fenêtre. Formats : EDZ
(EPLAN Data Portal), paquet CADENAS (le `.zip` qui contient l'EDZ), BMEcat ou XML de la gestion des articles
d'EPLAN.

- Un **nouvel article** s'ouvre avec le premier article du fichier : désignation, dimensions, attributs, points de
  raccordement et fonctions s'il y en a, fabricant nouveau compris. Le bandeau le dit :
  « Nouvel article depuis WAGO.….edz : wago:… ».
- **Fonctions d'un EDZ**, comme EPLAN : les points de connexion d'appareil vont, d'après leur description (`L`, `N`,
  `PE`, `DC+`, `DC-`), à la fonction principale ; une alimentation sur rail devient une fonction **alimentation AC/DC**
  (entrée L, N, PE, sortie + et −). Les autres points (`DI+`, `DO-`…) vont sur une **boîte noire** de l'appareil. Un
  point se nomme comme dans EPLAN, bornier compris : `X1:1`, `X2:1`. Une fonction que le profil ne connaît pas est
  laissée de côté, le bandeau le dit ; les autres restent.
- Les **positions des points de raccordement** (onglet Raccordement) viennent de la macro 3D de l'EDZ quand elle les
  donne ; sinon elles restent à poser à la main.
- Les autres articles du fichier s'affichent **en tête de la liste**, sous « Articles de … » ; un clic en ouvre un.
- Le **modèle 3D n'est pas repris** du fichier du fabricant. On l'ajoute ensuite dans **Forme › Modèle 3D**. Pour un
  paquet CADENAS, la section nomme le fichier STEP du paquet : on le sort du zip, puis « Choisir un fichier 3D… ».
- On complète la fiche, puis « Enregistrer dans le profil ».

Pour importer tout un catalogue d'un coup dans son propre fichier, la ligne de commande reste le chemin :
`tableau biblio importer`.

## Ajouter le modèle 3D d'un article

Dans **Forme › Modèle 3D** : « Choisir un fichier 3D… », ou le fichier déposé dans le cadre pointillé (ou sur la
fenêtre). Formats : STEP (`.stp`, `.step`), glb, STL.

- L'**article ouvert** prend ce modèle, à la place de son gabarit ou de son ancien fichier. Le bandeau le dit :
  « Modèle 3D « … » ajouté à acme:… ».
- Ses dimensions sont lues sur la boîte englobante du modèle.
- **Rotation (quarts de tour)** redresse le modèle : un STEP de fabricant a souvent ses axes ailleurs. La rotation
  d'un modèle déjà enregistré ne se change qu'en choisissant à nouveau le fichier.
- Un STEP n'a d'aperçu que si la conversion OpenCASCADE est installée sur le serveur (extra `step`, comme
  `tableau biblio step`) ; sans elle, le fichier est gardé tel quel et l'article garde sa boîte.
- **Retirer le modèle** enlève le modèle : à l'enregistrement, l'article n'en a plus.

Pour un article qui n'existe pas encore : **Nouvel article ▾ › Depuis un modèle 3D (STEP, glb, STL)…**.

Le fichier s'écrit avec l'article, sous `bibliotheque/modeles_3d/atelier/`.

### Appareil sur rail DIN : la profondeur au-dessus du rail

Pour un article fixé sur rail (fixation « rail DIN 35 » ou « rail DIN 15 »), la profondeur de la fiche se compte
**au-dessus du rail** : de la face avant du rail à la face avant de l'appareil, comme sur la fiche du fabricant. Le
champ s'appelle alors « Profondeur au-dessus du rail ». Or le modèle 3D d'un appareil clipsé a un crochet qui entre
dans le profil du rail : il est plus profond, hors tout, que l'appareil au-dessus du rail (par exemple 35 mm hors
tout pour 28 mm au-dessus du rail).

À l'import et à chaque quart de tour, l'atelier cherche donc dans le modèle sa **face d'appui** : la plus grande face
plane tournée vers l'arrière, dans les derniers millimètres du modèle (la profondeur du profil, 7,5 mm pour un rail
de 35, 5,5 mm pour un rail de 15, plus 3 mm de marge), en avant du fond. Une ligne sous les dimensions dit ce qui a été
retenu :

- face d'appui trouvée : la profondeur proposée est celle de la face avant à cette face ; dans l'aperçu, le crochet
  entre dans le rail fantôme, posé à la hauteur du crochet ;
- pas de face d'appui (un modèle à dos plat, une plaque d'extrémité qui ne touche pas le rail…) : rien n'est forcé.
  La profondeur de la fiche est gardée si elle en a une, sinon c'est celle de la boîte du modèle, à vérifier sur la
  fiche du fabricant.

La largeur et la hauteur restent celles de la boîte du modèle. La profondeur reste modifiable ; une profondeur tapée à
la main n'est plus remplacée (ni au quart de tour, ni au changement de fixation) : l'atelier montre la valeur qu'il
propose et un bouton « Prendre … mm » pour la reprendre.

À la vérification, un modèle plus profond que l'article ne donne pas d'avertissement tant qu'il ne dépasse vers
l'arrière que de la profondeur du profil (15 mm au plus pour un rail de 35, 5,5 mm pour un rail de 15, plus une petite
tolérance). Les collisions de la vue 3D se calculent sur l'article, posé sur la face avant de son rail : le crochet ne
compte pas.
