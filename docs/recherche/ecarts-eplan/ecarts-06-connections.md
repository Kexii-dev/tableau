# Écarts EPLAN : liaisons (06-connections)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. Vérifié dans tableau le 2026-12-08 par lecture du code et de la doc (aucun test ni serveur lancé). Lot « point de coupure, échanger source et cible » du 2026-12-11 : E-06-003 et E-06-008 passées à ✅, tests à l'appui (`tests/test_liaisons_coupure.py`, `tests/test_liaisons_echanger.py`).

Remarque de fond : les connexions de tableau sont **recalculées à chaque écriture** depuis le graphique (`src/tableau/schemas/graphe.py`, `db/depot_schemas.py`) : autoconnexion, angles, T avec ordre des cibles, double dérivation, interruptions, lignes de liaison dessinées, points de définition de liaison et de potentiel. Le cœur du câblage quotidien est donc là. Manquent surtout les objets « logiques » d'EPLAN sans dessin (connexion non placée, point de définition de réseau, chaînage), le navigateur des connexions dans l'éditeur et le navigateur des interruptions. Une seule fonction porte toutes ses représentations : les lignes de synchronisation entre types de représentation sont sans objet.

## Comptes

| ✅ | ◐ | ❌ | — | ? | Total |
|---|---|---|---|---|---|
| 32 | 25 | 23 | 22 | 1 | 103 |

| Prio A | Prio B | Prio C |
|---|---|---|
| 0 | 0 | 51 |

## Écarts (◐, ❌, ?)

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-06-003 | Point de coupure (interrompre l'autoconnexion sans dessin) | point de coupure | ✅ | B | `PointCoupure` (migration 0090) : posé sur une liaison de l'autoconnecting, entre ses deux points, il la retire du graphe (`autoconnexion.relier(…, coupures)`) et l'autoconnecting ne la refait plus ; sans point de connexion, rien à l'impression (croix en pointillé à l'écran seulement) ; Insertion › Point de coupure (<kbd>Ctrl+B</kbd> : les nouveaux raccourcis prennent Ctrl), sélection, déplacement le long de la liaison, copier-coller, annuler, macros (`coupures`), XML (`<coupure>`), instantané ; `POST /pages/{id}/coupures`, `tableau liaisons couper [--retirer]`. Choix : une ligne de liaison dessinée n'est pas coupée (EPLAN ne parle que de l'autoconnecting) ; posé sur un bout de liaison ou hors d'une liaison : refusé ; un point de coupure resté seul après le déplacement ou la suppression d'un symbole reste en place, signalé par l'avertissement `liaison.coupure_orpheline` (page, position ; rien n'est supprimé) ; les repères d'alignement de l'éditeur (`aimant_schema.js`) appliquent la même règle que `relier` : une liaison coupée n'est pas annoncée en vert (2026-12-11) |
| E-06-005 | Source et cible selon l'ordre de tri des repères | ordre de lecture | ◐ | C | le départ est le premier bout dans l'ordre de lecture (`depot_liaisons.py`, en-tête) ; pas de règle par tri des repères |
| E-06-007 | Source / cible imposée par la logique du point | non | ❌ | C | |
| E-06-008 | Échanger source et cible | commande sur une connexion | ✅ | B | `DefinitionLiaison.inverse` (migration 0091, CONNECTION_SWAP_SRC_DEST d'EPLAN) : appliqué après les autres règles de sens (`calculer_schema`) ; `depot_liaisons.echanger_source_cible` pose le sens sur un point manuel d'un tronçon propre (créé au tiers du tronçon s'il n'y en a pas), le retire au second échange ; suivent : tracé routé imposé ou dessiné (`TraceRoutage` : clé `vers|de`, passages, points, porteurs et alignement des bouts inversés), texte des affectations de conducteurs, liste de liaisons, navigateur, XML (`inverse`), macros, instantané ; clic droit sur un fil, une ligne de liaison, un point de définition ou dans le navigateur des connexions (plusieurs), `POST /projets/{id}/connexions/echanger`, `tableau liaisons echanger`. Choix : tronçon partagé (dérivation) seul : refusé (le sens s'y appliquerait à toutes les connexions) ; pont et barre de phase : refusés. Non fait : propriétés par bout d'EPLAN absentes de tableau (embouts, longueurs de dénudage par côté) ; le routage calculé (`RoutageLieu`) est simplement périmé et se relance |
| E-06-009 | Genre de connexion (câble, fil, pont, pont de selle, barre) | liaison, pont, barre, conducteur de câble | ◐ | C | `exclure_types: liaison, pont, barre` ; genre `barre` : connexion portée par une barre de phase (lot jeux de barres, 10/12 : `Connexion.type`, `barre`, hors routage, numérotation et étiquettes) ; reste : pas de pont de selle |
| E-06-010 | Type de gestion (placée, non placée, réseau, pont…) | placée seulement | ◐ | C | cf. E-06-018, E-06-067 |
| E-06-011 | Réglages généraux des connexions | partiel | ◐ | C | `liaisons` du standard (numérotation, représentation des nœuds) ; pas les sept options d'EPLAN |
| E-06-098 | Définir une connexion du général au précis | graphique seulement | ◐ | C | pas de connexion logique sans dessin |
| E-06-014 | Navigateur des connexions (arbre et liste) | navigateur de l'éditeur (liste) | ◐ | C | lot B10 : Fenêtre › Navigateurs › Navigateur des connexions (vue liste : numéro, de, vers, potentiel, couleur, section, type, câble, points de définition, pages ; filtre, tri, colonnes ; clic : aller au graphique) ; `GET /projets/{id}/connexions` (`pages`, `cible`, `definitions`), `tableau liaisons lister` ; lot V5-3 : **vue arbre** (boutons Arbre / Liste) par structure puis par appareil, chaque connexion sous sa source et sous sa cible, même filtre, clic, double-clic et menu que la liste (`depot_liaisons.arbre_connexions`, `GET /projets/{id}/connexions/arbre`, `de_appareil` / `vers_appareil` de la liste, `tableau liaisons lister --arbre`) ; reste : connexions non placées (E-06-018), routage depuis le navigateur |
| E-06-015 | Modifier les propriétés des connexions dans le navigateur | navigateur des connexions | ✅ | B | lot B10 : numéro, couleur, section, type de conducteur écrits sur tous les points de définition de la connexion, un point posé sur son premier tronçon propre s'il n'y en a pas ; plusieurs connexions à la fois ; numéro saisi : point devenu manuel (`depot_liaisons.modifier_connexion`, `PATCH /projets/{id}/connexions`, `tableau liaisons modifier`) ; l'onglet graphique (calque, trait) relève de E-06-036 |
| E-06-016 | Prochaine désignation libre d'une connexion | non | ❌ | C | |
| E-06-017 | Report d'une désignation changée à la main | non | ❌ | C | |
| E-06-018 | Connexion non placée | non | ❌ | C | |
| E-06-019 | Utiliser une connexion existante | non | ❌ | C | |
| E-06-020 | Placer une connexion sur un point de définition | non | ❌ | C | |
| E-06-024 | Points posés d'office quand on modifie dans le navigateur | à la numérotation seulement | ◐ | C | la numérotation pose des points automatiques |
| E-06-025 | « Données valables » d'un point (tout, sans désignation, désignation seule) | non | ❌ | C | |
| E-06-026 | Champs du point de définition | numéro, couleur, section, type, paire, externe | ◐ | C | `DefinitionLiaison` ; pas de description ni de longueur ; câble via la définition de câble |
| E-06-027 | Masquer des propriétés, agencements | non | ❌ | C | |
| E-06-028 | Connexion coupée par un composant : les données restent du côté du point | ? | ? | C | comportement non décrit dans la doc ; à vérifier dans l'éditeur |
| E-06-029 | Symboles par défaut des points de définition | non | ❌ | C | |
| E-06-032 | Valeurs par défaut par métier | électrique seulement | ◐ | C | règles de conducteurs du standard ; métiers fluides hors périmètre |
| E-06-033 | Liste des propriétés d'une connexion | partielle | ◐ | C | cf. E-06-026 |
| E-06-034 | Unités de longueur et de section | mm, mm², m | ❌ | C | unités fixes |
| E-06-036 | Graphique de la connexion (calque, trait) | non | ❌ | C | pas de calques ni de style de trait par connexion |
| E-06-037 | Type de représentation d'une connexion | externe seulement | ◐ | C | `DefinitionLiaison.externe` |
| E-06-042 | Symbole de pont (pontage par symbole de liaison) | ponts de bornier | ◐ | C | ponts entre bornes (`tableau bornier pont`) ; pas de symbole de pont posé sur le dessin |
| E-06-046 | Symboles dynamiques (diagonale…) | lignes obliques | ◐ | C | lignes de liaison obliques et coudées (`tableau liaisons dessiner`) ; pas les autres sortes |
| E-06-047 | Points de connexion de barre | points d'un même point logique reliés en interne | ◐ | C | le moteur relie en interne les points d'une fonction qui partagent un point logique (`depot_schemas.py`, groupes par `point_logique`) : une barre se décrit ainsi ; manque : la définition de fonction « point de connexion de barre », son symbole et un exemple au profil de démonstration (non livrés au lot jeux de barres, 10/12) ; les barres de phase (E-16-162) réunissent, elles, des points d'appareils existants |
| E-06-048 | Épissures et connecteurs de ligne | non | ❌ | C | |
| E-06-049 | Transformateur de courant à traversée | modélisable | ◐ | C | deux points d'un même point logique sont reliés dans l'appareil ; pas de type de point « traversée » |
| E-06-052 | Renvois d'interruption en étoile ou par paires | chaîne, étoile | ✅ | B | lot B9, voir [ecarts-07](ecarts-07-cross-references.md) E-07-017 (étoile) et E-07-018 (chaîne) ; le navigateur des interruptions (lot B10, E-06-054) montre ces renvois |
| E-06-053 | Code de tri des interruptions | non | ❌ | C | |
| E-06-054 | Navigateur des interruptions | navigateur de l'éditeur | ✅ | B | lot B10 : Fenêtre › Navigateurs › Navigateur des interruptions (nom, page, potentiel, nombre, renvois ; sans vis-à-vis souligné ; clic : l'interruption sélectionnée ; renommer toutes celles d'un nom en une opération) ; `GET /projets/{id}/interruptions`, `tableau liaisons interruptions` ; ni affectation à un composant ni code de tri (E-06-053) |
| E-06-055 | Position par défaut de la description de l'interruption | non | ❌ | C | |
| E-06-056 | Réglages « smart connect » : symbole d'interruption par métier | non | ❌ | C | |
| E-06-057 | Point de faisceau | non | ❌ | C | cf. ecarts-05, faisceaux |
| E-06-099 | Fenêtre « placer une interruption existante » | Liste des noms à la pose et au renommage | ✅ | - | lot V6-3 : `suggestionsInterruption` de `editeur.js` : interruptions sans vis-à-vis (avec leur page), autres interruptions, potentiels ; pas de reprise des propriétés d'une interruption choisie |
| E-06-058 | Potentiel et signal distincts | signal = potentiel | ◐ | C | aucun nom de signal (`depot_liaisons.py`, portée `signal`) |
| E-06-059 | Données d'un potentiel (nom, signal, type, valeur, fréquence…) | nom, nature, rôle, tension, couleur, section | ◐ | C | pas de nom de signal, de fréquence, de contre-potentiels |
| E-06-060 | Point de définition et point de connexion de potentiel | définition seulement | ◐ | C | pas de symbole « source de potentiel » distinct |
| E-06-061 | Onglet définition de potentiel | Noms de potentiel du projet proposés | ✅ | - | lot V6-3 : `nomsPotentiels` de `editeur.js` dans la fenêtre de la touche P et le navigateur des potentiels |
| E-06-064 | Navigateur des potentiels, signaux, réseaux | potentiels ✅ | ◐ | C | ni signaux ni réseaux |
| E-06-067 | Réseau et connexion par réseau | portée de numérotation | ◐ | C | réseau calculé pour la numérotation (`reseau`) ; pas d'objet réseau |
| E-06-068 | Fonctions qui prolongent ou isolent un réseau | extension de réseau | ◐ | C | `extension_reseau` (bornes, fiches, définitions) |
| E-06-069 | Point de définition de réseau | non | ❌ | C | |
| E-06-070 | Onglet définition de réseau | non | ❌ | C | |
| E-06-071 | Onglet connexions du réseau | non | ❌ | C | |
| E-06-072 | Chaînages (daisy chains) | non | ❌ | C | |
| E-06-073 | Ordre des cibles d'un réseau | au nœud | ◐ | C | ordre choisi sur un T (`cibles`) ; pas d'ordre logique sans dessin |
| E-06-074 | Règles de maintien des réseaux | non | ❌ | C | |
| E-06-103 | Rapports et indices des connexions de réseau | non | ❌ | C | |
| E-06-075 | Synchronisation et correction (fonctions principales en double…) | contrôle | ◐ | C | deux représentations principales signalées (inventaire § 4) ; pas de correction automatique |
| E-06-076 | Faire d'une fonction auxiliaire la principale | bornes seulement | ◐ | C | `tableau bornier principale` ; pas pour un appareil général |
| E-06-077 | Corriger les fonctions principales en trop | non | ◐ | C | signalées, non corrigées |
| E-06-085 | Fenêtres « placer » / « insérer un appareil » | partiel | ◐ | C | sélection de symboles à la pose ; pas d'options de placement |

## Présents (✅)

- E-06-001 : connexion engendrée entre deux points, sur plusieurs pages (`graphe.py`)
- E-06-002 : autoconnexion (guide 05)
- E-06-004 : les liaisons suivent un symbole déplacé (recalcul, lignes de liaison qui suivent leur point)
- E-06-006 : source et cible d'après la position graphique (ordre de lecture)
- E-06-012 : connexions à jour (recalculées à chaque écriture, pas de mise à jour manuelle)
- E-06-013 : connexion perdue quand un point n'a plus de vis-à-vis ; les points de définition restent
- E-06-021 : point de définition de liaison (touche L)
- E-06-022 : plusieurs points sur une connexion, contradictions signalées (constats de définitions contradictoires)
- E-06-023 : poser un point de définition (Insertion › Définition de liaison)
- E-06-031 : héritage des propriétés (règles de conducteurs du standard → potentiel → point de définition)
- E-06-035 : couleurs IEC 60757 traduisibles (`Couleur.base_iec60757`, `standard/schema.py`)
- E-06-038 : câble porté par la connexion (affectation des conducteurs, `tableau cable affecter`)
- E-06-039 : recherche des cibles à travers angles, T, doubles dérivations
- E-06-040 : dérivation en T, quatre directions, ordre des cibles (touche O, `cibles`)
- E-06-041 : double dérivation (touche X)
- E-06-043 : angles (touche A)
- E-06-044 : T en point ou avec indication des cibles (`liaisons.noeuds`, touche D)
- E-06-045 : insérer et changer les symboles de liaison
- E-06-050 : interruption reliée par son nom, qui peut être le potentiel
- E-06-051 : insérer et renommer une interruption (touche I)
- E-06-062 : incohérence de type de potentiel signalée (constats « potentiels contradictoires »)
- E-06-063 : propriétés de connexion tirées du potentiel (couleur, section)
- E-06-065 : surligner un potentiel (« Surligner le potentiel », guide 05)
- E-06-066 : contrôle des potentiels (constats)
- E-06-084 : lignes d'autoconnexion seulement entre points face à face
- E-06-015, E-06-054 : propriétés modifiées dans le navigateur des connexions, navigateur des interruptions (lot B10) ; E-06-052 : renvois en chaîne et en étoile (lot B9) ; lignes gardées dans le tableau ci-dessus

## Hors cible (—)

- E-06-078, E-06-079 : synchroniser fonctions et connexions entre types de représentation (sans objet : une fonction unique porte toutes ses représentations)
- E-06-030 : `ConnectionService` (API .NET d'EPLAN)
- E-06-080 à E-06-083 : classes `Connection`, potentiel / réseau, énumérations des points, actions (API .NET d'EPLAN)
- E-06-086 à E-06-097 : modèle de points de topologie, `Pin`, `PinBase`, énumérations, `DaisyChain`, `MergedConnection`, filtres, `PipingDefinition`, exceptions, tableau d'exemple de l'héritage (API .NET d'EPLAN ; tuyauterie hors périmètre)
- E-06-100 à E-06-102 : `Pin`, `ConnectionDefinitionPoint`, groupes de propriétés (API .NET d'EPLAN)
