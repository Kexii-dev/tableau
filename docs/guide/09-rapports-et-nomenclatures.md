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

## Nomenclature

La nomenclature regroupe les articles des appareils du projet (repères, quantité, désignation, fabricant, référence,
fournisseur), accessoires compris. Une fonction en **représentation externe** n'y figure pas. Elle se calcule aussi
en ligne de commande :

```
uv run tableau nomenclature demo DEMO --regrouper
```

## Listes pour le tableur

Le profil peut définir des listes d'export (nomenclature pour l'achat, liste de fils pour la machine de confection).
Elles se trouvent dans **Fichier › Exporter › Listes du profil**, au format du tableur (XLSX ou CSV selon la liste).
Voir [Exporter](13-exports.md).
