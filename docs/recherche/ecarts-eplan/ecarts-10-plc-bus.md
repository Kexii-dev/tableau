# Écarts EPLAN face à tableau : automates et bus

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. Relevé de tableau par recherche dans le code et la doc (sans lancer de tests), le 2026-12-08.

## Comptes

| ✅ | ◐ | ❌ | — | ? | Prio A | Prio B | Prio C | Total |
|---|---|---|---|---|---|---|---|---|
| 63 | 44 | 58 | 11 | 3 | 0 | 3 | 99 | 179 |

Priorités (◐ et ❌ seulement) : A = rencontré chaque semaine en schéma ou armoire, son absence gêne nettement ; B = utile, moins fréquent ; C = rare, avancé ou confort.

## Écarts (◐, ❌, ?)

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-10-002 | Projet de configuration (sous-ensemble des appareils automate) | partiel | ◐ | C | station et CPU ; pas de « projet de configuration » nommé |
| E-10-007 | Châssis et têtes de station | partiel | ◐ | C | châssis ; pas de tête de station distincte |
| E-10-008 | Groupe de propriétés « entraînements » | absent | ❌ | C | aucun |
| E-10-009 | Données de bus dans les propriétés de bloc | absent | ❌ | C | pas de propriétés de bloc sur le schéma (voir 11-properties) |
| E-10-012 | Plage de signal dans les modèles de l'article | absent | ❌ | C | aucune |
| E-10-013 | Point E/S multifonction (réglable) | absent | ❌ | C | aucune occurrence |
| E-10-019 | Point E/S désactivé | absent | ❌ | C | aucune occurrence |
| E-10-020 | Voies de sécurité à mnémonique partagé | partiel | ◐ | C | mnémonique en double signalé (`automate.mnemonique_doublon`), sans exception pour la sécurité |
| E-10-028 | Échelle des textes de boîte d'automate | non vérifié | ? |  | pas d'échelle de page trouvée pour le schéma |
| E-10-031 | Message de conflit adresse de départ / format | non vérifié | ? |  | non vérifié |
| E-10-032 | Exclure un point de l'adressage | partiel | ◐ | C | mode `manquants` garde les adresses existantes ; pas de propriété par point |
| E-10-033 | Deux adresses de départ (entrées, sorties) | partiel | ◐ | C | zones entrées et sorties séparées depuis une seule adresse de départ (`adresser`) |
| E-10-034 à E-10-035 | Sous-appareils automate (jusqu'à 12) | absent | ❌ | C | aucune occurrence |
| E-10-036 | Trois valeurs de mnémonique (manuelle, automatique, déterminée) | absent | ❌ | C | une seule valeur |
| E-10-038 | Repli sur l'adresse, recherche à sauter | absent | ❌ | C | dépend de E-10-037 |
| E-10-039 | Types de données utilisateur (UDT) | absent | ❌ | C | aucun |
| E-10-040 | Mnémoniques libres (états, défauts) | absent | ❌ | C | aucun |
| E-10-041 | Remplacer les caractères spéciaux | absent | ❌ | C | aucun |
| E-10-045 | Textes de fonction en plusieurs parties | absent | ❌ | C | aucun |
| E-10-046 | Textes de fonction multilingues à l'échange | partiel | ◐ | C | textes multilingues ; export dans une langue |
| E-10-049 | Identification par désignation de type ou fichier de description | partiel | ◐ | C | article reconnu dans la bibliothèque à l'import |
| E-10-050 | Ensembles d'appareils (bundles) | non vérifié | ? |  | non vérifié |
| E-10-058 | Jokers dans les désignations de type | absent | ❌ | C | aucun |
| E-10-059 | Désignations de points à l'import | partiel | ◐ | C | points créés ; pas de « ?1 » à « ?n » |
| E-10-060 | Priorité entre représentations à l'import | partiel | ◐ | C | données uniques par point ; règle non comparée |
| E-10-062 | GUID par objet | partiel | ◐ | C | identifiants tirés des UUID internes (exports/aml.py `_ident`) ; format exact non comparé |
| E-10-063 | Accessoires dans l'AML | absent | ❌ | C | aucun |
| E-10-066 | Textes de fonction de toutes les langues dans l'AML | partiel | ◐ | C | une langue |
| E-10-067 | Points réglables dans l'AML | absent | ❌ | C | dépend de E-10-013 |
| E-10-069 | Versions AR APC | partiel | ◐ | C | CAEX 3.0 et 2.15 ; versions AR APC non distinguées |
| E-10-071 | Valeurs de configuration par appareil | absent | ❌ | C | aucune |
| E-10-073 | Configuration et filtre du navigateur | partiel | ◐ | C | vue liste du navigateur d'appareils |
| E-10-074 | Travail orienté voie | partiel | ◐ | C | voie portée par le point |
| E-10-075 | Types de représentation à l'affectation | partiel | ◐ | C | glisser-déposer d'une fonction non placée |
| E-10-076 | Rattachement automatique des points d'alimentation aux voies | absent | ❌ | C | aucun |
| E-10-078 | Boîte d'automate en rectangle ou polyligne | partiel | ◐ | C | rectangle |
| E-10-082 | Dialogue « Placer » | partiel | ◐ | C | glisser-déposer |
| E-10-083 | Structure de châssis éditée en tableau | partiel | ◐ | C | « Station » règle CPU, châssis, emplacement carte par carte |
| E-10-085 | Ports enfichables sur l'appareil porteur | absent | ❌ | C | aucun |
| E-10-088 | Réutiliser ou rendre des adresses libres | absent | ❌ | C | aucune liste d'adresses libres |
| E-10-089 | Générer les adresses de départ | partiel | ◐ | C | une carte sans départ suit la précédente (`adresser`) |
| E-10-092 | Réglages généraux automate | partiel | ◐ | C | `standard/automates.yaml` |
| E-10-093 | Dialogue « Données automate » | partiel | ◐ | C | fenêtre de carte |
| E-10-094 | Liste d'adresses de toutes les CPU | partiel | ◐ | B | lot B7 : navigateur automate (toutes les CPU, colonnes station, CPU, châssis, emplacement, voie, saisie) ; lot V5-2 : « marqué pour suppression » (cartes et points absents d'un import AML marqués, colonne du navigateur et de la liste, contrôle `automate.a_supprimer`, démarqués par menu, API, CLI ou réimport) ; **reportée** pour le reste : lignes libres sans carte, table de comparaison à l'import (demande un modèle d'adresses libres, voir E-10-088) |
| E-10-095 | Éditer le châssis (positions) | partiel | ◐ | C | emplacement par carte |
| E-10-098 | Options de l'export AR APC | partiel | ◐ | C | options non comparées |
| E-10-099 | Importer / synchroniser une liste | partiel | ◐ | C | import csv avec rapport |
| E-10-101 | Exporter l'espace d'adresses (octet par octet) | absent | ❌ | C | aucun |
| E-10-102 à E-10-103 | Réutiliser points et adresses par bloc | absent | ❌ | C | aucun |
| E-10-105 | Réadresser la liste d'affectation | absent | ❌ | C | aucun |
| E-10-106 | Aperçu de l'adressage | partiel | ◐ | C | changements retournés par `adresser` ; aperçu côte à côte non trouvé |
| E-10-113 | Modèle d'éléments d'adresse | partiel | ◐ | C | gabarits `{octet}` `{bit}`, bits par octet, octets analogiques (standard/schema.py `FormatAdresse`) |
| E-10-114 à E-10-115 | Compteurs et adressage consolidé | absent | ❌ | C | aucun compteur octal / hexadécimal |
| E-10-117 | Élément compteur | absent | ❌ | C | aucun |
| E-10-118 | Types d'adresse (bit, octet, mot, double mot, mot long) | partiel | ◐ | C | TOR et analogique (mot) seulement |
| E-10-120 à E-10-121 | Format et éléments de la liste d'affectation | partiel | ◐ | C | gabarit d'export du profil |
| E-10-122 | Format du mnémonique automatique | absent | ❌ | C | dépend de E-10-037 |
| E-10-123 | Générer le schéma depuis une configuration automate | absent | ❌ | B | **reportée** (lot B7) : affectation de macros aux boîtes et aux points, calcul des pages, régénération incrémentale ; plus d'une demi-journée, à faire avec des macros de fenêtre automate dans le profil |
| E-10-124 à E-10-131 | Principe, macros, dialogues et erreurs de la génération | absent | ❌ | C | dépend de E-10-123 |
| E-10-132 | Numérotation par données automate (repères, bornes d'après l'adresse) | absent | ❌ | B | **reportée** (lot B7) : numérotation de style NFPA, décision métier (usage chez BKW, formats voulus) et plus d'une demi-journée avec E-10-133 à E-10-139 |
| E-10-133 à E-10-139 | Portée, propriétés, formats, extension de réseau, aperçu de cette numérotation | absent | ❌ | C | dépend de E-10-132 |
| E-10-140 | Énumération des systèmes de bus (52) | partiel | ◐ | C | une dizaine de systèmes, complétés par le standard |
| E-10-149 à E-10-152 | Schéma, dialogues et exemples de la numérotation par données automate | absent | ❌ | C | dépend de E-10-132 |
| E-10-154 | Détails du groupe entraînements | absent | ❌ | C | dépend de E-10-008 |
| E-10-155 | Règles de nommage des points et des voies | partiel | ◐ | C | désignation et adresse contrôlées ; règle de description non comparée |
| E-10-156 | Un mnémonique sur plusieurs voies à l'échange | absent | ❌ | C | aucun |
| E-10-157 | Propriétés complètes des sous-appareils | absent | ❌ | C | dépend de E-10-034 |
| E-10-158 | Adresses fixes et schémas par CPU | partiel | ◐ | C | schémas par CPU ; pas d'adresse fixe par point |
| E-10-160 | Formes d'entrée du fichier de description | partiel | ◐ | C | article reconnu |
| E-10-161 | Variante Phoenix Contact (PC WorX) | absent | ❌ | C | aucun |
| E-10-162 | Propriétés de port exigées par groupe de bus | partiel | ◐ | C | données de bus contrôlées ; tableau par groupe non repris |
| E-10-163 | Détails de l'affectation des voies | partiel | ◐ | C | voie par point |
| E-10-164 | Identité et compression AR APC | partiel | ◐ | C | identifiants stables ; pas de compression |
| E-10-165 | Flux d'import et d'export de la liste | partiel | ◐ | C | import csv lié au projet, pas à une CPU |
| E-10-166 | Réutilisation d'un point ou d'une adresse | absent | ❌ | C | voir E-10-088 |
| E-10-168 | Démarche de génération des adresses de départ | partiel | ◐ | C | voir E-10-089 |
| E-10-169 | Commandes et filtre du navigateur automate | partiel | ◐ | C | voir E-10-072 |
| E-10-170 | Colonnes et commandes de la liste d'affectation | partiel | ◐ | C | voir E-10-042 |
| E-10-171 | Réglages automate : emplacement et défauts | partiel | ◐ | C | standard |
| E-10-172 | Détails des dialogues d'import / export | partiel | ◐ | C | import AML et csv |
| E-10-173 | Format de ligne de l'espace d'adresses | absent | ❌ | C | dépend de E-10-101 |
| E-10-174 | Dialogues de sélection de la réutilisation par bloc | absent | ❌ | C | dépend de E-10-102 |
| E-10-176 | Détails de la génération de schéma | absent | ❌ | C | dépend de E-10-123 |
| E-10-177 | Notation des formats d'adresse | partiel | ◐ | C | gabarits à jetons |
| E-10-179 | Fichier de configuration de la génération | absent | ❌ | C | dépend de E-10-123 |

## Présents (✅)

- E-10-001 : Automates, plusieurs contrôleurs par projet (db/depot_automates.py)
- E-10-003 : Station, châssis, CPU (`station`, `chassis`, `emplacement`, CPU (db/depot_automates.py))
- E-10-004 : Tout appareil automate est une boîte d'automate (`boite_automate`)
- E-10-005 : Carte répartie sur plusieurs boîtes (boîte répartie sur plusieurs pages (en-tête de db/depot_automates.py))
- E-10-006 : Points d'alimentation de carte (`alimentation_automate`)
- E-10-010 : Identité d'un point E/S (repère de la carte + désignation (`-A1:I0`))
- E-10-011 : Propriétés d'un point E/S (adresse, mnémonique, texte de fonction, voie)
- E-10-014 : Point de réseau / bus (`bus_automate`, ports de bus)
- E-10-015 : Systèmes Ethernet compatibles (systèmes `ethernet` du standard (inventaire-eplan.md § 4))
- E-10-016 : Connexions automatiques des ports de bus (réseaux physiques (`reseaux_physiques`))
- E-10-017 : Suivi des bus à l'échange AML (liaisons de bus exportées et relues (exports/aml.py, db/depot_aml.py))
- E-10-018 : Voie (`proprietes["voie"]`)
- E-10-021 : Éditer partout (schéma, vue d'ensemble, fenêtre de carte (guide 04))
- E-10-022 : Renvoi schéma ↔ vue d'ensemble (`calculer_renvois_automate`)
- E-10-023 : Configuration, alimentation et E/S sur pages séparées (carte répartie sur plusieurs pages)
- E-10-024 : Reprise du repère pour les points (reprise du repère (touche H))
- E-10-025 : Page de vue d'ensemble (`poser_vue_ensemble`)
- E-10-026 : Synchronisation texte de fonction et mnémonique (une seule fonction par point, donnée unique)
- E-10-029 : Adressage manuel, après coup, automatique (saisie, `adresser`, adresse de départ de l'article (db/depot_automates.py))
- E-10-030 : Schéma de réglages par CPU (format hérité de la CPU (`format_carte`))
- E-10-047 : Échange de fichier de configuration (AutomationML (exports/aml.py, db/depot_aml.py))
- E-10-048 : Périmètre : matériel, table des symboles, réseau (AML : stations, châssis, cartes, points, topologie)
- E-10-052 à E-10-054 : Préparer l'export (matériel, réseau, points) (station, CPU, réseaux physiques, interfaces (inventaire-eplan.md § 4))
- E-10-055 : Contrôles automate avant export (P0040xx (inventaire-eplan.md § 4))
- E-10-056 : Import de fichiers de configuration (import AML CAEX 3.0 et 2.15)
- E-10-057 : Attribution d'articles à l'import (carte créée depuis l'article reconnu)
- E-10-061 : Échange AutomationML AR APC (exports/aml.py)
- E-10-064 : Périmètre de l'export, interconnexion des ports (`InternalLink` (inventaire-eplan.md § 4))
- E-10-068 : Règles d'import AML (rien supprimé, absents signalés, conflits sans écriture)
- E-10-070 : Propriétés des ports pour l'échange (bus, système, adresse, interface, réseau physique)
- E-10-077 : Insérer un article automate depuis le centre d'insertion (Nouvel appareil avec article automate)
- E-10-079 : Point dans ou hors de la boîte (point dessiné seul par son symbole)
- E-10-080 : Cartes et points non placés (navigateur d'appareils)
- E-10-084 : Ports de bus multipolaires (points multipolaires (inventaire-eplan.md § 4))
- E-10-086 : Adressage automatique à l'insertion (article à `adresse_depart`, macro « Reprendre les adresses »)
- E-10-087 : Réutiliser des points non placés (glisser une fonction non placée)
- E-10-091 : Exporter une liste d'affectation (export `liste-affectation`)
- E-10-096 : Importer des données automate (import AML)
- E-10-097 : Exporter des données automate (export AML)
- E-10-100 : Exporter une liste (gabarit `liste-affectation`)
- E-10-104 : Adresser les points (« Adresser » : début, format, manquants (guide 04))
- E-10-108 à E-10-111 : Onglets boîte, structure, point, port de bus (fenêtre de carte, données de bus (inventaire-eplan.md § 4))
- E-10-112 : Schémas de réglages par type d'automate (formats d'adresse du standard)
- E-10-116 : Définir un format d'adresse (`standard/automates.yaml`)
- E-10-119 : Quatre formats (TOR et analogique, entrée et sortie) (`FormatAdresse`)
- E-10-141 : Port de bus comme objet à part (données de bus d'un port (navigateur de bus))
- E-10-153 : Bus et ports dessinés sur le schéma (liaisons de bus déduites du schéma (`liaisons_schema`))
- E-10-167 : Emplacement du réglage d'adressage automatique (attribut de l'article, option de la macro)
- E-10-175 : Détails des onglets automate (adresse de départ, structure, point, port)
- E-10-027 : Données du point automate raccordé dans les rapports (lot B7 : collection `appareils`, `point_automate`, `adresse_automate`, `mnemonique_automate`, `texte_automate` ; suivi à travers bornes et fiches)
- E-10-037 : Mnémonique automatique par suivi des cibles (lot B7 : `mnemoniques_automatiques`, format à jetons, doublons par station ou CPU ; décision : sans logique capteur / actionneur, la première cible dans l'ordre de lecture)
- E-10-042 : Dialogue « Adresses / listes d'affectation » (lot B7 : navigateur automate de toutes les CPU, saisie par point, import et export de la liste ; lignes libres : voir E-10-094)
- E-10-043 : Formats SDF, SEQ, ASC, XLSX (lot B7 : export SDF, SEQ, ASC en OEM 852, csv ; import des mêmes et XLSX ; XLSX en export par le gabarit `liste-affectation`)
- E-10-044 : Synchroniser avec une liste externe (lot B7 : export, complément dans le logiciel d'automate, import rapproché par adresse ; sauts de ligne des textes retirés à l'export)
- E-10-072 : Navigateur automate (lot B7 : Fenêtre › Navigateurs › Navigateur automate ; vues par tri : repère, adresse, voie, châssis ; pas de vue entraînements, voir E-10-008)
- E-10-090 : Importer une liste d'affectation (lot B7 : SDF, SEQ, ASC, csv, XLSX, par station ; sans import « dans une nouvelle CPU »)
- E-10-107 : Déplacer des E/S vers d'autres points physiques (lot B7 : `deplacer_points`, point à point ou par voie, mnémonique, texte et représentations échangés, adresse et voie gardées au point physique)
- E-10-065 : Noms de modules uniques par châssis (lot V6-2 : le nom de module AML est le repère complet de la carte, unique dans le projet ; un nom déjà pris sous le même parent est suffixé `_1`, `_2`… comme EPLAN, `exports/aml.py` `nom_module` ; l'attribut `Repere` garde le repère)

## Hors cible (—)

- E-10-051 : Planification recommandée pour l'échange (conseil de méthode, pas une fonction)
- E-10-081 : Configuration unifilaire exigée pour l'échange (tableau exporte depuis les données, sans dépendre du dessin)
- E-10-142 à E-10-148 : Service, configuration, actions, objets, numéros et exceptions de l'API .NET (API propriétaire ; tableau a son API HTTP)
- E-10-159 : Exemple de texte multilingue en plusieurs parties (exemple de documentation)
- E-10-178 : Comportement des membres de PlcService (API propriétaire)
