# Écarts EPLAN : articles et données de base (13-parts)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. Vérifié dans tableau le 2026-12-08 par lecture du code et de la doc (aucun test lancé). Lot B12 (articles et rapports) le même jour : E-13-041 et E-13-129 passées à ✅, E-13-085 à ◐, E-13-145 complétée (reste ◐), 7 lignes B reportées (raison dans la ligne). Lot V5-4 : E-13-085 et E-13-145 passées à ✅ ; E-13-077 et E-13-080 restent reportées (taille). Lot nomenclature-fournitures (10/12) : E-13-077 (navigateur de nomenclature) et E-13-080 (fournitures) passées à ✅.

Remarque de fond : EPLAN copie les données de base dans chaque projet et les resynchronise ; tableau garde **une bibliothèque versionnée par profil** (YAML chargé en base, `src/tableau/db/bibliotheque.py`), lue en direct par les projets. Toutes les lignes de copie et de synchronisation sont donc « — » (choix de conception, pas un manque).

## Comptes

| ✅ | ◐ | ❌ | — | ? | Total |
|---|---|---|---|---|---|
| 43 | 36 | 40 | 72 | 0 | 191 |

| Prio A | Prio B | Prio C |
|---|---|---|
| 0 | 5 | 71 |

## Écarts (◐, ❌, ?)

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-13-146 | Commandes de la gestion des articles (créer, copier, modifier, supprimer) | Atelier d'articles et sa liste « Gestion des articles » : nouveau, copier, modifier, supprimer, rechercher, filtrer par origine, quel que soit le fichier de l'article | ✅ | A | `docs/guide/19-atelier-articles.md`. Un article d'un autre fichier se modifie par une surcharge dans `articles/atelier.yaml` (« Revenir à l'original ») et se supprime en le masquant ; article employé par un projet : avertissement et confirmation ; le fichier d'origine n'est jamais réécrit (`docs/architecture/format-profil.md`). [eplan.help](https://www.eplan.help/en-us/Infoportal/Content/Plattform/2027/Content/htm/articlesgui_d_artverw.htm) |
| E-13-020 | Variantes d'un article | non | ❌ | B | un article = `fabricant:reference` (`bibliotheque/schema.py` `Article.cle`) ; pas de variante sous le même numéro ; **reportée (lot B12)** : une variante change la clé d'article employée partout (projets, nomenclature, surcharges) : décision de modèle de données à prendre avec le métier |
| E-13-037 | Identification : n° d'article, n° de type, variantes | clé `fabricant:reference` | ◐ | B | pas de n° d'article distinct de la référence, pas de variante ; **reportée (lot B12)** : liée à E-13-020 (variantes, clé d'article) |
| E-13-041 | Article abandonné (« discontinued ») | article abandonné et article de remplacement | ✅ | B | lot B12 : `abandonne` et `remplacant` de l'article (`bibliotheque/schema.py`, colonnes de la migration 0071) ; atelier (case « Article abandonné », champ « Article de remplacement », filtre et pastille « abandonné »), `tableau biblio articles --filtre abandonne`, colonne `abandonne` de la nomenclature ; contrôle de la bibliothèque `bibliotheque.remplacant` (502044 à 502047 d'EPLAN). Pas de préfiltrage qui masque les abandonnés à la sélection (E-13-095, prio C) |
| E-13-047 | Macros liées à l'article | modèle 3D seulement | ◐ | B | `Article.modele_3d` ✅ ; pas de macro de schéma rattachée à l'article (l'appareil reçoit les fonctions, pas un dessin) ; **reportée (lot B12)** : poser une macro à la sélection de l'article touche la pose et le centre d'insertion, plus d'une demi-journée |
| E-13-064 | Export des données d'articles (EDZ, XML) | fichiers YAML du profil | ◐ | B | les YAML sont lisibles et transmissibles ; pas d'écriture EDZ ni XML d'EPLAN ; **reportée (lot B12)** : format d'échange d'EPLAN non documenté publiquement (EDZ est lu, pas écrit) ; à décider avec le métier si un export vers EPLAN est utile |
| E-13-077 | Navigateur de nomenclature | navigateur de nomenclature (arbre par article, liste par appareil) | ✅ | B | lot nomenclature-fournitures (10/12) : **Fenêtre › Navigateurs › Navigateur de nomenclature** (`db/depot_fournitures.py` `lire_navigateur`, `GET /projets/{id}/navigateur_nomenclature`) : vue arbre par article (quantité totale, emplois : appareils, objets d'implantation, ponts, barres de phase, fournitures ; appareils sans article) et vue liste par appareil (colonnes, tri, filtre) ; quantité modifiable sur place (`PATCH /articles_fonction/{id}`, fournitures), échange d'article, aller à l'appareil, ajouter et supprimer une fourniture. Restes (prio C) : filtres enregistrés, vues « fabricant », « fournisseur » et « Stücklistengruppierung » de l'arbre, « Gerät einfügen » depuis le navigateur, export et import de la nomenclature depuis le navigateur, sélection multiple à l'ajout dans l'éditeur (l'API et la ligne de commande l'acceptent). [eplan.help : Dialog Stückliste, Stücklistenartikel bearbeiten] |
| E-13-080 | Articles du projet sans appareil (fournitures) | fournitures (`Fourniture`) | ✅ | B | lot nomenclature-fournitures (10/12) : table `fourniture` (migration 0085) : un article du profil et sa quantité, attachés au projet, sans repère ni structure comme le « Projektartikel » d'EPLAN (`db/depot_fournitures.py`) ; nomenclature du projet entier (`fourniture` vrai, repère vide ; câble en mètres), rapports, numérotation des positions ; contrôle `fourniture.article_abandonne` ; échange XML (`<fournitures>`), instantané et comparaison de révisions ; annulation ; API (`/projets/{id}/fournitures`, `/fournitures/{id}`), `tableau fourniture ajouter|lister|modifier|supprimer` ; guide « Fournitures ». Écart assumé : un article n'est fourniture qu'une fois par projet (on change sa quantité) ; pas de structure, donc absentes d'une nomenclature filtrée (`+S01`). **Suite (lot fournitures-suite, 11/12, migration 0086)** : rattachement facultatif à une structure (`structure`, `+S01` ou `=A1+S01`, lue par `lire_structure`, repères du projet exigés) : la fourniture sort alors aussi dans la nomenclature de cette structure (niveaux inférieurs compris), toujours dans celle du projet entier ; l'écart assumé devient « un article une fois **par structure** » (unicité projet + article + structure, la structure vide comptant comme une valeur) ; remarque libre (`remarque`, reprise dans la ligne de nomenclature) ; rail, goulotte et barre de cuivre comptés en mètres comme le câble non confectionné (`unite_fourniture`, `CATEGORIES_AU_METRE`) ; ajout de plusieurs articles d'un coup dans l'éditeur (« Ajouter des fournitures… », un appel, une entrée d'annulation) ; `tableau fourniture … --structure --remarque --dans`. [eplan.help : Projektartikel hinzufügen, Glossar Projektartikel] |
| E-13-085 | Numéros de position (repères de nomenclature) | dialogue de numérotation, numéros enregistrés | ✅ | B | lot B12 : `numero_position` de chaque ligne de nomenclature (`db/nomenclature.py`), colonne des formulaires, en tête de `tableau nomenclature` ; lot V5-4 : **Projet › Numéroter les positions…** (`numeroter_positions`) : départ, pas, même numéro pour un même article (sinon un par position), nouveau départ à chaque structure, `=` ou `+`, toutes ou seulement les positions sans numéro, aperçu dont la colonne cible reste modifiable ; numéros enregistrés dans `Projet.positions` (migration 0077, annulable), effacés par `effacer_positions` ; `POST /projets/{id}/numeroter-positions`, `GET`/`DELETE /projets/{id}/positions`, `tableau positions` ; sans numérotation : calculé comme avant. Pas de largeur de champ (zéros en tête), ni de liste des numéros sur le symbole (FUNC_ARTICLE_POSNR_LIST) |
| E-13-129 | Échanger un article, trouver les articles abandonnés | changer d'article ✅, articles abandonnés ✅ | ✅ | B | « Changer d'article… », `bornier article`, `cable changer-article`, `automate changer-article` ; lot B12 : l'article de remplacement d'un article abandonné est proposé d'office (éditeur), le contrôle du projet signale les appareils qui portent un article abandonné (`appareil.article_abandonne`, 007024 d'EPLAN) |
| E-13-144 | Fenêtre de gestion des articles et vues | atelier (liste + aperçu 3D + fiche) | ◐ | B | pas d'arbre par groupe de produits ni de vue tableau ; **reportée (lot B12)** : refonte de la liste de l'atelier (arbre, vue tableau à colonnes) ; E-13-077 est fait, cette refonte reste à part |
| E-13-145 | Rechercher et filtrer dans la gestion des articles | recherche ✅, filtre par propriété ✅, schémas de filtre ✅ | ✅ | B | `tableau biblio chercher`, recherche de l'atelier ; lot B12 : filtre par propriété (`In>=10;fabricant=acme`, opérateurs = != < <= > >= ~, attributs compris) dans l'atelier, l'API (`propriete`) et `tableau biblio articles --propriete` ; lot V5-4 : critère « modèle de fonction » `fonction` (code, libellé ou nom d'une fonction du modèle, `= != ~`, `depot_bibliotheque.filtre_proprietes`), schémas de filtre nommés de l'atelier (recherche, origine, filtre par propriété) gardés par utilisateur dans son navigateur, par profil, comme le stockage par défaut d'EPLAN (pas d'export ni d'import des schémas, pas de recherche prolongée dans un portail) |
| E-13-014 | Images d'aperçu des données de base | image d'article | ◐ | C | `Article.image` ; aperçus de macros et symboles en fichiers : non vérifié |
| E-13-018 | Niveaux de l'arbre sous les articles (listes d'accessoires, gabarits) | intégrés à l'article | ◐ | C | perçage et accessoires sont dans l'article, pas des fiches à part partagées |
| E-13-021 | Copier un article, coller des données | copier ✅ | ◐ | C | « Copier l'article ouvert » de l'atelier ; pas de collage de données de tableur |
| E-13-022 | Article principal et accessoire | liste fixe d'accessoires | ◐ | C | pas d'indicateur « est un accessoire » |
| E-13-023 | Listes d'accessoires au choix | non | ❌ | C | retiré au recentrage (inventaire § 3 : « accessoires proposés au choix » ❌) |
| E-13-026 | Modules (positions avec repère subordonné) | non | ❌ | C | seuls les ensembles (`est_ensemble`, `composition`) |
| E-13-027 | Modules mécaniques | non | ❌ | C | — |
| E-13-028 | Éclatement des modules et ensembles | lignes par composant | ◐ | C | la nomenclature écrit une ligne par composant (`db/nomenclature.py`) ; pas d'éclatement à la pose ni de niveau réglable |
| E-13-029 | Articles complémentaires | non | ❌ | C | — |
| E-13-031 | Règles du modèle de fonctions (comparaison d'appareils) | non | ❌ | C | pas de champs d'identification choisis par définition |
| E-13-034 | Comparer des articles | non | ❌ | C | — |
| E-13-042 | Attributs, groupe de fonctions, groupe d'articles | classes ETIM/ECLASS, catégorie | ◐ | C | pas de groupe de fonctions ni de groupe d'articles |
| E-13-043 | Gabarit de points de connexion de l'article | raccordements + marquages | ◐ | C | `Dimensions.raccordements` (x, y, z) et `GabaritPoint` ; pas de plages de section ni de nombre de fils par point |
| E-13-044 | Données de rapport sur l'article (sous-formulaire, symboles de rapport) | non | ❌ | C | — |
| E-13-045 | Documents externes | fiche technique + image | ◐ | C | `fiche_technique` (un seul document) et `image` |
| E-13-049 | Prix et conditionnement | offres | ◐ | C | `Offre` (prix, devise, quantité minimale, validité) ; pas de quantité par emballage |
| E-13-050 | Données techniques, barres | attributs de barre lus par le calcul | ✅ | C | lot jeux de barres (10/12) : attributs `section` (mm²), `I_admissible` (A), `P_dissipee_m` (W/m à I admissible), `resistance_lineique` (mΩ/m), `materiau` d'un article de barre ; dimensions `hauteur` × `profondeur` = hauteur × épaisseur d'une barre ; lus par `pertes_jeu_barres` et le bilan thermique ; exemple `acme:CU-30x10` ([`implantation.yaml`](../../../exemples/profil-demo/bibliotheque/articles/implantation.yaml)) ; pas d'onglet dédié dans l'atelier des articles (attributs libres) |
| E-13-051 | Certification | non | ❌ | C | possible en attribut libre, sans champ dédié |
| E-13-052 | Onglet de synthèse et schémas d'affichage | non | ❌ | C | — |
| E-13-053 | Propriétés d'article définies par l'utilisateur, schémas | attributs libres | ◐ | C | pas de schéma de propriétés |
| E-13-054 | Protection en écriture de propriétés | lecture seule des articles hors atelier | ◐ | C | pas de liste de propriétés protégées |
| E-13-056 | Valeurs de sécurité (B10d, PL…) | non | ❌ | C | — |
| E-13-057 | Onglet accessoires | liste fixe | ◐ | C | voir E-13-022 |
| E-13-058 | Placement des accessoires | butée, plaque d'extrémité, séparateur | ◐ | C | `Accessoire.implantation` ; pas de variantes d'installation ni de point de base |
| E-13-060 | Gabarit de points de connexion (table) | partiel | ◐ | C | voir E-13-043 |
| E-13-061 | Règles du gabarit de points de connexion (1 ou 2 fils) | non | ❌ | C | — |
| E-13-062 | Données de boîtier (portes, plaques, zones interdites, rails) | objets d'implantation | ❌ | C | l'article n'a pas de champs de portes ni de plaques ; armoire, plaque et porte se posent comme objets d'implantation |
| E-13-063 | Schémas de tableaux configurables | non | ❌ | C | — |
| E-13-068 | Import VDMA 66413 | non | ❌ | C | seuls BMEcat et EDZ (`bibliotheque/catalogues.py`) |
| E-13-069 | Édition externe des articles | YAML éditable | ◐ | C | pas d'aller-retour Excel |
| E-13-070 | XML des articles : structure | lecture | ◐ | C | racine `partsmanagement` lue (`catalogues.py`), pas écrite |
| E-13-071 | XML des articles : balises | lecture | ◐ | C | idem |
| E-13-072 | XML des articles : clés de définition de fonction | par table de correspondance | ◐ | C | définitions EPLAN traduites si la table les donne |
| E-13-073 | XML des articles : listes de sélection | non | ❌ | C | aucune lecture des listes de sélection dans `catalogues.py` (grep) |
| E-13-076 | Coller des données dans les fiches | non | ❌ | C | — |
| E-13-160 | XML : sens du modèle de fonctions selon le type d'article | lecture partielle | ◐ | C | modèle de fonctions repris si ses définitions sont dans la table de correspondance |
| E-13-161 | XML : identifiants 3D des modèles de fonctions | non | ❌ | C | macros et 3D de l'EDZ (`.ema`) non lus (restes § c) |
| E-13-078 | Vues arborescentes de la nomenclature | non | ❌ | C | — |
| E-13-079 | Commandes du navigateur de nomenclature | ailleurs | ◐ | C | ajouter un article à l'appareil et changer d'article existent hors navigateur |
| E-13-081 | Groupes de nomenclature | non | ❌ | C | une propriété libre d'appareil peut servir de tri dans un formulaire |
| E-13-082 | Ce qui compte comme article (réglages) | règle fixe | ◐ | C | représentation externe exclue ; pas de réglages |
| E-13-083 | Articles sur les liaisons | articles de pont | ◐ | C | `Pont.article` ; article sur point de définition de liaison : non vérifié |
| E-13-086 | Export et import de la nomenclature | export ✅ | ◐ | C | gabarits d'export xlsx/csv ; import de nomenclature retiré (inventaire § 3) |
| E-13-126 | Éditer les articles non placés et du projet | non | ❌ | C | — |
| E-13-131 | Filtres et saisies rapides du navigateur | non | ❌ | C | — |
| E-13-132 | Autres commandes du navigateur | non | ❌ | C | — |
| E-13-133 | Accès au navigateur depuis les éditeurs | non | ❌ | C | — |
| E-13-134 | Champs relus à l'import de nomenclature | non | ❌ | C | — |
| E-13-091 | Affectation des propriétés ECLASS | caractéristiques ETIM | ◐ | C | caractéristiques ETIM → attributs ; propriétés ECLASS : classe seulement |
| E-13-092 | Réglages de l'import ECLASS | simulation, `--remplacer` | ◐ | C | pas de réglage propre à ECLASS |
| E-13-094 | Configuration de l'arbre | non | ❌ | C | — |
| E-13-095 | Préfiltrage des articles | non | ❌ | C | — |
| E-13-096 | Sélection d'article et d'appareil | liste filtrée par saisie | ◐ | C | champ Article de la création d'appareil (`docs/guide/04-symboles-et-appareils.md`) ; pas de filtre sur la fonction principale |
| E-13-148 | Onglet Info d'un nœud | non | ❌ | C | — |
| E-13-150 | Onglet propriétés : vues et schémas | non | ❌ | C | — |
| E-13-151 | Schémas de propriétés utilisateur | non | ❌ | C | — |
| E-13-154 | Positions d'un ensemble | article, quantité | ◐ | C | `Composant` ; pas de n° de position ni de texte |
| E-13-155 | Ensemble éclaté à la sélection, placement réparti | non | ❌ | C | — |
| E-13-156 | Positions d'un module | non | ❌ | C | — |
| E-13-157 | Réglages utilisateur des articles | non | ❌ | C | — |
| E-13-158 | Catégories de connexion | nature des points | ◐ | C | `NaturePoint` fixe ; pas de liste réglable |
| E-13-166 | Objets liés sous les articles dans l'arbre | non | ❌ | C | — |
| E-13-168 | Dialogue de comparaison d'articles | non | ❌ | C | — |
| E-13-143 | Détail de la comparaison d'articles | non | ❌ | C | — |
| E-13-170 | Schémas de propriétés utilisateur (2027) | non | ❌ | C | — |
| E-13-171 | Protection en écriture (2027) | partielle | ◐ | C | voir E-13-054 |
| E-13-172 | Plus de 70 propriétés d'article nouvelles | attributs libres | ◐ | C | aucune propriété dédiée |
| E-13-173 | Global Asset ID | identifiants libres | ◐ | C | se range dans `identifiants`, sans champ dédié |
| E-13-174 | Articles remplacés, étiquettes, favoris | non | ❌ | C | — |
| E-13-140 | Normes préférées des macros de schéma | non | ❌ | C | pas de macro liée à l'article (E-13-047) |
| E-13-178 | Dialogue de choix de classe d'application ECLASS | non | ❌ | C | — |

## Présent (✅)

- E-13-135 : sortes de données de base (profil = standard avec cartouches, formulaires, contrôles + bibliothèque avec symboles, macros, articles, dictionnaire + projets de base ; `docs/architecture/inventaire-eplan.md` § 1-2)
- E-13-138 : macros et données de base (lien insertion → macro gardé, `tableau macro actualiser` ; mieux qu'EPLAN qui oublie le lien)
- E-13-139 : formulaire mémorisé avec le rapport du projet (`Rapport.formulaire`, `db/schemas.py`)
- E-13-141 : bibliothèques de symboles du projet (multipolaire, unifilaire, choisies par le type de page)
- E-13-017 : arbre de groupes de produits (`Article.categorie` hiérarchique `borne/passage/…`)
- E-13-019 : créer un article (atelier, `docs/guide/19-atelier-articles.md`)
- E-13-024 : liste d'accessoires ajoutée entière à la nomenclature (`Article.accessoires`)
- E-13-025 : ensembles (`est_ensemble`, `composition`)
- E-13-030 : modèle de fonctions de l'article (`Article.fonctions`, `GabaritFonction`)
- E-13-032 : unités et devises (mm, `Grandeur.unite`, `Offre.devise` ISO)
- E-13-033 : contrôle des données d'articles (`tableau biblio verifier`, `bibliotheque/controle.py`, « Vérifier » de l'atelier)
- E-13-142 : périmètre de la gestion des articles (articles, fabricants, fournisseurs, offres, gabarits, accessoires)
- E-13-038 : désignations multilingues et données libres (`designation`, `attributs`, `notes`)
- E-13-039 : numéros externes (`identifiants` par schéma d'identifiant, `SchemaIdentifiant`)
- E-13-040 : fabricants et fournisseurs (`Fabricant`, `Fournisseur`, `code_court`)
- E-13-048 : données de montage (dimensions, profondeur de montage, dégagements, fixation, `hauteur_u`)
- E-13-055 : gabarits de perçage (`Article.percage`)
- E-13-059 : types de découpes (trou, taraudage, ronde, rectangulaire, contour libre)
- E-13-149 : messages du contrôle des articles (sortie de `biblio verifier`, bandeau de l'atelier)
- E-13-152 : propriétés libres anciennes (`attributs`, `notes`)
- E-13-065 : import de données d'articles (`tableau biblio importer` : nouveau, modifié, inchangé, conflit, simulation)
- E-13-066 : schémas d'affectation des champs (table de correspondance de l'import)
- E-13-067 : champs protégés à l'import (corrections manuelles jamais écrasées sans `--remplacer`)
- E-13-075 : unités du XML (`length-unit` converti en mm, `weight-unit` gardé avec le poids ; `catalogues.py`)
- E-13-074 : groupes de produits du XML (table de correspondance → catégorie)
- E-13-084 : articles de l'implantation dans la nomenclature (rails, goulottes, plaques, armoire)
- E-13-087 : champs du fichier d'export (colonnes libres des gabarits d'export)
- E-13-127 : articles placés (navigateur d'implantation, `tableau implantation montrer`)
- E-13-128 : placer un article depuis le navigateur (appareils non placés, `tableau implantation placer`)
- E-13-130 : ajouter un article à un appareil (`tableau appareil article`)
- E-13-088 : import BMEcat (1.2 et 2005, `catalogues.py`)
- E-13-089 : affectation de la structure de classes (ETIM, ECLASS → catégorie)
- E-13-090 : affectation des champs BMEcat (table de correspondance)
- E-13-093 : données d'article multilingues (désignations par langue)
- E-13-164 : mise à jour d'une base ancienne (`tableau db migrer`, migrations Alembic)
- E-13-175 : n° ERP/PDM sans limite de longueur (`identifiants` en chaîne libre)

## Hors cible (—)

- E-13-001, E-13-002, E-13-004 à E-13-006, E-13-008, E-13-009, E-13-136, E-13-137, E-13-015 : copie des données de base dans le projet et synchronisation (tableau lit la bibliothèque versionnée du profil, sans copie ; un changement d'article est signalé, p. ex. `implantation.dimensions`)
- E-13-003 : volumes de données (pas une fonction)
- E-13-007 : comparaison de noms de fichiers sans casse (système de fichiers Windows)
- E-13-010 : synchronisation avec les données d'origine de l'éditeur EPLAN (profil versionné par git)
- E-13-011 : schémas de répertoires (dossiers Windows d'EPLAN ; ici `profil.dossier`)
- E-13-012, E-13-013, E-13-035, E-13-036, E-13-165, E-13-176 : Eplan Cloud
- E-13-177 : génération d'aperçus pour l'explorateur Windows et le cloud
- E-13-016, E-13-159 : sources Access / SQL Server (ici SQLite ou PostgreSQL)
- E-13-046 : métiers (fluide, process : hors périmètre, restes § d)
- E-13-147 : optimiser la base (maintenance propre à Access/SQL Server)
- E-13-153 : migrer les anciennes propriétés libres (historique EPLAN)
- E-13-097 à E-13-111, E-13-167 : Eplan Data Portal et ses services en ligne (connexion directe : restes § b ; l'archive EDZ s'importe)
- E-13-112 à E-13-125, E-13-162, E-13-163, E-13-179 à E-13-191 : API .NET et actions d'EPLAN (tableau a son API HTTP et sa ligne de commande)
- E-13-169 : recherche du dialogue de synchronisation (pas de synchronisation, voir plus haut)
