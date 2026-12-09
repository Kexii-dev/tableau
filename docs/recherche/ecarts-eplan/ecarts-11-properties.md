# Écarts EPLAN face à tableau : propriétés

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. Relevé de tableau par recherche dans le code et la doc (sans lancer de tests), le 2026-12-08.

## Comptes

| ✅ | ◐ | ❌ | — | ? | Prio A | Prio B | Prio C | Total |
|---|---|---|---|---|---|---|---|---|
| 39 | 22 | 29 | 16 | 1 | 0 | 2 | 49 | 107 |

Priorités (◐ et ❌ seulement) : A = rencontré chaque semaine en schéma ou armoire, son absence gêne nettement ; B = utile, moins fréquent ; C = rare, avancé ou confort.

## Écarts (◐, ❌, ?)

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-11-004 | Propriétés indexées | partiel | ◐ | C | listes portées par le modèle (articles, points, CPU) ; pas d'index générique |
| E-11-006 | Valeur avec unité et groupes d'unités | absent | ❌ | C | aucune |
| E-11-007 | Bornes et validation d'une propriété | absent | ❌ | C | aucune pour les propriétés libres |
| E-11-014 | Règle de nommage de l'identifiant | partiel | ◐ | C | nom libre |
| E-11-015 | Objets qui portent la propriété | partiel | ◐ | C | projet, page, appareil, fonction, câble ; sans déclaration |
| E-11-017 | Valeurs par défaut d'une liste | absent | ❌ | C | dépend de E-11-016 |
| E-11-018 | Catégorie de propriété | absent | ❌ | C | aucune |
| E-11-019 | Protection en écriture dans l'interface | absent | ❌ | C | aucune (droits par rôle seulement) |
| E-11-020 | Traduire la valeur d'une propriété multilingue | partiel | ◐ | C | traduction du projet sur des textes choisis (libellés, textes de fonction, noms de page) |
| E-11-023 | Déprécier, contrôler l'usage, retirer une propriété | absent | ❌ | C | aucun |
| E-11-024 | Trouver où une propriété est utilisée | absent | ❌ | C | aucun |
| E-11-025 | Import / export des définitions | absent | ❌ | C | aucune définition |
| E-11-027 | Schémas de propriétés pour les articles | partiel | ◐ | C | attributs d'article du profil ; pas de schéma affecté |
| E-11-028 | Où les propriétés utilisateur servent | partiel | ◐ | C | colonnes de vue liste, rapports, cartouche ; pas de filtres de la gestion des articles |
| E-11-092 | Dialogue de configuration des propriétés | absent | ❌ | C | aucun |
| E-11-093 | Propriétés dans les modèles de segment (pré-planification) | absent | ❌ | C | pas de pré-planification dans tableau |
| E-11-095 | Groupes d'unités (39) | absent | ❌ | C | aucun |
| E-11-030 | Bloc dans une seule langue | partiel | ◐ | C | rapports dans la langue du projet |
| E-11-031 à E-11-033 | Blocs utilisateur, blocs indexés, ordre de recherche du format | absent | ❌ | C | aucun |
| E-11-034 | Mise à jour automatique | partiel | ◐ | C | rapports recalculés à la génération |
| E-11-035 | Propriétés indirectes par niveaux | partiel | ◐ | C | racines `projet`, `structure`, `ligne` des gabarits (exports/sources.py) |
| E-11-036 | Texte de fonction automatique (repris du texte du chemin) | absent | ❌ | B | aucune occurrence de texte de chemin ; **reportée** (lot B11) : nouvelle notion (texte libre marqué « texte de chemin », colonne du cadre) qui touche le rendu, les rapports, les renvois et l'échange XML : plus d'une demi-journée |
| E-11-037 à E-11-038 | Dialogue de format : ouverture, éléments, aperçu | absent | ❌ | C | formats écrits en YAML dans le profil |
| E-11-039 à E-11-040 | Objets atteignables depuis une fonction ou un autre objet | partiel | ◐ | C | champs fixes des collections de rapport |
| E-11-044 | Nombre ou booléen écrit en texte | `table()` des expressions de valeur | ✅ | - | lot V7-3 : `table(x, True, "oui", False, "non")` écrit un booléen ou un nombre en texte (`expressions.py`, format-profil.md) |
| E-11-045 | Tables de remplacement | `table(v, clé, valeur…, [défaut])` | ✅ | - | lot V7-3 : table de remplacement des expressions de valeur (« Ersetzungstabelle ») : première clé égale, nombre et texte confondus, sinon le défaut, sinon la valeur (`expressions.py`) |
| E-11-046 | Langue de la valeur | partiel | ◐ | C | langue du projet |
| E-11-047 | Liste de choix des propriétés du format | absent | ❌ | C | saisie YAML |
| E-11-049 | Élément commentaire | absent | ❌ | C | commentaires YAML seulement |
| E-11-054 | Objet bloc (graphismes groupés) | absent | ❌ | C | aucun |
| E-11-096 | Groupes de format par sorte d'objet | partiel | ◐ | C | collections de rapport par sorte d'objet |
| E-11-097 | Propriétés calculées : où et avec quelles données | partiel | ◐ | C | dans les rapports et le standard, pas sur le schéma |
| E-11-098 | Éléments de calcul | Fonctions mathématiques ajoutées | ✅ | - | lot V6-3 : sqrt, exp, log, frac, sin, cos, tan, asin, acos, atan (degrés), sinh, cosh, tanh (`expressions.py`) ; pas de statistiques sur séries ni de regex / wildcard |
| E-11-100 | Unités et format du résultat | partiel | ◐ | C | séparateur décimal ; pas d'unité |
| E-11-101 | Dialogue des remplacements | absent | ❌ | C | aucun |
| E-11-102 | Définir un format sur un objet | absent | ❌ | C | aucun |
| E-11-056 | Réglages du texte d'une propriété (police, hauteur, angle, alignement) | partiel | ◐ | C | textes libres : taille, angle, alignement ; textes de fonction : décalage et vertical seulement |
| E-11-058 | Propriétés de la page ou du projet placées | partiel | ◐ | C | dans le cartouche (`page.<propriété>`, `projet.<propriété>`) ; pas ailleurs sur la page |
| E-11-060 | Schémas de placement (agencements) | partiel | ◐ | C | disposition des textes par symbole posé (dx, dy, vertical) ; pas de schéma nommé |
| E-11-103 | Agencement des étiquettes d'une vue de modèle 3D | absent | ❌ | C | aucun |
| E-11-063 | Portée de l'édition en bloc par sorte d'objet | partiel | ◐ | C | appareils, bornes, câbles ; pas les pages ni les projets |
| E-11-066 | « Sélectionner les objets de même type » | absent | ❌ | C | aucun |
| E-11-067 | Éditer dans un tableau (grille multi-pages) | partiel | ◐ | B | vue liste des navigateurs et édition en masse ; pas d'édition cellule par cellule ; **reportée** (lot B11) : grille éditable cellule par cellule (saisie, copier-coller de colonnes, verrous par ligne) à concevoir dans l'interface : plus d'une demi-journée |
| E-11-069 | Règles d'application des saisies du tableau | partiel | ◐ | C | écriture tout ou rien de l'édition en masse |
| E-11-070 | Propriétés des connexions dans le tableau | absent | ❌ | C | aucune édition en masse des connexions |
| E-11-071 | Repère découpé en colonnes | absent | ❌ | C | aucun |
| E-11-072 | Onglet macros du tableau | absent | ❌ | C | aucun |
| E-11-104 | Créer des fonctions d'après un motif | partiel | ◐ | C | « + bornes », « + broches » |
| E-11-078 | Éditer la seule représentation choisie | partiel | ◐ | C | disposition des textes par placement ; le reste est commun |
| E-11-080 | Édition depuis une page de rapport | non vérifié | ? |  | lien appareil → ligne vérifié, ligne → objet non vérifié |
| E-11-090 | Synchroniser la sélection | partiel | ◐ | C | appareil trouvé : page ouverte et appareil sélectionné (guide 02) |
| E-11-105 à E-11-107 | Commandes de la liste de résultats | choisir, aller à, remplacer, trier, exporter | ✅ | - | lot V7-3 : « Trier par » (ordre du projet, objet, propriété, valeur, page ; ordre inverse) et Édition › Exporter les résultats (CSV) de l'onglet Résultats ; `tri` et `GET /projets/{id}/rechercher.csv` ; `tableau rechercher --tri --csv` (`db/recherche.py` : `trier`, `en_csv`) |

## Présents (✅)

- E-11-021 : Stockage dans le projet (`proprietes` de chaque objet en base)
- E-11-022 : Propriétés apportées par macros (propriétés copiées à l'insertion, variables (format-profil.md))
- E-11-026 : Champs supplémentaires du projet et des pages (propriétés libres du projet et des pages (guide 03, format-profil.md `projet.<propriété>`))
- E-11-041 : Nombre minimal de chiffres et remplissage (`{nr:02}` (standard/gabarit.py))
- E-11-042 : Comparer au niveau parent (masquer la structure de la page) (repère sans la structure de la page (schemas/rendu.py `_textes_fonction`))
- E-11-043 : Masquer une propriété vide (partie optionnelle `[ … ]` (standard/gabarit.py), `defaut` (expressions.py))
- E-11-048 : Séparateurs (`joindre(sep, …)` (expressions.py))
- E-11-050 : Élément calcul (évaluateur sûr (expressions.py))
- E-11-052 : Propriétés de bloc dans les formulaires (expressions des colonnes de formulaire (rapports.yaml `joindre`))
- E-11-099 : Conditions dans un calcul (`a if c else b`, comparaisons (expressions.py))
- E-11-055 : Placement d'une propriété sur la page (texte de propriété) (règle `affichage.proprietes` du standard, réglage par placement (schemas/rendu.py `lignes_fonction`, `place_bloc`))
- E-11-082 : Rechercher dans le projet (db/recherche.py, onglet Résultats, `tableau rechercher` (guide 02))
- E-11-083 : Règles du terme cherché (sous-chaîne, mot entier, casse (db/recherche.py `motif`))
- E-11-084 : Jokers * et ? (db/recherche.py `motif`)
- E-11-086 : Options de recherche (catégories, pages, casse, mot entier)
- E-11-087 : Liste de résultats (onglet Résultats de l'éditeur, `tableau rechercher`)
- E-11-088 : Liste « aller à » et navigation (clic sur un résultat : page ouverte, objet sélectionné)
- E-11-089 : Remplacer (résultats choisis ou tous, une seule opération annulable, refus listés (`tableau remplacer`, `POST /projets/{id}/remplacer`))
- E-11-057 : Textes ancrés au symbole (groupe `data-textes` qui suit le symbole (schemas/rendu.py))
- E-11-062 : Édition en bloc des objets choisis (édition en masse (guide 04, inventaire-eplan.md § 4))
- E-11-064 : Édition commune à des fonctions différentes (champs communs, `<<Différentes valeurs>>` (inventaire-eplan.md § 4))
- E-11-065 : Édition en bloc des listes d'articles (article en masse (inventaire-eplan.md § 4))
- E-11-068 : Schémas de colonnes du tableau (colonnes au choix retenues par utilisateur (inventaire-eplan.md § 4))
- E-11-073 : Mode d'édition globale (données portées une fois par la fonction et l'appareil, communes à toutes les représentations)
- E-11-076 à E-11-077 : Édition globale d'une fonction auxiliaire ou principale (même raison que E-11-073)
- E-11-079 : Changer le repère de toutes les fonctions (renommer l'appareil (repère unique))
- E-11-085 : Chercher des repères (Ctrl+K, filtre du navigateur d'appareils (guide 02))
- E-11-005 : Types de champ (propriétés définies : texte, nombre, entier, booléen, date (standard `proprietes`, standard/proprietes.py, lot B11) ; multilingue : E-11-020, unité : E-11-006)
- E-11-013 : Définir une propriété utilisateur (`proprietes` du standard : nom, nom affiché, description, type, objets, catégorie ; contrôle et conversion à l'écriture du projet, d'une page, d'un appareil, en masse (lot B11))
- E-11-016 : Types d'affichage (liste de choix stricte ou avec saisie libre (`choix`, `saisie_libre`) ; liste déroulante ou valeurs proposées dans les propriétés du projet, de la page et l'édition en masse (lot B11))
- E-11-029 : Propriété de bloc (`affichage.blocs` du standard : expression de valeur sur la fonction, l'appareil, la page, le projet (schemas/rendu.py `valeur_bloc`, lot B11))
- E-11-051 : Afficher des propriétés de bloc sur le schéma (`bloc.<nom>` dans `affichage.proprietes` ou la disposition des textes d'un symbole (lot B11) ; écart : pas de bloc porté par une macro)

## Hors cible (—)

- E-11-001 : Propriétés numérotées par classe d'objet (tableau nomme ses champs (modèle de données) et garde des propriétés libres ; pas de catalogue numéroté)
- E-11-002 à E-11-003 : Attributs et vue d'ensemble du catalogue de 3 523 propriétés (propre au catalogue d'EPLAN)
- E-11-008 à E-11-012 : Objets valeur et identifiant, actions, éditeur personnalisé, écriture rapide (API) (API propriétaire)
- E-11-094 : Objet de définition utilisateur (API) (API propriétaire)
- E-11-053 : Liste des propriétés de l'objet bloc (API) (API propriétaire)
- E-11-059 : Interface « conteneur de placements » (API) (API propriétaire)
- E-11-061 : Classe « valeur de variable » (API) (API propriétaire)
- E-11-074 : Propriétés exclues de l'édition globale (sans objet : pas de mode global distinct)
- E-11-075 : Priorité des types de représentation (sans objet : une seule valeur par fonction)
- E-11-081 : Limites de l'édition globale sur rapports (sans objet)
- E-11-091 : Classes de propriétés des données de base (API) (API propriétaire)
