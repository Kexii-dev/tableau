# Écarts EPLAN face à tableau : bornes et fiches

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. Relevé de tableau par recherche dans le code et la doc (sans lancer de tests), le 2026-12-08 ; lot B1 (bornes et fiches) le même jour : 14 lignes passées à ✅ (dont E-08-055 et E-08-070, de priorité C, faites avec elles), 5 lignes B reportées (raison dans la ligne) ; lot V5-1 : E-08-007 passée à ✅ ; lot V6-1 : E-08-082, E-08-084 et E-08-107 passées à ✅ ; lot V7-1 : E-08-078 passée à ✅ ; lot « pont d'office » (2026-12-11) : E-08-048 passée à ✅.

## Comptes

| ✅ | ◐ | ❌ | — | ? | Prio A | Prio B | Prio C | Total |
|---|---|---|---|---|---|---|---|---|
| 57 | 31 | 16 | 20 | 0 | 0 | 3 | 44 | 124 |

Priorités (◐ et ❌ seulement) : A = rencontré chaque semaine en schéma ou armoire, son absence gêne nettement ; B = utile, moins fréquent ; C = rare, avancé ou confort.

## Écarts (◐, ❌, ?)

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-08-001 | Borne et bornier indépendants l'un de l'autre | partiel | ◐ | C | bornier sans borne possible ; borne hors d'un bornier écartée par décision (« Borne = appareil séparé », restes.md § d ; modele-de-donnees.md) |
| E-08-002 | Jusqu'à 50 références d'article par borne et par bornier | partiel | ◐ | C | la borne principale porte l'article, la définition de bornier ses accessoires (en-tête de db/depot_borniers.py, db/nomenclature.py) ; plusieurs articles par borne non exposés dans la fenêtre de bornier |
| E-08-008 | Logique des points de connexion (nombre de cibles, ponts admis, type de potentiel, transmission) | partiel | ◐ | B | points logiques du modèle de fonctions ; ni nombre de cibles ni transmission de potentiel paramétrables (db/depot_liaisons.py, en-tête : aucune fonction ne transmet le potentiel) ; reportée (lot B1) : logique des points de connexion paramétrable (nombre de cibles, transmission) — touche le modèle de fonctions |
| E-08-010 | Import et export de borniers | partiel | ◐ | C | seulement l'échange XML du projet entier (db/depot_xml.py) ; rien de propre au bornier |
| E-08-012 | Champs de la définition de bornier | partiel | ◐ | C | repère, structure, article et accessoires, propriétés libres ; pas de formulaires propres ni de tous les champs d'EPLAN |
| E-08-013 | Formulaire de plan propre à un bornier, prioritaire | absent | ❌ | C | un formulaire `plan-bornier` commun (exemples/profil-demo/standard/rapports.yaml) |
| E-08-014 | Cases pour exclure un bornier de certains rapports | absent | ❌ | C | aucune option par bornier |
| E-08-017 | Icône d'état des bornes (placée, modèle pris, modèle libre) | partiel | ◐ | C | colonne « représentée » (exports/contexte.py `represente`) ; pas d'état des modèles de fonctions |
| E-08-019 | Repère du bornier repris à la pose (« -X? ») | partiel | ◐ | C | reprise du repère générique (touche H, inventaire-eplan.md § 4) ; pas de « -X? » au curseur |
| E-08-024 | Dialogue « générer des bornes (appareils) » | partiel | ◐ | C | même fonction réduite que E-08-023 |
| E-08-029 | Côté intérieur / extérieur déduit de la position dans le chemin | partiel | ◐ | B | rang 1 = extérieur, rang 2 = intérieur, quel que soit le dessin (db/depot_borniers.py) ; reportée (lot B1) : côté déduit de la position dans le chemin — demande la géométrie des cibles ; « Permuter » (E-08-028) couvre le besoin |
| E-08-031 | Zones indépendantes d'un bornier | partiel | ◐ | C | chaque borne principale porte son article ; pas de zone couvrant plusieurs bornes |
| E-08-032 | Superposition des modèles de fonctions d'un article de bornier | partiel | ◐ | C | les étages suivent le modèle de l'article de chaque borne ; pas d'article de bornier réparti sur ses bornes |
| E-08-034 | Sélection d'appareil sur des bornes | partiel | ◐ | C | `changer_article_bornes` (article en masse), sans sélection d'appareil par zone |
| E-08-035 à E-08-037 | Position d'appareil, code de tri et règle de tri des bornes | partiel | ◐ | C | ordre explicite (`ordre`, ↑ ↓, renuméroter) ; pas de position d'appareil ni de code de tri séparés |
| E-08-041 | Réunir des bornes marquées en borne à étages | absent | ❌ | C | les étages viennent de l'article seulement |
| E-08-042 | Définir une borne à étages à la main | partiel | ◐ | C | niveau réglable par l'article ; pas de saisie libre niveau / position / code de tri |
| E-08-044 | Bornes de potentiel (étages reliés) | partiel | ◐ | C | ponts seulement au même niveau (inventaire-eplan.md § 6) ; pas de liaison interne entre étages |
| E-08-045 | Borne à nombre variable de points | partiel | ◐ | C | points tirés du modèle de l'article, désignations saisies d'un bloc ; pas de définition « borne variable » |
| E-08-048 | Pont créé d'office entre deux bornes voisines reliées sur le schéma | oui | ✅ | B | lot « pont d'office » (2026-12-11, décisions de David) : une liaison du schéma entre deux bornes d'un même bornier, au même niveau, devient d'office un pont à étrier (voisines dans la rangée, sans accessoire intercalé, toutes deux aptes), un pont câblé (sinon) ou une liaison directe sans fil (deux étages PE/PEN), règle d'EPLAN (`appliquer_ponts_d_office`, db/depot_borniers.py, appelée par `calculer_schema` après les câbles) ; capacité « pont à étrier » (`apte_pont_etrier`) : propriété `pont_etrier` de la borne, sinon attribut `pont_etrier` de l'article, sinon vraie hors borne de terre ; rien n'est stocké, la règle est rejouée à chaque calcul : projets existants convertis sans migration, conversion idempotente (base de démo : aucune liaison concernée) ; plan de bornier (ponts « d'office », pas de cible), liste de liaisons (type `pont`/`directe`, champ `pont`), pas d'étiquette ni de fil routé, numérotation selon `exclure_types`, API et `liaisons lister` ; une liaison portée par un câble ou une barre de phase reste une liaison ; exception « garder un fil » (décision de David, 2026-12-11) : propriété `garder_fil` du point de définition de liaison (migration 0092, posée comme `inverse` sur un tronçon propre, `depot_liaisons.garder_fil`), la connexion reste une liaison à câbler ; éditeur (menu contextuel du fil, de la ligne, du point de définition, navigateur des connexions), API `POST /projets/{id}/connexions/garder-fil`, CLI `liaisons garder-fil`, XML `garder-fil`, macros, instantané |
| E-08-049 | Option « pont à étrier » par borne (automatique, manuel…) | absent | ❌ | C | aucune |
| E-08-050 | Règles des ponts à étrier automatiques | absent | ❌ | C | aucune génération automatique de ponts |
| E-08-052 | Quatre façons de créer un pont | partiel | ◐ | C | fenêtre de bornier, CLI, API ; pas depuis le navigateur des connexions |
| E-08-054 | Emplacements de pont 1 à 5 | absent | ❌ | C | aucun |
| E-08-057 | Bornes réparties (points d'une borne montrés à plusieurs endroits) | partiel | ◐ | B | borne auxiliaire = autre partie du même étage dessinée par un autre symbole (en-tête de db/depot_borniers.py) ; pas la notion complète ; reportée (lot B1) : bornes réparties complètes — notion large (E-08-058 à E-08-065) |
| E-08-058 | Règle d'appartenance des pièces d'une borne répartie | partiel | ◐ | C | même désignation et niveau ; pas de règle par définition de fonction |
| E-08-059 | Copier, coller, édition globale des pièces | partiel | ◐ | C | données portées par la fonction, donc communes ; collage numéroté (mode d'insertion) |
| E-08-060 à E-08-062 | Insertion et réglages de projet des bornes réparties | absent | ❌ | C | aucun réglage dédié |
| E-08-063 | Ponts générés entre pièces d'un bornier | absent | ❌ | C | aucun |
| E-08-064 | Renvoi entre pièces d'une borne répartie | partiel | ◐ | C | renvois croisés génériques entre représentations ; pas de propriété dédiée |
| E-08-065 | Optimiser les bornes réparties | absent | ❌ | C | aucun |
| E-08-068 | Règles des accessoires non alignables | partiel | ◐ | C | accessoires de l'article comptés en nomenclature (db/nomenclature.py) |
| E-08-073 | Commandes du navigateur de borniers | partiel | ◐ | C | nouveau, + bornes, ouvrir, supprimer ; pas de générer définition, affecter |
| E-08-075 | Groupes de colonnes de l'éditeur | partiel | ◐ | C | colonnes fixes (article, côtés, potentiel, ponts, réserve, texte) |
| E-08-076 | Schémas de colonnes | partiel | ◐ | C | colonnes au choix dans la vue liste des navigateurs, pas dans la fenêtre de bornier |
| E-08-077 | Vue orientée points de connexion | absent | ❌ | C | aucune |
| E-08-078 | « Contrôler le bornier » | lot V7-1 | ✅ | C | contrôle du projet limité aux constats du bornier et de ses bornes (`controler_projet(appareils=…)`) : bouton « Contrôler le bornier » de la fenêtre de bornier (les messages s'affichent dans le panneau des contrôles, portée « -X1 », pas dans des colonnes de la fenêtre) et clic droit du navigateur, `GET …/controles?appareil=`, `tableau bornier controler`, `projet controler --appareil` ; les modifications sont déjà enregistrées, pas de confirmation d'enregistrement |
| E-08-079 | Hauteur des lignes de l'éditeur | absent | ❌ | C | confort d'affichage absent |
| E-08-083 | Ordre « scinder puis trier » | absent | ❌ | C | dépend de E-08-082 |
| E-08-089 | Sortie par point de connexion dans les plans | partiel | ◐ | C | colonnes extérieur / intérieur par étage (exports/contexte.py) |
| E-08-090 | Ponts à étrier dans les plans par point | partiel | ◐ | C | colonne `ponts` (type et borne visée) |
| E-08-091 | Point de connexion direct | absent | ❌ | C | aucun |
| E-08-100 | Renvoi vers la contrepartie de la fiche | partiel | ◐ | C | appariement montré au plan de fiche (« -X2 = -X3 ») ; pas de propriété de renvoi affichée |
| E-08-103 | Onglet de la définition de fiche | partiel | ◐ | C | formulaire de plan propre à la fiche absent |
| E-08-108 | Numéroter les broches | absent | ❌ | C | seul `numeroter_bornes` existe (db/depot_borniers.py) |

## Présents (✅)

- E-08-082 : Trier les bornes (critères) (lot V6-1 : `trier_bornes` : numérique (désignations à chiffre en tête remises en ordre à leurs places), alphanumérique, selon la page (ordre de lecture, non placées d'abord) ; bornes cochées triées entre leurs places ; borne à étages d'un bloc ; bouton « Trier… » et clic droit de la fenêtre de bornier, `POST /appareils/{id}/bornes/trier`, `tableau bornier trier`. Non repris : tri par câbles extérieurs et par ponts ; « supprimer le tri » sans objet (pas de position d'appareil ni de code de tri, E-08-035))
- E-08-084 : Déplacer avec un écart (lot V6-1 : `decaler_bornes` : la partie numérique finale de la première borne choisie et de toutes les suivantes avance ou recule de l'écart (`X07` → `X09`, zéros gardés), refus si négative ou déjà portée ; bouton « Décaler… » et clic droit, `POST /appareils/{id}/bornes/decaler`, `tableau bornier decaler`)
- E-08-107 : Trier les broches (lot V6-1 : `trier_broches` (mêmes critères que les bornes) et `deplacer_broche` (rang donné) ; bouton « Trier… » de la fenêtre de fiche, `POST /appareils/{id}/broches/trier`, `POST /broches/{id}/deplacer`, `tableau fiche trier`, `tableau fiche deplacer` ; pas de flèches ni de glisser-déposer dans la fenêtre de fiche)
- E-08-006 : Catégorie de borne (passage, sectionnable, diode…) lue par les rapports (propriété `categorie` des étages (passage, sectionnable, commutation, diode, fusible, terre, neutre, potentiel, capteur), tirée de l'article sinon saisie ; colonne de l'éditeur, champ `categorie` des collections `bornes`/`rangee`, comptes de `borniers` (db/depot_borniers.py `categorie_de`))
- E-08-007 : Type de potentiel par borne et par étage (lot V5-1 : `type_potentiel` par étage, défaut tiré de la catégorie, type commun ou « indéfini », rôle donné au potentiel sans rôle, contrôle `borne.type_potentiel` (db/depot_borniers.py))
- E-08-023 : Créer plusieurs bornes d'après un motif de numérotation (« + bornes » avec un motif (`L1;L2;N;PE`, `1-12`, `A1-A8`) : une borne par désignation (`ajouter_bornes(motif=)`, `--motif`, champ de l'éditeur))
- E-08-028 : Permuter côté intérieur et côté extérieur (`permuter_cotes` (propriété `cotes_permutes`), `tableau bornier permuter`, bouton et clic droit de la fenêtre de bornier)
- E-08-046 : Cinq types de ponts (général, fil, enfichable, à étrier, commutable) (`TYPES_PONT` = enfichable, à vis (à étrier), fil, général, commutable (migration 0060))
- E-08-051 : Contrôle de faisabilité d'un pont (pont enfichable, à vis ou commutable refusé sur une borne de terre ou par-dessus un accessoire alignable ; entre borniers, entre niveaux déjà refusé)
- E-08-055 : Pont commutable (ouvert / fermé) (pont `commutable`, ouvert ou fermé (`commuter_pont`) ; un seul état pour les deux côtés)
- E-08-056 : Borne sectionnable, verrou de commutation, « borne ouverte » (catégorie `sectionnable` ; `ouverte` coupe la liaison interne de la borne (le potentiel ne passe plus) ; `verrou` interdit de l'ouvrir ou de la fermer (édition en masse, CLI, clic droit « Borne ouverte »))
- E-08-067 : Accessoires non alignables et alignables (non alignables : articles de la définition de bornier et de la borne ; alignables : propriété `accessoires` de la borne principale, avant ou après elle)
- E-08-069 : Accessoires alignables (plaque d'extrémité, butée, cloison) dans la rangée (article de catégorie `accessoire/…` ou attribut `alignable` ; dans la rangée (`rangee`), nomenclature, éditeur de bornier (lignes grisées))
- E-08-070 : Lignes de rapport pour les accessoires alignables (collection `rangee` : une ligne par accessoire (le plan de bornes de démonstration l'utilise))
- E-08-071 : Ajouter, déplacer, détacher des accessoires dans l'éditeur de bornier (ajouter à plusieurs bornes, attacher à une autre borne (détacher-rattacher), retirer ; bloc borne + accessoires déplacé ensemble ; CLI, API, éditeur)
- E-08-086 : Schémas de numérotation des bornes et broches (`numeroter_bornes` : préfixe, pas, réserves et bornes de terre gardées, schéma = table de désignations remises dans l'ordre, bornes choisies ; broches : pas de numérotation (E-08-108))
- E-08-088 : Rapports : plan de bornes, plan de raccordement, plan de rangée, vue d'ensemble des borniers (`plan-bornier` (source `rangee`) et `vue-borniers` (collection `borniers`) ; plans de raccordement et de rangée graphiques : formulaires à dessiner, données disponibles)
- E-08-092 : Adresse automate derrière une borne ou une broche dans les plans (`adresse_automate` des bornes : saisie, sinon recherche côté intérieur puis extérieur, puis sur le potentiel (au-delà des bornes, fiches et ponts) ; colonne de l'éditeur et du plan ; broches : non)
- E-08-004 : Une seule représentation par type de représentation (contrôle « deux représentations principales » (inventaire-eplan.md § 4))
- E-08-005 : Bornes externes et leurs renvois (type « externe » des fonctions, `tableau appareil externe` (inventaire-eplan.md § 7))
- E-08-009 : Désignation de borne et texte tourné (`affichage.bornes` (texte vertical), « Disposition des textes… » (guide 06))
- E-08-011 : Définition de bornier comme objet (fonction `definition_bornier` (db/depot_borniers.py))
- E-08-018 : Poser un symbole de borne et saisir son repère (guide 06, navigateur d'appareils)
- E-08-020 : Poser les bornes comme appareils depuis l'article (« + bornes » avec article et nombre ; étages tirés de l'article (guide 06))
- E-08-021 : Poser une définition de bornier sur la page (symbole `definition_bornier` (exemples/profil-demo/bibliotheque/symboles.yaml))
- E-08-022 : Créer bornier ou borne vide depuis le navigateur (Insertion › Nouvel appareil…, « + bornes » (guide 06))
- E-08-025 : Supprimer et placer depuis le navigateur (« Supprimer la borne… », glisser-déposer d'une fonction non placée (guide 06, inventaire-eplan.md § 4))
- E-08-026 : Onglet de la borne (repère, désignation, description, points) (« Propriétés des bornes cochées », désignations de tous les points (inventaire-eplan.md § 6))
- E-08-030 : Bornes principales et auxiliaires (`definir_borne_principale`, contrôles `borne.*` (db/depot_borniers.py))
- E-08-033 : Article sur la borne principale pour l'implantation (la borne principale compte dans l'implantation (en-tête de db/depot_borniers.py))
- E-08-038 : Borne à étages (`niveau`, étages qui se suivent (db/depot_borniers.py `bornes_du_bornier`))
- E-08-039 : Règle d'appartenance à une borne à étages (même désignation, fonctions consécutives (`bornes_du_bornier`))
- E-08-040 : Étage principal en bas ou en haut (changement de la borne principale (`tableau bornier principale`, bouton ★))
- E-08-043 : Même désignation sur plusieurs étages (les étages partagent la désignation (`bornes_du_bornier`))
- E-08-047 : Ponts montrés dans l'éditeur de bornier (« Pont ↓ », ponts dessinés et renvoyés entre pages (inventaire-eplan.md § 6))
- E-08-053 : Ponts manuels entre bornes marquées (`ajouter_pont`, `supprimer_pont` (db/depot_borniers.py))
- E-08-072 : Navigateur de borniers (vue liste (colonnes, tri, filtre) (inventaire-eplan.md § 6))
- E-08-074 : Fenêtre « Éditer le bornier » (fenêtre de bornier (guide 06))
- E-08-080 : Aller du bornier au graphique (navigateur : pages où la fonction est posée, clic pour y aller (inventaire-eplan.md § 4))
- E-08-081 : Déplacer des bornes choisies (↑ ↓, `deplacer_borne` (db/depot_borniers.py))
- E-08-085 : Numéroter bornes (`numeroter_bornes` (début, réserves gardées))
- E-08-087 : Numérotation en ligne des copies (mode d'insertion au collage (inventaire-eplan.md § 4))
- E-08-093 : Fiche, coupleur, embase (`definition_fiche`, broches mâle / femelle / paire (db/depot_fiches.py))
- E-08-094 : Capacités des fiches (broches mâles et femelles libres) (inventaire-eplan.md § 4)
- E-08-095 : Définition de fiche mâle + femelle, mâle seule, femelle seule (types de broches, appariement (db/depot_fiches.py))
- E-08-096 : Paire mâle-femelle en une fonction (`broche_paire`)
- E-08-097 : Paire en deux fonctions (`apparier_fiches`)
- E-08-098 : Repères différents des deux côtés (fiches de plusieurs appareils, appariement (inventaire-eplan.md § 4))
- E-08-099 : Articles sur la fiche (`definition_fiche` porte l'article)
- E-08-101 : Créer fiches et broches depuis le navigateur (« + broches », navigateur de fiches (guide 06))
- E-08-102 : Poser broches et définitions de fiche (symbole `definition_fiche` (symboles.yaml))
- E-08-104 : Onglet de broche (fenêtre de fiche (guide 06))
- E-08-105 : Navigateur de fiches (guide 06)
- E-08-106 : Fenêtre « Éditer la fiche » (fenêtre de fiche (guide 06))
- E-08-109 : Contrôles des fiches (`controler_appariement`, `controler_broches` (db/depot_fiches.py))

## Hors cible (—)

- E-08-003 : Au plus 32 cibles (fils et ponts) par borne (limite interne d'EPLAN ; tableau n'impose pas de plafond)
- E-08-015 : « Ne pas utiliser de bornes principales » (option de compatibilité avec l'ancien modèle ; tableau a toujours une borne principale)
- E-08-016 : Bornier décrit par une définition d'appareil (compatibilité) (ancien mode d'EPLAN, sans intérêt pour un programme neuf)
- E-08-027 : Onglet « Connexions » des projets 2026 et antérieurs (onglet hérité d'anciennes versions d'EPLAN)
- E-08-066 : Optimisation par l'API .NET (API propriétaire ; tableau a son API HTTP)
- E-08-110 à E-08-124 : Classes, services et numéros de propriété de l'API .NET (bornes, fiches) (API propriétaire d'EPLAN ; tableau expose son API HTTP et sa CLI)
