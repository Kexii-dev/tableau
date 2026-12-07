# Recette de la refonte de l'interface, étape 7 : style et accessibilité

Étape 7 de la [spécification](ui/refonte-interface.md) (§ 8 style, § 9 accessibilité). Les règles qui en sortent pour
les lots suivants sont dans le [guide visuel](ui/guide-visuel.md). Essayée en français, en allemand et en anglais, en
thème clair et en thème sombre, à 1280, 1440 et 1920 px de large.

## Ce qui a changé

- **Système visuel** (`editeur.css`, réécrite) : toutes les couleurs sont des variables (les dix du § 8 avec leurs
  valeurs, plus surfaces, bords, accent en texte, focus, danger, info-bulle, ombres, page) ; échelle d'espacement
  4 / 8 / 12 / 16 / 24, typographie 11 / 12 / 13 / 15 / 20 px en 400 / 500 / 600, chiffres tabulaires pour les valeurs,
  chasse fixe pour repères, références et coordonnées, rayons 4 à 8 px (10 px cartes et dialogues), ombres seulement
  sur menus, dialogues, info-bulles et flottants, aucun dégradé. Plus aucune couleur ni taille hors échelle codée en
  dur (les 12,5 / 11,5 px et les `#555`, `#eee`, `#888` des anciens navigateurs et fenêtres ont disparu).
- **Composants uniformisés** : boutons (secondaire par défaut, principal, danger, discret, à icône), champs (bord lisible
  3:1, focus en halo), cases et listes déroulantes natives au thème (`color-scheme`, `accent-color`), tableaux
  (`table.liste` et toutes les fenêtres : en-tête collant, lignes alignées au milieu), onglets, badges, états (survol,
  enfoncé, actif, focus, grisé, sélection) ; **un seul modèle de dialogue** pour les dialogues de la refonte et les
  anciennes fenêtres (bornier, fiche, automate, comparaison, administration, saisie, conflit, macro créée, édition en
  masse, accessoires, connexion) ; barres de défilement fines.
- **Mode sombre** : préférence du système, ou **Affichage › Thème** (Clair, Sombre, Celui du système ; DE Farbschema :
  Hell, Dunkel, Wie das System ; EN Theme : Light, Dark, Same as system), retenu par navigateur web
  (`tableau.theme`, lecture protégée), posé avant le premier rendu par `theme.js` (pas d'éclair blanc). La page reste
  une feuille de papier blanche avec un cadre ; les aperçus de l'accueil et le plan de perçage aussi ; la vue 3D prend
  le fond du thème (`--fond-3d`, et suit un changement de thème du système).
- **Finitions** : états vides avec icône, titre et mot d'aide (aucune page ouverte, projet sans page, aucun constat,
  constats tous traités et masqués, propriétés sans page) ; pendant le chargement d'un projet, plus de faux « aucun
  projet ouvert » ; confirmation de suppression avec le bouton en rouge et sans en-tête vide ; aperçus de l'accueil en
  feuille à leur taille ; à 1280 px, la barre d'outils tient sur une ligne (actions secondaires repliées en icône,
  nommées par l'info-bulle et `aria-label`) ; boutons de la vue 3D compacts ; transitions ≤ 150 ms (120 ms), coupées
  par `prefers-reduced-motion`.
- **Icône du site** : `favicon.svg` (contact à fermeture blanc sur l'accent) et `favicon.ico` (16, 32, 48 px) ;
  `GET /favicon.ico` servi par le serveur, sans connexion (`LIBRES`) : plus de 404 dans la console.
- **Accessibilité (§ 9)** : contrastes WCAG AA calculés par test pour 39 paires de variables dans chaque thème ;
  anneau de focus unique (2 px `--focus`) partout ; cibles ≥ 32 px dans les barres, ≥ 28 px dans les menus ;
  annonces `aria-live` sur le mode, la sélection et l'enregistrement (`role=status`) ; chaque bouton sans texte a un
  nom (contrôlé dans index.html et dans la page vivante : aucun bouton ni entrée de menu sans nom, aucune cible de barre
  sous 28 px).
- **Tests d'annulation sur PostgreSQL** : `tests/test_edition_annuler_copier.py` prend sa base par la fixture `fabrique`
  (SQLite, et PostgreSQL avec `TABLEAU_TEST_PG_URL`) : les 12 tests de l'API (annuler, rétablir, conflit, verrou,
  groupe, profondeur, suppression de page, copier, couper, coller, dupliquer, renommer, PDF d'une page) tournent sur les
  deux bases.

Nouveaux tests : `tests/test_ui_style.py` (contrastes des deux thèmes, valeurs du § 8, aucune couleur en dur, échelles,
mouvement, cibles et focus, Affichage › Thème, icône du site, ARIA et états vides).

## Parcours suivi

Base SQLite tirée de `exemples/demo_editeur.py`, serveur lancé depuis le worktree
(`uv run --all-extras tableau --db sqlite:///…/demo.db --acteur demo api --ecriture --port 8871`). Navigateur intégré
(1440 × 900) pour le parcours à la main ; Chromium sans fenêtre piloté par le protocole DevTools pour les captures à la
taille réelle (1280, 1440, 1920).

- Accueil, page de schéma, implantation, vue 3D, bornier (fenêtre), rapport (nomenclature), page de garde, aucune page
  ouverte, dans les deux thèmes : rien de codé en clair ne reste dans le sombre (fonds, tableaux, champs, cases, listes
  déroulantes natives, barres de défilement), la page reste blanche avec son cadre.
- Menus : chaque menu de la barre, sous-menus (Pas de la grille, Langue, Thème), menus contextuels (symbole : Aller à,
  Variante, Supprimer en rouge), info-bulle d'outil avec sa touche, recherche Ctrl+K, dialogues (Révisions,
  Raccourcis clavier, confirmation de suppression).
- Thème changé par le vrai menu Affichage › Thème › Sombre dans le navigateur intégré : la page passe en sombre sans
  rechargement, message « Thème : Sombre », le choix tient au rechargement.
- Édition : Ctrl+A sur la page (« 9 objets sélectionnés », barre d'état « 9 objets »), sélection orange sur la feuille
  blanche dans le thème sombre ; Édition, grille et pas de la grille dans les menus.
- Focus : anneau visible et unique sur les boutons, actions de l'accueil, onglets, champs (halo) et boutons de
  dialogue ; les entrées de menu montrent le focus par leur fond (l'anneau parasite qui s'y ajoutait est corrigé). La
  navigation au clavier elle-même n'a pas changé depuis les étapes 2 à 6 (leurs tests restent verts).
- Langues : FR, DE, EN (menus, Thème, états vides, barre d'état) ; DE en « ss » ; pas d'espace avant « : » en DE / EN.
- Console et réseau : aucune erreur ni 404 dans les parcours enregistrés (journal du pilote vide pour chaque scénario) ;
  `/favicon.ico` → 200 `image/x-icon`. Seule trace : une coupure du flux d'événements (`ERR_INCOMPLETE_CHUNKED_ENCODING`)
  quand le serveur a été relancé pendant la recette, attendue.

## Captures finales

Dossier [`ui/captures/finales/`](ui/captures/finales/) (1440 × 900 sauf mention) :

| Écran | Clair | Sombre |
|---|---|---|
| Accueil | [fr](ui/captures/finales/accueil-clair-fr.jpg), [de](ui/captures/finales/accueil-clair-de.jpg) | [fr](ui/captures/finales/accueil-sombre-fr.jpg), [de](ui/captures/finales/accueil-sombre-de.jpg) |
| Page de schéma | [fr](ui/captures/finales/schema-clair-fr.jpg), [en](ui/captures/finales/schema-clair-en.jpg) | [fr](ui/captures/finales/schema-sombre-fr.jpg), [en](ui/captures/finales/schema-sombre-en.jpg), [fr 1920](ui/captures/finales/schema-sombre-fr-1920.jpg) |
| Implantation 2D | [fr](ui/captures/finales/implantation-clair-fr.jpg), [de 1280](ui/captures/finales/implantation-clair-de-1280.jpg) | [fr](ui/captures/finales/implantation-sombre-fr.jpg) |
| Vue 3D | [fr](ui/captures/finales/vue-3d-clair-fr.jpg) | [fr](ui/captures/finales/vue-3d-sombre-fr.jpg) |
| Bornier | [fr](ui/captures/finales/bornier-clair-fr.jpg) | [fr](ui/captures/finales/bornier-sombre-fr.jpg) |
| Rapport (nomenclature) | [fr](ui/captures/finales/nomenclature-clair-fr.jpg) | [fr](ui/captures/finales/nomenclature-sombre-fr.jpg) |
| Page de garde | [fr](ui/captures/finales/garde-clair-fr.jpg) | [fr](ui/captures/finales/garde-sombre-fr.jpg) |
| Menu Affichage | [fr](ui/captures/finales/menu-affichage-clair-fr.jpg) | [fr](ui/captures/finales/menu-affichage-sombre-fr.jpg) |
| Affichage › Thème | [de](ui/captures/finales/menu-theme-clair-de.jpg) | [de](ui/captures/finales/menu-theme-sombre-de.jpg) |
| Menu contextuel | [fr](ui/captures/finales/menu-contextuel-clair-fr.jpg), [en](ui/captures/finales/menu-contextuel-clair-en.jpg) | [fr](ui/captures/finales/menu-contextuel-sombre-fr.jpg), [en](ui/captures/finales/menu-contextuel-sombre-en.jpg) |
| Dialogue Révisions | [fr](ui/captures/finales/dialogue-revisions-clair-fr.jpg) | [fr](ui/captures/finales/dialogue-revisions-sombre-fr.jpg) |
| Aucune page ouverte | [fr](ui/captures/finales/aucune-page-clair-fr.jpg) | [fr](ui/captures/finales/aucune-page-sombre-fr.jpg) |

## Écarts à la spécification

- **Polices** : pas d'Inter ni de JetBrains Mono embarquées. Les récupérer voulait dire télécharger des fichiers depuis
  Internet, ce que ce lot ne fait pas sans accord ; la spécification admet `system-ui`. `--police` et `--mono`
  nomment Inter et JetBrains Mono en tête : ils servent s'ils sont installés sur le poste, sinon `system-ui` et
  `ui-monospace`. Pour les embarquer plus tard : woff2 + licence OFL dans `vendor/`, un `@font-face` en tête de la
  feuille, rien d'autre à changer.
- **Accent** : `#1F5FBF` (valeur proposée au § 8, celle des maquettes) au lieu de `#00488c`.
- **Ombres** : en plus des menus, dialogues et info-bulles, les éléments qui flottent sur la page (bandeau de
  vérification en ligne, signal de modification, listes posées sur la vue 3D, bouton de réouverture d'un panneau) et
  la feuille elle-même (cadre) ont une ombre légère : sans elle, ils se confondent avec ce qu'ils couvrent.
- **Barre d'outils de la vue 3D** : à 1440 px avec les deux panneaux ouverts, elle passe encore sur deux lignes (neuf
  actions à texte) ; elle reste hors de la vue (corps en dessous), comme l'exigent les recettes précédentes.

## Reste à faire

- Embarquer Inter et JetBrains Mono (voir ci-dessus) si l'on veut le rendu exact des maquettes sur tous les postes.
- ~~Le contraste n'est vérifié que sur les variables : une couleur tirée des données (teinte d'un fil, couleur d'un
  conducteur) n'est pas couverte.~~ Fait (restes, lot 3) : la teinte d'un fil ou d'un câble routé est ajustée sur le fond
  de la vue 3D du thème jusqu'à 3:1 (`editeur/couleurs.js`, `couleurLisible` : éclaircie en sombre, assombrie en clair,
  inchangée si elle suffit), refaite au changement de thème ; la pastille de la liste des fils garde la teinte exacte avec
  un contour `--teinte-bord` vérifié à 3:1 (`tests/test_ui_style.py`).
