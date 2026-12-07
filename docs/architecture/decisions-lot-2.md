# Décisions techniques du lot 2 : bibliothèque (2026-11-09)

Une ligne de justification par choix.

| Choix | Pourquoi |
|---|---|
| Bibliothèque **en tables** (et non en document JSON comme le standard) | Les appareils, fonctions et placements du lot 3 référenceront articles, gabarits de fonction et symboles par clé étrangère. |
| Tout est **rattaché à un profil** (fabricants compris) | Chaque organisation gouverne sa bibliothèque ; un partage entre profils passera par l'import, pas par des lignes communes. |
| Article désigné par **`fabricant:reference`** dans les fichiers | Lisible en revue, stable, et c'est l'identité réelle d'un article ; l'UUID reste la clé en base. |
| **YAML du profil = source**, validation en revue de dépôt | Même circuit que le standard : le référent valide en inscrivant `statut: valide` et ses initiales ; les fonctions `valider` et `rendre_obsolete` existent pour la future interface. |
| `version` par élément, incrémentée au **changement de contenu** ; historique dans le journal | Suffit pour figer ce qu'un projet utilisait (le lot 3 copiera l'état dans l'instantané de révision) sans dupliquer chaque version en table. |
| Élément retiré des fichiers → **obsolète**, jamais supprimé | Des projets peuvent l'utiliser ; les identifiants restent cherchables, sauf s'ils passent à un autre article. |
| **Une offre active par (article, fournisseur)**, garantie par un index unique partiel | Une nouvelle offre clôt l'ancienne : l'historique des prix est conservé et la base empêche deux offres actives. |
| Attributs électriques en **JSON de grandeurs typées** (`valeur` ou plage, `unite`, `nature`) | Les attributs varient par famille ; l'unité est contrôlée sur une liste du noyau, sans table d'attributs prématurée. |
| Schémas d'identifiant **déclarés par le profil** (motif, normalisation) ; GTIN intégré | Un numéro national ou interne est une donnée d'organisation ; le GTIN est une norme (GS1) avec clé de contrôle. |
| Règle d'accessoire appliquée **une fois par position**, quantité **arrondie au-dessus** | Une plaque d'extrémité par bornier, pas par borne ; on ne commande pas de fraction. |
| **Un seul niveau** d'accessoires (un accessoire ne déclenche rien) | Évite les cycles ; les cas réels relevés n'en ont pas besoin. |
| Conditions en **mode logique** de l'évaluateur (comparaisons, `and`, `or`, `if`) | Même liste blanche AST qu'au lot 1, étendue sans `eval`. |
| Symboles : **SVG minimal contrôlé** (balises admises, ni script, ni événement, ni ressource externe) | Le SVG sera rendu dans le navigateur au lot 4 : il vient de fichiers de profil, donc il est filtré dès le chargement. |
| Ordre des ports contrôlé **par côté du symbole** avec `ReglesConducteurs.verifier_ordre` | Haut et bas se lisent de gauche à droite, gauche et droite de haut en bas : c'est la règle « L → N → PE » du dessin. |
| **Importeur générique** à colonnes configurables (gabarit dans `imports/` du profil), plutôt qu'un script propre à une organisation | Toute organisation a des nomenclatures Excel ; les importeurs « à gabarit de colonnes » font partie du noyau (noyau-et-profils). Le profil ne fournit que la correspondance. |
| L'import produit un **brouillon YAML**, pas une écriture directe en base | Les articles importés sont à compléter (catégorie, attributs, fonctions) et à relire avant d'entrer dans la bibliothèque. |
| Comparaison **règles ↔ nomenclatures existantes** (`biblio accessoires --comparer`) | Spécification exécutable des règles : les référents voient où elles s'écartent des nomenclatures réelles. |
| `openpyxl` en **extra optionnel** (`tableur`) | Le noyau reste léger ; seule l'importation xlsx en a besoin. |
