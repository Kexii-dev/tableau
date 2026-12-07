# Recette de la refonte de l'interface, étapes 5 et 6

Étapes 5 (menus contextuels) et 6 (écran d'accueil) de la [spécification](ui/refonte-interface.md), plus les onglets des
pages ouvertes (zone centrale, § 3, laissés de côté à l'étape 3). Essayées dans l'éditeur en français, en allemand et en
anglais, à la souris et au clavier, en largeur bureau (1400 × 900).

## Ce qui a changé

- **Menus contextuels** (`MENUS_CONTEXTUELS`, editeur.js) : un menu par type d'objet visé, tiré du registre `ACTIONS`
  (33 types) : chaque objet de la page (symbole, boîte noire, bord de macro, point de connexion, nœud de liaison, ligne
  de liaison, trait de liaison et son potentiel, définitions de potentiel et de liaison, interruption, trait de câble,
  blindage, texte et dessin libre, appareil implanté, objet et accessoire d'implantation), la zone vide de la page,
  plusieurs objets, une page de l'arborescence, un onglet, un appareil (arbre ou liste ; plusieurs lignes), une fonction,
  une ligne des navigateurs d'implantation, de câbles, de fiches, de bus, de potentiels, une borne du bornier, une macro
  insérée, un projet de l'accueil.
  - Règles du § 5 : l'objet visé en tête (repère, type, article), l'action principale en gras (c'est aussi celle du
    double-clic sur la page), touche à droite, groupes séparés, « Supprimer » seul en dernier et en rouge, entrées
    grisées avec leur raison en info-bulle. Ouverture par clic droit, touche Menu ou Maj+F10 (sur ce qui a le focus, sinon
    sur la sélection de la page), appui long au toucher ; le menu est retourné près des bords, se ferme sur Échap, clic
    dehors, molette ; clavier complet (flèches, initiale, Entrée, Espace, Échap rend le focus). Dans un champ de saisie,
    le menu du navigateur reste (copier, coller). Un menu ouvert dans une fenêtre modale (bornier) s'y rattache.
  - Le clic droit sélectionne l'objet ; **Maj+clic** ajoute ou retire un objet de la sélection de la page (nouveau) :
    le menu porte alors sur toute la sélection (« 2 objets » : modifier les appareils, pivoter, supprimer), Suppr et R
    aussi ; barre d'état « 2 objets ».
  - Sous-menus calculés : **Aller à** (autres représentations de l'appareil avec leur page à droite, implantation,
    navigateur d'appareils filtré), **Variante** (A à H admises, la courante cochée), **Insérer** (outils de la page,
    ceux de l'implantation sur une implantation), pages d'un potentiel.
  - Les touches existantes de la sélection deviennent des entrées (même logique, rejouée) : Q renvois croisés, V renvoi
    de paire, D nombre de conducteurs / taille / trait / dimensions / représentation du nœud, N point de boîte / accessoire
    de rail, S symbole dans la boîte, E texte / point / bord, O ordre de câblage / affectation au bord, Entrée macro.
  - L'ancien clic droit du panneau des appareils (représentation externe, sans prévenir) est une case du menu de la
    fonction ; `oncontextmenu` a disparu.
- **Onglets des pages ouvertes** au-dessus de la page : une page s'ouvre dans l'onglet actif (arborescence, renvois,
  page précédente / suivante) ou dans un nouvel onglet (Ctrl+clic, clic du milieu, « Ouvrir dans un nouvel onglet ») ;
  fermer (×, clic du milieu, Ctrl+W), fermer les autres, réordonner (glisser, Ctrl+Maj+← →, menu), passer d'un onglet à
  l'autre (Ctrl+Tab, Ctrl+Maj+Tab) ; au clavier : flèches, Origine, Fin, Entrée, Suppr ; retenus par projet
  (`tableau.onglets.<projet>`, lecture protégée). Tous fermés : « Aucune page ouverte ».
- **Écran d'accueil** (maquette 0) : au démarrage sans projet dans l'adresse, et par Fichier › Accueil (n'est plus
  « pas encore disponible »), le menu du projet du bandeau ou Ctrl+K. À gauche : Nouveau projet (principal), Ouvrir un
  projet…, **Nouveau projet depuis un modèle…** (copie complète d'un projet existant par son XML de projet, sous un
  nouveau code), **Importer un projet XML…** (aussi dans Fichier › Importer), puis les profils (nouveau projet dans ce
  profil). Au centre : projets récents en vignettes (aperçu de la première page de schéma, pages, modifié il y a…, par
  qui, révision, profil, « Ouvert »), puis tous les projets dans une liste triable et filtrable (Entrée, flèches). Menus
  de l'accueil comme la maquette (Fichier, Édition, Affichage, Outils, Aide) ; Échap revient au projet ouvert ; la
  recherche (Ctrl+K) trouve aussi les projets ; barre d'état : nombre de projets et version. Lecture seule : création
  grisée avec la raison, la liste reste.
- **Bandeau** : le sélecteur de projet devient discret, le code et le titre du projet ouvert ; un clic ouvre son menu
  (accueil, ouvrir, récents, propriétés, nouveau depuis un modèle). Au démarrage, rien de l'éditeur ne s'affiche avant
  de savoir s'il ouvre un projet ou l'accueil.
- **API** (sans migration) : `GET /profils/{code}/projets` donne aussi `nb_pages`, `premiere_page`, `modifie_le`,
  `modifie_par` (la plus récente trace du projet, de ses pages, appareils et objets posés) et `revision`
  (`tableau.db.resume_projets`) ; `PATCH /pages/{id}` renomme une page (sa description ; numéro et structure inchangés ;
  page de rapport refusée) ; `DELETE /appareils/{id}` supprime un appareil et ses représentations (comme
  `tableau appareil supprimer`) ; dans l'éditeur, les traits de liaison portent `data-potentiel` (pas dans le PDF).

## Parcours suivi

Base SQLite neuve tirée de `exemples/demo_editeur.py`, serveur lancé depuis le worktree
(`uv run --all-extras tableau --db sqlite:///…/demo.db --acteur demo api --ecriture --port 8851`), puis un second en
lecture seule (port 8852) ; navigateur intégré.

| Étape | Résultat |
|---|---|
| Démarrage sans adresse : l'accueil (un projet DEMO) ; « Nouveau projet depuis un modèle… », TC-02 « Station de pompage » : projet copié (42 pages) et ouvert | ✓ |
| Clic droit sur la page 1 de l'arborescence : Ouvrir (gras), Ouvrir dans un nouvel onglet, Renommer…, Propriétés, Nouvelle page avant / après, Exporter ›, Supprimer (rouge) ; « nouvel onglet » : deuxième onglet | ✓ |
| Clic droit sur -K1 : en tête « =A1+S01-K1 Symbole · volta:RL-24-1W », sélection posée (Propriétés à droite) ; Aller à › bobine, contact, boîte noire avec leur page, implantation 7 et 7.2, navigateur ; « Voir dans l'implantation » : page 7, -K1 sélectionné | ✓ |
| Maj+F10 sur -K1 implanté : menu au clavier (focus sur Propriétés) ; ↓×5, Entrée : « Aucun accessoire proposé » | ✓ |
| Clic droit sur le rail R1 : Dimensions… (D), Accessoire de rail… (N), Accessoires proposés…, Vue 3D, Supprimer ; Dimensions : fenêtre « Rail, Longueur (mm) » | ✓ |
| Chaque type d'objet de la page (pages 1, 2, 4, 5, 6, 7, 11) : son menu, entrées grisées avec raison (ligne de liaison sans potentiel : « Aucun potentiel ») | ✓ |
| Page 11 créée par « Nouvelle page après… » (numéro 11 proposé) ; ligne de liaison et bord de macro dessinés ; Maj+clic : « 2 objets » ; Supprimer : les deux supprimés | ✓ (défaut 2 corrigé) |
| Clic droit sur le trait 0VDC : menu du potentiel ; Surligner : traits en orange, « Potentiel … surligné (Échap pour effacer) » ; Échap efface | ✓ |
| Navigateur d'appareils : menus de -K1, -X1 (Ouvrir le bornier), -W1, -A1, -X3, fonction « capteur » ; Représentation externe cochée puis décochée au clavier (Fin, Entrée) | ✓ |
| Vue liste : deux lignes choisies (Ctrl+clic) : « 2 appareils » (Modifier les appareils, Numéroter, Supprimer) ; menus des navigateurs de câbles, fiches, bus, potentiels | ✓ |
| Onglets : Ctrl+Tab, Alt+Page suiv. ; Ctrl+clic sur deux pages : 4 onglets ; glisser « 4 » en premier ; Ctrl+Maj+→ ; touche Menu : menu de l'onglet ; Ctrl+W, Alt+W ; tous fermés : « Aucune page ouverte » ; rechargé : onglets retrouvés | ✓ (remarques 1 et 2 corrigées) |
| Bandeau › TC-02 : menu du projet ; Accueil : vignettes (aperçus), « Revenir au projet TC-02 → », liste | ✓ (défaut 1 corrigé) |
| Allemand : accueil (Startseite, Neues Projekt aus Vorlage…, Zuletzt geöffnete Projekte), clic droit sur une vignette (Öffnen, Neues Projekt daraus…, Projekt-XML exportieren) ; DEMO ouvert ; -K1 › Variante › B : variante B | ✓ |
| Bornier -X1 (fenêtre modale) : clic droit sur une borne (Hauptklemme grisée « Bereits Hauptklemme », Nach oben grisé) ; Nach unten : borne descendue ; Échap ferme le menu, puis la fenêtre | ✓ |
| Macros insérées, navigateur d'implantation (fonction, objet) : leurs menus | ✓ |
| Arborescence au clavier : Maj+F10, ↓↓, Entrée (Umbenennen), « Steuerung 24 V » : « Seite =A1+S01/2 umbenannt » | ✓ |
| Anglais : clic droit sur le trait de câble -W1 (Open cable, Properties…, Go to, Assign conductors…, Change cable part…, Cable settings…, Delete) ; Open cable : panneau du câble | ✓ |
| Supprimer… -P1 (navigateur) : confirmation « Delete device =A1+S01-P1… », « 1 device(s) deleted » ; Change part… -K1 : fenêtre avec l'article actuel | ✓ |
| Lecture seule (port 8852) : accueil, Nouveau projet, Depuis un modèle, Importer grisés ; Ouvrir et la liste restent | ✓ |
| Ctrl+K « pompage » sur l'accueil : « TC-02 — Station de pompage · Projet · demo » ; tri par colonne, filtre « tc » | ✓ |

Captures : [symbole, Aller à](ui/captures/etape5-symbole-aller-a-fr.jpg),
[Variante (DE)](ui/captures/etape5-symbole-variante-de.jpg), [arborescence](ui/captures/etape5-arborescence-page-fr.jpg),
[sélection multiple](ui/captures/etape5-selection-multiple-fr.jpg), [trait et potentiel](ui/captures/etape5-fil-potentiel-fr.jpg),
[potentiel surligné](ui/captures/etape5-potentiel-surligne-fr.jpg), [câble (EN)](ui/captures/etape5-cable-en.jpg),
[onglets](ui/captures/onglets-pages-fr.jpg), [accueil (DE)](ui/captures/etape6-accueil-de.jpg),
[accueil, recherche](ui/captures/etape6-accueil-recherche-fr.jpg), [accueil en lecture seule](ui/captures/etape6-accueil-lecture-seule-fr.jpg).

Journal des serveurs : aucune erreur 4xx ni 5xx. Console : aucune erreur JS.

## Défauts trouvés (corrigés)

1. **Vignettes de l'accueil presque blanches** : la page réduite à 130 px rendait ses traits invisibles ; l'aperçu est le
   SVG de la page avec des traits d'un pixel (`vector-effect`), en image `blob:` isolée, gardée pour la session.
2. **Barre d'état restée sur « 2 objets »** après la suppression de la sélection : la sélection vidée est marquée tout
   de suite.
3. Pivoter grisé sur une sélection multiple dont le premier objet ne pivote pas : actif si l'un des objets pivote.

Remarques corrigées : l'info-bulle d'un onglet se posait sur le menu ouvert (plus de bulle sous un menu) ; « Aucune page
ouverte » s'affichait deux fois (barre des onglets et page), il est centré une fois sur la page ; un menu se fermait
quand un panneau était redessiné en arrière-plan (fermé seulement à la molette ou au toucher) ; « → » en trop dans
Aller à › Voir dans l'implantation ; boutons de l'accueil sans nom accessible ; éclair d'éditeur vide au démarrage.

## Écarts à la spécification

- **Couper, Copier, Coller, Dupliquer** : pas dans l'API ; seul « Coller » est dans le menu de la zone vide (§ 5),
  grisé « Pas encore disponible dans tableau » comme dans Édition. Pas de « Renommer le repère (F2) » ni « Remplacer le
  symbole » (maquette 4) : pas d'action existante.
- **Ligne de nomenclature** (Aller à) : la nomenclature est une page de rapport sans lien vers ses lignes ; à la place
  « Dans le navigateur d'appareils (repère) ».
- **Propriétés…** d'un objet de la page : le panneau Propriétés (lecture) ; « Propriétés de l'appareil… » ouvre la
  fenêtre de modification (celle de l'édition en masse, sur un appareil). Objets d'implantation : « Dimensions… » tient
  lieu de propriétés.
- **Supprimer le segment** : une ligne de liaison dessinée ; un trait d'autoconnexion n'est pas un objet (ni
  supprimable) : son menu est celui du potentiel.
- **Exporter la page en PDF** : pas d'export d'une seule page ; « PDF de la structure » (`/pdf?structure=`) et « DXF de
  la page ».
- **Partir d'un modèle** : les profils n'ont pas de projet de base ; « Nouveau projet depuis un modèle… » copie un
  projet existant (export puis import du XML de projet ; révisions exclues). Importer DXF n'est pas sur l'accueil (il
  faut une page), il reste dans Fichier › Importer.
- **Raccourcis des onglets** : Ctrl+Tab, Ctrl+Maj+Tab et Ctrl+W passent dans l'application de bureau (essayés dans le
  navigateur intégré) ; un navigateur web les garde pour ses propres onglets : Alt+Page suiv., Alt+Page préc. et Alt+W
  font de même (affichés dans Aide › Raccourcis clavier).
- **Ouvrir une page** remplace la page de l'onglet actif (comme la fenêtre de page d'EPLAN) ; le nouvel onglet est
  explicite (Ctrl+clic, clic du milieu, menu). Projet rouvert sans onglet retenu : sa première page.
- Appui long au toucher : écrit (550 ms), non essayé (largeur bureau seulement).
- Couleurs : les variables existantes ; le style du § 8 vient à l'étape 7.

## Pour la suite

Étape 7 : style (§ 8) et passe d'accessibilité (§ 9). Les menus contextuels et l'accueil lisent déjà `--surface`,
`--accent-fond`, `--texte-2`, `--ok`, `--erreur`.
