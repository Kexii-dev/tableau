# Deuxième analyse du code — 21/11/2026

Six relectures parallèles, après la fusion des 9 corrections prioritaires de la [première revue](revue-code-2026-11-21.md) (dont les constats ne sont pas répétés) : corrections du jour, API et droits, logique métier, imports/exports, éditeur, tests et outillage. ✔ = revérifié par la session principale.

**Sain** : migrations = modèles (0 écart, `compare_metadata`) ; aller-retour XML et AML à l'identique sur DEMO et POMPE-01 ; aucune XSS nouvelle dans l'éditeur ; aucune régression grave des corrections du jour (Garde, liste blanche SVG, bornes d'expressions, glTF, migration 0052 vérifiés) ; aucun secret en clair dans `deploy/`.

## À corriger en priorité

| # | Fichier | Défaut | Gravité |
|---|---------|--------|---------|
| 1 | `db/base.py:51` ✔ | SQLite (pysqlite) : un `begin_nested()` ouvert alors que la transaction n'a fait que lire devient la transaction elle-même ; son RELEASE **commite**, le rollback suivant ne défait rien. Import XML refusé → projet quand même en base ; `actualiser_insertions` à moitié écrite ; `before_commit` (droits, annulation, événements SSE) joué deux fois. Reproduit. | 🔴 Haute |
| 2 | `db/acces.py:882`, `api_schemas.py:488` ✔ | Retirer le dernier rôle `administration` (ou l'ôter du rôle) désactive en silence la gestion des droits : tout compte reçoit tous les droits et peut se faire administrateur. Reproduit. | 🔴 Haute |
| 3 | `api_connexion.py:208` ✔ | Blocage testé avant le mot de passe : 5 essais anonymes toutes les 15 min bloquent l'administrateur à vie. | 🔴 Haute |
| 4 | `api_schemas.py:964, 1007` (+1810, 1659, 1799) | Simulations (`simuler: true`) calculées sur la session non filtrée : une lectrice limitée à =A1 lit les textes et repères de =A2 via `traduire`, `numeroter-reperes`. Reproduit. | 🔴 Haute |
| 5 | `db/depot_macros.py:1249` | Actualiser une macro qui refait un appareil le supprime puis le recrée : ponts, réserves (et probablement adresses, mnémoniques, textes de borne) ajoutés dans le projet sont perdus, sans mention au rapport. Reproduit (ponts, réserve). | 🔴 Haute |
| 6 | `db/schemas.py:239` ✔ | `point_appareil.point_id` en `ondelete=CASCADE` sans relation ORM : supprimer une fonction efface en base les points de boîte noire qui la représentent, hors journal, verrous et annulation (actif aussi sous SQLite depuis le PRAGMA). Perte définitive à l'annulation. | 🔴 Haute |
| 7 | `db/depot_projets.py:293`, `standard/reperage.py:160` | Syntaxe de repère avec folio (`{blatt}`, admise par le standard) : `proposer_identifiant` lève `ErreurGabarit` → 500 à toute création d'appareil, câble ou carte sans repère, et à l'insertion/au collage de macro. | 🔴 Haute |
| 8 | `db/depot_dxf.py:171` | Blocs DXF imbriqués éclatés sans compter les entités visitées : ×10 par niveau, ~400 s à 8 niveaux pour un fichier de 20 Ko. | 🔴 Haute |
| 9 | `editeur.js:5426, 5507, 5554` ✔ | Raccourcis : seuls INPUT/SELECT/TEXTAREA sont écartés. Focus sur une ligne de navigateur ou un bouton → Suppr supprime la sélection de la page sans confirmation, Tab change sa variante (et piège le focus), Entrée lance la création de macro. | 🔴 Haute |

## Moyennes

| # | Fichier | Défaut | Suite donnée |
|---|---------|--------|---|
| 10 | `exports/xml_projet.py:101`, `exports/aml.py:71` | Caractère de contrôle (`\x0b` collé d'Excel) écrit tel quel : l'archive XML ou le projet de base est illisible au réimport, découvert à la restauration. | ✅ 26db227 — textes rendus écrivibles en XML 1.0 à l'écriture (`\x0b`, `\x0c` → saut de ligne, autres contrôles retirés), XML et AML |
| 11 | `db/depot_dxf.py:151`, `db/depot_xml.py:83`, `db/depot_cables.py:179, 287`, `catalogues.py:309` | `nan`/`inf` acceptés (coordonnées DXF/XML, longueurs de câble, dimensions de catalogue) → JSON invalide, « nan m » en nomenclature, refus JSONB sous PG. | ✅ 26db227 — DXF déjà corrigé (9b783bc) ; import XML, longueurs de câble et nombres des catalogues refusent `nan`/`inf` ; API : nombres non finis → 422 (1b160e7) |
| 12 | `exports/aml.py:394, 521` | Parcours AML récursif sans borne : 3 000 éléments imbriqués (132 Ko) → `RecursionError` → 500. | ✅ 26db227 — imbrication bornée à 100 niveaux (éléments et classes), refus clair |
| 13 | `bibliotheque/catalogues.py:708, 720` | Un article BMEcat invalide (`chf` en minuscules, prix négatif) fait tomber tout l'import sur une trace pydantic. | ✅ 26db227 — devise mise en majuscules, prix négatif ou devise invalide signalé et non repris, article hors bornes refusé seul |
| 14 | `db/depot_automates.py:1438` | `adresser(manquants=True)` adresse d'après le rang : après suppression de I3 et ajout, la nouvelle entrée reçoit %I0.7, déjà prise, au lieu de %I0.3 libre. | ✅ 8498420 — chaque point sans adresse prend la première adresse calculée de son type encore libre sur la carte |
| 15 | `db/depot_macros.py:543` | Macro d'implantation tournée : positions en sens horaire, rotation des appareils ajoutée en sens trigonométrique → appareils retournés de 180° à 90°/270° (perçages, faces de raccordement). Le test actuel fige ce comportement. | ✅ 8498420 — rotation des appareils placés = −rotation de la macro (sens du SVG, celui des positions) ; test corrigé (270 au lieu de 90) |
| 16 | `db/depot_macros.py:1748, 1775` | Copier-coller d'un contact seul crée un relais complet (article compté en plus) ; d'une borne, un nouveau bornier -X2 au lieu de -X1:5. | ✅ 8498420 — contact seul : appareil sans article, le contact fonction principale (comme EPLAN) ; borne : ajoutée à la suite du bornier existant (`-X1:5`) en mode d'insertion par défaut |
| 17 | `db/depot_reperes.py:244` | Mode `manquants` : les deux doublons sont renumérotés, y compris l'original déjà câblé. | ✅ 1b160e7 — le premier dans l'ordre de lecture garde son repère, seuls les autres sont renumérotés |
| 18 | `db/controles.py:35`, `depot_reperes.py:301` | `portee_unicite: projet` : =A1-K1 et =A2-K1 non signalés en doublon, alors que numérotation et macros les tiennent pour tels. | ✅ 1b160e7 — `controler_doublons` et la fin de numérotation comparent l'identifiant seul en portée `projet` |
| 19 | `api_schemas.py:1244, 1427, 1599`, `depot_projets.py:457` | `nombre` de bornes / broches / points non borné et boucle quadratique : `{"nombre": 200000}` occupe un fil des dizaines de minutes. | ✅ 1b160e7 — 1000 bornes, broches ou points d'automate au plus en une fois (`NOMBRE_MAX`), boucles linéaires |
| 20 | `api_schemas.py:511`, `db/verrous.py:122` | Durée de verrou non bornée (verrou jusqu'en 2036 sur tout le projet) ; `"abc"` ou `1e12` → 500. | ✅ 1b160e7 — de 1 min à 24 h (`DUREE_MAX`) depuis l'API et la ligne de commande ; `abc`, `1e12` → 422 |
| 21 | `oidc.py:357` | Lien (`iss`, `sub`) impossible à défaire (aucune commande) alors que le message le promet : changement de realm ou compte recréé → tous refusés, SQL à la main. | ✅ 95dc729 — `tableau utilisateur delier-oidc IDENTIFIANT` (FR/DE/EN, sessions fermées) ; le refus « déjà lié » nomme la commande ; guide à jour |
| 22 | `db/base.py:68` | `SessionTableau.delete` sans autoflush : un enfant en attente d'un parent supprimé part en IntegrityError (500) au lieu d'être emporté. Régression du jour, aucun appel réel trouvé. | ✅ 95dc729 — `delete` écrit d'abord les objets nouveaux en attente : l'enfant tout juste créé est emporté par la cascade |
| 23 | `editeur.js:8758` | Sur l'écran d'accueil, Ctrl+X/Z/D/V et F2 agissent sur la page cachée ; le menu Édition y reste actif. | ✅ déjà corrigé par 57df4a1 (actions de la page grisées sur l'accueil, `test_accueil_grise_les_actions_de_la_page`) ; revérifié |
| 24 | `editeur.js:9466` | Ctrl+K liste et exécute les actions des dialogues fermés : « Valider la révision », « Vérifier/Valider la page » signent sans confirmation ; « Créer » écrit avec les champs cachés. | ✅ 5010e7f — l'action d'un bouton de dialogue fermé ouvre le dialogue sur ce bouton au lieu d'agir |
| 25 | `editeur.js:3309` | `etat.ecriture` (droit du projet ouvert) commande aussi les actions globales (Nouveau projet, Importer…) : grisées à tort ou actives à tort. | ✅ 5010e7f — `ecriture: "global"` (éditeur en écriture et droit `projet.creer` du compte) pour Nouveau projet, Nouveau depuis un modèle, Importer un projet |
| 26 | `editeur.js:11316, 3058` | Retour à l'accueil sans rendre le verrou de page ; l'actualisation SSE le reprend même sur l'accueil. | ✅ 5010e7f — l'accueil rend le verrou de la page ; l'actualisation ne le reprend pas ; le retour au projet le reprend |
| 27 | `editeur.js:2819` | `recharger()` dans le même `try` que l'écriture : un rechargement en échec fait annoncer « refusé » une écriture réussie → l'utilisateur la refait. | ✅ 5010e7f — rechargement hors du `try` de l'écriture (et de l'annulation) : signalé, l'écriture n'est pas annoncée refusée |
| 28 | `pyproject.toml:69`, `tests/conftest.py:121` ✔ | Fichiers temporaires des tests conservés dans `/tmp` (tmpfs = RAM) : 1,3 à 2,1 Gio pris en permanence. Piste pour les gels. | ✅ 11ce7b1 (avant cette passe) |
| 29 | `pyproject.toml:44` | Groupe `dev` sans `uvicorn` ni extra `step` : après le `uv sync` du README, 4 tests échouent et les tests STEP sont sautés sans bruit. | ✅ 034dc81 — `uvicorn` et OpenCASCADE dans le groupe `dev` ; README à jour |
| 30 | `tests/test_droits_projet.py:649` | Test sans `--db` : crée `./tableau.db` et dépend de `TABLEAU_DB_URL`. | ✅ 034dc81 — `tableau api` dit l'erreur d'arguments OIDC avant d'ouvrir la base ; test dans un dossier temporaire |
| 31 | `tests/conftest.py:66, 96` | Hook xdist sans `optionalhook=True` (`-p no:xdist` impossible) ; bases PG de test nommées par worker seulement, sans garde : deux suites simultanées se vident mutuellement, une URL erronée vide la vraie base. | ✅ 034dc81 — crochet `optionalhook` ; base de test refusée sans « test » dans son nom ; verrou consultatif par base de worker (une seconde suite s'arrête) |
| 32 | `tests/test_api_schemas.py:22` (+~40 fichiers) | La couche HTTP (175 routes) ne tourne jamais sous PostgreSQL ; chaque fichier rejoue les 53 migrations. | ✅ 034dc81, 5a8de9c — migrations : `migrer_modele` copie une base migrée une fois par processus (62 appels, 51 fichiers) ; fixture `url_base` ; tests HTTP de `test_api_schemas`, `test_droits_verrous`, `test_import_aml` (et ceux qui importent leur base) sous PostgreSQL aussi ; puis (5a8de9c) les tests HTTP de 57 autres fichiers passent à `url_base` (aides `_base_fichier` / `_base` comprises) et tournent aussi sous PostgreSQL ; seul `test_automates::test_migration_reprend_l_automate_en_station` reste sur SQLite (descente de migration sur une base à part) ; les tests de ligne de commande seuls, hors couche HTTP, aussi. Défaut révélé sous PostgreSQL, corrigé (9b97efc) : JSONB rend les clés d'un texte multilingue triées (« de » avant « fr ») et la ligne de commande prenait « le premier » (`macro lister` en allemand, valeurs d'un jeu dans un autre ordre) → `dans_la_langue` (langue d'affichage, puis français) ; puis les mêmes lectures hors ligne de commande passent par `dans_les_langues(textes, *langues)` (langues visées, puis français, puis la première langue par ordre alphabétique) : nom de page et description de structure du cartouche, libellés des champs de cartouche, description de bord de macro (`schemas/rendu.py`), noms de pages, structures et appareils de l'éditeur (`api_schemas._texte`), contenu d'un texte posé (`depot_schemas.ajouter_objet`), nomenclature (`texte_langue`), libellé de formulaire de rapport, libellé de machine (`exports/machines.py`), paramètres multilingues des messages (`constats._en`), textes des catalogues BMEcat/EPLAN (dont le nom de caractéristique `FNAME`, lu désormais dans la langue de l'import comme ses valeurs) ; laissé : `GabaritFonction` (`bibliotheque/schema.py`), dont le premier nom écrit est l'identifiant de la fonction (lu du fichier de bibliothèque, jamais d'un JSONB) |
| 33 | `docs/guide/01-demarrer.md:38` ✔ | Le guide dit que `--hote 0.0.0.0` suffit pour le réseau : faux depuis le contrôle Host (`--hote-autorise` requis). | ✅ déjà corrigé par 51d554d (guide : `--hote 0.0.0.0 --hote-autorise …`) ; revérifié |

## Basses (résumé)

Suite donnée (46c87c9, tests dans `tests/test_revue_2026_11_21_b.py`) : ✅ pages `10a` (tri naturel) ; ✅ injection de formule
dans `textes.csv` (apostrophe devant `=`, `+`, `-`, `@`, retirée à l'import) ; ✅ `--hote-autorise https://…` ; ✅ code mort
retiré ; ✅ README (`--with cadquery-ocp`, 034dc81) ; ✅ NaN → 422 dans l'API (`nombre()`, 1b160e7).

Suite donnée aux autres (07/12/2026, un test par point dans `tests/test_revue_2026_11_21_b.py` ou le fichier du domaine) :

- **Données** (95816a8) : ✅ `RoutageLieu` : ses réglages (`parametres`, surcharges comprises) passent par l'échange XML
  (`<routages>`), le résultat se recalcule (routage périmé à l'import) ; ✅ événements SSE en double sous SQLite : déjà
  corrigé avec le n° 1 (écouteurs de commit à la racine), test ajouté pour un point de sauvegarde ouvert après lecture ;
  ✅ `_orphelins` voit un enfant détaché par son côté (`fonction.appareil = None`, collection non chargée) ; ✅ min/max
  glTF égaux aux float32 écrits ; ✅ `svg_omis` : attributs retirés au rendu et imbrication trop profonde signalés en
  avertissement (le dessin se charge, les dangers restent des erreurs).
- **Métier** (b716714) : ✅ point de définition posé au milieu du plus long tronçon (sur une liaison coudée) ;
  ✅ nomenclature récapitulative : une ligne par article et par unité ; ✅ groupe de formats PE : rôle PE, couleur PE du
  standard, broche PE de fiche ou point de nature PE (règle de `depot_cables.est_pe`).
- **API** (0fef6f7) : ✅ corps refusés (413) par `Content-Length` avant lecture, sinon dès que le flux dépasse la limite
  de la route (`LimiteCorps`) ; ✅ vérifié, validé et visa signés par l'utilisateur de la session, du jour (initiales d'un
  autre ou date dans le corps : 422) ; ✅ champ attendu absent du corps : 422 (`Corps`), plus 500 ; ✅ `/docs` et
  `/openapi.json` derrière la garde (hôte, connexion), `/redoc` retiré.
- **Éditeur** (a945a75) : ✅ Maj+F10 avec un outil armé : menu de la page ; ✅ entrées d'écriture grisées sur une page,
  un appareil ou une borne tenus par un autre (« Réservé par … ») ; ✅ refus de réservation affiché tel quel ;
  ✅ `deplacerSelection` : dialogue de conflit ; ✅ simulations ni « Enregistré » ni annulables ; ✅ onze dialogues avec
  `aria-labelledby` et boucle de focus ; ✅ `Alt+N` en plus de `Ctrl+N` (registre `ACTIONS`, `autres`).
- **Outillage** (c0b2259) : ✅ `article_cable` (GET, POST), `insertions/actualiser` et `lignes_rapport` testés par
  l'API ; ✅ `deploy/vps1/` réduit à une note qui renvoie à `deploy/demo/` (les unités sans durcissement partent avec) ;
  ✅ borne haute à la version majeure suivante pour les dépendances directes (`uv.lock` : spécificateurs seulement).
  Reste : tests sautés en permanence sans `TABLEAU_PROFILS` (hors de ce lot).

Décisions : le routage lui-même ne s'échange pas (il se recalcule, comme avant) ; seuls ses réglages le font. Le PE
d'une liaison suit le type de potentiel PE d'EPLAN, reconnu comme pour les câbles. Seule la ligne de commande
d'administration (`tableau revision viser --initiales`, `verifier --initiales`) signe pour un autre ; le vérifié / validé
**de la page** (`PATCH /pages/{id}/verification`) reste une propriété saisie librement, comme « Geprüft von » d'EPLAN.
Une entrée « Nouvelle page avant/après » est grisée aussi quand la page de référence est tenue par un autre (l'insertion
peut renuméroter). Corps JSON au plus 32 Mio hors imports de fichiers (XML 200 Mio, AML et DXF 50 Mio, atelier 20 Mio).

- **Métier** : pages `10a` triées après toutes les pages numériques ✔ (`depot_schemas.py:129`) ; point de définition posé hors d'une liaison coudée (`depot_schemas.py:2308`) ; nomenclature récapitulative qui additionne mètres et pièces (`nomenclature.py:206`) ; PE reconnu par rôle seulement pour les numéros de liaison (`depot_liaisons.py:158`).
- **API** : corps lus entièrement avant `TAILLE_MAX` (imports de plusieurs Gio) ; visa et vérification signables au nom d'un autre et antidatables (`depot_projets.py:716`, `revisions_pages.py:175`) ; injection de formule dans `textes.csv` ; KeyError/NaN → 500 au lieu de 422 ; `--hote-autorise https://…` lu comme l'hôte « https » ; `/docs` et `/openapi.json` hors garde.
- **Données** : `RoutageLieu` absent de l'export XML (réglages de routage perdus) ; min/max glTF non conformes en float32 ; événements SSE en double sous SQLite (lié au n° 1) ; `_orphelins` ne voit pas `enfant.parent = None` sur collection non chargée ; `verifier_svg` ne signale pas les attributs que le rendu retire.
- **Éditeur** : Maj+F10 agit sur le symbole à poser ; entrées de page/bornier actives sur une page ou un bornier tenus par un autre ; 403 de réservation affiché « Réservé par ? » ; `deplacerSelection` sans dialogue de conflit ; simulations annoncées « Enregistré » ; onze dialogues sans titre accessible ni boucle de focus ; Ctrl+N réservé par les navigateurs.
- **Outillage** : dépendances en `>=` sans borne haute ; README et un test recommandent encore `--with cadquery-ocp` ; `deploy/vps1/` décrit une pré-version supprimée, unités sans durcissement ; code mort (`empreinte_json`, `alignement_miroir`) ; 3 routes jamais testées par l'API (`article_cable`, `insertions/actualiser`, `lignes_rapport`) ; tests sautés en permanence sans `TABLEAU_PROFILS`.

## Suite donnée (07/12/2026)

Moyennes n° 10 à 33 traitées (tableau ci-dessus), une non-régression par numéro dans `tests/test_revue_2026_11_21_b.py`
(ou dans le fichier de tests du domaine). Décisions prises, au plus près d'EPLAN Electric P8 :

- n° 10 : un caractère de contrôle est **retiré à l'écriture** (tabulation verticale et saut de page deviennent un saut de
  ligne) plutôt que refusé à la saisie : XML 1.0 ne peut pas les écrire, même échappés ;
- n° 15 : la rotation d'une macro tourne tout dans le sens du SVG (horaire à l'écran) ; la rotation d'implantation d'un
  appareil se compte dans le sens trigonométrique vu de face, elle diminue donc de la rotation de la macro ;
- n° 16 : un contact copié sans sa bobine devient la fonction principale d'un appareil sans article (EPLAN coche
  « fonction principale » sur un symbole posé sous un nouveau repère ; l'article est porté par la fonction principale) ;
- n° 17 : de deux doublons, le premier dans l'ordre de lecture des pages garde son repère ;
- n° 19, 20 : 1000 éléments par demande, verrou de 24 h au plus (prolongeable en le reprenant) ;
- n° 24 : une commande de dialogue lancée par Ctrl+K ouvre son dialogue (confirmation à l'écran) au lieu d'agir ;
- n° 32 : un texte multilingue s'affiche dans la langue d'affichage, à défaut en français, jamais « le premier » (son
  ordre dépend de la base) ; les valeurs d'un jeu de macro suivent l'ordre des variables.

## Verdict

Demande de corrections. Ordre conseillé : 1 (savepoints SQLite : contournement pysqlite documenté par SQLAlchemy, `isolation_level`/`BEGIN` explicite), 2 et 3 (administration), 4, 5 et 6 (pertes de données), 7, 8 et 9, puis 28 (RAM de la machine) et le reste.
