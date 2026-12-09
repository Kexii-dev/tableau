# Écarts EPLAN : pages et graphisme (02)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. État de tableau relevé le 2026-12-08 dans le code (`src/tableau`) et la documentation (`docs/`), sans lancer de test ni de serveur.

Légende : ✅ présent et conforme ; ◐ partiel ; ❌ absent ; — hors cible ; ? non vérifié. Priorité (◐ et ❌ seulement) : A = rencontré chaque semaine en schéma ou en armoire, son absence bloque ou gêne nettement ; B = utile, moins fréquent ; C = rare, avancé ou confort.

## Comptes

| ✅ | ◐ | ❌ | — | ? | Total | A | B | C |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 28 | 36 | 64 | 25 | 1 | 154 | 0 | 5 | 95 |

## Écarts et points non vérifiés

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-02-001 | Navigateur de pages en arbre et en liste | Arbre des pages par structure, vue liste | ✅ | - | panneau Projet : bascule Arbre / Liste (lot V7-3) ; la liste (`afficherListePages`, `#pages-liste`) : page, description, type, colonnes au choix (structure, numéro, formulaire, échelle), tri, filtre, clic pour ouvrir, menu de la page ; le choix est retenu par utilisateur |
| E-02-002 | Niveaux d'arbre et type de page comme niveau | Arbre par structure, sans réglage | ❌ | C | suit E-03-013 |
| E-02-003 | Ordre des pages en sortie (liste ou arbre) | Un seul ordre (`Page.ordre`) | ◐ | C | pas d'option d'ordre de sortie distinct |
| E-02-005 | Menu des pages (couper, copier, coller, renuméroter, tableau…) | Nouvelle avant/après, ouvrir, onglet, renommer, propriétés, couper, copier, coller (Ctrl+X/C/V), numéroter, PDF de la structure, supprimer ; menu d'un niveau de structure (coller, numéroter) ; Maj+clic pour plusieurs pages | ✅ | - | lot « pages » (`couper_pages`, `copier_pages`, `coller_pages`, `numeroter_pages` de `editeur.js`) ; reste l'édition en tableau des pages (C) ([eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/pagebrowsergui_d_seitenuebersicht.htm)) |
| E-02-008 | Aperçu graphique de pages | Absent | ❌ | C | — |
| E-02-009 | Filtre de pages (schémas de filtre) | Absent | ❌ | C | pas de filtre dans l'arbre des pages |
| E-02-010 | Pages de documents externes (PDF, Word…) | Hyperliens et documents liés copiés à l'export | ◐ | B | pas de type de page « document externe » ; une fiche technique ne peut être rangée comme page du projet ; reportée (lot B9) : nouveau type de page et stockage de fichiers joints dans le projet (base, XML, PDF), plus d'une demi-journée |
| E-02-013 | Sous-pages (1.a, 1.A, 1.1) | Numéro libre, sans notion de sous-page | ◐ | C | pas de réglage de sous-page ni de tri propre |
| E-02-014 | Longueur minimale du nom de page (zéros de tête) | Absent | ❌ | C | — |
| E-02-016 | Supplément de numéro de feuille | Absent | ❌ | C | — |
| E-02-017 | Échelle de page | Pages d'implantation seulement | ◐ | C | `Page.echelle` « page d'implantation » ; pas sur les pages graphiques |
| E-02-018 | Grille par type de page | Grille de l'éditeur et son pas ; serveur sur 2,5 mm | ◐ | C | Affichage › Grille ; pas de grille mémorisée par page |
| E-02-019 | Cadre et formulaire par page | Cartouche choisi par page à la création | ◐ | C | `Page.cartouche` ; pas de changement de cadre relevé après création |
| E-02-020 | Date et auteur de dernière modification de la page | Dernière modification de la page lue au cartouche | ✅ | - | lot V6-3 : sources `page.modifie_le` et `page.modifie_par` (`valeurs_cartouche`, `resume_projets.derniere_modification_page`) : le plus récent de la page et de ses objets posés ; une suppression d'objet ne compte pas ; pas de date de modification manuelle |
| E-02-021 | Compter les pages par valeur de propriété | Absent | ❌ | C | — |
| E-02-022 | Numérotation des chemins (par page, projet, structure) | Colonnes du cadre, par page | ◐ | C | pas de numérotation continue sur le projet ni par structure |
| E-02-023 | Fenêtre des propriétés de page (une ou plusieurs) | Numéro, structure, description, type (page sans contenu de schéma), cadre, formulaire, échelle, vue, propriétés libres ; appareils de la page qui suivent sa structure | ✅ | - | `depot_pages.modifier_page`, `PATCH /pages/{id}`, `tableau page modifier` ; une page à la fois (plusieurs : numéroter, déplacer) ([eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/pagebrowsergui_h_seitenanlegen.htm)) |
| E-02-025 | Numéroter les pages (début, pas, garder les trous) | Sélection, structure ou projet ; départ, pas, garder l'intervalle, garder le texte, sous-pages (garder, à la suite, principales), par structure ; aperçu avant → après, noms pris marqués | ✅ | - | `depot_pages.numeroter_pages`, `POST /projets/{id}/numeroter-pages`, `tableau page numeroter` ([eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/pagebrowsergui_d_seitennummerierung.htm)) |
| E-02-026 | Copier des pages dans le projet (adapter la structure) | Copier, couper, coller dans l'arborescence ; fenêtre « adapter la structure » (structure d'arrivée, premier numéro ou numéros, mode d'insertion des repères), aperçu | ✅ | - | `depot_pages.copier_pages`, `deplacer_pages` (macro de page sans lien) ; pas d'écrasement d'une page de même nom ni d'onglet des DT ([eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/pagebrowsergui_h_seitenkopieren.htm)) |
| E-02-028 | Règles de structure à la copie | Repères du fichier repris tels quels | ◐ | C | pas de règle descriptif / absent (voir E-03-011) |
| E-02-029 | Revenir à la structure d'origine | Absent | ❌ | C | — |
| E-02-031 | Fichiers référencés copiés dans le projet | Documents liés copiés dans le zip du PDF | ◐ | C | `--documents` de l'export PDF ; pas de rangement dans le projet |
| E-02-119 | Fenêtre « adapter la structure » (pages, repères) | Structure et numéro de première page à l'insertion d'une macro de page | ◐ | B | `structure`, `numero` de `POST /pages/{id}/macros` ; pas de table source → cible ni de repères d'appareils à adapter ; reportée (lot B9) : la table source → cible par aspect et les repères à adapter demandent un aperçu propre aux macros ; la copie de pages (E-02-026, E-02-027) couvre déjà le cas courant |
| E-02-033 | Surbrillance et info-bulle au survol | Non vérifié sur la page | ? | - | survol des objets du dessin non relevé dans `editeur.js` lors de cette lecture |
| E-02-034 | Curseur clavier par pas | Absent | ❌ | C | flèches non câblées sur la page |
| E-02-035 | Sauts du curseur (point d'insertion suivant…) | Absent | ❌ | C | — |
| E-02-036 | Liste et personnalisation des raccourcis | Liste (Aide › Raccourcis clavier), sans personnalisation | ◐ | C | pas de touches modifiables |
| E-02-038 | Retour et avance de vue | Absent | ❌ | C | — |
| E-02-040 | Systèmes de coordonnées par type de page | Millimètres partout (mm réels en implantation) | ◐ | C | pas de coordonnées logiques en pas de grille |
| E-02-041 | Point de base des coordonnées | Absent | ❌ | C | — |
| E-02-042 | Effets de l'échelle de page | Implantation à l'échelle | ◐ | C | voir E-02-017 |
| E-02-044 | Taille du pas du curseur | Absent | ❌ | C | suit E-02-034 |
| E-02-045 | Saisie de coordonnées (absolues, relatives, polaires) | Absent | ❌ | C | — |
| E-02-046 | Boîte de saisie au curseur | Absent | ❌ | C | — |
| E-02-047 | Accrochage aux objets | Aimant sur les points de connexion et alignements | ◐ | C | `aimant_schema.js`, `aimant_implantation.js` ; pas d'accrochage aux milieux, centres, intersections du dessin libre |
| E-02-048 | Accrochage rapide (touche Q) | Absent | ❌ | C | — |
| E-02-049 | Mode conception et mode orthogonal | Lignes de liaison orthogonales par défaut, obliques admises | ◐ | C | pas de bascule ortho du dessin libre |
| E-02-050 | Commutateurs d'affichage | Grille, nuages, thème | ◐ | C | voir la liste du menu Affichage |
| E-02-051 | Groupes d'objets | Absent | ❌ | C | — |
| E-02-055 | Pivoter et retourner | Symboles par variantes A à H, textes à tout angle | ◐ | C | formes du dessin libre sans rotation libre |
| E-02-056 | Mise à l'échelle et étirement | Absent | ❌ | C | — |
| E-02-057 | Couper, prolonger, congé, chanfrein | Absent | ❌ | C | — |
| E-02-058 | Blocs graphiques | Absent | ❌ | C | — |
| E-02-059 | Convertir un composant en graphique | Absent | ❌ | C | — |
| E-02-060 | Images d'arrière-plan | Absent | ❌ | C | pas de calques ni d'images |
| E-02-061 | Copier et appliquer un format | Absent | ❌ | C | — |
| E-02-062 | Formes de base (ligne, polyligne, polygone, rectangle, cercle, arc…) | Ligne, polyligne, polygone, rectangle, cercle, ellipse | ◐ | C | `TYPES_OBJET_GRAPHIQUE` : pas d'arc ni de secteur |
| E-02-063 | Lignes perpendiculaires et tangentes | Absent | ❌ | C | — |
| E-02-064 | Splines | Converties en polylignes à l'import DXF | ◐ | C | `db/depot_dxf.py` ; pas de spline dessinée |
| E-02-065 | Sortes de textes (libre, propriété, spécial, de chemin) | Textes libres, textes de propriétés, textes spéciaux | ✅ | B | lot V5-3 : **texte spécial** (« Sondertext ») = objet graphique `special` dont `contenu` est la source d'une propriété (celles des champs du cartouche : `page.page_x_sur_n`, `projet.titre`, `projet.<propriété>`, `structure.+`, `revision.indice`…), valeur à jour au rendu hors cartouche (SVG, PDF, DXF), hauteur, angle, alignement, ni traduit ni saisi ; Insertion › Texte spécial, <kbd>E</kbd> change la source ; `GET /pages/{id}/sources_texte`, `type: special` de `POST /pages/{id}/objets`, `tableau page dessin … special X Y --texte SOURCE` ; macros, XML, instantané ; le texte de fonction de chemin reste E-02-072 (reportée) |
| E-02-066 | Boîtes d'alignement des textes | Absent | ❌ | C | — |
| E-02-067 | Accrochage des textes, déplacement des textes de propriétés | Disposition et décalage des textes de propriétés | ◐ | C | « Disposition des textes… », « Décaler les textes » ; pas d'accrochage d'un texte à un autre |
| E-02-068 | Fichiers image (JPG, PNG…) | Logo SVG de la page de garde seulement | ◐ | B | `logo` du formulaire (`standard/schema.py`) ; pas d'image posée sur une page ; reportée (lot B9) : stockage des images (base, XML, PDF/A, DXF) à décider, plus d'une demi-journée |
| E-02-070 | Codes QR | Absent | ❌ | C | — |
| E-02-071 | Réglages de l'éditeur | Thème, grille, langue | ◐ | C | pas de pages de réglages par projet et utilisateur comme EPLAN |
| E-02-126 | Format des éléments graphiques | Épaisseur, style de trait, remplissage | ◐ | C | pas de couleur ni de calque (`ObjetGraphique`) |
| E-02-127 | Onglet texte : texte de chemin, traduction | Parties exclues de la traduction `{{…}}` | ◐ | C | pas de drapeau « texte de fonction de chemin » |
| E-02-072 | Texte de fonction de chemin (repli du texte de fonction) | Absent | ❌ | B | chaque fonction porte son texte ; pas de texte de chemin hérité par les fonctions sans texte ; reportée (lot B9) : règles de recherche par chemin et par type d'objet (E-02-073 à E-02-077), plus d'une demi-journée |
| E-02-073 | Règle de recherche du texte de chemin | Absent | ❌ | C | suit E-02-072 |
| E-02-074 | Comportement à la pose, au retrait, à la coupe | Absent | ❌ | C | suit E-02-072 |
| E-02-075 | Portée de l'évaluation | Absent | ❌ | C | suit E-02-072 |
| E-02-076 | Règles de recherche par objet (câbles, bornes…) | Absent | ❌ | C | suit E-02-072 |
| E-02-077 | Insérer et modifier un texte de chemin | Absent | ❌ | C | suit E-02-072 |
| E-02-078 | Cotes (valeur, lignes, flèches) | Cotes automatiques de l'implantation seulement | ◐ | B | `cotes` de la page d'implantation ; pas d'outil de cotation libre ; reportée (lot B9) : outil de cotation complet (E-02-079 à E-02-086), plus d'une demi-journée |
| E-02-079 | Cotes linéaires et alignées | Absent | ❌ | C | suit E-02-078 |
| E-02-080 | Cotes continues, incrémentales, en ligne de base | Absent | ❌ | C | suit E-02-078 |
| E-02-081 | Cotes angulaires et de rayon | Absent | ❌ | C | suit E-02-078 |
| E-02-082 | Cote depuis le milieu de deux points | Absent | ❌ | C | suit E-02-078 |
| E-02-083 | Modifier une cote | Absent | ❌ | C | suit E-02-078 |
| E-02-084 | Options de valeur de cote | Absent | ❌ | C | suit E-02-078 |
| E-02-085 | Options des lignes de cote et d'attache | Absent | ❌ | C | suit E-02-078 |
| E-02-086 | Réglages de cotation du projet | Absent | ❌ | C | suit E-02-078 |
| E-02-087 | Édition des textes sur place | Fenêtre « Modifier le texte… » (touche E), F2 pour le repère | ◐ | C | pas d'édition dans le dessin |
| E-02-088 | Tab d'un texte au suivant | Absent | ❌ | C | suit E-02-087 |
| E-02-089 | Limites de l'édition directe | — | ◐ | C | suit E-02-087 |
| E-02-090 | Propriétés éditables sur place | Absent | ❌ | C | suit E-02-087 |
| E-02-091 | Diagrammes de séquence (VDI 3260, GRAFCET) | Absent | ❌ | C | — |
| E-02-092 | Symboles spéciaux et représentation « fonctionnelle » | Absent | ❌ | C | suit E-02-091 |
| E-02-093 | Placer fonctions et macros sur ces feuilles | Absent | ❌ | C | suit E-02-091 |
| E-02-094 | Dessiner la séquence | Absent | ❌ | C | suit E-02-091 |
| E-02-095 | Éléments GRAFCET | Absent | ❌ | C | suit E-02-091 |
| E-02-096 | Réglages des feuilles de séquence | Absent | ❌ | C | suit E-02-091 |
| E-02-097 | Calques (visibilité, impression, aspect) | Pas de calques de projet | ❌ | C | calques fixes à l'export DXF seulement (`exports/dxf.py`) |
| E-02-098 | Propriétés et noms des calques | Absent | ❌ | C | suit E-02-097 |
| E-02-099 | Calques standard | Absent | ❌ | C | suit E-02-097 |
| E-02-100 | Visibilité par élément | Absent | ❌ | C | suit E-02-097 |
| E-02-101 | Créer, renommer, supprimer des calques | Absent | ❌ | C | suit E-02-097 |
| E-02-102 | Trouver l'usage d'un calque | Absent | ❌ | C | suit E-02-097 |
| E-02-103 | Fichiers de configuration de calques | Absent | ❌ | C | suit E-02-097 |
| E-02-104 | Fenêtre de choix du calque | Absent | ❌ | C | suit E-02-097 |
| E-02-105 | Calques en DXF et DWG | Calques fixes à l'export, filtre de calques à l'import | ◐ | C | `exports/dxf.py`, `db/depot_dxf.py` ; pas de correspondance avec des calques de projet |
| E-02-106 | Nouvelle fenêtre de choix de calque (2027) | Absent | ❌ | C | suit E-02-097 |
| E-02-107 | Action `changelayer` | Absent | ❌ | C | suit E-02-097 |
| E-02-145 | Vues de modèle 3D sur une page | Vue 3D de l'armoire dans l'éditeur, pas sur une page | ◐ | C | `visionneuse3d.js`, export glTF et STEP ; pas de vue 3D posée sur une page imprimable |
| E-02-149 | Propriétés d'une ligne (flèches, angle) | Flèches au début, à la fin, aux deux bouts | ✅ | - | lot V6-3 : `ObjetGraphique.fleches` (migration 0080), touche D › Flèches, `--fleches`, `PATCH /objets/{id}` ; pointes pleines dans le SVG (PDF, DXF) ; l'angle se règle par les points |
| E-02-150 | Propriétés d'un cercle, arc, secteur | Cercle seulement | ◐ | C | pas d'arc ni de secteur |
| E-02-151 | Propriétés d'une ellipse (demi-axes, angle) | Ellipse sans rotation | ◐ | C | pas d'angle d'ellipse (`ObjetGraphique`) |
| E-02-152 | Propriétés d'une polyligne (segments) | Sommets, fermée, îlots | ◐ | C | pas de liste de segments éditable |
| E-02-154 | Propriétés d'une spline | Absent | ❌ | C | suit E-02-064 |
| E-02-121 | Réglages projet : édition graphique | Représentation des nœuds (point ou T) | ◐ | C | `liaisons.noeuds` du standard ; autres réglages absents |
| E-02-122 | Réglages utilisateur 2D (fond, couleurs) | Thème clair ou sombre, page blanche | ◐ | C | pas de fond noir de page |
| E-02-123 | Réglages utilisateur 3D | Visionneuse 3D sans réglages | ◐ | C | `visionneuse3d.js` |
| E-02-124 | Fenêtre de propriétés à l'insertion | Absent | ❌ | C | — |
| E-02-125 | Polices autorisées | Absent | ❌ | C | police imposée par le rendu |
| E-02-128 | Format de texte : alignement, police, interligne, langue | Alignement gauche, centre, droite, hauteur, angle | ◐ | C | `ObjetGraphique.alignement` : pas d'alignement vertical, de police, d'interligne |
| E-02-129 | Cadre de texte et ligne de rappel | Absent | ❌ | C | — |
| E-02-130 | Réglages de la boîte d'alignement | Absent | ❌ | C | suit E-02-066 |
| E-02-131 | Unité affichée et format des nombres | Absent | ❌ | C | — |
| E-02-132 | Accrochage, centrage, format de date, QR d'un texte | Absent | ❌ | C | — |

## Présent et conforme (✅)

- E-02-004 : Longueurs maximales des noms de page (`Page.numero` `String(20)`, `db/schemas.py`)
- E-02-006 : Ouvrir une page, page suivante / précédente (guide `02-ecran.md`)
- E-02-007 : Un seul éditeur par page (verrou) (`db/verrous.py`, `prendreVerrou`)
- E-02-011 : Le type de page décide de l'évaluation (`Page.type`, guide `03-projets-et-pages.md`)
- E-02-012 : Nom de page complet et identifiant (`nom_page`, `db/depot_schemas.py`)
- E-02-015 : Description de page multilingue (`Page.nom` (dict), `PATCH /pages/{id}`)
- E-02-024 : Supprimer des pages (`supprimer_page`, Fichier › Supprimer la page…)
- E-02-027 : Copier des pages entre projets (lot B9 : `copier_pages(…, source=)`, `source` de `POST /projets/{id}/copier-pages`, `page copier --depuis`, coller les pages dans un autre projet ouvert ; même profil)
- E-02-030 : Macros de page depuis le navigateur (`tableau macro`, `POST /projets/{id}/macros` (macro de page))
- E-02-032 : Zone visible de la page (cadre) (gabarit de cartouche)
- E-02-037 : Annuler et rétablir (`db/annulation.py`, guide `16-annuler.md`)
- E-02-039 : Zoom et déplacement (guide `02-ecran.md`)
- E-02-120 : Éditeur au clavier, commandes interruptibles (guide `02-ecran.md`)
- E-02-043 : Grilles et accrochage (Affichage › Grille, `aimant_schema.js`)
- E-02-052 : Sélection (clic, Ctrl, cadre) (sélection multiple Ctrl, Maj)
- E-02-053 : Copier, couper, coller, dupliquer, supprimer, déplacer (`depot_presse_papiers.py`, Édition)
- E-02-054 : Aligner, répartir, ordonner (`a_aligner_*`, `a_repartir_*` de `editeur.js`)
- E-02-069 : Hyperliens (`ObjetGraphique.lien`, inventaire § 9)
- E-02-108 : Le cadre donne papier, colonnes, lignes, origine (`standard/schema.py`, `schemas/geometrie.py`)
- E-02-153 : Propriétés d'un rectangle (`ObjetGraphique` (largeur, hauteur, rempli))

## Hors cible (—)

- E-02-109 : Liste des propriétés du cadre (API) (API .NET d'EPLAN)
- E-02-110 : Objet `Page` (API) (API .NET d'EPLAN)
- E-02-111 : Filtres de pages et de placements (API) (API .NET d'EPLAN)
- E-02-112 : Types de documents (API) (API .NET d'EPLAN)
- E-02-113 : Calques graphiques (API) (API .NET d'EPLAN)
- E-02-114 : Classes des éléments graphiques (API) (API .NET d'EPLAN)
- E-02-115 : Structures de géométrie (API) (API .NET d'EPLAN)
- E-02-116 : Placements et groupes (API) (API .NET d'EPLAN)
- E-02-117 : Groupe de cote (API) (API .NET d'EPLAN)
- E-02-118 : Action d'impression (action de l'API .NET ; tableau imprime par son PDF)
- E-02-133 : Autres classes graphiques (API) (API .NET d'EPLAN)
- E-02-134 : Classe `Page` : listes, identité, protection (API) (API .NET d'EPLAN)
- E-02-135 : Exceptions de nom de page (API) (API .NET d'EPLAN)
- E-02-136 : Visibilité des placements (API) (API .NET d'EPLAN)
- E-02-137 : Stylo et couleurs (API) (API .NET d'EPLAN)
- E-02-138 : Arc, cercle, ellipse (API) (API .NET d'EPLAN)
- E-02-139 : Ligne, polyligne, spline, rectangle (API) (API .NET d'EPLAN)
- E-02-140 : Objets de cote (API) (API .NET d'EPLAN)
- E-02-141 : Objets texte (API) (API .NET d'EPLAN)
- E-02-142 : Énumérations de texte (API) (API .NET d'EPLAN)
- E-02-143 : Image et QR (API) (API .NET d'EPLAN)
- E-02-144 : Calques (API) (API .NET d'EPLAN)
- E-02-146 : Classe d'impression (API) (API .NET d'EPLAN)
- E-02-147 : Objet cadre (API) (API .NET d'EPLAN)
- E-02-148 : Propriétés de page (API) (API .NET d'EPLAN)
