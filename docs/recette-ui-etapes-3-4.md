# Recette de la refonte de l'interface, étapes 3 et 4

Étapes 3 (barre d'outils à icônes, barre d'état) et 4 (panneaux, dialogues) de la
[spécification](ui/refonte-interface.md), essayées dans l'éditeur en français, en allemand et en anglais, au clavier et
à la souris, sur une page de schéma, d'implantation, de garde et de rapport, en largeur bureau (1400 × 900).

## Ce qui a changé

- **Barre d'outils** (`BARRES_OUTILS`, editeur.js) : construite depuis le registre selon le type de page. Schéma :
  projet et pages · historique · sélection · liaisons (angle, T, double, ligne de liaison, interruption, potentiel,
  définition de liaison) · appareils et macros (câble, reprise, boîte noire, bord de macro, nouvel appareil, macro) ·
  dessin libre · effacer · vue, puis « Exporter PDF ». Implantation : armoire et plaque · rails et câblage · fils
  (tracé, tracés de la page, router) · dessin libre · vue, puis « Usinages… » et « Vue 3D ». Page de garde : dessin
  libre seulement. Rapport : sélection et vue, puis « Actualiser tout » et « Exporter PDF ». Icônes SVG maison
  (`ICONES`, 63 dessins au trait de 1,75 sur une grille de 24, affichés à 20 px dans des cibles de 32 px), outil actif
  en `--accent-fond` (`aria-pressed`), action grisée (`aria-disabled`) avec sa raison, `aria-label`,
  `aria-keyshortcuts`. Un seul arrêt de tabulation (`role="toolbar"`), puis flèches, Origine, Fin.
- **Info-bulle maison** (`#bulle`, `role="tooltip"`) : libellé, touche (`kbd`), raison d'une action grisée ; au survol
  (délai, puis immédiate en parcourant la barre) et au focus clavier.
- **Barre d'état** : mode (pastille écriture / lecture seule / page verrouillée, `#mode`), page et rang (clic : l'arbre
  des pages), X / Y du pointeur en mm (mm réels sur une implantation), accrochage (2,5 mm ; 0,5 mm en implantation),
  zoom en % de la taille réelle (clic : menu zoom), outil actif et son aide (`#aide`, coupée, entière dans la bulle),
  sélection, contrôles (erreurs, avertissements ; clic : les constats, au clavier), enregistrement (en cours,
  enregistré à telle heure, refusé, ou « verrouillée par … »), langue (menu FR / DE / EN).
- **Panneau gauche** à onglets Projet / Navigateurs / Macros (`tablist` ARIA, flèches). Projet : arborescence des pages
  par repère de structure (`role="tree"` : flèches, Origine, Fin, Entrée ; groupes repliés retenus), « + Nouvelle
  page », vues du projet (implantation, rapports, navigateurs d'appareils, de câbles, de potentiels). Navigateurs :
  implantation, appareils, câbles, fiches, bus, potentiels. Macros : le formulaire d'insertion et les macros insérées.
- **Panneau droit** : Propriétés (de la page sans sélection ; d'un appareil : en-tête repère + libellé, onglets Général
  / Renvois / Article, « Voir dans l'implantation » ou « Voir dans le schéma ») puis Contrôles, sections repliables.
- **Panneaux** redimensionnables (poignée `role="separator"` : glisser, flèches, Maj + flèches, Origine, Fin,
  double-clic ou Entrée pour la largeur par défaut), repliables (bouton du panneau, Fenêtre, bouton de réouverture sur
  le bord de la page) ; largeurs, onglet et sections retenus par navigateur web (`tableau.disposition`, lecture
  protégée : stockage absent, JSON illisible → disposition par défaut).
- **Dialogues** : Structures…, Révisions…, Rapports…, Nouvel appareil… (les anciens `<details>`), ouverts par les menus
  Projet et Insertion, la recherche et la barre d'outils. Composant maison sur `<dialog>` : `role="dialog"`,
  `aria-modal`, titre lié, focus au premier champ et piégé (Tab, Maj+Tab bouclent), Échap, ✕, « Fermer », clic sur le
  voile ; le focus revient où il était. Les fenêtres de saisie s'empilent par-dessus (Échap ne ferme que la saisie).
- Défaut ancien corrigé : `ajusterVue` donnait un zoom négatif dans une fenêtre très étroite ; zoom borné à 5 %–4 000 %
  (`ZOOM_MIN`, `ZOOM_MAX`, aussi pour la molette).
- Corrigé en passant : un renvoi vers une autre page (navigateur d'appareils, Propriétés › Renvois) perdait la
  sélection (`choisirPage` la vide) ; elle est posée après le changement de page.

## Parcours suivi

Base SQLite neuve tirée de `exemples/demo_editeur.py`, serveur lancé depuis le worktree
(`uv run --all-extras tableau --db sqlite:///…/demo.db --acteur demo api --ecriture --port 8841`), puis un second en
lecture seule (sans `--acteur` ni `--ecriture`, port 8842) ; navigateur intégré.

| Étape | Résultat |
|---|---|
| Ouverture sur =A1&RAP/1 (rapport) : barre « rapport » (sélection, vue, Actualiser tout, Exporter PDF), Propriétés de la page, 15 constats | ✓ |
| Arbre au clavier : ← (groupe), ← (replié), ↓, → (déplié), →, Entrée : page de garde ouverte, barre « garde » (dessin libre) ; bulle au focus | ✓ |
| Page =A1+S01/2 : 28 boutons dans la barre (aria-label, état) ; clic sur Angle : bouton enfoncé, barre d'état « Angle — Cliquer pour poser un angle… » ; survol : bulle « Boîte noire · B » | ✓ |
| Pointeur sur la page : « X 220,5 · Y 128,0 mm », accrochage 2,5 mm, zoom 50 % | ✓ |
| Clic sur -K1 (bobine) : Propriétés (Général : repère, libellé, structure, fonction, représentation, page, points A1 A2), Renvois (7 représentations), « Voir dans l'implantation (=A1+S01/7) » : page d'implantation, -K1 sélectionné, « Voir dans le schéma (=A1+S01/1) » | ✓ (défaut 1 corrigé) |
| Barre d'état › FR : menu Langue au-dessus de la barre ; Allemand : barre, onglets (Projekt, Navigatoren, Makros), Eigenschaften, Prüfungen, « Fang 0,5 mm » | ✓ |
| Projekt › Revisionen… : dialogue (Projektrevision, Seitenrevision, Vergleichen), focus au premier bouton, Maj+Tab ×2 boucle sur « Schliessen », Échap ferme, focus rendu | ✓ |
| Barre d'état › langue au clavier (Entrée, ↓ ↓, Entrée) : anglais | ✓ |
| Barre d'outils › New device… : dialogue, « volta:RL-24-1W », Entrée : « device created: =A1+S01-K3 », dialogue fermé, navigateur d'appareils filtré sur le repère | ✓ (remarque 1 corrigée) |
| F10, P, ↓ ↓ ↓, Entrée : Reports (15 rapports, nouveau rapport) ; Tab ×3, Entrée sur « Bill of materials » : page ouverte, dialogue fermé, barre « rapport » | ✓ |
| Ctrl+K « french », Ctrl+K « repères de structure » : dialogue Structures ; « + Repère de structure » : saisie par-dessus, Échap ne ferme qu'elle ; clic sur le voile ferme le dialogue | ✓ |
| Poignée gauche glissée (260 → 351 px), poignée droite au clavier (← ← : 300 → 332 px), onglet Macros, Contrôles repliés, panneau gauche replié ; rechargé : tout retrouvé, bouton de réouverture | ✓ |
| Barre d'état › 15 : panneau droit, Contrôles dépliés, focus sur le premier constat | ✓ |
| Fenêtre de 760 px : largeurs bornées à 40 % de la fenêtre, zoom ajusté 7 % (positif) | ✓ |
| Ctrl+K « réinitialiser » : 260 / 300 px, onglet Projet, sections dépliées | ✓ |
| Barre d'outils au clavier : ←→, Fin, Origine ; un seul `tabindex="0"` | ✓ |
| Vues du projet › Navigateur de câbles : onglet Navigateurs, navigateur ouvert et chargé ; barre d'état › zoom : menu (avant, arrière, ajuster) | ✓ |
| Page =A1+S01/3 verrouillée par paul : pastille au cadenas, « Verrouillée par paul », outils de la page grisés avec la raison en bulle (« Angle · A — Page verrouillée par paul »), nouvel appareil et macro restent actifs | ✓ |
| Lecture seule (port 8842) : barre réduite (ouvrir, historique grisé, sélection, tracés de la page, vue, Usinages, Vue 3D), pastille « Lecture seule » | ✓ (remarque 2 corrigée) |

Captures : [schéma, propriétés de -K1](ui/captures/etape3-4-schema-proprietes-fr.jpg),
[implantation](ui/captures/etape3-4-implantation-fr.jpg), [implantation en allemand](ui/captures/etape3-4-implantation-de.jpg),
[Revisionen](ui/captures/etape4-dialogue-revisions-de.jpg), [Reports](ui/captures/etape4-dialogue-rapports-en.jpg),
[onglet Macros sur un rapport](ui/captures/etape4-macros-rapport-fr.jpg),
[page verrouillée](ui/captures/etape3-page-verrouillee-fr.jpg), [bulle d'un outil grisé](ui/captures/etape3-bulle-outil-grise-fr.png),
[lecture seule](ui/captures/etape3-4-lecture-seule-fr.jpg).

Journal des serveurs : aucune erreur 500 ; 404 de `/favicon.ico`. Console : aucune erreur JS ; en lecture seule
anonyme, le 403 de `/projets/…/evenements` (déjà là avant).

## Défauts trouvés (corrigés)

1. **Renvoi vers une autre page sans sélection** : « Voir dans l'implantation » ouvrait la page mais `choisirPage` vidait
   la sélection posée avant (même défaut, ancien, sur les liens de pages du navigateur d'appareils) ; la sélection est
   posée après le changement de page (`allerRepresentation`).
2. **Propriétés écrasées par les Contrôles** : la section Propriétés se réduisait à deux lignes quand la liste des
   constats était longue ; elle garde sa hauteur (62 % au plus), les Contrôles prennent le reste.

Remarques corrigées : le titre du dialogue disait « Nouvel appareil… » (points de suspension de l'entrée de menu) ;
après la création, le focus se perdait (il va au filtre du navigateur) ; le bandeau de message couvrait la barre
d'état (remonté) ; en lecture seule, « Lecture seule » s'affichait deux fois dans la barre d'état.

## Écarts à la spécification

- **Macros** : un onglet du panneau gauche (§ 3), pas un dialogue. L'insertion arme un outil sur la page et la liste
  des macros insérées est un navigateur : une fenêtre modale se fermerait à chaque insertion. Insertion › Macro… ouvre
  l'onglet, focus sur la liste des macros.
- **Lecture seule** : la barre d'outils n'affiche pas les outils qui écrivent (comme avant l'étape 3) ; les menus les
  montrent grisés avec la raison (§ 4). Sur une page verrouillée par un autre, ils restent dans la barre, grisés.
- **Dialogues** sur l'élément `<dialog>` du navigateur (fenêtre modale : le reste de la page est inerte, Échap
  natif), avec rôle, `aria-modal`, piège du focus et retour du focus écrits à la main : même comportement que les
  fenêtres existantes (saisie, bornier…), qui s'empilent correctement par-dessus.
- **Barre d'état** de 26 px (24 px dans le § 3) : cibles cliquables de 22 px de haut, au-dessus du minimum WCAG 2.2
  de 24 × 24 avec la marge ; « Grille » reste grisée (pas encore dans tableau) et n'y est pas.
- **Onglets des pages ouvertes** (zone centrale, § 3) : pas dans les étapes 3 et 4, à faire avec l'écran d'accueil ou
  le style.
- Couleurs : les variables existantes (`--accent: #00488c`…) sont gardées ; les valeurs du § 8 viendront à l'étape 7.

## Pour la suite

Étape 5 : menus contextuels (`ouvrirMenu(entrees, { x, y }, { objet })`, `MENUS_CONTEXTUELS`) ; le panneau Propriétés
pourra porter « Propriétés… » et « Aller à ». Étape 6 : écran d'accueil (le sélecteur de projet du bandeau reste
jusque-là). Étape 7 : style (§ 8), la barre d'outils et les panneaux lisent déjà `--surface`, `--accent-fond`,
`--texte-2`, `--ok`.
