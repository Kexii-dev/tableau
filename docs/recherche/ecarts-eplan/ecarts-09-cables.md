# Écarts EPLAN face à tableau : câbles, blindages, faisceaux et topologie

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. Relevé de tableau par recherche dans le code et la doc (sans lancer de tests), le 2026-12-08 ; lot B6 (câbles automatiques, section alternative) le 2026-12-09 ; lot V5-1 : E-09-011 passée à ✅ (point de définition de liaison) ; lot topologie entre armoires le 2026-12-10 : E-09-058, 060 à 066, 069, 071, 072, 078, 079 et 105 passées à ✅.

## Comptes

| ✅ | ◐ | ❌ | — | ? | Prio A | Prio B | Prio C | Total |
|---|---|---|---|---|---|---|---|---|
| 48 | 20 | 22 | 22 | 1 | 0 | 1 | 41 | 113 |

Priorités (◐ et ❌ seulement) : A = rencontré chaque semaine en schéma ou armoire, son absence gêne nettement ; B = utile, moins fréquent ; C = rare, avancé ou confort.

## Écarts (◐, ❌, ?)

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-09-005 | Câble sur une liaison unifilaire | non vérifié | ? |  | pages unifilaires faites ; trait de câble sur une liaison unifilaire non vérifié dans le code |
| E-09-007 | Câbles hybrides (fibre, tube) | absent | ❌ | C | conducteurs électriques seulement |
| E-09-009 | Calque, visibilité et renvois des traits de câble | partiel | ◐ | C | calque `CABLES` en DXF ; pas de masquage ni de renvoi entre traits |
| E-09-013 | Schéma d'affectation de câbles standards | absent | ❌ | C | aucun |
| E-09-104 | Articles de câble gardés dans le projet | partiel | ◐ | C | articles lus dans le profil ; le projet les cite par clé |
| E-09-018 | Blindage lors de la génération automatique | absent | ❌ | C | dépend de E-09-025 |
| E-09-024 | Raccorder un câble entre deux borniers partiellement câblé | absent | ❌ | C | aucun |
| E-09-026 à E-09-030 | Règles, réglages, suppression et conversion des câbles automatiques | partiel | ◐ | C | lot B6 : connexions retenues par changement de lieu de montage (pas de propriété « point de connexion de câble »), regroupement entre mêmes appareils, compléter les existants, suppression des câbles automatiques, conversion en manuel ; manque : schéma de réglages, propriétés sur le trait, points de définition de câble, marque sur un trait ajouté à un câble manuel |
| E-09-033 | Format du repère de câble par source et cible | absent | ❌ | B | repère selon la syntaxe du standard seulement ; **reportée (lot B6)** : un repère `-W=A1+O1-X1/=A1+O1-M1` sort de la syntaxe de repère du standard (structure + identifiant lu par `reperage.lire`, unicité, numérotation) ; décision à prendre sur le modèle du repère (sous-câbles, crochets) et métier (BKW numérote les câbles W1, W2…) |
| E-09-034 | Ordre de numérotation des câbles | partiel | ◐ | C | ordre page / structure / lecture du standard |
| E-09-036 | Choix automatique de l'article de câble | partiel | ◐ | C | lot B6, dans la génération : le plus petit article de câble du profil qui a assez de conducteurs (PE, section) ; manque : tension, conducteurs de réserve, commande séparée sur des câbles existants |
| E-09-037 | Liste de présélection et conducteurs de réserve | absent | ❌ | C | aucune |
| E-09-039 | Règles de source et cible par identifiant | partiel | ◐ | C | non comparées une à une avec la règle d'EPLAN |
| E-09-042 | Câble qui reprend les bouts d'une connexion | partiel | ◐ | C | réglage absent |
| E-09-043 | Ignorer les repères subordonnés des cibles imbriquées | absent | ❌ | C | aucun |
| E-09-044 | Conducteurs de réserve posés sur les bornes libres | absent | ❌ | C | aucun |
| E-09-047 | Recueillir les connexions hors câble entre les mêmes bouts | absent | ❌ | C | aucun |
| E-09-049 | Nombre de conducteurs écrit en expression (3x3, 9PE) | absent | ❌ | C | nombre tiré de l'article |
| E-09-051 | Réglages de projet des câbles | partiel | ◐ | C | PE multiples, ordre par broches ; pas tous les réglages |
| E-09-052 | Symboles des points de définition, couleur de ligne | partiel | ◐ | C | symboles du profil ; pas de choix par onglet |
| E-09-056 | Générer les schémas d'affectation de câbles | absent | ❌ | C | dépend de E-09-013 |
| E-09-057 | Texte de gravure tiré des bouts du câble | partiel | ◐ | C | étiquettes par gabarit (collection `extremites` des liaisons) ; rien de propre aux câbles |
| E-09-059 | Image de fond sous le réseau | partiel | ◐ | C | import DXF sur la page de topologie comme sur toute page (inventaire-eplan.md § 9) ; pas d'image bitmap |
| E-09-067 | Motifs de points de connexion pour le routage | absent | ❌ | C | aucun |
| E-09-068 | Dénivelé entre réseaux | absent | ❌ | C | aucun |
| E-09-070 | Épissures dans la topologie | absent | ❌ | C | aucune |
| E-09-073 | Démarches schéma d'abord / topologie d'abord | partiel | ◐ | C | schéma d'abord : appareils du schéma placés comme cibles, puis Router ; topologie d'abord (câbles préplanifiés dans le réseau avant le schéma) : non |
| E-09-074 | Routage protégé | partiel | ◐ | C | tracé imposé ou figé (`imposer_trace`, db/depot_routage.py) |
| E-09-075 | Réglages de routage du projet | partiel | ◐ | C | `standard/routage.yaml` |
| E-09-076 | Filtre de connexions sur un chemin | absent | ❌ | C | aucun |
| E-09-077 | Changer une route à la main | partiel | ◐ | C | `imposer_trace` |
| E-09-080 | Longueur de commande du matériel de chemin | absent | ❌ | C | aucune |
| E-09-081 | Taux de remplissage | partiel | ◐ | C | goulottes de l'armoire (`implantation.remplissage`, regles.py) ; chemins de topologie : section occupée et taux calculés et montrés (navigateur, collection `chemins_topologie`), sans contrôle au dépassement (EPLAN ne donne pas de limite) |
| E-09-082 | Rapports de topologie | partiel | ◐ | C | collections `fils_routes`, `chemins_topologie`, `routes_topologie` (exports/contexte.py) ; pas de gabarit de rapport livré |
| E-09-084 à E-09-088 | Faisceaux et unités de câble (définitions, articles, navigateur, onglets) | absent | ❌ | C | aucune occurrence (le mot faisceau ne désigne que le routage des câbles dans l'armoire) |

## Présents (✅)

- E-09-001 : Câble bâti sur les connexions (`definition_cable`, conducteurs du modèle (db/depot_cables.py))
- E-09-002 : Connexions à rafraîchir avant les câbles (schéma recalculé à chaque lecture (`calculer_schema`), rien à rafraîchir)
- E-09-003 : Trait de définition de câble, oblique admis (`DefinitionCable` (x1, y1, x2, y2) (inventaire-eplan.md § 7))
- E-09-004 : Connexion rattachée au câble (trait ou point de définition) (trait coupant, affectation à la main connexion → conducteur)
- E-09-006 : Câble prédéfini sans graphisme (Nouvel appareil avec un article de câble, navigateur de câbles (guide 06))
- E-09-008 : Câble montré par plusieurs traits, plusieurs pages (inventaire-eplan.md § 7)
- E-09-010 : Textes du câble et des conducteurs (repère, type, désignation du conducteur sur chaque liaison coupée (inventaire-eplan.md § 7))
- E-09-011 : Section ou diamètre alternatif (AWG à côté des mm²) (câble et conducteur, lot B6 ; point de définition de liaison et connexion, lot V5-1 (colonne `section_alternative`, migration 0074) ; saisie à la main, pas reprise de l'EDZ, comme EPLAN)
- E-09-012 : Câble confectionné (fiches, brochage, « Créer l'article » (inventaire-eplan.md § 7))
- E-09-102 : Câble confectionné comme module d'article (article de câble avec `fiches`, écrit dans le profil)
- E-09-103 : Insérer un article de câble comme appareil (Insertion › Nouvel appareil…)
- E-09-014 : Symbole de blindage et sa portée (`poser_blindage` (db/depot_cables.py))
- E-09-015 : Noms de blindage, blindage réparti (`blindage_par_nom`, `--nom SH1` (inventaire-eplan.md § 7))
- E-09-016 : Blindage sur liaison non blindée, blindage externe (blindage extérieur, type « externe » (inventaire-eplan.md § 7))
- E-09-017 : Blindage dans le modèle de fonctions de l'article (fonction `blindage` du modèle)
- E-09-019 : Définition manuelle d'un câble (outil Câble (W), trait (guide 06))
- E-09-020 : Affecter conducteurs aux connexions à la main (`affecter_conducteur`, « Affecter »)
- E-09-021 : Réaffecter tout (« Affecter » (tout) (guide 06))
- E-09-022 : Affecter en gardant l'existant (« Affecter » (conducteurs libres seulement), rôle et couleur respectés)
- E-09-023 : Choisir un câble, conducteur ou blindage existant (outil Câble depuis le navigateur, `echanger_conducteurs`)
- E-09-025 : Génération automatique des câbles : générer, numéroter, choisir l'article (lot B6, `depot_cables_auto.generer_cables` ; **Projet › Générer les câbles…**, `tableau cable generer`, `POST /projets/{id}/generer-cables` ; connexions qui changent de lieu de montage ou choisies, un câble par paire d'appareils, trait posé et conducteurs affectés)
- E-09-031 : Numéroter les câbles (numérotation des repères, type « câbles » (inventaire-eplan.md § 4))
- E-09-032 : Aperçu du résultat (simulation de la numérotation (aperçu avant application))
- E-09-035 : Choix manuel de l'article de câble (changement d'article (navigateur de câbles))
- E-09-038 : Source et cible du câble (`lire_cable` : `source`, `cible` (db/depot_cables.py))
- E-09-040 : Tri des connexions du câble (ordre `source`, `trait`, `broches` (inventaire-eplan.md § 7))
- E-09-041 : Source et cible d'une connexion dans un câble (plan de câble (collection `conducteurs`))
- E-09-045 : Navigateur de câbles (guide 06, inventaire-eplan.md § 7)
- E-09-046 : Fenêtre « Éditer le câble » (panneau du câble (guide 06))
- E-09-048 : Onglet du câble (repère, type, longueur, section, réglages (guide 06))
- E-09-050 : Appareils raccordés comme source et cible (`appareils_raccordes` (inventaire-eplan.md § 4))
- E-09-053 : Totaliser les longueurs de câble (nomenclature en mètres (db/nomenclature.py))
- E-09-054 : Câbles dans la nomenclature (db/nomenclature.py)
- E-09-055 : Plan de câble et liste de câbles (formulaire `plan-cable`, gabarit `liste-de-cables`)
- E-09-058 : Réseau de chemins sur une page de topologie (page de type `topologie`, à l'échelle ; `ObjetTopologie`, migration 0081, db/depot_topologie.py ; guide 06)
- E-09-060 à E-09-063 : Chemins, points de routage, chemin vers le point le plus proche, points de structure (chemin de routage par ses sommets, point de routage qui coupe un chemin, chemin généré d'une cible vers le point le plus proche au routage, point de routage de structure)
- E-09-064 : Fonctions de topologie (bouts de route) (cible : appareil placé sur la page de topologie ; elle passe avant le point de structure)
- E-09-065 : Insérer des fonctions de topologie (outil Cible, glisser un appareil du navigateur, `tableau topologie cible`)
- E-09-105 : Insérer points et chemins de routage (Insertion › Topologie, barre d'outils de la page, `tableau topologie point`, `chemin`)
- E-09-066 : Navigateur de topologie (Fenêtre › Navigateurs › Navigateur de topologie : réseau, routes, longueurs, remplissage)
- E-09-069 : Type de chemin (tube, goulotte, chemin de câbles) (propriété `type_chemin` du chemin, reportée sur les connexions et câbles routés ; dans l'armoire : goulottes et porteurs)
- E-09-071 : Connexions routées (routage mémorisé `RoutageTopologie` : bouts, chemins parcourus, longueur, statut ; périmé quand le réseau ou le schéma change)
- E-09-072 : Commande « Router » (Projet › Router la topologie, `tableau topologie router`, `POST /projets/{id}/topologie/router` : plus court trajet)
- E-09-078 : Longueur de connexion tirée du réseau (chemins et points traversés, longueur saisie d'un chemin avant le tracé × échelle, plus `routage.longueur_supplementaire`)
- E-09-079 : Longueur de câble et chemin commun (trajet commun des conducteurs ; longueur proposée = armoire de départ + réseau + armoire d'arrivée ; la longueur extérieure saisie l'emporte)

## Hors cible (—)

- E-09-083 : Action « Topology » (action de script propriétaire)
- E-09-089 à E-09-090 : Import et export Harness proD (.hpdex) (produit et format propriétaires d'EPLAN)
- E-09-091 à E-09-101 : Classes, services et numéros de propriété de l'API .NET (câbles, topologie, faisceaux) (API propriétaire ; tableau a son API HTTP)
- E-09-106 à E-09-113 : Espaces de noms API Harness proD et Cable proD (produits propriétaires)
