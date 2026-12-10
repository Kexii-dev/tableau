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
- **Filtre des données** : seulement une partie du projet, par exemple `+S01` pour une armoire.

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
câble acheté au mètre). Elle porte un article et une quantité ; elle n'a ni repère ni structure. Un même article
n'est fourniture qu'une fois par projet : on en change la quantité.

- **Ajouter** : dans le navigateur de nomenclature, « Ajouter une fourniture » (ou clic droit ›
  **Ajouter une fourniture…**) : l'article, choisi dans la bibliothèque du profil, et la quantité (en mètres pour un
  article de câble) ;
- **Modifier** : clic droit sur la fourniture › **Quantité…** (ou double-clic) ; **Échanger l'article…** garde la
  quantité ;
- **Supprimer** : clic droit › **Supprimer la fourniture…** (confirmation).

Les fournitures ferment la nomenclature du projet entier (repère vide, colonne `fourniture` des formulaires) ; dans
la nomenclature regroupée, elles s'additionnent aux mêmes articles portés par des appareils. Une nomenclature filtrée
sur une structure (`+S01`) ne les compte pas : elles tiennent au projet, pas à une armoire. Le contrôle du projet
signale une fourniture dont l'article est abandonné. Elles suivent le projet dans l'échange XML et dans les
révisions (la comparaison dit ce qui entre, change et sort), et s'annulent comme toute écriture.

```
tableau --acteur DR fourniture ajouter demo DEMO acme:PG-M20 --quantite 12
tableau --acteur DR fourniture modifier demo DEMO acme:PG-M20 --quantite 20
tableau fourniture lister demo DEMO
tableau --acteur DR fourniture supprimer demo DEMO acme:PG-M20
```

## Navigateur de nomenclature

**Fenêtre › Navigateurs › Navigateur de nomenclature** (« Stückliste-Navigator » d'EPLAN) montre les articles du
projet tels que la nomenclature les compte, sous deux vues :

- **Arbre**, par article : chaque article avec sa quantité totale ; déplié, ses emplois — les appareils qui le
  portent, les objets d'implantation (rails, goulottes, armoire), les ponts, les barres de phase et la fourniture. En
  dernier, les **appareils sans article** ;
- **Liste**, par appareil : une ligne par emploi (repère, article, désignation, quantité ; structure, position,
  fabricant, fournisseur, prix au choix dans « Colonnes »), triée d'un clic sur un en-tête et filtrée. Une fourniture
  a le repère vide : la ligne dit « Fourniture ».

Un clic sur un appareil va à son symbole (non placé : au navigateur d'appareils). Le clic droit donne
**Quantité…** (aussi par double-clic), **Échanger l'article…**, **Aller à l'appareil**, **Ajouter une fourniture…** et,
sur une fourniture, **Supprimer la fourniture…**. Une ligne calculée (pont, rail, goulotte, câble compté en mètres,
composant d'un ensemble, accessoire) se modifie là où elle vit (bornier, implantation, longueur du câble, article) :
ses entrées sont grisées.

## Listes pour le tableur

Le profil peut définir des listes d'export (nomenclature pour l'achat, liste de fils pour la machine de confection).
Elles se trouvent dans **Fichier › Exporter › Listes du profil**, au format du tableur (XLSX ou CSV selon la liste).
Voir [Exporter](13-exports.md).
