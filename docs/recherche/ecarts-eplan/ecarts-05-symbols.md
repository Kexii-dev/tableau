# Écarts EPLAN : symboles (05-symbols)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. Vérifié dans tableau le 2026-12-08 par lecture du code et de la doc (aucun test ni serveur lancé).

Remarque de fond : dans tableau un symbole est une entrée YAML de la bibliothèque du profil (`Symbole` dans `src/tableau/bibliotheque/schema.py` : code, définition, nom multilingue, SVG, grille, représentation, variantes A à H, dessins par variante, point de transformation, image des contacts, ports), contrôlée par `tableau biblio verifier` et chargée en base. Depuis le lot B5 (2026-12-09), l'**éditeur de symboles** (éditeur › Outils) dessine le symbole, ses ports et ses dessins par variante, et écrit dans `bibliotheque/symboles/editeur.yaml` du profil ; on peut toujours écrire le SVG et les ports à la main (ou partir d'un symbole QElectroTech, `origine: qelectrotech`). Les lignes du changement de norme restent ❌. Le second écart notable est la pose **symbole d'abord** (cf. ecarts-04, E-04-001).

## Comptes

| ✅ | ◐ | ❌ | — | ? | Total |
|---|---|---|---|---|---|
| 32 | 21 | 44 | 25 | 1 | 123 |

| Prio A | Prio B | Prio C |
|---|---|---|
| 0 | 2 | 66 |

## Écarts (◐, ❌, ?)

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-05-011 | Démarche de dessin : charger, trouver, poser le symbole, saisir l'appareil | symbole d'abord ou appareil d'abord | ✅ | A | centre d'insertion : choisir le symbole, le poser, la boîte de propriétés propose le repère (modifiable) et le texte de fonction ; appareil d'abord inchangé. [eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/xsbgui_k_vorgehensweise.htm) |
| E-05-012 | Poser un même symbole plusieurs fois (un nouvel appareil à chaque clic) | pose en série | ✅ | A | l'outil reste armé après la pose : chaque clic pose le même symbole avec le repère suivant, Échap termine (`poserNouveau` de l'éditeur). [eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/xsbgui_h_symboleplatzieren.htm) |
| E-05-001 | Symbole : dessin, points de connexion, emplacements de propriétés | SVG + ports | ◐ | C | pas d'emplacements de propriétés dans le symbole : repère, article, renvois sont placés par le noyau à droite du symbole (guide 04) |
| E-05-002 | Un symbole pour zéro, une ou plusieurs fonctions | zéro (angle, T) ou une | ◐ | C | `Symbole.definition` unique ; un disjoncteur-moteur = plusieurs fonctions se dessine par une macro de symbole |
| E-05-004 | Bibliothèques livrées (IEC, unifilaire, fluide, NFPA, GOST…) | profil de démonstration | ◐ | B | quelques symboles de démonstration et renvois IEC 60617 (`iec60617`) ; pas de bibliothèque complète livrée ; **reportée (lot B5)** : contenu à produire et à licencier (symboles IEC, fluide, NFPA, GOST) : décision métier sur les bibliothèques à livrer |
| E-05-014 | Règle de pose : points de même sens superposés refusés | ? | ? | C | aucun refus de ce cas trouvé par recherche dans `depot_schemas.py` ; à vérifier dans l'éditeur |
| E-05-015 | Poser et relier une rangée d'un seul glisser | non | ❌ | C | |
| E-05-016 | Ordre des points fixé en tapant les désignations | désignations de l'article | ◐ | C | marquages du modèle de fonctions de l'article, pas de saisie ligne par ligne au symbole |
| E-05-018 | Variante par défaut de la bibliothèque | A | ◐ | C | la pose commence toujours en A ; pas de réglage de variante par défaut |
| E-05-023 | Filtres de la sélection lors du remplacement | même fonction | ◐ | C | seuls les symboles de la même définition (pas plus de points) sont proposés ; pas de cases à cocher |
| E-05-024 | Remplacer une bibliothèque de symboles du projet | non | ❌ | C | le projet suit les symboles de son profil ; pas de substitution d'une bibliothèque par une autre |
| E-05-026 | Interdire une nouvelle pose d'un symbole | non | ❌ | C | |
| E-05-028 | Façons d'ouvrir la sélection de symboles | à la pose seulement | ◐ | C | « Sélection de symboles » quand une fonction a plusieurs symboles ; « Remplacer le symbole… » |
| E-05-029 | Filtres de la sélection de symboles | non | ❌ | C | |
| E-05-030 | Arborescences (bibliothèque / fonction) | non | ❌ | C | |
| E-05-031 | Vue liste avec colonnes | non | ❌ | C | la sélection est une liste déroulante (`editeur.js` l. 4621) |
| E-05-032 | Signe devant le nom de la bibliothèque | non | ❌ | C | |
| E-05-033 | Aperçu avec variantes | non | ❌ | C | |
| E-05-034 | Ligne d'information | non | ❌ | C | |
| E-05-035 | Éditeur de symboles | Outils › Éditeur de symboles | ✅ | B | **fait (lot B5, 09/12)** : `editeur/symboles.js` (dessin sur la grille : ligne, rectangle, cercle, ellipse, arc, polyligne, courbe libre de Bézier à poignées, texte ; sélection, déplacement, poignées, copier-coller, annuler-rétablir ; ports ; propriétés ; variantes admises), `bibliotheque/dessin_symbole.py` (SVG ↔ formes), `db/depot_symboles.py`, `api_symboles.py` ; écrit dans `bibliotheque/symboles/editeur.yaml` puis recharge la bibliothèque ; **suite (09/12)** : dessin propre par variante, point de transformation et image des contacts éditables (E-05-052), ellipses et tracés de Bézier lus en formes, indicateur « Modifié » comparé à l'état enregistré |
| E-05-036 | Différences éditeur de symboles / éditeur de pages | fenêtre propre | ◐ | C | fenêtre plein écran avec ses menus, ses outils et sa barre d'état ; mêmes composants de menu que l'éditeur de pages |
| E-05-039 | Ouvrir une bibliothèque pour la modifier | éditeur de symboles | ✅ | C | la bibliothèque du profil s'ouvre dans l'éditeur de symboles (liste, recherche, aperçus) ; un symbole d'un autre fichier n'est pas réécrit, la version de `symboles/editeur.yaml` le remplace (« Revenir à l'original ») |
| E-05-040 | Fermer une bibliothèque | Fermer | ◐ | C | la fenêtre se ferme après confirmation des modifications non enregistrées ; une seule bibliothèque (celle du profil) |
| E-05-043 | Rapport « vue d'ensemble des symboles » | non | ❌ | C | aucun formulaire ni export de la bibliothèque de symboles |
| E-05-044 | Créer un symbole | éditeur de symboles | ✅ | C | « Nouveau symbole » ou « Copier le symbole sous un nouveau code », puis « Enregistrer dans le profil » (E-05-035) |
| E-05-046 | Poser les points de connexion par direction | outil Port | ◐ | C | outil « Point de connexion » (P) de l'éditeur de symboles : direction déduite du côté du dessin, modifiable ; pas un outil par direction |
| E-05-047 | Propriétés d'un point (numéro, désignation, description) | nom, position, direction, point logique | ◐ | C | pas de description de point |
| E-05-048 | Numéroter les points automatiquement | non | ❌ | C | |
| E-05-049 | Contrôle à la fermeture | Vérifier, et à l'enregistrement | ◐ | C | l'éditeur de symboles contrôle le symbole (schéma, SVG, bibliothèque) à « Vérifier » et à l'enregistrement, pas à la fermeture ; `tableau biblio verifier` |
| E-05-051 | Créer une variante (rotation, miroir) | variantes admises cochées, « Créer un dessin propre » | ✅ | C | cases A à H de l'éditeur de symboles (variantes dérivées par rotation et miroir) ; menu Variante › « Créer un dessin propre » : la variante part du dessin de base orienté et se retouche (`Symbole.dessins`) |
| E-05-052 | Supprimer, changer de variante dans l'éditeur | « Variante montrée », menu Variante | ✅ | C | **fait (09/12)** : la variante montrée se choisit (A à H, image des contacts) ; sans dessin propre elle montre le dessin de base tourné et retourné, en lecture ; « Créer un dessin propre » / « Retirer le dessin propre » ; ports de la variante A montrés orientés ; point de transformation par variante ; une variante se retire en la décochant (son dessin propre part avec elle). Limite : un texte d'un dessin propre garde son sens de lecture |
| E-05-053 | Variante « représentation comme point de connexion » | non | ❌ | C | |
| E-05-054 | Modifier plusieurs symboles à la fois | non | ❌ | C | |
| E-05-055 | Graphique du symbole tiré du calque | non | ❌ | C | pas de calques ; trait et couleur dans le SVG |
| E-05-056 | Grille de la bibliothèque | grille par symbole | ◐ | C | `Symbole.grille` (2,5 mm par défaut), pas de grille commune à la bibliothèque |
| E-05-058 | Importer un symbole seul | fichier YAML | ◐ | C | copie de fichier dans le profil ; pas d'import `.esl` (format fermé) |
| E-05-059 | Exporter des symboles | fichiers YAML | ◐ | C | idem |
| E-05-061 | Mettre à l'échelle une partie d'un symbole | non | ❌ | C | |
| E-05-062 | Copier et mettre à l'échelle une bibliothèque entière | non | ❌ | C | |
| E-05-063 | Problèmes trouvés à l'édition (points doublés, trous) | `biblio verifier` | ✅ | C | lot V6-1 : ports de même nom (doublons) et ports au même endroit (points doublés, erreur `bibliotheque.symbole`), points logiques sans port (avertissement) ; contrôle au chargement (`bibliotheque/controle.py`), pas à la fermeture d'un éditeur (E-05-049) |
| E-05-065 | Logique des points propre au symbole | non | ◐ | C | ports reliés aux points logiques de la définition ; pas de surcharge par symbole |
| E-05-066 | Propriétés de la bibliothèque (auteur, version…) | version du profil | ◐ | C | la version est celle du profil |
| E-05-067 | Propriétés posées avec le symbole | noyau | ◐ | C | cf. E-05-001 |
| E-05-068 | Agencements de propriétés par variante | non | ❌ | C | |
| E-05-069 | Placement des textes d'un point de connexion | non | ❌ | C | |
| E-05-070 | Changement de norme d'un projet | non | ❌ | C | aucun assistant ; on change de profil à la main (export XML puis import) |
| E-05-071 | Projet cible créé depuis le projet source | non | ❌ | C | suit E-05-070 |
| E-05-072 | Projet de base comme modèle du changement de norme | non | ❌ | C | les projets de base existent (inventaire § 1) mais pas pour ce changement |
| E-05-073 | Rotation et retournement au changement de norme | non | ❌ | C | suit E-05-070 |
| E-05-074 | Pages non tournées | non | ❌ | C | suit E-05-070 |
| E-05-075 | Échange du cadre | non | ❌ | C | suit E-05-070 |
| E-05-076 | Table des données de base à échanger | non | ❌ | C | suit E-05-070 |
| E-05-077 | Affectation individuelle des symboles | non | ❌ | C | suit E-05-070 |
| E-05-078 | Règles d'un échange de symbole | non | ❌ | C | suit E-05-070 |
| E-05-079 | Schéma d'affectation des symboles | non | ❌ | C | suit E-05-070 |
| E-05-080 | État d'une affectation | non | ❌ | C | suit E-05-070 |
| E-05-081 | Affectations retenues | non | ❌ | C | suit E-05-070 |
| E-05-082 | Étape structure | non | ❌ | C | suit E-05-070 |
| E-05-083 | Étape numérotation | non | ❌ | C | suit E-05-070 |
| E-05-084 | Choix des bibliothèques source et cible | non | ❌ | C | suit E-05-070 |
| E-05-122 | Ordre des onglets de l'assistant | non | ❌ | C | suit E-05-070 |
| E-05-089 | Vue d'ensemble d'installation avec boîtes de structure | non | ❌ | B | pas de boîte de structure ; les vues d'ensemble sont par appareil ; **reportée (lot B5)** : nouvel objet (boîte de structure) et sa vue d'ensemble d'installation ; plus d'une demi-journée |
| E-05-090 | Bornes en unifilaire | ? | ◐ | C | symboles unifilaires admis pour toute fonction ; désignation « bornier seul » non trouvée |
| E-05-091 | Câbles en unifilaire, compte des connexions utilisées | partiel | ◐ | C | définition de câble sur toute page ; compte des connexions en unifilaire non trouvé |
| E-05-094 | Représentation en faisceau | non | ❌ | C | |
| E-05-095 | Symboles de point de faisceau | non | ❌ | C | |
| E-05-096 | Contrôle des faisceaux | non | ❌ | C | |
| E-05-097 | Faisceau sur plusieurs pages | non | ❌ | C | |
| E-05-098 | Couleurs ou numéros de câble comme désignations de faisceau | non | ❌ | C | |
| E-05-123 | Pose des points de faisceau | non | ❌ | C | |
| E-05-099 | Automate en unifilaire | non vérifié | ◐ | C | points d'automate posés par symbole sur toute page ; pas de règle propre à l'unifilaire trouvée |
| E-05-101 | Connexions multipolaires définies sur un point unifilaire | non | ❌ | C | |
| E-05-102 | Règles de ces connexions | non | ❌ | C | |
| E-05-103 | Onglet « relier les appareils » | non | ❌ | C | |

## Présents (✅)

- E-05-003 : bibliothèque gérée hors des projets, réutilisée (bibliothèque du profil, chargée en base)
- E-05-007 : identifiant unique du symbole dans la bibliothèque (`Symbole.code`)
- E-05-008 : nom du symbole, cherché à la sélection (`Symbole.nom`, multilingue)
- E-05-009 : désignation des points et logique tenue par la définition (ports → points logiques)
- E-05-010 : bibliothèque liée au projet (le projet suit son profil, `tableau profil charger`)
- E-05-013 : aperçu des liaisons pendant la pose (repères d'alignement verts et roses, guide 04)
- E-05-017 : variantes A à H et variante image des contacts (`variantes`, `dessins`, `image_contacts`)
- E-05-019 : changer de variante pendant la pose (Tab, Maj+Tab, R, M)
- E-05-020 : variante image des contacts (`Symbole.image_contacts`)
- E-05-021 : remplacer le symbole d'un composant posé (`tableau symbole remplacer`)
- E-05-022 : remplacement limité aux symboles de même fonction et pas plus de points
- E-05-025 : mettre à jour les symboles depuis les données de base (rechargement du profil versionné)
- E-05-027 : macro de symbole (inventaire § 8, « Symbolmakro »)
- E-05-037 : créer une bibliothèque (une bibliothèque de profil est un dossier YAML)
- E-05-038 : bibliothèques affectées au projet (par son profil)
- E-05-057 : point d'insertion (origine du SVG) et point de transformation par variante (`transformations`)
- E-05-064 : propriétés du symbole (code, nom, définition)
- E-05-085 : représentation unifilaire (`representation: unifilaire`)
- E-05-086 : symbole choisi selon le type de page (guide 05, inventaire § 2)
- E-05-087 : type de page unifilaire
- E-05-088 : données partagées entre représentations (une seule fonction pour toutes ses représentations : rien à synchroniser)
- E-05-092 : nombre de conducteurs d'un symbole unifilaire (touche D, `conducteurs` de l'API)
- E-05-093 : schéma unifilaire faisable (pose et autoconnexion sur page unifilaire)
- E-05-100 : structures de réseau (topologie de bus, navigateur de bus, inventaire § 4)

## Hors cible (—)

- E-05-005 : bibliothèques spéciales verrouillées par l'éditeur du logiciel (boîtes, blindages : dessinés par le noyau de tableau)
- E-05-006 : centre d'insertion comme seul accès (contrainte d'interface d'EPLAN ; l'écart réel est E-05-011)
- E-05-041 : réorganiser le fichier de bibliothèque (compactage d'une base propriétaire ; tableau garde des fichiers texte)
- E-05-042 : import / export de fichiers `.esl` (format fermé)
- E-05-045 : plage des numéros de symbole (tableau identifie par code)
- E-05-050 : propriétés affichées en numéros dans l'éditeur de symboles (sans objet sans éditeur)
- E-05-060 : copier des symboles entre bibliothèques (copie de fichiers YAML)
- E-05-104 à E-05-109 : classes, énumérations, exceptions et actions de l'API .NET d'EPLAN
- E-05-110 : nouveaux symboles des bibliothèques d'EPLAN 2027 (contenu propriétaire)
- E-05-111 : alignement automatique en schéma P&I (hors périmètre : pas de fluide ni de P&I)
- E-05-112 à E-05-121 : API .NET d'EPLAN (bibliothèques, symboles, variantes, propriétés par numéro)
