# Écarts EPLAN face à tableau : macros et options de projet

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. Relevé de tableau par recherche dans le code et la doc (sans lancer de tests), le 2026-12-08.

## Comptes

| ✅ | ◐ | ❌ | — | ? | Prio A | Prio B | Prio C | Total |
|---|---|---|---|---|---|---|---|---|
| 31 | 17 | 25 | 21 | 0 | 0 | 1 | 41 | 94 |

Priorités (◐ et ❌ seulement) : A = rencontré chaque semaine en schéma ou armoire, son absence gêne nettement ; B = utile, moins fréquent ; C = rare, avancé ou confort.

## Écarts (◐, ❌, ?)

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-12-005 | Macro de pré-planification | absent | ❌ | C | pas de pré-planification dans tableau |
| E-12-008 | Macro générée depuis DXF / DWG | partiel | ◐ | C | import DXF sur une page puis « créer une macro » ; pas de génération par lot |
| E-12-009 | Données gardées (nom, version, projet source, description) | partiel | ◐ | C | code, nom, description, version au chargement ; pas de projet source |
| E-12-012 | 26 variantes A à Z par type de représentation | partiel | ◐ | C | A à P (format-profil.md) |
| E-12-014 | Type « graphique » exclu des rapports et contrôles | partiel | ◐ | C | pages graphiques ; pas de macro marquée graphique |
| E-12-016 | « À l'échelle de la page » | partiel | ◐ | C | échelle gardée pour l'implantation ; pas d'option pour le schéma |
| E-12-024 | Macro par norme sur un article | absent | ❌ | C | aucune |
| E-12-025 | Filtre du centre d'insertion par norme | absent | ❌ | C | aucun |
| E-12-026 | Norme gardée sur les bords générés | absent | ❌ | C | aucune |
| E-12-034 | Quatre types d'usage | partiel | ◐ | C | définissant et référençant seulement |
| E-12-035 | Bords de macro imbriqués | absent | ❌ | C | aucune occurrence |
| E-12-040 | Sélectionner les objets du bord | partiel | ◐ | C | `objets_affectes`, `contenu_bord` ; commande de sélection non trouvée dans l'éditeur |
| E-12-042 | Créer la macro depuis une macro posée puis modifiée | partiel | ◐ | C | rattacher puis créer ; un bord référençant est ignoré à la génération |
| E-12-043 | Réglages du bord (groupe protégé, insérer le bord, désignations) | partiel | ◐ | C | insérer le bord seulement |
| E-12-044 | Groupes protégés | absent | ❌ | C | aucune occurrence |
| E-12-045 | Compression qui retire les bords | absent | ❌ | C | aucune compression |
| E-12-046 | Onglet « définition de macro » | partiel | ◐ | C | fenêtre du bord (touche E) |
| E-12-047 | Données d'article copiées depuis la macro de l'article | partiel | ◐ | C | macros de symbole d'un article |
| E-12-050 | Préparer la génération automatique | absent | ❌ | C | aucun |
| E-12-052 | Schéma de réglages de mise à jour | partiel | ◐ | C | conserver / écraser / choix champ par champ |
| E-12-054 | Variante préréglée sur l'article | absent | ❌ | C | aucune |
| E-12-055 | Macros d'assemblages 3D | partiel | ◐ | C | macros d'implantation ; pas d'import STEP / JT combiné |
| E-12-056 | Retirer un type de représentation des fichiers de macro | absent | ❌ | C | aucun |
| E-12-093 | Nouvelles macros préparées depuis le navigateur | partiel | ◐ | C | bord de macro posé à la main |
| E-12-059 | Objet de remplacement sur la page | ancre sur la page | ✅ | B | lot B11 : jeu et valeurs changés après coup (« Macros insérées », `tableau macro changer`) ; lot V5-3 : **ancre** de l'objet de remplacement sur la page d'insertion (macro de fenêtre ou de symbole dont la macro a des jeux de valeurs ou des variables), en haut à gauche du point d'insertion ; objet d'édition ni imprimé ni exporté, masquable (Affichage › Objets de remplacement, comme le calque EPLAN322) ; clic : objets associés sélectionnés ; double-clic : « Variante et jeu de valeurs… » (affecter un jeu) ; clic droit : mettre à jour, détacher ; `remplacement`, `x`, `y`, `objets` des insertions, `GET /pages/{id}/remplacements`, `GET /insertions/{id}/objets`, `tableau macro inserees --remplacements --page` ; l'objet de remplacement reste attaché à une insertion (pas d'objet posé seul dans un projet de macros : la macro garde ses variables et ses jeux) |
| E-12-064 à E-12-065 | Étendre un objet de remplacement, en éditer plusieurs | sélection des objets associés | ◐ | C | lot V5-3 : « Sélectionner les objets associés » (clic sur l'ancre) ; pas d'affectation d'autres objets à l'objet de remplacement ni d'édition de plusieurs à la fois |
| E-12-067 | Calques des objets de remplacement | absent | ❌ | C | dépend de E-12-059 |
| E-12-068 | Réglages des dialogues de jeux de valeurs | partiel | ◐ | C | choix du jeu dans le panneau |
| E-12-092 | Dialogue de l'objet de remplacement | partiel | ◐ | C | variables déclarées dans le fichier de macro |
| E-12-094 | Révisions gardées à l'insertion de pages copiées | absent | ❌ | C | non trouvé |
| E-12-070 | Options de projet (un projet avec toutes les options machine) | absent | ❌ | B | aucune occurrence ; **reportée** (lot B11) : sous-système entier (options, sections, bascule, navigateur, rapports : E-12-071 à E-12-081) et décision métier sur leur usage |
| E-12-071 à E-12-081 | Hiérarchie, sections, bascule, navigateur, dialogues et rapports des options | absent | ❌ | C | dépend de E-12-070 |

## Présents (✅)

- E-12-001 : Raison d'être des macros (bibliotheque/macros/ du profil (guide 07))
- E-12-002 : Macro de fenêtre (type `fenetre` (format-profil.md))
- E-12-003 : Macro de symbole (type `symbole`)
- E-12-004 : Macro de page (type `page`)
- E-12-006 : Macros 3D (contenu d'implantation) (macro d'implantation (inventaire-eplan.md § 8))
- E-12-010 : Macro qui cite des références (articles, formulaires) (articles par clé (format-profil.md))
- E-12-013 : Type de représentation de la macro (`representation` de la variante)
- E-12-017 : Poignée d'insertion (point d'insertion (`--insertion`))
- E-12-018 : Description montrée à l'insertion (`description` du bord et de la macro)
- E-12-019 : Insérer macros de fenêtre et de symbole (panneau Macros, sélection de symboles (guide 07))
- E-12-020 : Choisir le jeu de valeurs à l'insertion (jeux de valeurs (guide 07))
- E-12-021 : Numérotation des repères à l'insertion (renumérotation (guide 07))
- E-12-022 : Insérer des macros de page (macro de page à la suite)
- E-12-023 : Insérer aussi le bord de macro (case « Insérer aussi le bord de macro » (guide 07))
- E-12-032 : Bord de macro, définition de la macro (`poser_bord_macro` (db/depot_macros.py))
- E-12-033 : Bord posé avec la macro (usage référençant (inventaire-eplan.md § 8))
- E-12-037 : Contrôle du type d'usage (`macro.bord_reference`)
- E-12-038 : Champs du bord (nom, variante, type, description)
- E-12-039 : Affectation manuelle d'objets (touche O, `affecter_objets_bord`)
- E-12-041 : Déplacer la poignée du bord (point d'insertion du bord)
- E-12-048 : Générer macros de fenêtre et de symbole depuis les bords (`tableau macro generer`)
- E-12-049 : Générer des macros de page (macro de page entière (`tableau macro creer`))
- E-12-051 : Mettre à jour les macros (`actualiser_insertion(s)` (guide 07))
- E-12-057 : Navigateur de macros (panneau Macros, « Macros insérées » (guide 07))
- E-12-060 : Variables et syntaxe (`{variable}` dans tout texte (format-profil.md))
- E-12-061 : Jeux de valeurs (`jeux` (format-profil.md))
- E-12-063 : Affecter des propriétés aux variables (variables dans les textes et nombres (inventaire-eplan.md § 8))
- E-12-069 : Presse-papiers et collage (presse-papiers en extrait de macro (inventaire-eplan.md § 4))
- E-12-053 : Échanger la variante d'une macro posée (`tableau macro changer --variante`, `variante` de `POST /insertions/{id}/actualiser`, clic droit › « Variante et jeu de valeurs… » ; même représentation, repères et changements du projet gardés (lot B11))
- E-12-062 : Choisir un autre jeu de valeurs sur la page (`--jeu`, `--valeur`, `jeu`/`valeurs` de l'API, même fenêtre ; valeurs saisies remplacées, mise à jour champ par champ (lot B11))

## Hors cible (—)

- E-12-007 : L'extension du fichier fixe la sorte de macro (YAML avec un champ `type`)
- E-12-011 : Lecteur de macros .ema (format fermé (restes.md § c))
- E-12-015 : Ordre des types de représentation dans les rapports (sans objet : une valeur par fonction)
- E-12-027 à E-12-031 : Projet de macros (type, limites, fonctions réservées, affichage, insertion référençante) (tableau garde les macros dans le profil et les crée depuis tout projet (bord de macro, écriture directe dans le profil))
- E-12-036 : Conversion des projets anciens (propre à l'historique d'EPLAN)
- E-12-058 : Actions de script sur les macros (actions propriétaires ; tableau a la CLI `tableau macro`)
- E-12-066 : Réglages pour eBuild, Cogineer, pré-planification (produits d'EPLAN hors P8 (inventaire-eplan.md § 8 « Cogineer : hors P8 »))
- E-12-082 : Options et règles de configurateur (pas une capacité décrite par la source)
- E-12-083 à E-12-091 : Classes, propriétés, modes et exceptions de l'API .NET des macros (API propriétaire)
