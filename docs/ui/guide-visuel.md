# Guide visuel de l'éditeur

Règles de style de `src/tableau/editeur/` pour les lots à venir. Elles prolongent la
[spécification de la refonte](refonte-interface.md) (§ 8 style, § 9 accessibilité) ; `tests/test_ui_style.py` en
vérifie l'essentiel.

## Variables

Tout passe par les variables de `:root` (début d'`editeur.css`). **Aucune couleur en dur ailleurs** (`#…`, `rgb()`,
`hsl()` : refusé par le test) : un nouveau besoin = une nouvelle variable, définie dans les **deux** thèmes.

| Rôle | Variables |
|---|---|
| Fonds | `--fond` (application), `--surface` (panneaux, barres, menus), `--surface-2` / `--barre` (barre d'outils, pieds de dialogue, en-têtes de tableau), `--surface-3` (champ de recherche, puces neutres, grisé), `--zone` (derrière la page) |
| Bords | `--bord` (séparation, décoratif), `--bord-fort` (bouton secondaire), `--bord-champ` (champ, case : ≥ 3:1), `--bord-menu`, `--sep-menu` (lignes de liste) |
| Texte | `--texte`, `--texte-2` (secondaire, ≥ 4,5:1), `--grise` (désactivé : seul cas sous 4,5:1, admis par WCAG), `--icone` |
| Accent | `--accent` (remplissage : bouton principal, onglet et outil actifs), `--accent-survol`, `--sur-accent` (texte sur l'accent), `--accent-fond` + `--accent-texte` (ligne ou outil sélectionnés), `--accent-bord`, `--lien` (accent en texte), `--focus` (anneau) |
| États | `--erreur` / `--erreur-fond`, `--avert` / `--avert-fond`, `--ok` / `--ok-fond`, `--danger` / `--danger-survol` (bouton de suppression) |
| Interaction | `--survol`, `--enfonce` |
| Page | `--papier` (blanc dans les deux thèmes), `--selection` (#e8590c, sélection sur la page), `--affecte`, `--grille-point`, `--rect-sel-*`, `--fond-3d` (lu par visionneuse3d.js) |
| Flottants | `--bulle-*` (info-bulle, message), `--voile` (fond des dialogues modaux), `--flottant` (listes posées sur la vue 3D) |
| Ombres | `--ombre-menu`, `--ombre-dialogue`, `--ombre-bulle`, `--ombre-flottant`, `--ombre-page` : **seulement** menus, dialogues, info-bulles, éléments flottants et la feuille |
| Espacement | `--e1` 4 px, `--e2` 8, `--e3` 12, `--e4` 16, `--e6` 24 |
| Typographie | `--t-xs` 12 px (titres de section en capitales, numéros, touches), `--t-s` 13 (interface, barre d'état comprise), `--t-m` 14 (titres d'état vide, de carte), `--t-l` 16 (titres de dialogue, propriétés), `--t-xl` 20 (titre d'accueil, connexion) ; graisses 400 / 500 / 600 ; `--police` (system-ui), `--mono` |
| Formes, mouvement | `--r-s` 4 px, `--r-m` 6, `--r-l` 8 (10 px pour cartes et dialogues) ; `--duree` 120 ms |

Les tailles de police en `px` ne sont admises que pour 9 et 10 px (flèche de tri, puce de couleur) ; tout le reste
passe par `--t-*`. Pas de dégradé.

## Thèmes

- Clair : `:root`. Sombre : le même jeu de variables, écrit deux fois à l'identique (le test le vérifie) :
  `@media (prefers-color-scheme: dark) { :root:not([data-theme=clair]) {…} }` et `:root[data-theme=sombre] {…}`.
- Choix dans **Affichage › Thème** (clair, sombre, celui du système), retenu dans `localStorage["tableau.theme"]`
  (lecture protégée) ; `theme.js`, chargé dans `<head>`, pose `data-theme` avant le premier rendu.
- La **page dessinée reste du papier blanc** (`#page { background: var(--papier) }`) avec un cadre ; le SVG et le PDF
  ne dépendent pas de la feuille. Les aperçus de l'accueil et le plan de perçage sont aussi des feuilles blanches.
- `color-scheme` suit le thème : barres de défilement, listes déroulantes et cases natives changent avec lui.

## Composants

- **Boutons** : secondaire par défaut (`button` : surface, `--bord-fort`) ; `.principal` (accent, une seule action
  principale par barre ou dialogue) ; `.danger` (suppression, retrait : `confirmer()` le pose quand le bouton dit
  Supprimer, Détacher, Retirer) ; `.discret` (sans bord) ; `.bouton-icone` 32 × 32, icône de 20 px.
- **Champs** : hauteur 28 px (32 px dans les dialogues et les volets `.champs`), bord `--bord-champ`, focus = bord
  `--focus` + halo `--accent-fond`.
- **Listes et tableaux** : `table.liste` (en-tête collant `--barre`, 11 px gras, lignes `--sep-menu`, survol `--survol`,
  ligne choisie `--accent-fond`) ; chiffres tabulaires (`font-variant-numeric: tabular-nums`) partout où il y a des
  valeurs ; `.mono` pour repères, références, coordonnées.
- **Onglets** : texte `--texte-2`, actif en `--texte` gras avec un trait de 2 px `--accent`.
- **Badges** : `.etiquette.accent | .ok | .neutre`, `.compte.erreur | .avert`.
- **Dialogues** : un seul modèle pour tous les `<dialog>` : en-tête (titre 15 px), corps, pied (`--barre`) avec les
  boutons à droite, le principal en dernier.
- **États vides** : `etatVide(icône, titre, aide)` (editeur.js) → `.etat-vide` : une icône dans un rond, un titre,
  un mot d'aide qui dit le geste pour en sortir. Exemples : aucune page ouverte, projet sans page, aucun constat.
- **Info-bulles** : `#bulle` (nom, touche, raison d'un grisé) ; pas d'attribut `title` sur les boutons du registre.

## Icônes

Dessin maison au trait dans `ICONES` (editeur.js) : grille de 24, trait 1,75 arrondi (`.icone`), affichage à 20 px
(18 px dans les boutons à texte), `currentColor`. Un point plein : `PLEIN`. Une nouvelle icône garde la même grille, le
même trait et des formes fermées de même poids.

## Accessibilité

- Contraste AA dans les deux thèmes : texte 4,5:1, icônes, bords de champ, anneau de focus et indicateurs 3:1
  (`PAIRES` dans `tests/test_ui_style.py` : ajouter la paire quand on ajoute une couleur de premier plan).
- Focus visible partout : `:focus-visible` = anneau de 2 px `--focus` ; les menus et l'arborescence montrent le focus
  par leur fond. Ne jamais mettre `outline: none` sans remplacement.
- Cibles : ≥ 32 px dans les barres (outils, menus, recherche), ≥ 28 px dans les menus et listes.
- Chaque bouton sans texte a un nom (`aria-label`, `data-t-label`, ou celui que pose le registre) ; un bouton à texte
  qui peut se replier en icône garde son `aria-label`.
- Annonces : `#etat-enregistrement` (`role=status`), `#mode`, `#etat-selection` en `aria-live="polite"`, `#message`.
- Mouvement : transitions ≤ 150 ms ; `prefers-reduced-motion: reduce` les coupe toutes.

## Largeurs

Bureau seulement (1280 à 1920 px). Sous 1400 px, les actions secondaires de la barre d'outils se replient en icône
(l'action principale garde son texte) pour que la barre tienne sur une ligne.
