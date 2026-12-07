# Décisions techniques du lot 4 : éditeur de schémas SVG (2026-11-12)

> **Remplacé en partie par le recentrage EPLAN (2026-11-12, [modèle v0.2](modele-v0.2-eplan.md)).** Document et folio fusionnés en une page typée ; fils tracés, nœuds et reroutage orthogonal remplacés par l'autoconnecting et les symboles de liaison (angle, T) ; ajout des points de définition de liaison ; une borne est une fonction désignée de son bornier (`-X1:1`, non plus un rang) ; sources de cartouche `affaire.*`, `armoire.*`, `site.*`, `folio.*`, `document.*` remplacées par `page.*` et `structure.*` ; export filtré par `--structure` au lieu de `--armoire`. Restent valables : calcul des potentiels et renvois, moteur de graphe pur, rendu SVG serveur, contrôles, éditeur sans framework.

Une ligne de justification par choix.

| Choix | Pourquoi |
|---|---|
| **Saisi** : document, folio, placement de symbole, fil (polyligne), nœud, interruption, définition de potentiel, objet graphique. **Calculé** : connexions, potentiels, renvois, image des contacts, « page x/N », champs du cartouche | Principe 3 du modèle : rien de déductible n'est stocké, donc rien ne se désynchronise. |
| Connexions et potentiels **calculés à chaque lecture**, pas matérialisés | Les surcharges (couleur, section, embouts, état de câblage) arriveront avec le mode atelier ; d'ici là une table ne servirait qu'à se désynchroniser. |
| Moteur de graphe **pur** (`tableau.schemas.graphe`), sans base | Testable seul, réutilisable par l'import et la future vérification hors ligne. |
| Potentiel = composante connexe des fils ; **interruptions de même clé jointes**, même d'un folio à l'autre | C'est le renvoi de folio du schéma : la clé est le nom du potentiel transporté. |
| Les deux côtés d'une **borne de passage** sont reliés à l'intérieur de la borne (même potentiel, sans connexion de câblage) | Le fil arrive d'un côté et repart de l'autre : c'est un même conducteur électrique. |
| Nom d'un potentiel : **définition** posée sur un fil, sinon `{tension} {source}` (gabarit du standard) quand la tension est définie et qu'une sortie d'alimentation ou de protection s'y trouve, sinon la **clé** d'une interruption | Règle maison « +24VDC 22F1 » ; la source est trouvée, jamais devinée sans tension. |
| Connexions **de borne à borne** : un fil direct en donne une ; les bornes réunies par des nœuds sont **chaînées dans l'ordre de lecture** (folio, haut → bas, gauche → droite) | Ordre de câblage déterministe ; l'ordre explicite aux nœuds (`ordre_cablage`) viendra avec le mode atelier. |
| Désignation d'un point : `-K1:A1` ; pour une borne, `-X1:3` (rang de la borne) | Repère de destination (IEC 62491) ; c'est aussi le texte des étiquettes de fils. |
| **Renvois** calculés : interruptions (`/22.1`), fonction secondaire → fonction principale, et **image des contacts** sous la fonction principale (marquages + renvoi, `…` si non représentée) | Plus d'image des contacts tracée à la main ; la colonne vient de la grille du cartouche. |
| Contrôles du §5 ajoutés : point non raccordé (hors réserve), renvoi sans correspondant, définitions contradictoires, clés différentes réunies, **tension de bobine ≠ tension du potentiel**, port sans point de connexion | Un relais 48 V posé sur un potentiel 24 V est attrapé automatiquement. |
| Fils **orthogonaux** : un coude est ajouté entre deux points non alignés ; un fil à un coude au plus est rerouté quand on déplace une extrémité | Lisibilité du schéma sans moteur de routage ; un tracé manuel à plusieurs coudes est respecté. |
| Coordonnées en **mm**, alignées sur la grille de 2,5 mm ; cadre = format du cartouche, marges de 10 mm, bande de cartouche de 30 mm | Même unité que la bibliothèque de symboles (grille 2,5) ; un folio imprimé est à l'échelle. |
| **Rendu SVG côté serveur**, unique pour l'éditeur et l'impression ; l'éditeur ajoute les poignées (`data-type`, `data-id`, `data-port`) | Un seul code de dessin : ce qu'on voit est ce qu'on imprime ; le PDF partira du même SVG. |
| **Éditeur sans framework ni compilation** (HTML, CSS, module JS servis par FastAPI) | Pas de chaîne de build à maintenir pour un premier éditeur ; il appelle l'API et recharge le rendu après chaque écriture. |
| Interface **FR et DE** (dictionnaire dans l'éditeur, choix mémorisé) | Les équipes d'un même profil peuvent travailler en plusieurs langues ; les libellés métier sont déjà multilingues. |
| **API d'écriture des folios** seulement avec `tableau --acteur NOM api --ecriture`, écoute sur 127.0.0.1 | Pas d'authentification avant la décision d'hébergement ; chaque écriture reste attribuée et journalisée. |
| Changer l'article ou la quantité d'un appareil **garde les fonctions existantes** (même rang, même gabarit) et leurs représentations ; une fonction qui disparaît emporte ses représentations et ses fils | Modifier une nomenclature ne doit pas effacer le schéma. |
| L'**instantané de révision** résume les folios (représentations, fils, renvois) ; le diff signale les folios ajoutés, retirés ou modifiés | Base des nuages de révision ; format d'instantané passé en 2. |
| Source d'export **`schema`** : collections `connexions`, `extremites` (une étiquette par bout de fil), `bornes`, `appareils`, `potentiels` | Les étiquettes (pour un logiciel d'impression d'étiquettes), la liste de fils et le plan de bornes sont des gabarits du profil, pas du code. |
