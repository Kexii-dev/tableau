# Rapports et nomenclatures

Comme dans EPLAN, les listes du projet sont des **rapports** : des pages générées d'après un **formulaire** du profil.
Ils ne se dessinent pas à la main ; on les actualise quand le schéma change.

Formulaires courants du profil : sommaire, nomenclature, liste de liaisons, plan de bornes, plan de câbles, plan de
fiches, liste des entrées-sorties automate, liste d'implantation, rails et goulottes, liste des fils routés, plans de
perçage.

![La nomenclature, page de rapport](images/nomenclature.jpg)

## Ajouter un rapport

**Projet › Rapports…** ouvre la fenêtre des rapports. Sous « Nouveau rapport » :

- **Formulaire** : la liste à produire ;
- **Première page** : le numéro de sa première page (les suivantes sont numérotées à la suite) ;
- **Structure des pages** : où ranger les pages, par exemple `=A1&RAP` ;
- **Filtre des données** : seulement une partie du projet, par exemple `+S01` pour une armoire ;
- **Un bloc de pages par** : aucun, installation, lieu, ou les deux (voir [plus bas](#un-bloc-de-pages-par-repere-de-structure)).

« Ajouter le rapport » génère les pages tout de suite.

## Actualiser

Les rapports ne se mettent pas à jour seuls : comme dans EPLAN, on les actualise avant d'imprimer.

- dans la fenêtre des rapports, ↻ régénère un rapport, × le supprime avec ses pages ;
- « Actualiser tout » (en bas de la fenêtre, et dans la barre d'outils sur une page de rapport) les régénère tous.

Un clic sur un rapport de la liste ouvre sa première page. La page de rapport elle-même ne se modifie pas : on corrige
le schéma, puis on actualise.

## Figer un rapport

Comme « Auswertung einfrieren » d'EPLAN, ❄ dans la fenêtre des rapports **fige** un rapport : ses pages gardent leur
contenu (par exemple la nomenclature remise au client) et ne suivent plus le projet. « Actualiser tout » le passe, et
↻ est grisé ; la liste le marque « figé ». Un nouveau clic sur ❄ le **dégèle** : il se régénère de nouveau. EPLAN
supprime le rapport et garde ses pages ; tableau garde le rapport marqué figé, pour qu'on puisse le dégeler sans
supprimer de pages à la main.

```
tableau --acteur DR rapport figer demo DEMO 2            # 2 : rang du rapport (rapport lister)
tableau --acteur DR rapport figer demo DEMO 2 --degeler
```

## Un bloc de pages par repère de structure

Comme le tri des pages de rapport par repère d'EPLAN, un rapport peut se **découper** : au lieu d'un seul paquet de
pages, il en fait un par installation (`=`), par lieu (`+`), ou par couple installation et lieu. Un plan de bornier
découpé par lieu range les borniers de l'armoire `+S01` sous `+S01`, ceux de `+S02` sous `+S02` : chaque armoire a
ses listes avec ses schémas, sans créer un rapport par armoire.

- à l'ajout : **Un bloc de pages par** ; sur un rapport existant : le bouton ▤ de sa ligne ;
- chaque bloc ne garde que les données de son repère, et ses pages vont sous la **structure des pages** du rapport
  complétée de ce repère (`=A1&RAP` et le lieu `+S01` : `=A1+S01&RAP`) ;
- chaque bloc numérote ses pages depuis la **première page** du rapport (300, 301… dans chaque armoire) ;
- le découpage suit le **repère principal** : `+S01.R1` va dans le bloc de `+S01` ;
- un repère sans donnée ne fait pas de page ; le **filtre des données** borne les blocs (`=A1` : les lieux de `=A1`).

Ce qui n'a pas de repère pour l'aspect découpé (un appareil sans lieu, par exemple) n'est dans aucun bloc : le
contrôle `rapport.decoupage_sans_repere` (avertissement) le dit. Sans découpage, rien ne change : les rapports
existants restent tels quels.

```
tableau --acteur DR rapport ajouter demo DEMO plan-bornier 300 --structure "=A1&RAP" --decoupage lieu
tableau --acteur DR rapport decouper demo DEMO 4 installation_lieu     # 4 : rang du rapport ; « aucun » pour revenir
```

## Modèles de rapports

Comme les modèles de rapports d'EPLAN (« Auswertungsvorlagen »), un **modèle** garde sous un nom les réglages d'un
rapport : formulaire, filtre des données, structure et première page, découpage. Les modèles sont rangés **dans le
projet** (section « Modèles de rapports » de la fenêtre des rapports) :

- **Nouveau modèle…** le crée de zéro ; ☆ sur la ligne d'un rapport fait de ce rapport un modèle ; sans nom, le modèle
  est numéroté `0001`, `0002`… ;
- **Générer depuis les modèles** crée en un coup le rapport de chaque modèle qui n'en a pas, remet les autres aux
  réglages de leur modèle, et génère toutes leurs pages (sommaires en dernier). Un rapport figé est laissé tel quel ;
  un rapport fait à la main, sans modèle, n'est pas touché ;
- ✎ change un modèle, × le supprime : son rapport et ses pages restent ;
- **Exporter…** écrit les modèles dans un fichier XML, **Importer…** les reprend dans un autre projet. Un modèle dont
  le nom existe déjà est laissé (la ligne de commande sait le remplacer) ; un modèle dont le formulaire n'existe pas
  dans le standard du projet n'est pas repris.

Les modèles suivent le projet dans son fichier d'échange : ceux d'un **projet de base** sont donc repris par chaque
projet créé depuis lui. On prépare une fois les rapports de la maison dans le projet de base, et dans chaque nouveau
projet un clic sur « Générer depuis les modèles » les produit tous. Le tri des lignes reste celui du formulaire.

```
tableau --acteur DR rapport modele ajouter demo DEMO plan-bornier 300 --nom Borniers --structure "=A1&RAP" --decoupage lieu
tableau --acteur DR rapport modele depuis demo DEMO 2 --nom Nomenclature     # 2 : rang du rapport (rapport lister)
tableau rapport modele lister demo DEMO
tableau --acteur DR rapport modele generer demo DEMO                       # tous ; ou les noms voulus à la suite
tableau rapport modele exporter demo DEMO modeles.xml
tableau --acteur DR rapport modele importer demo AUTRE modeles.xml --remplacer
tableau --acteur DR rapport modele supprimer demo DEMO Borniers
```

## Rapport intégré dans une page

Comme le « rapport intégré » d'EPLAN (placement manuel), un rapport peut se poser **dans une page de schéma**, sans
générer de pages : la liste des bornes d'un bornier à côté de son schéma, la nomenclature d'un coffret sur sa page
d'implantation.

- **Insertion › Rapport intégré** : cliquer le coin haut gauche du cadre, puis le coin opposé ; choisir le formulaire
  et, au besoin, un **filtre** (`+S01`, `=A1+S01`) qui ne garde que les données de cette structure ;
- le tableau se dessine dans le cadre, sur toute sa largeur. Il se sélectionne, se déplace, se copie, se colle et se
  supprime comme un objet de dessin ; annuler et rétablir le suivent ;
- **E** (ou clic droit › Rapport intégré…) change le formulaire, le filtre et la taille du cadre ;
- il se met à jour avec « Actualiser tout », ou seul par clic droit › Actualiser ce rapport. La fenêtre des rapports
  liste les rapports intégrés du projet, avec leur page.

C'est toujours un rapport d'ensemble, d'un seul tenant : quand le formulaire fait d'ordinaire une page par bornier
ou par câble, chaque groupe s'annonce par une ligne de titre dans le tableau.

**Quand le tableau ne tient pas dans le cadre**, tableau n'écrit que les lignes qui tiennent et termine par
« … n ligne(s) non affichée(s) » ; le contrôle `rapport.integre_tronque` (avertissement) le signale, et le cadre
passe à l'orange dans l'éditeur. Rien ne déborde sur le schéma : on agrandit le cadre, on resserre le filtre, ou on
fait un rapport en pages. L'aide d'EPLAN ne dit pas ce qu'il fait dans ce cas ; tableau a choisi de ne jamais
recouvrir le dessin et de ne jamais perdre une ligne sans le dire.

Un rapport intégré ne se fige pas (comme dans EPLAN) : une page d'une révision figée garde l'état qu'elle avait.

```
tableau --acteur DR rapport integrer demo DEMO "=A1+S01/1" plan-bornier 220 170 --largeur 190 --hauteur 70 --filtre +S01
tableau rapport integres demo DEMO                         # rang, page, formulaire, lignes, lignes hors du cadre
tableau --acteur DR rapport retirer-integre demo DEMO 1    # 1 : rang donné par « rapport integres »
```

## Nomenclature

La nomenclature regroupe les articles des appareils du projet (repères, quantité, désignation, fabricant, référence,
fournisseur), accessoires compris, puis les [fournitures](#fournitures) (articles du projet sans appareil). Une
fonction en **représentation externe** n'y figure pas.

Chaque ligne porte un **numéro de position** (« Positionsnummer » d'EPLAN, colonne `numero_position` des
formulaires). Tant qu'on n'a pas numéroté, il est calculé : 1, 2, 3… dans l'ordre de la nomenclature, **le même pour
un même article**, comme le réglage « même numéro pour les appareils identiques » d'EPLAN. Un article abandonné y est
marqué (colonne `abandonne`).

Elle se calcule aussi en ligne de commande (le numéro de position en tête de ligne) :

```
uv run tableau nomenclature demo DEMO --regrouper
```

### Numéroter les positions

**Projet › Numéroter les positions…** (« Positionsnummerierung » d'EPLAN) fixe les numéros :

- **Valeur de départ** et **pas** (`10, 20, 30…` avec départ 10 et pas 10) ;
- **Même numéro pour un même article** (coché par défaut) ; décoché, chaque position (repère et article) reçoit son
  numéro ;
- **Nouveau départ de la numérotation** : non activé, à chaque structure (`=A1+S01`), à chaque installation (`=`) ou
  à chaque lieu de montage (`+`) : la numérotation repart de la valeur de départ dans chaque groupe ;
- **Numéroter** : toutes les positions, ou seulement celles sans numéro enregistré (les autres gardent le leur).

**Aperçu…** ouvre un second dialogue, une ligne par position (numéro actuel, article, repères) : le numéro proposé
reste modifiable, comme la colonne cible de l'aperçu d'EPLAN. **Appliquer** enregistre les numéros avec le projet
(**Annuler** les retire). Les rapports de nomenclature les reprennent à la prochaine actualisation. Une position
ajoutée plus tard reçoit, au calcul, le premier numéro libre de son groupe ; renuméroter (seulement les positions sans
numéro) la fixe. La case **Effacer les numéros enregistrés** (proposée quand des numéros sont enregistrés) revient
aux numéros calculés.

En ligne de commande, l'aperçu montre la clé de chaque position, à reprendre pour saisir un numéro :

```
uv run tableau positions demo DEMO --depart 10 --pas 10 --simuler
uv run tableau --acteur DR positions demo DEMO --depart 10 --pas 10 --numero "|volta:RL-24-1W=5"
uv run tableau --acteur DR positions demo DEMO --reglage      # réglage de la dernière numérotation
uv run tableau --acteur DR positions demo DEMO --effacer      # revenir aux numéros calculés
```

## Fournitures

Comme les « Projektartikel » d'EPLAN, une **fourniture** est un article du profil ajouté au projet sans appartenir à
un appareil : pièces à fournir avec la livraison, petit matériel d'installation (vis, étiquettes, presse-étoupes,
câble, rail ou goulotte achetés au mètre). Elle porte un article et une quantité, sans repère, et au besoin :

- une **structure** de rattachement, en général un lieu de montage (`+S01`, ou `=A1+S01`) : la fourniture est alors
  comptée aussi dans la nomenclature de cette armoire. Sans structure, elle tient au projet entier. La structure doit
  exister dans le projet (**Projet › Repères de structure…**) ; renommée, la fourniture la suit, et un repère qu'une
  fourniture cite ne se supprime pas ;
- une **remarque** libre (« à livrer en vrac »), reprise dans la nomenclature.

Un même article n'est fourniture qu'**une fois par structure** (une fois pour le projet entier, une fois pour `+S01`,
une fois pour `+S02`…) : pour en compter plus au même endroit, on change la quantité.

Elle se compte **à la pièce**, ou **en mètres** (unité `m`, quantité décimale : `2,5`) quand son article est un câble
non confectionné, un rail, une goulotte ou une barre de cuivre (catégories `mecanique/rail`, `mecanique/goulotte`,
`mecanique/barre` de la bibliothèque) — les mêmes profilés que la nomenclature compte déjà à la longueur posée en
implantation. Le prix d'un tel article est un **prix au mètre** : le montant vaut prix × mètres. Ses accessoires (les
butées d'un rail livré avec elles) se comptent **une fois**, quelle que soit la longueur, comme pour un rail posé.

- **Ajouter** : dans le navigateur de nomenclature, « Ajouter des fournitures » (ou clic droit ›
  **Ajouter des fournitures…**) : un article par ligne, choisi dans la bibliothèque du profil (la liste se remplit en
  tapant), avec sa quantité et sa remarque ; une ligne vide suit toujours la dernière remplie, pour en saisir autant
  qu'on veut. La structure, facultative, vaut pour toutes les lignes. Tout est ajouté d'un coup, ou rien si une ligne
  est refusée (la fenêtre reste ouverte avec la saisie) ; une seule annulation retire le tout ;
- **Modifier** : clic droit sur la fourniture › **Quantité…** (ou double-clic) ; **Échanger l'article…** garde la
  quantité ; **Structure et remarque…** change le rattachement (vide : projet entier) et la remarque ;
- **Supprimer** : clic droit › **Supprimer la fourniture…** (confirmation).

Les fournitures ferment la nomenclature (repère vide, colonnes `fourniture`, `structure` et `remarque` des
formulaires) ; dans la nomenclature regroupée, elles s'additionnent aux mêmes articles portés par des appareils. La
nomenclature du projet entier les compte toutes. Une nomenclature filtrée sur une structure (`+S01`) compte celles
qui y sont rattachées, niveaux inférieurs compris (`+S01.R1`), comme les appareils ; pas celles du projet entier. Une fourniture rattachée
au lieu seul (`+S01`) sort aussi dans le filtre `=A1+S01` ou `=A1` quand ce lieu n'existe que sous l'installation A1 ;
présent sous plusieurs installations, il ne dit pas laquelle et la fourniture n'y sort pas. Le
contrôle du projet signale une fourniture dont l'article est abandonné. Elles suivent le projet dans l'échange XML et
dans les révisions (la comparaison dit ce qui entre, change et sort), et s'annulent comme toute écriture.

```
tableau --acteur DR fourniture ajouter demo DEMO acme:PG-M20 --quantite 12
tableau --acteur DR fourniture ajouter demo DEMO acme:TS35-7.5 acme:GT-40x60 --quantite 2,5 --structure +S01 --remarque "à livrer en vrac"
tableau --acteur DR fourniture modifier demo DEMO acme:PG-M20 --quantite 20 --structure +S01
tableau --acteur DR fourniture modifier demo DEMO acme:TS35-7.5 --remarque ""
tableau fourniture lister demo DEMO
tableau nomenclature demo DEMO --structure +S01
tableau --acteur DR fourniture supprimer demo DEMO acme:PG-M20
```

Quand un article est fourniture de plusieurs structures, `modifier` et `supprimer` le désignent avec `--dans`
(`--dans +S01` ; `--dans ""` : celle du projet entier).

## Navigateur de nomenclature

**Fenêtre › Navigateurs › Navigateur de nomenclature** (« Stückliste-Navigator » d'EPLAN) montre les articles du
projet tels que la nomenclature les compte, sous deux vues :

- **Arbre**, par article : chaque article avec sa quantité totale ; déplié, ses emplois — les appareils qui le
  portent, les objets d'implantation (rails, goulottes, armoire), les ponts, les barres de phase et la fourniture. En
  dernier, les **appareils sans article** ;
- **Liste**, par appareil : une ligne par emploi (repère, article, désignation, quantité ; structure, position,
  fabricant, fournisseur, prix, remarque au choix dans « Colonnes »), triée d'un clic sur un en-tête et filtrée. Une
  fourniture a le repère vide : la ligne dit « Fourniture », précédé de sa structure si elle en a une
  (« +S01 Fourniture »).

Dans les deux vues, une fourniture montre sa structure et sa remarque (à la suite de la ligne dans l'arbre, en
info-bulle et dans la colonne « Remarque » de la liste). Un clic sur un appareil va à son symbole (non placé : au
navigateur d'appareils). Le clic droit donne **Quantité…** (aussi par double-clic), **Échanger l'article…**,
**Aller à l'appareil**, **Ajouter des fournitures…** et, sur une fourniture, **Structure et remarque…** et
**Supprimer la fourniture…**. Une ligne calculée (pont, rail, goulotte, câble compté en mètres,
composant d'un ensemble, accessoire) se modifie là où elle vit (bornier, implantation, longueur du câble, article) :
ses entrées sont grisées.

## Listes pour le tableur

Le profil peut définir des listes d'export (nomenclature pour l'achat, liste de fils pour la machine de confection).
Elles se trouvent dans **Fichier › Exporter › Listes du profil**, au format du tableur (XLSX ou CSV selon la liste).
Voir [Exporter](13-exports.md).
