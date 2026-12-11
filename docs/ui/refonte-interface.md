# Refonte de l'interface de l'éditeur

Spécification de la nouvelle interface de `src/tableau/editeur/` (index.html, editeur.css, editeur.js). Les maquettes
sont dans [`maquettes/`](maquettes/) : ouvrir les fichiers `.html` dans un navigateur. Elles fixent la **structure**, la
**hiérarchie** et le **ton visuel** ; les données affichées (repères, articles, chiffres) sont des exemples.

| Maquette | Contenu |
|---|---|
| `0-accueil.html` | Écran d'accueil : démarrer, projets récents, modèles |
| `1-editeur-schema.html` | Éditeur de page de schéma : menus, barre d'outils, arborescence, page, propriétés, barre d'état |
| `2-implantation-menu-fichier.html` | Page d'implantation, menu Fichier et sous-menu Exporter ouverts |
| `3-nomenclature.html` | Vue nomenclature : indicateurs, filtres, tableau |
| `4-menu-contextuel.html` | Clic droit sur un appareil (-KM1), sous-menu « Aller à » ouvert |

## 1. Objectif et problème actuel

L'utilisateur doit **se repérer tout de suite**, comme dans un logiciel de bureau (EPLAN, Word, QElectroTech) :
`Fichier / Édition / Affichage / Insertion / Projet / Outils / Fenêtre / Aide`.

Aujourd'hui, le `<header>` d'index.html porte une quarantaine de boutons à plat (projet, pages, 30 outils, numérotation,
nuages, PDF, DXF, import, fusion XML, zoom, langue…) qui passent à la ligne selon la largeur. Les fonctions de projet
(rapports, structures, révisions, macros) sont rangées dans des `<details>` du panneau gauche. Il n'y a pas de
menu contextuel : le seul clic droit (`oncontextmenu` sur une fonction du panneau des appareils) bascule
« représentation externe » sans prévenir.

**Rien ne doit disparaître** : chaque bouton, case ou champ actuel trouve sa place dans un menu, une barre d'outils,
un panneau ou un menu contextuel (tableau de correspondance § 4). La refonte réorganise ; elle ne retire pas de
fonction.

## 2. Vocabulaire

Les maquettes disent parfois « folio » : dans le code et dans l'interface, on garde le vocabulaire du projet et
d'EPLAN : **page**, **repère** (`=`, `+`, `-`), **appareil**, **fonction**, **navigateur**, **révision**, **macro**,
**rapport**, **implantation**. Tous les textes passent par `T` (fr, de, en) et `data-t` / `data-t-title` :
`test_editeur_traductions_completes` doit rester vert.

## 3. Structure de l'écran

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ [TC] Projet — Page        Fichier Édition Affichage Insertion Projet …  [🔍] │  barre de titre + menus
├──────────────────────────────────────────────────────────────────────────────┤
│ fichiers │ annuler │ outils de la page (selon le type de page) │ zoom │ [action principale] │  barre d'outils
├────────────┬──────────────────────────────────────────────────┬──────────────┤
│ Projet     │ onglets des pages ouvertes                       │ Propriétés   │
│ Navigateurs│ ┌──────────────────────────────────────────────┐ │ de la        │
│ Macros     │ │                 page (SVG)                   │ │ sélection    │
│ (onglets)  │ └──────────────────────────────────────────────┘ │ Contrôles    │
├────────────┴──────────────────────────────────────────────────┴──────────────┤
│ X / Y en mm · grille · accrochage · zoom · sélection        ● enregistré · page 4/12 │  barre d'état
└──────────────────────────────────────────────────────────────────────────────┘
```

- **Barre de titre et menus** (une ligne, 40 px) : logo, projet et page en cours, barre de menus, recherche
  (`Ctrl+K` : repère, page, commande).
- **Barre d'outils** (une ligne, 40 px) : boutons à icône (SVG en trait, `aria-label` et `title` avec la touche),
  groupés et séparés. Les outils d'implantation (`implantation-seul`) ne s'affichent que sur une page d'implantation,
  comme aujourd'hui. À droite, une seule action principale (« Exporter PDF » sur une page de schéma, « Vue 3D » sur
  l'implantation) : bouton **à contour, toujours avec son libellé**, sans aplat d'accent. Dans la barre, l'accent ne
  marque que l'outil actif (`--accent-fond`). Chaque groupe est un `role="group"` nommé (Liaisons, Appareils et
  macros, Dessin libre, Vue…). Les variantes d'un même outil sont rangées derrière **un bouton à liste déroulante**
  (comme EPLAN) qui montre la variante utilisée en dernier : clic = la reprendre, ▾ ou flèche bas = la liste (nom et
  touche) ; les touches (A, J, X, P, L) choisissent toujours leur variante. Familles du schéma : points de liaison
  (angle, dérivation en T, double dérivation) et points de définition (potentiel, liaison) ; `familles` dans
  `BARRES_OUTILS`. L'implantation n'en a pas.
- **Panneau gauche** (230–260 px, redimensionnable) à onglets : **Projet** (arborescence des pages par structure,
  « + Nouvelle page », vues du projet : implantation de l'armoire — qui crée la page d'implantation si le projet
  n'en a pas, et le dit en bulle et aux lecteurs d'écran — et rapports ; les navigateurs n'y sont pas répétés, ils
  ont leur onglet), **Navigateurs** (appareils,
  implantation, câbles, fiches, bus, potentiels, connexions, interruptions, bornier : vues arbre/liste existantes),
  **Macros**, **Insertion**
  (centre d'insertion d'EPLAN : symboles de la bibliothèque du type de la page, articles, macros, favoris ; un clic
  arme la pose « symbole d'abord », voir `inserer_symbole` et `centre_insertion` du menu Insertion).
- **Zone centrale** : onglets des pages ouvertes au-dessus de la page.
- **Panneau droit** (260–300 px) : **Propriétés** de la sélection (en-tête : repère, type ; onglets Général /
  Renvois / Article ; lien « Voir dans l'implantation » / « Voir dans le schéma »), puis **Contrôles** (constats,
  schéma de vérification).
- **Barre d'état** (24 px) : coordonnées en mm, grille, accrochage, zoom, nombre d'objets sélectionnés, état
  d'enregistrement ou du verrou, numéro de page.

Panneaux repliables (`Fenêtre`), largeurs retenues par utilisateur (`lireMemo` / mémo existant).

## 4. Barre de menus

Raccourcis : **on garde les touches existantes** (`TOUCHES`, R, M, Tab, Suppr, Page préc./suiv., Échap, Entrée).
Les raccourcis des maquettes sont indicatifs ; le menu affiche toujours la touche réelle. Les raccourcis `Ctrl+…`
sont nouveaux : `clavier()` ignore aujourd'hui les touches avec Ctrl, il faudra les traiter avant ce retour.

**Fichier** — Nouveau projet… (`Ctrl+N`, et `Alt+N` dans un navigateur web, `#nouveau-projet`) · Ouvrir un projet… (`Ctrl+O`, remplace
`#choix-projet`) · Projets récents › · Accueil · — · Nouvelle page (`#nouvelle-page`) · Supprimer la page
(`#supprimer-page`) · — · Importer › DXF dans la page (`#importer-dxf`), fusionner un projet XML (`#fusionner-xml`) ·
Exporter › PDF (`#pdf`), DXF (`#dxf`), rapports, glTF / STEP (depuis la vue 3D), usinages · — · Déconnexion
(`#deconnexion`).

**Édition** — Annuler (`Ctrl+Z`) · Rétablir (`Ctrl+Y`) · — · Couper / Copier / Coller / Dupliquer (si l'API le permet ;
sinon grisés, à ne pas inventer) · Supprimer (Suppr) · Tout sélectionner · — · Édition en masse… (`#edition-masse`) ·
Rechercher (`Ctrl+K`).

**Affichage** — Zoom avant / arrière / ajuster (`#zoom-plus`, `#zoom-moins`, `#zoom-ajuster`) · Grille · Nuages de
révision (`#nuages`) · Tracés de la page (`#traces-page`, implantation) · Vue 3D de l'armoire (`#im-3d`) · Usinages
(`#im-usinages`) · Page précédente / suivante (Page préc./suiv.) · Langue › FR / DE / EN (`#langue`).

**Insertion** — tous les outils de `#outils` avec leur touche : Angle (A), T (J), Double dérivation (X), Ligne de
liaison (F), Boîte noire (B), Reprise (H), Câble (W), Interruption (I), Potentiel (P), Définition de liaison (L),
Texte (T), Ligne (G), Rectangle (U), Cercle (C), Polyligne (Y), Bord de macro (K) ; sur l'implantation : armoire,
plaque, rail, goulotte, chemin, porte, découpe, zone interdite, entrée de câble, passage, plage, tracé · — ·
Symbole… (`inserer_symbole`) · Centre d'insertion… (`centre_insertion`) · Nouvel appareil… (`#nouvel-appareil`) · Macro…
(`#macros`).

**Projet** — Structures… (`#structures`) · Révisions… (`#revisions`) · Rapports… (`#rapports`) · — · Numéroter les
repères (`#numeroter-reperes`) · Numéroter les liaisons (`#numeroter-liaisons`) · — · Générer les câbles… ·
Supprimer les câbles automatiques… (`generer_cables`, `supprimer_cables_auto`, lot B6) · — · Router les fils (`#im-router`) ·
— · Propriétés du projet…

**Outils** — Contrôles et schéma de vérification (`#choix-controle`) · Traduire (`#traduire`) · Comparer des
révisions… (`#comparaison`) · Atelier d'articles… (`atelier_articles` : fenêtre plein écran `#atelier`, module
`atelier.js` chargé à la première ouverture ; liste des articles · aperçu 3D · fiche à onglets ; textes propres en
fr/de/en, mêmes variables de style ; guide : [Créer et importer des articles](../guide/19-atelier-articles.md)) ·
Administration (`#administration`).

**Fenêtre** — Panneau gauche · Panneau droit · Navigateurs › (chacun) · Réinitialiser la disposition.

**Aide** — Raccourcis clavier · Documentation · À propos (version).

Comportement : clic ouvre, survol passe d'un menu à l'autre quand un menu est ouvert, `Alt` ou `F10` donne le focus
à la barre, flèches pour naviguer, `Entrée` exécute, `Échap` ferme. Les entrées interdites en lecture seule
(classe `ecriture` / `ecriture-page` aujourd'hui) sont **grisées** avec un `title` qui dit pourquoi (lecture seule,
page verrouillée), pas cachées : l'utilisateur doit savoir que la fonction existe.

## 5. Menus contextuels (clic droit)

Un seul composant, alimenté par le **type de l'objet sous la souris**. Règles (maquette 4) :

1. En tête du menu, l'objet visé (repère + type ou article), en gris.
2. L'action principale en premier, en gras ; c'est aussi celle du double-clic.
3. Raccourci affiché à droite de chaque entrée qui en a un.
4. Groupes séparés : éditer · naviguer · presse-papiers · transformer · supprimer.
5. « Supprimer » toujours en dernier, en rouge.
6. Ouverture aussi au clavier (`Maj+F10`, touche Menu) sur la sélection, et par appui long au toucher.
7. Le clic droit sélectionne l'objet s'il ne l'était pas ; sur une sélection multiple, le menu porte sur toute la
   sélection (en tête : « 3 objets »).
8. Le menu reste dans la fenêtre (repositionné près des bords) ; il se ferme sur Échap, clic dehors, défilement.

Contenu par type (n'y mettre que des actions qui existent déjà dans l'éditeur ou l'API) :

- **Symbole / fonction sur la page** : Propriétés… · Changer d'article · Aller à › (renvois croisés : autres
  représentations de la fonction, pages et colonnes ; placement en implantation ; ligne de nomenclature) · Variante ›
  (A à H, selon les variantes admises) · Pivoter (R) · Miroir (M) · Représentation externe (case à cocher :
  **remplace** l'actuel `oncontextmenu` du panneau des appareils) · Supprimer.
- **Ligne de liaison / potentiel** : Propriétés du potentiel… · Surligner le potentiel · Numéroter les liaisons ·
  Ouvrir dans le navigateur des potentiels · Supprimer le segment.
- **Zone vide de la page** : Coller · Insérer › (outils de la page) · Ajuster à la page · Propriétés de la page…
  (vérifié, validé, indice de révision).
- **Page dans l'arborescence** : Ouvrir · Ouvrir dans un nouvel onglet · Renommer · Propriétés… · Nouvelle page
  avant / après · Exporter en PDF / DXF · Supprimer la page.
- **Appareil dans un navigateur** : Aller au symbole › · Propriétés… · Édition en masse (sélection multiple) ·
  Placer sur la page / sur l'implantation (le glisser-déposer reste) · Supprimer.
- **Connexion dans le navigateur des connexions** : Propriétés de la connexion… (plusieurs lignes : toutes) · Aller au
  graphique · Aller à › (pages traversées) · Numéroter les liaisons. **Interruption dans son navigateur** : Aller au
  graphique · Renommer (toutes celles de ce nom)…. **Ligne du navigateur de nomenclature** (un emploi d'un article :
  appareil, fourniture, ligne calculée) : Quantité… · Échanger l'article… · Structure et remarque… (fourniture
  seulement) · Aller à l'appareil · Ajouter des fournitures… (dialogue `saisir` à lignes d'articles, champ
  `type: "articles"` : un seul appel, une seule entrée d'annulation) · Supprimer la fourniture… (une ligne calculée
  grise les deux premières, avec sa raison).
- **Objet d'implantation** : Propriétés… · Voir dans le schéma · Accessoires proposés… · Vue 3D · Supprimer.
- **Boîte noire / bord de macro** : reprendre les touches existantes (Entrée, E, O, S) comme entrées de menu.

## 6. Écran d'accueil (maquette 0)

Affiché au démarrage quand aucun projet n'est ouvert, et par Fichier › Accueil. Remplace le `<select id="choix-projet">`
comme premier contact.

- Colonne gauche : **Nouveau projet** (bouton principal), Ouvrir un projet…, Partir d'un modèle (projets de base du
  profil, s'il y en a), Importer (XML de projet, DXF) ; en dessous, les modèles du profil.
- Centre : **projets récents** en vignettes (aperçu de la première page de schéma si l'API peut le fournir, sinon une
  icône), nom, nombre de pages, date de modification relative, état de la révision ; puis une liste triable.
- Recherche de projet dans la barre du haut. Les menus sont déjà là (Fichier, Édition, Affichage, Outils, Aide).
- Mode lecture seule : boutons de création grisés, la liste reste.

## 7. Architecture technique

**Registre d'actions unique.** Avant tout HTML, créer dans editeur.js un registre :

```js
// Une action = une entrée de menu, un bouton d'outil, une entrée de menu contextuel et une touche.
const ACTIONS = {
  nouvelle_page: { cle: "nouvelle_page", touche: null, ecriture: true,
                   actif: () => !!etat.projet, faire: () => nouvellePage() },
  outil_angle:   { cle: "angle", touche: "a", ecriture: "page", actif: () => typePage() !== "implantation",
                   faire: () => choisirOutil("angle") },
  // …
};
```

- `cle` : clé de traduction dans `T` ; `touche` : affichée dans les menus et utilisée par `clavier()` (remplace
  progressivement `TOUCHES`) ; `ecriture` : `true` (projet en écriture) ou `"page"` (page en écriture), qui grise
  l'entrée ; `actif()` : visible ou grisé selon le contexte.
- La barre de menus, la barre d'outils, les menus contextuels et le clavier **lisent tous ce registre**. Pas de
  logique dupliquée dans des `onclick` séparés.
- Menus contextuels : `MENUS_CONTEXTUELS[type] = (objet) => [ "proprietes", "|", "pivoter", … ]` (ids d'actions,
  `"|"` = séparateur, sous-menus en tableau imbriqué).
- Composant menu en HTML (`role="menubar"`, `role="menu"`, `role="menuitem"` / `menuitemcheckbox`,
  `aria-haspopup`, `aria-expanded`), un seul élément réutilisé, pas de bibliothèque.
- Vanilla JS, pas de framework ni de dépendance nouvelle ; reste compatible avec le navigateur intégré de
  l'application de bureau (aucun `prompt()`, `confirm()`, `alert()` : `test_editeur_sans_prompt_confirm_alert`).
- Les identifiants HTML existants (`#pdf`, `#nouvelle-page`…) peuvent disparaître une fois leur action dans le
  registre ; vérifier les tests qui les cherchent dans index.html avant de les retirer.

## 8. Style

Variables CSS dans `:root` (editeur.css), en gardant les noms existants :

| Variable | Valeur proposée | Usage |
|---|---|---|
| `--fond` | `#EEF0F3` | fond de l'application |
| `--surface` (nouvelle) | `#FFFFFF` | panneaux, barres, page |
| `--bord` | `#D9DCE1` | séparations |
| `--texte` | `#1B1F24` | texte |
| `--texte-2` (nouvelle) | `#59616B` | texte secondaire (contraste ≥ 4,5:1 sur blanc) |
| `--accent` | `#1F5FBF` (ou garder `#00488c`) | action principale, sélection, onglet actif |
| `--accent-fond` (nouvelle) | `#E3ECFA` | ligne ou outil sélectionnés |
| `--erreur` | `#B42318` | supprimer, erreurs |
| `--avert` | `#8A4B0B` sur `#FFF4E5` | avertissements |
| `--ok` (nouvelle) | `#1D6B3A` sur `#EAF6EE` | contrôles réussis, enregistré |

- Police : Inter (ou `system-ui`) 13 px pour l'interface ; chasse fixe (JetBrains Mono ou `ui-monospace`) pour
  repères, références, coordonnées. Pas de police chargée depuis Internet si l'application doit marcher hors ligne :
  l'embarquer dans `vendor/` avec sa licence, ou `system-ui`.
- Rayons 4–8 px, ombres seulement sur les menus et dialogues, pas de dégradés.
- Cibles cliquables ≥ 32 px dans les barres, ≥ 28 px dans les menus.
- `--selection: #0a84ff` (bleu vif, famille de l'accent) pour la sélection **sur la page** et dans la vue 3D :
  l'orange est réservé aux avertissements (`--avert`). Il se distingue du dessin noir, du bleu marine des renvois
  (`#00488c`) et du vert `--affecte`, et garde un contraste ≥ 3:1 sur le papier blanc. Le fil en cours de tracé
  (implantation) garde son orange de dessin, qui n'est pas une sélection.

## 9. Accessibilité

Contraste WCAG AA (4,5:1 texte, 3:1 icônes) ; tout au clavier (menus, onglets, panneaux) ; `aria-label` sur chaque
bouton à icône ; focus visible ; menus annoncés par les rôles ARIA ci-dessus.

## 10. Plan par étapes

Chaque étape laisse l'éditeur utilisable et les tests verts (`uv run pytest -n auto`, au plus 6 workers ; jamais
deux suites complètes en même temps, voir CLAUDE.md).

1. **Registre d'actions** branché sur les boutons actuels, sans changer l'apparence. Critère : chaque bouton du
   `<header>` appelle une action du registre ; touches inchangées.
2. **Barre de menus** construite depuis le registre ; le `<header>` ne garde que logo, projet/page, menus, recherche.
   Critère : chaque fonction du tableau § 4 est accessible par un menu, en fr, de et en.
3. **Barre d'outils à icônes** (outils de la page, zoom, action principale) et **barre d'état**.
4. **Panneaux** : onglets à gauche (Projet, Navigateurs, Macros), Propriétés + Contrôles à droite ; les `<details>`
   (structures, révisions, rapports) deviennent des dialogues ouverts par le menu Projet.
5. **Menus contextuels** (§ 5) ; l'ancien `oncontextmenu` « externe » devient une entrée de menu.
6. **Écran d'accueil** (§ 6).
7. **Style** (§ 8) et passe d'accessibilité (§ 9).

Après chaque étape : une recette courte dans `docs/` comme les recettes existantes (ce qui a été essayé, en fr/de/en).

**Plan terminé** : les étapes 1 à 7 sont faites. Recettes : [étapes 1-2](../recette-ui-etapes-1-2.md),
[étapes 3-4](../recette-ui-etapes-3-4.md), [étapes 5-6](../recette-ui-etapes-5-6.md), [étape 7](../recette-ui-etape-7.md).
