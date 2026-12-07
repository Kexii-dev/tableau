# Recette de l'édition : annuler, rétablir, couper, copier, coller, dupliquer, grille

Les entrées du menu Édition encore grisées « Pas encore disponible dans tableau » après les étapes 1 à 6 de la
[refonte de l'interface](ui/refonte-interface.md), faites de bout en bout comme dans EPLAN (API, éditeur, menus, barre
d'outils, menus contextuels, touches), essayées en français, en allemand et en anglais, au clavier et à la souris, en
largeur bureau (1400 × 900).

## Ce qui a changé

- **Annuler / Rétablir** (Ctrl+Z ; Ctrl+Y ou Ctrl+Maj+Z ; boutons de la barre d'outils) : pile **côté serveur**, par
  projet et par utilisateur (table `operation_annulation`, migration 0049, `tableau.db.annulation`). Chaque écriture de
  l'éditeur porte l'en-tête `X-Tableau-Annulable` ; au premier flush, l'état avant de chaque entité tracée (toutes ses
  colonnes) est noté, au commit son état après, dans la même transaction. Le journal existant (avant / après des seules
  colonnes visibles) ne suffisait pas : des colonnes en sont exclues (contenu d'une page, résultats de routage) et une
  suppression en cascade doit pouvoir se recréer avec le même identifiant.
  - Annuler recrée (parents d'abord), remet, puis supprime (enfants d'abord) ; rétablir fait l'inverse. Les deux passent
    par le journal, les droits et les **verrous** comme toute écriture : page verrouillée par un autre → 409 et le
    message du verrou, l'opération reste à annuler.
  - **On n'annule que ses propres opérations.** Avant d'écrire, chaque objet doit être dans l'état que l'opération a
    laissé : sinon un autre l'a changé depuis → **conflit** (409, « paul a modifié depuis un objet de cette opération :
    elle ne peut plus être annulée ni rétablie »), rien n'est fait, la pile de l'utilisateur est vidée jusqu'à cette
    opération (comme EPLAN vide sa liste d'annulation).
  - Libellé tiré de ce qui change : verbe (Ajouter, Supprimer, Déplacer, Pivoter, Modifier ; Coller, Couper,
    Dupliquer, Renommer donnés par l'éditeur), repère de l'appareil touché, sinon désignation (goulotte G1), type
    d'objet ou nombre d'objets : « Annuler : Déplacer 3 objets », « Rückgängig: Einfügen 3 Objekte », « Undo: Rename
    -X9 ». Le haut de la pile vient avec le schéma (`historique`) ; `GET /projets/{id}/historique`,
    `POST /projets/{id}/annuler`, `POST /projets/{id}/retablir`.
  - Un geste de plusieurs écritures (supprimer, pivoter ou **déplacer** plusieurs objets — nouveau : glisser un objet
    d'une sélection multiple déplace toute la sélection) porte `X-Tableau-Groupe` : une seule opération.
  - Profondeur bornée : 100 opérations par projet et par utilisateur ; une nouvelle opération vide ce qui était à
    rétablir. Pas annulables : ce qui touche plusieurs projets ou rien d'un projet (bibliothèque du profil), la création
    ou la suppression d'un projet, les révisions (figées).
  - L'opération touchait une autre page : l'éditeur l'ouvre, comme EPLAN montre ce qu'il annule.
- **Couper / Copier / Coller / Dupliquer** (Ctrl+X, Ctrl+C, Ctrl+V, Ctrl+D ; Édition ; menu contextuel de chaque objet
  de la page et de la sélection multiple ; Coller sur la zone vide) : `tableau.db.depot_presse_papiers`.
  - Copier fait un **extrait** de la sélection : une macro de fenêtre tirée de la page (`creer_macro` avec l'affectation
    des objets choisis), en JSON (`POST /pages/{id}/extrait`). Gardé dans le presse-papiers interne, retenu pour les
    autres onglets (stockage du navigateur, lecture protégée) et copié en texte dans le presse-papiers du système quand
    `navigator.clipboard` le permet ; Ctrl+V lit d'abord le presse-papiers du système (événement `paste`, sans demande
    d'autorisation), sinon l'interne.
  - Coller (`POST /pages/{id}/coller`) pose l'extrait **comme une macro** (`inserer_macro` sur la macro lue, sans lien
    d'insertion) au point du pointeur, accroché à la grille (au point du clic droit depuis le menu contextuel ; hors de
    la page : à sa place d'origine, décalée sur la page d'origine). Un repère pris est **renuméroté** comme à l'insertion
    d'une macro, et le message le dit (« renuméroté : =A1+S01-K1 → =A1+S01-K3 »). Liaisons internes gardées : symboles
    et lignes de liaison, points de définition, traits de câble et affectations des conducteurs dont les deux bouts sont
    dans la sélection ; une boîte noire emporte ses points et ses textes. Entre pages, entre projets du **même profil**
    (sinon refus nommant les profils), d'implantation à implantation (mm réels). Les objets collés restent sélectionnés.
  - Couper (`POST /pages/{id}/couper`) : l'extrait puis la suppression, une opération ; recollé dans le même projet, il
    **garde ses appareils** (`appareils: "existants"` : le symbole change de page, le repère ne change pas), puis le
    presse-papiers redevient une copie.
  - Dupliquer (`POST /pages/{id}/dupliquer`) : copie sur la même page, décalée de 10 mm (20 mm sur une implantation).
  - Ne passent pas (une macro ne les porte pas) : point de boîte noire seul, bord de macro, accessoire de rail ; comptés
    dans le message (« 1 non copié(s)… »).
- **Tout sélectionner** (Ctrl+A ; menu de la zone vide) et **sélection au rectangle** (glisser depuis le vide avec
  l'outil de sélection) : de gauche à droite, les objets entièrement dedans (trait plein) ; de droite à gauche, ceux
  qu'il touche (pointillés verts) ; Maj ajoute à la sélection ; un clic dans le vide la vide comme avant.
- **Grille** (Affichage › Grille, case cochée ; Affichage › Pas de la grille ; clic sur « Accrochage » de la barre
  d'état) : points de la grille sur la page (un sur deux, quatre… à faible zoom), retenus par navigateur web. Le pas est
  aussi celui de l'**accrochage** : schéma 2,5, 5 ou 10 mm (multiples de la grille du serveur, qui réaligne à 2,5 mm) ;
  implantation 0,5, 1, 5 ou 10 mm réels. La barre d'état suit (« Accrochage 5 mm », « Fang 2,5 mm », « Snap 0.5 mm »).
- **Autres entrées** : **Renommer le repère** (F2 ; menu contextuel du symbole, de la boîte noire, de l'appareil
  implanté et de l'appareil du navigateur ; `PATCH /appareils/{id}` `identifiant`, refusé si le repère est pris dans la
  portée du standard) ; **PDF de la page** (Fichier › Exporter, menu de la page : `GET /projets/{id}/pdf?page=…`,
  répétable).

## Parcours suivi

Base SQLite neuve tirée de `exemples/demo_editeur.py`, serveur lancé depuis le worktree
(`uv run --all-extras tableau --db sqlite:///…/demo.db --acteur demo api --ecriture --port 8861`), navigateur intégré.

| Étape | Résultat |
|---|---|
| Page =A1+S01/2 : Annuler et Rétablir grisés « Rien à annuler » (base de démonstration écrite sans l'éditeur) | ✓ |
| Rectangle de gauche à droite autour de -X1 : 1 objet ; de droite à gauche : 3 objets touchés (-K1, deux -X1), pointillés | ✓ |
| Ctrl+C, pointeur sur le vide, Ctrl+V : « 3 objet(s) collé(s) · renuméroté : =A1+S01-K1 → =A1+S01-K3, =A1+S01-X1 → =A1+S01-X4 », collés au pointeur, sélectionnés | ✓ |
| Édition : « Annuler : Coller 3 objets », Rétablir grisé ; glisser un des trois : les trois suivent, « Annuler : Déplacer 3 objets » (une opération, trois PATCH) | ✓ |
| Ctrl+Z : « Annulé : Déplacer 3 objets » ; Ctrl+Z : collage annulé, -K3 disparu ; Ctrl+Y : « Rétabli : Coller 3 objets » | ✓ |
| Barre d'état › Accrochage › Grille : points tous les 5 mm affichés à 50 % (pas de 2,5 mm), retenus au rechargement | ✓ (remarque 1 corrigée) |
| Rectangle sur les objets collés, Ctrl+X : « 3 objet(s) coupé(s) » ; page 4, Ctrl+V : collés au pointeur sans renumérotation (-K3 garde son repère) | ✓ |
| Ctrl+D : « 3 objet(s) dupliqué(s) · renuméroté : -K3 → -K4, -X4 → -X5 » ; Ctrl+A : « 15 objets sélectionnés » | ✓ |
| Ctrl+Z × 3 depuis la page 4 : duplication, collage, puis « Annulé : Couper 3 objets » : l'éditeur rouvre la page 2, objets revenus | ✓ |
| Allemand : clic droit sur -K3 (Ausschneiden Strg+X, Kopieren Strg+C, Duplizieren Strg+D) ; Bearbeiten : « Rückgängig: Einfügen 3 Objekte », « Wiederherstellen: Ausschneiden 3 Objekte » ; Ansicht : ✓ Raster, Rasterabstand › ; « Fang 2,5 mm » | ✓ |
| Anglais : Edit (« Undo: Paste 3 objects », « Redo: Cut 3 objects », Select all Ctrl+A) ; clic droit dans le vide › Paste : collé au point du clic, renuméroté | ✓ |
| Implantation =A1+S01/7 : grille en mm réels (0,5 / 1 / 5 / 10 mm), goulotte G1 dupliquée → « renumbered: G1 → G6 », « Undo: Duplicate Layout object », Ctrl+Z | ✓ (remarque 2 corrigée) |
| F2 sur -X5 : « Rename device tag » ; -X1 → refus « device tag =A1+S01-X1 is already taken » ; -X9 → « =A1+S01-X5 renamed =A1+S01-X9 », « Undo: Rename -X9 » | ✓ |
| File › Export › Page PDF : `GET …/pdf?page=%3DA1%2BS01%2F2` 200, application/pdf | ✓ |

Conflit à plusieurs, verrou de page, profondeur bornée, gestes groupés, suppression de page annulée, refus du collage
(autre profil, autre type de page, extrait illisible) : essayés par les tests de l'API
(`tests/test_edition_annuler_copier.py`), le serveur de démonstration n'ayant qu'un acteur.

Console : aucune erreur JS ; seules erreurs réseau : le 422 voulu du repère déjà pris, et le flux d'événements coupé
pendant le redémarrage du serveur (nouvelle API). Journal du serveur : aucune erreur 500.

## Défauts trouvés (corrigés)

- Remarque 1 : le pas de la grille s'affichait « 5,0 mm », « 10,0 mm » : sans décimale pour un pas entier.
- Remarque 2 : le libellé d'une opération sur un objet d'implantation disait seulement « Objet d'implantation » : sa
  désignation (G1, R1) quand il en a une.
- Une sélection d'un seul point (texte) donnait une zone vide à `creer_macro` (bord de largeur nulle refusé) : zone
  d'au moins 1 mm.

## Écarts et ce qui reste

- **Coller** pose tout de suite au pointeur (pas d'aperçu accroché au pointeur avant le clic, comme le fait EPLAN) ; la
  renumérotation est celle de l'insertion de macro, sans fenêtre de choix (« garder / renuméroter ») : un repère pris
  est renuméroté, ce qui a été coupé garde le sien.
- Sur une page d'implantation, le coin d'origine de l'extrait est aligné sur 2,5 mm (comme une macro créée sur cette
  page) : un objet collé peut être décalé de moins de 2,5 mm par rapport au pointeur.
- Toujours grisés : **Aide › Guide d'utilisation** (pas de documentation utilisateur à ouvrir) ; **Remplacer le
  symbole** (maquette 4) n'existe pas : l'API ne change pas le symbole d'un placement posé (il faut supprimer puis
  reposer) ; à faire avec une route `PATCH /placements/{id}` `symbole`.
- ~~Annuler ne couvre pas les écritures faites hors de l'éditeur (ligne de commande, import XML)~~ : fait dans le
  lot 7 des restes ([restes.md](architecture/restes.md)) : chaque commande d'écriture rejoint la même pile,
  `tableau annuler`, `tableau retablir`, `tableau historique`.
- Le presse-papiers du système reçoit le JSON de l'extrait (lisible, recollable dans une autre fenêtre de tableau) ;
  coller un autre texte sur la page laisse le presse-papiers interne.
