# Revue de code complète — 21/11/2026

Périmètre : tout `src/` (~57 000 lignes hors `vendor/`), `deploy/`, `docker/`, `exemples/profil-demo`. Cinq relectures parallèles (API et droits ; base n° 1 ; base n° 2 et migrations ; exports, bibliothèque et moteur ; éditeur JS). Les constats marqués ✔ ont été revérifiés dans le code par la session principale.

Rien à signaler sur : injection SQL (aucun f-string sur entrée utilisateur), XML (DOCTYPE et entités refusés avant parsing), `exemples/profil-demo` (0 erreur à `tableau profil verifier`).

## À corriger en priorité

| # | Fichier | Défaut | Gravité |
|---|---------|--------|---------|
| 1 | `db/annulation.py:576` ✔ | Annuler une création fait `session.delete` avec cascades : ce qu'un autre utilisateur a posé depuis sur l'objet disparaît sans conflit (page créée par DR, -K1 posé par PJ, DR annule → -K1 supprimé). | 🔴 Critique |
| 2 | `db/base.py:52` ✔ | Aucun `PRAGMA foreign_keys=ON` sous SQLite : tous les `ondelete` (CASCADE / SET NULL) sont ignorés, orphelins sous SQLite, IntegrityError sous PG là où SQLite passe. Les tests SQLite masquent les écarts. | 🔴 Haute |
| 3 | `db/depot_projets.py:546, 589` | Suppressions par retrait de collection (`appareils.remove`) résolues dans le flush : fonctions/points échappent au journal, aux droits, aux verrous et à l'annulation (Annuler rend -K1 sans ses fonctions). | 🔴 Haute |
| 4 | `db/depot_macros.py:1455` ✔ | Actualiser une macro qui perd une page supprime la page même non vide (la docstring dit « si elle est vide ») : le travail de l'utilisateur part en cascade ; représentation principale non réattribuée. | 🔴 Haute |
| 5 | `bibliotheque/controle.py:76` ✔ + `schemas/rendu.py:152` + `editeur.js:4280` | `verifier_svg` ignore les instructions de traitement `<?…?>` ; le SVG brut est inséré par `innerHTML` → XSS stockée via un symbole (`<?x ><img src=x onerror=…>?>`). Aussi : `url(` testé en casse exacte (`URL(` passe). | 🔴 Haute |
| 6 | `bibliotheque/modeles_3d.py:305` | glTF : un nœud peut citer deux fois le même enfant → visites exponentielles (460 octets = 1,9 s à 16 niveaux, double à chaque niveau). | 🔴 Haute |
| 7 | `api_connexion.py:95` ✔ | Mode `aucune` (défaut) : ni jeton CSRF ni contrôle de `Host`. Un site visité peut POSTer en `text/plain` sur `127.0.0.1:8000` (import de projet au nom de l'acteur) ; DNS rebinding pour lire. | 🔴 Haute |
| 8 | `oidc.py:322` ✔ | Utilisateur local retrouvé par `preferred_username`, ni `sub` ni `iss` : sur un IdP où ce nom est modifiable, `admin` côté IdP = admin local. | 🔴 Haute (selon IdP) |
| 9 | `expressions.py:21` ✔ | `**` et `*` non bornés : `9**9**9` ou `'x'*10**10` dans une formule ou une colonne de gabarit fige le processus / sature la RAM. `OverflowError`, `ValueError` non convertis → 500. | 🟠 Moyenne |

## Moyennes

| # | Fichier | Défaut |
|---|---------|--------|
| 10 | `api_schemas.py:461` ✔ | `GET /utilisateurs` (et `/roles`) sans droit requis : tout compte voit courriels, rôles, affectations. |
| 11 | `api_schemas.py:628` | Flux SSE : session revérifiée seulement à l'inactivité, droits jamais → un compte désactivé continue de recevoir. |
| 12 | `db/acces.py:449, 653` | Acteur inconnu/désactivé : lecture non filtrée (`lisible` → True), contraire du refus par défaut de l'écriture. |
| 13 | `oidc.py:214`, `db/connexions.py:97` | Demandes OIDC et limiteur d'essais non bornés en mémoire ; scrypt 16 Mio par `POST /connexion` → DoS sans authentification. |
| 14 | `db/verrous.py:124` | `prendre` sans `FOR UPDATE` : 500 (IntegrityError) au lieu de 409, double détention possible d'un verrou expiré sous PG. |
| 15 | `db/annulation.py:329, 345` | Rang de pile = dernier + 1 sans verrou ni unicité : deux onglets → même rang, Ctrl+Z ambigu. |
| 16 | `db/depot_automates.py:1408` | `adresser` fige l'adresse de départ de chaque carte : après ajout d'E/S sur la carte précédente, adresses en double. |
| 17 | `db/depot_xml.py:559` | Import XML : `<point-appareil>` non validé (appartenance, côté, position) contrairement à `ajouter_point_appareil`. |
| 18 | `schemas/rendu.py:195` | Caractères de contrôle (`\x0b` collé d'Excel) passent dans le SVG → export PDF et DXF du projet entier en échec. |
| 19 | `schemas/geometrie.py:236` | `nan`/`inf` acceptés dans un contour de découpe → G-code/DXF/CSV contiennent `nan`, JSON de l'API invalide. |
| 20 | `exports/dxf.py:281` | Drapeaux d'arc compacts (`a5 5 0 015 5`, sortie SVGO/Inkscape) → `ValueError`, export DXF en 500. |
| 21 | `editeur.js:2767` | `prendreVerrou` réentrant (PageDown maintenu) : une page reste verrouillée 30 min pour les autres. |
| 22 | `editeur.js:4276` | Erreur au chargement du SVG non rattrapée après changement de `etat.page` : on dessine sur A, les objets partent sur B. |
| 23 | `editeur.js:2978` ✔ | `etat.glisse` jamais affecté : un glisser en cours n'est pas protégé contre l'actualisation SSE (l'objet décroche). |
| 24 | `editeur.js:3367, 6433, 6788, 5558` | `chargerSchema`, implantation, 3D, historique : pas de contrôle de séquence/projet → réponse lente d'un projet A écrase B. |
| 25 | `editeur.js:2930` | `reserver` enregistre après les POST : fenêtre fermée avant réponse → appareil réservé jusqu'à expiration. |
| 26 | `editeur.js:4501` | Outil « placer » rendu après `await ecrire` : double-clic = symbole posé deux fois. |
| 27 | `editeur.js:5534` | `operation.cle/groupe` globaux : deux gestes qui se chevauchent partagent un groupe d'annulation. |
| 28 | `editeur.js:5341` | Supprimer/pivoter N objets = N rechargements complets (faire comme `deplacerSelection`). |
| 29 | `db/depot_schemas.py:1209` | Suppression de page : `reimbriquer` sur tout le projet à chaque objet → O(objets × projet). |
| 30 | `db/schemas.py:714` | `RoutageLieu` sans unicité (projet, lieu) et `.first()` sans tri → parties de câble comptées deux fois. |

## Basses (résumé)

- **API** : `/openapi.json` et `/docs` publics en mode `mot_de_passe` (`api_connexion.py:43`) ; en-tête `X-Tableau-Constats` non borné → 502 derrière proxy après commit (`api_schemas.py:304`) ; constats en ligne qui citent des repères hors du périmètre lisible (`en_ligne.py:210`) ; `filename=` non échappé, 500 sur `€`/`Œ` (`api.py:342`, `api_schemas.py:1656`).
- **Performance** : N+1 sur l'accueil (`api.py:243`, `resume_projets.py:66`) ; `lire_bornier` O(bornes × connexions) (`depot_borniers.py:436`) ; `moteur_de` resérialise le standard à chaque appel (`depot.py:150`) ; `liste.count` O(n²) (`depot_reperes.py:220`) ; `graphe.py:216` O(potentiels × définitions) ; fusion XML M×N (`depot_xml.py:679`) ; éditeur : aperçu de collage et tracé 3D sans requestAnimationFrame, contextes WebGL non libérés (`visionneuse3d.js:51, 854`), double visionneuse au double-clic.
- **Exactitude** : borne `PE-1` lue comme plage (`depot_borniers.py:248`) ; clé de fil dépendant de l'ordre des connexions (`depot_routage.py:828`) ; tri de symboles selon la collation (`depot_schemas.py:243`) ; suffixes `#2` d'instantané instables sous PG (`instantane.py:91`) ; `viewBox` à virgules ignorée (`rendu.py:75`) ; sous-chemin après `Z` mal repris en DXF (`dxf.py:244`) ; `KeyError`/`IntegrityError` → 500 à l'import XML (`depot_xml.py:410, 545`) ; import AML sans point de sauvegarde (`depot_aml.py:268`) ; downgrade 0029 différent SQLite/PG ; YAML de bibliothèque écrit sans renommage atomique et avant le commit (`depot_macros.py:2049`, `depot_ecriture_profil.py:113`) ; Échap pendant `envoyer` masque une écriture réussie (`editeur.js:2611`).

## Suite donnée (21/11/2026)

Les 9 priorités sont corrigées, fusionnées dans main et testées (suite SQLite complète, puis suite PostgreSQL, vertes) :

- 1, 2, 3 : `PRAGMA foreign_keys=ON` sous SQLite (OFF pendant les migrations) ; orphelins de collection supprimés explicitement avant le flush (`journal._orphelins`), donc journalisés et annulables ; annuler une création dont un objet a des dépendants hors de l'opération → 409. Aucun orphelin existant révélé.
- 4 : page perdue par une macro supprimée seulement vide (via `supprimer_page`), sinon gardée et signalée (`pages_conservees`).
- 5 : SVG de bibliothèque ré-sérialisé par liste blanche au rendu (`bibliotheque/svg.py`) ; `verifier_svg` refuse PI, commentaires, CDATA, DTD, `url(` en toute casse.
- 6 : glTF à enfant cité deux fois ou à deux parents refusé, visites bornées.
- 7 : contrôle de `Host` (`--hote-autorise`) et en-tête `X-Tableau` / `Origin` / `Bearer` exigé pour toute écriture, dans tous les modes.
- 8 : utilisateur OIDC lié à (`iss`, `sub`) à la première connexion (migration 0052).
- 9 : exposants, entiers et textes bornés dans les expressions ; erreurs Python converties en `ErreurExpression`.

## Verdict

Demande de corrections. Ordre conseillé : 2 (PRAGMA, puis rejouer la suite SQLite : il fera remonter des orphelins cachés), 1 et 3 (annulation), 4, 5 et 6 (contenu de bibliothèque non fiable), 7 et 8 (authentification), puis 9 et le reste.
