# Écarts EPLAN : numérotation (25-numbering)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. Vérifié dans tableau le 2026-12-08 par lecture du code et de la doc (aucun test ni serveur lancé).

Remarque de fond : tableau numérote par des **règles du standard du profil**, une seule par sujet, versionnées avec lui (`src/tableau/standard/schema.py`) : `reperage.syntaxe_produit` (format des repères, jetons `{lettre}`, `{n}`, `{blatt}`/`{seite}`/`{folio}`, `{colonne}`, zéros de tête `{n:02}`), `numerotation_reperes` (ordre page / structure / lecture, début, pas, repères manuels gardés, lettres exclues) et `liaisons.numerotation` (portées connexion / réseau / signal / potentiel / page-colonne / départ-arrivée, groupes de formats, écrasement des bornes et des interruptions, extension de réseau). EPLAN offre beaucoup plus de réglages fins, rangés en schémas nommés ; la plupart des écarts sont donc de confort (C). Les numérotations elles-mêmes sont là : `tableau appareil numeroter` (aperçu, sélection de pages ou d'appareils), `tableau liaisons numeroter`, `tableau bornier numeroter`, mode d'insertion au collage et aux macros.

## Comptes

| ✅ | ◐ | ❌ | — | ? | Total |
|---|---|---|---|---|---|
| 26 | 24 | 18 | 8 | 0 | 76 |

| Prio A | Prio B | Prio C |
|---|---|---|
| 0 | 0 | 42 |

## Écarts (◐, ❌, ?)

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-25-032 | Réglage « à l'insertion d'un symbole » (vide, numéro, numéro marqué ?) | à la création et à la pose d'un symbole | ✅ | A | numérotation en ligne : lettre de la définition (table des lettres `lettres[].definitions`, sinon articles du profil), numéro suivant dans la structure de la page, folio et colonne si la syntaxe en porte ; réglage `numerotation_reperes.a_la_pose` : `numero` ou `marque` (`-?K3`) ; « laisser vide » écarté (restes.md § d). [eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/numerationgui_d_einstellnummerierung.htm) |
| E-25-001 | Deux traitements séparés : poser les points, numéroter | un seul | ◐ | C | `numeroter_liaisons` pose les points et les numérote en une fois (`db/depot_liaisons.py`) |
| E-25-004 | Point automatique sans numéro affiché « ???? » | non | ❌ | C | |
| E-25-006 | Nombre de points par connexion (chaque tronçon, une fois…) | `points` de la règle | ✅ | B | lot B10 : `connexion` (premier tronçon propre), `segment` (chaque tronçon propre), `page` (premier tronçon propre de chaque page), `extremites` (premier et dernier) ; « premier » et « dernier » suivent le chemin de la source vers la cible, pas le sens de report du cadre ; un tronçon partagé (dérivation) seulement à défaut de tronçon propre |
| E-25-007 | Symbole des points posés, alignement des points | non | ❌ | C | |
| E-25-008 | Réglages de numérotation en schémas nommés | une règle du standard | ◐ | C | une seule règle par profil, versionnée ; pas de choix entre schémas |
| E-25-009 | Filtre : métiers, types de potentiel, définitions | types et rôles exclus | ◐ | C | `exclure_types`, `exclure_roles` ; pas de filtre par définition de fonction |
| E-25-011 | Groupes de connexions d'un groupe de formats | six portées | ◐ | C | `automate`, `bornes`, `fiches`, `pe`, `appareil`, `generale` (`PorteeGroupe`) ; EPLAN en distingue davantage (alimentation et bus d'automate…) |
| E-25-012 | Propriété de regroupement libre | non | ❌ | C | |
| E-25-014 | Sous-compteur et sa portée | non | ❌ | C | noté « notion floue » dans `docs/architecture/restes.md` |
| E-25-015 | Portée capteur / actionneur depuis un point d'automate | non | ❌ | C | |
| E-25-017 | Éléments de format d'une désignation | jetons fixes | ◐ | C | `JETONS_NUMEROTATION` ; pas d'élément « propriété quelconque » |
| E-25-018 | Élément de données : mise en forme d'une propriété | non | ❌ | C | |
| E-25-019 | Éléments page, colonne, ligne de la source ou de la cible | ✅ sauf remplissage | ◐ | C | `{page}`, `{colonne}`, `{ligne}`, `{arrivee_page}`, `{arrivee_colonne}` ; remplissage par zéros seulement (`gabarit.py`) |
| E-25-021 | Compteur : numéros réservés par page, chiffres, remplissage | chiffres ✅ | ◐ | C | `{n:03}` ; pas de réserve par page, pas d'autre caractère de remplissage |
| E-25-022 | Plage de remise à zéro du compteur (structure, page, chemin…) | `remise_a_zero` d'un format | ✅ | B | lot B10 : par structure, page, colonne (chemin du cadre) de la source, combinables, pour chaque format et groupe de formats ; avertissement si le gabarit ne porte pas le critère ; ni sous-page, ni bloc de structure isolé, ni côté cible |
| E-25-024 | Affichage de la désignation au point (distance, alignement, angle) | non | ❌ | C | |
| E-25-073 | Masquer le premier compteur ou sous-compteur | non | ❌ | C | |
| E-25-025 | Poser les points : portée (sélection, pages, projet) | projet ou pages choisies | ✅ | B | lot B10 : `pages` (API), `--pages`, champ Pages de la fenêtre : connexions qui passent par ces pages, points posés sur ces pages, `tout` ne retire que les points automatiques de ces pages ; pas de portée « connexion sélectionnée » dans l'éditeur |
| E-25-026 | Commande « saisir la désignation » | même commande | ◐ | C | cf. E-25-001 |
| E-25-028 | Aperçu du résultat avant numérotation des connexions | aperçu | ✅ | B | lot B10 : `simuler` (API), `--simuler`, bouton Aperçu de la fenêtre : de → vers, numéro avant → après, page de la source ; tout est joué dans un point de sauvegarde puis annulé ; pas de saisie à la main dans l'aperçu |
| E-25-029 | Aligner et remettre en forme les désignations | non | ❌ | C | |
| E-25-030 | Effacer les désignations | indirect | ❌ | C | le mode `tout` retire les points automatiques puis renumérote ; pas de commande qui efface seulement |
| E-25-035 | Fenêtre du mode d'insertion après duplication et macro | au collage | ◐ | C | la fenêtre s'ouvre au collage ; pas encore au duplicata ni à l'insertion d'une macro de symbole dans l'éditeur (inventaire § 4) |
| E-25-039 | Identifiant d'après une table par catégorie de définition | lettres par catégorie d'article | ◐ | C | `LettreClasse.categories_articles` ; pas de table par définition de fonction |
| E-25-040 | Page, colonne, ligne dans le format du repère | page et colonne ✅ | ◐ | C | `JETONS_REPERE` : pas de `{ligne}` ni de position choisie avant / après la lettre au-delà du gabarit |
| E-25-041 | Chiffres, remplissage, compteurs alphanumériques | chiffres ✅ | ◐ | C | pas de compteur alphanumérique |
| E-25-042 | Formats de numérotation en schémas (import, export) | une syntaxe du standard | ◐ | C | |
| E-25-043 | Numérotation à l'insertion par groupe d'appareils, composants imbriqués | types au collage ✅ | ◐ | C | « Format de numérotation » du mode d'insertion (appareils, borniers, fiches, câbles) ; pas de réglage permanent par groupe |
| E-25-044 | Numérotation des désignations à l'insertion (bornes, broches, points) | début par série | ◐ | C | `debut` des bornes et broches, adressage des points d'automate ; pas de format par groupe |
| E-25-045 | Signe « - » affiché ou non par groupe d'appareils | global | ◐ | C | `Prefixes.produit` et `syntaxe_produit` valent pour tous les appareils |
| E-25-046 | Jeux de désignations des points depuis les réglages | non | ❌ | C | cf. ecarts-04, E-04-030 |
| E-25-074 | Garder le préfixe et les lettres du compteur (format en ligne) | préfixe ✅ | ◐ | C | `prefixe` du mode d'insertion ; pas de lettres de compteur |
| E-25-047 | Jeux de désignations et d'identifiants propres au projet | non | ❌ | C | ils sont propres au profil |
| E-25-048 | Jusqu'à dix jeux de désignations par point | non | ❌ | C | |
| E-25-049 | Descriptions de points de connexion | non | ❌ | C | |
| E-25-050 | Fenêtre des jeux de désignations | non | ❌ | C | |
| E-25-051 | Nombre variable de points (`n`, `z`) | non | ❌ | C | nombre de points fixé par la définition ou l'article |
| E-25-052 | Jeu d'identifiants par définition de fonction | par catégorie d'article | ◐ | C | cf. E-25-039 |
| E-25-053 | Sous-classes d'identifiants | non | ❌ | C | cf. ecarts-04, E-04-023 |
| E-25-056 | Filtre et table des identifiants | lettres exclues | ◐ | C | `exclure_lettres` ; pas de filtre nommé |
| E-25-057 | Numéroter aussi les appareils pilotés par automate, câbles source/cible | non | ❌ | C | |
| E-25-058 | Formats de numérotation hors ligne | syntaxe + ordre | ◐ | C | un seul format (`syntaxe_produit`) |
| E-25-059 | Garder préfixe, compteur, lettres | manuels gardés | ◐ | C | `conserver_manuels`, `exclure_lettres` ; pas « garder le compteur » |
| E-25-060 | Chiffres, remplissage, sous-compteur, alphanumérique | chiffres ✅ | ◐ | C | cf. E-25-041 |
| E-25-063 | Objets touchés par la numérotation | appareils, borniers, fiches, câbles | ◐ | C | vues d'ensemble et unifilaire suivent l'appareil ; non vérifié objet par objet |
| E-25-075 | Filtre de la numérotation hors ligne | sélection | ◐ | C | `--pages`, `--appareils`, lettres exclues ; pas de filtre enregistré |
| E-25-066 | Renuméroter les pages | `tableau page numeroter`, Projet › Numéroter les pages… | ✅ | B | relevé au lot B10 : la commande existe depuis E-02-025 (`db/depot_pages.numeroter_pages`, aperçu, structure, pages choisies) ; suite confiée au lot B9 |

## Présents (✅)

- E-25-002 : numéros saisis à la main et automatiques mêlés (`automatique=False` jamais touché)
- E-25-003 : point posé au milieu d'un segment de la connexion (`db/depot_liaisons.py`)
- E-25-005 : point posé à la main appliqué à toute la connexion
- E-25-010 : groupes de formats dans l'ordre, format général en dernier (`GroupeFormat`)
- E-25-013 : portée d'une désignation : connexion, réseau, signal, potentiel
- E-25-016 : extension de réseau (`extension_reseau`)
- E-25-020 : séparateurs (texte littéral du gabarit, `standard/gabarit.py`)
- E-25-023 : écraser les désignations de bornes et d'interruptions (`ecraser_bornes`, `ecraser_interruptions`)
- E-25-027 : réutiliser les désignations existantes (mode `manquants`)
- E-25-031 : repère donné aux appareils nouveaux, copiés, de macros (suivant libre, mode d'insertion)
- E-25-034 : mode d'insertion au collage et aux macros : ne pas modifier, numéroter, marque « ? » (guide 04)
- E-25-036 : numéroter le préfixe s'il existe (`prefixe`)
- E-25-037 : fonctions déjà posées gardent leur repère
- E-25-038 : format du repère (lettre, page, colonne, compteur, séparateurs : `syntaxe_produit`)
- E-25-054 : numérotation hors ligne (`tableau appareil numeroter`, Projet › Numéroter les repères…)
- E-25-055 : portée projet, pages, appareils choisis (`--pages`, `--appareils`)
- E-25-061 : ordre des pages ; appareils seulement implantés pris par leur représentation d'implantation (`depot_reperes.py`)
- E-25-062 : fonctions principales non placées (bornier, fiche) numérotées après les autres, par repère
- E-25-064 : appareils imbriqués : le chemin suit, les subordonnés gardent leur identifiant
- E-25-065 : aperçu du résultat (simulation, guide 04)
- E-25-006, E-25-022, E-25-025, E-25-028, E-25-066 : lot B10 (lignes gardées dans le tableau ci-dessus)

## Hors cible (—)

- E-25-033 : insérer sans repère (écarté par décision : toute fonction appartient à un appareil repéré, `docs/architecture/restes.md` (d))
- E-25-067 à E-25-072 : action `renumber`, classe `Renumber` et ses énumérations, numérotation des fiches, positions de nomenclature et légendes par l'API d'EPLAN (tableau : `tableau appareil numeroter`, `tableau liaisons numeroter`, `tableau bornier numeroter`, API HTTP)
- E-25-076 : membres de `Renumber` (API .NET d'EPLAN)
