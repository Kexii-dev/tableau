# Écarts EPLAN ↔ tableau : implantation d'armoire (16-panel-layout)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. Relevé de tableau le 2026-12-08.

Vérifié par lecture du code et de la doc (aucun test lancé). Abréviations : `DI` = `src/tableau/db/depot_implantation.py`, `DR` = `src/tableau/db/depot_routage.py`, `D3` = `src/tableau/db/depot_3d.py`, `inv. § 12` = `docs/architecture/inventaire-eplan.md` § 12, `guide 10` = `docs/guide/10-implantation-3d-fabrication.md`, `V3D` = `src/tableau/editeur/visionneuse3d.js`. Choix de conception de tableau qui pèse sur beaucoup de lignes : la 3D est **tirée de l'implantation 2D** (vues face, porte, côtés) ; il n'y a ni « espace de montage » 3D édité pour lui-même, ni logique de montage 3D (poignées, points et surfaces de montage, « mates »). Les lignes qui ne décrivent que cette mécanique sont classées « — » ; celles qui ont un effet visible pour l'utilisateur restent évaluées.

## Comptes

| Lignes | ✅ | ◐ | ❌ | — | ? | Prio A | Prio B | Prio C |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 217 | 73 | 40 | 54 | 49 | 1 | 0 | 8 | 89 |

Priorités données aux seules lignes ◐ et ❌. A : rencontré chaque semaine en schéma ou en armoire, son absence bloque ou gêne nettement ; B : utile, moins fréquent ; C : rare, avancé ou confort.

## Écarts (◐, ❌, ?)

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-16-002 | Plaque = boîte avec son propre repère d'appareil | plaque = objet d'implantation désigné `P1`, sans repère d'appareil ni structure propre | ◐ | C | manque : repère d'appareil de la plaque qui fixe la structure de ce qui est posé dessus (c'est le lieu de la page qui le fait) |
| E-16-006 | Représentations « implantation » et « implantation détaillée » | une seule représentation d'implantation | ◐ | C | manque : représentation détaillée (vue de détail du même appareil) |
| E-16-008 | Placement unitaire et multiple | unitaire (navigateur, glisser-déposer) ; bornier posé à la suite | ◐ | C | manque : placement multiple de plusieurs appareils choisis en une passe |
| E-16-010 | Poignée (point de prise) du placement | pose par le coin haut gauche ou centrée sur le rail | ◐ | C | manque : choix de la poignée (coins, milieux) au placement |
| E-16-011 | Réglages de placement : sens, rotation, source des dimensions | rotation 0/90/180/270 (R, Tab) ; dimensions de l'article | ◐ | C | manque : sens d'équipement horizontal/vertical par défaut, choix de la source des dimensions |
| E-16-012 | Dialogue étendue et écarts à la pose | D règle taille et longueur ; écart au profilé précédent proposé | ◐ | C | guide 10 ; manque : saisie de la taille et des écarts à la pose d'un appareil |
| E-16-019 | Arbres par macro et par repère | arbre par lieu et appareil | ◐ | C | manque : arbre groupé par macro |
| E-16-022 | Commandes contextuelles du navigateur | placer, sélectionner, voir le schéma, voir en 3D, retirer | ◐ | C | éditeur l. 7392 ; manque : zone verrouillée depuis le navigateur, réglage de colonnes depuis le menu |
| E-16-023 | Recopier les articles des placements vers la fonction principale | absent (l'article vient de la fonction) | ❌ | C | pas de réparation en sens inverse |
| E-16-030 | Renuméroter les positions de légende | absent | ❌ | C | dépend de E-16-027 |
| E-16-031 | Schéma de connexion tiré de l'implantation | absent | ❌ | C | aucune génération de schéma de câblage dans l'ordre de pose |
| E-16-032 | Deux types de contour (extrusion, forme) | absent | ❌ | C | pas d'éditeur de contours ni de profilés extrudés |
| E-16-033 | Règles de dessin d'un contour | découpe en contour libre (polygone fermé simple) | ◐ | C | inv. § 12 « finitions » ; manque : arcs, cercles, contrôle de fermeture |
| E-16-034 | Origine et surface de pose d'un contour | absent | ❌ | C | lié à E-16-032 |
| E-16-035 | Points de définition (logique) d'un contour | absent | ❌ | C | lié à E-16-032 |
| E-16-036 | Rail de guidage (avec alignement) | absent | ❌ | C | lié à E-16-032 |
| E-16-037 | Surface de montage, surface NC, taille de champ | absent sur les contours | ❌ | C | lié à E-16-032 |
| E-16-038 | Passages de câblage d'un peigne de câblage | découpe `passage: true` du gabarit de perçage d'un article | ◐ | C | inv. § 12 « Passages de câblage » ; manque : définition sur un profil extrudé |
| E-16-039 | Enregistrement NC d'un contour | contours libres fraisés au centre de l'outil en G-code | ◐ | C | `exports/machines.py` `decaler_contour` ; manque : formats Rittal (fermés) |
| E-16-040 | Éditer les contours : copier, tourner, retourner, vérifier | absent | ❌ | C | lié à E-16-032 |
| E-16-041 | Propriétés d'un contour | absent | ❌ | C | lié à E-16-032 |
| E-16-046 | Propriétés de l'espace et adaptation de structure | propriétés de la page (échelle, vue, cotes) | ◐ | C | voir E-16-065, E-16-066 |
| E-16-047 | Technique des macros 3D | macros d'implantation et modèle 3D par article | ◐ | C | inv. § 12 « étape 4 » ; manque : macro 3D autonome (ensemble de solides) |
| E-16-050 | Macros d'assemblage 3D | absent | ❌ | C | un modèle STEP de fabricant garde sa structure (XDE), mais pas d'assemblage composé dans tableau |
| E-16-051 | Objets de remplacement dans les macros 3D | objets de remplacement et jeux de valeurs des macros 2D | ◐ | C | inv. « recentrage » ; manque : en 3D |
| E-16-052 | Créer, enregistrer, placer des macros 3D | macro d'implantation créée depuis la page | ◐ | C | `tableau macro creer` ; manque : macro 3D |
| E-16-053 | Recopier la logique d'une armoire modèle | absent | ❌ | C | aucune interprétation d'armoire |
| E-16-054 | Contrôle de similarité des modèles | absent | ❌ | C | lié à E-16-053 |
| E-16-058 | Export IFC (BIM) | absent | ❌ | C | aucun export IFC |
| E-16-059 | Export JT | absent | ❌ | C | aucun export JT |
| E-16-060 | Import 3D STEP et JT | import STEP par OpenCASCADE (processus séparé) | ◐ | C | `bibliotheque/step.py` ; manque : JT |
| E-16-062 | Vues enregistrées de l'espace | absent | ❌ | C | `V3D` : orbite, zoom, panoramique seulement |
| E-16-063 | Cube de navigation | absent | ❌ | C | aucun cube ni vue normalisée dans `V3D` |
| E-16-207 | Piloter le cube pas à pas | absent | ❌ | C | lié à E-16-063 |
| E-16-065 | Copier un espace avec adaptation de structure | macro de page (pages créées dans la structure courante) | ◐ | C | éditeur l. 8985 ; non vérifié pour une armoire entière |
| E-16-066 | Propriétés de l'espace de montage | propriétés de page et de lieu | ◐ | C | manque : nom, description, structure propres à l'espace 3D |
| E-16-068 | Placer des armoires : types corps et juxtaposables | armoire depuis l'article ; porte et côtés tirés de l'article | ◐ | B | guide 10 ; manque : séries juxtaposables (baies accolées, socles, toits) avec leurs pièces ; **reportée** (lot B2) : demande des articles de séries (corps, profilés, socles, toits) et le choix métier de leur assemblage |
| E-16-075 | Options de placement (angles, etc.) | rotation par quarts de tour | ◐ | C | manque : 45°, angle libre, rotation hors du plan |
| E-16-079 | Tourner autour d'un axe quelconque | quarts de tour dans le plan | ◐ | C | manque : autres axes |
| E-16-081 | Ajuster à un bord ou entre goulottes | longueur proposée jusqu'au bord ou au profilé suivant, à la pose | ◐ | C | guide 10 ; manque : ajuster en lot des profilés déjà posés |
| E-16-090 | Grille de montage | absent | ❌ | C | pas de grille de positions imposées sur une surface |
| E-16-092 | Surface de montage d'un objet importé | pose sur plaque, porte, côtés seulement | ◐ | C | manque : surfaces de montage sur un article (profilé, châssis) |
| E-16-094 | Taille de champ des surfaces NC | pièce = plaque, porte, paroi à leurs dimensions | ◐ | C | manque : taille de champ réglable |
| E-16-100 | Colonnes de la table des points | nom et position du point | ◐ | C | manque : statut, direction, embout, section par point |
| E-16-102 | Reporter un modèle local vers l'article | absent (pas de modèle local au placement) | ❌ | C | les points vivent dans l'article |
| E-16-103 | Changer la direction de raccordement | direction déduite du côté du port sur le schéma | ◐ | C | inv. § 12 ; manque : direction réglable par appareil |
| E-16-110 | Lignes auxiliaires | absent | ❌ | C | seuls aimant et repères temporaires |
| E-16-111 | Aperçu des liaisons à la pose | absent | ❌ | C | aucun aperçu des fils pendant le placement |
| E-16-112 | Mesurer | absent | ❌ | C | cotes de page et cote d'écart à la pose seulement |
| E-16-114 | Échanger une surface de montage | absent | ❌ | C |  |
| E-16-115 | Dialogue des vues de l'espace | absent | ❌ | C | lié à E-16-062 |
| E-16-116 | Dialogue d'export 3D et schémas | boutons glTF et STEP, options CLI | ◐ | C | manque : schémas d'export enregistrés |
| E-16-117 | Options STEP, JT, VRML | STEP AP214 fixe | ◐ | C | manque : choix de version AP203/AP214, nommage |
| E-16-118 | Schéma d'export IFC | absent | ❌ | C | lié à E-16-058 |
| E-16-120 | Onglets de propriétés d'un placement 3D | propriétés du placement 2D | ◐ | C | manque : onglets propres à la 3D (transformation, couleur) |
| E-16-122 | Onglet format des lignes auxiliaires | absent | ❌ | C | lié à E-16-110 |
| E-16-123 | Réglages du cube de navigation | absent | ❌ | C | lié à E-16-063 |
| E-16-124 | Vue de modèle (vue 2D normalisée tirée de la 3D) | pages face, porte, côtés dessinées à la main ; la 3D en est tirée | ◐ | B | manque : vue du dessus et isométrique sur une page imprimée ; **reportée** (lot B2) : projection du modèle 3D sur une page (dessus, isométrique), plus d'une demi-journée |
| E-16-125 | Réglages de vue : nom, espace, éléments de base | page d'implantation par lieu et vue | ◐ | C | manque : vue limitée à des éléments de base |
| E-16-126 | Points de vue et style | face, porte, gauche, droite | ◐ | C | manque : dessus, dessous, arrière, isométriques ; styles (arêtes cachées) |
| E-16-127 | Échelle, rotation, épaisseur, figé | échelle de page | ◐ | C | manque : échelle automatique, vue figée |
| E-16-130 | Schémas d'étiquetage dans les vues | repère écrit au centre de l'appareil | ◐ | C | `rendu.py` `_appareil_place` ; manque : propriétés au choix par fonction |
| E-16-131 | Schéma de sélection du contenu d'une vue | absent | ❌ | C |  |
| E-16-134 | Schéma de cotation automatique | absent | ❌ | C |  |
| E-16-135 | Pages de vues générées automatiquement | absent | ❌ | C |  |
| E-16-136 | Propriétés des modèles de génération | absent | ❌ | C | lié à E-16-135 |
| E-16-137 | Numéroter les vues | absent | ❌ | C |  |
| E-16-143 | Embout tiré du modèle de points (2027) | embout par section au standard | ◐ | C | `DR` `embout()` ; manque : embout par point de raccordement |
| E-16-144 | Gestionnaire de câblage | liste des fils routés (visionneuse et rapport) | ◐ | C | manque : actions par fil dans un dialogue dédié (router, défaire) |
| E-16-149 | Distances entre chemins et objets (10 mm) | `distance_max` de raccordement | ? |  | non vérifié : aucune distance minimale de 10 mm trouvée dans `DR` |
| E-16-154 | Filtres de connexions sur les chemins | absent | ❌ | C | le tracé imposé règle fil par fil, pas par filtre (couleur, tension) |
| E-16-155 | Vue du réseau et suivi | réseau visible dans la visionneuse | ◐ | C | manque : mode de suivi du réseau valide |
| E-16-158 | Regrouper en faisceaux numérotés | absent (un câble est routé en faisceau, pas de numéros de faisceau) | ❌ | B | manque : faisceaux pour la confection ; **reportée** (lot B8) : schémas de regroupement (filtres, tris, limites de fils et de section) et numéros de faisceau sur les fils routés, plus d'une demi-journée, à faire avec la confection (grille 27) |
| E-16-159 | Optimiser les réseaux automatiquement | ordre des liaisons tiré du schéma | ❌ | B | manque : réordonner un potentiel par la distance 3D ; **reportée** (lot B8) : demande de laisser le routage réécrire l'ordre de câblage que tableau tire du schéma (connexions de l'autoconnecting) : décision de conception, plus d'une demi-journée |
| E-16-160 | Optimiser les réseaux à la main | ordre de câblage choisi au nœud dans le schéma | ◐ | C | inv. « Liaisons, compléments » ; manque : dans la 3D |
| E-16-161 | Accessoires de routage (colliers) | absent | ❌ | C |  |
| E-16-162 | Liaisons par barre de phase | barre de phase convertie depuis les connexions | ✅ | B | lot jeux de barres (10/12) : `BarrePhase` (migration 0082, [`depot_barres.py`](../../../src/tableau/db/depot_barres.py)) : désignation `BP1`, article (peigne) et quantité, points de connexion réunis ; **Convertir en barre de phase…** depuis des appareils sélectionnés ou des connexions du navigateur ; les connexions portées prennent le genre `barre` : hors routage (armoire, topologie), hors câbles automatiques, hors numérotation et étiquettes de fil ; article en nomenclature ; contrôles `barre_phase.vide`, `barre_phase.article` ; API, CLI `barre-phase`, XML, annulation ; **dessin sur le schéma** (lot barres-pôles-schéma, 10/12) : les segments dont toutes les connexions sont portées par la barre se tracent en trait de barre épais (0,8 mm, classe `barre-phase`) avec la désignation `BP1` une fois par page, dans l'éditeur, le PDF et le DXF (calque `LIAISONS`, désignation sur `TEXTES`) ; un segment partagé avec un fil reste un fil |
| E-16-163 | Système de câblage à peignes | passage porté par le gabarit d'un peigne | ◐ | C | manque : peigne comme profilé |
| E-16-164 | Ingénierie cuivre | absent | ❌ | C | aucun objet cuivre |
| E-16-165 | Forme d'une barre cintrée | absent | — | C | hors cible (décision du 10/12) : le jeu de barres (E-16-174) reste droit ; pas de barre cuivre cintrée |
| E-16-166 | Poser une barre (cintrage) | absent | — | C | hors cible, voir E-16-165 |
| E-16-167 | Faisceaux cuivre | absent | ❌ | C |  |
| E-16-168 | Modifier une barre cuivre | absent | — | C | hors cible, voir E-16-165 ; la longueur, les pôles, l'entraxe et l'article d'un jeu de barres droit se modifient (E-16-174) |
| E-16-169 | Positions et table de cintrage | absent | ❌ | C |  |
| E-16-170 | Hériter le perçage entre pièces cuivre | absent | ❌ | C |  |
| E-16-172 | Liste de montage cuivre | absent | ❌ | C |  |
| E-16-174 | Systèmes de jeux de barres | jeu de barres posé, supports, adaptateurs | ✅ | B | lot jeux de barres (10/12) : `ObjetImplantation` de type `jeu_barres` (migration 0082, [`depot_barres.py`](../../../src/tableau/db/depot_barres.py)) : longueur variable, 1 à 5 pôles, entraxe, supports (automatiques ou saisis), article de la barre (compté pôles × longueur en m), article des supports (à la pièce), appareils posés sur les barres comme sur un rail avec leur adaptateur (`PlacementImplantation.adaptateur`, compté avec l'appareil) ; 2D (barres par pôle, supports), 3D (un pavé par barre et par support, appareil devant les barres), PDF, DXF, XML, macros, annulation ; pertes des barres au courant d'emploi dans le bilan thermique ; contrôles `implantation.jeu_barres`, `implantation.adaptateur` ; **pôles pris par appareil** (lot barres-pôles-schéma, 10/12, migration 0083) : `PlacementImplantation.poles_masque` (migration 0084 : consécutifs ou non, `L1`, `L2-L3`, `L1+N`, `L1+L3+N`), l'appareil se centre en travers sur ses pôles consécutifs, sinon s'aligne sur le premier (2D, 3D, PDF, DXF) ; par défaut le nombre de pôles de l'appareil (`nb_poles`) depuis L1, sinon centré ; contrôle `implantation.jeu_barres_poles` ; API (`poles`), CLI (`placer --poles`, `implantation poles`), XML, macros, annulation, dialogue de l'adaptateur dans l'éditeur ; restes : pas de systèmes de marque (profils de barres, perçages), pas de points de raccordement de l'adaptateur liés au schéma, barres droites seulement (E-16-165) |
| E-16-178 | Importer une liste de câblage | absent | ❌ | C |  |
| E-16-179 | Synchroniser les données importées | absent | ❌ | C | lié à E-16-175 |
| E-16-181 | Gabarits de perçage depuis DXF ou DWG | absent | ❌ | C | import DXF des pages seulement |
| E-16-183 | Échange d'espace de conception | absent | ❌ | C |  |
| E-16-184 | Importer un espace de conception | absent | ❌ | C |  |
| E-16-185 | Définir les objets à l'import | absent | ❌ | C |  |
| E-16-186 | Exporter un espace de conception | absent | ❌ | C |  |
| E-16-188 | Vues thermiques | densité de puissance (lot V5-2) | ◐ | C | flux d'air, zones climatisées, zones réservées : données étendues Rittal, non lues |
| E-16-192 | Poids total d'une armoire | total calculé par armoire (lot V7-2) : attribut `poids` des appareils placés, de l'armoire, de la plaque, des profilés au prorata de leur longueur, des accessoires ; Projet › Poids des armoires…, `tableau implantation poids`, `GET /projets/{id}/poids`, collection `poids` | ✅ | C | `db/depot_poids.py` ; écart assumé : fils et câbles non comptés (pas de poids linéique dans la bibliothèque) |

## Présent et conforme (✅)

- E-16-001 : Plaques de montage sur pages d'implantation seulement (DI, docstring ; guide 10 « Créer la page »)
- E-16-003 : Plaque dessinée librement ou insérée comme appareil (guide 10 « Poser l'armoire, la plaque, les rails »)
- E-16-004 : Plaque enregistrée en macro, insérée comme appareil (inv. § 12 et « Macros, finitions faites »)
- E-16-005 : Placement = représentation d'une fonction (DI, docstring « Placement d'appareils »)
- E-16-007 : Placement seulement dans une plaque (DI, contrôles ; équivalent par contrôle)
- E-16-013 : Placer un article sans schéma (DI l. 1483 `appareil_de_l_armoire`)
- E-16-014 : Bornier placé d'un bloc (DI, docstring « Accrochage au rail »)
- E-16-015 : Placement sur un rail (objet auxiliaire) (DI, docstring ; rails = objets à part entière)
- E-16-017 : Contrôle du lieu de montage (DI `appareils_du_lieu`, contrôle `implantation.non_place`)
- E-16-018 : Navigateur d'implantation 2D (inv. § 12 ; `tableau implantation montrer`)
- E-16-020 : État « mal placé » (DI, contrôles)
- E-16-021 : Filtre et saisie rapide du navigateur (inv. § 12)
- E-16-025 : Saut entre schéma et implantation (guide 10 « Placer les appareils »)
- E-16-026 : Propriétés d'un placement (guide 10)
- E-16-042 : Implantation 3D (Pro Panel) (inv. § 12 « étape 1 » ; `D3`, `V3D`)
- E-16-043 : Espace de montage indépendant des pages (inv. § 12 ; équivalent par conception)
- E-16-044 : Navigateur des espaces de montage (guide 10)
- E-16-045 : Navigateur d'implantation 3D (inv. § 12)
- E-16-055 : Liste de montage (`exports/contexte.py` collection `implantation`)
- E-16-056 : Export STEP (`exports/step.py`, `tableau implantation exporter-3d --format step`)
- E-16-061 : Action export3d / import3d (`cli_projets.py`)
- E-16-064 : Naviguer dans la vue 3D (guide 10 « Vue 3D »)
- E-16-069 : Placer des plaques depuis l'article ou librement (guide 10)
- E-16-070 : Placer des articles de longueur variable (guide 10)
- E-16-071 : Découpes comme réserves d'usinage (guide 10, `exports/usinage.py`)
- E-16-073 : Zones interdites aux découpes (inv. § 12 « finitions »)
- E-16-074 : Placer un appareil en 3D (DI ; équivalent par conception)
- E-16-076 : Dialogue du navigateur des espaces (guide 10)
- E-16-077 : Dialogue du navigateur 3D (guide 10)
- E-16-078 : Dupliquer des objets (`db/depot_presse_papiers.py` l. 40)
- E-16-080 : Changer la longueur d'un article (guide 10)
- E-16-099 : Modèle de points de raccordement (article et placement) (inv. § 12 « étape 2 »)
- E-16-101 : Définir les points graphiquement (`editeur/atelier.js`, guide 19)
- E-16-104 : Grille et accrochage (guide 10 « Aimant et repères », `editeur/aimant_implantation.js`)
- E-16-105 : Aligner horizontalement ou verticalement (guide 10 ; DI `ALIGNEMENTS`)
- E-16-106 : Répartir régulièrement (guide 10)
- E-16-009 : Dégagements de montage appliqués au placement (lot « dégagements », 08/12 : DI `degagements_effectifs`, pose sur rail à l'écart du plus grand des deux dégagements, aimant, dégagements propres au placement ; guide 10 « Dégagements de montage »)
- E-16-108 : Contrôle de collision (inv. § 12 « étape 1 » ; les dégagements comptent : `implantation.degagement`)
- E-16-109 : Afficher les dégagements de montage (lot « dégagements », 08/12 : couche hachurée masquable en 2D, Affichage › Dégagements de montage ; volumes transparents en 3D, bouton Dégagements de `V3D`)
- E-16-113 : Échanger l'article d'une armoire (guide 10)
- E-16-119 : Réglages et règles d'import 3D (inv. § 12 « suite (STEP) »)
- E-16-139 : Connexion routée comme représentation (inv. § 12 « étape 2 »)
- E-16-140 : Déroulé du routage (guide 10 « Router les fils »)
- E-16-141 : Types de connexions routées (inv. § 12 ; tubes et fluide hors périmètre (restes.md))
- E-16-142 : Propriétés écrites par le routage (`DR` `lignes_fils`)
- E-16-145 : Réseau de routage (inv. § 12 « étape 2 »)
- E-16-146 : Chemins de routage manuels (inv. § 12)
- E-16-147 : Plages de routage (inv. § 12 « routage, fin »)
- E-16-148 : Passages de câblage (inv. § 12 « suite (routage) »)
- E-16-150 : Affichage des points de raccordement en 3D (inv. § 12 « tracé dessiné »)
- E-16-151 : Courbes et connexions libres (`courbe_trace.py`, inv. § 12)
- E-16-152 : Insérer une connexion routée à la main (inv. § 12)
- E-16-153 : Changer le parcours et le point d'entrée (inv. § 12 « suite (routage) »)
- E-16-156 : Taux de remplissage (inv. § 12)
- E-16-157 : Réglages de longueur du routage (inv. § 12)
- E-16-182 : Définir un gabarit de perçage graphiquement (`editeur/atelier.js`, guide 19)
- E-16-016 : Zones verrouillées sur une plaque, placement refusé (lot B2, 08/12 : zone interdite de portée `placement` ou `tout`, pose, déplacement et rotation refusés, contrôle `implantation.zone_verrouillee` ; DI « zones verrouillées », guide 10 « Zones verrouillées »)
- E-16-027 : Légende d'armoire : numéros de position (lot B2, 08/12 : numéros calculés par plaque, à la place du repère ; DI « légende d'armoire », `rendu.py` `_appareil_place` ; guide 10 « Légende d'armoire »)
- E-16-028 : Légende de fenêtre et légende de page (lot B2, 08/12 : `legende` `fenetre`, tableau dessiné sur la page d'implantation, `rendu.py` `_legende_fenetre` ; `page` : numéros, légende en rapport)
- E-16-029 : Légendes générées comme rapports (lot B2, 08/12 : collection `legende` de la source `schema`, formulaire `legende-armoire` du profil de démonstration, une page par plaque ; sans regroupement des articles identiques sur une ligne)
- E-16-072 : Zones interdites au placement (lot B2, 08/12 : voir E-16-016)
- E-16-121 : Dimensions saisies pour un article sans taille (lot B2, 08/12 : largeur × hauteur saisies à la pose, navigateur d'implantation, API, `implantation placer --largeur --hauteur` ; sans profondeur saisie)
- E-16-132 : Légendes des vues (lot B2, 08/12 : une légende par plaque ou porte de la vue, la vue étant la page d'implantation ; tableau n'a pas de vue de modèle, voir E-16-124)
- E-16-175 : Importer des données d'appareils (lot B8, 08/12 : CSV, TXT, ASC, XLSX, XLSM ; `tableau appareil importer`, Fichier › Importer › Appareils d'un tableur ; `db/depot_import_appareils.py`, guide 10)
- E-16-176 : Schéma d'affectation des champs (lot B8, 08/12 : proposé d'après les noms FR/DE/EN, donné, ou gardé dans le projet sous un nom ; propriétés repère, article, définition, borne, texte, propriété libre)
- E-16-177 : Règles de l'import d'appareils (lot B8, 08/12 : repère obligatoire, fonctions de l'article sinon de la définition, bornes par désignation, conflits, appareils présents repris, créés non placés)
- E-16-189 : Puissance dissipée totale (lot B8, 08/12 : somme par armoire des articles placés, `P_dissipee` × quantité × facteur de simultanéité de l'appareil ou de l'armoire ; collections `thermique` et `dissipation` ; pertes des barres : comptées depuis le lot jeux de barres, 10/12 : jeu de barres avec un courant d'emploi, `P_dissipee_m` de l'article ou résistance de la barre, ligne `genre: jeu_barres` de `dissipation`)
- E-16-133 : Cotation automatique (option « cotes » de la page : objets, et (lot B2, 08/12) cote chaînée des appareils de chaque rail, reprise après chaque vide ; (lot V5-2, 08/12) cotes ordonnées des appareils hors rail depuis le coin bas gauche de leur surface de montage (plaque, porte, sinon armoire : le premier point de mesure sur la surface, comme EPLAN), bords gauche et droit le long du bas, bas et haut le long de la droite ; plan de perçage coté)
- E-16-187 : Conception thermique (puissance dissipée et échauffement IEC/TR 60890 par armoire, contrôle (lot B8) ; (lot V5-2, 08/12) densité de puissance par appareil placé en cinq niveaux (Affichage › Densité de puissance) et point chaud, répartition haut / bas et centre de dissipation, réglages repris par macros et instantané)
- E-16-191 : Contrôle de répartition des pertes (contrôle `implantation.thermique_repartition` : moitié haute contre moitié basse, 25 % (lot V5-2))
- E-16-024 : Mettre à jour les dimensions des placements (lot V6-2 : `adopter_dimensions`, Édition › Mettre à jour les dimensions, clic droit sur un appareil, `POST /pages/{id}/implantation/dimensions`, `tableau implantation dimensions` ; sur un rail la position le long du rail est gardée, libre le centre ; le message du contrôle `implantation.dimensions` renvoie à la commande)
- E-16-107 : Aligner sans écart sur un rail (lot V6-2 : `serrer`, vers le début ou la fin du rail, clic droit sur le rail ou un appareil posé dessus, Édition › Aligner et répartir, `POST /objets_implantation/{id}/serrer`, `tableau implantation serrer` ; dégagements de montage gardés, accessoires dans la rangée ; pas de choix « jusqu'à l'appareil après le vide » : toujours jusqu'au bout du rail)

## Hors cible (—)

- E-16-048 : Macro 3D liée à son espace de montage (conception : 3D tirée de la 2D)
- E-16-049 : Unir des solides (conception : un article = un modèle)
- E-16-057 : Export VRML (format dépassé ; glTF couvre la vue navigateur)
- E-16-067 : Activer les surfaces de montage (conception : la vue (face, porte, côtés) fixe la surface)
- E-16-082 : Unir les objets d'un espace (conception)
- E-16-083 : Logique d'appareil (éléments facultatifs) (pas de logique de montage 3D : accrochage 2D (rail, plaque) et `fixation` de l'article)
- E-16-084 : Poignée et point de montage appariés (idem E-16-083)
- E-16-085 : Surface de pose d'une macro 3D (idem E-16-083)
- E-16-086 : Poignée d'une macro (idem E-16-083 ; inv. § 12 « étape 4 »)
- E-16-087 : Poignée d'un groupe d'objets 3D (idem E-16-083)
- E-16-088 : Point de montage (idem E-16-083)
- E-16-089 : Ligne de montage (idem E-16-083)
- E-16-091 : Point de référence (idem E-16-083)
- E-16-093 : Axes et taille d'une surface de montage (idem E-16-083)
- E-16-095 : Afficher les aides de montage (idem E-16-083)
- E-16-096 : Logique de poignée : points compatibles (idem E-16-083)
- E-16-097 : Propriétés des aides de montage (idem E-16-083)
- E-16-098 : Aides visibles seulement à l'usage (idem E-16-083)
- E-16-128 : Point de vue aligné sur une surface inclinée (conception : vues orthogonales seulement)
- E-16-129 : Mettre à jour une vue (conception)
- E-16-138 : Action InsertModelViewAction (API .NET d'EPLAN)
- E-16-171 : Développé cuivre (NC cuivre écarté par décision (`restes.md` (d)))
- E-16-173 : Export du développé : NC et DXF (NC cuivre écarté par décision (`restes.md` (d)))
- E-16-180 : Gabarits de perçage depuis Perforex / Secarex (formats Rittal non publiés (`restes.md` (c)))
- E-16-190 : Lien Rittal RiTherm (logiciel propriétaire Rittal)
- E-16-193 : Modèle objet E3D (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-194 : Énumérations des mates (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-195 : Noms des points de référence (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-196 : Énumérations cintrage, routage, plan (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-197 : Service de connexion 3D (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-198 : Autres services 3D (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-199 : Filtre de placements (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-200 : Actions 3D (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-201 : Classes placement, mate, connexion, barre (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-202 : Classes E3D en détail (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-203 : Objets de perçage de l'espace (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-204 : Membres de la classe barre (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-205 : Membres de Connection3D (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-206 : Énumérations de propriétés 3D (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-208 : Function3D (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-209 : Classes de mates (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-210 : Group3D (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-211 : Plane (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-212 : MountingPanel et MountingRail (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-213 : Segment de routage, spline, accessoire, gaine (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-214 : PlaceHolder3D (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-215 : InstallationSpace et LockedMountingArea (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-216 : MateEntry, Mesh, PlacementArea… (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)
- E-16-217 : Détail des services 3D (API .NET propriétaire d'EPLAN ; tableau expose `GET /pages/{id}/3d`, `/routage`, `/usinages` et la CLI)

## Notes

Le seul écart de priorité A, celui des **dégagements de montage** (E-16-009, E-16-109), est comblé le 08/12 : les dégagements de l'article (EDZ) ou du placement écartent la pose sur un rail, guident l'aimant, se dessinent en 2D (couche masquable) et en 3D, et le contrôle `implantation.degagement` signale un appareil, un accessoire ou une goulotte qui y entre (deux dégagements peuvent se recouvrir). Reste ouvert : un dégagement en profondeur (l'article n'en porte pas), et la saisie des écarts au moment de la pose (E-16-012). Le reste de l'implantation 2D, de la 3D, du routage et des usinages est couvert (inventaire § 12), souvent au-delà du minimum.
