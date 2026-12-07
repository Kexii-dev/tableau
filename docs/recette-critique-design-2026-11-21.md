# Recette des corrections de la critique de design du 21/11/2026

Trois corrections retenues après une critique de l'éditeur réel : base non migrée, panneau Contrôles, typographie et
petites cibles ([spécification](ui/refonte-interface.md) § 8 et § 9). Essayées en français, en allemand et en anglais,
en thème clair et en thème sombre, à 1280 et 1440 px de large (l'éditeur n'est pas prévu pour le mobile).

## Ce qui a changé

- **Base non migrée** : `tableau api` et toute commande qui ouvre la base (`_session` de la ligne de commande)
  comparent la révision Alembic de la base à la dernière du programme, **sans migrer**. Base d'une version antérieure :
  « base à mettre à jour (révision 0051, attendue 0052) : lancez « tableau db migrer » (une copie de la base avant, par
  prudence) », code de sortie 1, avant même l'annonce de l'URL de l'éditeur. Base avec des tables mais sans table de
  version, ou base migrée par une version plus récente de tableau : message propre à chaque cas. Une base vide garde
  son comportement (« base non migrée (tables absentes) » à la première requête). Messages au catalogue fr / de / en
  (`cli.base_a_migrer`, `cli.base_sans_revision`, `cli.base_plus_recente`).
- **Filet de l'éditeur** : une réponse 5xx sans `detail` JSON n'affiche plus le brut « Internal Server Error » mais
  « Erreur du serveur (500) : l'opération n'a pas abouti. Le détail est dans le journal du serveur (la console où tourne
  « tableau api ») » (`detailErreur`, T `erreur_serveur`) ; un `detail` de l'API est gardé tel quel.
- **Contrôles replié par défaut** : `#bloc-controles` part replié (compte visible dans le titre) ; le choix de
  l'utilisateur reste retenu (`tableau.disposition`, lecture protégée). Le clic sur le compte de la barre d'état
  (`#etat-controles`) déplie le bloc, le fait défiler en vue et met le focus sur le premier constat.
- **Lignes de contrôle** : l'infobulle ne montre plus le code interne (`automate.interface_sans_nom`) mais le libellé
  de la règle et la gravité ; le code passe en `data-regle`. La case « traité » a un `aria-label` traduit qui reprend
  le message (« Marquer comme traité : =A1+S01-A1:X1 : … », « Rouvrir, traité : … »), un `title` traduit et une zone
  cliquable de 24 × 24 px.
- **Typographie** : échelle `--t-*` relevée d'un cran, 12 / 13 / 14 / 16 / 20 px ; le texte de l'interface (corps,
  arborescence, propriétés, menus, barre d'état) est en 13 px (`--t-s`), les titres de section en capitales en 12 px.
- **Cibles** : flèche d'une famille d'outils (« Points de liaison : choisir l'outil »…) 20 × 32 px au lieu de 14 ;
  croix d'onglet de page 24 × 24 ; libellé d'une case au moins 24 px de haut (règle `:where(label:has(> input…))`, sans
  spécificité) ; champ `#recherche` à la hauteur de sa boîte (30 px au lieu de 17). Placeholder court : « Rechercher… »,
  « Suchen… », « Search… » (Ctrl+K reste affiché à côté).
- **Aide de la barre d'état** : deux indications du mode, « Échap annule » quand le mode l'a, puis « F1 : aide »
  (« Clic : sélectionner · glisser : déplacer · F1 : aide ») ; l'aide entière reste dans la bulle de l'outil (survol
  ou focus de la zone outil) et F1 ouvre le guide.

Nouveaux tests : `tests/test_recette.py` (base antérieure, sans table de version, plus récente ; 500 sans détail dans
l'éditeur, évalué par node), `tests/test_ui_barres_panneaux.py` (Contrôles replié et ouvert par la barre d'état, case
nommée, aide courte en fr / de / en), `tests/test_ui_style.py` (échelle, 13 px, tailles des cibles).

## Parcours suivi

Copie de `demo-cours.db` dans le dossier de travail, migrée (`tableau --db sqlite:///…/demo.db db migrer`), serveur
lancé depuis la branche (`tableau … --acteur demo api --ecriture --port 8871`). Navigateur intégré pour le parcours à
la main (1280 × 800) ; Chromium sans fenêtre piloté par le protocole DevTools pour les captures à la taille réelle et
les mesures (taille de police calculée, boîtes des cibles, débordements des barres).

- Base non migrée : une seconde copie de `demo-cours.db` laissée à la révision 0051. `tableau --db … api --ecriture`
  s'arrête sur le message (fr, puis `--langue de`) avec le code 1 ; servie quand même par `creer_app` (pour voir le
  filet), l'éditeur montre le message traduit au lieu de « Internal Server Error ».
- Contrôles : premier chargement (stockage vidé) replié, compte « 15 » dans le titre ; clic sur « ⚠ 15 » de la barre
  d'état : déplié, en vue, focus sur le premier constat ; rechargé : reste déplié (choix retenu). Infobulle et
  `aria-label` lus dans la page : texte métier seulement, code en `data-regle`. 23 cases visibles : aucune zone sous
  24 px.
- Typographie et cibles, mesurées dans les 12 combinaisons (fr, de, en × clair, sombre × 1280, 1440) : corps, barre
  d'état, arborescence et propriétés en 13 px ; barres de titre et d'outils 41 px, barre d'état 28 px (une ligne) ;
  aucun débordement dans la barre de titre, la barre d'outils ni les propriétés ; flèches 20 × 32, croix 24 × 24,
  recherche 30 px de haut, placeholder entier (champ le plus étroit : 95 px en allemand à 1280) ; aide de la barre
  d'état entière. Écran d'accueil à 1280 en allemand : rien ne déborde.

## Captures

Dossier [`ui/captures/`](ui/captures/), préfixe `critique-` (avant → après) :

| Point | Avant | Après |
|---|---|---|
| 1. Erreur 500 dans l'éditeur (fr, 1440) | [avant](ui/captures/critique-1-avant-500-fr.jpg) | [après](ui/captures/critique-1-apres-500-fr.jpg) |
| 2. Contrôles (fr, clair, 1440) | [avant](ui/captures/critique-2-controles-fr-1440-avant.jpg) | [replié](ui/captures/critique-2-controles-fr-1440-apres-replie.jpg), [ouvert par la barre d'état](ui/captures/critique-2-controles-fr-1440-apres-ouvert.jpg) |
| 2. Contrôles (de, sombre, 1280) | — | [replié](ui/captures/critique-2-controles-de-1280-sombre-apres-replie.jpg), [ouvert](ui/captures/critique-2-controles-de-1280-sombre-apres-ouvert.jpg) |
| 3. Interface (fr, clair, 1280) | [avant](ui/captures/critique-3-interface-fr-1280-avant.jpg) | [après](ui/captures/critique-3-interface-fr-1280-apres.jpg) |
| 3. Interface (de, sombre, 1280) | [avant](ui/captures/critique-3-interface-de-1280-sombre-avant.jpg) | [après](ui/captures/critique-3-interface-de-1280-sombre-apres.jpg) |
| 3. Interface (de, clair, 1440) | [avant](ui/captures/critique-3-interface-de-1440-avant.jpg) | [après](ui/captures/critique-3-interface-de-1440-apres.jpg) |
| 3. Barre d'état (fr, 1440) | [avant](ui/captures/critique-3-barre-etat-fr-1440-avant.jpg) | [après](ui/captures/critique-3-barre-etat-fr-1440-apres.jpg) |
| 3. Barre d'outils (fr, 1280) | [avant](ui/captures/critique-3-barre-outils-fr-1280-avant.jpg) | [après](ui/captures/critique-3-barre-outils-fr-1280-apres.jpg) |
| 3. Accueil (de, 1280) | — | [après](ui/captures/critique-3-accueil-de-1280-apres.jpg) |

## Écarts et limites

- La vérification de révision ne couvre pas un serveur déjà lancé dont la base serait remplacée par une copie
  ancienne pendant qu'il tourne : ce cas tombe sur le filet de l'éditeur (message traduit, détail dans le journal).
- Base sans table de version : `tableau db migrer` ne sait pas la reprendre (il recréerait les tables) ; le message
  conseille de partir d'une base neuve plutôt que d'y lancer la migration.
- Les cases sans libellé englobant (hors des lignes de contrôle) gardent une zone de 15 px ; la mesure n'en a trouvé
  aucune sur les écrans parcourus (schéma, Contrôles, accueil), les dialogues n'ont pas été mesurés un par un.
- « Indice de révision » reste sur deux lignes dans les propriétés en français à 1280 et 1440 px, comme avant.
