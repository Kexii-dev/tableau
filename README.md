# tableau

**Alternative open source à EPLAN Electric P8** : une webapp pour concevoir des tableaux électriques (commande, distribution, télécommunication). Elle couvre le schéma, la bibliothèque, la nomenclature, les listes de fils et de bornes, les révisions, puis l'implantation.

Le programme **suit EPLAN**. Le noyau est générique ; chaque organisation y applique un **profil** (son standard et sa bibliothèque), qui joue le rôle du projet de base et des données de base d'EPLAN.

Phase actuelle : **recentrage sur EPLAN** ([inventaire](docs/architecture/inventaire-eplan.md), [modèle v0.2](docs/architecture/modele-v0.2-eplan.md)). En place :
- projet à **repères de structure** IEC 81346 (`==`, `=`, `++`, `+`, `&`, `#`) ; une armoire est un lieu de montage `+` ;
- **appareils** et **fonctions** ; les fonctions principales portent les articles ; une **borne** est une fonction désignée de son bornier (`-X1:1`) ;
- **accessoires** en liste fixe par article ;
- **import de catalogues** fabricant BMEcat et EDZ vers la bibliothèque du profil, comme EPLAN ;
- **pages** typées : multipolaire, **unifilaire** (symboles unifilaires, nombre de conducteurs, renvois croisés avec le multipolaire), **vue d'ensemble** de tout appareil (tous ses points, renvois croisés avec le multipolaire ; vue d'ensemble automate et de fiche), **graphique** (dessin libre), implantation 2D (un placement par article, **porte et vues de côté**, accessoires de rail **proposés** depuis la liste d'accessoires de l'article), **armoire en 3D** tirée de l'implantation (Pro Panel, étape 1 : pavés aux dimensions des articles, profondeur de montage, visionneuse dans l'éditeur, collisions et cohérence des vues de côté, export glTF ; étape 2 : **routage des fils** dans les goulottes et les chemins de routage, plus court chemin, longueur avec réserve de raccordement, remplissage des goulottes, liste des fils routés, fils en 3D ; étape 3 : **gabarits de perçage** des articles, usinages de la plaque, de la porte et des parois, contrôles, plan de perçage coté, exports DXF par pièce et CSV pour la fabrication, usinages en 3D ; formats des machines par post-processeur ; étape 4 : **modèles 3D d'article** glTF ou STL de la bibliothèque, affichés à la place des pavés et copiés dans l'export glTF, **export STEP** AP214 de l'armoire en boîtes nommées par repère ; finitions : **zones interdites au perçage**, **contours libres** de découpe, **câbles routés en entier** (faisceau, remplissage, longueur proposée), usinages sur les pages 2D, **plan de perçage dessiné** dans le PDF, STEP validé par OpenCASCADE), **page de garde** (formulaire du standard) et rapport ; symboles placés en **variantes A à H** (comme EPLAN : quatre rotations, les mêmes en miroir ; la bibliothèque restreint les variantes d'un symbole ou leur donne un dessin propre), **symboles de liaison** (angle, T dessiné en point ou **en T** selon le standard, **double dérivation**, avec **ordre de câblage choisi au nœud**), **autoconnecting** et **lignes de liaison dessinées** à la main (droites ou **coudées**, elles **suivent le symbole déplacé**), renvois de page, **renvois de paires** (une fonction dessinée deux fois, la seconde en renvoi de paire ; renvoi de paire d'une fonction d'un **autre repère** par son repère affiché, et **affichage des renvois** réglable par symbole, comme EPLAN), points de définition de **potentiel** (modifiables depuis le navigateur des potentiels) et de **liaison**, **numérotation des liaisons** (dont par point de départ et d'arrivée, **groupes de formats** par portée et **écrasement des désignations de borne**), **renvoi d'un pont** entre bornes de pages différentes et **numérotation des repères d'appareil** selon le standard ; **désignations de point en double** sur un appareil (deux « + » d'une alimentation : admises et signalées par un message réglable, comme EPLAN) et **boîte noire de plusieurs fonctions** (points d'autres fonctions de l'appareil, symboles posés dans la boîte qui en prennent le repère : un autre appareil posé dedans y est **imbriqué**, `-U1-H1`, comme EPLAN ; contenu supprimé avec la boîte) ; **reprise du repère** d'un symbole sans repère depuis son voisin de gauche (ou de droite et du dessous, cadre GOST ; « Nur aus Kästen » : de la boîte seulement) ; alimentation à deux « + » dessinée par son symbole à quatre ports, choisi d'office ; modèles de fonction en double signalés (P007016) ;
- **câbles** comme EPLAN : conducteurs du modèle de fonctions, rôles (N, PE), affectation automatique (ordre `source`, `trait` ou **`broches`** de la fiche cible), **plusieurs conducteurs PE** admis ou signalés, **paires** (Paarindex) gardées ensemble, blindage dessiné avec son point de blindage, **blindage réparti** sur plusieurs pages, **blindage extérieur ou de paire** et blindage de **représentation externe** (sa connexion hors de la liste de liaisons), **appareils raccordés comme source et cible** (broches sautées), **changement d'article qui change les conducteurs** (repris, créés, retirés, gardés hors article et signalés ; **réaffectation choisie** des conducteurs vers les positions du nouvel article, comme les flèches de « Kabel bearbeiten » ; câble confectionné compris, ses fiches suivent l'article), **échange des connexions de deux conducteurs**, **fonctions et connexions de représentation externe** (hors de la liste de liaisons, des contrôles et de la nomenclature), câbles confectionnés et leurs fiches **repérées sous le câble** (`-W1-X1`), **« Artikel erzeugen »** (article de câble confectionné tiré du schéma, écrit dans le profil, directement depuis l'éditeur), câble vers le terrain **routé jusqu'à son entrée dans l'armoire** (vue de face ou paroi ; longueur intérieure routée, extérieure saisie), **câble par plusieurs lieux de montage** (partie routée dans chaque lieu, longueurs additionnées) ;
- **fiches** : broches mâles, femelles et paires, **fiches de plusieurs appareils** (fiche mâle et fiche femelle de repères différents appariées : même potentiel, plan de fiche commun), **fiches en chaîne** (fiche intermédiaire) et **connecteur de câble enfiché** dans l'embase d'un appareil ;
- **automates** : cartes dans la structure de l'automate (station, châssis, emplacement), **réglages par CPU** (format d'adresse de la station hérité par ses cartes), points avec adresse, mnémonique et bus, **points multipolaires** (un point, plusieurs pôles, une adresse), adressage, **topologie de bus** (maître, système de bus et plage d'adresse, sens, liaisons et câbles de bus, ordre des stations, contrôles, navigateur de bus), **liaisons de bus déduites des lignes du schéma**, **interfaces de bus** et port principal, **réseaux physiques** distincts des réseaux logiques, **plusieurs CPU** d'une station (noms de CPU, adresses uniques par CPU), **changement d'article** d'une carte (points repris par désignation) ; échange avec le logiciel d'automate par **AutomationML** (export, et **import** qui met à jour le projet par repère, crée les cartes, points et liaisons de bus absents, signale ce qui manque au fichier, avec simulation) et table de mnémoniques ;
- potentiels, connexions, renvois et image des contacts calculés ; contrôles à **schéma de vérification réglable** (catalogue des règles, chacune activée ou non, avec sa gravité), messages traités pour tous les schémas ou pour un seul ; **dictionnaire de traduction** du profil et traduction du projet, textes libres du dessin compris, par segments (entrée entière, phrase ou mot), parties exclues de la traduction (`{{…}}`) et mots à ne pas traduire ; rendu SVG ;
- échanges comme EPLAN : **export DXF** des pages (mm, calques, symboles en blocs ; zip de toutes les pages ; DWG par conversion externe) et **import DXF** en éléments graphiques sur toute page de dessin, schéma compris (textes à leur hauteur, leur angle et leur alignement, hachures, solides et cotes éclatées ; calques du fichier choisis dans la fenêtre d'import) ; **échange XML du projet entier** (export documenté et versionné, import sous un autre code, dans le même profil ou un autre, articles absents signalés, aller-retour identique ; **fusion** dans un projet existant, comme l'insertion d'une macro de page) ;
- révisions figées avec visas, **révisions de page** (indice propre à chaque page, incrémenté pour les seules pages modifiées, montré au cartouche et listé par page), **vérifié et validé** sur la révision et sur la page (et dans les **propriétés de la page à tout moment**, sans révision figée, comme EPLAN), **nuages de révision** et marque de modification (zones changées depuis la dernière révision figée, dessinées sur les pages et dans le PDF, effacées à l'indice suivant), **comparaison** de deux révisions ou de deux projets ; nomenclature calculée ; rapports xlsx/csv **filtrés par structure** ; API HTTP ;
- éditeur web : panneau des appareils, **navigateurs** (appareils, implantation, câbles, fiches, **bus**, potentiels, bornier) en vue arbre ou **liste** comme EPLAN (colonnes choisies parmi les propriétés, tri par l'en-tête, filtre, réglages retenus par utilisateur), **glisser-déposer** d'une fonction non placée sur la page ou d'un appareil sur l'implantation, **édition en masse** des propriétés d'appareils, de câbles et de bornes (tout ou rien ; article de tout appareil ; `<<Différentes valeurs>>` champ par champ, comme EPLAN) et **numérotation des repères d'une sélection**, éditeur de bornier, **vue 3D de l'armoire** (three.js r170 sous licence MIT, embarqué dans `src/tableau/editeur/vendor/` avec sa licence ; rendu SVG sans WebGL ; fils routés dessinés de leur couleur, bouton « Router les fils », outil « Chemin de routage », bouton « Usinages » : plan de perçage et exports), fenêtres de câble et de fiche, liste des entrées-sorties et **vue d'ensemble automate**, macros (bord de macro définissant ou référençant, macro de boîte noire, **macro tournée** à l'insertion, **représentation d'implantation liée** proposée après l'insertion, **macros de symbole dans la sélection de symboles**, **macro créée enregistrée dans le profil**, qui est rechargé, comme EPLAN l'écrit dans sa bibliothèque de macros), rapports, **création de projet**, panneau des **structures** (ajouter, renommer, décrire un repère) et panneau des **révisions** (nouvelle révision, figer, viser, révision de la page, vérifier et valider, nuages, comparaison). Toutes les saisies passent par une fenêtre de dialogue (listes quand les valeurs sont connues, validation, Entrée / Échap), en français, en allemand ou en anglais ; aucune boîte `prompt()`, donc l'éditeur marche aussi dans le navigateur intégré de l'application de bureau.

L'éditeur dans le navigateur et la base de démonstration sont en cours d'adaptation au modèle v0.2.

**Guide d'utilisation** (pour l'électricien et le dessinateur) : [`docs/guide/`](docs/guide/index.md), aussi ouvert
dans l'éditeur par Aide › Guide d'utilisation ou F1.

## Démarrage

```bash
uv sync          # groupe dev compris : tout ce que les tests utilisent (OpenCASCADE ~380 Mo)
uv run pytest
uv run tableau profil verifier exemples/profil-demo
```

Tests : `uv run pytest` (SQLite seul), ou en parallèle `uv run pytest -n auto` (pytest-xdist, plafonné à 6 workers ; `TABLEAU_TEST_WORKERS` le baisse sur une machine juste en mémoire). Ne lancez jamais deux suites complètes en même temps. Avec PostgreSQL en plus :

```bash
TABLEAU_TEST_PG_URL=postgresql+psycopg://tableau:tableau-dev@127.0.0.1:55433/tableau_test uv run pytest -n auto
```

Les migrations ne tournent qu'une fois par session (et par worker) : chaque test reçoit une copie d'une base SQLite modèle, ou une base PostgreSQL vidée (`TRUNCATE`) et remise dans l'état d'après migration ; la base de démonstration est construite une fois puis restaurée de même. `tests/test_migrations.py` vérifie les migrations de bout en bout (montée depuis une base vide, descente, remontée). En parallèle, chaque worker a sa base PostgreSQL (`tableau_test_gw0`, `tableau_test_gw1`…, créées au besoin : le rôle doit pouvoir créer des bases) ; le test des migrations utilise `tableau_test_migrations` (ou `tableau_test_gw0_migrations`…).

Avec PostgreSQL (`docker compose up -d`, port local 55433) :

```bash
export TABLEAU_DB_URL=postgresql+psycopg://tableau:tableau-dev@127.0.0.1:55433/tableau
uv run tableau db migrer
uv run tableau --acteur moi profil charger exemples/profil-demo --publier
uv run tableau repere verifier exemples/profil-demo -- -K5 21K5
uv run tableau repere convertir exemples/profil-demo folio-lettre-numero 21K5 41K5
uv run tableau biblio chercher demo "100 200 301"
uv run tableau biblio importer exemples/profil-demo catalogue.xml --categories table.yaml --simuler  # BMEcat, EDZ
```

Un projet, sa structure, ses appareils, une révision et un rapport (les repères qui commencent par `-` se placent après `--`). La suite s'exécute dans l'ordre sur une base neuve ; quelques lignes montrent seulement la syntaxe et supposent des objets qu'elle ne crée pas (liaisons dessinées et potentiels, doublon de repère à traiter, -K2, -K9, -A1, -X3, pages 2, 8, 10 et 50, fichiers `F.yaml`, `table.csv`, `catalogue.xml`, `facade.dxf`) :

```bash
uv run tableau --acteur moi projet creer demo P1 "Projet un" --propriete client="Client exemple"
uv run tableau --acteur moi structure ajouter demo P1 =A1 --description "Commande"
uv run tableau --acteur moi structure ajouter demo P1 +S01 --description "Coffret"
uv run tableau --acteur moi appareil ajouter demo P1 --structure =A1+S01 --article volta:RL-24-1W
uv run tableau --acteur moi bornier bornes demo P1 --structure =A1+S01 -- -X1 acme:TB-2.5-GR 8
uv run tableau --acteur moi bornier article demo P1 --bornes 7-8 -- =A1+S01-X1 acme:TB-2.5-PE   # article de plusieurs bornes
uv run tableau --acteur moi bornier bornes demo P1 --structure =A1+S01 -- -X1 acme:DTB-2.5 1   # borne à deux étages (X1:9)
uv run tableau --acteur moi bornier principale demo P1 --niveau 2 -- =A1+S01-X1:9   # borne principale d'une borne à étages
uv run tableau --acteur moi bornier modifier demo P1 --bornes 1-2 --texte "Pompe" --propriete couleur=gris -- =A1+S01-X1   # propriétés de plusieurs bornes
uv run tableau --acteur moi bornier modifier demo P1 --bornes 3 --article acme:DTB-2.5 -- =A1+S01-X1   # les étages suivent l'article
uv run tableau --acteur moi page ajouter demo P1 1 --structure =A1+S01 --nom "Alimentation"
uv run tableau --acteur moi page ajouter demo P1 31 --structure =A1+S01 --type implantation --echelle 1:5
uv run tableau --acteur moi page ajouter demo P1 0 --structure =A1+S01 --type garde       # page de garde
uv run tableau --acteur moi page dessin demo P1 1 ligne 20 20 --x2 60 --y2 40             # dessin libre
uv run tableau symbole variantes demo                     # variantes A à H admises par chaque symbole
uv run tableau --acteur moi symbole placer demo P1 1 100 60 --variante B -- -K1   # bobine horizontale (B : 90°)
uv run tableau --acteur moi symbole placer demo P1 1 140 60 --fonction contact -- -K1
uv run tableau --acteur moi symbole variante demo P1 1 E --fonction contact -- -K1  # E à H : en miroir
uv run tableau --acteur moi boite-noire poser demo P1 1 30 80 --point PE --point PE -- -K9   # deux « PE » : admis, signalés (appareil.point_double)
uv run tableau --acteur moi boite-noire symbole demo P1 1 40 90 --symbole contact_no --nom contact -- -K9   # symbole dans la boîte : fonction de -K9
uv run tableau --acteur moi implantation objet demo P1 31 armoire 0 0 --article acme:CF-600x800   # armoire (porte, vues de côté)
uv run tableau --acteur moi implantation objet demo P1 31 plaque 0 0 --article acme:MP-600x800
uv run tableau --acteur moi implantation objet demo P1 31 rail 20 100 --longueur 400 --article acme:TS35-7.5
uv run tableau --acteur moi implantation placer demo P1 31 --rail R1 -- -X1   # bornes à la suite sur le rail
uv run tableau --acteur moi implantation accessoire demo P1 R1 butee --article acme:STOP-35  # butée d'extrémité
uv run tableau --acteur moi implantation tourner demo P1 31 90 -- -X1:1  # appareil tourné (dimensions échangées)
uv run tableau --acteur moi implantation objet demo P1 31 rail 20 300 --longueur 400 --article acme:TS35-7.5-KIT --accessoires  # butées proposées, posées
uv run tableau --acteur moi page ajouter demo P1 32 --structure =A1+S01 --type implantation --echelle 1:5 --vue porte
uv run tableau --acteur moi implantation objet demo P1 32 porte 0 0      # porte aux dimensions de l'armoire du lieu
uv run tableau implantation montrer demo P1             # navigateur d'implantation : placés, non placés
uv run tableau --acteur moi implantation exporter-3d demo P1 31 --sortie armoire.glb   # armoire en 3D (glTF), contrôles 3D
uv run tableau --acteur moi implantation exporter-3d demo P1 31 --format step --sortie armoire.step   # STEP AP214
uv run pytest tests/test_pro_panel_finitions.py -k step_occ   # STEP relu par OpenCASCADE (dans le groupe dev, ~380 Mo)
uv run tableau --acteur moi implantation objet demo P1 32 zone_interdite 40 470 --largeur 520 --hauteur 40   # Sperrfläche
uv run tableau --acteur moi implantation objet demo P1 32 decoupe 150 330 --forme contour --points "0,0; 140,0; 140,60; 100,90; 0,90"
uv run tableau --acteur moi implantation router demo P1 31                       # routage des fils et des câbles : longueurs, chemins
uv run tableau implantation usinages demo P1 31 --dxf usinages/ --csv usinages.csv  # plan de perçage, DXF et CSV
uv run tableau --acteur moi cable ajouter demo P1 acme:CBL-M12-4-2M --structure =A1   # câble confectionné : ses fiches aussi
uv run tableau --acteur moi cable ajouter demo P1 acme:CBL-4X0.5-CY --structure =A1+S01 --identifiant=-W3   # câble blindé
uv run tableau --acteur moi cable blindage demo P1 1 55 125 120 125 --direction haut -- -W3  # blindage et point de blindage
uv run tableau --acteur moi cable regler demo P1 --ordre trait -- -W1   # ordre d'affectation (source, comme EPLAN, trait ou broches)
uv run tableau --acteur moi cable regler demo P1 --pe-multiples oui --entree EC1 --longueur-exterieure 12 -- -W1   # PE, entrée d'armoire
uv run tableau --acteur moi cable blindage demo P1 2 55 125 120 125 --nom SH -- -W3   # même nom sur une autre page : blindage réparti
uv run tableau cable article demo P1 --dossier profil --reference CBL-W1-2M -- -W1   # « Artikel erzeugen » : article écrit dans le profil
uv run tableau --acteur moi cable article demo P1 --dans-profil --reference CBL-W1-2M -- -W1   # et la bibliothèque rechargée
uv run tableau --acteur moi fiche enficher demo P1 -- -W1-X2 -X10   # fiche du câble confectionné enfichée dans l'embase
uv run tableau --acteur moi cable regler demo P1 --raccordes oui -- -W1   # source et cible : appareils raccordés, broches sautées
uv run tableau --acteur moi cable regler demo P1 --blindage SH --externe oui -- -W3   # blindage de représentation externe
uv run tableau --acteur moi boite-noire symbole demo P1 21 50 50 --de-appareil=-H1 -- -U1   # -H1 dans la boîte : -U1-H1
uv run tableau --acteur moi symbole reprendre demo P1 21 80 50 --symbole contact_no   # repère repris du voisin de gauche
uv run tableau --acteur moi symbole reprendre demo P1 21 80 60 --symbole contact_no --boites-seulement   # « Nur aus Kästen »
uv run tableau --acteur moi boite-noire supprimer demo P1 21 -- -U1   # la boîte et ce qui est posé dedans
uv run tableau --acteur moi liaisons numeroter demo P1   # --tout : renuméroter (les numéros manuels restent)
uv run tableau --acteur moi liaisons dessiner demo P1 1 50 90 80 120   # ligne de liaison entre deux points non alignés
uv run tableau --acteur moi liaisons noeud demo P1 1 100 100 --cibles gauche,bas   # ordre de câblage au T (1re, 2e cible)
uv run tableau --acteur moi liaisons noeud demo P1 1 100 100 --representation t   # ce T dessiné en T (projet : réglage du projet)
uv run tableau --acteur moi liaisons dessiner demo P1 1 50 90 80 120 --coude 50,105 --coude 80,105   # ligne coudée
uv run tableau --acteur moi liaisons noeud demo P1 1 150 100 --type double   # double dérivation (Doppelabzweig)
uv run tableau --acteur moi potentiel modifier demo P1 --nom 0V --type moins -- -K1:A2   # écrit sur ses points de définition
uv run tableau --acteur moi appareil numeroter demo P1 --simuler  # repères d'appareil : aperçu, puis sans --simuler
uv run tableau --acteur moi appareil numeroter demo P1 --pages 2 --appareils=-K1,-K9  # une sélection seulement
uv run tableau --acteur moi appareil modifier demo P1 --libelle Pompe --propriete lot=A -- -K1 -K2  # édition en masse
uv run tableau --acteur moi cable changer-article demo P1 --reaffecter 1=BK -- -W2 acme:CBL-5G1.5  # Kabel bearbeiten
uv run tableau macro inserees demo P1                    # macros insérées : à jour, périmée (profil rechargé)
uv run tableau --acteur moi macro actualiser demo P1     # met les insertions périmées à jour (--simulation d'abord)
uv run tableau --acteur moi macro actualiser demo P1 --choix=-F1:libelle=macro   # conflit tranché champ par champ
uv run tableau --acteur moi macro bord demo P1 1 50 30 40 110 depart --insertion 60,40   # bord de macro (Makrokasten)
uv run tableau --acteur moi macro inserer demo P1 1 200 100 depart-relais --rotation 90   # macro tournée entière
uv run tableau --acteur moi macro inserer demo P1 1 300 100 depart-relais --miroir --bord   # retournée, avec son bord
uv run tableau --acteur moi macro bord-objets demo P1 depart --repere=-K9   # objet hors du bord affecté à la main
# autre représentation (implantation) posée sur les appareils d'une insertion : … macro inserer … --variante B --liee 1a2b3c4d
uv run tableau macro generer demo P1 depart --fichier profil/bibliotheque/macros/depart.yaml  # macro depuis ses bords
uv run tableau --acteur moi macro generer demo P1 depart --dans-profil   # écrite dans le dossier du profil, bibliothèque rechargée
uv run tableau macro creer demo P1 1 --boite =A1+S01-A1 --fichier F.yaml   # macro de boîte noire (macro de symbole)
uv run tableau projet controler demo P1                  # --masquer-traites : sans les messages traités
uv run tableau message lister demo P1                    # constats numérotés, traités ou non, et marquages sans objet
uv run tableau regles lister --en-ligne                  # règles vérifiables à la saisie (mode `en_ligne` du schéma)
uv run tableau --acteur moi message traiter demo P1 --commentaire "doublon voulu" -- reperage.doublon =A1+S01-K1
                                                         # --portee schema : pour le seul schéma de vérification du projet
uv run tableau --acteur moi message rouvrir demo P1 --numero 3   # ou REGLE [OBJET], comme pour traiter
uv run tableau --acteur moi message nettoyer demo P1     # efface les marquages dont le constat a disparu
uv run tableau nomenclature demo P1 --structure +S01
uv run tableau --acteur moi revision creer demo P1 "Premier jet"
uv run tableau --acteur moi revision figer demo P1
uv run tableau --acteur moi revision viser demo P1 etabli --initiales XY
uv run tableau --acteur moi revision verifier demo P1 --page "=A1+S01/1"   # vérifié par / le de la page (puis valider)
uv run tableau --acteur moi page verification demo P1 "=A1+S01/1" --valide-par CD   # propriétés de page, sans révision figée
uv run tableau revision pages demo P1                      # indice propre à chaque page et son historique
uv run tableau --acteur moi revision nuages demo P1        # zones modifiées depuis la dernière révision figée
uv run tableau revision comparer demo P1 --de 0.1          # comparaison avec l'état courant (ou --a, --autre-projet)
uv run tableau exporter demo P1 nomenclature --structure +S01 --sortie .
uv run tableau --acteur moi automate vue-ensemble demo P1 "=A1+S01/8" -- -A1   # vue d'ensemble automate
uv run tableau --acteur moi appareil vue-ensemble demo P1 "=A1+S01/10" -- -K1  # vue d'ensemble d'un appareil
uv run tableau --acteur moi symbole placer demo P1 "=A1+S01/2" 150 110 --fonction bobine --paire -- -K1  # renvoi de paire
uv run tableau --acteur moi symbole renvois demo P1 "=A1+S01/2" jamais --fonction bobine -- -K1  # renvois masqués (Querverweisanzeige)
uv run tableau --acteur moi fiche apparier demo P1 -- -X2 -X3     # fiche mâle -X2 enfichée dans la fiche femelle -X3
uv run tableau automate aml demo P1 --sortie .            # configuration automate en AutomationML (CAEX)
uv run tableau --acteur moi automate importer-aml demo P1 Automates_P1.aml --simuler  # import AML (rapport sans écrire)
uv run tableau --acteur moi automate station demo P1 API1 --cpu=-A1 --format cei  # réglages par CPU (format de la station)
uv run tableau --acteur moi automate bus demo P1                 # topologie de bus : maître, ordre des stations, liaisons (saisies, dessinées), réseaux physiques
uv run tableau --acteur moi automate mnemoniques demo P1 table.csv --simuler  # table de mnémoniques (adresse → mnémonique)
uv run tableau --acteur moi rapport ajouter demo P1 plan-bornier 300 --structure "=A1&RAP"
uv run tableau --acteur moi rapport generer demo P1      # actualise tous les rapports (pages de rapport)
uv run --extra pdf tableau pdf demo P1 --sortie .        # PDF navigable : signets par structure, renvois et hyperliens cliquables (cairo requis)
uv run --extra dxf tableau page dxf demo P1 "=A1+S01/1" --sortie .   # page en DXF (sans page : toutes, en zip)
uv run --extra dxf tableau --acteur moi page importer-dxf demo P1 "=A1+S01/50" facade.dxf --x 40 --y 200 --simuler
uv run tableau projet exporter-xml demo P1 --sortie . --revisions   # projet entier en XML (format : docs/architecture/format-xml-projet.md)
uv run tableau --acteur moi projet importer-xml demo P1-COPIE P1.xml --simuler   # recréé sous un autre code
uv run tableau --acteur moi projet fusionner-xml demo P1 P2.xml --pages-existantes ajouter --simuler  # fusionné dans P1
uv run tableau --acteur moi cable regler demo P1 --entree "EC1;EC5;EC6" --longueur-exterieure 40 -- -W3  # par deux armoires
uv run --extra api tableau api --port 8000      # API de lecture : /profils, /profils/demo/projets/P1/nomenclature…
```

Travail à plusieurs : utilisateurs, rôles, droits et verrous (voir le [modèle](docs/architecture/modele-de-donnees.md#utilisateurs-droits-et-verrous)).

```bash
uv run tableau droit lister                       # catalogue des droits du noyau
uv run tableau --acteur moi utilisateur ajouter dr --nom "David R" --initiales DR --role administrateur
uv run tableau --acteur dr utilisateur ajouter pj --nom "Paul J" --role projeteur
uv run tableau utilisateur lister                 # rôles, état, gestion des droits active ou non
uv run tableau --acteur dr role creer viseur --nom Viseur --droit projet.lire --droit revision.viser
uv run tableau --acteur pj verrou prendre demo P1 --page "=A1+S01/1"   # verrou d'écriture sur une page
uv run tableau verrou lister demo P1              # détenteur, depuis quand, vivant ou expiré
uv run tableau --acteur pj verrou liberer demo P1 --tout
```

Tant qu'aucun administrateur n'est déclaré, la gestion des droits est **inactive** : les bases et les acteurs libres existants continuent de fonctionner. Dès qu'un administrateur actif existe, un acteur inconnu ne peut plus écrire (la lecture reste ouverte).

Liste complète des commandes : docstrings de [`cli.py`](src/tableau/cli.py), [`cli_projets.py`](src/tableau/cli_projets.py) et [`cli_acces.py`](src/tableau/cli_acces.py).

### Lancer l'API et l'éditeur

Sur un poste seul, sans authentification : l'acteur est déclaré au lancement et l'API n'écoute que sur 127.0.0.1 (quiconque atteint le port agit sous ce nom ; un avertissement s'affiche si `--hote` vise une autre adresse).

```bash
uv run --extra api tableau --acteur dr api --ecriture          # http://127.0.0.1:8000/editeur/
```

À plusieurs, **chaque requête porte son utilisateur** : mot de passe par utilisateur, connexion dans l'éditeur (ou `POST /connexion`), session de 12 h, révocable.

```bash
uv run tableau --acteur dr utilisateur mot-de-passe dr          # saisie masquée (--stdin pour un script)
uv run tableau --acteur dr utilisateur mot-de-passe pj
uv run --extra api tableau api --ecriture --authentification mot_de_passe   # sur 127.0.0.1, derrière le proxy
uv run tableau session lister                                   # qui est connecté, depuis où
uv run tableau --acteur dr session revoquer --utilisateur pj    # ou un id, ou --expirees
```

Un script se connecte avec `"cookie": false` et envoie le jeton reçu en `Authorization: Bearer` :

```bash
curl -s -X POST http://127.0.0.1:8000/connexion -H 'Content-Type: application/json' -H 'X-Tableau: 1' \
     -d '{"identifiant": "pj", "mot_de_passe": "…", "cookie": false}'      # → {"jeton": …}
curl -s http://127.0.0.1:8000/moi -H "Authorization: Bearer $JETON"
```

L'éditeur envoie l'en-tête `X-Tableau` sur chaque requête. Dans les deux modes, toute écriture (POST, PUT, PATCH, DELETE) exige cet en-tête, une origine (`Origin`) du même hôte ou un jeton `Authorization: Bearer` : une page d'un autre site ne peut pas écrire au nom de l'acteur (protection CSRF, avec le cookie SameSite=Strict). Un script ajoute `-H 'X-Tableau: 1'`.

L'API ne répond qu'aux noms d'hôte attendus dans l'en-tête `Host` (protection contre le DNS rebinding) : `localhost`, `127.0.0.1`, `[::1]` et l'hôte d'écoute (`--hote`). Derrière un proxy inverse ou cloudflared, déclarer le nom public : `tableau api … --hote-autorise tableau.exemple.ch` (répétable, ou `TABLEAU_HOTES_AUTORISES="a.exemple.ch b.exemple.ch"`).

Une page ouverte par un autre (verrou de page) s'affiche en lecture seule — son contenu seulement : révisions, messages traités, numérotation, navigateurs et autres pages restent disponibles selon les droits de l'utilisateur. Le refus vient toujours du serveur (403 pour un droit, 409 pour un verrou, avec son détenteur et l'heure de prise). Les horodatages de l'API sont en ISO 8601 avec fuseau ; l'éditeur les affiche en heure locale. L'interface de l'éditeur est en français, en allemand ou en anglais (choix mémorisé). Comme dans EPLAN, les messages des contrôles suivent la langue de l'interface (FR, DE, EN), libellé de la règle et message : l'éditeur envoie sa langue (`Accept-Language`), l'API rend pour chaque constat le texte source français (`message`, clé d'un message traité), son `gabarit`, ses `parametres` et le `texte` traduit (`GET …/controles?langue=de`, en-tête `X-Tableau-Constats`, refus 422) ; en ligne de commande, `tableau --langue de projet controler …` (défaut : `LANG` s'il est français ou allemand, sinon le français). Les refus du dépôt (422, 403, 409, et `refusé : …` en ligne de commande) et les messages de l'import de catalogues (`tableau biblio importer`) suivent eux aussi la langue de l'interface. Les rapports restent dans la langue du projet. Les noms tirés du profil (fonctions, schémas de vérification, visas, formulaires) s'affichent dans la langue de l'interface quand le profil les donne en multilingue, sinon tels quels ; les données du projet (libellés, noms de page, structures) dans la langue du projet. Une ligne de liaison dessinée qui passe sur un point de connexion sans y aboutir ne le raccorde pas : avertissement `schema.ligne_sur_point` (« la ligne passe sur le point -S1:2 sans le raccorder »), vérifié à la pose dans les schémas du profil de démonstration. Textes des messages : `src/tableau/textes_controles/{fr,de,en}.yaml`.

**HTTPS** : `tableau` ne le porte pas ; le placer derrière un proxy inverse qui écoute en HTTPS et transmet à 127.0.0.1:8000. Le cookie de session est alors marqué `Secure` (l'en-tête `X-Forwarded-Proto` du proxy local est pris en compte ; `--cookie-securise` le force). Caddy (certificat automatique) :

```
tableau.exemple.org {
    reverse_proxy 127.0.0.1:8000
}
```

nginx :

```
server {
    listen 443 ssl;
    server_name tableau.exemple.org;
    ssl_certificate     /etc/ssl/tableau/fullchain.pem;
    ssl_certificate_key /etc/ssl/tableau/privkey.pem;
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

**Flux en direct** : l'éditeur reçoit les modifications des autres par un flux Server-Sent Events (`GET /projets/{id}/evenements`, connexion HTTP longue). Le proxy ne doit pas le mettre en tampon : nginx le respecte grâce à l'en-tête `X-Accel-Buffering: no` envoyé par l'API, mais on peut le forcer dans un bloc dédié (Caddy transmet le flux tel quel) :

```
    location ~ ^/projets/[^/]+/evenements$ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 1h;
    }
```

L'API tourne en un seul processus : les événements y passent par une file en mémoire. Les écritures d'un autre processus (ligne de commande, seconde instance) sont signalées aussi : avec PostgreSQL par `LISTEN`/`NOTIFY`, avec SQLite par la table `evenement`, où chaque commit inscrit ses événements et que l'API relève chaque seconde (purgée après 10 minutes).

Conflit de saisie : une écriture refusée parce qu'un autre tient la page ou l'appareil (409) ouvre dans l'éditeur un dialogue « Conflit multi-utilisateur », comme celui d'EPLAN : qui tient les données (identifiant, nom, courriel), quoi et depuis quand. « Fermer » laisse la page en lecture seule ; « Reprendre et enregistrer », sous le droit `verrou.forcer`, reprend le verrou et rejoue la saisie refusée, qui n'est donc pas perdue.

Les essais de connexion ratés sont limités : 5 sur 15 minutes pour un identifiant depuis une même adresse (les autres postes ne sont pas bloqués), 20 par adresse tous identifiants confondus ; compteurs en mémoire, remis à zéro au redémarrage ; derrière le proxy, l'adresse du client vient de `X-Forwarded-For`. Cet en-tête n'est cru que d'un proxy local (127.0.0.1, ::1) : si le proxy tourne sur une autre machine, donner son adresse dans la variable d'environnement `FORWARDED_ALLOW_IPS` (l'équivalent de l'option `--forwarded-allow-ips` d'uvicorn, que `tableau api` lit ainsi), par exemple `FORWARDED_ALLOW_IPS=10.0.0.5 tableau api …` ; sans cela, tous les clients ont l'adresse du proxy et 20 essais ratés d'un seul bloquent les connexions de tous pendant 15 minutes. Ne mettre `*` que si seul le proxy peut joindre le port de l'API.

Exemple complet d'installation sur un serveur (PostgreSQL, systemd, tunnel Cloudflare) : [`deploy/exemple/`](deploy/exemple/README.md).

**Droits par projet et par structure** : un rôle se donne pour tout, pour un projet, ou pour un repère de structure d'un projet (écrire seulement dans =A1 ; lire seulement le projet P2). Les affectations existantes valent pour tout. L'éditeur a un panneau **Utilisateurs** (droit `administration`).

```bash
uv run tableau --acteur dr utilisateur affecter pa projeteur --projet P1 --structure =A1   # écrire dans =A1 seulement
uv run tableau --acteur dr utilisateur affecter pa lecteur --projet P2                     # lire P2 seulement
uv run tableau --acteur dr utilisateur affecter pa lecteur --projet P2 --retirer
uv run tableau utilisateur montrer pa
```

**Connexion OpenID Connect** (fournisseur d'identité, en plus du mot de passe ; extra `oidc` : PyJWT, licence MIT, et `cryptography`, Apache-2.0 ou BSD) : l'éditeur propose « Se connecter avec … », l'utilisateur s'authentifie chez le fournisseur et revient avec une session `tableau` ordinaire. Il doit exister dans `tableau` (même identifiant que `preferred_username`, ou `--oidc-correspondance courriel` : même courriel, vérifié par le fournisseur) ; `--oidc-creer` crée à la première connexion un utilisateur **sans rôle** (désactivé par défaut). Le secret du client se lit dans une variable d'environnement, jamais en argument ni en base.

Exemple avec Keycloak : royaume `atelier`, client `tableau` (OpenID Connect, *Client authentication* activé, *Standard flow* seul, PKCE `S256`), *Valid redirect URIs* `https://tableau.exemple.org/connexion/oidc/retour`, secret copié depuis l'onglet *Credentials*.

```bash
export TABLEAU_OIDC_SECRET='…'                      # secret du client (absent : client public, PKCE seul)
uv run --extra api --extra oidc tableau api --ecriture --authentification mot_de_passe \
    --oidc-emetteur https://sso.exemple.org/realms/atelier --oidc-client tableau --oidc-nom Keycloak
# options : --oidc-redirection URL (défaut : <adresse du serveur>/connexion/oidc/retour), --oidc-portees,
#           --oidc-correspondance identifiant|courriel, --oidc-revendication, --oidc-creer, --oidc-secret-env VAR
```

**LDAP / Active Directory** : pas de connexion directe ; placer un fournisseur OIDC devant l'annuaire (Keycloak : *User federation* → LDAP), qui garde les mots de passe et les règles de l'entreprise. Conseil : dans Keycloak, interdire aux utilisateurs de changer leur nom d'utilisateur (*Edit username* désactivé) : `tableau` retrouve l'utilisateur par son nom (ou son courriel) à sa première connexion OIDC, puis par le couple émetteur et sujet (`iss`, `sub`) du fournisseur.

Sans `TABLEAU_DB_URL`, la base est un fichier SQLite local (`tableau.db`). Les tests sur PostgreSQL s'activent avec `TABLEAU_TEST_PG_URL` (base dédiée, vidée par les tests : `postgresql+psycopg://tableau:tableau-dev@127.0.0.1:55433/tableau_test`, créée au premier `docker compose up` ; sur un volume existant : `docker compose exec db createdb -U tableau tableau_test`), et `TABLEAU_PROFILS` (chemins séparés par `:`) vérifie des profils hors dépôt.

## Documentation
- [Architecture : noyau et profils](docs/architecture/noyau-et-profils.md)
- [Inventaire : EPLAN Electric P8 face à tableau](docs/architecture/inventaire-eplan.md)
- [Modèle de données v0.2, calqué sur EPLAN](docs/architecture/modele-v0.2-eplan.md) (cible et ordre de reconstruction)
- [Modèle de données implémenté](docs/architecture/modele-de-donnees.md)
- [Format d'un profil](docs/architecture/format-profil.md)
- Décisions techniques (historique, en partie remplacé par le recentrage) : [lot 1](docs/architecture/decisions-lot-1.md), [lot 2](docs/architecture/decisions-lot-2.md), [lot 3](docs/architecture/decisions-lot-3.md), [lot 4](docs/architecture/decisions-lot-4.md)
- [Synthèse des inspirations](docs/recherche/synthese-inspirations.md)
- Recherche :
  - [Normes](docs/recherche/normes.md)
  - [Outils existants](docs/recherche/outils-existants.md)
  - [Panorama open source](docs/recherche/panorama-open-source.md)
  - [Logiciels payants](docs/recherche/logiciels-payants.md)
  - [Inspiration : Cable Pilot](docs/recherche/inspiration-cablepilot.md)

## Licence
[GNU AGPL-3.0 ou ultérieure](LICENSE) (`AGPL-3.0-or-later`). Si vous mettez une version modifiée à disposition sur un réseau, l'AGPL vous demande d'en publier le code source (§ 13).
