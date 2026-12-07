# Recette de la refonte de l'interface, étapes 1 et 2

Étapes 1 (registre d'actions) et 2 (barre de menus) de la [spécification](ui/refonte-interface.md), essayées dans
l'éditeur comme un dessinateur, en français, en allemand et en anglais, au clavier et à la souris, en largeur bureau
(1400 × 900).

## Ce qui a changé

- **Registre d'actions** (`ACTIONS`, editeur.js) : 111 actions, une par fonction (menus, boutons, recherche,
  raccourcis) ; `TOUCHES` en est tiré (mêmes lettres qu'avant) ; `etatAction()` grise une entrée en lecture seule, page
  verrouillée ou hors contexte, avec la raison en info-bulle ; `executer()` est le seul chemin d'exécution. Les ids
  des menus contextuels (étape 5 : `pivoter`, `miroir`, `variante_suivante`, `creer_macro`, `modifier_bord`,
  `affecter_bord`, `representation_externe`, `MENUS_CONTEXTUELS`) et des boutons des `<details>` du panneau gauche
  (étape 4 : révisions, rapports, structures, macros, nouvel appareil) sont déjà dans le registre et branchés.
- **Bandeau** : logo, projet et page (avec ◀ ▶), barre de menus, recherche. Les outils, le zoom, l'état
  (écriture / lecture) et « Exporter PDF » passent dans une barre d'outils sous le bandeau (icônes à l'étape 3). Les
  anciens boutons du bandeau (nouveau projet, nouvelle page, supprimer la page, numérotations, nuages, tracés
  dessinés, DXF, import, fusion XML, langue, utilisateurs, déconnexion) sont dans les menus.
- **Barre de menus** Fichier / Édition / Affichage / Insertion / Projet / Outils / Fenêtre / Aide (Datei, Bearbeiten,
  Ansicht, Einfügen, Projekt, Extras, Fenster, Hilfe ; File, Edit, View, Insert, Project, Tools, Window, Help),
  construite depuis `MENUS`. Composant maison : `menubar`, `menu`, `menuitem`, `menuitemcheckbox`, `menuitemradio`,
  `aria-haspopup`, `aria-expanded`, `aria-disabled`, `aria-keyshortcuts` ; F10 ou Alt seul : la barre ; flèches,
  Origine, Fin, initiale, Entrée, Espace, Échap, Tab ; survol d'un menu à l'autre ; sous-menus (Importer, Exporter,
  Listes du profil, Langue, Implantation, Navigateurs, Projets récents) gardés dans la fenêtre.
- **Recherche** (Ctrl+K) : commandes du registre par leur libellé traduit et leur chemin de menu (sans accents ni
  casse), pages par nom, repère (filtre du navigateur d'appareils) ; entrées grisées montrées avec leur raison.
- Nouvelles fonctions venues avec les menus : Ouvrir un projet… (Ctrl+O), Projets récents, Listes du profil (les
  gabarits d'export du standard, XLSX / CSV), Propriétés du projet (lecture), Comparer des révisions… (fenêtre),
  panneaux gauche / droit montrés ou masqués (retenu), Réinitialiser la disposition, Raccourcis clavier (tirés du
  registre), À propos (version de `/sante`).

## Parcours suivi

Base SQLite neuve tirée de `exemples/demo_editeur.py`, serveur lancé depuis le worktree
(`uv run --all-extras tableau --db sqlite:///…/demo.db --acteur demo api --ecriture --port 8831`), puis un second en
lecture seule (sans `--acteur` ni `--ecriture`, port 8832) ; navigateur intégré.

| Étape | Résultat |
|---|---|
| Fichier à la souris, survol d'Exporter puis Listes du profil : 16 listes (nomenclature, fils, étiquettes, bornier, câbles, automates, implantation, XLSX et CSV) ; Nomenclature (XLSX) → `GET …/exports/nomenclature?format=xlsx` 200 | ✓ (défaut 1 corrigé) |
| Au clavier : F10, ↓ (Fichier), Fin, → (Exporter), ↓ ↓ → (Listes), Échap × 3 : focus rendu au sous-menu, au menu, puis au bouton Fichier | ✓ (défaut 2 corrigé) |
| → → puis ↑ : Affichage ouvert sur sa dernière entrée, → : Langue (radio sur Français (FR)), ↓ Entrée : interface en allemand, page et panneaux redessinés | ✓ |
| Ctrl+K « neue seite » : « Neue Seite… · Datei » ; Entrée : fenêtre « Neue Seite », page =A1+S01/90 créée | ✓ |
| Einfügen › Winkel : outil Angle armé (bouton de la barre en surbrillance, radio dans le menu) ; Échap, touche T : outil Texte (touches inchangées) | ✓ |
| Ctrl+K « english » → « Englisch (EN) · Ansicht › Sprache » : interface en anglais ; survol Tools → Project ; Number connections… : fenêtre, OK → « 32 connection(s) numbered » | ✓ |
| View › Zoom in au clavier (F10, initiale V, ↓, Entrée) : zoom × 1,25 ; File › Import › DXF into the page… : le sélecteur de fichier s'ouvre ; le DXF de =A1+S01/1 importé sur la page 90 : « 83 graphical element(s) imported » | ✓ |
| « Export PDF » de la barre : `GET /projets/…/pdf` 200 ; File › Export › Page DXF : `GET /pages/….dxf` 200 | ✓ |
| Aide › Raccourcis clavier (FR) : fenêtre tirée du registre (Alt, F10, Échap, Ctrl+N, Ctrl+O, Ctrl+K, Suppr, PgUp, lettres des outils) | ✓ (remarque 1 corrigée) |
| Fenêtre › Panneau gauche : masqué (retenu) ; Ctrl+K « navigateur de câbles » : panneau rouvert, navigateur ouvert et chargé | ✓ |
| Page d'implantation (par la recherche) : Insertion › Implantation (12 outils, sous-menu replacé dans la fenêtre), Rail armé ; Affichage › Tracés dessinés (case cochée, tracés sur la page), Vue 3D de l'armoire ; Échap ferme la vue 3D | ✓ |
| Ctrl+O : « Ouvrir un projet » ; Projet › Numéroter les repères… : fenêtre d'aperçu | ✓ |
| Lecture seule : Nouveau projet, Nouvelle page, Supprimer la page grisés « Projet en lecture seule », Accueil « Pas encore disponible dans tableau » ; la barre d'outils ne garde que Sélection, zoom et Exporter PDF | ✓ |
| Textes : aucun « ß », pas d'espace avant « : » en DE et EN, raccourcis traduits (Strg+N, Entf, Bild↑ ; Ctrl+N, Del, PgUp) | ✓ |

Captures : [Fichier › Exporter › Listes (FR)](ui/captures/etape2-fichier-exporter-fr.jpg),
[Ansicht (DE)](ui/captures/etape2-ansicht-de.jpg), [Insertion › Implantation](ui/captures/etape2-insertion-implantation-fr.jpg),
[lecture seule](ui/captures/etape2-lecture-seule-fr.jpg).

Journal du serveur : aucune erreur 500 ; 404 de `/favicon.ico`. Console : aucune erreur JS ; en lecture seule anonyme,
le 403 de `/projets/…/evenements` (déjà là avant).

## Défauts trouvés (corrigés)

1. **Listes du profil vides** : le standard est dans `contenu.standard.exports`, pas `contenu.exports`.
2. **Échap au premier niveau perdait le focus** : `ouvrirMenu` remettait l'état de la barre à zéro avant que
   `ouvrirMenuBarre` ne le pose ; l'ordre est inversé.

Remarque 1 (corrigée) : la fenêtre des raccourcis listait Ctrl+Z, Ctrl+C… des fonctions grisées ; elle ne montre plus
que les actions qui existent. Remarque 2 : un contour de focus doublait la surbrillance d'une entrée survolée ; retiré
(la surbrillance suffit, le bouton de la barre garde son contour au clavier).

## Écarts à la spécification

- **Grisés, pas encore dans tableau** (l'API ne le permet pas, « à ne pas inventer ») : Accueil (étape 6), Annuler,
  Rétablir, Couper, Copier, Coller, Dupliquer, Tout sélectionner, Grille, Guide d'utilisation. Ils ne prennent pas
  leur touche (Ctrl+Z, Ctrl+C restent au navigateur dans les champs).
- **Propriétés du projet** : affichage seul (code, titre, profil, langue, pages, appareils) ; pas de modification
  sans API.
- **Ctrl+N** : réservé par Chrome (nouvelle fenêtre) ; il marche dans l'application de bureau, le menu reste.
- Le sélecteur de projet du bandeau reste à côté de Fichier › Ouvrir un projet… jusqu'à l'écran d'accueil (étape 6).
- Langues : « Français (FR) », « Allemand (DE) »… dans la langue de l'interface (pas les autonymes) : l'anglais ne
  doit pas porter d'accent (`test_editeur_en_anglais_complet`).
- Structures, Révisions, Rapports, Macro, Nouvel appareil ouvrent leur section du panneau gauche (dialogues à
  l'étape 4).

## Pour la suite

Étape 3 : icônes de la barre d'outils, barre d'état (le `#mode` y passera). Étape 4 : dialogues des `<details>` (actions
déjà au registre). Étape 5 : menus contextuels (composant prêt : `ouvrirMenu(entrees, {x, y}, { objet })`,
`MENUS_CONTEXTUELS`). Préexistant, vu en passant : une page ouverte dans une fenêtre très étroite reçoit un zoom
négatif (`ajusterVue` sans minimum), corrigé par « Ajuster ».
