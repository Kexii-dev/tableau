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
fournisseur), accessoires compris. Une fonction en **représentation externe** n'y figure pas.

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

## Listes pour le tableur

Le profil peut définir des listes d'export (nomenclature pour l'achat, liste de fils pour la machine de confection).
Elles se trouvent dans **Fichier › Exporter › Listes du profil**, au format du tableur (XLSX ou CSV selon la liste).
Voir [Exporter](13-exports.md).
