# Écarts EPLAN : fonctions et appareils (04-devices)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. Vérifié dans tableau le 2026-12-08 par lecture du code et de la doc (aucun test ni serveur lancé).

Remarque de fond : tableau travaille **appareil d'abord**. On crée l'appareil (depuis un article, ou vide), puis on pose ses fonctions depuis le navigateur d'appareils ; un symbole ne se pose jamais seul (`POST /pages/{id}/placements` exige `fonction`, `src/tableau/api_schemas.py`). EPLAN permet aussi de travailler **symbole d'abord** par son centre d'insertion : on pose un symbole, l'appareil naît avec un repère proposé. C'était l'écart le plus visible de ce fichier (lignes A) ; comblé par le lot « pose symbole d'abord » (`tableau.db.depot_pose`, centre d'insertion de l'éditeur). Les lignes qui décrivent l'API .NET ou les actions d'EPLAN sont « — » : tableau expose les mêmes fonctions par son API HTTP et sa CLI.

## Comptes

| ✅ | ◐ | ❌ | — | ? | Total |
|---|---|---|---|---|---|
| 48 | 39 | 53 | 27 | 1 | 168 |

| Prio A | Prio B | Prio C |
|---|---|---|
| 0 | 6 | 87 |

## Écarts (◐, ❌, ?)

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-04-001 | Centre d'insertion : une entrée pour symboles, appareils, macros | centre d'insertion (onglet Insertion de l'éditeur) | ✅ | A | onglet **Insertion** du panneau gauche : symboles de la bibliothèque du type de la page (par définition de fonction), articles (par catégorie), macros (par type), recherche et favoris ; un clic arme la pose (symbole d'abord, article → appareil avec l'article, macro → insertion) ; Insertion › Symbole…, Insertion › Centre d'insertion… (`src/tableau/editeur/editeur.js`, `armerSymbole`). Pas de fil d'Ariane (E-04-002). [eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/insertergui_d_einfuegezentrum.htm) |
| E-04-076 | Ajouter des fonctions de quatre façons (symbole, macro, appareil, navigateur) | par symbole ✅, macro ✅, appareil depuis article ✅, navigateur ◐ | ✅ | A | poser un symbole sans appareil crée la fonction et l'appareil (`tableau.db.depot_pose.poser_symbole`, `POST /pages/{id}/placements` sans `fonction`, `tableau symbole placer` sans repère) ; repère existant : fonction libre de l'article reprise, sinon fonction auxiliaire ajoutée. [eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/xfctdefbrowsergui_h_funktioneneinfuegen.htm) |
| E-04-002 | Fil d'Ariane et navigation clavier du centre d'insertion | non | ❌ | C | dépend de E-04-001 |
| E-04-003 | Poser par glisser, double-clic, Entrée ; pose répétée jusqu'à Échap | glisser, clic, Entrée, pose en série | ✅ | B | lot B5 : une ligne du centre d'insertion se **glisse** sur la page (symbole ou article posé sous le pointeur, puis l'outil reste armé), Entrée vaut un clic ; pose en série jusqu'à Échap (E-05-012) ; glisser-déposer des fonctions du navigateur (guide 04). [eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/insertergui_h_objekteeinfuegen.htm) |
| E-04-005 | Liste des derniers objets insérés | non | ❌ | C | aucun « récent » hors projets récents |
| E-04-006 | Favoris | étoile du centre d'insertion | ✅ | B | étoile ☆ devant chaque ligne du centre d'insertion, entrée « Favoris » du choix Afficher ; gardés par utilisateur (mémo du navigateur web, pas par projet, comme EPLAN) ; pas de plafond de 5000 (`favorisInsertion`, `editeur.js`). [eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/insertergui_h_favoritendefinieren.htm) |
| E-04-007 | Étiquettes (tags) sur symboles, appareils, macros | non | ❌ | C | |
| E-04-008 | Gestion des étiquettes | non | ❌ | C | |
| E-04-009 | Export / import des favoris et étiquettes | non | ❌ | C | |
| E-04-010 | Recherche avec opérateurs dans tous les types d'objets | centre d'insertion, genre « Tout » | ✅ | B | lot B5 : espace ET, `\|` OU, `-mot` NON, `*` `?` jokers, `"terme exact"`, casse et accents ignorés (`recherche_insertion.js`) ; genre **Tout** : symboles, articles et macros ensemble. Pas d'étiquettes `t:` (E-04-007) ni de Data Portal (—). [eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/insertergui_k_suchen.htm) |
| E-04-011 | Propriétés cherchées par type d'objet | partiel | ◐ | C | articles cherchés par référence, désignation, fabricant (`tableau biblio chercher`) |
| E-04-012 | Schémas de personnalisation du centre d'insertion | non | ❌ | C | |
| E-04-013 | Tuiles d'aperçu et table d'informations | non | ❌ | C | la sélection de symboles est une liste sans aperçu |
| E-04-153 | Raccourcis Ins, Alt+Ins, M | non | ❌ | C | dépend de E-04-001 |
| E-04-155 | Affectations dans la gestion des étiquettes | non | ❌ | C | |
| E-04-018 | Appareils généraux et spéciaux ; appareil général posé par la sélection de symboles | appareils créés depuis le navigateur ou à la pose d'un symbole | ✅ | B | repère proposé à la création et à la pose (numérotation en ligne, `depot_pose`) |
| E-04-021 | Fenêtre « repère complet » | renommer + structure | ◐ | C | « Renommer le repère… » et structure dans « Propriétés de l'appareil » ; pas de fenêtre qui recompose le repère complet champ par champ |
| E-04-022 | Repère proposé, « trouver un nouveau repère » (Ctrl+N) | proposé à la création, nouveau repère d'un appareil existant | ✅ | C | lot V6-1 : bouton « Trouver un nouveau repère » du champ de « Renommer le repère… » (Ctrl+N d'EPLAN, réservé par les navigateurs) : prochain compteur libre de sa lettre dans sa structure, folio du repère actuel gardé (`depot_reperes.nouveau_repere`, `GET /appareils/{id}/nouveau_repere`, `tableau appareil nouveau-repere [--renommer]`) |
| E-04-023 | Sous-classes d'identifiants | lettres de classe seulement | ❌ | C | `LettreClasse` du standard, sans sous-classe |
| E-04-027 | Quels objets reprennent le repère de quels autres | symboles, boîtes | ◐ | C | reprise faite pour les symboles et boîtes noires ; non vérifié pour bornes, broches, points d'automate |
| E-04-029 | Déplacer en gardant le repère complet d'origine (Maj) | non | ❌ | C | l'imbrication est recalculée après chaque déplacement |
| E-04-030 | Désignations des points : jeu par défaut et liste de jeux | désignations du modèle de fonctions | ◐ | B | marquages tirés de l'article (`GabaritPoint`) ; pas de liste de jeux de désignations par définition de fonction ; **reportée (lot B5)** : demande d'étendre le schéma de la bibliothèque (jeux de désignations par définition, choix à la pose et à l'affectation d'article) et une décision sur la priorité article ↔ schéma ; plus d'une demi-journée |
| E-04-031 | Reprise des désignations de points (compatibilité) | non | ❌ | C | |
| E-04-032 | Fonctions graphiques et externes | normale, externe, graphique | ✅ | B | lot B5 : type de représentation `graphique` (`depot_projets.regler_representation`, `PATCH /fonctions/{id}/representation`, `tableau appareil representation`, case « Représentation graphique » du menu de la fonction) ; évaluée comme une externe (hors liste de liaisons, contrôles, nomenclature), marquée « graph. ». Pas de couleur propre réglable. [eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/devicetaggui_k_grafischeschaltzeichen.htm) |
| E-04-033 | Type de représentation d'une connexion | externe ✅ | ◐ | C | `DefinitionLiaison.externe` ; pas les autres valeurs (multipolaire, unifilaire, vue d'ensemble…) |
| E-04-035 | Onglet fonction : textes (texte de fonction, caractéristiques, gravure…) | libellé + propriétés libres | ◐ | B | texte de fonction et libellé ✅ ; pas de texte de gravure, pas de texte de fonction automatique, caractéristiques techniques seulement en propriété libre ; **reportée (lot B5)** : décision métier attendue (quels textes — gravure, lieu de montage descriptif, caractéristiques — et dans quels rapports ou étiquettes) ; aujourd'hui en propriété libre |
| E-04-038 | Onglet symbole / définition de fonction | remplacer le symbole ✅ | ◐ | C | changer la définition d'une fonction posée : non trouvé |
| E-04-039 | Fonction de sécurité, drapeaux de signal | non | ❌ | C | |
| E-04-040 | Agencements des propriétés (Eigenschaftenanordnungen) | « Disposition des textes », « Décaler les textes » | ◐ | C | quelques réglages (référence écrite, vertical, remise en place) ; pas d'agencement nommé et réutilisable |
| E-04-041 | Fenêtre de configuration des agencements | non | ❌ | C | |
| E-04-042 | Onglet Affichage : propriétés posées | partiel | ◐ | C | choix limité des textes affichés (cf. E-04-040) |
| E-04-043 | Image des contacts réglée par appareil | image fixe sous la bobine | ◐ | C | aucun réglage de position ni par appareil (guide 08) |
| E-04-044 | Image ou code QR d'une donnée d'article au symbole | non | ❌ | C | |
| E-04-046 | Échanger les repères de deux appareils | « Échanger les repères » | ✅ | B | lot B5 : `depot_reperes.echanger_reperes` (repère complet, structure comprise, subordonnés suivent, une opération annulable), `POST /appareils/{id}/echanger`, `tableau appareil echanger`, menu contextuel de deux appareils (navigateur ou page). [eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/devicetaggui_h_bmtauschen.htm) |
| E-04-048 | Réunir des composants sous un même repère complet | non | ❌ | C | |
| E-04-049 | Synchroniser les textes de fonction | non | ❌ | C | |
| E-04-050 | Réglages : synchronisation, macros et accessoires à l'insertion | accessoires ✅ | ◐ | C | accessoires ajoutés à la nomenclature ; pas d'options de synchronisation |
| E-04-051 | Réglages : majuscules des repères, désignations… | non trouvé | ❌ | C | |
| E-04-052 | Réglage utilisateur : désignations dans l'affectation d'appareil | non | ❌ | C | |
| E-04-053 | Onglet Format (calque, invisible…) | non | ❌ | C | pas de calques |
| E-04-156 | Créer et enregistrer un agencement | non | ❌ | C | |
| E-04-157 | Moyens d'affecter / remettre un agencement | « Remettre les textes à leur place » | ◐ | C | |
| E-04-158 | Fenêtre d'enregistrement d'agencement | non | ❌ | C | |
| E-04-159 | Export des agencements | non | ❌ | C | |
| E-04-160 | Réglages d'affichage d'une propriété posée | non | ❌ | C | |
| E-04-054 | Protection contre les modifications | non | ❌ | B | verrous d'écriture temporaires (`db/verrous.py`) et révision figée seulement ; rien qui protège durablement une page ou une fonction ; **reportée (lot B5)** : une protection durable doit être vérifiée dans chaque écriture (pages, fonctions, macros, imports, annulation) ; plus d'une demi-journée |
| E-04-056 | Fenêtre « Configurer la protection » | non | ❌ | C | |
| E-04-057 | Protection manuelle | non | ❌ | C | |
| E-04-058 | Protection d'appareil | non | ❌ | C | |
| E-04-059 | Effets de la protection d'appareil | non | ❌ | C | |
| E-04-060 | Activer la protection d'appareil | non | ❌ | C | |
| E-04-061 | Fonctions auxiliaires non placées gérées par la principale | appareil porteur | ◐ | C | les fonctions appartiennent à l'appareil (copie : extrait de macro) ; option explicite absente |
| E-04-063 | Réglages de syntaxe par composant du repère | `syntaxe_produit`, préfixes, exemples | ◐ | C | une syntaxe produit et des préfixes globaux ; pas de règles par bloc de structure |
| E-04-066 | Échelle d'une boîte | ? | ? | C | pas trouvé de réglage d'échelle des pages de schéma ; non vérifiable sans lancer l'éditeur |
| E-04-070 | Boîtes en polyligne | non | ❌ | C | boîtes noires rectangulaires seulement |
| E-04-071 | Champs de la boîte d'appareil | repère, texte, points | ◐ | C | pas de texte de gravure ni de lieu de montage descriptif |
| E-04-075 | Définitions générales remplaçables par une définition de leur groupe | non | ❌ | C | |
| E-04-077 | Surcharger une définition par composant | propriétés libres | ◐ | C | `Fonction.proprietes` ; pas de surcharge des valeurs de la définition |
| E-04-079 | Logique des points par fonction | points logiques | ◐ | C | points d'un même point logique reliés (`depot_schemas.py` l. 1759) ; pas de table de logique par point (type, transfert, source/cible) |
| E-04-080 | Syntaxe de transfert de la logique | partiel | ◐ | C | bornes et paires de broches traversantes (`TYPES_TRAVERSANTS`) |
| E-04-082 | Fenêtre des définitions de fonction | YAML du profil | ◐ | C | définitions écrites dans la bibliothèque du profil, pas de fenêtre |
| E-04-084 | Créer une fonction non placée depuis le navigateur | « Nouvelle fonction… » | ✅ | B | lot B5 : définition quelconque du profil (`depot_projets.nouvelle_fonction`, `POST /appareils/{id}/fonctions`, `GET /profils/{code}/definitions`, `tableau appareil fonction`) ; bornes, conducteurs, broches gardent leur commande. Pas de nouvel appareil créé par un repère saisi ici (« Nouvel appareil… » le fait). [eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/navigatorgui_h_funktionenanlegen.htm) |
| E-04-085 | Plusieurs fonctions d'après un motif de numérotation | bornes, broches, points en série | ◐ | C | `bornier bornes`, `fiche broches`, `automate points` ; pas pour une définition quelconque |
| E-04-088 | Affecter les données d'une fonction du navigateur à un composant | non | ❌ | C | |
| E-04-090 | Autres entrées du menu du navigateur | numéroter, supprimer, aller à | ◐ | C | pas de marque de révision ni de liste de résultats |
| E-04-091 | Appareils mécaniques en implantation | articles placés en implantation | ◐ | C | `implantation placer` place l'article d'un appareil ; pas de définition « mécanique » |
| E-04-092 | Deux approches de travail (appareil d'abord / schéma d'abord) | appareil d'abord et symbole d'abord (E-04-076) | ◐ | B | pas d'import d'une liste d'appareils prévue ; **reportée (lot B5)** : dépend de la liste d'appareils de pré-planification (E-04-094) ; plus d'une demi-journée |
| E-04-094 | Liste d'appareils surveillée (pré-planification) | non | ❌ | C | |
| E-04-095 | Édition de la liste d'appareils | non | ❌ | C | |
| E-04-096 | Modules et groupes d'appareils | ensembles d'articles | ◐ | C | `Article.est_ensemble`, `composition` ; pas de groupe d'appareils |
| E-04-097 | Insérer un appareil : première représentation, article, fonctions en une action | deux étapes | ◐ | B | « Nouvel appareil… » puis pose ; pas de choix d'une macro de l'article à l'insertion ; **reportée (lot B5)** : pose enchaînée des fonctions d'un appareil avec choix de macro (Retour arrière, N, Espace) : gros changement de l'outil de pose ; plus d'une demi-journée |
| E-04-099 | Choix d'une macro d'après les fonctions de l'appareil | non | ❌ | C | |
| E-04-101 | Transfert du repère de fiche et de la voie | non vérifié | ❌ | C | aucune règle trouvée |
| E-04-102 | Sélection d'articles vs sélection d'appareils | sélection d'articles seulement | ◐ | C | cf. E-04-113 |
| E-04-103 | Articles stockés dans le projet, limites | bibliothèque du profil | ◐ | C | les articles restent dans le profil versionné ; pas de copie projet |
| E-04-104 | Mettre à jour / synchroniser les articles du projet | rechargement du profil | ◐ | C | le projet lit la bibliothèque chargée (`tableau biblio charger`) ; pas de comparaison projet ↔ base |
| E-04-105 | Reporter les nouvelles données d'appareil après mise à jour | changer d'article | ◐ | C | `automate changer-article`, `cable changer-article` reprennent les points ; pas de report général |
| E-04-106 | Fenêtre de sélection d'articles | liste à saisie | ◐ | B | « Nouvel appareil… » et « Changer d'article… » proposent les articles par texte ; pas d'arbre, de colonnes ni de filtres ; **reportée (lot B5)** : fenêtre à arbre, colonnes, filtres et comparaison : gros morceau d'interface ; l'atelier d'articles couvre en partie la consultation |
| E-04-107 | Filtres et recherche de la sélection d'articles | texte | ◐ | C | |
| E-04-108 | Présélection d'articles | non | ❌ | C | |
| E-04-109 | Ajouter / échanger un article depuis la nomenclature | depuis l'appareil | ◐ | C | `appareil article`, « Changer d'article… » ; pas depuis un navigateur de nomenclature |
| E-04-112 | Fenêtre de conflit article / données techniques | non | ❌ | C | |
| E-04-113 | Sélection d'appareils (par les caractéristiques techniques) | « Sélection d'appareils… » | ✅ | B | lot B5 : `depot_selection.selection_appareils` — mêmes définitions, puis articles qui les couvrent, puis même groupe (type de fonction) ; `GET /appareils/{id}/selection`, `tableau appareil selection`, menu contextuel de l'appareil. Pas de tableau d'aperçu des gabarits ni d'alerte de désignations changées (E-04-114 à E-04-116). [eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/partselectiongui_k_vorgehensweise.htm) |
| E-04-114 | Fenêtre de sélection d'appareils | non | ❌ | C | |
| E-04-115 | Filtre automatique de la sélection d'appareils | non | ❌ | C | |
| E-04-116 | Réglages de la sélection d'appareils | non | ❌ | C | |
| E-04-117 | Sélection multiple, appareils et modules | édition en masse de l'article ✅ | ◐ | C | « article en masse » (inventaire § 4) ; pas de sélection d'appareils |
| E-04-118 | Réglages de la sélection d'articles | non | ❌ | C | |
| E-04-121 | Générer un article depuis le schéma | câble seulement | ◐ | C | `tableau cable article` (« Artikel erzeugen ») ; rien pour un appareil quelconque |
| E-04-122 | Effacer des propriétés d'articles stockées (prix…) | non | ❌ | C | |
| E-04-123 | Point de définition d'article | non | ❌ | C | |
| E-04-124 | Variantes d'article (relais multifonction) | non | ❌ | C | |
| E-04-161 | Choix de la source de données | non | ❌ | C | |
| E-04-162 | Comparer des articles | non | ❌ | C | |
| E-04-163 | Schémas du centre d'insertion (2027) | non | ❌ | C | |
| E-04-164 | Filtres par étiquettes et références d'article | non | ❌ | C | |
| E-04-165 | Fenêtre de gestion des étiquettes (2027) | non | ❌ | C | |
| E-04-166 | Autres changements du centre d'insertion (2027) | non | ❌ | C | |
| E-04-167 | Champ repère affiché et son menu | renommer, nouveau repère | ◐ | C | « Trouver un nouveau repère » (E-04-022) ✅ ; pas de sous-classes d'identifiant |
| E-04-125 | Pièces de rechange | non | ❌ | C | « réserve » existe pour une borne seulement |
| E-04-126 | Contrôle par rapport à la définition d'appareil | P007016 ✅ | ◐ | C | `appareil.modele_double` ; pas de comparaison au modèle de l'article après modification |
| E-04-127 | Correspondance des modèles de fonctions | par désignation | ◐ | C | changement d'article de carte et de câble : points repris par désignation |
| E-04-130 | Modes de suppression | Suppr, supprimer l'appareil | ◐ | C | pas de « compression » du projet (fonctions non placées inutiles) |
| E-04-132 | Bornes non placées, liaisons de câble et ponts non placés | bornes non placées, ponts ✅ | ◐ | C | pas de connexion non placée (cf. E-06-018) |

## Présents (✅)

- E-04-004 : variantes à la pose (Tab, Maj+Tab, R, M ; guide 04)
- E-04-016 : normes de l'entreprise choisies par le projet (projet lié à un profil : standard + bibliothèque)
- E-04-019 : toute fonction a une définition (`DefinitionFonction`, `bibliotheque/schema.py`)
- E-04-020 : structure du repère `==`, `=`, `++`, `+`, `&`, `#`, `-` (inventaire § 1)
- E-04-024 : reprise du repère d'un voisin (`tableau symbole reprendre`, touche H)
- E-04-025 : sens de recherche selon le cadre, GOST (`reprise.gost`, `sens_report`)
- E-04-026 : reprise depuis les boîtes seulement (`--boites-seulement`)
- E-04-028 : reprise dans les boîtes noires (inventaire § 4)
- E-04-034 : fenêtre de propriétés, édition de plusieurs objets (panneau Propriétés, Édition en masse)
- E-04-036 : fonction principale qui porte l'article (`Fonction.est_principale`)
- E-04-037 : propriétés de niveau appareil (« Propriétés de l'appareil… »)
- E-04-045 : article affecté à la fonction principale, plusieurs articles (`tableau appareil article`)
- E-04-047 : changer un repère partout (« Renommer le repère… », F2 : le repère est porté par l'appareil)
- E-04-062 : contrôle de syntaxe des repères (`tableau repere verifier`, contrôle en ligne)
- E-04-064 : rôle des boîtes noires (inventaire § 4)
- E-04-065 : appartenance à une boîte par position ou reprise du repère
- E-04-067 : imbrication des repères (`reperage.imbrication`, plusieurs niveaux)
- E-04-068 : points de connexion d'appareil (`tableau boite-noire point`)
- E-04-069 : insérer une boîte noire (touche B)
- E-04-072 : logique et graphique séparés (définitions de fonction / symboles)
- E-04-073 : appareil, fonction, composant (`db/projets.py`)
- E-04-074 : contenu d'une définition de fonction (type, rôle, points logiques)
- E-04-078 : remplacer le symbole (`tableau symbole remplacer`)
- E-04-081 : affectation automatique des points de fonction aux ports du symbole (point logique, n-ième port)
- E-04-083 : navigateur d'appareils, vue arbre et liste, filtre
- E-04-086 : nouvel appareil depuis un article (« Nouvel appareil… »)
- E-04-087 : supprimer, renommer, poser depuis le navigateur
- E-04-089 : pages où chaque fonction est posée, clic : y aller
- E-04-093 : modèle de fonctions de l'article (`Article.fonctions`)
- E-04-098 : type de représentation selon la page, premier symbole convenable choisi d'office
- E-04-100 : supprimer un symbole garde la fonction non placée
- E-04-110 : données de l'article reprises par les fonctions
- E-04-111 : articles de l'appareil et quantités (`ArticleFonction`)
- E-04-128 : fonctions non placées
- E-04-129 : modes de copie (mode d'insertion au collage)
- E-04-131 : retirer une représentation (Suppr : la fonction reste non placée)
- E-04-168 : propriétés libres de l'appareil (`Appareil.proprietes`)

## Hors cible (—)

- E-04-014, E-04-015, E-04-154 : collection de macros et ses réglages (cache interne d'EPLAN ; les macros du profil sont chargées en base)
- E-04-017 : Data Portal dans le centre d'insertion (service en ligne d'EPLAN, restes (b))
- E-04-055 : protection automatique des objets CAO 3D importés et de la pré-planification (Pro Panel / pré-planification d'EPLAN)
- E-04-119 : sources commerciales externes (services tiers)
- E-04-120 : sélection d'articles par programme API d'EPLAN
- E-04-133 à E-04-149 : classes et énumérations de l'API .NET d'EPLAN (`Function`, `BoxedDevice`, `DeviceService`…) ; tableau a son API HTTP (`api_schemas.py`) et sa CLI
- E-04-150 à E-04-152 : actions d'EPLAN (`devicelist`, `XDLInsertDeviceAction`, `XPamsDeviceSelectionAction`)
