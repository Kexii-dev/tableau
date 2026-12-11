"""Commandes des projets : structure, appareils, bornes, câbles, fiches, automates, pages, implantation, macros, révisions,
rapports, API.

    tableau projet creer PROFIL CODE TITRE [--langue L] [--propriete cle=valeur]…
    tableau projet lister PROFIL
    tableau projet montrer PROFIL PROJET
    tableau projet statistiques PROFIL PROJET          (pages par type, dernière modification, rapports figés, totaux)
    tableau projet controler PROFIL PROJET [--schema S] [--masquer-traites] [--structure S] [--page P]…
                                        (schéma de vérification à appliquer ; une erreur traitée ne compte plus)
    tableau message lister PROFIL PROJET [--masquer-traites] [--sans-objet]
                                        (gestion des messages : constats numérotés, traités ou non, avec
                                         commentaire ; marquages sans objet, dont le constat a disparu)
    tableau message traiter PROFIL PROJET [--message EXTRAIT] [--commentaire C] [--portee tous|schema] -- REGLE [OBJET]
    tableau message traiter PROFIL PROJET --numero N [--commentaire C] [--portee tous|schema]
                                        (--portee schema : traité pour le seul schéma de vérification du projet)
    tableau message rouvrir PROFIL PROJET [--message EXTRAIT] -- REGLE [OBJET]   (ou --numero N)
    tableau message nettoyer PROFIL PROJET              (efface les marquages sans objet)
    tableau projet schema-controle PROFIL PROJET [SCHEMA] [--aucun]
    tableau projet exporter-xml PROFIL PROJET [--sortie FICHIER|DOSSIER] [--revisions]
                                        (le projet entier en XML, comme l'export de projet d'EPLAN : structure,
                                         appareils, articles par clé, pages et tout ce qui y est posé ;
                                         --revisions : avec les révisions figées)
    tableau projet importer-xml PROFIL CODE FICHIER.xml [--titre T] [--simuler]
                                        (recrée le projet du fichier sous CODE dans PROFIL ; articles absents
                                         signalés, fichier incohérent refusé sans rien écrire)
    tableau projet fusionner-xml PROFIL PROJET FICHIER.xml [--pages-existantes refuser|ajouter|ecraser] [--simuler]
                                        (fusionne le projet du fichier dans PROJET, comme l'insertion d'une macro
                                         de page d'EPLAN : appareils de même repère repris, pages ajoutées ; une page
                                         de même nom refuse, ou --pages-existantes ajouter la renumérote)
    tableau annuler PROFIL PROJET [--nombre N]     (dernière opération de l'acteur, de la ligne de commande ou de
                                        l'éditeur : la même pile ; objet changé depuis par un autre : refus, pile vidée)
    tableau retablir PROFIL PROJET [--nombre N]
    tableau historique PROFIL PROJET              (pile de l'acteur : à annuler, à rétablir)
    tableau rechercher PROFIL PROJET TERME [--casse] [--mot-entier] [--categorie C]… [--page P]… [--ids] [--tri T] [--csv]
                                        (« Suchen » d'EPLAN : repères, textes de fonction, propriétés, automate,
                                         dessin libre, numéros de liaison, potentiels, pages, révisions ; jokers * ?)
    tableau remplacer PROFIL PROJET TERME REMPLACEMENT [mêmes options] [--resultat ID]… [--simuler]
                                        (« Ersetzen » d'EPLAN : une opération annulable ; objets refusés listés —
                                         droit, verrou, révision, page de rapport)
    tableau projet base lister PROFIL                                   (projets de base du profil : projets_base/*.xml)
    tableau projet base nouveau PROFIL BASE CODE [--titre T] [--simuler]
                                        (nouveau projet depuis le projet de base BASE, comme le « Basisprojekt » d'EPLAN)
    tableau projet base enregistrer PROFIL PROJET NOM [--remplacer]     (« Basisprojekt erstellen » : le projet écrit
                                         comme projet de base du profil ; droit bibliotheque.ecrire)
    tableau projet traduire PROFIL PROJET [--langue L]… [--simuler]
    tableau projet retirer-traduction PROFIL PROJET --langue L… [--simuler]
                                        (« Übersetzung entfernen » d'EPLAN : textes de ces langues retirés de tous
                                         les textes multilingues ; pas la langue du projet ; annulable)
    tableau dictionnaire lister PROFIL
    tableau dictionnaire exporter PROFIL PROJET [--fichier F] [--langue L]… [--tous]
    tableau dictionnaire tester PROFIL PROJET TEXTE [--source L] [--langue L]…   (test de saisie, sans écrire)
    tableau dictionnaire importer DOSSIER FICHIER.csv [--sortie F] [--existantes completer|ecraser|garder] [--sans-nouvelles]
    tableau structure ajouter PROFIL PROJET REPERE [--description D]      (REPERE : =A1, +S01, &EFS…)
    tableau appareil importer PROFIL PROJET FICHIER [--format csv|txt|xlsx|xlsm] [--feuille F] [--separateur S]
                              [--entetes N] [--champ CHAMP=PROPRIETE]... [--schema NOM] [--enregistrer NOM]
                              [--mettre-a-jour] [--simuler] [--forcer]
                                        (import d'appareils d'un tableur, comme « Gerätedaten importieren » d'EPLAN :
                                         schéma d'affectation des champs donné, gardé dans le projet ou proposé
                                         d'après les noms de colonnes ; repère obligatoire ; l'article donne les
                                         fonctions ; bornes d'un bornier par leur désignation ; appareils créés non
                                         placés)
    tableau appareil ajouter PROFIL PROJET [--structure =A1+S01] [--identifiant -K1] [--article A] [--lettre K]
                             [--definition D] [--libelle L] [--propriete cle=valeur]…
    tableau appareil article PROFIL PROJET -- REPERE ARTICLE [--quantite Q]
    tableau appareil supprimer PROFIL PROJET -- REPERE
    tableau appareil nouveau-repere PROFIL PROJET [--renommer] -- REPERE
                             (« trouver un nouveau repère » : prochain compteur libre de sa lettre dans sa structure ;
                              --renommer : l'appareil le prend)
    tableau appareil numeroter PROFIL PROJET [--structure +S01] [--pages 2,3] [--appareils=-K1,-K2] [--manquants] [--simuler]
                             (numérotation d'ensemble des repères, selon `numerotation_reperes` du standard :
                              ordre de lecture, compteur par page, par structure ou sur le projet ; les repères
                              posés à la main sont conservés ; --simuler donne l'aperçu sans rien écrire ;
                              --pages, --appareils : numérotation d'une sélection, filtres cumulés)
    tableau appareil externe PROFIL PROJET [--fonction F] -- REPERE oui|non
                             (type de représentation externe, comme EPLAN : connexions hors de la liste de liaisons,
                              du navigateur et des contrôles, article hors de la nomenclature, appareil non contrôlé)
    tableau appareil representation PROFIL PROJET [--fonction F] -- REPERE normale|externe|graphique
                             (type de représentation ; graphique : dessin seul, évalué comme une externe)
    tableau appareil fonction PROFIL PROJET [--nom N] [--designation D] -- REPERE DEFINITION
                             (fonction non placée d'une définition quelconque, posée ensuite depuis le navigateur)
    tableau appareil echanger PROFIL PROJET -- REPERE AUTRE   (échanger les repères complets de deux appareils)
    tableau appareil selection PROFIL PROJET -- REPERE        (sélection d'appareils : articles dont le modèle de
                             fonctions convient aux fonctions de l'appareil — mêmes, plus, ou même groupe)
    tableau appareil modifier PROFIL PROJET [--libelle L] [--structure S] [--propriete cle=valeur]… [--longueur M]
                             [--article A] -- REPERE…
                             (édition en masse des propriétés, comme EPLAN : mêmes valeurs sur tous les appareils
                              donnés ; longueur : câbles ; article : de la sorte des appareils — câble, carte, fiche,
                              appareil simple ; tout ou rien)
    tableau bornier bornes PROFIL PROJET [--structure =A1+S01] [--definition D] [--motif L1;L2;N;PE] -- REPERE ARTICLE NOMBRE
                                                                        (REPERE : =A1+S01-X1 ou -X1)
    tableau bornier montrer PROFIL PROJET -- REPERE                     (éditeur de bornier, en texte)
    tableau bornier pont PROFIL PROJET [--type enfichable|a_vis|fil|general|commutable] [--article A] [--niveau N] [--supprimer]
                                       -- BORNE BORNE                   (BORNE : =A1+S01-X1:3 ou -X1:3)
    tableau bornier reserve PROFIL PROJET [--non] -- BORNE
    tableau bornier numeroter PROFIL PROJET [--debut 1] [--pas 1] [--prefixe X] [--garder-reserves] [--garder-terre]
                                            [--schema L1;L2;N;PE] [--bornes 1-4] -- REPERE   (schéma de numérotation)
    tableau bornier deplacer PROFIL PROJET -- BORNE POSITION             (POSITION : rang dans le bornier, 1 = première)
    tableau bornier trier PROFIL PROJET [--bornes 1-4,7] -- REPERE numerique|alphanumerique|page
                                        (tri des bornes ; numerique : seules celles dont la désignation commence par un
                                         chiffre changent de place ; page : ordre graphique, non placées d'abord)
    tableau bornier decaler PROFIL PROJET [--bornes 5] -- REPERE ECART  (désignations de la première borne choisie et de
                                         toutes les suivantes décalées de ECART, négatif : vers le bas)
    tableau bornier principale PROFIL PROJET [--niveau N] [--fonction NOM] -- BORNE
                                        (borne principale de sa borne ; les autres fonctions deviennent auxiliaires)
    tableau bornier article PROFIL PROJET [--bornes 1-4,7] -- REPERE ARTICLE
                                        (édition en masse : l'article des bornes choisies, toutes par défaut)
    tableau bornier modifier PROFIL PROJET [--bornes 1-4,7] [--texte T] [--reserve oui|non] [--propriete cle=valeur]…
                                        [--article A] -- REPERE
                                        (édition en masse des propriétés des bornes ; les étages suivent l'article ;
                                         aussi --categorie, --ouverte oui|non, --verrou oui|non, --adresse-automate,
                                         --type-potentiel)
    tableau bornier type-potentiel PROFIL PROJET [--niveau N] -- BORNE TYPE
                                        (type de potentiel d'un étage : L, N, PE, PEN, M, plus, moins, SH, indefini)
    tableau bornier permuter PROFIL PROJET [--bornes 1-4,7] -- REPERE   (intérieur et extérieur permutés)
    tableau bornier accessoire PROFIL PROJET [--bornes 1-4] [--position avant|apres] [--nombre N] -- REPERE ARTICLE
                                        (accessoire alignable dans la rangée : plaque d'extrémité, butée)
    tableau bornier retirer-accessoire PROFIL PROJET -- BORNE RANG
    tableau bornier commuter PROFIL PROJET -- BORNE BORNE ouvert|ferme  (pont commutable)
    tableau page ajouter PROFIL PROJET NUMERO [--structure =A1+S01&EFS] [--nom N] [--type T] [--cartouche C]
                                        [--echelle 1:5] [--vue porte] [--formulaire F]
                                        (TYPE : multipolaire, unifilaire, vue_ensemble, graphique, implantation,
                                         garde, rapport ; échelle et vue : page d'implantation ; formulaire : page de garde)
    tableau page lister PROFIL PROJET
    tableau page dessin PROFIL PROJET PAGE TYPE X Y [--texte T] [--largeur L] [--hauteur H] [--x2 X] [--y2 Y]
                                        [--point X,Y]… [--epaisseur E] [--style S] [--ferme] [--rempli] [--boite REPERE[:FONCTION]]
                                        [--fleches debut|fin|deux] (flèches d'une ligne ou d'une polyligne ouverte)
                                        [--ilot X,Y;X,Y;X,Y]… (îlots d'une polyligne fermée : surface trouée)
                                        [--taille-texte MM] [--angle DEGRES] [--alignement gauche|centre|droite]
                                        (hauteur, angle et alignement d'un texte, comme EPLAN)
                                        [--traduction LANGUE=TEXTE]… (texte multilingue) [--lien URL|FICHIER]
                                        (dessin libre, sur toute page : texte, note, cadre, ligne, rectangle,
                                         cercle, ellipse, polyligne ; style : continu, tirets, mixte, pointille ;
                                         --boite : texte ou graphique libre d'une boîte noire, qui la suit)
    tableau page verification PROFIL PROJET PAGE [--verifie-par X] [--verifie-le AAAA-MM-JJ] [--valide-par X] [--valide-le D]
                                        (vérifié / validé de la page, saisis à tout moment comme les propriétés de
                                         page d'EPLAN ; recopiés dans la révision de page au figeage)
    tableau page dxf PROFIL PROJET [PAGE…] [--structure +S01] [--sortie FICHIER|DOSSIER] [--reel]
                                        (export DXF, comme EPLAN : une page → un .dxf en mm, plusieurs ou toutes
                                         → un zip ; calques, symboles en blocs ; --reel : implantation en mm réels)
    tableau page importer-dxf PROFIL PROJET PAGE FICHIER.dxf [--x X] [--y Y] [--echelle E] [--calque C]… [--simuler]
                                        (DXF posé en éléments graphiques sur une page du projet, schéma compris,
                                         comme EPLAN : origine du DXF au point X Y, unités du fichier ramenées
                                         en mm × E ; textes à leur hauteur et leur angle, hachures, cotes éclatées)
    tableau implantation regler PROFIL PROJET PAGE [--echelle 1:5] [--cotes|--sans-cotes] [--vue face|porte|gauche|droite]
    tableau implantation objet PROFIL PROJET PAGE TYPE X Y [--longueur L] [--largeur L] [--hauteur H] [--vertical]
                                        [--article A] [--designation D] [--accessoires] [--z Z] [--z2 Z] [--section-utile S]
                                        [--forme ronde|rectangulaire|contour] [--points "x,y; x,y; …"]
                                        [--capacite C] [--longueur-supplementaire L]
                                        (TYPE : armoire, plaque, rail, goulotte, porte, decoupe, chemin, zone_interdite,
                                         entree_cable, passage, plage ;
                                         coin haut gauche en mm
                                         réels ; armoire, plaque, porte : largeur × hauteur, sinon l'article dans la vue
                                         de la page (profondeur sur un côté) ; rail, goulotte : longueur ; rail :
                                         --accessoires pose les accessoires proposés par la liste de son article ;
                                         chemin de routage : longueur, --z et --z2 mm devant la surface de montage ;
                                         découpe en contour libre : --points, sommets depuis X Y, y vers le bas ;
                                         zone interdite au perçage : --largeur × --hauteur, sans article ; passage de
                                         câblage : --largeur × --hauteur, --z et --z2 (côtés avant et arrière),
                                         --capacite, --longueur-supplementaire ; plage de routage : --largeur ×
                                         --hauteur, --z et --z2, sans article)
    tableau implantation zone PROFIL PROJET PAGE DESIGNATION [--portee percage|placement|tout]
                                        (portée de la zone interdite Z1 : perçage, placement d'appareils (zone
                                         verrouillée d'EPLAN : pose et déplacement refusés) ou les deux ; aussi
                                         --portee de `implantation objet … zone_interdite`)
    tableau implantation legende PROFIL PROJET PAGE PLAQUE [--mode fenetre|page|aucune] [--x X] [--y Y]
                                        (légende d'armoire de la plaque P1 (ou de la porte) : numéros de position à la
                                         place des repères ; fenetre : légende dessinée sur la page en X Y (mm réels,
                                         à droite de la plaque par défaut) ; page : légende en rapport (collection
                                         `legende`) ; sans option : les positions)
    tableau implantation poids PROFIL PROJET [--lieu L] [--detail]
                                        (poids total de chaque armoire : attribut poids des articles des appareils
                                         placés, de l'armoire, de la plaque, des profilés au prorata de leur longueur
                                         et des accessoires de rail ; éléments sans poids signalés)
    tableau implantation thermique PROFIL PROJET [--lieu L] [--installation I] [--t-ext T] [--t-int-max T]
                                 [--simultaneite F] [--appareil REPERE=F]... [--detail]
                                        (conception thermique, IEC/TR 60890 : puissance dissipée des appareils placés
                                         (P_dissipee de l'article × facteur de simultanéité), échauffement, température
                                         intérieure et refroidissement à prévoir de chaque lieu de montage ; réglages
                                         portés par l'armoire du lieu, valeur vide : défaut)
    tableau implantation passage PROFIL PROJET PAGE DESIGNATION [--z Z] [--z2 Z] [--capacite C] [--longueur-supplementaire L]
                                        (Pro Panel, suite : règle un passage de câblage PC1, Verdrahtungsdurchbruch ;
                                         valeur vide : retirée)
    tableau implantation plage PROFIL PROJET PAGE DESIGNATION [--z Z] [--z2 Z]
                                        (Pro Panel, suite : règle la profondeur d'une plage de routage PR1,
                                         Verlegebereich : de --z à --z2 mm devant la surface de montage, négatifs
                                         derrière ; valeur vide : défaut, de -10 à -50)
    tableau implantation trace PROFIL PROJET PAGE [CLE] [--par G1;C2] [--figer] [--retirer]
                                        (Pro Panel, suite : tracé imposé d'une connexion « de|vers » ou d'un câble -W1,
                                         la Verlegestreckenvorgabe d'EPLAN : porteurs à traverser dans l'ordre, ou
                                         tracé routé figé ; sans CLE : les tracés du lieu, en lecture)
    tableau implantation chemin PROFIL PROJET PAGE DESIGNATION [--z Z] [--z2 Z] [--section-utile S]
                                        (règle un chemin de routage C1 : profondeur au début et à la fin, section utile ;
                                         valeur vide : retirée)
    tableau implantation decoupe PROFIL PROJET PAGE DESIGNATION [--forme ronde|rectangulaire|contour] [--points "x,y; …"]
                                        (découpe D1 posée à la main : ronde, de diamètre sa largeur, rectangulaire, ou
                                         contour libre de sommets --points depuis son coin haut gauche, y vers le bas ;
                                         aussi --forme et --points de `implantation objet … decoupe`)
    tableau implantation placer PROFIL PROJET PAGE [--x X] [--y Y] [--rail R1] [--rotation 90] [--article RANG]
                                        [--accessoires] [--largeur L --hauteur H] -- REPERE
                                        (appareil -K1 aux dimensions de son article, accroché au rail ; bornier -X1 :
                                         ses bornes non placées à la suite ; borne -X1:3 ; un article par placement :
                                         --article 1 place le premier article supplémentaire ; rotation : dimensions
                                         échangées ; --accessoires : accessoires de rail proposés posés ; article
                                         sans dimensions : --largeur × --hauteur saisies, avant rotation)
    tableau implantation accessoires PROFIL PROJET PAGE [--poser] [--article A]… -- CIBLE
                                        (accessoires de rail proposés par la liste d'accessoires de l'article du rail
                                         R1 ou de l'appareil placé -K1 ; --poser : les poser, ceux des --article seuls)
    tableau implantation tourner PROFIL PROJET PAGE ROTATION -- REPERE   (0, 90, 180, 270)
    tableau implantation degagements PROFIL PROJET PAGE [--haut H] [--bas B] [--gauche G] [--droite D] [--article] -- REPERE
                                        (dégagements de montage de l'appareil placé : sans option, les montrer ;
                                         --haut… : propres au placement, vus de face avant rotation ; --article :
                                         reprendre ceux de l'article)
    tableau implantation accessoire PROFIL PROJET RAIL TYPE [--position P] [--article A] [--largeur L]
                                        (accessoire posé sur le rail : butee, plaque_extremite, separateur)
    tableau implantation serrer PROFIL PROJET RAIL [--vers debut|fin]
                                        (aligner sans écart : appareils et accessoires du rail serrés vers son début
                                         ou sa fin, dégagements de montage gardés)
    tableau implantation dimensions PROFIL PROJET PAGE [-- REPERE]
                                        (placements remis aux dimensions actuelles de leur article ; sans repère :
                                         toute la page)
    tableau implantation deplacer PROFIL PROJET PAGE X Y -- CIBLE       (CIBLE : -K1, -X1:3 ou objet R1, G1…)
    tableau implantation retirer PROFIL PROJET PAGE -- CIBLE
    tableau implantation montrer PROFIL PROJET [PAGE]                   (navigateur d'implantation : placés, non placés)
    tableau implantation exporter-3d PROFIL PROJET PAGE [--sortie FICHIER|DOSSIER] [--format glb|step|json] [--porte-ouverte]
                                        (Pro Panel, étape 1 : modèle 3D du lieu de montage de la page, tiré de
                                         l'implantation ; glTF binaire .glb (fils routés et modèles 3D d'article
                                         compris), STEP AP214 .step (boîtes nommées par repère, étape 4) ou la scène
                                         en JSON ; contrôles 3D affichés)
    tableau implantation router PROFIL PROJET PAGE [--reserve R] [--distance-max D] [--longueur-supplementaire L]
                                        [--longueur-passage L] [--rayon-facteur K] [--courbure-longueur]
                                        [--diagonale-section S] [--trace-plage diagonal|orthogonal] [--etat]
                                        (Pro Panel, étape 2 : route les fils du lieu de montage de la page dans les
                                         goulottes et les chemins de routage, mémorise longueur et chemin de chaque
                                         connexion ; suite : passages de câblage, tracés imposés, rayons de courbure
                                         (contrôlés, pris dans la longueur avec --courbure-longueur), raccordement
                                         en diagonale à partir de la section --diagonale-section (mm²), pose dans les
                                         plages de routage --trace-plage ; --etat : affiche le routage mémorisé, à jour ou périmé, sans router
                                         ni écrire : lecture, sans --acteur)
    tableau implantation usinages PROFIL PROJET PAGE [--piece P1] [--dxf DOSSIER|FICHIER] [--csv FICHIER]
                                        [--svg FICHIER] [--zip FICHIER] [--pdf FICHIER] [--machine NOM] [--nc FICHIER|DOSSIER]
                                        (Pro Panel, étape 3 : usinages des pièces du lieu de montage — plaque, porte,
                                         parois — tirés des gabarits de perçage des articles et des découpes ; cotes
                                         depuis le coin bas gauche ; plan de perçage SVG, DXF par pièce (calques TROUS,
                                         DECOUPES, TARAUDAGES, CONTOUR), CSV générique ; contrôles affichés ;
                                         --machine : exceptions de perçage de cette machine, usinage.machines du
                                         standard ; --nc : fichiers au format de la machine — G-code ISO 6983,
                                         gabarit de lignes, CSV, DXF — dans son repère, avec ses outils ;
                                         --pdf : gabarit de perçage PDF à l'échelle 1:1, une page par pièce)
    tableau implantation fils-machine PROFIL PROJET [--machine NOM] [--structure +S1] [--sortie FICHIER|DOSSIER]
                                        (confection des fils : fichier des fils routés pour une machine de fils du
                                         standard, routage.machines_fils — colonnes, séparateur, encodage, limites de
                                         longueur et de section, textes de repérage ; sans --machine : les machines)
    tableau boite-noire poser PROFIL PROJET PAGE X Y [--fonction NOM] [--cote haut|gauche|bas|droite] [--pas 5]
                              [--largeur L] [--hauteur H] [--point D]… [--avec NOM]… [--sans-points] [--paire] -- REPERE
                                        (boîte noire de la fonction, principale par défaut, coin haut gauche en X Y ;
                                         un point de connexion d'appareil par point de la fonction, --point : point libre
                                         (répété : autant de points de même désignation, comme EPLAN) ; --avec : les
                                         points d'une autre fonction de l'appareil aussi, boîte de plusieurs fonctions)
    tableau boite-noire point PROFIL PROJET PAGE DESIGNATION [--fonction NOM] [--de NOM] [--cote C] [--position P]
                              -- REPERE
                                        (ajouter un point à la boîte noire de la fonction sur la page ; une désignation
                                         déjà posée en ajoute une seconde ; --de : point d'une autre fonction de l'appareil)
    tableau boite-noire symbole PROFIL PROJET PAGE X Y [--fonction NOM] [--symbole S] [--definition D] [--nom N]
                                [--de NOM] [--variante A-H] -- REPERE
                                        (symbole posé dans la boîte noire, comme EPLAN : il prend le repère de la boîte ;
                                         --de : fonction existante de l'appareil, sinon une fonction auxiliaire créée
                                         de la définition du symbole ; il suit la boîte et va dans sa macro ;
                                         --de-appareil : une fonction d'un autre appareil, imbriqué dans la boîte :
                                         -H1 dans -U1 devient -U1-H1, comme EPLAN)
    tableau boite-noire supprimer PROFIL PROJET PAGE [--fonction NOM] [--sans-contenu] -- REPERE
                                        (supprimer la boîte noire de la fonction sur la page, avec ce qui est posé
                                         dedans, comme EPLAN : symboles et boîtes, leurs fonctions restent non placées ;
                                         --sans-contenu : la boîte seule ; les appareils imbriqués reprennent leur repère)
    tableau boite-noire representation PROFIL PROJET PAGE principale|paire [--fonction NOM]
                                        [--repere-affiche REPERE [--fonction-affichee NOM]] -- REPERE
                                        (renvoi de paire d'une boîte noire ; --repere-affiche : de la fonction d'un autre
                                         appareil, ses points de connexion d'appareil suivent, comme EPLAN)
    tableau symbole reprendre PROFIL PROJET PAGE X Y [--symbole S] [--definition D] [--nom N] [--variante A-H]
                              [--direction gauche|dessus|droite|dessous] [--boites-seulement]
                                        (symbole sans repère, comme EPLAN : il reprend le repère du symbole à sa gauche
                                         à la même hauteur, ou au-dessus — cadre GOST : à droite, au-dessous ; dans une
                                         boîte noire, de la boîte ou d'un symbole de la boîte ; --boites-seulement
                                         (« Nur aus Kästen ») : de la boîte seulement ; une fonction auxiliaire de cet
                                         appareil est créée)
    tableau symbole variantes PROFIL [CODE]                            (symboles : variantes A à H admises, dessins propres)
    tableau symbole placer PROFIL PROJET PAGE X Y [--fonction NOM] [--symbole S] [--variante A-H] [--conducteurs N]
                           [--paire] -- REPERE
                                        (représenter la fonction, principale par défaut ; variante comme EPLAN :
                                         A B C D tournées de 0, 90, 180, 270°, E F G H les mêmes en miroir ;
                                         --paire : renvoi de paire, seconde représentation sans connexion)
    tableau symbole variante PROFIL PROJET PAGE VARIANTE [--fonction NOM] -- REPERE
                                        (changer la variante du symbole de la fonction sur la page)
    tableau symbole representation PROFIL PROJET PAGE principale|paire [--fonction NOM]
                                        [--repere-affiche REPERE [--fonction-affichee NOM]] -- REPERE
                                        (--repere-affiche : renvoi de paire d'une fonction d'un autre repère, le
                                         « BMK (Anzeige) » d'EPLAN : même définition, mêmes désignations de points)
    tableau symbole renvois PROFIL PROJET PAGE automatique|jamais|toujours [--fonction NOM] -- REPERE
                                        (affichage des renvois croisés du symbole, « Querverweisanzeige » d'EPLAN)
                                        (type de représentation : renvoi de paire, comme EPLAN, ou principale)
    tableau appareil vue-ensemble PROFIL PROJET PAGE [--x 40] [--y 60] [--cote haut] [--pas P] [--point D]… -- REPERE
                                        (vue d'ensemble de l'appareil sur une page de type vue_ensemble : tous les
                                         points de toutes ses fonctions, renvois croisés vers le multipolaire)
    tableau appareil representations PROFIL PROJET -- REPERE           (représentations : principale, renvoi de paire,
                                                                         vue d'ensemble, et leurs renvois)
    tableau macro lister PROFIL                                         (macros : type, variantes, variables, jeux de valeurs)
    tableau macro inserer PROFIL PROJET PAGE X Y CODE [--variante V] [--jeu J] [--valeur cle=val]… [--structure =A1+S02]
                          [--numero N] [--adresses reprendre|vider] [--rotation 0|90|180|270] [--miroir] [--bord]
                                                (macro de fenêtre : sur la page PAGE au point X Y ; macro de page : pages créées
                                                 à la suite de la structure de PAGE, ou de --structure ; PAGE « - » : aucune)
    tableau macro creer PROFIL PROJET PAGE (--fichier F | --dans-profil [--remplacer]) [--zone x1,y1,x2,y2] [--code C]
                        [--nom N] [--insertion x,y] [--variante A-P] [--symbole] [--boite REPERE[:FONCTION]]
                                        (macro de fenêtre de la zone, ou macro de page de la page entière, écrite dans F,
                                         ou --dans-profil dans bibliotheque/macros/CODE.yaml du dossier du profil, puis
                                         bibliothèque rechargée, comme EPLAN ; --remplacer : confirme la réécriture ;
                                         --insertion : point d'insertion (défaut : coin de la zone) ; --symbole : macro de
                                         symbole ; --boite : macro de boîte noire de la boîte de la fonction sur PAGE)
    tableau macro bord PROFIL PROJET PAGE X Y LARGEUR HAUTEUR NOM [--variante A-P] [--symbole] [--insertion x,y]
                       [--description D]        (bord de macro, Makrokasten d'EPLAN : zone, nom, variante, point d'insertion)
    tableau macro bords PROFIL PROJET   (bords de macro du projet)
    tableau macro bord-objets PROFIL PROJET NOM [--variante A-P] [--repere R[:FONCTION]]… [--objet TABLE:ID]…
                              [--retirer | --remplacer | --abandonner]
                                        (affectation manuelle d'objets au bord, dedans ou dehors, comme « Objekte dem
                                         Makrokasten zuordnen » d'EPLAN ; sans objet : ce que le bord met dans sa macro)
    tableau macro generer PROFIL PROJET NOM (--fichier F | --dans-profil [--remplacer])
                                        (macro NOM depuis ses bords de macro : une variante par bord, écrite dans F ou
                                         dans le profil, comme macro creer)
    tableau macro inserees PROFIL PROJET [--perimees] [--remplacements] [--page P]   (macros insérées et leur état : à jour, périmée, macro absente ; objets de remplacement posés)
    tableau macro actualiser PROFIL PROJET [INSERTION] [--modifications conserver|ecraser] [--simulation]
                             [--choix CLE=projet|macro]…
                                        (met les insertions périmées à jour sur la macro du profil ; sans INSERTION :
                                         toutes les périmées ; --simulation liste les conflits champ par champ et leurs
                                         clés, --choix décide pour chacun)
    tableau macro oublier PROFIL PROJET INSERTION       (détacher une insertion de sa macro ; le contenu posé reste)
    tableau cable ajouter PROFIL PROJET ARTICLE [--structure =A1] [--identifiant=-W1] [--longueur M] [--libelle L]
                      [--ordre source|trait]
                                        (câble depuis un article de câble : définition de câble et conducteurs ; câble
                                         confectionné : ses fiches aussi)
    tableau cable regler PROFIL PROJET [--ordre source|trait|broches] [--pe-multiples oui|non] [--entree EC1[;EC5…]]
                         [--longueur-exterieure M] [--raccordes oui|non] [--blindage SH [--externe oui|non]] -- REPERE
                                        (ordre d'affectation automatique du câble ; plusieurs conducteurs PE admis ;
                                         câble vers le terrain : entrée dans l'armoire (vue de face ou de côté) et
                                         longueur hors de l'armoire ; par plusieurs lieux de montage : une entrée par
                                         bout dans un lieu, deux par lieu traversé (EC1;EC5;EC6) ;
                                         une valeur vide efface ; --raccordes : source et cible sans les broches,
                                         « Angeschlossene Geräte als Quelle und Ziel verwenden » ; --blindage : réglages
                                         de ce blindage, --externe : représentation externe, sa connexion hors de la
                                         liste de liaisons quand il est relié aux deux bouts)
    tableau cable regler PROFIL PROJET [--section-alternative "14 AWG"] [--automatique oui|non] [--conducteur C] -- REPERE
                                        (section ou diamètre alternatif du câble, ou du conducteur C ; --automatique non :
                                         câble généré converti en manuel)
    tableau cable generer PROFIL PROJET [--pages P1,P2] [--connexion DE VERS]… [--article A] [--seulement-completer]
                                        (« Kabel automatisch erzeugen » : un câble par paire d'appareils pour les
                                         connexions qui changent de lieu de montage (+S01 → +FELD) ou les connexions
                                         données ; trait posé, repère numéroté, article choisi, conducteurs affectés)
    tableau cable supprimer-automatiques PROFIL PROJET [-- REPERE…]    (retirer les câbles générés ; les manuels restent)
    tableau cable article PROFIL PROJET (--dossier DOSSIER_PROFIL | --dans-profil) --reference REF [--fabricant F]
                          [--designation D] [--sortie NOM] [--remplacer] [--simuler] -- REPERE
                                        (« Artikel erzeugen » : article de câble confectionné tiré du câble du schéma,
                                         fiches et brochage compris, écrit dans bibliotheque/catalogues/NOM.yaml du
                                         profil, à vérifier et charger ; --dans-profil : dans articles-crees.yaml du
                                         dossier du profil retenu au chargement, puis bibliothèque rechargée)
    tableau cable poser PROFIL PROJET PAGE X1 Y1 X2 Y2 -- REPERE        (trait de définition de câble en travers des liaisons)
    tableau cable blindage PROFIL PROJET PAGE X1 Y1 X2 Y2 [--raccord debut|fin|aucun] [--direction bas] [--nom SH1]
                           -- REPERE    (symbole de blindage en travers des liaisons, point de blindage au bout
                                         `raccord` : sa liaison vers le PE porte le blindage ; --nom : le blindage du
                                         câble ; plusieurs symboles d'un même nom : un blindage réparti)
    tableau cable affecter PROFIL PROJET [--tout] [--ordre source|trait] -- REPERE
                                        (affectation automatique des conducteurs)
    tableau cable affecter PROFIL PROJET --conducteur C -- REPERE DE VERS
                                        (à la main : le conducteur C, BK ou 3, à la connexion DE → VERS, désignations
                                         -X1:5 ou =A1+S01-X1:5 ; --retirer -- REPERE : désaffecter le conducteur)
    tableau cable changer-article PROFIL PROJET [--reaffecter ANCIEN=NOUVEAU]… [--simuler] -- REPERE ARTICLE
                                        (« Kabel bearbeiten » : conducteurs repris par désignation ou réaffectés à la
                                         main, câble confectionné : ses fiches suivent l'article)
    tableau cable echanger PROFIL PROJET -- REPERE C1 C2               (échanger les connexions de deux conducteurs)
    tableau cable montrer PROFIL PROJET [-- REPERE]                     (conducteurs et connexions ; sans repère : tous les câbles)
    tableau fiche ajouter PROFIL PROJET [ARTICLE] [--structure =A1+S01] [--identifiant=-X2] [--libelle L]
                                        (fiche depuis un article de fiche : définition de fiche et broches ;
                                         sans article : la seule définition de fiche)
    tableau fiche broches PROFIL PROJET [--type male|femelle|paire] [--debut N] -- REPERE NOMBRE
                                        (broches ajoutées à la suite, numérotées)
    tableau fiche montrer PROFIL PROJET [-- REPERE]                     (éditeur de fiche, en texte ; sans repère : toutes)
    tableau fiche trier PROFIL PROJET -- REPERE numerique|alphanumerique|page   (ordre des broches)
    tableau fiche deplacer PROFIL PROJET [--type male|femelle|paire] -- BROCHE POSITION   (rang de la broche, 1 = première)
    tableau fiche apparier PROFIL PROJET [--retirer] -- MALE [FEMELLE] (fiches de plusieurs appareils : fiche mâle -X2
                                                                         enfichée dans la fiche femelle -X3 ; une
                                                                         fiche intermédiaire fait une chaîne)
    tableau fiche enficher PROFIL PROJET -- FICHE EMBASE                (connecteur de câble enfiché : la fiche d'un câble
                                                                         confectionné dans l'embase d'un appareil)
    tableau automate ajouter PROFIL PROJET [ARTICLE] [--structure =A1+S01] [--identifiant=-A1] [--libelle L]
                                        [--station API1] [--chassis 0] [--emplacement 1] [--adresse-depart N] [--format F]
                                        (carte d'automate depuis un article : boîte d'automate et points de connexion
                                         automate ; sans article : la seule boîte d'automate)
    tableau automate regler PROFIL PROJET [--station S] [--chassis C] [--emplacement E] [--adresse-depart N]
                                        [--format F] [--cpu oui|non] [--cpus "CPU1,CPU2"] -- REPERE
                                        (réglages de la carte ; une valeur vide efface ; --cpu : CPU de sa station ;
                                         --cpus : noms de CPU, comme « CPU: Name » d'EPLAN — celui de la CPU, ou
                                         ceux des CPU qui traitent la carte dans une station à plusieurs CPU)
    tableau automate station PROFIL PROJET STATION [--cpu REPERE] [--format F]
                                        (réglages par CPU, comme EPLAN : la CPU de la station et son format
                                         d'adresse, hérité par les cartes de la station qui n'en ont pas)
    tableau automate stations PROFIL PROJET                             (stations, CPU, format et d'où il vient)
    tableau automate changer-article PROFIL PROJET ARTICLE [--simuler] -- REPERE
                                        (nouvel article d'une carte : points repris par désignation, adresses et
                                         mnémoniques gardés ; points en trop gardés, manquants créés)
    tableau automate points PROFIL PROJET [--type DI|DO|AI|AO|alimentation|bus] [--debut N] [--designation D]…
                                        -- REPERE [NOMBRE]          (points ajoutés : I4, I5… ou les désignations données)
    tableau automate point PROFIL PROJET [--adresse A] [--mnemonique M] [--texte T] [--voie V] [--bus B]
                                        [--adresse-station N] [--poles "{d}+,{d}-"] [--systeme profinet]
                                        [--sens entree|sortie] [--maitre oui|non] [--reseau-physique N]
                                        [--interface X1] [--principal oui|non] -- REPERE
                                        (saisie d'un point : -A1:I0 ; une valeur vide efface ; pôles d'un point
                                         multipolaire ; système, sens, maître, réseau physique, interface de
                                         bus et port principal d'un port de bus)
    tableau automate relier PROFIL PROJET [--cable -W5] -- PORT_A PORT_B
                                        (liaison de bus entre deux ports de bus, portée par un câble de bus)
    tableau automate delier PROFIL PROJET -- PORT_A PORT_B             (retire la liaison de bus)
    tableau automate bus PROFIL PROJET [BUS]                            (topologie de bus : maître, stations dans
                                                                         l'ordre des liaisons, ports, liaisons
                                                                         saisies ou dessinées au schéma, réseaux
                                                                         physiques, contrôles)
    tableau automate adresser PROFIL PROJET [--debut N] [--format F] [--manquants] [--station A] [-- REPERE…]
                                        (adresses depuis l'adresse de départ de chaque carte ; sans repère : toutes
                                         les cartes, de la station A si donnée, dans l'ordre châssis-emplacement)
    tableau automate montrer PROFIL PROJET [-- REPERE]                  (liste des entrées-sorties ; sans repère : toutes)
    tableau automate vue-ensemble PROFIL PROJET PAGE [--x 40] [--y 60] [--cote haut] [--pas 10]
                                        [--designation D]… -- REPERE
                                        (vue d'ensemble automate sur une page de type vue_ensemble :
                                         boîte d'automate avec adresses, mnémoniques et textes de fonction,
                                         renvoyant à la représentation multipolaire de chaque point)
    tableau automate aml PROFIL PROJET [--structure S] [--station A] [--sortie DOSSIER|FICHIER]
                                        (configuration automate en AutomationML : stations, châssis, emplacements,
                                         cartes et points avec adresse, mnémonique, texte de fonction et bus)
    tableau automate mnemoniques PROFIL PROJET FICHIER.csv [--station A] [--simuler] [--remplacer] [--forcer]
                                        (table de mnémoniques du logiciel d'automate : adresse → mnémonique et
                                         texte de fonction ; rapport appliqué / ignoré / conflit ; aussi SDF, SEQ,
                                         ASC de STEP 7 : --format, défaut l'extension)
    tableau automate liste-affectation PROFIL PROJET [--format sdf|seq|asc|csv] [--station A] [--cpu C] [--sortie F]
                                        (liste d'affectation pour le logiciel d'automate)
    tableau automate mnemoniques-auto PROFIL PROJET [--station A] [--format "{nom}"] [--remplacer] [--simuler]
                                        (mnémoniques par suivi des cibles : repère du capteur ou de l'actionneur)
    tableau automate deplacer PROFIL PROJET SOURCE CIBLE [--voie]
                                        (déplacer des entrées-sorties : mnémonique, texte et représentations
                                         échangés entre deux points, ou deux voies)
    tableau automate importer-aml PROFIL PROJET FICHIER.aml [--station A] [--simuler] [--changer-articles]
                                        (import AutomationML, comme EPLAN : mise à jour par repère, cartes et
                                         points absents créés, rien supprimé ; rien d'écrit en cas de conflit ;
                                         --changer-articles : l'article du fichier remplace celui d'une carte)
    tableau liaisons numeroter PROFIL PROJET [--tout] [--pages 2,3] [--simuler]
                                                                        (numérotation des liaisons, selon le standard ;
                                                                         --simuler : aperçu avant / après)
    tableau liaisons lister PROFIL PROJET [--arbre]                     (connexions : numéro, de, vers, couleur, section ; arbre par structure et appareil)
    tableau liaisons modifier PROFIL PROJET DE VERS [--numero N] [--couleur C] [--section S] [--type T]
                                                                        (propriétés d'une connexion, écrites sur ses points
                                                                         de définition, comme le navigateur des connexions)
    tableau liaisons interruptions PROFIL PROJET                        (navigateur des interruptions : nom, page,
                                                                         potentiel, renvois)
    tableau liaisons echanger PROFIL PROJET -- DE VERS                 (échanger source et cible d'une connexion ;
                                                                         à nouveau : retour au sens calculé)
    tableau liaisons garder-fil PROFIL PROJET [--retirer] -- DE VERS   (liaison entre deux bornes d'un même bornier :
                                                                         fil à câbler, pas de pont créé d'office)
    tableau liaisons couper PROFIL PROJET PAGE X Y [--retirer]         (point de coupure : interrompt la liaison de
                                                                         l'autoconnecting, rien n'est imprimé)
    tableau liaisons definir PROFIL PROJET PAGE X Y [--numero N] [--couleur C] [--section S] [--type T] [--paire P]
                             [--externe]                                (point de définition de liaison ; --externe :
                                                                         connexion de représentation externe)
    tableau liaisons dessiner PROFIL PROJET PAGE X1 Y1 X2 Y2            (ligne de liaison dessinée entre deux points de
                                                                         connexion, alignés ou non)
    tableau liaisons noeud PROFIL PROJET PAGE X Y [--type t|angle] [--variante A-D] [--cibles droite,bas | --lecture]
                                        (symbole de liaison en X Y, posé s'il n'y en a pas ; ordre de câblage choisi au
                                         nœud : 1re et 2e cible d'un T, la cible d'un angle ; --lecture : ordre de lecture)
                                        [--representation point|t|projet] (T dessiné en point ou en T, propre au nœud)
    tableau potentiel lister PROFIL PROJET                              (navigateur des potentiels)
    tableau potentiel modifier PROFIL PROJET [--nom N] [--type L|N|PE…] [--nature AC|DC] [--tension T]
                               [--couleur C] [--section S] -- POTENTIEL
                                        (écrit sur les points de définition du potentiel : numéro P3, nom ou une de ses
                                         bornes ; valeur vide : effacée)
    tableau nomenclature PROFIL PROJET [--structure +S01] [--regrouper]
    tableau positions PROFIL PROJET [--depart N] [--pas N] [--par-position] [--reprise aucune|structure|=|+]
                                    [--manquants] [--numero CLE=N]… [--simuler] [--effacer] [--reglage]
                                        (numéros de position de la nomenclature, Positionsnummerierung d'EPLAN)
    tableau revision creer PROFIL PROJET DESCRIPTION [--evenement brouillon|validation|refonte]
    tableau revision figer PROFIL PROJET
    tableau revision viser PROFIL PROJET ETAPE [--initiales X] [--indice I]
    tableau revision montrer PROFIL PROJET [--indice I]
    tableau revision verifier|valider PROFIL PROJET [--indice I] [--page NOM] [--initiales X]
                                        (vérifié par / le, validé par / le d'une révision figée ou de la
                                         révision d'une de ses pages ; la validation suit la vérification)
    tableau revision pages PROFIL PROJET [--page NOM]
                                        (révisions de page : indice propre à chaque page, incrémenté au
                                         figeage pour les seules pages modifiées)
    tableau revision nuages PROFIL PROJET [--page NOM] [--afficher|--masquer]
                                        (nuages de révision : zones modifiées depuis la dernière révision
                                         figée, dessinées sur les pages et dans le PDF)
    tableau revision comparer PROFIL PROJET [--de I] [--a I] [--autre-projet CODE [--autre-profil P]]
                                        (comparaison de deux révisions figées, ou de deux projets :
                                         ajouté, modifié, supprimé, objet par objet)
    tableau exporter PROFIL PROJET GABARIT [--structure +S01] [--format F] [--sortie DOSSIER]
    tableau rapport ajouter PROFIL PROJET FORMULAIRE NUMERO [--structure =A1&ELI] [--filtre +S01]
                                        (rapport en pages : formulaire du standard, pages générées à partir de NUMERO)
    tableau rapport lister PROFIL PROJET
    tableau rapport generer PROFIL PROJET [RANG]                        (régénère un rapport ; sans RANG : tous, « actualiser »)
    tableau rapport supprimer PROFIL PROJET RANG                        (le rapport et ses pages)
    tableau rapport figer PROFIL PROJET RANG [--degeler]                (figé : pages gardées telles quelles, plus
                                        régénérées ; « generer » sans RANG le passe)
    tableau rapport lignes PROFIL PROJET REPERE                         (lignes des pages de rapport qui portent l'appareil,
                                        nomenclatures d'abord : aller à la ligne de nomenclature)
    tableau rapport integrer PROFIL PROJET PAGE FORMULAIRE X Y [--largeur L] [--hauteur H] [--filtre +S01]
                                        (rapport intégré : le tableau du formulaire posé dans une page de schéma,
                                         comme le « placement manuel » d'EPLAN ; cadre de 180 × 60 mm par défaut)
    tableau rapport integres PROFIL PROJET                              (rapports intégrés du projet : page, formulaire,
                                        filtre, lignes, lignes que le cadre ne montre pas)
    tableau rapport retirer-integre PROFIL PROJET RANG                  (retirer un rapport intégré de sa page)
    tableau pdf PROFIL PROJET [--structure +S01] [--page NOM]… [--sortie FICHIER|DOSSIER] [--sans-liens] [--sans-nuages]
                                        [--signets structure|type|plat] [--zoom [MM]]
                                        [--couleur couleur|noir_blanc|gris]
                                        (PDF navigable : une page PDF par page, signets rangés par structure
                                         comme EPLAN (ou par type de page, ou à plat), renvois, lignes du sommaire
                                         et hyperliens cliquables ; --sans-liens les retire ; --zoom : le saut
                                         montre l'objet visé, vue de 120 mm de haut, comme « Zoom verwenden »)
    tableau api [--hote H] [--port P] [--hote-autorise NOM] [--ecriture]

Les repères commencent par « - » : les placer après « -- », les options avant.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Callable

from tableau.constats import Nombre, dans_la_langue, deux_points, et, joindre, msg, nombre_texte, texte_erreur, tr, traduit


def _kv(paires: list[str] | None) -> dict[str, str]:
    resultat = {}
    for p in paires or []:
        if "=" not in p:
            raise SystemExit(tr("cli.cle_valeur", texte=p))
        k, v = p.split("=", 1)
        resultat[k] = v
    return resultat


def _ecrire(fn: Callable) -> Callable:
    """Exécute `fn(session, args)` dans une transaction : commit si 0, sinon rollback ; affiche les refus
    et, après le commit, les constats de la vérification en ligne (une erreur en ligne refuse le commit)."""

    def commande(args) -> int:
        from tableau.cli import _afficher, _session
        from tableau.constats import texte_erreur
        from tableau.db.depot import ErreurDepot

        with _session(args) as session:
            if not getattr(args, "ecrit", False) and getattr(args, "acteur", None):
                from tableau.db.acces import restreindre_lecture

                restreindre_lecture(session, args.acteur)  # lecture filtrée : projets et structures lisibles
            elif getattr(args, "ecrit", False) and getattr(args, "annulable", True):
                _rendre_annulable(session, args)
            try:
                code = fn(session, args) or 0
            except ErreurDepot as exc:
                session.rollback()
                print(traduit(msg("cli.refuse", texte=texte_erreur(exc))), file=sys.stderr)
                if exc.constats:  # un refus sans constat n'affiche pas « 0 erreur(s)… »
                    _afficher(exc.constats)
                return 1
            except ValueError as exc:
                session.rollback()
                print(traduit(msg("cli.refuse", texte=texte_erreur(exc))), file=sys.stderr)
                return 1
            if code == 0 and getattr(args, "ecrit", False):
                try:
                    session.commit()
                except ErreurDepot as exc:  # vérification en ligne : une erreur refuse la saisie
                    session.rollback()
                    print(traduit(msg("cli.refuse", texte=texte_erreur(exc))), file=sys.stderr)
                    if exc.constats:
                        _afficher(exc.constats)
                    return 1
                _afficher_en_ligne(session)
                _afficher_non_gardee(session)
            else:
                session.rollback()
            return code

    return commande


def _rendre_annulable(session, args) -> None:
    """Une commande d'écriture est une opération de la pile d'annulation de son acteur (`tableau.db.annulation`),
    comme une écriture de l'éditeur : un groupe propre à la commande (plusieurs commits : une opération), origine `cli`,
    verbe donné par la commande (`annulable="fusionner"`) ou tiré de ce qui change."""
    import uuid

    from tableau.db.annulation import DEMANDE

    verbe = getattr(args, "annulable", True)
    session.info[DEMANDE] = {"cle": verbe if isinstance(verbe, str) else None, "groupe": f"cli-{uuid.uuid4()}",
                             "client": None, "origine": "cli"}


def _afficher_non_gardee(session) -> None:
    """Commande trop grosse pour la pile d'annulation : écrite, mais pas annulable (avertissement)."""
    from tableau.db.annulation import NON_GARDEE

    if (n := session.info.get(NON_GARDEE)) is not None:
        print(tr("cli.annulation.non_gardee", n=n["n"]), file=sys.stderr)


def _afficher_en_ligne(session) -> None:
    """Constats de la vérification en ligne acceptés au commit (avertissements, infos)."""
    from tableau.db.en_ligne import constats_signales

    constats = constats_signales(session)
    if constats:
        print(tr("cli.verification_en_ligne"))
        for c in constats:
            print(f"  {c.ligne()}")


def _projet(session, args):
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_projets import projet_par_code

    return projet_par_code(session, profil_par_code(session, args.profil), args.projet)


# --- projets ------------------------------------------------------------------------


@_ecrire
def cmd_projet_creer(session, args) -> int:
    from tableau.db.depot_projets import creer_projet

    p = creer_projet(session, args.profil, args.code, args.titre, args.langue, _kv(args.propriete))
    print(tr("cli.projet.creer.cree", code=p.code, standard=p.version_standard.numero, langue=p.langue))
    return 0


@_ecrire
def cmd_projet_modifier(session, args) -> int:
    from tableau.db.depot_projets import INCHANGE, modifier_projet
    from tableau.db.traduction import traduire_a_la_saisie

    p = _projet(session, args)
    if args.titre is None and not args.propriete and args.traduction_saisie is None:
        raise SystemExit(tr("cli.projet.modifier.options"))
    saisie = {None: INCHANGE, "oui": True, "non": False, "standard": None}[args.traduction_saisie]
    modifier_projet(session, p, args.titre, _kv(args.propriete) if args.propriete else None, traduction_saisie=saisie)
    print(tr("cli.projet.titre", code=p.code, titre=p.titre)
          + "".join(f"\n  {k} = {v}" for k, v in sorted((p.proprietes or {}).items())))
    if args.traduction_saisie is not None:
        print(tr("cli.projet.modifier.traduction_saisie",
                 etat=msg("cli.actif.oui") if traduire_a_la_saisie(p) else msg("cli.actif.non"),
                 standard=msg("cli.projet.modifier.reglage_standard") if p.traduction_saisie is None else ""))
    return 0


@_ecrire
def cmd_projet_renommer(session, args) -> int:
    from tableau.db.depot_organiser import renommer_projet

    p = _projet(session, args)
    ancien = p.code
    renommer_projet(session, p, args.code)
    print(tr("cli.projet.renomme", ancien=ancien, code=p.code))
    return 0


@_ecrire
def cmd_projet_supprimer(session, args) -> int:
    from tableau.db.depot_organiser import bilan_suppression, supprimer_projet

    p = _projet(session, args)
    print(tr("cli.projet.supprimer.bilan", **bilan_suppression(session, p).en_dict()))
    if args.confirmer is None:
        print(tr("cli.projet.supprimer.confirmer", code=p.code), file=sys.stderr)
        return 1
    code = p.code
    b = supprimer_projet(session, p, args.confirmer)
    print(tr("cli.projet.supprime", code=code, objets=b.total))
    return 0


@_ecrire
def cmd_projet_standard(session, args) -> int:
    from tableau.db.depot_organiser import passer_standard

    p = _projet(session, args)
    r = passer_standard(session, p, args.version, simuler=True)
    for b in r.bloquants:
        print(tr("cli.projet.standard.bloquant", texte=b.texte()))
    for a in r.avertissements:
        print(tr("cli.projet.standard.avertissement", texte=a.texte()))
    if r.de == r.vers:
        print(tr("cli.projet.standard.a_jour", code=p.code, vers=r.vers))
        return 0
    if args.simuler:
        print(tr("cli.projet.standard.apercu", code=p.code, de=r.de, vers=r.vers))
        return 0
    passer_standard(session, p, args.version)
    print(tr("cli.projet.standard.passe", code=p.code, de=r.de, vers=r.vers))
    return 0


@_ecrire
def cmd_projet_lister(session, args) -> int:
    from sqlalchemy import select

    from tableau.db.depot import profil_par_code
    from tableau.db.projets import Projet

    profil = profil_par_code(session, args.profil)
    for p in session.scalars(select(Projet).where(Projet.profil_id == profil.id).order_by(Projet.code)):
        derniere = p.revisions[-1] if p.revisions else None
        indice = (derniere.indice or tr("cli.revision.en_cours", base=derniere.base_indice)) if derniere else "-"
        print(f"{p.code}  {p.titre}  " + tr("cli.projet.lister.ligne", n=len(p.appareils), indice=indice))
    return 0


@_ecrire
def cmd_projet_montrer(session, args) -> int:
    from tableau.db.depot_schemas import nom_page, pages

    p = _projet(session, args)
    print(tr("cli.projet.montrer.entete", code=p.code, titre=p.titre, standard=p.version_standard.numero, langue=p.langue))
    for r in p.structures:
        print(tr("cli.projet.montrer.structure", repere=r.texte, description=dans_la_langue(r.description)))
    for ap in sorted(p.appareils, key=lambda a: a.repere):
        for f in ap.fonctions:
            articles = ", ".join(f"{x.article.cle}×{x.quantite:g}" for x in f.articles)
            print(f"  {f.repere:<24} {f.nom:<16} {tr('cli.projet.montrer.principale') if f.est_principale else ''}{articles}  "
                  f"[{' '.join(pt.marquage for pt in f.points)}]")
    for pg in pages(session, p):
        print(tr("cli.projet.montrer.page", page=nom_page(pg), type=pg.type, nom=dans_la_langue(pg.nom)))
    return 0


@_ecrire
def cmd_projet_statistiques(session, args) -> int:
    """Statistiques du projet (onglet « Statistik » d'EPLAN) : chaque type de page, puis les totaux."""
    from tableau.db.resume_projets import statistiques_projet

    st = statistiques_projet(session, _projet(session, args))
    for x in st["types"]:
        print(tr("cli.projet.statistiques.type", type=x["type"], n=x["pages"], quand=_heure_locale(x["modifie_le"]) or "—",
                 figees=x["figees"]))
    print(tr("cli.projet.statistiques.totaux", creees=st["pages_creees"], rapports=st["pages_rapport"], total=st["total"],
             espaces=st["espaces_montage"], appareils=st["appareils"]))
    return 0


def _afficher_messages(session, p, constats, masquer_traites: bool = False, schema: str | None = None) -> list:
    """Constats numérotés, chacun marqué « traité » s'il l'est sous le schéma de vérification (gestion des messages)."""
    from tableau.db.controles import resume
    from tableau.db.messages import messages

    liste = messages(session, p, constats, schema)
    for m in liste:
        if not (masquer_traites and m.traite):
            print(f"  {m}")
    traites = sum(m.traite for m in liste)
    print(traduit(resume(constats)) + (tr("cli.message.dont_traites", n=traites) if traites else "")
          + (tr("cli.message.masques") if traites and masquer_traites else ""))
    return liste


@_ecrire
def cmd_projet_controler(session, args) -> int:
    """Contrôle du projet ; une erreur marquée traitée (`tableau message traiter`) ne compte plus
    dans le code retour, comme un message « erledigt » d'EPLAN."""
    return _controler_projet(session, args)


@_ecrire
def cmd_bornier_controler(session, args) -> int:
    """« Klemmleiste prüfen » d'EPLAN : le contrôle du projet, limité aux constats du bornier et de ses bornes."""
    from tableau.db.depot_projets import appareil_par_repere
    from tableau.db.depot import ErreurDepot
    from tableau.db.verrous import genre_appareil

    if genre_appareil(appareil_par_repere(_projet(session, args), args.repere)) != "bornier":
        raise ErreurDepot(msg("refus.borniers.pas_un_bornier", repere=args.repere))
    args.appareil = [args.repere]
    return _controler_projet(session, args)


def _controler_projet(session, args) -> int:
    from tableau.db.controles import controler_projet, controles_du_projet, pages_de_portee
    from tableau.db.depot_projets import appareil_par_repere

    p = _projet(session, args)
    schema = getattr(args, "schema", None)
    structure, noms = getattr(args, "structure", None), getattr(args, "page", None)
    portee = pages_de_portee(session, p, structure, noms) if structure or noms else None
    reperes = getattr(args, "appareil", None)
    appareils = [appareil_par_repere(p, r) for r in reperes] if reperes else None
    constats = controler_projet(session, p, schema, portee, appareils)
    code = controles_du_projet(p, schema)[0].code
    print(tr("cli.projet.controler.entete", code=p.code, schema=code or msg("cli.projet.controler.aucun")))
    if portee is not None:
        from tableau.db.depot_schemas import nom_page

        print(tr("cli.projet.controler.portee", n=len(portee), liste=", ".join(nom_page(pg) for pg in portee) or "—"))
    if appareils is not None:
        print(tr("cli.projet.controler.appareils", liste=", ".join(ap.repere for ap in appareils)))
    liste = _afficher_messages(session, p, constats, getattr(args, "masquer_traites", False), schema)
    return 1 if any(m.bloquant for m in liste) else 0


# --- gestion des messages (Meldungsverwaltung d'EPLAN) ----------------------------------------


@_ecrire
def cmd_message_lister(session, args) -> int:
    from tableau.db.controles import controler_projet
    from tableau.db.messages import sans_objet

    p = _projet(session, args)
    constats = controler_projet(session, p)
    if not args.sans_objet:
        print(tr("cli.message.lister.entete", code=p.code))
        _afficher_messages(session, p, constats, args.masquer_traites)
    perimes = sans_objet(session, p, constats)
    if perimes or args.sans_objet:
        print(tr("cli.message.lister.sans_objet", n=len(perimes)))
        for m in perimes:
            print(f"  {m}  " + tr("cli.message.traite_par", par=m.modifie_par, le=f"{m.modifie_le:%Y-%m-%d}", schema="",
                                   commentaire=msg("cli.message.commentaire", texte=m.commentaire) if m.commentaire else ""))
    return 0


def _designer_constat(session, p, args):
    from tableau.db.controles import controler_projet
    from tableau.db.messages import designer, un_seul

    constats = controler_projet(session, p)
    if args.numero is not None:
        if not 1 <= args.numero <= len(constats):
            raise ValueError(msg("cli.message.numero_hors", numero=args.numero, n=len(constats)))
        return constats[args.numero - 1]
    if not args.regle:
        raise ValueError(msg("cli.message.designer"))
    return un_seul(designer(constats, args.regle, args.objet, args.message), msg("cli.message.quoi.constat"))


@_ecrire
def cmd_message_traiter(session, args) -> int:
    from tableau.db.messages import traiter

    p = _projet(session, args)
    c = _designer_constat(session, p, args)
    m = traiter(session, p, c, args.commentaire, args.portee)
    print(tr("cli.message.traiter.traite", ligne=c.ligne(),
             schema=msg("cli.message.traiter.schema", schema=m.schema) if m.schema else "")
          + (f"  ({args.commentaire})" if args.commentaire else ""))
    return 0


@_ecrire
def cmd_message_rouvrir(session, args) -> int:
    from tableau.db.messages import cle, designer, marquages, rouvrir, un_seul

    p = _projet(session, args)
    if args.numero is not None:
        c = _designer_constat(session, p, args)
        m = next((x for x in marquages(session, p) if x.cle == cle(c)), None)
        if m is None:
            raise ValueError(msg("cli.message.non_traite", numero=args.numero))
    elif args.regle:
        m = un_seul(designer(marquages(session, p), args.regle, args.objet, args.message), msg("cli.message.quoi.traite"))
    else:
        raise ValueError(msg("cli.message.designer"))
    rouvrir(session, m)
    print(tr("cli.message.rouvrir.rouvert", message=str(m)))
    return 0


@_ecrire
def cmd_message_nettoyer(session, args) -> int:
    from tableau.db.controles import controler_projet
    from tableau.db.messages import nettoyer

    p = _projet(session, args)
    perimes = nettoyer(session, p, controler_projet(session, p))
    for m in perimes:
        print(tr("cli.message.nettoyer.efface", message=str(m)))
    print(tr("cli.message.nettoyer.total", n=len(perimes)))
    return 0


@_ecrire
def cmd_projet_schema_controle(session, args) -> int:
    """Choisit le schéma de vérification du projet, comme les réglages de contrôle d'un projet EPLAN."""
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_projets import moteur_projet

    p = _projet(session, args)
    moteur = moteur_projet(p)
    if args.schema is None and not args.aucun:
        print(tr("cli.projet.schema_controle.schema", code=p.code, schema=p.schema_controle or msg("cli.projet.schema_controle.standard")))
        defaut = moteur.standard.controle_defaut
        for s in moteur.standard.controles:
            marque = tr("cli.projet.schema_controle.defaut") if s.code == defaut else ""
            print(f"  {s.code}{marque}  {dans_la_langue(s.libelle)}  " + tr("cli.projet.schema_controle.regles", n=len(s.regles)))
        if not moteur.standard.controles:
            print(tr("cli.projet.schema_controle.aucun"))
        return 0
    voulu = None if args.aucun else args.schema
    if voulu is not None and voulu not in moteur.schemas_controle:
        raise ErreurDepot(msg("refus.cli_projets.cmd_projet_schema_controle", voulu=voulu, valeur=", ".join(sorted(moteur.schemas_controle)) or msg("refus.commun.aucun")))
    p.schema_controle = voulu
    session.flush()
    print(tr("cli.projet.schema_controle.schema", code=p.code, schema=voulu or msg("cli.projet.schema_controle.standard")))
    return 0


@_ecrire
def cmd_projet_traduire(session, args) -> int:
    """Remplit les langues manquantes des textes multilingues depuis le dictionnaire du profil."""
    from tableau.db.depot_bibliotheque import dictionnaire_du_profil
    from tableau.db.traduction import traduire_projet

    p = _projet(session, args)
    d = dictionnaire_du_profil(session, p.profil)
    r = traduire_projet(session, p, d, args.langue or None, simuler=args.simuler, segment=args.segment,
                        separateurs=args.separateurs, casse=True if args.casse else None, sortie=args.casse_sortie)
    print(tr("cli.projet.traduire.entete", n=len(d), langues=", ".join(r.langues), segment=r.segment))
    for objet, langue, texte in r.traduits:
        print(f"  {traduit(objet)}  [{langue}] {texte}")
    for langue, source in r.absents:
        print(tr("cli.projet.traduire.absent", langue=langue, source=source))
    print(traduit(r.resume()))
    return 0


@_ecrire
def cmd_projet_retirer_traduction(session, args) -> int:
    """Retire les traductions des langues données (« Übersetzung entfernen » d'EPLAN), annulable."""
    from tableau.db.traduction import retirer_traduction

    r = retirer_traduction(session, _projet(session, args), args.langue, simuler=args.simuler)
    for objet, langue, texte in r:
        print(f"  {traduit(objet)}  [{langue}] {texte}")
    print(tr("cli.projet.retirer_traduction.bilan", n=len(r), simulation=tr("cli.simulation") if args.simuler else ""))
    if args.simuler:
        session.rollback()
    return 0


# --- structure, appareils, bornes, pages ------------------------------------------------


@_ecrire
def cmd_structure_ajouter(session, args) -> int:
    from tableau.db.depot_projets import lire_structure, repere_structure

    p = _projet(session, args)
    for aspect, code in lire_structure(args.repere).items():
        r = repere_structure(session, p, aspect, code, args.description)
        print(tr("cli.structure.ajouter.structure", repere=r.texte))
    return 0


def _un_repere(texte: str) -> tuple[str, str]:
    from tableau.db.depot_projets import lire_structure

    lu = lire_structure(texte)
    if len(lu) != 1:
        raise ValueError(msg("api.un_repere_structure", repere=texte))
    return next(iter(lu.items()))


@_ecrire
def cmd_structure_lister(session, args) -> int:
    from tableau.db.depot_organiser import compter_usages_reperes, sous_reperes_utilises
    from tableau.db.projets import ASPECTS

    p = _projet(session, args)
    usages = compter_usages_reperes(session, p)  # « Verwendung prüfen » d'EPLAN : nombre d'usages, « * »
    sous = sous_reperes_utilises(p, usages)
    for r in sorted(p.structures, key=lambda r: (ASPECTS.index(r.aspect), r.ordre, r.code)):
        usage = (tr("cli.structure.usages", n=usages[r.id]) if usages.get(r.id)
                 else tr("cli.structure.inutilise_sous") if r.id in sous else tr("cli.structure.inutilise"))
        print(tr("cli.structure.ligne", rang=r.ordre + 1, repere=r.texte, description=(r.description or {}).get(p.langue, ""),
                 usage=usage))
    return 0


@_ecrire
def cmd_structure_modifier(session, args) -> int:
    from tableau.db.depot_projets import modifier_repere_structure

    if args.code is None and args.description is None:
        raise SystemExit(tr("cli.structure.modifier.options"))
    aspect, code = _un_repere(args.repere)
    r = modifier_repere_structure(session, _projet(session, args), aspect, code, args.code, args.description)
    print(tr("cli.structure.modifie", repere=r.texte))
    return 0


@_ecrire
def cmd_structure_supprimer(session, args) -> int:
    from tableau.db.depot_organiser import supprimer_repere_structure, supprimer_reperes_inutilises

    p = _projet(session, args)
    if args.inutilises:
        liste = supprimer_reperes_inutilises(session, p, simuler=args.simuler)
        print(tr("cli.structure.inutilises", n=len(liste), liste=" ".join(liste)) if liste
              else tr("cli.structure.inutilises_aucun"))
        return 0
    if not args.repere:
        raise SystemExit(tr("cli.structure.supprimer.options"))
    aspect, code = _un_repere(args.repere)
    supprimer_repere_structure(session, p, aspect, code)
    print(tr("cli.structure.supprime", repere=f"{aspect}{code}"))
    return 0


def _ordre_aspect(p, aspect: str) -> str:
    return " ".join(r.texte for r in sorted((r for r in p.structures if r.aspect == aspect), key=lambda r: (r.ordre, r.code)))


@_ecrire
def cmd_structure_deplacer(session, args) -> int:
    from tableau.db.depot_organiser import deplacer_repere_structure

    p = _projet(session, args)
    aspect, code = _un_repere(args.repere)
    deplacer_repere_structure(session, p, aspect, code, args.position - 1)
    print(tr("cli.structure.ordre", aspect=aspect, liste=_ordre_aspect(p, aspect)))
    return 0


@_ecrire
def cmd_structure_trier(session, args) -> int:
    from tableau.db.depot_organiser import trier_reperes_structure
    from tableau.db.projets import ASPECTS

    p = _projet(session, args)
    trier_reperes_structure(session, p, args.aspect)
    for a in [args.aspect] if args.aspect else ASPECTS:
        if any(r.aspect == a for r in p.structures):
            print(tr("cli.structure.ordre", aspect=a, liste=_ordre_aspect(p, a)))
    return 0


@_ecrire
def cmd_appareil_ajouter(session, args) -> int:
    from tableau.db.depot_projets import ajouter_appareil

    ap = ajouter_appareil(session, _projet(session, args), args.identifiant, args.structure, args.article, args.lettre,
                          args.libelle, _kv(args.propriete), args.definition)
    print(tr("cli.appareil.ajouter.appareil", repere=ap.repere,
             fonctions=", ".join(f"{f.nom}[{' '.join(pt.marquage for pt in f.points)}]" for f in ap.fonctions)))
    return 0


@_ecrire
def cmd_appareil_article(session, args) -> int:
    from tableau.db.depot_projets import ajouter_article, appareil_par_repere

    ap = appareil_par_repere(_projet(session, args), args.repere)
    ajouter_article(session, ap.principales[0], args.article, args.quantite)
    print(tr("cli.appareil.article.ajoute", repere=ap.repere, article=args.article, quantite=Nombre(args.quantite)))
    return 0


@_ecrire
def cmd_appareil_supprimer(session, args) -> int:
    from tableau.db.depot_projets import appareil_par_repere, supprimer_appareil

    ap = appareil_par_repere(_projet(session, args), args.repere)
    repere = ap.repere
    supprimer_appareil(session, ap)
    print(tr("cli.appareil.supprimer.supprime", repere=repere))
    return 0


@_ecrire
def cmd_appareil_externe(session, args) -> int:
    from tableau.db.depot_projets import appareil_par_repere, fonction_externe, regler_externe

    ap = appareil_par_repere(_projet(session, args), args.repere)
    fonctions = [f for f in ap.fonctions if args.fonction in (None, f.nom, f.designation)]
    if not fonctions:
        raise ValueError(msg("cli.appareil.externe.fonction_absente", fonction=args.fonction, repere=ap.repere))
    for f in fonctions:
        regler_externe(session, f, args.externe == "oui")
    print(f"{ap.repere}{deux_points()}" + ", ".join(
        f"{f.nom}{':' + f.designation if f.designation else ''} "
        f"{tr('cli.representation.externe') if fonction_externe(f) or f.proprietes.get('externe') else tr('cli.representation.normale')}"
        for f in fonctions))
    return 0


@_ecrire
def cmd_appareil_representation(session, args) -> int:
    from tableau.db.depot_projets import appareil_par_repere, regler_representation, representation_fonction

    ap = appareil_par_repere(_projet(session, args), args.repere)
    fonctions = [f for f in ap.fonctions if args.fonction in (None, f.nom, f.designation)]
    if not fonctions:
        raise ValueError(msg("cli.appareil.externe.fonction_absente", fonction=args.fonction, repere=ap.repere))
    for f in fonctions:
        regler_representation(session, f, args.representation)
    noms = {"normale": msg("cli.representation.normale"), "externe": msg("cli.representation.externe"),
            "graphique": msg("cli.representation.graphique")}
    print(f"{ap.repere}{deux_points()}" + ", ".join(
        f"{f.nom}{':' + f.designation if f.designation else ''} {traduit(noms[representation_fonction(f)])}"
        for f in fonctions))
    return 0


@_ecrire
def cmd_appareil_fonction(session, args) -> int:
    from tableau.db.depot_projets import appareil_par_repere, nouvelle_fonction

    ap = appareil_par_repere(_projet(session, args), args.repere)
    f = nouvelle_fonction(session, ap, args.definition, args.nom, args.designation)
    print(tr("cli.appareil.fonction.ajoutee", repere=ap.repere, nom=f.nom + (":" + f.designation if f.designation else ""),
             points=" ".join(pt.marquage for pt in f.points) or "-",
             role=msg("cli.appareil.fonction.principale") if f.est_principale else msg("cli.appareil.fonction.auxiliaire")))
    return 0


@_ecrire
def cmd_appareil_echanger(session, args) -> int:
    from tableau.db.depot_projets import appareil_par_repere
    from tableau.db.depot_reperes import echanger_reperes

    p = _projet(session, args)
    a, b = appareil_par_repere(p, args.repere), appareil_par_repere(p, args.autre)
    avant_a, avant_b = a.repere, b.repere
    echanger_reperes(session, a, b)
    print(tr("cli.appareil.echanger.fait", a=avant_a, b=avant_b))
    return 0


@_ecrire
def cmd_appareil_nouveau_repere(session, args) -> int:
    from tableau.db.depot_projets import appareil_par_repere, modifier_appareil
    from tableau.db.depot_reperes import nouveau_repere

    ap = appareil_par_repere(_projet(session, args), args.repere)
    avant, identifiant = ap.repere, nouveau_repere(session, ap)
    if args.renommer:
        modifier_appareil(session, ap, identifiant=identifiant)
        print(tr("cli.appareil.nouveau_repere.renomme", a=avant, n=ap.repere))
    else:
        print(tr("cli.appareil.nouveau_repere.propose", a=avant, n=identifiant))
    return 0


@_ecrire
def cmd_appareil_selection(session, args) -> int:
    from tableau.constats import LANGUE
    from tableau.db.depot_projets import appareil_par_repere
    from tableau.db.depot_selection import selection_appareils

    ap = appareil_par_repere(_projet(session, args), args.repere)
    r = selection_appareils(session, ap, LANGUE.get())
    print(tr("cli.appareil.selection.besoins", repere=ap.repere,
             besoins=", ".join(f"{k}×{n}" for k, n in sorted(r["besoins"].items())) or "-"))
    if not r["articles"]:
        print(tr("cli.appareil.selection.aucun"))
    genres = {"exacte": msg("cli.appareil.selection.exacte"), "couvre": msg("cli.appareil.selection.couvre"),
              "groupe": msg("cli.appareil.selection.groupe")}
    for x in r["articles"]:
        print(f"  {x['article']:<28} {traduit(genres[x['correspondance']]):<12} "
              + (tr("cli.appareil.selection.en_trop", n=x["en_trop"]) if x["en_trop"] else "") + f" {x['designation']}".rstrip()
              + (tr("cli.appareil.selection.actuel") if x["article"] == r["actuel"] else ""))
    return 0


@_ecrire
def cmd_appareil_modifier(session, args) -> int:
    from tableau.db.depot_navigateurs import modifier_appareils

    valeurs: dict = {}
    if args.libelle is not None:
        valeurs["libelle"] = args.libelle
    if args.structure is not None:
        valeurs["structure"] = args.structure
    if args.propriete:
        valeurs["proprietes"] = {k.strip(): v.strip() or None for k, v in _kv(args.propriete).items()}  # cle= : retirée
    if args.longueur is not None:
        valeurs["longueur"] = args.longueur
    if args.article is not None:
        valeurs["article"] = args.article
    rapports: list = []
    faits = modifier_appareils(session, _projet(session, args), args.reperes, valeurs, rapports)
    print(tr("cli.appareil.modifier.modifies", n=len(faits), liste=", ".join(ap.repere for ap in faits)))
    dp = deux_points()
    for r in rapports:  # changement d'article : ce qui arrive aux conducteurs d'un câble, aux points d'une carte
        if "cable" in r:
            print(f"  {r['cable']}{dp}{r['avant'] or '—'} → {r['apres']}" + "".join(
                f"{tr('cli.point_virgule')}{traduit(titre)}{dp}{', '.join(r[k])}" for k, titre in (
                    ("repris", msg("cli.appareil.modifier.cable.repris")), ("renommes", msg("cli.appareil.modifier.cable.reaffectes")),
                    ("crees", msg("cli.appareil.modifier.cable.crees")), ("retires", msg("cli.appareil.modifier.cable.retires")),
                    ("hors_article", msg("cli.appareil.modifier.cable.hors_article")),
                    ("fiches_reprises", msg("cli.appareil.modifier.cable.fiches_reprises")),
                    ("fiches_creees", msg("cli.appareil.modifier.cable.fiches_creees")),
                    ("fiches_retirees", msg("cli.appareil.modifier.cable.fiches_retirees")),
                    ("fiches_detachees", msg("cli.appareil.modifier.cable.fiches_detachees"))) if r.get(k)))
        elif "carte" in r:
            print(f"  {r['carte']}{dp}{r['avant'] or '—'} → {r['apres']}" + "".join(
                f"{tr('cli.point_virgule')}{traduit(titre)}{dp}{', '.join(x['point'] for x in r[k])}" for k, titre in (
                    ("repris", msg("cli.appareil.modifier.carte.repris")), ("manquants", msg("cli.appareil.modifier.carte.crees")),
                    ("en_trop", msg("cli.appareil.modifier.carte.hors_article")))
                if r[k]))
        else:
            print(f"  {r['appareil']}{dp}{r['avant'] or '—'} → {r['apres']}")
    return 0


@_ecrire
def cmd_appareil_numeroter(session, args) -> int:
    from tableau.cli import _afficher
    from tableau.db.depot_reperes import numeroter_reperes

    p = _projet(session, args)
    from tableau.db.depot_navigateurs import resoudre_appareils
    from tableau.db.depot_schemas import page_par_nom

    pages = None if args.pages is None else [page_par_nom(session, p, x.strip()) for x in args.pages.split(",") if x.strip()]
    appareils = None if args.appareils is None else resoudre_appareils(p, (x for x in args.appareils.split(",") if x.strip()))
    r = numeroter_reperes(session, p, args.structure, "manquants" if args.manquants else "tout", args.simuler, pages, appareils)
    print(tr("cli.appareil.numeroter.entete",
             titre=msg("cli.appareil.numeroter.simulation") if r.simulation else msg("cli.appareil.numeroter.applique"),
             mode=r.mode, ordre=r.ordre,
             structure=msg("cli.appareil.numeroter.structure", structure=r.structure) if r.structure else "",
             pages=msg("cli.appareil.numeroter.pages", liste=", ".join(r.pages)) if r.pages is not None else "",
             appareils=msg("cli.appareil.numeroter.appareils", liste=", ".join(r.appareils)) if r.appareils is not None else ""))
    for c in r.changements:
        print(f"  {c.avant:<24} → {c.apres:<24} {c.page or ''}".rstrip())
    print(tr("cli.appareil.numeroter.total", n=len(r.changements), conserves=len(r.conserves)))
    _afficher(r.constats)
    return 0


@_ecrire
def cmd_bornier_bornes(session, args) -> int:
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_projets import (
        ajouter_bornes,
        appareil_par_repere,
        creer_bornier,
        decouper_repere,
        lire_structure,
    )
    from tableau.db.projets import ASPECTS

    p = _projet(session, args)
    structure, identifiant = decouper_repere(p, args.repere)  # `=A1+S01-X1` ou `-X1`
    if args.structure:
        if structure:
            raise ErreurDepot(msg("refus.cli_projets.cmd_bornier_bornes"))
        structure = lire_structure(args.structure)
    repere = "".join(f"{a}{structure[a]}" for a in ASPECTS if a in structure) + identifiant
    try:
        bornier = appareil_par_repere(p, repere)
    except ErreurDepot:
        bornier = creer_bornier(session, p, identifiant, structure or None, args.definition)
    fs = ajouter_bornes(session, bornier, args.article, args.nombre, motif=args.motif)
    designations = list(dict.fromkeys(f.designation for f in fs))
    if not args.motif:
        designations.sort(key=lambda d: int(d) if d.isdigit() else 0)
    print(tr("cli.bornier.bornes.ajoutees", repere=bornier.repere, de=designations[0], a=designations[-1]))
    return 0


@_ecrire
def cmd_bornier_montrer(session, args) -> int:
    from tableau.db.depot_borniers import lire_bornier
    from tableau.db.depot_projets import appareil_par_repere

    b = lire_bornier(session, appareil_par_repere(_projet(session, args), args.repere))
    print(tr("cli.bornier.montrer.bornier", repere=b["repere"]))
    if b["definition"] is not None:
        accessoires = ", ".join(f"{a['article']}×{a['quantite']:g}" for a in b["definition"]["articles"])
        print(tr("cli.bornier.montrer.definition", definition=b["definition"]["definition"] or "-")
              + (f"{deux_points()}{accessoires}" if accessoires else ""))
    print(tr("cli.bornier.montrer.colonnes"))

    def accessoire(a):
        print(tr("cli.bornier.montrer.accessoire", rang="", position=msg("cli.bornier.accessoire.avant" if a["position"] == "avant" else "cli.bornier.accessoire.apres"),
                 article=a["article"], reference=f" ({a['designation']})" if a["designation"] else ""))

    for x in b["bornes"]:
        ponts = " ".join(f"⟷{p['vers_borne']}({p['type']}{'/' + msg('cli.bornier.pont.ouvert') if p['ouvert'] else ''})"
                         for p in x["ponts"])
        pa = "P" if x["principale"] else "a"
        etats = [e for e in (x["categorie"] if x["categorie"] != "passage" else None,
                             msg("cli.bornier.pont.ouvert") if x["ouverte"] else None,
                             "⇄" if x["cotes_permutes"] else None, x["adresse_automate"]) if e]
        for a in x["accessoires"]:
            if a["position"] == "avant":
                accessoire(a)
        print(f"  {x['rang']:>4} {x['borne'] or '':<6} {x['niveau'] or '':<4} {pa:<3} {x['article'] or '-':<18} "
              f"{', '.join(x['exterieur']) or '-':<28} {', '.join(x['interieur']) or '-':<28} "
              f"{x['potentiel'] or '-'}{' ' + ponts if ponts else ''}{tr('cli.bornier.montrer.reserve') if x['reserve'] else ''}"
              f"{tr('cli.bornier.montrer.etat', etat=', '.join(etats)) if etats else ''}")
        for a in x["accessoires"]:
            if a["position"] != "avant":
                accessoire(a)
    return 0


@_ecrire
def cmd_bornier_pont(session, args) -> int:
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_borniers import ajouter_pont, borne_par_repere, supprimer_pont

    p = _projet(session, args)
    a, b = (borne_par_repere(p, r, args.niveau) for r in (args.borne_a, args.borne_b))
    if args.supprimer:
        pont = next((x for x in a.appareil.ponts if {x.borne_a_id, x.borne_b_id} == {a.id, b.id}), None)
        if pont is None:
            raise ErreurDepot(msg("refus.cli_projets.cmd_bornier_pont", repere=a.repere, repere2=b.repere))
        supprimer_pont(session, pont)
        print(tr("cli.bornier.pont.supprime", a=a.repere, b=b.repere))
        return 0
    pont = ajouter_pont(session, a, b, args.type, args.article)
    print(tr("cli.bornier.pont.ajoute", type=pont.type, a=a.repere, b=b.repere))
    return 0


@_ecrire
def cmd_bornier_reserve(session, args) -> int:
    from tableau.db.depot_borniers import borne_par_repere, marquer_reserve

    f = borne_par_repere(_projet(session, args), args.borne)
    marquer_reserve(session, f, not args.non)
    print(tr("cli.bornier.reserve.retiree" if args.non else "cli.bornier.reserve.reserve", repere=f.repere))
    return 0


@_ecrire
def cmd_bornier_numeroter(session, args) -> int:
    from tableau.db.depot_borniers import numeroter_bornes
    from tableau.db.depot_projets import appareil_par_repere

    from tableau.db.depot_borniers import selection_de_bornes

    ap = appareil_par_repere(_projet(session, args), args.repere)
    changements = numeroter_bornes(session, ap, args.debut, args.garder_reserves, args.prefixe or "", args.pas,
                                   args.garder_terre, args.schema, selection_de_bornes(ap, args.bornes) if args.bornes else None)
    print(tr("cli.bornier.numeroter.total", repere=ap.repere, n=len(changements))
          + (" (" + ", ".join(f"{a}→{n}" for a, n in changements) + ")" if changements else ""))
    return 0


@_ecrire
def cmd_bornier_deplacer(session, args) -> int:
    from tableau.db.depot_borniers import borne_par_repere, deplacer_borne

    f = borne_par_repere(_projet(session, args), args.borne)
    deplacer_borne(session, f, args.position)
    print(tr("cli.bornier.deplacer.deplacee", repere=f.repere, rang=args.position))
    return 0


@_ecrire
def cmd_bornier_trier(session, args) -> int:
    from tableau.db.depot_borniers import selection_de_bornes, trier_bornes
    from tableau.db.depot_projets import appareil_par_repere

    ap = appareil_par_repere(_projet(session, args), args.repere)
    groupes = trier_bornes(session, ap, args.critere, selection_de_bornes(ap, args.bornes) if args.bornes else None)
    print(tr("cli.bornier.trier.fait", repere=ap.repere, liste=", ".join(g[0].designation or "?" for g in groupes)))
    return 0


@_ecrire
def cmd_bornier_decaler(session, args) -> int:
    from tableau.db.depot_borniers import decaler_bornes, selection_de_bornes
    from tableau.db.depot_projets import appareil_par_repere

    ap = appareil_par_repere(_projet(session, args), args.repere)
    changements = decaler_bornes(session, ap, args.ecart, selection_de_bornes(ap, args.bornes) if args.bornes else None)
    print(tr("cli.bornier.numeroter.total", repere=ap.repere, n=len(changements))
          + (" (" + ", ".join(f"{a}→{n}" for a, n in changements) + ")" if changements else ""))
    return 0


@_ecrire
def cmd_bornier_principale(session, args) -> int:
    from tableau.db.depot_borniers import borne_par_repere, definir_borne_principale

    f = borne_par_repere(_projet(session, args), args.borne, args.niveau, args.fonction)
    borne = definir_borne_principale(session, f)
    print(tr("cli.bornier.principale.principale", repere=f.repere, nom=f.nom,
             niveau=msg("cli.bornier.principale.niveau", niveau=f.proprietes["niveau"]) if f.proprietes.get("niveau") else "",
             n=len(borne) - 1))
    return 0


@_ecrire
def cmd_bornier_article(session, args) -> int:
    from tableau.db.depot_borniers import changer_article_bornes, selection_de_bornes
    from tableau.db.depot_projets import appareil_par_repere

    ap = appareil_par_repere(_projet(session, args), args.repere)
    bornes = changer_article_bornes(session, selection_de_bornes(ap, args.bornes), args.article)
    print(tr("cli.bornier.article.donne", repere=ap.repere, article=args.article, n=len(bornes),
             liste=", ".join(g[0].designation or "?" for g in bornes)))
    return 0


@_ecrire
def cmd_bornier_modifier(session, args) -> int:
    from tableau.db.depot_borniers import modifier_bornes, selection_de_bornes
    from tableau.db.depot_projets import appareil_par_repere

    valeurs: dict = {}
    if args.texte is not None:
        valeurs["texte"] = args.texte
    if args.reserve is not None:
        valeurs["reserve"] = args.reserve == "oui"
    if args.propriete:
        valeurs["proprietes"] = {k.strip(): v.strip() or None for k, v in _kv(args.propriete).items()}  # cle= : retirée
    if args.article is not None:
        valeurs["article"] = args.article
    if args.points is not None:
        valeurs["points"] = args.points
    if args.categorie is not None:
        valeurs["categorie"] = args.categorie
    for cle in ("ouverte", "verrou"):
        if getattr(args, cle) is not None:
            valeurs[cle] = getattr(args, cle) == "oui"
    if args.adresse_automate is not None:
        valeurs["adresse_automate"] = args.adresse_automate
    if args.type_potentiel is not None:
        valeurs["type_potentiel"] = args.type_potentiel
    ap = appareil_par_repere(_projet(session, args), args.repere)
    bornes = modifier_bornes(session, selection_de_bornes(ap, args.bornes), valeurs)
    print(tr("cli.bornier.modifier.modifiees", repere=ap.repere, n=len(bornes), liste=", ".join(
        f"{g[0].designation or '?'}" + (tr("cli.bornier.modifier.etages", n=len(g)) if len(g) > 1 else "") for g in bornes)))
    return 0


@_ecrire
def cmd_bornier_type_potentiel(session, args) -> int:
    from tableau.db.depot_borniers import borne_de, borne_par_repere, regler_type_potentiel, type_potentiel_de

    f = borne_par_repere(_projet(session, args), args.borne, args.niveau)
    etages = regler_type_potentiel(session, [f] if args.niveau is not None else borne_de(f), args.type)
    for e in etages:
        print(tr("cli.bornier.type_potentiel.fait", repere=e.repere, niveau=e.proprietes.get("niveau") or 1,
                 type=type_potentiel_de(e) or msg("cli.bornier.type_potentiel.indefini")))
    return 0


@_ecrire
def cmd_bornier_permuter(session, args) -> int:
    from tableau.db.depot_borniers import permuter_cotes, selection_de_bornes
    from tableau.db.depot_projets import appareil_par_repere

    ap = appareil_par_repere(_projet(session, args), args.repere)
    bornes = permuter_cotes(session, selection_de_bornes(ap, args.bornes))
    print(tr("cli.bornier.permuter.fait", repere=ap.repere, n=len(bornes), liste=", ".join(g[0].designation or "?" for g in bornes)))
    return 0


@_ecrire
def cmd_bornier_accessoire(session, args) -> int:
    from tableau.db.depot_borniers import ajouter_accessoire, selection_de_bornes
    from tableau.db.depot_projets import appareil_par_repere

    ap = appareil_par_repere(_projet(session, args), args.repere)
    bornes = ajouter_accessoire(session, selection_de_bornes(ap, args.bornes), args.article, args.position, args.nombre)
    print(tr("cli.bornier.accessoire.ajoute", repere=ap.repere, article=args.article, n=len(bornes),
             position=msg("cli.bornier.accessoire.avant" if args.position == "avant" else "cli.bornier.accessoire.apres"), liste=", ".join(g[0].designation or "?" for g in bornes)))
    return 0


@_ecrire
def cmd_bornier_retirer_accessoire(session, args) -> int:
    from tableau.db.depot_borniers import borne_par_repere, retirer_accessoire

    f = borne_par_repere(_projet(session, args), args.borne)
    retire = retirer_accessoire(session, f, args.rang - 1)
    print(tr("cli.bornier.accessoire.retire", repere=f.repere, article=retire["article"]))
    return 0


@_ecrire
def cmd_bornier_commuter(session, args) -> int:
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_borniers import borne_par_repere, commuter_pont

    p = _projet(session, args)
    a, b = (borne_par_repere(p, r, args.niveau) for r in (args.borne_a, args.borne_b))
    pont = next((x for x in a.appareil.ponts if {x.borne_a_id, x.borne_b_id} == {a.id, b.id}), None)
    if pont is None:
        raise ErreurDepot(msg("refus.cli_projets.cmd_bornier_pont", repere=a.repere, repere2=b.repere))
    commuter_pont(session, pont, args.etat == "ouvert")
    print(tr("cli.bornier.pont.commute", a=a.repere, b=b.repere,
             etat=msg("cli.bornier.pont.ouvert" if args.etat == "ouvert" else "cli.bornier.pont.ferme")))
    return 0


@_ecrire
def cmd_page_ajouter(session, args) -> int:
    from tableau.db.depot_schemas import creer_page, nom_page

    pg = creer_page(session, _projet(session, args), args.numero, args.nom or "", args.structure, args.type, args.cartouche,
                    args.echelle, args.formulaire, args.vue)
    formulaire = msg("cli.page.ajouter.formulaire", formulaire=pg.formulaire) if pg.formulaire else ""
    print(tr("cli.page.ajouter.creee", page=nom_page(pg), type=pg.type, cartouche=pg.cartouche, formulaire=formulaire))
    return 0


@_ecrire
def cmd_page_modifier(session, args) -> int:
    """Propriétés de la page (« Seiteneigenschaften » d'EPLAN) : numéro, structure, type, cadre, formulaire,
    échelle, vue, description, propriétés libres ; les appareils de la page suivent sa structure."""
    from tableau.db.depot_pages import INCHANGE, modifier_page
    from tableau.db.depot_schemas import nom_page, page_par_nom

    pg = page_par_nom(session, _projet(session, args), args.page)
    avant = nom_page(pg)
    valeurs = {"numero": args.numero, "structure": args.structure, "nom": args.nom, "type_": args.type, "cartouche": args.cartouche,
               "formulaire": args.formulaire, "echelle": args.echelle, "vue": args.vue,
               "proprietes": _kv(args.propriete) if args.propriete else None}
    r = modifier_page(session, pg, suivre=not args.sans_appareils,
                      **{k: (INCHANGE if v is None else v) for k, v in valeurs.items()})
    print(tr("cli.page.modifier.modifiee", avant=avant, apres=nom_page(pg)))
    _afficher_suiveurs(r.appareils)
    return 0


def _afficher_suiveurs(faits) -> None:
    if faits:
        print(tr("cli.page.appareils_suivent", liste=", ".join(f"{a} → {n}" for a, n in faits)))


def _afficher_lignes(lignes, titre) -> None:
    print(tr("cli.page.lot.entete", titre=titre, n=len(lignes),
             changees=sum(x.change for x in lignes), conflits=sum(x.conflit for x in lignes)))
    for x in lignes:
        print(f"  {x.en_dict()['avant']:<28} → {x.apres}" + (tr("cli.page.lot.conflit") if x.conflit else "")
              + (tr("cli.page.lot.bloquee", raison=x.bloquee) if x.bloquee else ""))


def _pages_cli(session, projet, noms):
    from tableau.db.depot_schemas import page_par_nom

    return [page_par_nom(session, projet, n) for n in noms]


@_ecrire
def cmd_page_numeroter(session, args) -> int:
    """Numéroter les pages (« Seiten nummerieren » d'EPLAN), avec aperçu (`--simuler`)."""
    from tableau.db.depot_pages import numeroter_pages, planifier_numerotation

    p = _projet(session, args)
    pages = _pages_cli(session, p, args.pages) if args.pages else None
    options = {"debut": args.debut, "pas": args.pas, "garder_intervalle": args.garder_intervalle,
               "garder_texte": not args.sans_texte, "sous_pages": args.sous_pages, "par_structure": not args.continu}
    lignes = (planifier_numerotation if args.simuler else numeroter_pages)(session, p, pages, **options)
    _afficher_lignes(lignes, msg("cli.page.numeroter.simulation") if args.simuler else msg("cli.page.numeroter.applique"))
    return 0


def _plan_cli(args) -> dict:
    numeros = [x.strip() for x in args.numeros.split(",")] if args.numeros else None
    return {"structure": args.structure, "numero": args.numero, "pas": args.pas, "numeros": numeros}


@_ecrire
def cmd_page_copier(session, args) -> int:
    """Copier des pages dans le projet, avec leur contenu (« Seiten kopieren » d'EPLAN, fenêtre « Struktur anpassen »)."""
    from tableau.db.depot_pages import copier_pages, planifier_copie
    from tableau.db.depot_schemas import nom_page

    from tableau.db.depot_projets import projet_par_code

    p = _projet(session, args)
    src = projet_par_code(session, p.profil, args.depuis) if args.depuis else p  # copie depuis un autre projet du profil
    pages = _pages_cli(session, src, args.pages)
    if args.simuler:
        _afficher_lignes(planifier_copie(session, p, pages, **_plan_cli(args), source=src), msg("cli.page.copier.simulation"))
        return 0
    r = copier_pages(session, p, pages, **_plan_cli(args), appareils=args.appareils, source=src)
    print(tr("cli.page.lot.entete", titre=msg("cli.page.copier.applique"), n=len(r.pages), changees=len(r.pages), conflits=0))
    for a, b in r.pages:
        print(f"  {nom_page(a):<28} → {nom_page(b)}")
    print(tr("cli.page.copier.total", pages=len(r.pages), appareils=len(r.appareils), objets=r.objets))
    if r.renumerotations:
        print(tr("cli.macro.renumerotes", liste=", ".join(f"{a} → {n}" for a, n in r.renumerotations)))
    return 0


@_ecrire
def cmd_page_deplacer(session, args) -> int:
    """Déplacer des pages (couper, coller dans l'arborescence) : structure et numéros changent ; les appareils suivent."""
    from tableau.db.depot_pages import deplacer_pages, planifier_deplacement
    from tableau.db.depot_schemas import nom_page

    p = _projet(session, args)
    pages = _pages_cli(session, p, args.pages)
    if args.simuler:
        _afficher_lignes(planifier_deplacement(session, p, pages, **_plan_cli(args)), msg("cli.page.deplacer.simulation"))
        return 0
    avant = [nom_page(x) for x in pages]
    r = deplacer_pages(session, p, pages, **_plan_cli(args), suivre=not args.sans_appareils)
    print(tr("cli.page.lot.entete", titre=msg("cli.page.deplacer.applique"), n=len(r.pages),
             changees=sum(a != nom_page(b) for a, b in zip(avant, r.pages, strict=True)), conflits=0))
    for a, b in zip(avant, r.pages, strict=True):
        print(f"  {a:<28} → {nom_page(b)}")
    _afficher_suiveurs(r.appareils)
    return 0


@_ecrire
def cmd_page_dessin(session, args) -> int:
    """Dessin libre (graphique d'EPLAN) : il se pose sur toute page."""
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_schemas import ajouter_objet, nom_page, page_par_nom

    p = _projet(session, args)
    pg = page_par_nom(session, p, args.page)
    points = []
    for texte in args.point or []:
        try:
            px, py = (float(v) for v in texte.replace(";", ",").split(","))
        except ValueError:
            raise ErreurDepot(msg("refus.cli_projets.cmd_page_dessin.3", texte=texte)) from None
        points.append((px, py))
    ilots = []
    for texte in args.ilot or []:  # X,Y;X,Y;X,Y : un contour intérieur
        try:
            v = [float(c) for c in texte.replace(";", ",").split(",")]
        except ValueError:
            raise ErreurDepot(msg("refus.cli_projets.cmd_page_dessin.3", texte=texte)) from None
        if len(v) % 2:
            raise ErreurDepot(msg("refus.cli_projets.cmd_page_dessin.3", texte=texte))
        ilots.append([(v[k], v[k + 1]) for k in range(0, len(v), 2)])
    boite = None
    if args.boite:  # texte ou graphique libre d'une boîte noire de la page
        from tableau.db.depot_projets import appareil_par_repere

        repere, _, fonction = args.boite.partition(":")
        ap = appareil_par_repere(p, repere)
        boite = next((b for f in ap.fonctions if not fonction or f.nom == fonction for b in f.boites_noires if b.page_id == pg.id), None)
        if boite is None:
            raise ErreurDepot(msg("refus.cli_projets.cmd_page_dessin", boite=args.boite, page=args.page))
    textes = {}
    for t in args.traduction or []:
        langue, egal, texte = t.partition("=")
        if not egal or not langue.strip():
            raise ErreurDepot(msg("refus.cli_projets.cmd_page_dessin.2", t=t))
        textes[langue.strip()] = texte
    if textes and args.texte:
        textes.setdefault(p.langue, args.texte)
    o = ajouter_objet(session, pg, args.type, args.x, args.y, args.texte, args.largeur, args.hauteur, args.x2, args.y2,
                      points or None, args.epaisseur, args.style, args.ferme, boite, textes or None, args.lien,
                      args.taille_texte, args.angle, args.rempli, args.alignement, ilots or None, args.fleches)
    print(tr("cli.page.dessin.pose", type=o.type, page=nom_page(pg), x=Nombre(o.x), y=Nombre(o.y),
             boite=msg("cli.page.dessin.boite", boite=args.boite) if boite else "",
             lien=msg("cli.page.dessin.lien", lien=o.lien) if o.lien else ""))
    return 0


@_ecrire
def cmd_page_verification(session, args) -> int:
    """Vérifié / validé de la page (« Geprüft von », « Freigegeben von » des propriétés de page d'EPLAN) : saisis à
    tout moment, sans révision figée ; sans option, les montre."""
    from tableau.db.depot_schemas import nom_page, page_par_nom
    from tableau.db.revisions_pages import INCHANGE, regler_verification_page, verification_page

    p = _projet(session, args)
    pg = page_par_nom(session, p, args.page)
    valeurs = [INCHANGE if v is None else v for v in (args.verifie_par, args.verifie_le, args.valide_par, args.valide_le)]
    v = regler_verification_page(session, pg, *valeurs) if any(x is not INCHANGE for x in valeurs) else verification_page(pg)
    print(tr("cli.page.verification.etat", page=nom_page(pg),
             verifie=" ".join(x for x in (v["verifie_par"], v["verifie_le"]) if x) or "—",
             valide=" ".join(x for x in (v["valide_par"], v["valide_le"]) if x) or "—"))
    return 0


@_ecrire
def cmd_page_dxf(session, args) -> int:
    """Export DXF : une page → un fichier DXF ; plusieurs pages ou toutes → une archive zip."""
    from pathlib import Path

    from tableau.db.depot_schemas import page_par_nom
    from tableau.exports.dxf import exporter_dxf_page, exporter_dxf_projet, nom_fichier_dxf, nom_fichier_zip

    p = _projet(session, args)
    sortie = Path(args.sortie or ".")
    if len(args.pages) == 1 and not args.structure:
        pg = page_par_nom(session, p, args.pages[0])
        contenu = exporter_dxf_page(session, pg, args.reel)
        chemin = sortie / nom_fichier_dxf(pg) if sortie.is_dir() else sortie
    else:
        if args.reel:
            print(tr("cli.page.dxf.reel"), file=sys.stderr)
            return 1
        contenu = exporter_dxf_projet(session, p, args.structure, args.pages or None)
        chemin = sortie / nom_fichier_zip(p, args.structure) if sortie.is_dir() else sortie
    chemin.write_bytes(contenu)
    print(tr("cli.ecrit_octets", fichier=chemin, octets=len(contenu)))
    return 0


@_ecrire
def cmd_page_importer_dxf(session, args) -> int:
    from pathlib import Path

    from tableau.db.depot_dxf import importer_dxf
    from tableau.db.depot_schemas import page_par_nom

    p = _projet(session, args)
    pg = page_par_nom(session, p, args.page)
    r = importer_dxf(session, pg, Path(args.fichier).read_bytes(), args.x, args.y, args.echelle, args.calque or None,
                     not args.simuler)
    detail = ", ".join(f"{n} {t}" for t, n in r["par_type"].items()) or msg("cli.rien")
    print(tr("cli.page.importer_dxf.bilan", page=r["page"], n=r["objets"], detail=detail, unites=r["unites"],
             facteur=Nombre(r["facteur"])) + ("" if r["ecrit"] else tr("cli.simulation_rien")))
    if r["calques"]:  # calques du fichier, à choisir par --calque
        print(tr("cli.page.importer_dxf.calques", liste=", ".join(f"{c} ×{n}" for c, n in r["calques"].items())))
    if r["non_gerees"]:
        print(tr("cli.page.importer_dxf.non_gerees", liste=", ".join(f"{t} ×{n}" for t, n in r["non_gerees"].items())))
    if r["ignorees"]:
        print(tr("cli.page.importer_dxf.ignorees", liste=", ".join(f"{t} ×{n}" for t, n in r["ignorees"].items())))
    for m in r["remarques"]:
        print(f"  {traduit(m)}")
    return 0


@_ecrire
def cmd_projet_exporter_xml(session, args) -> int:
    from pathlib import Path

    from tableau.exports.xml_projet import exporter_xml, nom_fichier_xml

    p = _projet(session, args)
    contenu = exporter_xml(session, p, args.revisions)
    chemin = Path(args.sortie or ".")
    if chemin.is_dir():
        chemin = chemin / nom_fichier_xml(p)
    chemin.write_bytes(contenu)
    print(tr("cli.projet.exporter_xml.exporte", code=p.code, fichier=chemin, octets=len(contenu)))
    return 0


@_ecrire
def cmd_projet_importer_xml(session, args) -> int:
    from pathlib import Path

    from tableau.db.depot_xml import importer_xml

    r = importer_xml(session, Path(args.fichier).read_bytes(), args.code, args.profil, args.titre, not args.simuler)
    for c in r["constats"]:
        print(_ligne_constat(c))
    comptes = r["comptes"]
    print(tr("cli.projet.importer_xml.bilan", projet=r["projet"], profil=r["profil"], appareils=comptes.get("appareil", 0),
             fonctions=comptes.get("fonction", 0), pages=comptes.get("page", 0), revisions=comptes.get("revision", 0),
             etat=msg("cli.projet.importer_xml.cree") if r["ecrit"] else msg("cli.simulation_rien_ecrit")))
    return 0


@_ecrire
def cmd_projet_base_lister(session, args) -> int:
    from tableau.db.depot import profil_par_code
    from tableau.db.projets_base import projets_base

    liste = projets_base(profil_par_code(session, args.profil))
    for b in liste:
        print(f"{b['nom']:<20} {b['code'] or '-':<12} {b['titre'] or ''}  ({b['fichier']})")
    if not liste:
        print(tr("cli.projet.base.lister.aucun", profil=args.profil))
    return 0


@_ecrire
def cmd_projet_base_nouveau(session, args) -> int:
    from tableau.db.depot import profil_par_code
    from tableau.db.projets_base import nouveau_depuis_base

    r = nouveau_depuis_base(session, profil_par_code(session, args.profil), args.base, args.code, args.titre, not args.simuler)
    print(tr("cli.projet.base.nouveau.cree" if r["ecrit"] else "cli.projet.base.nouveau.simule", projet=r["projet"], base=args.base,
             comptes=", ".join(f"{n} {k}" for k, n in r["comptes"].items())))
    for c in r["constats"]:
        print(f"  {c['gravite']}{deux_points()}{c.get('texte') or c['message']}")
    return 0


@_ecrire
def cmd_projet_base_enregistrer(session, args) -> int:
    from tableau.db.projets_base import enregistrer_base

    r = enregistrer_base(session, _projet(session, args), args.nom, args.remplacer)
    print(tr("cli.projet.base.enregistrer.remplace" if r["remplace"] else "cli.projet.base.enregistrer.ecrit", nom=r["nom"],
             fichier=r["fichier"]))
    return 0


@_ecrire
def cmd_projet_fusionner_xml(session, args) -> int:
    from pathlib import Path

    from tableau.db.depot_xml import fusionner_xml

    r = fusionner_xml(session, _projet(session, args), Path(args.fichier).read_bytes(), args.pages_existantes,
                      not args.simuler)
    for c in r["constats"]:
        print(_ligne_constat(c))
    comptes, repris = r["comptes"], r["repris"]
    print(tr("cli.projet.fusionner_xml.bilan", projet=r["projet"], appareils=comptes.get("appareil", 0), repris=repris.get("appareil", 0),
             fonctions=comptes.get("fonction", 0), pages=comptes.get("page", 0),
             etat=msg("cli.projet.fusionner_xml.fusionne") if r["ecrit"] else msg("cli.simulation_rien_ecrit")))
    return 0


def _ligne_constat(c: dict) -> str:
    """Constat d'un rapport en données (`{gravite, regle, objet, message[, texte]}`), comme `Constat.ligne` : le texte
    dans la langue d'affichage quand le rapport le donne, sinon le message."""
    return (f"  {c['gravite']}: {c['regle']}" + (f" [{c['objet']}]" if c.get("objet") else "")
            + f"{deux_points()}{c.get('texte') or c['message']}")


# --- implantation 2D -------------------------------------------------------------------------------


def _page_implantation(session, args):
    from tableau.db.depot_schemas import page_par_nom

    p = _projet(session, args)
    return p, page_par_nom(session, p, args.page)


@_ecrire
def cmd_implantation_regler(session, args) -> int:
    from tableau.db.depot_implantation import INCHANGE, regler_page, texte_echelle

    _, pg = _page_implantation(session, args)
    regler_page(session, pg, args.echelle if args.echelle is not None else INCHANGE, args.cotes if args.cotes is not None else INCHANGE,
                args.vue if args.vue is not None else INCHANGE)
    print(tr("cli.implantation.regler.page", page=pg.numero, echelle=texte_echelle(pg),
             cotes=msg("cli.oui") if pg.cotes else msg("cli.non"), vue=pg.vue or "face"))
    return 0


@_ecrire
def cmd_implantation_objet(session, args) -> int:
    from tableau.db.depot_implantation import NOMS, ajouter_objet

    _, pg = _page_implantation(session, args)
    o = ajouter_objet(session, pg, args.type, args.x, args.y, args.longueur, args.largeur, args.hauteur, args.article,
                      args.vertical, args.designation, forme=args.forme, points=args.points)
    print(tr("cli.implantation.objet.pose", nom=msg(f"implantation.type.{o.type}") if o.type in NOMS else o.type,
             designation=o.designation, x=Nombre(o.x), y=Nombre(o.y), largeur=Nombre(o.largeur), hauteur=Nombre(o.hauteur))
          + (f" ({o.article.cle})" if o.article else ""))
    if o.type == "rail":
        _accessoires_proposes(session, [o], args.accessoires)
    if o.type == "chemin" and any(getattr(args, k, None) is not None for k in ("z", "z2", "section_utile")):
        from tableau.db.depot_implantation import INCHANGE, regler_chemin

        regler_chemin(session, o, *(INCHANGE if getattr(args, k) is None else getattr(args, k) for k in ("z", "z2", "section_utile")))
    if o.type == "passage" and any(getattr(args, k, None) is not None for k in ("z", "z2", "capacite", "longueur_supplementaire")):
        from tableau.db.depot_implantation import REGLAGES_PASSAGE, regler_passage

        regler_passage(session, o, **{k: getattr(args, k) for k in REGLAGES_PASSAGE if getattr(args, k, None) is not None})
    if o.type == "plage" and any(getattr(args, k, None) is not None for k in ("z", "z2")):
        from tableau.db.depot_implantation import REGLAGES_PLAGE, regler_plage

        regler_plage(session, o, **{k: getattr(args, k) for k in REGLAGES_PLAGE if getattr(args, k, None) is not None})
    if getattr(args, "portee", None) is not None:
        from tableau.db.depot_implantation import regler_zone

        regler_zone(session, o, args.portee)
    return 0


@_ecrire
def cmd_implantation_zone(session, args) -> int:
    """Portée d'une zone interdite : perçage, placement (zone verrouillée d'EPLAN) ou les deux."""
    from tableau.db.depot_implantation import objet_par_designation, portee_zone, regler_zone

    p, _pg = _page_implantation(session, args)
    o = objet_par_designation(session, p, args.designation)
    if args.portee is not None:
        regler_zone(session, o, args.portee)
    elif getattr(o, "type", None) != "zone_interdite":
        regler_zone(session, o, "percage")  # refus : pas une zone interdite
    print(tr("cli.implantation.zone.zone", designation=o.designation, largeur=Nombre(o.largeur), hauteur=Nombre(o.hauteur),
             portee=msg({"percage": "implantation.portee.percage", "placement": "implantation.portee.placement",
                         "tout": "implantation.portee.tout"}[portee_zone(o)])))
    return 0


@_ecrire
def cmd_implantation_legende(session, args) -> int:
    """Légende d'armoire d'une plaque (ou d'une porte) : la régler, et lister ses positions."""
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_implantation import INCHANGE, article_de, mode_legende, objet_par_designation, positions_legende, regler_legende
    from tableau.db.schemas import ObjetImplantation

    p, _pg = _page_implantation(session, args)
    o = objet_par_designation(session, p, args.designation)
    if not isinstance(o, ObjetImplantation):
        raise ErreurDepot(msg("refus.implantation.legende", designation=o.designation))
    regler_legende(session, o, INCHANGE if args.mode is None else args.mode, INCHANGE if args.x is None else args.x,
                   INCHANGE if args.y is None else args.y)
    mode = mode_legende(o)
    print(tr("cli.implantation.legende.etat", designation=o.designation,
             mode=msg({"fenetre": "implantation.legende.mode.fenetre", "page": "implantation.legende.mode.page",
                       None: "implantation.legende.mode.aucune"}[mode])))
    if mode:
        for n, q in positions_legende(o):
            art = article_de(q.fonction, q.rang_article or 0)
            print(tr("cli.implantation.legende.ligne", position=n, repere=q.fonction.repere,
                     article=art.cle if art is not None else "—"))
    return 0


@_ecrire
def cmd_implantation_poids(session, args) -> int:
    """Poids total de chaque armoire (lieu de montage) : articles des appareils placés, armoire, plaque, profilés au
    prorata de leur longueur, accessoires de rail ; éléments sans poids signalés."""
    from tableau.db.depot_poids import bilans

    p = _projet(session, args)
    for b in bilans(session, p):
        if args.lieu is not None and (b["lieu"] or "").lstrip("+") != args.lieu.lstrip("+"):
            continue
        print(tr("cli.implantation.poids.champ", lieu=b["lieu"] or "—", armoire=b["armoire"] or "—", poids=Nombre(b["poids"]),
                 appareils=Nombre(b["poids_appareils"]), objets=Nombre(b["poids_objets"])))
        if b["sans_valeur"]:
            print(tr("cli.implantation.poids.sans_valeur", liste=", ".join(b["sans_valeur"])))
        if args.detail:
            for a in b["appareils"]:
                print(tr("cli.implantation.poids.ligne", nom=a["repere"], article=a["article"], quantite=Nombre(a["quantite"]),
                         poids=Nombre(a["poids"])))
            for o in b["objets"]:
                print(tr("cli.implantation.poids.ligne", nom=o["designation"], article=o["article"], quantite=1,
                         poids=Nombre(o["poids"])))
    return 0


@_ecrire
def cmd_implantation_thermique(session, args) -> int:
    """Conception thermique : réglages du champ (armoire du lieu de montage), facteurs de simultanéité des appareils,
    puis bilan de chaque champ (puissance dissipée, échauffement, refroidissement à prévoir)."""
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_implantation import INCHANGE
    from tableau.db.depot_projets import appareil_par_repere
    from tableau.db.depot_thermique import NOMS_INSTALLATION, bilans, regler_simultaneite, regler_thermique

    p = _projet(session, args)
    reglages = {k: getattr(args, k) for k in ("installation", "t_ext", "t_int_max", "simultaneite")}
    if any(v is not None for v in reglages.values()):
        champs = [b for b in bilans(session, p) if args.lieu is None or (b["lieu"] or "").lstrip("+") == args.lieu.lstrip("+")]
        if len(champs) != 1 or champs[0]["armoire_id"] is None:
            raise ErreurDepot(msg("refus.thermique.champ", lieu=args.lieu or "", n=len(champs)))
        import uuid

        from tableau.db.schemas import ObjetImplantation

        armoire = session.get(ObjetImplantation, uuid.UUID(champs[0]["armoire_id"]))
        regler_thermique(session, armoire, **{k: INCHANGE if v is None else v for k, v in reglages.items()})
    for x in args.appareil or ():
        repere, _, valeur = x.partition("=")
        regler_simultaneite(session, appareil_par_repere(p, repere.strip()), valeur)
    for b in bilans(session, p):
        if args.lieu is not None and (b["lieu"] or "").lstrip("+") != args.lieu.lstrip("+"):
            continue
        dims = " × ".join(str(Nombre(v)) for v in (b["largeur"], b["hauteur"], b["profondeur"]) if v is not None)
        print(tr("cli.implantation.thermique.champ", lieu=b["lieu"] or "—", armoire=b["armoire"] or "—", dimensions=dims or "—",
                 installation=msg(NOMS_INSTALLATION[b["installation"]]), puissance=Nombre(b["puissance"]),
                 n=len(b["appareils"])))
        if b["t_int"] is not None:
            print(tr("cli.implantation.thermique.echauffement", surface=Nombre(b["surface"]), echauffement=Nombre(b["echauffement"]),
                     t_ext=Nombre(b["t_ext"]), t_int=Nombre(b["t_int"]), t_int_max=Nombre(b["t_int_max"]),
                     refroidissement=Nombre(b["refroidissement"])))
        else:
            print(tr("cli.implantation.thermique.sans_dimensions"))
        if b["sans_valeur"]:
            print(tr("cli.implantation.thermique.sans_valeur", liste=", ".join(b["sans_valeur"])))
        if b["point_chaud"]:  # densité de puissance (« Verlustleistungsdichte ») : le point chaud
            print(tr("cli.implantation.thermique.densite", repere=b["point_chaud"], densite=Nombre(b["densite_max"])))
        if (rep := b["repartition"]) is not None:  # répartition haut / bas des pertes
            print(tr("cli.implantation.thermique.repartition", haut=Nombre(rep["haut"]), bas=Nombre(rep["bas"]),
                     centre=Nombre(rep["centre"])))
        if args.detail:
            for a in b["appareils"]:
                print(tr("cli.implantation.thermique.appareil", repere=a["repere"], article=a["article"], p=Nombre(a["p_unitaire"]),
                         quantite=Nombre(a["quantite"]), facteur=Nombre(a["facteur"]), puissance=Nombre(a["puissance"])))
    return 0


@_ecrire
def cmd_implantation_passage(session, args) -> int:
    """Passage de câblage (Verdrahtungsdurchbruch) : profondeurs, capacité, longueur supplémentaire."""
    from tableau.db.depot_implantation import INCHANGE, REGLAGES_PASSAGE, Z_ARRIERE, Z_CHEMIN, objet_par_designation, regler_passage

    p, _pg = _page_implantation(session, args)
    o = objet_par_designation(session, p, args.designation)
    regler_passage(session, o, **{k: INCHANGE if getattr(args, k) is None else getattr(args, k) for k in REGLAGES_PASSAGE})
    pr = o.proprietes or {}
    print(tr("cli.implantation.passage.passage", designation=o.designation, largeur=Nombre(o.largeur), hauteur=Nombre(o.hauteur),
             z=Nombre(pr.get("z", Z_CHEMIN)), z2=Nombre(pr.get("z2", -Z_ARRIERE)),
             capacite=Nombre(pr.get("capacite") or round(o.largeur * o.hauteur, 1)))
          + (tr("cli.implantation.passage.longueur", longueur=Nombre(pr["longueur_supplementaire"]))
             if pr.get("longueur_supplementaire") is not None else ""))
    return 0


@_ecrire
def cmd_implantation_plage(session, args) -> int:
    """Plage de routage (Verlegebereich) : profondeur du pavé, de `z` à `z2`."""
    from tableau.db.depot_implantation import INCHANGE, REGLAGES_PLAGE, objet_par_designation, profondeurs_plage, regler_plage

    p, _pg = _page_implantation(session, args)
    o = objet_par_designation(session, p, args.designation)
    regler_plage(session, o, **{k: INCHANGE if getattr(args, k) is None else getattr(args, k) for k in REGLAGES_PLAGE})
    z, z2 = profondeurs_plage(o.proprietes)
    print(tr("cli.implantation.plage.plage", designation=o.designation, largeur=Nombre(o.largeur), hauteur=Nombre(o.hauteur),
             z=Nombre(z), z2=Nombre(z2)))
    return 0


def _ligne_jeu_barres(session, o) -> str:
    from tableau.db import depot_barres as dba

    d = dba.decrire_jeu_barres(o)
    return (tr("cli.implantation.jeu_barres.jeu", designation=o.designation, poles=d["poles"], entraxe=Nombre(d["entraxe"]),
               hauteur=Nombre(d["barre_hauteur"]), epaisseur=Nombre(d["barre_epaisseur"]), longueur=Nombre(o.longueur),
               supports=d["supports"])
            + (tr("cli.implantation.jeu_barres.barre", article=o.article.cle) if o.article is not None else "")
            + (tr("cli.implantation.jeu_barres.support", article=d["article_support"]) if d["article_support"] else "")
            + (tr("cli.implantation.jeu_barres.pertes", courant=Nombre(d["courant"]), puissance=Nombre(d["pertes"]))
               if d["pertes"] is not None else ""))


@_ecrire
def cmd_implantation_jeu_barres(session, args) -> int:
    """Jeu de barres (Sammelschienensystem) : pôles, entraxe, barre, supports, article des supports, courant d'emploi."""
    from tableau.db import depot_barres as dba
    from tableau.db.depot_implantation import INCHANGE, objet_par_designation

    p, _pg = _page_implantation(session, args)
    o = dba.verifier_jeu(objet_par_designation(session, p, args.designation))
    valeurs = {k: getattr(args, k) for k in dba.REGLAGES_JEU if getattr(args, k) is not None}
    if valeurs:
        dba.regler_jeu_barres(session, o, **{k: valeurs.get(k, INCHANGE) for k in dba.REGLAGES_JEU})
    print(_ligne_jeu_barres(session, o))
    return 0


@_ecrire
def cmd_implantation_adaptateur(session, args) -> int:
    """Adaptateur de jeu de barres d'un appareil posé sur des barres (sans article : l'adaptateur est retiré)."""
    from tableau.db.depot_barres import regler_adaptateur
    from tableau.db.depot_implantation import nom_occupant

    p, pg = _page_implantation(session, args)
    for q in _cible_implantation(session, p, pg, args.repere):
        regler_adaptateur(session, q, args.article)
        print(tr("cli.implantation.adaptateur.pose", nom=nom_occupant(q), article=q.adaptateur.cle) if q.adaptateur is not None
              else tr("cli.implantation.adaptateur.aucun", nom=nom_occupant(q)))
    return 0


def _texte_poles(q) -> str:
    """« , pôles L2-L3 » d'un appareil posé sur un jeu de barres (« (défaut) » sans choix)."""
    from tableau.db.depot_barres import decrire_poles

    d = decrire_poles(q)
    if d["poles_pris"] is None:
        return ""
    return tr("cli.implantation.poles", poles=d["poles_pris"]) + ("" if d["poles_barres"] else tr("cli.implantation.poles.defaut"))


@_ecrire
def cmd_implantation_poles(session, args) -> int:
    """Pôles du jeu de barres pris par un appareil posé dessus (absents : par défaut)."""
    from tableau.db.depot_barres import regler_poles
    from tableau.db.depot_implantation import nom_occupant

    p, pg = _page_implantation(session, args)
    for q in _cible_implantation(session, p, pg, args.repere):
        regler_poles(session, q, args.poles or "")
        print(nom_occupant(q) + (_texte_poles(q) or tr("cli.implantation.poles.hors_jeu")))
    return 0


def _ligne_fourniture(x) -> str:
    return (tr("cli.fourniture.ligne", article=x["article"], quantite=Nombre(x["quantite"]), unite=f" {x['unite']}" if x["unite"] else "",
               structure=f"  {x['structure']}" if x["structure"] else "", designation=x["designation"] or "",
               remarque=f"  ({x['remarque']})" if x["remarque"] else "")
            + (tr("cli.nomenclature.abandonne", remplacant=x["remplacant"] or "—") if x["abandonne"] else "")).rstrip()


@_ecrire
def cmd_fourniture_ajouter(session, args) -> int:
    """Ajoute au projet des articles sans appareil (« Projektartikel hinzufügen » d'EPLAN)."""
    from tableau.db import depot_fournitures as dfo

    p = _projet(session, args)
    for f in dfo.ajouter_fournitures(session, p, [{"article": a, "quantite": args.quantite} for a in args.articles],
                                     args.structure, args.remarque):
        print(_ligne_fourniture(dfo.decrire(f)))
    return 0


@_ecrire
def cmd_fourniture_lister(session, args) -> int:
    from tableau.db import depot_fournitures as dfo

    fournitures = dfo.lire_fournitures(session, _projet(session, args))
    if not fournitures:
        print(tr("cli.fourniture.aucune"))
    for x in fournitures:
        print(_ligne_fourniture(x))
    return 0


@_ecrire
def cmd_fourniture_modifier(session, args) -> int:
    from tableau.db import depot_fournitures as dfo

    f = dfo.fourniture_par_article(session, _projet(session, args), args.article, args.dans)
    dfo.modifier_fourniture(session, f, *(dfo.INCHANGE if v is None else v
                                          for v in (args.nouvel_article, args.quantite, args.structure, args.remarque)))
    print(_ligne_fourniture(dfo.decrire(f)))
    return 0


@_ecrire
def cmd_fourniture_supprimer(session, args) -> int:
    from tableau.db import depot_fournitures as dfo

    f = dfo.fourniture_par_article(session, _projet(session, args), args.article, args.dans)
    cle = f.article.cle + (f" {f.structure}" if f.structure else "")
    dfo.supprimer_fourniture(session, f)
    print(tr("cli.fourniture.supprimee", article=cle))
    return 0


def _ligne_barre_phase(x) -> str:
    return (tr("cli.barre_phase.ligne", designation=x["designation"], n=len(x["connexions"]), appareils=", ".join(x["appareils"]))
            + (tr("cli.barre_phase.article", article=x["article"], quantite=Nombre(x["quantite"])) if x["article"] else ""))


def _appareils_barre(projet, reperes) -> list:
    from tableau.db.depot_projets import appareil_par_repere

    return [appareil_par_repere(projet, r) for r in reperes or []]


@_ecrire
def cmd_barre_phase_creer(session, args) -> int:
    """Convertit des connexions du schéma en une liaison par barre de phase (Phasenschienenverbindung)."""
    from tableau.db import depot_barres as dba

    p = _projet(session, args)
    b = dba.creer_barre_phase(session, p, _appareils_barre(p, args.reperes), args.connexion or None, args.article,
                              args.designation, args.quantite if args.quantite is not None else 1)
    print(_ligne_barre_phase(next(x for x in dba.lire_barres(session, p) if x["id"] == str(b.id))))
    return 0


@_ecrire
def cmd_barre_phase_lister(session, args) -> int:
    from tableau.db import depot_barres as dba

    barres = dba.lire_barres(session, _projet(session, args))
    if not barres:
        print(tr("cli.barre_phase.aucune"))
    for x in barres:
        print(_ligne_barre_phase(x))
        for c in x["connexions"]:
            print(f"  {c['de']} — {c['vers']}  {c['potentiel'] or ''}".rstrip())
    return 0


@_ecrire
def cmd_barre_phase_modifier(session, args) -> int:
    from tableau.db import depot_barres as dba
    from tableau.db.depot_implantation import INCHANGE

    p = _projet(session, args)
    b = dba.barre_par_designation(session, p, args.nom)
    dba.modifier_barre_phase(session, b, *(INCHANGE if getattr(args, k) is None else getattr(args, k)
                                           for k in ("article", "designation", "quantite")),
                             ajouter=_appareils_barre(p, args.ajouter), retirer=_appareils_barre(p, args.retirer))
    print(_ligne_barre_phase(next(x for x in dba.lire_barres(session, p) if x["id"] == str(b.id))))
    return 0


@_ecrire
def cmd_barre_phase_supprimer(session, args) -> int:
    from tableau.db import depot_barres as dba

    b = dba.barre_par_designation(session, _projet(session, args), args.nom)
    designation = b.designation
    dba.supprimer_barre_phase(session, b)
    print(tr("cli.barre_phase.supprimee", designation=designation))
    return 0


@_ecrire
def cmd_implantation_trace(session, args) -> int:
    """Tracé imposé d'une connexion ou d'un câble (Verlegestreckenvorgabe d'EPLAN) ; sans clé : les tracés du lieu."""
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_routage import effacer_trace, imposer_trace, lire_traces

    _, pg = _page_implantation(session, args)
    if args.cle:
        if args.retirer:
            if not effacer_trace(session, pg, args.cle):
                raise ErreurDepot(msg("refus.routage.trace.cle", cle=args.cle))
        else:
            imposer_trace(session, pg, args.cle, args.par, args.figer, args.points, args.aligne_depart,
                          args.aligne_arrivee)
    traces = lire_traces(session, pg)
    if not traces:
        print(tr("cli.implantation.trace.aucun"))
    for t in traces:
        if t["dessine"]:  # tracé dessiné : ses points de passage, avec le porteur où chacun est accroché
            courbes = t.get("courbes") or [None] * len(t["points"])
            print(f"  {t['cle']}{deux_points()}{tr('cli.implantation.trace.dessine')}" + ";".join(
                ",".join(f"{c:g}" for c in p) + (f"@{n}" if n else "")
                + (f"~{k['tension']:g}" + (f",{k['angle']:g}" if k["angle"] else "") if k else "")
                + ("^" + ",".join(f"{c:g}" for c in k["aligne"]) if k and k.get("aligne") else "")
                for p, n, k in zip(t["points"], t["porteurs"] or [None] * len(t["points"]), courbes, strict=False)))
            for nom, cle in (("aligne_depart", "cli.implantation.trace.aligne_depart"),
                             ("aligne_arrivee", "cli.implantation.trace.aligne_arrivee")):
                if t.get(nom):
                    print(tr(cle, direction=",".join(f"{c:g}" for c in t[nom])))
            continue
        print(f"  {t['cle']}{deux_points()}"
              + (tr("cli.implantation.trace.fige", porteurs=";".join(t["porteurs"] or [])) if t["fige"]
                 else tr("cli.implantation.trace.par", passages=";".join(t["passages"])))
              + (tr("cli.implantation.trace.puis_par", passages=";".join(t["passages"])) if t["fige"] and t["passages"] else ""))
    if args.cle:
        print(tr("cli.implantation.trace.relancer"))
    return 0


@_ecrire
def cmd_implantation_chemin(session, args) -> int:
    from tableau.db.depot_implantation import INCHANGE, Z_CHEMIN, objet_par_designation, regler_chemin

    p, _pg = _page_implantation(session, args)
    o = objet_par_designation(session, p, args.designation)
    regler_chemin(session, o, *(INCHANGE if getattr(args, k) is None else getattr(args, k) for k in ("z", "z2", "section_utile")))
    pr = o.proprietes or {}
    print(tr("cli.implantation.chemin.chemin", designation=o.designation, z=Nombre(pr.get("z", Z_CHEMIN)),
             z2=Nombre(pr.get("z2", pr.get("z", Z_CHEMIN))))
          + (tr("cli.implantation.chemin.section", section=Nombre(pr["section_utile"])) if pr.get("section_utile") else ""))
    return 0


# --- topologie entre armoires (module Topology d'EPLAN) ---------------------------------------------------------------


@_ecrire
def cmd_topologie_point(session, args) -> int:
    from tableau.db import depot_topologie as dt

    _, pg = _page_implantation(session, args)
    o = dt.ajouter_point(session, pg, args.x, args.y, args.designation, args.structure, args.longueur)
    print(tr("cli.topologie.point", designation=o.designation, x=Nombre(o.x), y=Nombre(o.y))
          + (tr("cli.topologie.represente", structure=o.structure.texte) if o.structure is not None else ""))
    return 0


@_ecrire
def cmd_topologie_cible(session, args) -> int:
    from tableau.db import depot_topologie as dt

    _, pg = _page_implantation(session, args)
    o = dt.ajouter_cible(session, pg, args.appareil, args.x, args.y)
    print(tr("cli.topologie.cible", repere=dt.nom(o), x=Nombre(o.x), y=Nombre(o.y)))
    return 0


def _ligne_chemin(o) -> str:
    from tableau.db import depot_topologie as dt

    d = dt.decrire(o)
    return (tr("cli.topologie.chemin", designation=o.designation, de=d["de"] or tr("cli.topologie.libre"),
               vers=d["vers"] or tr("cli.topologie.libre"), longueur=Nombre(d["longueur_routage"]))
            + (tr("cli.topologie.saisie") if o.longueur is not None else "")
            + (f" [{d['type_chemin']}]" if d["type_chemin"] else "")
            + (tr("cli.topologie.section", section=Nombre(d["section"])) if d["section"] else ""))


@_ecrire
def cmd_topologie_chemin(session, args) -> int:
    from tableau.db import depot_topologie as dt

    _, pg = _page_implantation(session, args)
    o = dt.ajouter_chemin(session, pg, args.points, args.depart, args.arrivee, args.designation, args.longueur,
                          args.type, args.section)
    print(_ligne_chemin(o))
    return 0


@_ecrire
def cmd_topologie_modifier(session, args) -> int:
    from tableau.db import depot_topologie as dt

    o = dt.objet_par_nom(session, _projet(session, args), args.nom)
    champs = {k: getattr(args, a) for k, a in (("designation", "designation"), ("longueur", "longueur"), ("type_chemin", "type"),
                                               ("section", "section"), ("structure", "structure"), ("points", "points"))
              if getattr(args, a) is not None}
    if champs:
        dt.modifier(session, o, **champs)
    if args.x is not None or args.y is not None:
        dt.deplacer(session, o, o.x if args.x is None else args.x, o.y if args.y is None else args.y)
    if o.type == "chemin":
        print(_ligne_chemin(o))
    else:
        print(tr("cli.topologie.modifie", nom=dt.nom(o), x=Nombre(o.x), y=Nombre(o.y))
              + (tr("cli.topologie.represente", structure=o.structure.texte) if o.structure is not None else "")
              + (tr("cli.topologie.longueur_point", longueur=Nombre(o.longueur)) if o.longueur is not None else ""))
    return 0


@_ecrire
def cmd_topologie_supprimer(session, args) -> int:
    from tableau.db import depot_topologie as dt

    o = dt.objet_par_nom(session, _projet(session, args), args.nom)
    nom = dt.nom(o)
    dt.supprimer(session, o)
    print(tr("cli.topologie.supprime", nom=nom))
    return 0


def _statut_topologie(x) -> str:
    if x["statut"] == "sans_bout":
        return tr("cli.topologie.router.sans_bout", manque=x.get("manque") or "?")
    if x["statut"] == "sans_chemin":
        return tr("cli.topologie.router.sans_chemin", de=x["bout_de"], vers=x["bout_vers"])
    return f"{x['longueur']} mm  {' '.join(x['chemin'])}" + (f"  [{x['types_chemin']}]" if x["types_chemin"] else "")


@_ecrire
def cmd_topologie_router(session, args) -> int:
    """Commande Router de la topologie (ou, avec `--etat`, le réseau et le routage mémorisé sans rien écrire)."""
    from tableau.cli import _afficher
    from tableau.db import depot_topologie as dt

    p = _projet(session, args)
    if not args.etat:
        dt.router(session, p)
    r = dt.lire(session, p)
    print(tr("cli.topologie.router.entete", etat=tr(f"cli.implantation.router.etat.{r['etat']}") if r["etat"] != "perime"
             else tr("cli.topologie.router.perime"))
          + (tr("cli.topologie.router.bilan", routes=r["routes"], non_routes=r["non_routes"], m=r["longueur_totale"] / 1000)
             if r["etat"] != "absent" else ""))
    for pg in r["pages"]:
        print(tr("cli.topologie.router.page", page=pg["nom"], echelle=Nombre(pg["echelle"])))
        for o in pg["objets"]:
            if o["type"] == "chemin":
                print("    " + o["designation"] + deux_points() + f"{o['de'] or '?'} → {o['vers'] or '?'}  {Nombre(o['longueur_routage'])} m"
                      + (f"  [{o['type_chemin']}]" if o["type_chemin"] else ""))
            else:
                print("    " + o["nom"] + (f" ({o['structure']})" if o.get("structure") else ""))
    for x in r["connexions"]:
        print(f"  {x['de']} → {x['vers']}  " + _statut_topologie(x))
    for x in r["cables"]:
        print(tr("cli.topologie.router.cable", repere=x["repere"], n=x["conducteurs"]) + _statut_topologie(x)
              + (f"  [{tr('cli.implantation.router.longueur.' + x['longueur_proposee'])}]" if x.get("longueur_proposee") else ""))
    for x in r["remplissage"]:
        if x["connexions"] or x["cables"]:
            print(tr("cli.topologie.router.remplissage", designation=x["designation"], connexions=x["connexions"], cables=x["cables"],
                     occupee=Nombre(x["section_occupee"]))
                  + (tr("cli.topologie.router.taux", utile=Nombre(x["section"]), taux=Nombre(x["taux"])) if x["taux"] is not None else ""))
    _afficher([*dt.controler_reseau(session, p), *dt.controler_routage(session, p)])
    return 0


def _router_ecrit(args) -> bool:
    """`implantation router --etat` ne fait que lire : ni `--acteur` ni droit d'écriture, rien n'est écrit."""
    return not args.etat


@_ecrire
def cmd_implantation_decoupe(session, args) -> int:
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_implantation import INCHANGE, forme_decoupe, objet_par_designation, regler_decoupe

    if args.forme is None and args.points is None:
        raise ErreurDepot(msg("refus.cli_projets.cmd_implantation_decoupe"))
    p, _pg = _page_implantation(session, args)
    o = objet_par_designation(session, p, args.designation)
    regler_decoupe(session, o, args.forme or INCHANGE, INCHANGE if args.points is None else args.points)
    forme = forme_decoupe(o)
    cote = (tr("cli.implantation.decoupe.ronde", d=Nombre(o.largeur)) if forme == "ronde"
            else tr("cli.implantation.decoupe.rectangle", l=Nombre(o.largeur), h=Nombre(o.hauteur)))
    sommets = tr("cli.implantation.decoupe.sommets", n=len(o.proprietes["points"])) if forme == "contour" else ""
    formes = {"ronde": msg("cli.implantation.decoupe.forme.ronde"), "rectangulaire": msg("cli.implantation.decoupe.forme.rectangulaire"),
              "contour": msg("cli.implantation.decoupe.forme.contour")}
    print(tr("cli.implantation.decoupe.decoupe", designation=o.designation, forme=formes.get(forme, forme), cote=cote) + sommets)
    return 0


@_ecrire
def cmd_implantation_usinages(session, args) -> int:
    """Pro Panel, étape 3 : usinages des pièces du lieu de montage de la page ; plan de perçage, DXF, CSV (lecture)."""
    from pathlib import Path

    from tableau.cli import _afficher
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_usinage import calculer, controles
    from tableau.exports.usinage import exporter_csv, exporter_dxf, exporter_zip, nom_fichier, plan_svg

    from tableau.db.depot_usinage import pour_machine

    _, pg = _page_implantation(session, args)
    u = pour_machine(calculer(session, pg), args.machine)
    pieces = [u.piece(args.piece)] if args.piece else u.pieces
    for pc in pieces:
        print(tr("cli.implantation.usinages.piece", code=pc.code, nom=pc.nom().texte(), largeur=Nombre(pc.largeur),
                 hauteur=Nombre(pc.hauteur), n=len(pc.usinages)))
        for x in pc.usinages:
            prof = tr("cli.implantation.usinages.profondeur", p=Nombre(x.profondeur)) if x.profondeur else ""
            remplace = ""
            if x.remplace and x.remplace.get("motif") == "zone":
                remplace = tr("cli.implantation.usinages.remplacement_zone", zone=x.remplace["zone"])
            elif x.remplace:
                remplace = tr("cli.implantation.usinages.remplace", machine=x.remplace["machine"], type=x.remplace["type"],
                              cote=x.remplace["cote"],
                              programme=msg("cli.implantation.usinages.programme", programme=x.programme) if x.programme else "")
            print(f"  {x.numero:>3}  {x.type:<22} x {x.x:>8g}  y {x.y:>8g}  {x.cote():<12}{prof}  {x.source}"
                  + (tr("cli.implantation.usinages.passage") if x.passage else "") + remplace)
        for z in pc.zones:
            print(tr("cli.implantation.usinages.zone", zone=z.nom or z.source, x0=Nombre(z.x0), y0=Nombre(z.y0), x1=Nombre(z.x1),
                     y1=Nombre(z.y1)) + (f" ({z.source})" if z.nom else ""))
    for x in u.orphelins:
        print(tr("cli.implantation.usinages.orphelin", type=x.type, source=x.source))

    def ecrire(chemin: Path, contenu: bytes | str) -> None:
        donnees = contenu.encode() if isinstance(contenu, str) else contenu
        chemin.write_bytes(donnees)
        print(tr("cli.ecrit_octets", fichier=chemin, octets=len(donnees)))

    if args.dxf:
        cible = Path(args.dxf)
        if args.piece and not cible.is_dir():
            ecrire(cible, exporter_dxf(u, args.piece))
        else:
            cible.mkdir(parents=True, exist_ok=True)
            for pc in pieces:
                ecrire(cible / nom_fichier(u, pc, "dxf"), exporter_dxf(u, pc.code))
    if args.csv:
        ecrire(Path(args.csv), exporter_csv(u, args.piece))
    if args.svg:
        if not args.piece:
            raise ErreurDepot(msg("refus.cli_projets.cmd_implantation_usinages"))
        ecrire(Path(args.svg), plan_svg(u, args.piece))
    if args.zip:
        ecrire(Path(args.zip), exporter_zip(u))
    if args.pdf:
        from tableau.exports.usinage import gabarit_pdf

        contenu, n = gabarit_pdf(u, args.piece)
        Path(args.pdf).write_bytes(contenu)
        print(tr("cli.implantation.usinages.pdf", fichier=args.pdf, n=n, octets=len(contenu)))
    constats = controles(u)
    if args.nc:  # Pro Panel, suite : fichier(s) au format de la machine (post-processeur du standard)
        from tableau.exports.machines import exporter

        if not args.machine:
            raise ErreurDepot(msg("refus.cli_projets.nc_machine"))
        x = exporter(calculer(session, pg), args.machine, args.piece)
        cible = Path(args.nc)
        if cible.is_dir():
            for nom, contenu in x.fichiers.items():
                ecrire(cible / nom, contenu)
        else:
            ecrire(cible, x.contenu)
        constats += x.constats
    _afficher(constats)
    return 0


@_ecrire
def cmd_implantation_fils_machine(session, args) -> int:
    """Confection des fils : fichier des fils routés pour une machine de fils du standard (lecture)."""
    from pathlib import Path

    from tableau.cli import _afficher
    from tableau.exports.confection import exporter_fils, resume_fils

    p = _projet(session, args)
    if not args.machine:
        machines = resume_fils(p)
        for m in machines:
            print(tr("cli.confection.machine", nom=m["nom"], libelle=m["libelle"], extension=m["extension"],
                     lmin=m["longueur_min"], lmax=m["longueur_max"], smin=m["section_min"], smax=m["section_max"]))
        if not machines:
            print(tr("cli.confection.aucune"))
        return 0
    x = exporter_fils(session, p, args.machine, args.structure)
    chemin = Path(args.sortie or ".")
    if chemin.is_dir():
        chemin = chemin / x.nom
    chemin.write_bytes(x.contenu)
    print(tr("cli.confection.ecrit", machine=args.machine, fichier=chemin, n=x.lignes, octets=len(x.contenu)))
    _afficher(x.constats)
    return 0


@_ecrire
def cmd_implantation_router(session, args) -> int:
    """Pro Panel, étape 2 : routage des fils du lieu de montage de la page (ou son état mémorisé)."""
    from tableau.cli import _afficher
    from tableau.db.depot_routage import lire, router

    _, pg = _page_implantation(session, args)
    if not args.etat:
        router(session, pg, reserve=args.reserve, distance_max=args.distance_max,
               longueur_supplementaire=args.longueur_supplementaire, longueur_passage=args.longueur_passage,
               rayon_facteur=args.rayon_facteur, courbure_longueur=args.courbure_longueur,
               diagonale_section=args.diagonale_section, trace_plage=args.trace_plage)
    r = lire(session, pg)
    etats = {"absent": msg("cli.implantation.router.etat.absent"), "a_jour": msg("cli.implantation.router.etat.a_jour"),
             "perime": msg("cli.implantation.router.etat.perime")}
    print(tr("cli.implantation.router.entete", lieu=r["lieu"] or pg.numero, etat=etats[r["etat"]]) + (
        tr("cli.implantation.router.bilan", routes=r["routes"], non_routables=r["non_routables"],
           m=r["longueur_totale"] / 1000) if r["etat"] != "absent" else ""))
    statuts = {"route": msg("cli.implantation.router.statut.route"), "non_place": msg("cli.implantation.router.statut.non_place"),
               "trop_loin": msg("cli.implantation.router.statut.trop_loin"), "sans_chemin": msg("cli.implantation.router.statut.sans_chemin"),
               "trace_impossible": msg("cli.implantation.router.statut.trace_impossible")}
    for f in r["liste"]:
        longueur = f"{f['longueur']} mm" if f["longueur"] is not None else "-"
        print(f"  {f['de']} → {f['vers']}  {f['couleur'] or '-'} {f['section'] or '-'} mm²  {longueur:>8}  "
              + (f["chemin"] or traduit(statuts.get(f["statut"], f["statut"]))) + _suite_fil(f))
    proposition = {"ecrite": msg("cli.implantation.router.longueur.ecrite"), "inchangee": msg("cli.implantation.router.longueur.inchangee"),
                   "saisie": msg("cli.implantation.router.longueur.saisie"), "verrouille": msg("cli.implantation.router.longueur.verrouille"),
                   "partiel": msg("cli.implantation.router.longueur.partiel")}
    for c in r["liste_cables"]:  # câbles routés en entier (faisceau), Pro Panel finitions
        longueur = f"{c['longueur']} mm" if c["longueur"] is not None else "-"
        print(tr("cli.implantation.router.cable", repere=c["repere"], de=c["de"], vers=c["vers"], diametre=Nombre(c["diametre"]))
              + f"  {longueur:>8}  " + (c["chemin"] or traduit(statuts.get(c["statut"], c["statut"]))) + _suite_fil(c)
              + (f"  [{traduit(proposition[c['longueur_proposee']])}]" if c.get("longueur_proposee") else ""))
    for x in r["remplissage"]:
        if x["taux"] is not None:
            cables = tr("cli.implantation.router.cables", n=x["cables"]) if x.get("cables") else ""
            print(tr("cli.implantation.router.remplissage", designation=x["designation"], fils=x["fils"], cables=cables,
                     section=Nombre(x["section_fils"]), utile=Nombre(x["section_utile"]), taux=Nombre(x["taux"])))
    from tableau.db.depot_routage import controler_routage

    _afficher(controler_routage(session, pg.projet))
    return 0


def _suite_fil(f) -> str:
    """Tracé imposé, passages de câblage et rayon de courbure d'un fil ou d'un câble routé (ligne de `router`)."""
    morceaux = []
    if f.get("trace"):
        t = f["trace"]
        morceaux.append(tr("cli.implantation.router.trace.fige") if t["fige"]
                        else tr("cli.implantation.router.trace.dessine", n=len(t["points"]),
                                courbe=msg("cli.implantation.router.trace.courbe") if t.get("courbes") else "") if t.get("dessine")
                        else tr("cli.implantation.router.trace.impose", passages=";".join(t["passages"])))
    if f.get("passages"):
        morceaux.append(tr("cli.implantation.router.passages", liste=", ".join(f["passages"]), mm=Nombre(f["longueur_passages"])))
    if f.get("plages"):
        morceaux.append(tr("cli.implantation.router.plages", liste=", ".join(f["plages"])))
    if f.get("raccordement") == "diagonal":
        morceaux.append(tr("cli.implantation.router.diagonale"))
    if f.get("rayon_courbure"):
        morceaux.append(tr("cli.implantation.router.rayon", r=Nombre(f["rayon_courbure"]), coudes=f["coudes"])
                        + (f", −{traduit(msg('cli.mm', mm=Nombre(f['raccourci_courbure'])))}" if f.get("raccourci_courbure") else "")
                        + (tr("cli.implantation.router.trop_serre", liste=", ".join(f["courbure_serree"])) if f.get("courbure_serree") else ""))
    if f.get("courbes"):  # tracé dessiné courbé : rayon de la courbe à chaque point courbé (et aux raccordements)
        n = len((f.get("trace") or {}).get("points") or [])
        nom = {0: tr("cli.implantation.router.depart"), n + 1: tr("cli.implantation.router.arrivee")}
        morceaux.append(tr("cli.implantation.router.courbes", liste=", ".join(
            f"{nom.get(c['point'], 'P' + str(c['point']))} r {traduit(msg('cli.mm', mm=Nombre(c['rayon'])))}" for c in f["courbes"])))
    return f"  [{tr('cli.point_virgule').join(morceaux)}]" if morceaux else ""


def _accessoires_proposes(session, cibles, poser: bool, articles=None) -> None:
    """Accessoires de rail proposés par la liste d'accessoires des articles : posés (`poser`) ou affichés."""
    from tableau.db.depot_implantation import NOMS, poser_propositions, propositions

    for c in cibles:
        if poser:
            for a in poser_propositions(session, c, articles):
                epaisseur = a.largeur if a.rail.horizontal else a.hauteur
                print("  " + tr("cli.implantation.accessoire.pose", nom=_nom_type(a.type), designation=a.designation,
                                rail=a.rail.designation, x=Nombre(a.x), y=Nombre(a.y), epaisseur=Nombre(epaisseur))
                      + tr("cli.implantation.accessoires.source", article=a.article.cle,
                           source=a.source_objet.designation if a.source_objet else a.source_fonction.repere))
            continue
        for p in propositions(session, c):
            print(tr("cli.implantation.accessoires.propose", quantite=p["quantite"], nom=_nom_type(p.get("type"), p["nom"]),
                     article=p["article"], rail=p["rail"], source=p["source"]))


def _nom_type(type_, defaut=None):
    """Nom d'un type d'objet d'implantation dans la langue d'affichage (`NOMS` du noyau, en français)."""
    from tableau.db.depot_implantation import NOMS

    return tr(f"implantation.type.{type_}") if type_ in NOMS else (defaut or type_)


def _cible_implantation(session, projet, page, texte: str):
    """Objet d'implantation (`R1`) ou placements de l'appareil ou de la fonction (`-K1`, `-X1:3`) sur la page."""
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_implantation import fonction_par_repere, objet_par_designation
    from tableau.db.projets import Appareil

    if "-" not in texte:
        return [objet_par_designation(session, projet, texte)]
    cible = fonction_par_repere(projet, texte)
    fonctions = cible.fonctions if isinstance(cible, Appareil) else [cible]
    poses = [q for f in fonctions for q in f.implantations if q.page_id == page.id]
    if not poses:
        raise ErreurDepot(msg("refus.cli_projets.cible_implantation", texte=texte, numero=page.numero))
    return poses


@_ecrire
def cmd_implantation_placer(session, args) -> int:
    from tableau.db.depot_implantation import fonction_par_repere, objet_par_designation, placer_appareil

    from tableau.db.depot_implantation import nom_unite

    p, pg = _page_implantation(session, args)
    rail = objet_par_designation(session, p, args.rail) if args.rail else None
    poses = placer_appareil(session, pg, fonction_par_repere(p, args.repere), args.x, args.y, rail, args.rotation or 0, args.article,
                            args.largeur, args.hauteur)
    if args.adaptateur or args.poles:  # posé sur un jeu de barres par un adaptateur, sur les pôles choisis
        from tableau.db.depot_barres import regler_adaptateur, regler_poles

        for q in poses:
            if args.adaptateur:
                regler_adaptateur(session, q, args.adaptateur)
            if args.poles:
                regler_poles(session, q, args.poles)
    for q in poses:
        print(tr("cli.implantation.placer.place", nom=nom_unite(q.fonction, q.rang_article or 0), x=Nombre(q.x), y=Nombre(q.y),
                 largeur=Nombre(q.largeur), hauteur=Nombre(q.hauteur))
              + (tr("cli.implantation.placer.tourne", rotation=q.rotation) if q.rotation else "")
              + (tr("cli.implantation.sur_barres" if q.rail.type == "jeu_barres" else "cli.implantation.sur_rail",
                    rail=q.rail.designation) if q.rail else "")
              + (tr("cli.implantation.avec_adaptateur", article=q.adaptateur.cle) if q.adaptateur is not None else "")
              + _texte_poles(q))
    _accessoires_proposes(session, poses, args.accessoires)
    return 0


@_ecrire
def cmd_implantation_accessoires(session, args) -> int:
    from tableau.db.depot import ErreurDepot
    from tableau.db.schemas import AccessoireImplantation

    p, pg = _page_implantation(session, args)
    cibles = _cible_implantation(session, p, pg, args.cible)
    if any(isinstance(c, AccessoireImplantation) for c in cibles):
        raise ErreurDepot(msg("refus.cli_projets.cmd_implantation_accessoires", cible=args.cible))
    _accessoires_proposes(session, cibles, args.poser, args.article or None)
    return 0


@_ecrire
def cmd_implantation_tourner(session, args) -> int:
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_implantation import tourner
    from tableau.db.schemas import PlacementImplantation

    p, pg = _page_implantation(session, args)
    for q in _cible_implantation(session, p, pg, args.cible):
        if not isinstance(q, PlacementImplantation):
            raise ErreurDepot(msg("refus.cli_projets.cmd_implantation_tourner", cible=args.cible))
        tourner(session, q, args.rotation)
        print(tr("cli.implantation.tourner.tourne", repere=q.fonction.repere, rotation=q.rotation, largeur=Nombre(q.largeur),
                 hauteur=Nombre(q.hauteur), x=Nombre(q.x), y=Nombre(q.y)))
    return 0


@_ecrire
def cmd_implantation_degagements(session, args) -> int:
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_implantation import COTES, degagements_effectifs, degagements_source, regler_degagements
    from tableau.db.schemas import PlacementImplantation

    p, pg = _page_implantation(session, args)
    valeurs = {k: getattr(args, k) for k in COTES if getattr(args, k) is not None}
    if args.article and valeurs:
        raise ErreurDepot(msg("refus.cli_projets.cmd_implantation_degagements.2"))
    for q in _cible_implantation(session, p, pg, args.cible):
        if not isinstance(q, PlacementImplantation):
            raise ErreurDepot(msg("refus.cli_projets.cmd_implantation_degagements", cible=args.cible))
        if args.article:
            regler_degagements(session, q, None)
        elif valeurs:
            regler_degagements(session, q, valeurs)
        d, e = degagements_source(q), degagements_effectifs(q)
        print(tr("cli.implantation.degagements.ligne", repere=q.fonction.repere,
                 source=tr("cli.implantation.degagements.propres" if q.degagements is not None else "cli.implantation.degagements.article"),
                 **{k: Nombre(d[k]) for k in COTES})
              + (tr("cli.implantation.degagements.tourne", rotation=q.rotation, **{f"{k}2": Nombre(e[k]) for k in COTES})
                 if q.rotation else ""))
    return 0


@_ecrire
def cmd_implantation_accessoire(session, args) -> int:
    from tableau.db.depot_implantation import NOMS, ajouter_accessoire, rail_par_designation

    p = _projet(session, args)
    rail = rail_par_designation(session, p, args.rail)
    a = ajouter_accessoire(session, rail, args.type, args.position, args.article, args.largeur, args.designation)
    epaisseur = a.largeur if rail.horizontal else a.hauteur
    print(tr("cli.implantation.accessoire.pose", nom=_nom_type(a.type, NOMS.get(a.type)), designation=a.designation, rail=rail.designation,
             x=Nombre(a.x), y=Nombre(a.y), epaisseur=Nombre(epaisseur)) + (f" ({a.article.cle})" if a.article else ""))
    return 0


@_ecrire
def cmd_implantation_serrer(session, args) -> int:
    from tableau.db.depot_implantation import nom_occupant, rail_par_designation, serrer

    p = _projet(session, args)
    rail = rail_par_designation(session, p, args.rail)
    bouges = serrer(session, rail, args.vers)
    for q in bouges:
        print(tr("cli.implantation.serrer.ligne", nom=nom_occupant(q), x=Nombre(q.x), y=Nombre(q.y)))
    print(tr("cli.implantation.serrer.bilan", rail=rail.designation, n=len(bouges)))
    return 0


@_ecrire
def cmd_implantation_dimensions(session, args) -> int:
    from tableau.db.depot_implantation import adopter_dimensions, repere_place
    from tableau.db.schemas import PlacementImplantation

    p, pg = _page_implantation(session, args)
    cibles = (_cible_implantation(session, p, pg, args.cible) if args.cible
              else sorted(pg.placements_implantation, key=lambda q: (q.y, q.x)))
    changes = adopter_dimensions(session, [q for q in cibles if isinstance(q, PlacementImplantation)])
    for q in changes:
        print(tr("cli.implantation.dimensions.ligne", repere=repere_place(q), largeur=Nombre(q.largeur), hauteur=Nombre(q.hauteur),
                 x=Nombre(q.x), y=Nombre(q.y)))
    print(tr("cli.implantation.dimensions.bilan", n=len(changes)))
    return 0


@_ecrire
def cmd_implantation_deplacer(session, args) -> int:
    from tableau.db.depot_implantation import deplacer

    p, pg = _page_implantation(session, args)
    for o in _cible_implantation(session, p, pg, args.cible)[:1]:
        deplacer(session, o, args.x, args.y)
        print(tr("cli.implantation.deplacer.en", cible=args.cible, x=Nombre(o.x), y=Nombre(o.y))
              + (tr("cli.implantation.sur_rail", rail=o.rail.designation) if getattr(o, "rail", None) else ""))
    return 0


@_ecrire
def cmd_implantation_retirer(session, args) -> int:
    from tableau.db.depot_implantation import supprimer

    p, pg = _page_implantation(session, args)
    objets = _cible_implantation(session, p, pg, args.cible)
    for o in objets:
        supprimer(session, o)
    print(tr("cli.implantation.retirer.retire", cible=args.cible, page=pg.numero, n=len(objets)))
    return 0


@_ecrire
def cmd_implantation_montrer(session, args) -> int:
    from tableau.cli import _afficher
    from tableau.db.depot_implantation import controler_implantation, lire_page, pages_implantation
    from tableau.db.depot_schemas import page_par_nom

    p = _projet(session, args)
    liste = [page_par_nom(session, p, args.page)] if args.page else pages_implantation(session, p)
    for pg in liste:
        x = lire_page(session, pg)
        vue = tr("cli.implantation.montrer.vue", vue=msg(f"implantation.nom_vue.{x['vue']}")) if x["vue"] != "face" else ""
        print(tr("cli.implantation.montrer.page", page=x["nom"], echelle=x["texte_echelle"], vue=vue,
                 lieu=x["lieu"] or msg("cli.implantation.montrer.tous")))
        noms = {id(o): _nom_type(o["type"], o["nom"]) for o in x["objets"] + x["accessoires"]}
        # Colonne du type à la largeur du plus long (« zone interdite au perçage » débordait).
        large = max([17] + [len(n) for n in noms.values()])
        orientations = {"horizontale": msg("cli.implantation.montrer.horizontale"), "verticale": msg("cli.implantation.montrer.verticale")}
        for o in x["objets"]:
            taille = (f"{traduit(msg('cli.mm', mm=Nombre(o['longueur'])))} {traduit(orientations.get(o['orientation'], o['orientation']))}"
                      if o["longueur"] else tr("cli.mm_lh", l=Nombre(o["largeur"]), h=Nombre(o["hauteur"])))
            occupe = (tr("cli.implantation.montrer.occupe", appareils=o["appareils"], accessoires=o["accessoires"], mm=Nombre(o["occupe"]))
                      if o["type"] == "rail" else "")
            print(f"  {o['designation']:<4} {noms[id(o)]:<{large}} {taille:<24} {o['article'] or '-'}{occupe}")
        for a in x["accessoires"]:
            taille = tr("cli.implantation.montrer.sur_rail", mm=Nombre(a["epaisseur"]), rail=a["rail"])
            print(f"  {a['designation']:<4} {noms[id(a)]:<{large}} {taille:<24} {a['article'] or '-'}")
        for ap in x["appareils"]:
            for f in ap["fonctions"]:
                ici = [q for q in f["placements"] if q["page"] == x["id"]]
                etat = tr("cli.implantation.montrer.place", ou=" ".join(
                    f"({nombre_texte(q['x'])}, {nombre_texte(q['y'])})" + (f" {q['rotation']}°" if q["rotation"] else "")
                    + (f" {q['rail']}" if q["rail"] else "") for q in ici)) if ici \
                    else tr("cli.implantation.montrer.ailleurs", pages=", ".join(q["nom_page"] for q in f["placements"])) if f["placements"] \
                    else tr("cli.implantation.montrer.non_place") if f["largeur"] else tr("cli.implantation.montrer.sans_dimensions")
                taille = f"{nombre_texte(f['largeur'])} × {nombre_texte(f['hauteur'])}" if f["largeur"] else "-"
                repere = f["repere"] + (f" ({f['rang'] + 1})" if f["rang"] else "")
                print(f"  {'✓' if f['placements'] else ' '} {repere:<20} {f['article'] or '-':<18} {taille:<12} {etat}")
    _afficher(controler_implantation(session, p))
    return 0


@_ecrire
def cmd_implantation_exporter_3d(session, args) -> int:
    """Modèle 3D (Pro Panel, étapes 1 et 4) : .glb, .step ou scène JSON ; affiche les contrôles 3D du lieu de montage."""
    import json
    from pathlib import Path

    from tableau.cli import _afficher
    from tableau.db.depot_3d import construire, controles, maillages, scene
    from tableau.exports.gltf import exporter_glb, nom_fichier_glb
    from tableau.exports.step import exporter_step_solides, nom_fichier_step

    _, pg = _page_implantation(session, args)
    sc = scene(session, pg)
    if args.format == "json":
        contenu = json.dumps(sc, ensure_ascii=False, indent=2).encode()
        nom = nom_fichier_glb(pg).removesuffix(".glb") + ".3d.json"
    elif args.format == "step":
        nom = nom_fichier_step(pg)
        contenu, solides = exporter_step_solides(session, sc, nom)
        if solides:
            print(tr("cli.implantation.exporter_3d.solides", n=solides))
    else:
        contenu, nom = exporter_glb(sc, args.porte_ouverte, maillages(session, sc)), nom_fichier_glb(pg)
    sortie = Path(args.sortie or ".")
    chemin = sortie / nom if sortie.is_dir() else sortie
    chemin.write_bytes(contenu)
    a = sc["armoire"]
    armoire = (tr("cli.implantation.exporter_3d.armoire", designation=a["designation"], l=Nombre(a["largeur"]), h=Nombre(a["hauteur"]),
                  p=Nombre(a["profondeur"])) if a else "")
    print(tr("cli.implantation.exporter_3d.ecrit", fichier=chemin, octets=len(contenu), n=len(sc["elements"]), armoire=armoire))
    _afficher([c for c, _ids in controles(construire(session, pg))])
    return 0


@_ecrire
def cmd_page_lister(session, args) -> int:
    from tableau.db.depot_schemas import calculer_schema, nom_page

    p = _projet(session, args)
    sc = calculer_schema(session, p)
    for pg in sc.pages:
        rang, total = sc.rang_page[pg.id]
        detail = tr("cli.page.lister.detail", symboles=len(pg.placements), boites=len(pg.boites_noires),
                    liaisons=len(sc.segments.get(pg.id, [])), dessins=len(pg.objets))
        if pg.type == "garde":
            detail = tr("cli.page.lister.formulaire", formulaire=pg.formulaire or "-")
        print(f"{nom_page(pg):<24} {rang}/{total}  {pg.type:<14} {dans_la_langue(pg.nom)}  " + detail)
    return 0


def _boite_de(session, args):
    from tableau.db.depot_boites_noires import fonction_de
    from tableau.db.depot_projets import appareil_par_repere
    from tableau.db.depot_schemas import page_par_nom

    p = _projet(session, args)
    return page_par_nom(session, p, args.page), fonction_de(appareil_par_repere(p, args.repere), args.fonction)


@_ecrire
def cmd_boite_noire_poser(session, args) -> int:
    from tableau.db.depot_boites_noires import fonction_de, poser_boite_noire
    from tableau.db.depot_schemas import nom_page

    page, f = _boite_de(session, args)
    autres = [fonction_de(f.appareil, nom) for nom in args.avec or []]
    b = poser_boite_noire(session, page, f, args.x, args.y, args.cote, args.pas, args.largeur, args.hauteur, args.point or [],
                          not args.sans_points, type_representation="paire" if args.paire else None, fonctions=autres)
    print(tr("cli.boite_noire.poser.posee", repere=f.repere, nom=f.nom, page=nom_page(page), x=Nombre(b.x), y=Nombre(b.y),
             largeur=Nombre(b.largeur), hauteur=Nombre(b.hauteur),
             points=" ".join(f"{pa.designation}" for pa in b.points) or msg("cli.aucun_point")))
    return 0


@_ecrire
def cmd_boite_noire_point(session, args) -> int:
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_boites_noires import ajouter_point_appareil, fonction_de
    from tableau.db.depot_schemas import rang_designation

    page, f = _boite_de(session, args)
    boites = [b for b in f.boites_noires if b.page_id == page.id]
    if len(boites) != 1:
        raise ErreurDepot(msg("refus.cli_projets.cmd_boite_noire_point", valeur=msg("refus.commun.plusieurs_boites_noires") if boites else msg("refus.commun.aucune_boite_noire"), repere=f.repere, nom=f.nom))
    de = fonction_de(f.appareil, args.de) if args.de else None
    pa = ajouter_point_appareil(session, boites[0], args.designation, args.cote, args.position, fonction=de)
    rang = rang_designation(pa.point)
    print(tr("cli.boite_noire.point.ajoute", point=f"{f.appareil.repere}:{pa.designation}",
             rang=msg("cli.boite_noire.point.rang", rang=rang) if rang > 1 else "",
             fonction=msg("cli.boite_noire.point.fonction", nom=de.nom) if de is not None and de is not f else "",
             cote=pa.cote, position=Nombre(pa.position)))
    return 0


@_ecrire
def cmd_boite_noire_symbole(session, args) -> int:
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_boites_noires import fonction_de, poser_symbole_dans_boite
    from tableau.db.depot_schemas import nom_page

    page, f = _boite_de(session, args)
    boites = [b for b in f.boites_noires if b.page_id == page.id]
    if len(boites) != 1:
        raise ErreurDepot(msg("refus.cli_projets.cmd_boite_noire_symbole", valeur=msg("refus.commun.plusieurs_boites_noires") if boites else msg("refus.commun.aucune_boite_noire"), repere=f.repere, nom=f.nom))
    if args.de_appareil:  # fonction d'un autre appareil : imbriqué dans la boîte (-U1-H1), comme EPLAN
        from tableau.db.depot_projets import appareil_par_repere

        fonction = fonction_de(appareil_par_repere(_projet(session, args), args.de_appareil), args.de)
    else:
        fonction = fonction_de(f.appareil, args.de) if args.de else None
    p = poser_symbole_dans_boite(session, boites[0], args.x, args.y, args.symbole, fonction, args.definition, args.nom,
                                 args.variante)
    print(tr("cli.boite_noire.symbole.pose", repere=p.fonction.repere, nom=p.fonction.nom, symbole=p.symbole.code,
             page=nom_page(page), x=Nombre(p.x), y=Nombre(p.y)))
    return 0


@_ecrire
def cmd_boite_noire_supprimer(session, args) -> int:
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_boites_noires import boites_de_boite, symboles_de_boite
    from tableau.db.depot_schemas import nom_page, supprimer

    page, f = _boite_de(session, args)
    boites = [b for b in f.boites_noires if b.page_id == page.id]
    if len(boites) != 1:
        raise ErreurDepot(msg("refus.cli_projets.cmd_boite_noire_supprimer", valeur=msg("refus.commun.plusieurs_boites_noires") if boites else msg("refus.commun.aucune_boite_noire"), repere=f.repere, nom=f.nom))
    n = 0 if args.sans_contenu else len(symboles_de_boite(boites[0])) + len(boites_de_boite(boites[0]))
    supprimer(session, boites[0], contenu=not args.sans_contenu)
    print(tr("cli.boite_noire.supprimer.supprimee", repere=f.repere, nom=f.nom, page=nom_page(page))
          + (tr("cli.boite_noire.supprimer.contenu", n=n) if n else ""))
    return 0


@_ecrire
def cmd_boite_noire_representation(session, args) -> int:
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_schemas import regler_representation

    page, f = _boite_de(session, args)
    boites = [b for b in f.boites_noires if b.page_id == page.id]
    if len(boites) != 1:
        raise ErreurDepot(msg("refus.cli_projets.cmd_boite_noire_supprimer", valeur=msg("refus.commun.plusieurs_boites_noires") if boites else msg("refus.commun.aucune_boite_noire"), repere=f.repere, nom=f.nom))
    b = boites[0]
    if args.repere_affiche:
        from tableau.db.depot_projets import appareil_par_repere
        from tableau.db.depot_vues_ensemble import rattacher_paire

        if args.type != "paire":
            raise ErreurDepot(msg("refus.cli_projets.cmd_symbole_representation"))
        cible = rattacher_paire(session, b, appareil_par_repere(page.projet, args.repere_affiche), args.fonction_affichee)
        print(tr("cli.boite_noire.representation.paire", repere=cible.repere, nom=cible.nom, n=len(b.points))
              + ("" if f is cible else tr("cli.representation.ne_represente_plus", repere=f.repere, nom=f.nom)))
        return 0
    regler_representation(session, b, args.type)
    print(tr("cli.boite_noire.representation.type", repere=f.repere, nom=f.nom, type=b.type_representation)
          + (tr("cli.representation.principale") if b.principal else ""))
    return 0


@_ecrire
def cmd_symbole_reprendre(session, args) -> int:
    from tableau.db.depot_boites_noires import poser_symbole_sans_repere
    from tableau.db.depot_schemas import nom_page, page_par_nom

    page = page_par_nom(session, _projet(session, args), args.page)
    p = poser_symbole_sans_repere(session, page, args.x, args.y, args.symbole, args.definition, args.nom, args.variante,
                                  args.direction, True if args.boites_seulement else None)
    print(tr("cli.symbole.reprendre.pose", repere=p.fonction.repere, nom=p.fonction.nom, symbole=p.symbole.code, page=nom_page(page),
             x=Nombre(p.x), y=Nombre(p.y)))
    return 0


@_ecrire
def cmd_symbole_variantes(session, args) -> int:
    from sqlalchemy import select

    from tableau.db.bibliotheque import Symbole
    from tableau.db.depot import ErreurDepot, profil_par_code
    from tableau.schemas.geometrie import MIROIR_DE, VARIANTES, variante_derivee

    profil = profil_par_code(session, args.profil)
    requete = select(Symbole).where(Symbole.profil_id == profil.id).order_by(Symbole.code)
    if args.code:
        requete = requete.where(Symbole.code == args.code)
    symboles = list(session.scalars(requete))
    if args.code and not symboles:
        raise ErreurDepot(msg("refus.cli_projets.cmd_symbole_variantes", code=args.code, code2=profil.code))
    for sy in symboles:
        dessins = sorted((sy.dessins or {}).keys())
        print(f"{sy.code:<24} {sy.representation:<12} " + " ".join(sy.admises)
              + (tr("cli.symbole.variantes.dessin", liste=" ".join(dessins)) if dessins else "")
              + (tr("cli.symbole.variantes.image_contacts") if sy.image_contacts else ""))
        if args.code:
            for v in sy.admises:
                rotation, miroir = VARIANTES[v]
                tx, ty = sy.transformation(v)
                print(tr("cli.symbole.variantes.variante", variante=v, rotation=rotation)
                      + (tr("cli.symbole.miroir") if miroir else "")
                      + (tr("cli.symbole.variantes.derivee", de=MIROIR_DE[v])
                         if variante_derivee(v, sy.variantes) and v not in (sy.dessins or {}) else "")
                      + (tr("cli.symbole.variantes.transformation", x=Nombre(tx), y=Nombre(ty)) if (tx, ty) != (0, 0) else ""))
    return 0


def _placement_de(session, args):
    from tableau.db.depot import ErreurDepot

    page, f = _boite_de(session, args)
    poses = [p for p in f.placements if p.page_id == page.id]
    if len(poses) != 1:
        raise ErreurDepot(msg("refus.cli_projets.placement_de", valeur=msg("refus.commun.plusieurs_symboles") if poses else msg("refus.commun.aucun_symbole"), repere=f.repere, nom=f.nom))
    return poses[0]


def _texte_orientation(p) -> str:
    from tableau.schemas.geometrie import variante

    return tr("cli.symbole.orientation", variante=variante(p.rotation, p.miroir), rotation=p.rotation,
              miroir=msg("cli.symbole.miroir") if p.miroir else "")


def _symbole_d_abord(session, args) -> bool:
    """`symbole placer` pose un symbole sans appareil préalable (`depot_pose`) : avec `--article`, sans repère, ou avec un
    repère inconnu ou dont la fonction principale n'est pas de la définition du symbole (le symbole s'ajoute alors à
    l'appareil, comme EPLAN). Sinon, chemin « appareil d'abord » inchangé."""
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_boites_noires import fonction_de
    from tableau.db.depot_projets import appareil_par_repere

    if args.macro or args.fonction:
        return False
    if args.article:
        return True
    if not args.repere:
        if not args.symbole:
            raise ErreurDepot(msg("refus.pose.quoi"))
        return True
    if not args.symbole:
        return False
    try:
        f = fonction_de(appareil_par_repere(_projet(session, args), args.repere), None)
    except ErreurDepot:
        return True
    from tableau.db.depot_pose import symbole_par_code
    from tableau.db.depot_schemas import page_par_nom

    sy = symbole_par_code(session, page_par_nom(session, _projet(session, args), args.page), args.symbole)
    return f.definition_id != sy.definition_id


@_ecrire
def cmd_symbole_placer(session, args) -> int:
    from tableau.db.depot_schemas import nom_page, page_par_nom, placer

    if _symbole_d_abord(session, args):
        from tableau.db.depot_pose import poser_symbole

        page = page_par_nom(session, _projet(session, args), args.page)
        p = poser_symbole(session, page, args.x, args.y, args.symbole, args.repere, args.article, args.lettre, args.texte,
                          args.variante, conducteurs=args.conducteurs, type_representation="paire" if args.paire else None)
        print(tr("cli.symbole.placer.pose", repere=p.fonction.repere, nom=p.fonction.nom, symbole=p.symbole.code, genre="",
                 page=nom_page(page), x=Nombre(p.x), y=Nombre(p.y), orientation=_texte_orientation(p)))
        return 0
    page, f = _boite_de(session, args)
    if args.macro:  # macro de symbole choisie dans la sélection de symboles
        from tableau.db.depot_macros import poser_macro_symbole

        r = poser_macro_symbole(session, page, f, args.macro, args.x, args.y, args.rotation, miroir=args.miroir)
        quoi = msg("cli.symbole.placer.symbole", code=r.symbole.code) if hasattr(r, "symbole") else msg("cli.symbole.placer.boite_noire")
        print(tr("cli.symbole.placer.macro", repere=f.repere, nom=f.nom, macro=args.macro, quoi=quoi, page=nom_page(page),
                 x=Nombre(r.x), y=Nombre(r.y)))
        return 0
    p = placer(session, page, f, args.x, args.y, args.symbole, conducteurs=args.conducteurs, variante=args.variante,
               type_representation="paire" if args.paire else None)
    genre = {"paire": msg("cli.symbole.placer.paire"), "vue_ensemble": msg("cli.symbole.placer.vue_ensemble")}.get(p.type_representation, "")
    print(tr("cli.symbole.placer.pose", repere=f.repere, nom=f.nom, symbole=p.symbole.code, genre=genre, page=nom_page(page),
             x=Nombre(p.x), y=Nombre(p.y), orientation=_texte_orientation(p)))
    return 0


@_ecrire
def cmd_symbole_representation(session, args) -> int:
    from tableau.db.depot_schemas import regler_representation

    p = _placement_de(session, args)
    if args.repere_affiche:
        from tableau.db.depot import ErreurDepot
        from tableau.db.depot_projets import appareil_par_repere
        from tableau.db.depot_vues_ensemble import rattacher_paire

        if args.type != "paire":
            raise ErreurDepot(msg("refus.cli_projets.cmd_symbole_representation"))
        avant = p.fonction
        f = rattacher_paire(session, p, appareil_par_repere(p.page.projet, args.repere_affiche), args.fonction_affichee)
        print(tr("cli.symbole.representation.paire", symbole=p.symbole.code, repere=f.repere, nom=f.nom)
              + ("" if avant is f else tr("cli.representation.ne_represente_plus", repere=avant.repere, nom=avant.nom)))
        return 0
    regler_representation(session, p, args.type)
    print(tr("cli.symbole.representation.type", repere=p.fonction.repere, nom=p.fonction.nom, type=p.type_representation)
          + (tr("cli.representation.principale") if p.principal else ""))
    return 0


@_ecrire
def cmd_symbole_renvois(session, args) -> int:
    from tableau.db.depot_vues_ensemble import regler_affichage_renvois

    p = _placement_de(session, args)
    regler_affichage_renvois(session, p, args.affichage)
    print(tr("cli.symbole.renvois.affichage", repere=p.fonction.repere, nom=p.fonction.nom,
             affichage=p.affichage_renvois or msg("cli.symbole.renvois.automatique")))
    return 0


@_ecrire
def cmd_appareil_vue_ensemble(session, args) -> int:
    from tableau.db.depot_projets import appareil_par_repere
    from tableau.db.depot_schemas import nom_page, page_par_nom
    from tableau.db.depot_vues_ensemble import poser_vue_ensemble

    p = _projet(session, args)
    ap = appareil_par_repere(p, args.repere)
    page = page_par_nom(session, p, args.page)
    b = poser_vue_ensemble(session, ap, page, args.x, args.y, args.cote, args.pas, args.point or ())
    print(tr("cli.vue_ensemble.posee", repere=ap.repere, page=nom_page(page),
             points=" ".join(pa.designation for pa in b.points) or msg("cli.aucun_point")))
    return 0


@_ecrire
def cmd_appareil_representations(session, args) -> int:
    from tableau.cli import _afficher
    from tableau.db.depot_projets import appareil_par_repere
    from tableau.db.depot_schemas import calculer_schema
    from tableau.db.depot_vues_ensemble import NOMS_TYPES, lire_representations

    p = _projet(session, args)
    ap = appareil_par_repere(p, args.repere)
    sc = calculer_schema(session, p)
    x = lire_representations(session, ap, sc)
    genres = {"principale": msg("cli.appareil.representations.type.principale"), "paire": msg("cli.appareil.representations.type.paire"),
              "vue_ensemble": msg("cli.appareil.representations.type.vue_ensemble")}
    print(tr("cli.appareil.representations.appareil", repere=x["repere"]))
    for f in x["fonctions"]:
        print(f"  {f['repere']} ({f['nom']})" + ("" if f["representations"] else tr("cli.appareil.representations.non_representee")))
        for r in f["representations"]:
            genre = traduit(genres.get(r["representation"], NOMS_TYPES.get(r["representation"], r["representation"])))
            print(f"    {r['page']:<16} {genre:<16} {tr('cli.appareil.representations.principale') if r['principal'] else '':<10} "
                  + (" ".join(r["renvois"]) or "-"))
    _afficher([c for c in sc.constats if c.regle.startswith("schema.") and c.objet and c.objet.startswith(ap.repere)])
    return 0


@_ecrire
def cmd_symbole_variante(session, args) -> int:
    from tableau.db.depot_schemas import tourner

    p = _placement_de(session, args)
    tourner(session, p, variante=args.variante)
    print(f"{p.fonction.repere} ({p.fonction.nom}){deux_points()}{_texte_orientation(p)}")
    return 0


@_ecrire
def cmd_symbole_remplacer(session, args) -> int:
    from tableau.db.depot_schemas import remplacer_symbole

    p = _placement_de(session, args)
    ancien = p.symbole.code
    retour_a = remplacer_symbole(session, p, args.symbole)
    print(tr("cli.symbole.remplacer.remplace", repere=p.fonction.repere, nom=p.fonction.nom, ancien=ancien, nouveau=p.symbole.code,
             orientation=_texte_orientation(p)) + (tr("cli.symbole.remplacer.non_admise") if retour_a else ""))
    return 0


@_ecrire
def cmd_macro_lister(session, args) -> int:
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_bibliotheque import macros_du_profil

    for x in macros_du_profil(session, profil_par_code(session, args.profil)):
        m = x.lire()
        nom = dans_la_langue(m.nom)
        print(f"{m.code:<24} {m.type:<8} {nom}  [{tr('cli.macro.lister.variantes')} "
              + " ".join(v.code + (f" ({v.representation})" if v.representation else "") for v in m.variantes) + "]")
        for v in m.variables:
            print(f"    {{{v.nom}}}" + (f" = {v.defaut}" if v.defaut is not None else "") + (f"  {dans_la_langue(v.description)}" if v.description else ""))
        # Valeurs d'un jeu dans l'ordre des variables : sous PostgreSQL (JSONB), les clés reviennent triées, pas dans
        # l'ordre d'écriture (revue du 21/11 b, n° 32).
        ordre = {v.nom: i for i, v in enumerate(m.variables)}
        for j in m.jeux:
            valeurs = sorted(j.valeurs.items(), key=lambda kv: (ordre.get(kv[0], len(ordre)), kv[0]))
            print(tr("cli.macro.lister.jeu", nom=j.nom, valeurs=", ".join(f"{k}={val}" for k, val in valeurs)))
    return 0


@_ecrire
def cmd_macro_inserer(session, args) -> int:
    from tableau.db.depot_macros import inserer_macro, insertions
    from tableau.db.depot_schemas import page_par_nom

    p = _projet(session, args)
    cible = p if args.page == "-" else page_par_nom(session, p, args.page)
    liee = None
    if args.liee:
        liee = next((i for i in insertions(session, p) if str(i.id).startswith(args.liee)), None)
        if liee is None:
            raise ValueError(msg("cli.macro.inserer.liee_introuvable", insertion=args.liee))
    r = inserer_macro(session, cible, args.code, args.x, args.y, args.variante, args.jeu, _kv(args.valeur), args.structure, args.numero,
                      args.adresses, args.rotation, liee, miroir=args.miroir, bord=args.bord)
    print(traduit(r.resume()) + (tr("cli.macro.inserer.retournee") if r.miroir else "")
          + (tr("cli.macro.inserer.tournee", rotation=r.rotation) if r.rotation else "")
          + (tr("cli.macro.inserer.liee", insertion=str(liee.id)[:8]) if liee is not None else ""))
    for a in r.autres:
        print(tr("cli.macro.inserer.autre", variante=a["variante"], representation=a["representation"], macro=r.macro,
                 insertion=str(r.insertion.id)[:8]))
    return 0


@_ecrire
def cmd_macro_inserees(session, args) -> int:
    from tableau.db.depot_macros import etat_insertion, insertions, remplacement
    from tableau.db.depot_schemas import nom_page

    etats = {"a_jour": tr("cli.macro.inserees.a_jour"), "perimee": tr("cli.macro.inserees.perimee"),
             "introuvable": tr("cli.macro.inserees.introuvable")}
    p = _projet(session, args)
    trouvees = insertions(session, p)
    if getattr(args, "page", None):
        page = _pages_cli(session, p, [args.page])[0]
        trouvees = [i for i in trouvees if i.page_id == page.id]
    cache: dict[str, bool] = {}
    for ins in trouvees:
        etat = etat_insertion(session, ins)
        if args.perimees and etat != "perimee":
            continue
        ancre = remplacement(session, ins, cache)
        if getattr(args, "remplacements", False) and not ancre:
            continue
        ou = nom_page(ins.page) if ins.page is not None else (ins.structure or "")
        valeurs = ", ".join(f"{k}={v}" for k, v in sorted(ins.valeurs.items()))
        print(f"{str(ins.id)[:8]}  {ins.code:<24} {ins.type:<8} " + tr("cli.macro.inserees.variante", variante=ins.variante)
              + (tr("cli.macro.inserees.jeu", jeu=ins.jeu) if ins.jeu else "") + (tr("cli.symbole.miroir") if ins.miroir else "")
              + (f", {ins.rotation}°" if ins.rotation else "")
              + (tr("cli.macro.inserees.liee", insertion=str(ins.liee_a_id)[:8]) if ins.liee_a_id else "")
              + (tr("cli.macro.inserees.remplacement", x=Nombre(ins.x), y=Nombre(ins.y)) if ancre else "")
              + f"  {ou:<14} v{ins.version}  {etats[etat]}" + (f"  [{valeurs}]" if valeurs else ""))
    if not trouvees:
        print(tr("cli.macro.inserees.aucune"))
    return 0


def _insertion(session, args):
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_macros import insertions

    p = _projet(session, args)
    trouvees = insertions(session, p)
    if not args.insertion:
        return p, trouvees
    choisies = [i for i in trouvees if str(i.id).startswith(args.insertion)]
    if len(choisies) != 1:
        raise ErreurDepot(msg("refus.cli_projets.insertion", insertion=args.insertion, valeur=msg("refus.commun.ambigue") if choisies else msg("refus.commun.inconnue")))
    return p, choisies


@_ecrire
def cmd_macro_actualiser(session, args) -> int:
    from tableau.db.depot_macros import actualiser_insertion, etat_insertion

    _, choisies = _insertion(session, args)
    if not args.insertion:
        choisies = [i for i in choisies if etat_insertion(session, i) == "perimee"]
    if not choisies:
        print(tr("cli.macro.actualiser.aucune"))
        return 0
    choix = _kv(args.choix)
    for ins in choisies:
        r = actualiser_insertion(session, ins, args.modifications, args.simulation, choix=choix)
        print(traduit(r.resume()))
        for c in r.conflits:  # changé dans le projet et dans la macro : la clé à donner à --choix
            print(tr("cli.macro.actualiser.conflit", cle=c["cle"], appareil=c["appareil"], projet=c["projet"], macro=c["macro"],
                     choix=c["choix"]))
    return 0


@_ecrire
def cmd_macro_changer(session, args) -> int:
    """Échanger la variante (« Variante tauschen ») ou le jeu de valeurs d'une macro posée."""
    from tableau.db.depot_macros import actualiser_insertion

    _, (ins,) = _insertion(session, args)
    options = {}
    if args.variante:
        options["variante"] = args.variante
    if args.jeu is not None:
        options["jeu"] = None if args.jeu in ("", "-") else args.jeu
    if args.valeur:
        options["valeurs"] = {**dict(ins.valeurs or {}), **_kv(args.valeur)} if args.jeu is None else _kv(args.valeur)
    if not options:
        print(tr("cli.macro.changer.aucun"))
        return 1
    r = actualiser_insertion(session, ins, args.modifications, args.simulation, **options)
    print(traduit(r.resume()))
    return 0


@_ecrire
def cmd_macro_oublier(session, args) -> int:
    from tableau.db.depot_macros import oublier_insertion

    _, (ins,) = _insertion(session, args)
    oublier_insertion(session, ins)
    print(tr("cli.macro.oublier.detachee", code=ins.code))
    return 0


@_ecrire
def cmd_macro_rattacher(session, args) -> int:
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_macros import _objets_zone, rattacher_insertion
    from tableau.db.depot_schemas import page_par_nom

    p = _projet(session, args)
    page = page_par_nom(session, p, args.page)
    bord = None
    if args.bord:
        bords = [b for b in page.bords_macro if b.nom == args.bord and (args.variante is None or b.variante == args.variante.upper())]
        if len(bords) != 1:
            raise ErreurDepot(msg("refus.cli_projets.cmd_macro_bord_objets", nom=args.bord,
                                  valeur=' ' + args.variante if args.variante else '',
                                  valeur2=msg("refus.commun.ambigu_variante") if bords else msg("refus.commun.inconnu")))
        bord = bords[0]
    objets = None
    if args.zone:
        try:
            x1, y1, x2, y2 = (float(v) for v in args.zone.split(","))
        except ValueError:
            raise SystemExit(tr("cli.macro.zone_attendue")) from None
        objets = _objets_zone(page, x1, y1, x2, y2)
    elif bord is None:
        raise SystemExit(tr("cli.macro.rattacher.zone_ou_bord"))
    x = y = None
    if args.insertion:
        try:
            x, y = (float(v) for v in args.insertion.split(","))
        except ValueError:
            raise SystemExit(tr("cli.macro.rattacher.insertion_attendue")) from None
    r = rattacher_insertion(session, page, args.macro, objets, variante=args.variante, x=x, y=y, bord=bord,
                            rotation=args.rotation, miroir=args.miroir, simuler=args.simuler)
    print(traduit(r.resume()))
    for k, repere in sorted(r.appareils.items()):
        print(f"  {k} → {repere}")
    if r.insertion is not None:
        print(tr("cli.macro.rattacher.perimee", insertion=str(r.insertion.id)[:8], profil=args.profil, projet=args.projet))
    return 0


@_ecrire
def cmd_macro_creer(session, args) -> int:
    from tableau.db.depot_macros import creer_macro
    from tableau.db.depot_schemas import page_par_nom

    zone = None
    if args.zone:
        try:
            zone = tuple(float(v) for v in args.zone.split(","))
        except ValueError:
            zone = ()
        if len(zone) != 4:
            raise ValueError(msg("cli.macro.zone_attendue"))
    page = page_par_nom(session, _projet(session, args), args.page)
    boite = None
    if args.boite:
        from tableau.db.depot import ErreurDepot
        from tableau.db.depot_projets import appareil_par_repere

        repere, _, fonction = args.boite.partition(":")
        ap = appareil_par_repere(page.projet, repere)
        boite = next((b for f in ap.fonctions if not fonction or f.nom == fonction for b in f.boites_noires if b.page_id == page.id), None)
        if boite is None:
            raise ErreurDepot(msg("refus.cli_projets.cmd_macro_creer", boite=args.boite, page=args.page))
    m = creer_macro(session, page, args.code or (f"boite-{boite.fonction.appareil.identifiant.lstrip('-').lower()}" if boite else None),
                    zone, args.nom, insertion=_xy(args.insertion, "--insertion"), variante=args.variante,
                    type_="symbole" if args.symbole else None, boite=boite)
    ou = _ecrire_macro(session, args, m)
    n = sum(len(c.get(k, [])) for v in m["variantes"] for c in (v.get("pages") or [v])
            for k in ("placements", "boites_noires", "traits_cable", "appareils_implantation"))
    print(tr("cli.macro.creer.ecrite", code=m["code"], type=m["type"], ou=ou, appareils=len(m.get("appareils", [])), n=n))
    return 0


def _ecrire_macro(session, args, m) -> str:
    """Macro créée écrite dans `--fichier`, ou `--dans-profil` : dans le dossier du profil, bibliothèque rechargée."""
    from tableau.db.depot_macros import ecrire_macro

    if not args.dans_profil:
        ecrire_macro(args.fichier, m)
        return args.fichier
    from tableau.db.depot_ecriture_profil import ecrire_macro_dans_profil

    p = _projet(session, args)
    r = ecrire_macro_dans_profil(session, p.profil, m, args.remplacer, p.code)
    return tr("cli.macro.profil.remplacee" if r.remplace else "cli.macro.profil.creee", fichier=r.fichier, chargement=r.chargement)


def _options_ecriture_macro(x) -> None:
    g = x.add_mutually_exclusive_group(required=True)
    g.add_argument("--fichier", help="fichier YAML de la bibliothèque du profil (la macro de même code y est remplacée)")
    g.add_argument("--dans-profil", action="store_true",
                   help="dans bibliotheque/macros/CODE.yaml du dossier du profil retenu au chargement, puis bibliothèque "
                        "rechargée, comme EPLAN (droit bibliotheque.ecrire)")
    x.add_argument("--remplacer", action="store_true", help="avec --dans-profil : confirmer la réécriture d'une macro déjà écrite")


def _xy(texte: str | None, option: str) -> tuple[float, float] | None:
    if not texte:
        return None
    try:
        x, y = (float(v) for v in texte.split(","))
    except ValueError:
        raise ValueError(msg("cli.xy_attendu", option=option)) from None
    return x, y


@_ecrire
def cmd_macro_bord(session, args) -> int:
    from tableau.db.depot_macros import poser_bord_macro
    from tableau.db.depot_schemas import nom_page, page_par_nom

    page = page_par_nom(session, _projet(session, args), args.page)
    b = poser_bord_macro(session, page, args.x, args.y, args.largeur, args.hauteur, args.nom, args.variante,
                         "symbole" if args.symbole else "fenetre", args.description, _xy(args.insertion, "--insertion"),
                         "referencant" if args.referencant else "definissant")
    print(tr("cli.macro.bord.pose", nom=b.nom, variante=b.variante, type=b.type,
             referencant=msg("cli.macro.bord.referencant") if b.usage == "referencant" else "", page=nom_page(page),
             x=Nombre(b.x), y=Nombre(b.y), largeur=Nombre(b.largeur), hauteur=Nombre(b.hauteur),
             ix=Nombre(b.insertion_x), iy=Nombre(b.insertion_y)))
    return 0


@_ecrire
def cmd_macro_bord_objets(session, args) -> int:
    import uuid

    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_macros import (OBJETS_BORD, abandonner_affectation_bord, affecter_objets_bord, bords_macro,
                                         contenu_bord)
    from tableau.db.depot_projets import appareil_par_repere

    p = _projet(session, args)
    bords = [b for b in bords_macro(session, p, args.nom) if args.variante is None or b.variante == args.variante.upper()]
    if len(bords) > 1:
        bords = [b for b in bords if b.usage == "definissant"] or bords
    if len(bords) != 1:
        raise ErreurDepot(msg("refus.cli_projets.cmd_macro_bord_objets", nom=args.nom, valeur=' ' + args.variante if args.variante else '', valeur2=msg("refus.commun.ambigu_variante") if bords else msg("refus.commun.inconnu")))
    b = bords[0]
    objets = []
    for texte in args.repere or []:
        repere, _, fonction = texte.partition(":")
        ap = appareil_par_repere(p, repere)
        trouves = [r for f in ap.fonctions if not fonction or f.nom == fonction
                   for r in [*f.placements, *f.boites_noires, *f.definitions_cable, *f.blindages] if r.page_id == b.page_id]
        if not trouves:
            raise ErreurDepot(msg("refus.cli_projets.cmd_macro_bord_objets.2", texte=texte))
        objets += trouves
    for texte in args.objet or []:
        table, _, ident = texte.partition(":")
        modele = OBJETS_BORD.get(table)
        try:
            o = session.get(modele, uuid.UUID(ident)) if modele is not None else None
        except ValueError:
            o = None
        if o is None:
            raise ErreurDepot(msg("refus.cli_projets.cmd_macro_bord_objets.3", texte=texte, liste=', '.join(OBJETS_BORD)))
        objets.append(o)
    if args.abandonner:
        abandonner_affectation_bord(session, b)
    elif objets:
        affecter_objets_bord(session, b, objets, "retirer" if args.retirer else "remplacer" if args.remplacer else "ajouter")
    contenu = contenu_bord(session, b)
    print(tr("cli.macro.bord_objets.bord", nom=b.nom, variante=b.variante, n=len(contenu),
             mode=msg("cli.macro.bord_objets.manuelle") if b.attribution_manuelle else msg("cli.macro.bord_objets.dans_bord")))
    for o in contenu:
        quoi = o.fonction.appareil.repere if getattr(o, "fonction", None) is not None else getattr(o, "type", "")
        print(f"  {type(o).__tablename__}:{o.id}  {quoi}")
    return 0


@_ecrire
def cmd_macro_bords(session, args) -> int:
    from tableau.db.depot_macros import bords_macro
    from tableau.db.depot_schemas import nom_page

    trouves = bords_macro(session, _projet(session, args))
    for b in trouves:
        print(f"{b.nom:<24} {b.variante}  {b.type:<8}{tr('cli.macro.bords.referencant') if b.usage == 'referencant' else ''} "
              + tr("cli.macro.bords.ligne", page=f"{nom_page(b.page):<14}", x=Nombre(b.x), y=Nombre(b.y), largeur=Nombre(b.largeur),
                   hauteur=Nombre(b.hauteur), ix=Nombre(b.insertion_x), iy=Nombre(b.insertion_y))
              + (tr("cli.macro.bords.manuelle", n=len(b.objets or [])) if b.attribution_manuelle else ""))
    if not trouves:
        print(tr("cli.macro.bords.aucun"))
    return 0


@_ecrire
def cmd_macro_generer(session, args) -> int:
    from tableau.db.depot_macros import creer_macro_depuis_bords

    m = creer_macro_depuis_bords(session, _projet(session, args), args.nom)
    ou = _ecrire_macro(session, args, m)
    print(tr("cli.macro.generer.ecrite", code=m["code"], type=m["type"], ou=ou, variantes=" ".join(v["code"] for v in m["variantes"]),
             appareils=len(m.get("appareils", []))))
    return 0


@_ecrire
def cmd_liaisons_numeroter(session, args) -> int:
    from tableau.db.depot_liaisons import numeroter_liaisons
    from tableau.db.depot_projets import moteur_projet

    from tableau.db.depot_schemas import page_par_nom

    p = _projet(session, args)
    pages = [page_par_nom(session, p, x.strip()) for x in args.pages.split(",") if x.strip()] if args.pages else None
    poses = numeroter_liaisons(session, p, "tout" if args.tout else "manquants", pages, args.simuler)
    if poses.simulation:
        print(tr("cli.liaisons.numeroter.simulation", n=len(poses.changements)))
        for x in poses.changements:
            print(f"  {x['de']} → {x['vers']}  {x['avant'] or '—'} → {x['apres']}   {x['page']}")
        return 0
    regle = moteur_projet(p).numerotation_liaisons
    groupes = "".join(tr("cli.liaisons.numeroter.groupe", portee=g.portee, type=g.type, gabarit=g.gabarit_effectif) for g in regle.groupes)
    print(tr("cli.liaisons.numeroter.total", n=len(poses), schema=regle.type, gabarit=regle.gabarit_effectif, groupes=groupes)
          + (deux_points() + ", ".join(d.numero for d in poses) if poses else ""))
    if poses.bornes:
        print(tr("cli.liaisons.numeroter.bornes", liste=", ".join(f"{a} → {n}" for a, n in poses.bornes)))
    if poses.interruptions:
        print(tr("cli.liaisons.numeroter.interruptions", liste=", ".join(f"{a} → {n}" for a, n in poses.interruptions)))
    if poses.interruptions_gardees:
        print(tr("cli.liaisons.numeroter.interruptions_gardees", liste=", ".join(f"{a} ({n})" for a, n in poses.interruptions_gardees)))
    return 0


@_ecrire
def cmd_liaisons_lister(session, args) -> int:
    from tableau.cli import _afficher
    from tableau.db.depot_schemas import calculer_schema

    p = _projet(session, args)
    sc = calculer_schema(session, p)
    if getattr(args, "arbre", False):
        from tableau.db.depot_liaisons import arbre_connexions

        for n in arbre_connexions(session, p, sc):
            print(n["structure"] or tr("cli.liaisons.lister.sans_structure"))
            for a in n["appareils"]:
                print(f"  {a['repere']}")
                for c in a["connexions"]:
                    print(f"    {c.numero or '—':<10} {c.a.designation} → {c.b.designation}  {c.potentiel.libelle}".rstrip())
        return 0
    def _genre_connexion(c) -> str:
        if c.type == "pont":
            return tr("cli.liaisons.lister.pont_etrier" if c.pont == "a_vis" else "cli.liaisons.lister.pont")
        if c.type == "directe":
            return tr("cli.liaisons.lister.directe")
        return tr("cli.liaisons.lister.barre", barre=c.barre) if c.type == "barre" else ""

    for c in sorted(sc.connexions_listees(), key=lambda c: (c.a.ordre, c.b.ordre)):
        section = f"{nombre_texte(c.section)} mm²" if c.section else ""
        print(f"{c.numero or '—':<10} {c.a.designation:<20} {c.b.designation:<20} {c.potentiel.libelle:<20} "
              f"{c.couleur or '':<5} {section:<9} {c.type_conducteur or ''} {_genre_connexion(c)}".rstrip())
    _afficher([c for c in sc.constats if c.regle.startswith("liaison.") or c.regle == "schema.definition_liaison"])
    return 0


@_ecrire
def cmd_liaisons_modifier(session, args) -> int:
    from tableau.db.depot_liaisons import modifier_connexion
    from tableau.db.depot_schemas import nom_page

    valeurs = {k: getattr(args, k) for k in ("numero", "couleur", "section", "type_conducteur", "section_alternative")
               if getattr(args, k) is not None}
    ecrits = modifier_connexion(session, _projet(session, args), args.de, args.vers, **valeurs)
    print(tr("cli.liaisons.modifier.total", n=len(ecrits), de=args.de, vers=args.vers)
          + "".join(f"\n  {nom_page(d.page)} ({Nombre(d.x)}, {Nombre(d.y)})" for d in ecrits))
    return 0


@_ecrire
def cmd_liaisons_interruptions(session, args) -> int:
    from tableau.db.depot_liaisons import interruptions_du_projet

    for i in interruptions_du_projet(session, _projet(session, args)):
        renvois = " ".join(i["renvois"]) if i["renvois"] else tr("cli.liaisons.interruptions.seule")
        print(f"{i['cle']:<16} {i['nom_page']:<20} {i['potentiel'] or '—':<20} {renvois}".rstrip())
    return 0


@_ecrire
def cmd_liaisons_definir(session, args) -> int:
    from tableau.db.depot_schemas import definir_liaison, nom_page, page_par_nom

    d = definir_liaison(session, page_par_nom(session, _projet(session, args), args.page), args.x, args.y, args.numero,
                        args.couleur, args.section, args.type_conducteur, args.paire, args.externe, args.section_alternative)
    valeurs = " ".join(str(v) for v in (d.numero, d.couleur, f"{nombre_texte(d.section)} mm²" if d.section else None,
                                        d.section_alternative, d.type_conducteur,
                                        tr("cli.liaisons.definir.paire", paire=d.paire) if d.paire else None,
                                        tr("cli.representation.externe") if d.externe else None) if v)
    print(tr("cli.liaisons.definir.definition", page=nom_page(d.page), x=Nombre(d.x), y=Nombre(d.y), valeurs=valeurs))
    return 0


@_ecrire
def cmd_liaisons_dessiner(session, args) -> int:
    from tableau.db.depot_schemas import calculer_schema, dessiner_liaison, nom_page, page_par_nom

    p = _projet(session, args)
    coudes = [_xy(c, "--coude") for c in args.coude or []]
    li = dessiner_liaison(session, page_par_nom(session, p, args.page), args.x1, args.y1, args.x2, args.y2, coudes or None)
    sc = calculer_schema(session, p, nuages=False)
    relie = any(sg.ligne == li.id for sg in sc.segments.get(li.page_id, []))
    trace = " → ".join(f"({nombre_texte(x)}, {nombre_texte(y)})" for x, y in [(li.x1, li.y1), *li.sommets[1:-1], (li.x2, li.y2)])
    print(tr("cli.liaisons.dessiner.ligne", page=nom_page(li.page), trace=trace) + ("" if relie else tr("cli.liaisons.dessiner.relie_rien")))
    return 0


@_ecrire
def cmd_liaisons_noeud(session, args) -> int:
    from tableau.db.depot_schemas import (
        ajouter_liaison,
        cibles_liaison,
        nom_page,
        origine_liaison,
        page_par_nom,
        regler_cibles,
        regler_representation_noeud,
    )

    p = _projet(session, args)
    page = page_par_nom(session, p, args.page)
    s = next((x for x in page.liaisons if abs(x.x - args.x) < 0.01 and abs(x.y - args.y) < 0.01), None)
    if s is None:
        s = ajouter_liaison(session, page, args.type, args.x, args.y, variante=args.variante)
    if args.lecture:
        regler_cibles(session, s, None)
    elif args.cibles is not None:
        regler_cibles(session, s, args.cibles)
    if args.representation is not None:
        regler_representation_noeud(session, s, args.representation)
    cibles = cibles_liaison(s)
    print(tr("cli.liaisons.noeud.symbole", type=s.type, page=nom_page(page), x=Nombre(s.x), y=Nombre(s.y))
          + (tr("cli.liaisons.noeud.cibles", origine=origine_liaison(s), cibles=tr("cli.liaisons.noeud.puis").join(cibles)) if cibles
             else tr("cli.liaisons.noeud.ordre_lecture"))
          + (tr("cli.liaisons.noeud.dessine", forme=msg("cli.liaisons.noeud.point") if s.representation == "point" else "T")
             if s.representation else ""))
    return 0


@_ecrire
def cmd_liaisons_echanger(session, args) -> int:
    """Échange la source et la cible d'une connexion (« Quelle und Ziel vertauschen » d'EPLAN)."""
    from tableau.db.depot_liaisons import echanger_source_cible

    c = echanger_source_cible(session, _projet(session, args), args.de, args.vers)
    print(tr("cli.liaisons.echanger", de=c.a.designation, vers=c.b.designation))
    return 0


@_ecrire
def cmd_liaisons_garder_fil(session, args) -> int:
    """Garder un fil (E-08-048) : la liaison entre deux bornes d'un même bornier reste un fil à câbler, pas un pont créé
    d'office ; `--retirer` rend la règle d'EPLAN."""
    from tableau.db.depot_liaisons import garder_fil

    c = garder_fil(session, _projet(session, args), args.de, args.vers, not args.retirer)
    print(tr("cli.liaisons.garder_fil", de=c.a.designation, vers=c.b.designation, type=c.type))
    return 0


@_ecrire
def cmd_liaisons_couper(session, args) -> int:
    """Point de coupure en X Y (« Verbindung unterbrechen » d'EPLAN) : posé sur une liaison de l'autoconnecting, ou retiré
    (`--retirer`)."""
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_schemas import couper_liaison, nom_page, page_par_nom, supprimer

    page = page_par_nom(session, _projet(session, args), args.page)
    if args.retirer:
        k = next((c for c in page.coupures if abs(c.x - args.x) < 0.01 and abs(c.y - args.y) < 0.01), None)
        if k is None:
            raise ErreurDepot(msg("cli.liaisons.couper.absent"))
        supprimer(session, k)
        print(tr("cli.liaisons.couper.retire", page=nom_page(page), x=Nombre(args.x), y=Nombre(args.y)))
        return 0
    k = couper_liaison(session, page, args.x, args.y)
    print(tr("cli.liaisons.couper.pose", page=nom_page(page), x=Nombre(k.x), y=Nombre(k.y)))
    return 0


@_ecrire
def cmd_liaisons_interruption(session, args) -> int:
    """Interruption en X Y (posée si absente, avec `--cle`) : source d'étoile, tous les renvois ; affiche les renvois de
    toutes les interruptions de sa clé (chaîne ou étoile, comme EPLAN)."""
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_schemas import ajouter_interruption, calculer_schema, nom_page, page_par_nom, pages

    p = _projet(session, args)
    page = page_par_nom(session, p, args.page)
    i = next((x for x in page.interruptions if abs(x.x - args.x) < 0.01 and abs(x.y - args.y) < 0.01), None)
    if i is None:
        if not args.cle:
            raise ErreurDepot(msg("cli.liaisons.interruption.absente"))
        i = ajouter_interruption(session, page, args.cle, args.x, args.y, args.direction or "gauche")
    elif args.cle:
        i.cle = args.cle.strip() or i.cle
    if args.direction:
        i.direction = args.direction
    if args.etoile is not None:
        i.source_etoile = args.etoile == "oui"
    if args.tous is not None:
        i.tous_renvois = args.tous == "oui"
    session.flush()
    sc = calculer_schema(session, p, nuages=False)
    for q in sorted((q for pg in pages(session, p) for q in pg.interruptions if q.cle == i.cle),
                    key=lambda q: (sc.rang_page.get(q.page_id, (0, 0))[0], q.x, q.y)):
        marques = [tr("cli.liaisons.interruption.etoile") if q.source_etoile else None,
                   tr("cli.liaisons.interruption.tous") if q.tous_renvois else None]
        print(tr("cli.liaisons.interruption.ligne", cle=q.cle, page=nom_page(q.page), x=Nombre(q.x), y=Nombre(q.y),
                 renvois=", ".join(r.texte for r in sc.renvois_interruption.get(q.id, [])) or "—")
              + "".join(f" [{m}]" for m in marques if m))
    return 0


@_ecrire
def cmd_potentiel_lister(session, args) -> int:
    from tableau.db.depot_schemas import potentiels_du_projet

    for x in potentiels_du_projet(session, _projet(session, args)):
        section = f"{nombre_texte(x['section'])} mm²" if x["section"] else ""
        print(f"P{x['numero']:<4} {x['nom']:<16} {x['nature'] or '':<3} {x['role'] or '':<6} {x['couleur'] or '':<5} {section:<9} "
              + ", ".join(b["designation"] for b in x["bornes"]))
    return 0


@_ecrire
def cmd_potentiel_modifier(session, args) -> int:
    from tableau.db.depot_schemas import modifier_potentiel

    valeurs = {k: v for k, v in (("nom", args.nom), ("role", args.type), ("nature", args.nature), ("tension", args.tension),
                                ("couleur", args.couleur), ("section", args.section)) if v is not None}
    if not valeurs:
        raise ValueError(msg("cli.potentiel.modifier.rien"))
    ecrits = modifier_potentiel(session, _projet(session, args), args.potentiel, **valeurs)
    print(tr("cli.potentiel.modifier.ecrits", potentiel=args.potentiel, n=len(ecrits)))
    return 0


@_ecrire
def cmd_nomenclature(session, args) -> int:
    from tableau.cli import _afficher
    from tableau.db.nomenclature import calculer

    n = calculer(session, _projet(session, args), structure=args.structure, regrouper=args.regrouper)
    for l in n.lignes:
        reperes = ", ".join(l.reperes) if args.regrouper else l.repere
        if l.fourniture and not reperes:  # article du projet sans appareil : pas de repère, sa structure s'il en a une
            reperes = f"{'' if args.regrouper else l.structure} {tr('cli.nomenclature.fourniture')}".strip()
        quantite = nombre_texte(l.quantite) + (f" {l.unite}" if l.unite else "")
        print(f"{l.numero_position:>3}  {reperes:<24} {l.type:<10} {quantite:>8}  {l.article or '-':<28} {l.designation or ''}"
              + (f"  ({l.remarque})" if l.remarque else "")
              + (tr("cli.nomenclature.abandonne", remplacant=l.remplacant or "—") if l.abandonne else ""))
    _afficher(n.constats)
    return 0


@_ecrire
def cmd_positions(session, args) -> int:
    """Numérotation des positions de la nomenclature (« Positionsnummerierung » d'EPLAN)."""
    from tableau.db.depot import ErreurDepot
    from tableau.db.nomenclature import ReglagePositions, effacer_positions, numeroter_positions, reglage_positions

    p = _projet(session, args)
    if args.effacer:
        effacer_positions(session, p)
        print(tr("cli.positions.efface"))
        return 0
    if args.reglage:
        print(tr("cli.positions.reglage", **reglage_positions(p)))
        return 0
    reglage = ReglagePositions(args.depart, args.pas, not args.par_position, args.reprise)
    numeros = {}
    for x in args.numero or []:
        cle, sep, n = x.rpartition("=")
        if not sep:
            raise ErreurDepot(msg("refus.positions.numero", cle=x, valeur=""))
        numeros[cle] = n
    r = numeroter_positions(session, p, reglage, "manquants" if args.manquants else "tout", args.simuler, numeros)
    d = r.en_dict()
    for x in r.positions:
        print(tr("cli.positions.ligne", avant=x["avant"] if x["avant"] is not None else "—", apres=x["apres"],
                 cle=x["cle"], reperes=", ".join(x["reperes"])))
    print(tr("cli.positions.apercu" if r.simule else "cli.positions.ecrit", n=len(r.positions), c=d["changements"]))
    return 0


# --- câbles ----------------------------------------------------------------------------------------


@_ecrire
def cmd_cable_ajouter(session, args) -> int:
    from tableau.db.depot_cables import conducteurs_de, creer_cable

    w = creer_cable(session, _projet(session, args), args.article, args.identifiant, args.structure, args.longueur, args.libelle,
                    args.ordre)
    longueur = w.proprietes.get("longueur")
    print(tr("cli.cable.ajouter.cable", repere=w.repere, article=args.article,
             longueur=msg("cli.cable.longueur", m=Nombre(longueur)) if longueur else "",
             conducteurs=" ".join(f.designation or "?" for f in conducteurs_de(w)) or msg("cli.aucun"))
          + "".join("\n" + tr("cli.cable.ajouter.fiche", fiche=x.fiche_cable, repere=x.repere)
                    for x in sorted(w.fiches_cable, key=lambda x: x.fiche_cable or "")))
    return 0


@_ecrire
def cmd_cable_regler(session, args) -> int:
    from tableau.db.depot_cables import modifier_cable, ordre_affectation
    from tableau.db.depot_projets import appareil_par_repere

    from tableau.db.depot_cables import INCHANGE, lire_longueur, pe_multiples

    w = appareil_par_repere(_projet(session, args), args.repere)
    oui = {None: None, "oui": True, "non": False}
    if args.blindage is not None:  # réglages d'un blindage du câble : externe, appareils raccordés
        from tableau.db.depot_cables import blindage_par_nom, regler_blindage_fonction

        sh = blindage_par_nom(w, args.blindage)
        regler_blindage_fonction(session, sh, oui[args.externe], oui[args.raccordes])
        print(tr("cli.cable.regler.blindage", repere=sh.repere, designation=sh.designation,
                 representation=msg("cli.representation.externe") if sh.proprietes.get("externe") else msg("cli.representation.normale"),
                 broches=msg("cli.cable.regler.sans_broches") if sh.proprietes.get("appareils_raccordes") else msg("cli.cable.regler.aux_broches")))
        return 0
    if args.externe is not None:
        from tableau.db.depot import ErreurDepot

        raise ErreurDepot(msg("refus.cli_projets.cmd_cable_regler"))
    if args.conducteur is not None:  # section alternative d'un conducteur
        from tableau.db.depot_cables import conducteur_par_designation, regler_conducteur, section_alternative

        f = conducteur_par_designation(w, args.conducteur)
        regler_conducteur(session, f, INCHANGE if args.section_alternative is None else args.section_alternative)
        print(tr("cli.cable.regler.conducteur", repere=f.repere,
                 section=(section_alternative(f) or {}).get("texte") or msg("cli.aucune")))
        return 0
    modifier_cable(session, w, args.ordre, None if args.pe_multiples is None else args.pe_multiples == "oui",
                   INCHANGE if args.entree is None else args.entree,
                   INCHANGE if args.longueur_exterieure is None else args.longueur_exterieure, oui[args.raccordes],
                   INCHANGE if args.section_alternative is None else args.section_alternative, oui[args.automatique])
    from tableau.db.depot_cables import section_alternative
    exterieure = lire_longueur(w.proprietes.get("longueur_exterieure"))
    print(tr("cli.cable.regler.cable", repere=w.repere, ordre=ordre_affectation(w),
             pe=msg("cli.cable.regler.admis") if pe_multiples(w) else msg("cli.cable.regler.non_admis"))
          + (tr("cli.cable.regler.entree", entree=w.proprietes["entree_armoire"]) if w.proprietes.get("entree_armoire") else "")
          + (tr("cli.cable.regler.exterieure", m=Nombre(exterieure)) if exterieure else "")
          + (tr("cli.cable.regler.raccordes") if w.proprietes.get("appareils_raccordes") else "")
          + (tr("cli.cable.regler.section_alternative", section=x["texte"]) if (x := section_alternative(w)) else "")
          + (tr("cli.cable.regler.automatique") if w.proprietes.get("automatique") else ""))
    return 0


@_ecrire
def cmd_cable_generer(session, args) -> int:
    from tableau.db.depot_cables_auto import generer_cables
    from tableau.db.depot_schemas import page_par_nom

    p = _projet(session, args)
    pages = [page_par_nom(session, p, x.strip()) for x in args.pages.split(",") if x.strip()] if args.pages else None
    r = generer_cables(session, p, pages, [tuple(c) for c in args.connexion] if args.connexion else None, args.article,
                       args.seulement_completer)
    for c in r.crees:
        print(tr("cli.cable.generer.cree", repere=c["repere"], article=c["article"], n=len(c["connexions"]),
                 pages=", ".join(c.get("pages", []))))
    for c in r.completes:
        print(tr("cli.cable.generer.complete", repere=c["repere"], n=len(c["connexions"])))
    for c in r.laissees:
        print(tr("cli.cable.generer.laissee", connexion=c["connexion"], raison=c["raison"]))
    if not (r.crees or r.completes or r.laissees):
        print(tr("cli.cable.generer.rien"))
    return 0


@_ecrire
def cmd_cable_supprimer_automatiques(session, args) -> int:
    from tableau.db.depot_cables_auto import supprimer_cables_automatiques
    from tableau.db.depot_projets import appareil_par_repere

    p = _projet(session, args)
    cables = [appareil_par_repere(p, r) for r in args.reperes] if args.reperes else None
    supprimes = supprimer_cables_automatiques(session, p, cables)
    print(tr("cli.cable.supprimer_automatiques", n=len(supprimes), liste=", ".join(supprimes) or msg("cli.aucun")))
    return 0


@_ecrire
def cmd_cable_article(session, args) -> int:
    """« Artikel erzeugen » d'EPLAN : article de câble confectionné tiré du câble du schéma, écrit dans le profil."""
    from tableau.bibliotheque.catalogues import ErreurCatalogue, article_yaml, ecrire_article
    from tableau.db.depot_cables import article_depuis_cable
    from tableau.db.depot_projets import appareil_par_repere

    w = appareil_par_repere(_projet(session, args), args.repere)
    a = article_depuis_cable(session, w, args.reference, args.fabricant, args.designation)
    charge = None
    if args.dans_profil:
        from tableau.db.depot_ecriture_profil import ecrire_article_dans_profil

        if args.simuler or args.sortie:
            raise ValueError(msg("cli.cable.article.dans_profil"))
        r = ecrire_article_dans_profil(session, w.projet.profil, a, args.remplacer)
        cible, charge = r.fichier, r.chargement
    else:
        try:
            cible = ecrire_article(args.dossier, a, args.sortie, args.remplacer, args.simuler)
        except ErreurCatalogue as exc:
            print(traduit(msg("cli.refuse", texte=texte_erreur(exc))), file=sys.stderr)
            return 1
    d = article_yaml(a)
    print(tr("cli.cable.article.article", cle=a.cle, fiches=len(d.get("fiches", [])),
             conducteurs=len([f for f in a.fonctions if not f.principale]))
          + "".join(f"\n  {f.designation:<6} {' → '.join(x for x in (f.debut, f.fin) if x)}" for f in a.fonctions if f.debut or f.fin))
    if charge is not None:
        print(tr("cli.cable.article.recharge", fichier=cible, chargement=charge))
    elif args.simuler:
        print(tr("cli.simulation_fichier", fichier=cible))
    else:
        print(tr("cli.ecrit", fichier=cible))
        print(tr("cli.verifier_puis_charger", dossier=args.dossier))
    return 0


@_ecrire
def cmd_cable_blindage(session, args) -> int:
    from tableau.db.depot_cables import poser_blindage
    from tableau.db.depot_projets import appareil_par_repere
    from tableau.db.depot_schemas import calculer_schema, nom_page, page_par_nom

    p = _projet(session, args)
    w = appareil_par_repere(p, args.repere)
    b = poser_blindage(session, page_par_nom(session, p, args.page), w, args.x1, args.y1, args.x2, args.y2,
                       None if args.raccord == "aucun" else args.raccord, args.direction, args.nom)
    c = next(iter(calculer_schema(session, p).cables[w.id].blindes.get(b.fonction_id) or []), None)
    print(tr("cli.cable.blindage.pose", repere=b.fonction.repere, page=nom_page(b.page), x1=Nombre(b.x1), y1=Nombre(b.y1),
             x2=Nombre(b.x2), y2=Nombre(b.y2),
             raccord=msg("cli.cable.blindage.raccorde", a=c.b.designation if c.a.id == b.fonction.points[0].id else c.a.designation)
             if c is not None else msg("cli.cable.blindage.non_raccorde") if b.raccord else msg("cli.cable.blindage.sans_point")))
    return 0


@_ecrire
def cmd_cable_poser(session, args) -> int:
    from tableau.db.depot_cables import poser_cable
    from tableau.db.depot_projets import appareil_par_repere
    from tableau.db.depot_schemas import calculer_schema, nom_page, page_par_nom

    p = _projet(session, args)
    w = appareil_par_repere(p, args.repere)
    d = poser_cable(session, page_par_nom(session, p, args.page), w, args.x1, args.y1, args.x2, args.y2)
    coupees = calculer_schema(session, p).cables[w.id].coupees
    print(tr("cli.cable.poser.pose", repere=w.repere, page=nom_page(d.page), x1=Nombre(d.x1), y1=Nombre(d.y1), x2=Nombre(d.x2),
             y2=Nombre(d.y2), n=len(coupees)))
    return 0


@_ecrire
def cmd_cable_affecter(session, args) -> int:
    from tableau.db.depot_cables import affecter_conducteur, affecter_conducteurs, conducteur_par_designation, desaffecter
    from tableau.db.depot_projets import appareil_par_repere

    w = appareil_par_repere(_projet(session, args), args.repere)
    if args.conducteur is None:
        if args.de or args.retirer:
            raise ValueError(msg("cli.cable.affecter.conducteur_attendu"))
        poses = affecter_conducteurs(session, w, "tout" if args.tout else "manquants", args.ordre)
        print(tr("cli.cable.affecter.affectes", repere=w.repere, n=len(poses))
              + "".join(f"\n  {a.conducteur.designation:<6} {a.texte}" for a in poses))
        return 0
    f = conducteur_par_designation(w, args.conducteur)
    if args.retirer:
        desaffecter(session, f)
        print(tr("cli.cable.affecter.desaffecte", repere=f.repere))
        return 0
    if not (args.de and args.vers):
        raise ValueError(msg("cli.cable.affecter.de_vers"))
    a = affecter_conducteur(session, f, args.de, args.vers)
    print(tr("cli.cable.affecter.affecte", repere=f.repere, texte=a.texte))
    return 0


TITRES_RAPPORT_CABLE = (("repris", msg("cli.appareil.modifier.cable.repris")), ("renommes", msg("cli.appareil.modifier.cable.reaffectes")),
                        ("crees", msg("cli.appareil.modifier.cable.crees")), ("retires", msg("cli.appareil.modifier.cable.retires")),
                        ("hors_article", msg("cli.appareil.modifier.cable.hors_article")), ("conflits", msg("cli.cable.conflits")),
                        ("fiches_reprises", msg("cli.appareil.modifier.cable.fiches_reprises")),
                        ("fiches_creees", msg("cli.appareil.modifier.cable.fiches_creees")),
                        ("fiches_retirees", msg("cli.appareil.modifier.cable.fiches_retirees")),
                        ("fiches_detachees", msg("cli.appareil.modifier.cable.fiches_detachees")))


@_ecrire
def cmd_cable_changer_article(session, args) -> int:
    from tableau.db.depot_cables import changer_article_cable
    from tableau.db.depot_projets import appareil_par_repere

    w = appareil_par_repere(_projet(session, args), args.repere)
    correspondances = {k.strip(): v.strip() for k, v in _kv(args.reaffecter).items()}
    r = changer_article_cable(session, w, args.article, not args.simuler, correspondances)
    for cle, titre in TITRES_RAPPORT_CABLE:
        if r.get(cle):
            print(f"  {traduit(titre)}{deux_points()}{', '.join(r[cle])}")
    longueur = tr("cli.cable.changer_article.longueur", m=Nombre(r["longueur"])) if r.get("longueur") is not None else ""
    print(f"{r['cable']}{deux_points()}{r['avant'] or '-'} → {r['apres']}{longueur} — " + _ecrit(r["ecrit"]))
    return 0


def _ecrit(ecrit: bool) -> str:
    """Fin d'un rapport de changement : « écrit » ou « rien d'écrit » (simulation)."""
    return tr("cli.ecrit_fin") if ecrit else tr("cli.rien_ecrit")


@_ecrire
def cmd_cable_echanger(session, args) -> int:
    from tableau.db.depot_cables import conducteur_par_designation, echanger_conducteurs
    from tableau.db.depot_projets import appareil_par_repere

    w = appareil_par_repere(_projet(session, args), args.repere)
    a, b = conducteur_par_designation(w, args.conducteur_a), conducteur_par_designation(w, args.conducteur_b)
    echanger_conducteurs(session, a, b)
    for f in (a, b):
        session.refresh(f, ["affectation"])
        print(f"  {f.designation:<6} {f.affectation.texte if f.affectation is not None else tr('cli.cable.libre')}")
    return 0


@_ecrire
def cmd_cable_montrer(session, args) -> int:
    from tableau.cli import _afficher
    from tableau.db.depot_cables import lire_cable
    from tableau.db.depot_projets import appareil_par_repere
    from tableau.db.depot_schemas import calculer_schema

    p = _projet(session, args)
    sc = calculer_schema(session, p)
    cables = [appareil_par_repere(p, args.repere)] if args.repere else [cc.appareil for cc in sc.cables.values()]
    for w in cables:
        x = lire_cable(session, w, sc)
        longueur = f"{nombre_texte(x['longueur'])} m" if x["longueur"] else tr("cli.cable.montrer.longueur_inconnue")
        print(tr("cli.cable.montrer.cable", repere=x["repere"], type=x["type"] or "-", longueur=longueur,
                 source=", ".join(x["source"]) or "?", cible=", ".join(x["cible"]) or "?", ordre=x["ordre_affectation"],
                 pe=msg("cli.cable.montrer.pe") if x["pe_multiples"] else "")
              + (tr("cli.cable.montrer.entree", entree=x["entree"]) if x["entree"] else "")
              + (tr("cli.cable.montrer.exterieure", m=Nombre(x["longueur_exterieure"])) if x["longueur_exterieure"] else ""))
        for fi in x["fiches"]:
            print(tr("cli.cable.ajouter.fiche", fiche=fi["nom"], repere=fi["repere"]) + f" ({fi['article'] or '-'})"
                  + (tr("cli.cable.montrer.enfichee", chaine=" = ".join(fi["enfichee"])) if fi["enfichee"] else ""))
        for c in x["conducteurs"]:
            k = c["connexion"]
            section = f"{nombre_texte(c['section'])} mm²" if c["section"] else ""
            lien = (f"{k['de']} → {k['vers']}" if k else tr("cli.cable.montrer.orpheline", texte=c["texte"]) if c["orpheline"]
                    else tr("cli.cable.libre"))
            mode = tr("cli.cable.montrer.manuel") if c["automatique"] is False else tr("cli.cable.montrer.blindage") if c["dessine"] else ""
            extra = "".join(f"  [{v}]" for v in (c["role"], " → ".join(b for b in (c["debut"], c["fin"]) if b),
                                                 tr("cli.liaisons.definir.paire", paire=c["paire"]) if c["paire"] else None,
                                                 tr("cli.cable.montrer.sous", blindage=c["blinde_par"]) if c["blinde_par"] else None,
                                                 tr("cli.cable.montrer.exterieur") if c["exterieur"] else None) if v)
            print(f"  {c['designation'] or '?':<6} {c['type']:<10} {section:<9} {lien}{mode}{extra}")
        sans = [k for k in x["coupees"] if not k["conducteur"]]
        for k in sans:
            print(f"  {'—':<6} {'':<10} {'':<9} {k['de']} → {k['vers']}" + tr("cli.cable.montrer.sans_conducteur"))
    _afficher([c for c in sc.constats if c.regle.startswith("cable.")])
    return 0


# --- fiches ---------------------------------------------------------------------------------------


@_ecrire
def cmd_fiche_ajouter(session, args) -> int:
    from tableau.db.depot_fiches import broches_de, creer_fiche

    x = creer_fiche(session, _projet(session, args), args.article, args.identifiant, args.structure, libelle=args.libelle)
    broches = broches_de(x)
    print(tr("cli.fiche.ajouter.fiche", repere=x.repere, article=f" ({args.article})" if args.article else "",
             broches=" ".join(f"{f.designation or '?'}" for f in broches) or msg("cli.aucune")))
    return 0


@_ecrire
def cmd_fiche_broches(session, args) -> int:
    from tableau.db.depot_fiches import NOMS_TYPES, ajouter_broches
    from tableau.db.depot_projets import appareil_par_repere

    x = appareil_par_repere(_projet(session, args), args.repere)
    fs = ajouter_broches(session, x, args.type, args.nombre, args.debut)
    pluriels = {"broche_male": msg("cli.fiche.broches.males"), "broche_femelle": msg("cli.fiche.broches.femelles"),
                "broche_paire": msg("cli.fiche.broches.paires")}
    print(tr("cli.fiche.broches.ajoutees", repere=x.repere, type=pluriels.get(fs[0].type, NOMS_TYPES.get(fs[0].type, fs[0].type)),
             de=fs[0].designation, a=fs[-1].designation))
    return 0


@_ecrire
def cmd_fiche_montrer(session, args) -> int:
    from tableau.cli import _afficher
    from tableau.db.depot_fiches import lire_fiche
    from tableau.db.depot_projets import appareil_par_repere
    from tableau.db.depot_schemas import calculer_schema

    p = _projet(session, args)
    sc = calculer_schema(session, p)
    fiches = [appareil_par_repere(p, args.repere)] if args.repere else [ap for ap in p.appareils if ap.id in sc.fiches]
    for ap in sorted(fiches, key=lambda a: a.repere):
        x = lire_fiche(session, ap, sc)
        roles = {"male": msg("cli.fiche.role.male"), "femelle": msg("cli.fiche.role.femelle"),
                 "intermediaire": msg("cli.fiche.role.intermediaire")}
        print(tr("cli.fiche.montrer.fiche", repere=x["repere"], reference=x["reference"] or "-")
              + (tr("cli.fiche.montrer.appariee", role=roles[x["role"]], autre=x["appariee"]["repere"]) if x["appariee"] else "")
              + (tr("cli.fiche.montrer.chaine", chaine=" = ".join(x["chaine"])) if len(x["chaine"]) > 2 else ""))
        print(tr("cli.fiche.montrer.colonnes"))
        for b in x["broches"]:
            cables = ", ".join(f"{r['cable']}:{r['conducteur']}" if r["conducteur"] else r["cable"] for r in b["raccords"] if r["cable"])
            print(f"  {b['broche'] or '?':<7} {b['type']:<8} {', '.join(b['exterieur']) or '-':<28} {', '.join(b['interieur']) or '-':<28} "
                  f"{cables or '-':<24} {b['potentiel'] or '-'}{'' if b['representations'] else tr('cli.fiche.montrer.non_placee')}")
    _afficher([c for c in sc.constats if c.regle.startswith("fiche.")])
    return 0


@_ecrire
def cmd_fiche_trier(session, args) -> int:
    from tableau.db.depot_fiches import trier_broches
    from tableau.db.depot_projets import appareil_par_repere

    ap = appareil_par_repere(_projet(session, args), args.repere)
    broches = trier_broches(session, ap, args.critere)
    print(tr("cli.bornier.trier.fait", repere=ap.repere, liste=", ".join(b.designation or "?" for b in broches)))
    return 0


@_ecrire
def cmd_fiche_deplacer(session, args) -> int:
    from tableau.db.depot_fiches import broche_par_repere, deplacer_broche

    f = broche_par_repere(_projet(session, args), args.broche, args.type)
    deplacer_broche(session, f, args.position)
    print(tr("cli.bornier.deplacer.deplacee", repere=f.repere, rang=args.position))
    return 0


@_ecrire
def cmd_fiche_apparier(session, args) -> int:
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_fiches import apparier_fiches, desapparier_fiche
    from tableau.db.depot_projets import appareil_par_repere

    p = _projet(session, args)
    male = appareil_par_repere(p, args.male)
    if args.retirer:
        autre = desapparier_fiche(session, male)
        print(f"{male.repere}{deux_points()}" + (tr("cli.fiche.apparier.plus", autre=autre.repere) if autre is not None
                                                  else tr("cli.fiche.apparier.pas")))
        return 0
    if not args.femelle:
        raise ErreurDepot(msg("refus.cli_projets.cmd_fiche_apparier"))
    femelle = appareil_par_repere(p, args.femelle)
    apparier_fiches(session, male, femelle)
    print(tr("cli.fiche.apparier.appariee", male=male.repere, femelle=femelle.repere))
    return 0


@_ecrire
def cmd_fiche_enficher(session, args) -> int:
    from tableau.db.depot_fiches import enficher
    from tableau.db.depot_projets import appareil_par_repere

    p = _projet(session, args)
    male, femelle = enficher(session, appareil_par_repere(p, args.fiche), appareil_par_repere(p, args.embase))
    print(tr("cli.fiche.enficher.enfichee", male=male.repere, femelle=femelle.repere))
    return 0


# --- automates ------------------------------------------------------------------------------------


def _vide_en_none(v):
    from tableau.db.depot_automates import INCHANGE

    return INCHANGE if v is None else (v or None)


@_ecrire
def cmd_automate_ajouter(session, args) -> int:
    from tableau.db.depot_automates import creer_carte, points_automate_de, reglages

    a = creer_carte(session, _projet(session, args), args.article, args.identifiant, args.structure, libelle=args.libelle,
                    station=args.station, adresse_depart=args.adresse_depart, format=args.format, chassis=args.chassis,
                    emplacement=args.emplacement)
    r = reglages(a)
    print(tr("cli.automate.ajouter.carte", repere=a.repere, article=f" ({args.article})" if args.article else "",
             station=msg("cli.automate.station_suffixe", station=r["station"]) if r["station"] else "",
             points=" ".join(f"{f.designation}" + (f"={f.adresse}" if f.adresse else "") for f in points_automate_de(a)) or msg("cli.aucun")))
    return 0


@_ecrire
def cmd_automate_regler(session, args) -> int:
    from tableau.db.depot_automates import INCHANGE, est_cpu, marquer_a_supprimer, noms_cpu, regler_carte, reglages
    from tableau.db.depot_projets import appareil_par_repere

    a = appareil_par_repere(_projet(session, args), args.repere)
    regler_carte(session, a, *(_vide_en_none(v) for v in (args.station, args.adresse_depart, args.format, args.chassis,
                                                          args.emplacement)), cpu=_oui_non(args.cpu),
                 cpus=_vide_en_none(args.cpus))
    if (marque := _oui_non(args.a_supprimer)) is not INCHANGE:  # marqué pour suppression (import AML)
        marquer_a_supprimer(session, a, bool(marque))
    r = reglages(a)
    print(tr("cli.automate.regler.carte", repere=a.repere, station=r["station"] or "-", chassis=r["chassis"] or "-",
             emplacement=r["emplacement"] or "-", depart=r["adresse_depart"] if r["adresse_depart"] is not None else "-",
             format=r["format"] or msg("cli.automate.format_standard"))
          + (tr("cli.automate.regler.cpu_station") if est_cpu(a) else "") + (f", CPU {', '.join(noms_cpu(a))}" if noms_cpu(a) else ""))
    return 0


def _oui_non(v):
    """`oui`/`non` (ou vide) d'une option → True/False, INCHANGE si absente."""
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_automates import INCHANGE

    if v is None:
        return INCHANGE
    t = v.strip().casefold()
    if t in ("oui", "o", "1", "vrai", "true", "yes", "ja"):
        return True
    if t in ("non", "n", "0", "faux", "false", "no", "nein", ""):
        return False
    raise ErreurDepot(msg("refus.cli_projets.oui_non", v=v))


@_ecrire
def cmd_automate_station(session, args) -> int:
    from tableau.db.depot_automates import INCHANGE, regler_station, stations

    p = _projet(session, args)
    cpu = INCHANGE if args.cpu is None else (args.cpu or None)
    regler_station(session, p, args.station, cpu, _vide_en_none(args.format))
    st = next(x for x in stations(p) if x["station"] == args.station)
    print(tr("cli.automate.station.station", station=st["station"], cpu=st["cpu"] or "-", cpus="",
             format=st["format"] or msg("cli.automate.format_standard")))
    for c in st["cartes"]:
        print(f"  {c['repere']:<24} " + tr("cli.automate.station.carte", format=c["format"] or msg("cli.automate.format_standard"),
                                          source=c["source"]))
    return 0


@_ecrire
def cmd_automate_stations(session, args) -> int:
    from tableau.db.depot_automates import stations

    liste = stations(_projet(session, args))
    for st in liste:
        cpus = tr("cli.automate.stations.plusieurs_cpu", liste=", ".join(
            x["repere"] + (traduit(msg("cli.guillemets", texte=x["nom"])) if x["nom"] else "") for x in st["cpus_detail"])) \
            if len(st["cpus"]) > 1 else ""
        print(tr("cli.automate.station.station", station=st["station"], cpu=st["cpu"] or "-", cpus=cpus,
                 format=st["format"] or msg("cli.automate.format_standard")))
        for c in st["cartes"]:
            traitee = f", CPU {', '.join(c['traitee_par'])}" if len(st["cpus"]) > 1 and c["traitee_par"] else ""
            print(f"  {c['repere']:<24} " + tr("cli.automate.station.carte", format=c["format"] or msg("cli.automate.format_standard"),
                                              source=c["source"]) + traitee)
    if not liste:
        print(tr("cli.automate.stations.aucune"))
    return 0


@_ecrire
def cmd_automate_changer_article(session, args) -> int:
    from tableau.db.depot_automates import changer_article
    from tableau.db.depot_projets import appareil_par_repere

    r = changer_article(session, appareil_par_repere(_projet(session, args), args.repere), args.article, not args.simuler)
    for cle, titre in (("repris", msg("cli.automate.changer_article.repris")), ("en_trop", msg("cli.automate.changer_article.en_trop")),
                       ("manquants", msg("cli.automate.changer_article.cree")), ("conflits", msg("cli.automate.changer_article.conflit"))):
        for x in r[cle]:
            detail = x.get("motif") or x.get("signal") or " ".join(v for v in (x.get("adresse"), x.get("mnemonique")) if v)
            print(f"  {traduit(titre):<8} {x['point']:<28} {traduit(detail)}")
    print(tr("cli.automate.changer_article.bilan", carte=r["carte"], avant=r["avant"] or "-", apres=r["apres"], repris=len(r["repris"]),
             en_trop=len(r["en_trop"]), crees=len(r["manquants"]), conflits=len(r["conflits"])) + _ecrit(r["ecrit"]))
    return 1 if r["conflits"] else 0


@_ecrire
def cmd_automate_relier(session, args) -> int:
    from tableau.db.depot_automates import port_bus_par_repere, relier_ports, texte_liaison
    from tableau.db.depot_projets import appareil_par_repere

    p = _projet(session, args)
    cable = appareil_par_repere(p, args.cable) if args.cable else None
    l = relier_ports(session, port_bus_par_repere(p, args.port_a), port_bus_par_repere(p, args.port_b), cable)
    print(tr("cli.automate.relier.liaison", liaison=texte_liaison(l)))
    return 0


@_ecrire
def cmd_automate_delier(session, args) -> int:
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_automates import port_bus_par_repere, supprimer_liaison_bus

    p = _projet(session, args)
    a, b = port_bus_par_repere(p, args.port_a), port_bus_par_repere(p, args.port_b)
    liaisons = [l for l in a.liaisons_bus if {l.port_a_id, l.port_b_id} == {a.id, b.id}]
    if not liaisons:
        raise ErreurDepot(msg("refus.cli_projets.cmd_automate_delier", repere=a.repere, repere2=b.repere))
    for l in liaisons:
        supprimer_liaison_bus(session, l)
    print(tr("cli.automate.delier.retiree", a=a.repere, b=b.repere))
    return 0


@_ecrire
def cmd_automate_bus(session, args) -> int:
    from tableau.cli import _afficher
    from tableau.db.depot_automates import reseaux_physiques, topologie
    from tableau.db.depot_schemas import calculer_schema

    p = _projet(session, args)
    sc = calculer_schema(session, p)
    liste = [t for t in topologie(p, sc) if args.bus is None or t["bus"] == args.bus]
    for t in liste:
        print(tr("cli.automate.bus.bus", bus=t["bus"] or msg("cli.automate.sans_nom"), systeme=t["systeme"] or ", ".join(t["systemes"]) or "-",
                 maitre=t["maitre"] or "-")
              + (tr("cli.automate.bus.reseau", liste=", ".join(t["reseaux_physiques"])) if t["reseaux_physiques"] else ""))
        for st in t["stations"]:
            ordre = st["ordre"] if st["ordre"] is not None else "-"
            print(f"  {ordre!s:>3}  {st['carte']:<24} " + tr("cli.automate.bus.station", station=st["adresse_station"] or "-")
                  + (tr("cli.automate.bus.maitre") if st["maitre"] else ""))
            for pt in st["ports"]:
                relie = ", ".join(x["port"] + (f" ({x['cable']})" if x["cable"] else "")
                                  + (tr("cli.automate.bus.schema") if x["origines"] == ["schema"] else "") for x in pt["relie_a"]) or "-"
                interface = tr("cli.automate.bus.interface", interface=pt["interface"],
                               principal=msg("cli.automate.bus.principal") if pt["principal"] else "") if pt["interface"] else ""
                print(f"       {pt['port'] or '?':<6} {pt['sens'] or '-':<7} → {relie}{interface}")
    if not liste:
        print(tr("cli.automate.bus.aucun"))
    if args.bus is None:
        for r in reseaux_physiques(p, sc):
            if r["liaisons"] or r["nom"]:
                print(tr("cli.automate.bus.reseau_physique", nom=r["nom"] or msg("cli.automate.sans_nom"), systemes=", ".join(r["systemes"]) or "-",
                         bus=", ".join(r["bus"]) or "-", ports=", ".join(r["ports"])))
    regles = ("automate.bus", "automate.port", "automate.liaison", "automate.station_doublon", "automate.interface",
              "automate.reseau")
    _afficher([c for c in sc.constats if c.regle.startswith(regles)])
    return 0


@_ecrire
def cmd_automate_points(session, args) -> int:
    from tableau.db.depot_automates import ajouter_points_automate
    from tableau.db.depot_projets import appareil_par_repere

    a = appareil_par_repere(_projet(session, args), args.repere)
    fs = ajouter_points_automate(session, a, args.type, args.nombre, args.debut, args.designation or None,
                                 poles=_liste(args.poles))
    print(tr("cli.automate.points.ajoutes", repere=a.repere, points=" ".join(f.designation for f in fs)))
    return 0


@_ecrire
def cmd_automate_point(session, args) -> int:
    from tableau.db.depot_automates import (
        INCHANGE,
        marquer_a_supprimer,
        modifier_point_automate,
        point_automate_par_repere,
        poles,
        reglages_port,
        signal,
    )

    f = point_automate_par_repere(_projet(session, args), args.repere)
    if (marque := _oui_non(args.a_supprimer)) is not INCHANGE:  # marqué pour suppression (import AML)
        marquer_a_supprimer(session, f, bool(marque))
    port = {k: v for k, v in (("systeme", _vide_en_none(args.systeme)), ("sens", _vide_en_none(args.sens)),
                              ("maitre", _oui_non(args.maitre)), ("reseau_physique", _vide_en_none(args.reseau_physique)),
                              ("interface", _vide_en_none(args.interface)), ("principal", _oui_non(args.principal)))
            if v is not INCHANGE}
    modifier_point_automate(session, f, *(_vide_en_none(v) for v in (args.adresse, args.mnemonique, args.texte, args.voie)),
                            bus=_vide_en_none(args.bus), adresse_station=_vide_en_none(args.adresse_station),
                            poles=INCHANGE if args.poles is None else _liste(args.poles), **port)
    r = reglages_port(f)
    print(tr("cli.automate.point.point", repere=f.repere, signal=signal(f), adresse=f.adresse or "-", mnemonique=f.mnemonique or "-")
          + (tr("cli.automate.point.poles", poles=" ".join(poles(f))) if len(f.points) > 1 else "")
          + (tr("cli.automate.point.bus", bus=f.bus or "-", station=f.adresse_station or "-") if signal(f) == "bus" else "")
          + (tr("cli.automate.point.systeme", systeme=r["systeme"]) if r["systeme"] else "")
          + (tr("cli.automate.point.sens", sens=r["sens"]) if r["sens"] else "")
          + (tr("cli.automate.point.maitre") if r["maitre"] else "")
          + (tr("cli.automate.point.reseau", reseau=r["reseau_physique"]) if r["reseau_physique"] else "")
          + (tr("cli.automate.point.interface", interface=r["interface"]) if r["interface"] else "")
          + (tr("cli.automate.point.principal") if r["principal"] else "")
          + (tr("cli.automate.point.a_supprimer") if (f.proprietes or {}).get("a_supprimer") else ""))
    return 0


def _liste(texte: str | None) -> list[str] | None:
    """`a, b` → [`a`, `b`] (pôles d'un point multipolaire) ; vide → None."""
    if not texte:
        return None
    return [x.strip() for x in texte.split(",") if x.strip()]


@_ecrire
def cmd_automate_adresser(session, args) -> int:
    from tableau.db.depot_automates import adresser, cartes
    from tableau.db.depot_projets import appareil_par_repere

    p = _projet(session, args)
    liste = [appareil_par_repere(p, r) for r in args.reperes] if args.reperes else cartes(p, args.station)
    changements = adresser(session, liste, args.debut, args.format, args.manquants)
    for f, avant, apres in changements:
        print(f"  {f.repere}{deux_points()}{avant or '-'} → {apres}")
    print(tr("cli.automate.adresser.total", cartes=len(liste), n=len(changements)))
    return 0


@_ecrire
def cmd_automate_montrer(session, args) -> int:
    from tableau.cli import _afficher
    from tableau.db.depot_automates import lire_carte
    from tableau.db.depot_projets import appareil_par_repere
    from tableau.db.depot_schemas import calculer_schema

    p = _projet(session, args)
    sc = calculer_schema(session, p)
    liste = [appareil_par_repere(p, args.repere)] if args.repere else [ap for ap in p.appareils if ap.id in sc.automates]
    for ap in sorted(liste, key=lambda a: a.repere):
        x = lire_carte(session, ap, sc)
        depart = x["adresse_depart"] if x["adresse_depart"] is not None else "-"
        sources = {"station": msg("cli.automate.montrer.de_la_station"), "carte": "", "standard": msg("cli.automate.montrer.standard")}
        print(tr("cli.automate.montrer.carte", repere=x["repere"], reference=x["reference"] or "-", station=x["station"] or "-",
                 chassis=x["chassis"] or "-", emplacement=x["emplacement"] or "-", depart=depart, format=x["format"],
                 source=sources[x["format_source"]]) + ("  [CPU]" if x["cpu"] else ""))
        print(tr("cli.automate.montrer.colonnes"))
        for pt in x["points"]:
            bus = tr("cli.automate.montrer.bus", bus=pt["bus"] or "-", station=pt["adresse_station"] or "-",
                     maitre=msg("cli.automate.point.maitre") if pt.get("maitre") else "",
                     liaisons="".join(f" → {x['port']}" for x in pt["liaisons"])) if pt["type"] == "bus" else ""
            if len(pt["poles"]) > 1:
                bus += tr("cli.automate.montrer.poles", poles=" ".join(pt["poles"]))
            print(f"  {pt['point'] or '?':<6} {pt['type']:<12} {pt['adresse'] or '-':<9} {pt['mnemonique'] or '-':<20} "
                  f"{', '.join(pt['cibles']) or '-':<24} {pt['texte'] or ''}{bus}"
                  f"{'' if pt['representations'] else tr('cli.automate.montrer.non_place')}")
    _afficher([c for c in sc.constats if c.regle.startswith("automate.")])
    return 0


@_ecrire
def cmd_automate_vue_ensemble(session, args) -> int:
    from tableau.db.depot_automates import poser_vue_ensemble
    from tableau.db.depot_projets import appareil_par_repere
    from tableau.db.depot_schemas import nom_page, page_par_nom

    p = _projet(session, args)
    carte = appareil_par_repere(p, args.repere)
    page = page_par_nom(session, p, args.page)
    b = poser_vue_ensemble(session, carte, page, args.x, args.y, args.cote, args.pas, args.designation or ())
    print(tr("cli.automate.vue_ensemble.posee", repere=carte.repere, page=nom_page(page), n=len(b.points)))
    return 0


@_ecrire
def cmd_automate_aml(session, args) -> int:
    from pathlib import Path

    from tableau.exports.aml import exporter_aml, nom_fichier_aml

    p = _projet(session, args)
    contenu = exporter_aml(session, p, args.structure, args.station)
    chemin = Path(args.sortie or ".")
    if chemin.is_dir():
        chemin = chemin / nom_fichier_aml(p, args.structure)
    chemin.write_bytes(contenu)
    print(tr("cli.automate.aml.exportee", fichier=chemin, octets=len(contenu)))
    return 0


@_ecrire
def cmd_appareil_importer(session, args) -> int:
    """Import d'appareils d'un tableur (« Gerätedaten importieren » d'EPLAN) : schéma d'affectation donné (--champ),
    gardé (--schema) ou proposé d'après les noms de colonnes ; rien n'est écrit s'il reste un conflit (sauf --forcer)."""
    from pathlib import Path

    from tableau.db.depot_import_appareils import importer

    p = _projet(session, args)
    chemin = Path(args.fichier)
    schema = None
    if args.champ:
        schema = {}
        for x in args.champ:
            champ, _, prop = x.partition("=")
            schema[champ.strip()] = prop.strip()
    r = importer(session, p, chemin.read_bytes(), args.format or chemin.suffix.lstrip(".") or "csv", schema, args.schema,
                 args.feuille, args.separateur, args.entetes, not args.simuler, args.mettre_a_jour, args.forcer,
                 args.enregistrer)
    print(tr("cli.import_appareils.schema", schema=", ".join(f"{c} → {v}" for c, v in r["schema"].items())))
    for x in r["crees"]:
        print(tr("cli.import_appareils.cree", ligne=x["ligne"], repere=x["repere"], borne=f":{x['borne']}" if x.get("borne") else "",
                 article=x.get("article") or ""))
    for x in r["repris"]:
        print(tr("cli.import_appareils.repris", ligne=x["ligne"], repere=x["repere"], borne=f":{x['borne']}" if x.get("borne") else "",
                 detail=traduit(x.get("motif") or ", ".join(x.get("champs") or ()))))
    for x in r["conflits"]:
        print(tr("cli.import_appareils.conflit", ligne=x["ligne"], repere=x["repere"] or "—", motif=traduit(x["motif"])))
    print(tr("cli.import_appareils.bilan", lignes=r["lignes"], crees=len(r["crees"]), repris=len(r["repris"]),
             conflits=len(r["conflits"])) + _ecrit(r["ecrit"]))
    return 0 if r["ecrit"] or not r["conflits"] else 1


@_ecrire
def cmd_automate_mnemoniques(session, args) -> int:
    from pathlib import Path

    from tableau.db.depot_automates import importer_mnemoniques

    from tableau.db.depot_automates_liste import format_de, importer_liste

    p = _projet(session, args)
    contenu = Path(args.fichier).read_bytes()
    if (args.format or format_de(args.fichier, contenu)) == "csv":
        rapport = importer_mnemoniques(session, p, contenu, args.station, not args.simuler, args.remplacer, args.forcer)
    else:  # liste d'affectation SDF, SEQ, ASC (STEP 7)
        rapport = importer_liste(session, p, contenu, args.format, args.fichier, args.station, not args.simuler,
                                 args.remplacer, args.forcer)
    for cle, titre in (("appliques", msg("cli.automate.mnemoniques.applique")), ("conflits", msg("cli.automate.changer_article.conflit")),
                       ("ignores", msg("cli.automate.mnemoniques.ignore"))):
        for x in rapport[cle]:
            motif = x.get("motif") or ", ".join(x.get("champs") or ())
            print(f"  {traduit(titre):<9} " + tr("cli.automate.mnemoniques.ligne", ligne=f"{x['ligne']:<4}")
                  + f" {x['adresse'] or '-':<10} {x.get('point') or '-':<24} {traduit(motif)}")
    print(tr("cli.automate.mnemoniques.bilan", lignes=rapport["lignes"], appliques=len(rapport["appliques"]), ignores=len(rapport["ignores"]),
             conflits=len(rapport["conflits"])) + _ecrit(rapport["ecrit"]))
    return 0 if rapport["ecrit"] or not rapport["conflits"] else 1


@_ecrire
def cmd_automate_liste_affectation(session, args) -> int:
    from pathlib import Path

    from tableau.db.depot_automates_liste import exporter_liste

    p = _projet(session, args)
    contenu = exporter_liste(p, args.format, args.station, args.cpu)
    chemin = Path(args.sortie or ".")
    if chemin.is_dir():
        chemin = chemin / f"Affectation_{p.code}{'_' + args.station if args.station else ''}.{args.format}"
    chemin.write_bytes(contenu)
    print(tr("cli.automate.liste.exportee", fichier=chemin, octets=len(contenu)))
    return 0


@_ecrire
def cmd_automate_mnemoniques_auto(session, args) -> int:
    from tableau.db.depot_automates_liste import FORMAT_MNEMONIQUE, mnemoniques_automatiques

    p = _projet(session, args)
    r = mnemoniques_automatiques(session, p, station=args.station, format=args.format or FORMAT_MNEMONIQUE,
                                 remplacer=args.remplacer, appliquer=not args.simuler)
    for x in r["appliques"]:
        print(f"  {x['point']:<24} → {x['mnemonique']:<20} ({x['cible']})")
    motifs = {"deja_saisi": msg("cli.automate.mnemoniques_auto.deja_saisi"), "sans_cible": msg("cli.automate.mnemoniques_auto.sans_cible"),
              "vide": msg("cli.automate.mnemoniques_auto.vide"), "rien_a_changer": msg("cli.automate.mnemoniques_auto.rien_a_changer")}
    for x in r["conflits"]:
        print(f"  {x['point']:<24} {tr('cli.automate.mnemoniques_auto.doublon', autre=x['autre'])}")
    for x in r["ignores"]:
        print(f"  {x['point']:<24} {traduit(motifs[x['motif']])}")
    print(tr("cli.automate.mnemoniques_auto.bilan", appliques=len(r["appliques"]), ignores=len(r["ignores"]),
             conflits=len(r["conflits"])) + _ecrit(r["ecrit"]))
    return 0


@_ecrire
def cmd_automate_deplacer(session, args) -> int:
    from tableau.db.depot_automates import point_automate_par_repere
    from tableau.db.depot_automates_liste import deplacer_points

    p = _projet(session, args)
    for a, b in deplacer_points(session, point_automate_par_repere(p, args.source), point_automate_par_repere(p, args.cible), args.voie):
        print(tr("cli.automate.deplacer.paire", a=a, b=b))
    return 0


@_ecrire
def cmd_automate_importer_aml(session, args) -> int:
    from pathlib import Path

    from tableau.db.depot_aml import importer_aml

    p = _projet(session, args)
    r = importer_aml(session, p, Path(args.fichier).read_bytes(), not args.simuler, args.station, args.changer_articles)
    for cle, titre in (("crees", msg("cli.automate.changer_article.cree")), ("modifies", msg("cli.automate.importer_aml.modifie")),
                       ("conflits", msg("cli.automate.changer_article.conflit")), ("absents", msg("cli.automate.importer_aml.absent")),
                       ("ignores", msg("cli.automate.mnemoniques.ignore"))):
        for x in r[cle]:
            if isinstance(x.get("champs"), dict) and cle == "modifies":
                detail = ", ".join(f"{k} {a or '-'} → {b or '-'}" for k, (a, b) in x["champs"].items())
            else:
                detail = x.get("motif") or x.get("article") or x.get("signal") or ""
            print(f"  {traduit(titre):<9} {x['objet']:<28} {traduit(detail)}")
    for c in r["constats"]:
        print(_ligne_constat(c))
    print(tr("cli.automate.importer_aml.bilan", cartes=r["fichier"]["cartes"], crees=len(r["crees"]), modifies=len(r["modifies"]),
             inchanges=len(r["inchanges"]), conflits=len(r["conflits"]), absents=len(r["absents"]), ignores=len(r["ignores"]))
          + _ecrit(r["ecrit"]))
    return 1 if r["conflits"] else 0


# --- révisions ---------------------------------------------------------------------------------


@_ecrire
def cmd_revision_creer(session, args) -> int:
    from tableau.db.depot_projets import nouvelle_revision

    r = nouvelle_revision(session, _projet(session, args), args.description, args.evenement)
    print(tr("cli.revision.creer.ouverte", indice=r.indice or msg("cli.revision.creer.en_cours", base=r.base_indice), evenement=r.evenement))
    return 0


@_ecrire
def cmd_revision_figer(session, args) -> int:
    from tableau.db.depot_projets import figer_revision, revision_par_indice
    from tableau.db.instantane import resume_diff

    p = _projet(session, args)
    r = revision_par_indice(p)
    constats = figer_revision(session, r, motif=args.motif)
    print(tr("cli.revision.figer.figee", indice=r.indice or r.numero, resume=resume_diff(r.diff)))
    if r.pages:
        print(tr("cli.revision.figer.pages", n=len(r.pages), liste=", ".join(f"{e.nom} {e.affichage}" for e in r.pages)))
    _afficher_messages(session, p, constats)  # messages traités marqués, comme `message lister`
    return 0


@_ecrire
def cmd_revision_viser(session, args) -> int:
    from tableau.db.depot_projets import revision_par_indice, viser

    r = revision_par_indice(_projet(session, args), args.indice)
    viser(session, r, args.etape, args.initiales)
    print(tr("cli.revision.viser.appose", etape=args.etape, indice=r.indice or r.numero))
    return 0


@_ecrire
def cmd_revision_montrer(session, args) -> int:
    from tableau.db.depot_projets import revision_par_indice
    from tableau.db.instantane import resume_diff

    projet = _projet(session, args)
    revisions = [revision_par_indice(projet, args.indice)] if args.indice else projet.revisions
    from tableau.db.revisions_pages import texte_signature

    for r in revisions:
        visas = ", ".join(f"{k} {v['par']} {v['le']}" for k, v in r.visas.items()) or tr("cli.revision.montrer.non_visee")
        signatures = "".join(f", {traduit(nom)} {texte_signature(par, le)}" for nom, par, le in (
            (msg("cli.revision.verifiee"), r.verifie_par, r.verifie_le), (msg("cli.revision.validee"), r.valide_par, r.valide_le)) if par)
        print(f"{r.indice or tr('cli.revision.en_cours', base=r.base_indice)}  {r.date_revision}  {r.description}  "
              f"[{r.statut.value}, {visas}{signatures}]")
        if r.pages and args.indice:
            for e in r.pages:
                print(tr("cli.revision.montrer.page", page=e.nom, indice=e.affichage)
                      + (f"{deux_points()}{', '.join(e.champs)}" if e.champs else "")
                      + (f"  « {e.description} »" if e.description else "")
                      + (f"  ({tr('cli.revision.motif', motif=e.motif)})" if e.motif else ""))
        if r.diff and args.indice:
            for cle in ("ajoutes", "modifies", "supprimes"):
                for d in r.diff.get(cle, []):
                    print(f"  {cle[:-1]} {d['objet']}" + (f"{deux_points()}{', '.join(d['champs'])}" if d.get("champs") else ""))
        elif r.diff:
            print(f"  {traduit(resume_diff(r.diff))}")
    return 0


def _revision_et_page(session, args):
    from tableau.db.depot_projets import revision_par_indice
    from tableau.db.depot_schemas import page_par_nom
    from tableau.db.projets import StatutRevision

    projet = _projet(session, args)
    if args.indice:
        r = revision_par_indice(projet, args.indice)
    else:  # la dernière révision figée
        r = next((x for x in reversed(projet.revisions) if x.statut is StatutRevision.FIGEE), None)
        if r is None:
            raise ValueError(msg("cli.revision.sans_figee", code=projet.code))
    return r, (page_par_nom(session, projet, args.page) if args.page else None)


def _signer(session, args, etape: str) -> int:
    from tableau.db.revisions_pages import signer, texte_signature

    r, page = _revision_et_page(session, args)
    cible = signer(session, r, etape, page, args.initiales)
    quoi = (msg("cli.revision.signer.page", page=cible.nom, indice=cible.affichage) if page is not None
            else msg("cli.revision.signer.revision", indice=r.indice or r.numero))
    par, le = getattr(cible, f"{etape}_par"), getattr(cible, f"{etape}_le")
    print(tr("cli.revision.signer.signee", quoi=quoi, etape=msg("cli.revision.verifiee") if etape == "verifie" else msg("cli.revision.validee"),
             signature=texte_signature(par, le)))
    return 0


@_ecrire
def cmd_revision_verifier(session, args) -> int:
    """« Vérifié par / le » d'une révision figée ou d'une de ses pages (droit `revision.verifier`)."""
    return _signer(session, args, "verifie")


@_ecrire
def cmd_revision_valider(session, args) -> int:
    """« Validé par / le », après la vérification (droit `revision.valider`)."""
    return _signer(session, args, "valide")


@_ecrire
def cmd_revision_pages(session, args) -> int:
    """Révisions de page : l'indice propre à chaque page, son historique, sa vérification et sa validation."""
    from tableau.db.depot_schemas import nom_page, pages
    from tableau.db.nuages import nuages_du_projet
    from tableau.db.revisions_pages import historique, indice_page, texte_signature

    projet = _projet(session, args)
    liste = pages(session, projet)
    hist = historique(projet, liste)
    nuages = nuages_du_projet(session, projet)
    for p in liste:
        if args.page and nom_page(p) != args.page:
            continue
        entrees = hist.get(p.id, [])
        en_cours = tr("cli.revision.pages.modifiee", indice=nuages[p.id]["indice"]) if p.id in nuages else ""
        print(f"{nom_page(p)}  " + tr("cli.revision.pages.indice", indice=indice_page(entrees) or "-") + en_cours)
        for e in entrees:
            r = e.revision
            sig = "".join(f", {traduit(nom)} {texte_signature(par, le)}" for nom, par, le in (
                (msg("cli.revision.verifiee"), e.verifie_par, e.verifie_le), (msg("cli.revision.validee"), e.valide_par, e.valide_le)) if par)
            print(f"  {e.affichage}  " + tr("cli.revision.pages.revision", indice=r.indice or r.numero) + f"  {r.date_revision}  {e.description_affichee}"
                  + (f"  ({tr('cli.revision.motif', motif=e.motif)})" if e.motif else "")
                  + (f"  [{', '.join(e.champs)}]" if e.champs else "") + sig)
    return 0


@_ecrire
def cmd_revision_decrire(session, args) -> int:
    """Description et motif de la modification d'une page dans une révision figée (« Revisionsdaten nachbearbeiten »
    d'EPLAN) ; droit `revision.figer`."""
    from tableau.db.revisions_pages import modifier_donnees_page

    r, page = _revision_et_page(session, args)
    e = modifier_donnees_page(session, r, page, args.description, args.motif)
    print(tr("cli.revision.decrire.fait", page=e.nom, indice=e.affichage, description=e.description_affichee)
          + (f"  ({tr('cli.revision.motif', motif=e.motif)})" if e.motif else ""))
    return 0


# --- commentaires ------------------------------------------------------------------------------


_FORMES_COMMENTAIRE = {"texte": "cli.commentaire.forme.texte", "rectangle": "cli.commentaire.forme.rectangle",
                       "polygone": "cli.commentaire.forme.polygone"}
_STATUTS_COMMENTAIRE = {"aucun": "cli.commentaire.statut.aucun", "en_cours": "cli.commentaire.statut.en_cours",
                        "accepte": "cli.commentaire.statut.accepte", "rejete": "cli.commentaire.statut.rejete",
                        "annule": "cli.commentaire.statut.annule", "termine": "cli.commentaire.statut.termine"}


def _commentaire_ligne(c) -> str:
    from tableau.db.commentaires import en_dict

    d = en_dict(c)
    ligne = (f"{d['id'][:8]}  {d['page_nom']}  {tr(_FORMES_COMMENTAIRE[d['forme']])}  {d['auteur']}  "
             f"[{tr(_STATUTS_COMMENTAIRE[d['statut']])}]  {d['texte']}")
    for rep in d["reponses"]:
        ligne += f"\n    ↳ {rep['auteur']} {rep['le'][:16]}{deux_points()}{rep['texte']}"
    return ligne


def _commentaire(session, args):
    from tableau.db.commentaires import commentaires

    projet = _projet(session, args)
    trouves = [c for c in commentaires(session, projet) if str(c.id).startswith(args.id)]
    if len(trouves) != 1:
        raise ValueError(msg("cli.commentaire.introuvable" if not trouves else "cli.commentaire.ambigu", id=args.id))
    return trouves[0]


@_ecrire
def cmd_commentaire_ajouter(session, args) -> int:
    from tableau.db.commentaires import ajouter_commentaire
    from tableau.db.depot_schemas import page_par_nom

    projet = _projet(session, args)
    points = [[float(v) for v in p.split(",")] for p in args.points.split(";")] if args.points else None
    c = ajouter_commentaire(session, page_par_nom(session, projet, args.page), args.texte, args.x, args.y, args.forme,
                            args.largeur, args.hauteur, points, args.statut)
    print(tr("cli.commentaire.ajoute", id=str(c.id)[:8], page=args.page))
    return 0


@_ecrire
def cmd_commentaire_lister(session, args) -> int:
    from tableau.db.commentaires import commentaires
    from tableau.db.depot_schemas import page_par_nom

    projet = _projet(session, args)
    page = page_par_nom(session, projet, args.page) if args.page else None
    liste = commentaires(session, projet, page, args.statut)
    if not liste:
        print(tr("cli.commentaire.aucun"))
    for c in liste:
        print(_commentaire_ligne(c))
    return 0


@_ecrire
def cmd_commentaire_modifier(session, args) -> int:
    from tableau.db.commentaires import modifier_commentaire

    c = modifier_commentaire(session, _commentaire(session, args), args.texte, args.statut)
    print(_commentaire_ligne(c))
    return 0


@_ecrire
def cmd_commentaire_repondre(session, args) -> int:
    from tableau.db.commentaires import repondre

    print(_commentaire_ligne(repondre(session, _commentaire(session, args), args.texte)))
    return 0


@_ecrire
def cmd_commentaire_supprimer(session, args) -> int:
    from tableau.db.commentaires import supprimer_commentaire, supprimer_commentaires
    from tableau.db.depot_schemas import page_par_nom

    if args.id:
        supprimer_commentaire(session, _commentaire(session, args))
        n = 1
    elif args.tous or args.statut or args.page:
        projet = _projet(session, args)
        n = supprimer_commentaires(session, projet, page_par_nom(session, projet, args.page) if args.page else None, args.statut)
    else:
        raise ValueError(msg("cli.commentaire.supprimer.quoi"))
    print(tr("cli.commentaire.supprimes", n=n))
    return 0


@_ecrire
def cmd_commentaire_importer(session, args) -> int:
    """Annotations d'un PDF relu → commentaires (« Kommentare importieren » d'EPLAN)."""
    from pathlib import Path

    from tableau.db.commentaires import importer_pdf

    r = importer_pdf(session, _projet(session, args), Path(args.fichier).read_bytes(), args.remplacer)
    print(tr("cli.commentaire.importes", **r))
    return 0


@_ecrire
def cmd_revision_nuages(session, args) -> int:
    """Nuages de révision : zones modifiées depuis la dernière révision figée, et réglage d'affichage."""
    from tableau.db.depot_schemas import nom_page, pages
    from tableau.db.nuages import nuages_actifs, nuages_du_projet

    projet = _projet(session, args)
    if args.afficher or args.masquer:
        projet.nuages_revision = bool(args.afficher)
        session.flush()
    nuages = nuages_du_projet(session, projet)
    etat = msg("cli.revision.nuages.affiches") if nuages_actifs(projet) else msg("cli.revision.nuages.masques")
    if not nuages:
        print(tr("cli.revision.nuages.aucun", etat=etat))
        return 0
    total = sum(len(n["zones"]) for n in nuages.values())
    print(tr("cli.revision.nuages.total", n=total, pages=len(nuages), indice=next(iter(nuages.values()))["indice"], etat=etat))
    for p in pages(session, projet):
        n = nuages.get(p.id)
        if n is None or (args.page and nom_page(p) != args.page):
            continue
        champs = ", ".join(n["champs"]) or "position"
        print(tr("cli.revision.nuages.page", page=nom_page(p), n=len(n["zones"]), champs=champs))
        for x0, y0, x1, y1 in n["zones"]:
            print(f"    {x0:g},{y0:g} → {x1:g},{y1:g} mm")
    return 0


@_ecrire
def cmd_revision_comparer(session, args) -> int:
    """Comparaison de deux révisions figées, ou d'un état avec un autre projet (Projektvergleich)."""
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.instantane import comparer, etat, lignes_diff, resume_diff

    projet = _projet(session, args)
    autre = projet
    if args.autre_projet:
        autre = projet_par_code(session, profil_par_code(session, args.autre_profil or args.profil), args.autre_projet)
    a, titre_a = etat(session, projet, args.de)
    b, titre_b = etat(session, autre, args.a)
    diff = comparer(a, b)
    print(f"{traduit(titre_a)} → {traduit(titre_b)}{deux_points()}{traduit(resume_diff(diff))}")
    for l in lignes_diff(diff):
        valeurs = " ".join(x for x in (l["avant"], "→" if l["avant"] and l["apres"] else "", l["apres"]) if x)
        print(f"  {l['nature']:9} {l['objet']}" + (f" · {l['champ']}" if l["champ"] else "")
              + (f"{deux_points()}{valeurs}" if valeurs else ""))
    return 0


# --- exports -----------------------------------------------------------------------------------


@_ecrire
def cmd_exporter(session, args) -> int:
    from tableau.cli import _afficher
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_projets import moteur_projet
    from tableau.exports.contexte import contexte
    from tableau.exports.moteur import ErreurExport, ecrire

    projet = _projet(session, args)
    g = next((x for x in moteur_projet(projet).standard.exports if x.code == args.gabarit), None)
    if g is None:
        raise ErreurDepot(msg("refus.cli_projets.cmd_exporter", gabarit=args.gabarit, numero=projet.version_standard.numero))
    options = {**g.options, **{k: {"true": True, "oui": True, "false": False, "non": False}.get(v.lower(), v)
                               for k, v in _kv(args.option).items()}}
    ctx = contexte(session, projet, g.type, args.structure, options)
    formats = [args.format] if args.format else g.formats
    for f in formats:
        try:
            print(tr("cli.ecrit", fichier=ecrire(g, ctx, args.sortie, f)))
        except ErreurExport as exc:
            raise ErreurDepot(exc.args[0] if exc.args else str(exc)) from exc
    if ctx.get("constats"):
        from tableau.constats import Constat, Gravite

        _afficher([Constat(Gravite(c["gravite"]), c["regle"], c["message"], c["objet"]) for c in ctx["constats"]])
    return 0


# --- rapports en pages, PDF ----------------------------------------------------------------------


def _rapport(session, args):
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_rapports import rapports

    liste = rapports(session, _projet(session, args))
    if not 1 <= args.rang <= len(liste):
        raise ErreurDepot(msg("refus.cli_projets.rapport", rang=args.rang, n=len(liste)))
    return liste[args.rang - 1]


@_ecrire
def cmd_rapport_ajouter(session, args) -> int:
    from tableau.db.depot_rapports import ajouter_rapport

    r = ajouter_rapport(session, _projet(session, args), args.formulaire, args.numero, args.structure, args.filtre,
                        args.decoupage)
    print(tr("cli.rapport.ajouter.ajoute", formulaire=r.formulaire, pages=f"{r.structure or ''}/{r.numero}"))
    return 0


@_ecrire
def cmd_rapport_lister(session, args) -> int:
    from tableau.db.depot_rapports import rapports
    from tableau.db.depot_schemas import nom_page

    for i, r in enumerate(rapports(session, _projet(session, args)), 1):
        pages = sorted(r.pages, key=lambda p: p.ordre)
        etendue = (f"{nom_page(pages[0])} … {pages[-1].numero}" if len(pages) > 1
                   else (nom_page(pages[0]) if pages else tr("cli.rapport.lister.aucune_page")))
        quand = r.genere_le.strftime("%d.%m.%Y %H:%M") if r.genere_le else tr("cli.rapport.lister.jamais")
        print(f"{i:>3}  {r.formulaire:<18} " + tr("cli.rapport.lister.ligne", filtre=f"{r.filtre or '-':<10}", n=len(pages), etendue=etendue,
                                                  quand=quand) + (tr("cli.rapport.lister.fige") if r.fige else "")
              + (tr("cli.rapport.lister.decoupage", decoupage=r.decoupage) if r.decoupage else ""))
    return 0


@_ecrire
def cmd_rapport_decouper(session, args) -> int:
    from tableau.db.depot_rapports import regler_decoupage

    r = regler_decoupage(session, _rapport(session, args), args.decoupage)
    print(tr("cli.rapport.decouper.fait", formulaire=r.formulaire, decoupage=r.decoupage or tr("cli.rapport.decoupage.aucun")))
    return 0


@_ecrire
def cmd_rapport_generer(session, args) -> int:
    from tableau.db.depot_rapports import actualiser, generer, rapports

    if args.rang is None:
        p = _projet(session, args)
        actualiser(session, p)
        liste = rapports(session, p)
    else:
        liste = [_rapport(session, args)]
        generer(session, liste[0])
    for r in liste:
        print(tr("cli.rapport.generer.pages", formulaire=r.formulaire, n=len(r.pages)))
    return 0


def _rapport_lignes(session, args) -> int:
    from tableau.db.depot_projets import appareil_par_repere
    from tableau.db.depot_rapports import lignes_de_l_appareil

    p = _projet(session, args)
    ap = appareil_par_repere(p, args.repere)
    lignes = lignes_de_l_appareil(session, p, ap.repere)
    for x in lignes:
        print(f"{x['nom']:<24} " + tr("cli.automate.mnemoniques.ligne", ligne=f"{x['ligne'] + 1:>3}") + f"  {x['titre'] or x['formulaire'] or ''}")
    if not lignes:
        print(tr("cli.rapport.lignes.aucune", repere=ap.repere))
    return 0


cmd_rapport_lignes = _ecrire(_rapport_lignes)


@_ecrire
def cmd_rapport_supprimer(session, args) -> int:
    from tableau.db.depot_rapports import supprimer_rapport

    r = _rapport(session, args)
    n = len(r.pages)
    supprimer_rapport(session, r)
    print(tr("cli.rapport.supprimer.supprime", formulaire=r.formulaire, n=n))
    return 0


@_ecrire
def cmd_rapport_integrer(session, args) -> int:
    """Rapport intégré (« eingebettete Auswertung » d'EPLAN) : le tableau d'un formulaire posé dans une page."""
    from tableau.db.depot_rapports import lignes_visibles
    from tableau.db.depot_schemas import ajouter_objet, nom_page, page_par_nom

    pg = page_par_nom(session, _projet(session, args), args.page)
    o = ajouter_objet(session, pg, "rapport", args.x, args.y, args.formulaire, args.largeur, args.hauteur, filtre=args.filtre)
    montrees, total = lignes_visibles(o.donnees, o.hauteur)
    print(tr("cli.rapport.integrer.pose", formulaire=o.contenu, page=nom_page(pg), x=Nombre(o.x), y=Nombre(o.y), n=total)
          + (tr("cli.rapport.integres.manquantes", n=total - montrees) if montrees < total else ""))
    return 0


def _rapport_integres(session, args) -> int:
    from tableau.db.depot_rapports import lignes_visibles, rapports_integres
    from tableau.db.depot_schemas import nom_page

    liste = rapports_integres(session, _projet(session, args))
    for i, o in enumerate(liste, 1):
        montrees, total = lignes_visibles(o.donnees, o.hauteur)
        print(f"{i:>3}  {o.contenu or '':<18} " + tr("cli.rapport.integres.ligne", page=nom_page(o.page), filtre=f"{o.filtre or '-':<10}",
                                                     x=Nombre(o.x), y=Nombre(o.y), n=total)
              + (tr("cli.rapport.integres.manquantes", n=total - montrees) if montrees < total else ""))
    if not liste:
        print(tr("cli.rapport.integres.aucun"))
    return 0


cmd_rapport_integres = _ecrire(_rapport_integres)


@_ecrire
def cmd_rapport_retirer_integre(session, args) -> int:
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_rapports import rapports_integres
    from tableau.db.depot_schemas import nom_page, supprimer

    liste = rapports_integres(session, _projet(session, args))
    if not 1 <= args.rang <= len(liste):
        raise ErreurDepot(msg("refus.cli_projets.rapport_integre", rang=args.rang, n=len(liste)))
    o = liste[args.rang - 1]
    texte = tr("cli.rapport.retirer_integre.retire", formulaire=o.contenu or "", page=nom_page(o.page))
    supprimer(session, o)
    print(texte)
    return 0


_ETATS_MODELE = {"ajoute": "rapports.modele.etat.ajoute", "existe": "rapports.modele.etat.existe",
                 "remplace": "rapports.modele.etat.remplace", "formulaire_absent": "rapports.modele.etat.formulaire_absent",
                 "cree": "rapports.modele.etat.cree", "actualise": "rapports.modele.etat.actualise",
                 "fige": "rapports.modele.etat.fige"}
"""État d'un modèle après un import ou une génération → texte traduit."""


def _pages_modele(m) -> str:
    return f"{m.structure or ''}/{m.numero}"


@_ecrire
def cmd_rapport_modele_ajouter(session, args) -> int:
    from tableau.db.depot_rapports import creer_modele

    m = creer_modele(session, _projet(session, args), args.nom, args.formulaire, args.numero, args.structure, args.filtre,
                     args.decoupage)
    print(tr("cli.rapport.modele.ajoute", nom=m.nom, formulaire=m.formulaire, pages=_pages_modele(m)))
    return 0


@_ecrire
def cmd_rapport_modele_depuis(session, args) -> int:
    from tableau.db.depot_rapports import modele_depuis_rapport

    m = modele_depuis_rapport(session, _rapport(session, args), args.nom)
    print(tr("cli.rapport.modele.ajoute", nom=m.nom, formulaire=m.formulaire, pages=_pages_modele(m)))
    return 0


@_ecrire
def cmd_rapport_modele_lister(session, args) -> int:
    from tableau.db.depot_rapports import modeles, rapport_du_modele

    liste = modeles(session, _projet(session, args))
    if not liste:
        print(tr("cli.rapport.modele.aucun"))
    for m in liste:
        r = rapport_du_modele(session, m)
        suite = tr("cli.rapport.modele.avec_rapport", n=len(r.pages)) if r else tr("cli.rapport.modele.sans_rapport")
        print(tr("cli.rapport.modele.ligne", nom=f"{m.nom:<12}", formulaire=f"{m.formulaire:<18}", pages=_pages_modele(m),
                 filtre=m.filtre or "-", decoupage=m.decoupage or tr("cli.rapport.decoupage.aucun"), rapport=suite))
    return 0


@_ecrire
def cmd_rapport_modele_supprimer(session, args) -> int:
    from tableau.db.depot_rapports import modele_par_nom, supprimer_modele

    m = modele_par_nom(session, _projet(session, args), args.nom)
    supprimer_modele(session, m)
    print(tr("cli.rapport.modele.supprime", nom=args.nom))
    return 0


@_ecrire
def cmd_rapport_modele_exporter(session, args) -> int:
    from pathlib import Path

    from tableau.db.depot_rapports import exporter_modeles, modeles

    p = _projet(session, args)
    Path(args.fichier).write_bytes(exporter_modeles(session, p))
    print(tr("cli.rapport.modele.exporte", n=len(modeles(session, p)), fichier=args.fichier))
    return 0


@_ecrire
def cmd_rapport_modele_importer(session, args) -> int:
    from pathlib import Path

    from tableau.db.depot_rapports import importer_modeles

    for x in importer_modeles(session, _projet(session, args), Path(args.fichier).read_bytes(), args.remplacer):
        print(tr("cli.rapport.modele.importe", nom=x["nom"], etat=tr(_ETATS_MODELE[x["etat"]])))
    return 0


@_ecrire
def cmd_rapport_modele_generer(session, args) -> int:
    from tableau.db.depot_rapports import generer_depuis_modeles, modele_par_nom

    p = _projet(session, args)
    choisis = [modele_par_nom(session, p, n) for n in args.noms] if args.noms else None
    faits = generer_depuis_modeles(session, p, choisis)
    if not faits:
        print(tr("cli.rapport.modele.aucun"))
    for x in faits:
        print(tr("cli.rapport.modele.genere", nom=x["modele"].nom, etat=tr(_ETATS_MODELE[x["etat"]]), n=x["pages"]))
    return 0


@_ecrire
def cmd_rapport_figer(session, args) -> int:
    from tableau.db.depot_rapports import figer_rapport

    r = figer_rapport(session, _rapport(session, args), not args.degeler)
    print(tr("cli.rapport.figer.fige" if r.fige else "cli.rapport.figer.degele", formulaire=r.formulaire, n=len(r.pages)))
    return 0


# --- annuler / rétablir (pile de l'utilisateur, la même que celle de l'éditeur) ----------------------------------


def _rejeu(session, args, sens: str) -> int:
    """Annule (ou rétablit) les `--nombre` dernières opérations de l'acteur dans le projet, qu'elles viennent de la
    ligne de commande ou de l'éditeur. Conflit (objet changé depuis par un autre, ou devenu illisible) : ce qui est
    déjà fait est gardé, la pile est vidée jusqu'à l'opération refusée, comme dans l'éditeur."""
    from tableau.db import annulation as an
    from tableau.db.depot import ErreurDepot

    p = _projet(session, args)
    faites = 0
    for _ in range(max(1, args.nombre)):
        try:
            op = (an.annuler if sens == "annuler" else an.retablir)(session, p.id, args.acteur)
        except an.ConflitAnnulation as exc:
            an.oublier_jusqua(session, exc.operation)
            session.commit()
            print(traduit(msg("cli.refuse", texte=texte_erreur(exc))), file=sys.stderr)
            print(tr("cli.annulation.pile_videe"), file=sys.stderr)
            return 1
        except ErreurDepot as exc:
            if not faites:
                raise
            session.commit()  # refus (rien de plus à annuler, verrou…) après au moins une : ce qui est fait reste
            print(traduit(msg("cli.refuse", texte=texte_erreur(exc))), file=sys.stderr)
            break
        faites += 1
        print(tr("cli.annulation.annuler" if sens == "annuler" else "cli.annulation.retablir",
                 texte=an.texte_operation(op.libelle or {})))
    return 0


@_ecrire
def cmd_annuler(session, args) -> int:
    return _rejeu(session, args, "annuler")


@_ecrire
def cmd_retablir(session, args) -> int:
    return _rejeu(session, args, "retablir")


@_ecrire
def cmd_historique(session, args) -> int:
    """Pile d'annulation de l'acteur dans le projet, la plus récente d'abord : ce que `annuler` et `retablir` feraient."""
    from tableau.db import annulation as an
    from tableau.db.depot_schemas import nom_page
    from tableau.db.schemas import Page

    if not args.acteur:
        print(traduit(msg("cli.acteur_requis")), file=sys.stderr)
        return 2
    p = _projet(session, args)
    liste = an.operations(session, p.id, args.acteur)
    for o in liste:
        page = session.get(Page, uuid_de(o["page"])) if o["page"] else None
        quand = _heure_locale(o["horodatage"])
        etat = tr("cli.annulation.etat.faite" if o["etat"] == "faite" else "cli.annulation.etat.annulee")
        print(f"{o['sequence']:>4}  {etat:<12} {traduit(an.texte_operation(o['libelle']))}  {quand}"
              + (f"  {nom_page(page)}" if page is not None else ""))
    h = an.historique(session, p.id, args.acteur)
    print(tr("cli.annulation.historique.bilan", n=h["profondeur"], r=len(liste) - h["profondeur"], max=h["max"]))
    return 0


# --- rechercher / remplacer (« Suchen », « Ersetzen » d'EPLAN) ------------------------------------------------------


def _options_recherche(session, args, p) -> dict:
    from tableau.db.depot_schemas import page_par_nom

    return {"casse": args.casse, "mot_entier": args.mot_entier, "categories": args.categorie or None,
            "pages": None if not args.page else [page_par_nom(session, p, x) for x in args.page]}


def _ligne_resultat(r) -> str:
    from tableau.db.depot_schemas import nom_page

    page = f"  {nom_page(r.page)}" if r.page is not None and r.page.id != getattr(r.objet, "id", None) else ""
    return tr("cli.recherche.ligne", nom=r.nom, champ=r.champ, valeur=r.valeur, page=page)


@_ecrire
def cmd_rechercher(session, args) -> int:
    """Valeurs du projet où se trouve le terme : repères, textes de fonction, propriétés, textes libres, numéros de
    liaison, potentiels, pages, révisions (lecture)."""
    from tableau.db.recherche import MAX_RESULTATS, en_csv, rechercher

    p = _projet(session, args)
    r = rechercher(session, p, args.terme, tri=args.tri, **_options_recherche(session, args, p))
    if args.csv:
        sys.stdout.write(en_csv(r.resultats).removeprefix("\ufeff"))
        if r.tronquee:
            print(tr("cli.recherche.tronquee", n=MAX_RESULTATS), file=sys.stderr)
        return 0
    for x in r.resultats:
        print((f"{x.id}  " if args.ids else "") + _ligne_resultat(x)
              + (tr("cli.recherche.non_modifiable", raison=traduit(x.raison)) if x.raison else ""))
    print(tr("cli.recherche.bilan", n=len(r.resultats)) if r.resultats else tr("cli.recherche.aucun"))
    if r.tronquee:
        print(tr("cli.recherche.tronquee", n=MAX_RESULTATS), file=sys.stderr)
    return 0


@_ecrire
def cmd_remplacer(session, args) -> int:
    """Remplace le terme dans les résultats (`--resultat` : ceux choisis, ids de `rechercher --ids`) : une opération
    annulable (`tableau annuler`) ; les objets refusés (droit, verrou, révision…) sont listés."""
    from tableau.db.recherche import remplacer, resultats_par_id

    p = _projet(session, args)
    ids = resultats_par_id(args.resultat) if args.resultat else None
    r = remplacer(session, p, args.terme, args.remplacement, ids=ids, **_options_recherche(session, args, p))
    for x, apres in r.remplaces:
        print(tr("cli.remplacer.fait", nom=x.nom, champ=x.champ, avant=x.valeur, apres=apres))
    for x, raison in r.refuses:
        print(tr("cli.remplacer.refuse", nom=x.nom, champ=x.champ, raison=traduit(raison)), file=sys.stderr)
    print(tr("cli.remplacer.bilan", n=len(r.remplaces), r=len(r.refuses)))
    if args.simuler:
        session.rollback()
        print(tr("cli.remplacer.simulation"))
    return 0


def uuid_de(texte: str):
    import uuid

    return uuid.UUID(texte)


def _heure_locale(texte: str | None) -> str:
    """Horodatage gardé (UTC ; sans fuseau en SQLite) → « 20.11.2026 14:03 » à l'heure du poste."""
    from datetime import UTC, datetime

    if not texte:
        return ""
    d = datetime.fromisoformat(texte)
    return (d if d.tzinfo else d.replace(tzinfo=UTC)).astimezone().strftime("%d.%m.%Y %H:%M")


@_ecrire
def cmd_pdf(session, args) -> int:
    from pathlib import Path

    from tableau.exports.pdf import exporter_pdf, exporter_pdf_documents, nom_fichier_pdf

    p = _projet(session, args)
    options = {"nuages": False if args.sans_nuages else None, "signets": args.signets, "zoom": args.zoom,
               "appareils": args.signets_appareils, "pdfa": args.pdfa, "langue": args.langue,
               "couleur": args.couleur}
    sortie = Path(args.sortie)
    if args.documents is not None:  # zip : le PDF et les documents liés
        dossier = args.documents or (None if p.profil.dossier else Path.cwd())
        contenu, rapport = exporter_pdf_documents(session, p, args.structure, args.page or None, dossier, absolus=True,
                                                  **options)
        if sortie.is_dir():
            sortie = sortie / (nom_fichier_pdf(p, args.structure, args.langue).removesuffix(".pdf") + ".zip")
        sortie.write_bytes(contenu)
        print(tr("cli.pdf.documents", fichier=sortie, n=len(rapport.fichiers)))
        for cible in rapport.absents:
            print(tr("cli.pdf.introuvable", cible=cible))
        for cible in rapport.refuses:
            print(tr("cli.pdf.refuse", cible=cible))
        return 0
    contenu = exporter_pdf(session, p, args.structure, args.page or None, liens=not args.sans_liens, **options)
    if sortie.is_dir():
        sortie = sortie / nom_fichier_pdf(p, args.structure, args.langue)
    sortie.write_bytes(contenu)
    print(tr("cli.ecrit", fichier=sortie))
    return 0


def cmd_api(args) -> int:
    try:
        import uvicorn
    except ImportError:
        print(tr("cli.api.extra_api"), file=sys.stderr)
        return 1
    from tableau.api import creer_app

    authentifie = args.authentification == "mot_de_passe"
    if authentifie and args.acteur:
        print(tr("cli.api.acteur_authentifie"), file=sys.stderr)
        return 2
    if args.ecriture and not authentifie and not args.acteur:
        print(tr("cli.api.acteur_ecriture"), file=sys.stderr)
        return 2
    emetteur = args.oidc_emetteur or os.environ.get("TABLEAU_OIDC_EMETTEUR")
    if emetteur and not authentifie:  # erreur d'arguments : dite avant d'ouvrir (ou de créer) la base
        print(tr("cli.api.oidc_mot_de_passe"), file=sys.stderr)
        return 2
    if not authentifie and args.hote not in ("127.0.0.1", "localhost", "::1"):
        print(tr("cli.api.sans_authentification", hote=args.hote, port=args.port, acteur=args.acteur or msg("cli.api.lecture")),
              file=sys.stderr)
    from tableau.db.base import creer_moteur, url_base
    from tableau.db.migrer import verifier_revision

    moteur = creer_moteur(args.db or url_base())
    try:  # base d'une version antérieure : refus au démarrage (main), pas une erreur 500 à chaque requête
        verifier_revision(moteur)
    finally:
        moteur.dispose()
    if authentifie:
        from tableau.cli import _session
        from tableau.db.acces import gestion_active

        with _session(args) as s:
            if not gestion_active(s):
                print(tr("cli.api.gestion_inactive"), file=sys.stderr)
    from datetime import timedelta

    oidc = None
    if emetteur:
        try:
            import jwt  # noqa: F401
        except ImportError:
            print(tr("cli.api.extra_oidc"), file=sys.stderr)
            return 1
        from tableau.oidc import ConfigOIDC, FournisseurOIDC

        client = args.oidc_client or os.environ.get("TABLEAU_OIDC_CLIENT")
        if not client:
            print(tr("cli.api.oidc_client"), file=sys.stderr)
            return 2
        try:
            config = ConfigOIDC.depuis_environnement(
                emetteur, client, args.oidc_secret_env, redirection=args.oidc_redirection, portees=args.oidc_portees,
                correspondance=args.oidc_correspondance, revendication=args.oidc_revendication,
                creer=args.oidc_creer, nom=args.oidc_nom)
        except ValueError as exc:
            print(traduit(msg("cli.refuse", texte=texte_erreur(exc))), file=sys.stderr)
            return 2
        oidc = FournisseurOIDC(config)
        print(tr("cli.api.oidc", emetteur=config.emetteur, client=config.client,
                 genre=msg("cli.api.oidc.confidentiel", variable=args.oidc_secret_env) if config.secret else msg("cli.api.oidc.public"),
                 creer=msg("cli.api.oidc.creer") if config.creer else ""))
    duree = timedelta(hours=args.duree_session) if args.duree_session else None
    print(tr("cli.api.editeur", url=f"http://{args.hote}:{args.port}/editeur/",
             lecture=msg("cli.api.lecture_seule") if not args.ecriture else "",
             connexion=(msg("cli.api.connexion_oidc") if oidc else msg("cli.api.connexion")) if authentifie else ""))
    # En-tête Host accepté : hôtes locaux, hôte d'écoute (sauf « toutes les interfaces ») et noms ajoutés.
    hotes = os.environ.get("TABLEAU_HOTES_AUTORISES", "").replace(",", " ").split()
    hotes += [h for v in (args.hote_autorise or []) for h in v.replace(",", " ").split()]
    if args.hote not in ("0.0.0.0", "::", ""):
        hotes.append(args.hote)
    elif not hotes:
        print(tr("cli.api.hotes_ecoute", hote=args.hote), file=sys.stderr)
    app = creer_app(args.db, args.acteur, args.ecriture, args.authentification,
                    True if args.cookie_securise else None, duree, oidc, hotes)
    from tableau.db import evenements

    class Serveur(uvicorn.Server):
        """Ctrl+C ferme aussi les flux en direct des éditeurs ouverts, sans quoi l'arrêt attendait sans fin."""

        def handle_exit(self, sig, frame) -> None:
            super().handle_exit(sig, frame)
            evenements.DIFFUSEUR.arreter()

    Serveur(uvicorn.Config(app, host=args.hote, port=args.port, proxy_headers=True)).run()
    return 0


# --- dictionnaire de traduction ------------------------------------------------------------------


@_ecrire
def cmd_dictionnaire_lister(session, args) -> int:
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_bibliotheque import entrees_dictionnaire

    profil = profil_par_code(session, args.profil)
    entrees = entrees_dictionnaire(session, profil)
    for e in entrees:
        cibles = ", ".join(f"{l}{deux_points()}{t}" for l, t in sorted(e.textes.items()))
        print(f"[{e.langue}] {e.source}  →  {cibles or tr('cli.dictionnaire.lister.aucune')}")
    print(tr("cli.dictionnaire.lister.total", n=len(entrees)))
    return 0


@_ecrire
def cmd_dictionnaire_exporter(session, args) -> int:
    """Écrit le csv des textes du projet à traduire (`langue;texte;<langue cible>…`)."""
    from pathlib import Path

    from tableau.db.depot_bibliotheque import dictionnaire_du_profil
    from tableau.db.traduction import langues_du_projet, lignes_a_traduire
    from tableau.traduction import exporter_csv

    p = _projet(session, args)
    langues = args.langue or langues_du_projet(p)
    d = dictionnaire_du_profil(session, p.profil)
    lignes = lignes_a_traduire(session, p, d, langues, manquants_seulement=not args.tous, segment=args.segment,
                               separateurs=args.separateurs)
    contenu = exporter_csv(lignes, [l for l in langues if l != p.langue] or langues)
    if args.fichier:
        Path(args.fichier).write_text(contenu, encoding="utf-8-sig")
        print(tr("cli.dictionnaire.exporter.ecrits", n=len(lignes), fichier=args.fichier))
    else:
        print(contenu, end="")
    return 0


@_ecrire
def cmd_dictionnaire_tester(session, args) -> int:
    """« Testeingabe » d'EPLAN : traduit un texte isolé avec les réglages du projet, sans rien écrire."""
    from tableau.db.depot_bibliotheque import dictionnaire_du_profil
    from tableau.db.traduction import tester_saisie

    p = _projet(session, args)
    lignes = tester_saisie(p, dictionnaire_du_profil(session, p.profil), args.texte, args.source, args.langue or None)
    for x in lignes:
        if x["texte"] is not None:
            print(f"{x['langue']}{deux_points()}{x['texte']}")
        else:
            print(tr("cli.dictionnaire.tester.absent", langue=x["langue"], manquants=", ".join(x["manquants"])))
    if not lignes:
        print(tr("cli.dictionnaire.tester.aucune_langue"))
    return 0 if lignes and all(x["texte"] is not None for x in lignes) else 1


def cmd_dictionnaire_importer(args) -> int:
    """Lit un csv complété et l'écrit dans le dictionnaire du profil sur disque (YAML à recharger)."""
    from pathlib import Path

    import yaml

    from tableau.ecriture_yaml import texte_yaml
    from tableau.traduction import ErreurDictionnaire, fusionner_import, importer_csv, normaliser

    contenu = Path(args.fichier).read_text(encoding="utf-8-sig")
    try:
        entrees = importer_csv(contenu)
    except ErreurDictionnaire as exc:
        print(tr("cli.dictionnaire.importer.refuse", texte=texte_erreur(exc)), file=sys.stderr)
        return 1
    cible = Path(args.sortie) if args.sortie else Path(args.dossier) / "bibliotheque" / "dictionnaire.yaml"
    existantes: dict[tuple[str, str], dict] = {}
    if cible.is_file():
        for e in (yaml.safe_load(cible.read_text(encoding="utf-8")) or {}).get("traductions", []):
            existantes[(e["langue"], normaliser(e["source"]))] = e
    bilan = fusionner_import(existantes, entrees, nouvelles=not args.sans_nouvelles, mode=args.existantes)
    sortie = {"traductions": [existantes[c] for c in sorted(existantes)]}
    cible.parent.mkdir(parents=True, exist_ok=True)
    cible.write_text(texte_yaml(sortie, largeur=None), encoding="utf-8")
    print(tr("cli.dictionnaire.importer.bilan", fichier=cible, n=len(sortie["traductions"]), ajoutees=bilan.ajoutees,
             completees=bilan.completees))
    if bilan.ignorees:
        print(tr("cli.dictionnaire.importer.ignorees", n=bilan.ignorees))
    print(tr("cli.dictionnaire.importer.recharger", dossier=args.dossier))
    return 0


# --- parseur -------------------------------------------------------------------------------------


def _options_segment(x) -> None:
    """Réglage « Segment » de la traduction d'EPLAN, à la place de celui du standard."""
    x.add_argument("--segment", choices=("entree", "phrase", "mot"),
                   help="entrée entière, phrase ou mot ; défaut : réglage `traduction` du standard")
    x.add_argument("--separateurs", help="séparateurs de mots supplémentaires en segment mot (« -/ »)")


def ajouter_commandes(s) -> None:
    projet = s.add_parser("projet", help="projets : création, contrôle, échange XML, traduction").add_subparsers(dest="action", required=True)
    x = projet.add_parser("creer", help="créer un projet dans un profil")
    for a in ("profil", "code", "titre"):
        x.add_argument(a)
    x.add_argument("--langue")
    x.add_argument("--propriete", action="append", metavar="cle=valeur")
    x.set_defaults(fn=cmd_projet_creer, ecrit=True)
    x = projet.add_parser("modifier", help="propriétés du projet (« Projekteigenschaften » d'EPLAN) : titre, propriétés libres")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--titre")
    x.add_argument("--propriete", action="append", metavar="cle=valeur", help="valeur vide : propriété retirée")
    x.add_argument("--traduction-saisie", choices=("oui", "non", "standard"),
                   help="traduction à la saisie (« Bei Eingabe übersetzen ») ; standard : suivre le réglage du standard")
    x.set_defaults(fn=cmd_projet_modifier, ecrit=True)
    x = projet.add_parser("renommer", help="changer le code du projet (Organiser › Renommer d'EPLAN)")
    for a in ("profil", "projet", "code"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_projet_renommer, ecrit=True)
    x = projet.add_parser("supprimer", help="supprimer définitivement le projet et tout son contenu (droit projet.supprimer)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--confirmer", metavar="CODE", help="le code du projet retapé : sans lui, seulement le bilan")
    x.set_defaults(fn=cmd_projet_supprimer, ecrit=True)
    x = projet.add_parser("standard", help="passer le projet à la version active du standard de son profil")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--version", help="numéro d'une version publiée (défaut : la version active)")
    x.add_argument("--simuler", action="store_true", help="aperçu : ce qui bloquerait, rien n'est écrit")
    x.set_defaults(fn=cmd_projet_standard, ecrit=True)
    x = projet.add_parser("lister", help="projets d'un profil")
    x.add_argument("profil")
    x.set_defaults(fn=cmd_projet_lister)
    for nom, fn, aide in (("montrer", cmd_projet_montrer, "structure, appareils, fonctions et pages du projet"),
                          ("statistiques", cmd_projet_statistiques,
                           "pages par type (dernière modification, rapports figés) et totaux, comme EPLAN"),
                          ("controler", cmd_projet_controler, "contrôler le projet selon son schéma de vérification")):
        x = projet.add_parser(nom, help=aide)
        x.add_argument("profil")
        x.add_argument("projet")
        if nom == "controler":
            x.add_argument("--schema", help="schéma de vérification à appliquer (défaut : celui du projet)")
            x.add_argument("--masquer-traites", action="store_true", help="ne pas lister les messages traités")
            x.add_argument("--structure", help="portée : les pages sous cette structure (+S01)")
            x.add_argument("--page", action="append", help="portée : cette page (=A1+S01/3 ou numéro unique ; répétable)")
            x.add_argument("--appareil", action="append",
                           help="portée : les constats de cet appareil et de ses points (bornier -X1 ; répétable)")
        x.set_defaults(fn=fn)
    x = projet.add_parser("schema-controle", help="schéma de vérification suivi par le projet (sans argument : le montrer)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("schema", nargs="?")
    x.add_argument("--aucun", action="store_true", help="revenir au schéma du standard")
    x.set_defaults(fn=cmd_projet_schema_controle, ecrit=True)
    x = projet.add_parser("exporter-xml", help="exporter le projet entier en XML (échange de projet, comme EPLAN)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--sortie", help="fichier ou dossier de sortie (défaut : le dossier courant)")
    x.add_argument("--revisions", action="store_true", help="joindre les révisions figées (instantané et diff)")
    x.set_defaults(fn=cmd_projet_exporter_xml)
    x = projet.add_parser("importer-xml", help="recréer un projet depuis son fichier d'échange XML, sous un autre code")
    x.add_argument("profil", help="profil cible")
    x.add_argument("code", help="code du projet créé")
    x.add_argument("fichier")
    x.add_argument("--titre", help="titre du projet créé (défaut : celui du fichier)")
    x.add_argument("--simuler", action="store_true", help="rapport seulement, rien n'est écrit")
    x.set_defaults(fn=cmd_projet_importer_xml, ecrit=True)
    x = projet.add_parser("fusionner-xml", help="fusionner le projet d'un fichier d'échange XML dans un projet existant")
    x.add_argument("profil")
    x.add_argument("projet", help="projet cible (existant)")
    x.add_argument("fichier")
    x.add_argument("--pages-existantes", choices=("refuser", "ajouter", "ecraser"), default="refuser",
                   help="page de même nom : refuser la fusion (défaut), l'ajouter au numéro libre suivant, ou écraser "
                        "la page du projet (supprimée avec son contenu)")
    x.add_argument("--simuler", action="store_true", help="rapport seulement, rien n'est écrit")
    x.set_defaults(fn=cmd_projet_fusionner_xml, ecrit=True, annulable="fusionner")
    pb = projet.add_parser("base", help="projets de base du profil (« Basisprojekt » d'EPLAN)").add_subparsers(dest="quoi", required=True)
    x = pb.add_parser("lister", help="projets de base du profil")
    x.add_argument("profil")
    x.set_defaults(fn=cmd_projet_base_lister)
    x = pb.add_parser("nouveau", help="nouveau projet depuis un projet de base du profil")
    for a in ("profil", "base", "code"):
        x.add_argument(a)
    x.add_argument("--titre")
    x.add_argument("--simuler", action="store_true", help="rapport seulement, rien n'est écrit")
    x.set_defaults(fn=cmd_projet_base_nouveau, ecrit=True)
    x = pb.add_parser("enregistrer", help="écrire le projet comme projet de base du profil (« Basisprojekt erstellen »)")
    for a in ("profil", "projet", "nom"):
        x.add_argument(a)
    x.add_argument("--remplacer", action="store_true", help="remplacer le projet de base de même nom")
    x.set_defaults(fn=cmd_projet_base_enregistrer, ecrit=True)
    x = projet.add_parser("traduire", help="remplir les langues manquantes depuis le dictionnaire du profil")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--langue", action="append", help="langue visée (répétable) ; défaut : les langues du profil")
    x.add_argument("--simuler", action="store_true", help="aperçu : rien n'est écrit")
    _options_segment(x)
    x.add_argument("--casse", action="store_true", help="respecter la casse (« Gross-/Kleinschreibung beachten »)")
    x.add_argument("--casse-sortie", choices=("dictionnaire", "majuscules", "minuscules", "initiale"),
                   help="casse des traductions (défaut : réglage du standard, celle du dictionnaire)")
    x.set_defaults(fn=cmd_projet_traduire, ecrit=True)
    x = projet.add_parser("retirer-traduction", help="retirer les traductions d'une ou plusieurs langues (« Übersetzung "
                                                     "entfernen » d'EPLAN) ; pas la langue du projet")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--langue", action="append", required=True, help="langue à retirer (répétable)")
    x.add_argument("--simuler", action="store_true", help="aperçu : rien n'est écrit")
    x.set_defaults(fn=cmd_projet_retirer_traduction, ecrit=True)

    msg = s.add_parser("message", help="gestion des messages : constats traités, avec commentaire").add_subparsers(
        dest="action", required=True)
    x = msg.add_parser("lister", help="constats du projet numérotés, traités ou non, et marquages sans objet")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--masquer-traites", action="store_true", help="ne pas lister les messages traités")
    x.add_argument("--sans-objet", action="store_true", help="seulement les marquages dont le constat a disparu")
    x.set_defaults(fn=cmd_message_lister)
    for nom, fn, aide in (("traiter", cmd_message_traiter, "marquer un constat comme traité"),
                          ("rouvrir", cmd_message_rouvrir, "retirer le marquage : le constat compte de nouveau")):
        x = msg.add_parser(nom, help=aide)
        x.add_argument("profil")
        x.add_argument("projet")
        x.add_argument("regle", nargs="?", help="règle du constat (reperage.doublon…)")
        x.add_argument("objet", nargs="?", help="objet du constat (=A1+S01-K1 ; après « -- » s'il commence par -)")
        x.add_argument("--message", help="extrait du message, si la règle et l'objet ne suffisent pas")
        x.add_argument("--numero", type=int, help="rang dans `tableau message lister` (au lieu de REGLE OBJET)")
        if nom == "traiter":
            x.add_argument("--commentaire", help="pourquoi le constat est accepté")
            x.add_argument("--portee", choices=["tous", "schema"], default="tous",
                           help="traité pour tous les schémas de vérification (défaut) ou pour le seul schéma du projet")
        x.set_defaults(fn=fn, ecrit=True)
    x = msg.add_parser("nettoyer", help="effacer les marquages sans objet")
    x.add_argument("profil")
    x.add_argument("projet")
    x.set_defaults(fn=cmd_message_nettoyer, ecrit=True)

    dic = s.add_parser("dictionnaire", help="dictionnaire de traduction du profil").add_subparsers(dest="action", required=True)
    x = dic.add_parser("lister", help="entrées du dictionnaire chargées en base")
    x.add_argument("profil")
    x.set_defaults(fn=cmd_dictionnaire_lister)
    x = dic.add_parser("exporter", help="csv des textes du projet à traduire")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--fichier", help="fichier csv écrit ; sinon la sortie standard")
    x.add_argument("--langue", action="append", help="langue cible (répétable)")
    x.add_argument("--tous", action="store_true", help="tous les textes, et pas seulement ceux qui manquent")
    _options_segment(x)
    x.set_defaults(fn=cmd_dictionnaire_exporter)
    x = dic.add_parser("tester", help="test de saisie : traduire un texte isolé avec les réglages du projet, sans écrire")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("texte", help="texte à traduire (mot-clé du dictionnaire)")
    x.add_argument("--source", help="langue du texte ; défaut : langue du projet")
    x.add_argument("--langue", action="append", help="langue cible (répétable) ; défaut : langues du projet")
    x.set_defaults(fn=cmd_dictionnaire_tester)
    x = dic.add_parser("importer", help="verser un csv complété dans le dictionnaire du profil sur disque")
    x.add_argument("dossier", help="dossier du profil")
    x.add_argument("fichier", help="csv complété")
    x.add_argument("--sortie", help="fichier YAML écrit ; défaut : <profil>/bibliotheque/dictionnaire.yaml")
    x.add_argument("--existantes", choices=("completer", "ecraser", "garder"), default="completer",
                   help="traductions déjà présentes : compléter (les langues du fichier remplacent les mêmes langues ; "
                        "défaut), écraser (toutes les langues du mot-clé) ou garder (seules les langues manquantes s'ajoutent)")
    x.add_argument("--sans-nouvelles", action="store_true",
                   help="ne pas ajouter de mot-clé nouveau (« Neue Übersetzungen anhängen » décoché d'EPLAN)")
    x.set_defaults(fn=cmd_dictionnaire_importer)

    st = s.add_parser("structure", help="repères de structure (=, +, & …)").add_subparsers(dest="action", required=True)
    x = st.add_parser("ajouter", help="ajouter un repère de structure")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("--description")
    x.set_defaults(fn=cmd_structure_ajouter, ecrit=True)
    x = st.add_parser("lister", help="repères de structure dans leur ordre, inutilisés signalés")
    x.add_argument("profil")
    x.add_argument("projet")
    x.set_defaults(fn=cmd_structure_lister)
    x = st.add_parser("modifier", help="renommer un repère (partout où il sert) ou changer sa description")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("--code", help="nouveau code (sans le signe d'aspect)")
    x.add_argument("--description", help="vide : effacée")
    x.set_defaults(fn=cmd_structure_modifier, ecrit=True)
    x = st.add_parser("supprimer", help="supprimer un repère inutilisé, ou tous (--inutilises)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("repere", nargs="?")
    x.add_argument("--inutilises", action="store_true", help="tous les repères qu'aucune page ni aucun appareil n'utilise")
    x.add_argument("--simuler", action="store_true", help="avec --inutilises : les lister sans les supprimer")
    x.set_defaults(fn=cmd_structure_supprimer, ecrit=True)
    x = st.add_parser("deplacer", help="placer un repère à un rang parmi ceux de son aspect (1 : premier)")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("position", type=int)
    x.set_defaults(fn=cmd_structure_deplacer, ecrit=True)
    x = st.add_parser("trier", help="trier les repères par code (ordre naturel : A2 avant A10)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("aspect", nargs="?", help="==, =, ++, +, & ou # ; défaut : tous")
    x.set_defaults(fn=cmd_structure_trier, ecrit=True)

    app = s.add_parser("appareil", help="appareils : création, propriétés, numérotation des repères").add_subparsers(dest="action", required=True)
    x = app.add_parser("ajouter", help="créer un appareil (depuis un article, ou vide)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--structure")
    x.add_argument("--identifiant", help="repère sans structure (-K1) ; proposé à défaut")
    x.add_argument("--article")
    x.add_argument("--lettre")
    x.add_argument("--definition", help="définition de fonction d'un appareil sans article")
    x.add_argument("--libelle")
    x.add_argument("--propriete", action="append", metavar="cle=valeur")
    x.set_defaults(fn=cmd_appareil_ajouter, ecrit=True)
    x = app.add_parser("importer", help="importer des appareils d'un tableur (CSV, TXT, XLSX) avec un schéma d'affectation des champs")
    for a in ("profil", "projet", "fichier"):
        x.add_argument(a)
    x.add_argument("--format", choices=("csv", "txt", "asc", "xlsx", "xlsm"), help="format du fichier (défaut : d'après son extension)")
    x.add_argument("--feuille", help="classeur : feuille à lire (défaut : la première)")
    x.add_argument("--separateur", help="texte : séparateur (défaut : ; , ou tabulation, reconnu)")
    x.add_argument("--entetes", type=int, default=1, help="rang de la ligne des noms de champs (0 : aucune, champs #1, #2…)")
    x.add_argument("--champ", action="append", metavar="CHAMP=PROPRIETE",
                   help="affectation CHAMP=PROPRIETE (repere, article, definition, borne, libelle, propriete:NOM) ; "
                        "défaut : proposée d'après les noms")
    x.add_argument("--schema", help="schéma d'affectation gardé dans le projet sous ce nom")
    x.add_argument("--enregistrer", metavar="NOM", help="garder le schéma d'affectation utilisé sous ce nom")
    x.add_argument("--mettre-a-jour", action="store_true", help="appareils déjà présents : reprendre le texte et les propriétés du fichier")
    x.add_argument("--simuler", action="store_true", help="montrer ce qui serait fait, sans rien écrire")
    x.add_argument("--forcer", action="store_true", help="écrire les lignes sans conflit même s'il en reste")
    x.set_defaults(fn=cmd_appareil_importer, ecrit=lambda a: not a.simuler)
    x = app.add_parser("article", help="ajouter un article à la fonction principale")
    for a in ("profil", "projet", "repere", "article"):
        x.add_argument(a)
    x.add_argument("--quantite", type=float, default=1)
    x.set_defaults(fn=cmd_appareil_article, ecrit=True)
    x = app.add_parser("supprimer", help="supprimer un appareil")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_appareil_supprimer, ecrit=True)
    x = app.add_parser("numeroter", help="numérotation d'ensemble des repères, selon le standard")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--structure", help="limiter à une structure (+S01)")
    x.add_argument("--manquants", action="store_true",
                   help="seulement les repères à attribuer (hors syntaxe ou en double) ; sinon tous")
    x.add_argument("--simuler", action="store_true", help="aperçu : rien n'est écrit")
    x.add_argument("--pages", metavar="P1,P2", help="limiter aux appareils représentés sur ces pages (2 ou =A1+S01/2)")
    x.add_argument("--appareils", metavar="R1,R2", help="limiter à ces appareils (--appareils=-K1,=A1+S01-K2)")
    x.set_defaults(fn=cmd_appareil_numeroter, ecrit=True)
    x = app.add_parser("externe", help="type de représentation externe des fonctions d'un appareil (ou d'une seule)")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("externe", choices=("oui", "non"))
    x.add_argument("--fonction", help="nom ou désignation de la fonction (défaut : toutes celles de l'appareil)")
    x.set_defaults(fn=cmd_appareil_externe, ecrit=True)
    x = app.add_parser("representation", help="type de représentation des fonctions d'un appareil : normale, externe ou graphique")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("representation", choices=("normale", "externe", "graphique"))
    x.add_argument("--fonction", help="nom ou désignation de la fonction (défaut : toutes celles de l'appareil)")
    x.set_defaults(fn=cmd_appareil_representation, ecrit=True)
    x = app.add_parser("fonction", help="ajouter une fonction non placée d'une définition quelconque")
    for a in ("profil", "projet", "repere", "definition"):
        x.add_argument(a)
    x.add_argument("--nom", help="nom de la fonction (défaut : le code de la définition)")
    x.add_argument("--designation", help="désignation qui la distingue des autres fonctions de l'appareil")
    x.set_defaults(fn=cmd_appareil_fonction, ecrit=True)
    x = app.add_parser("echanger", help="échanger les repères de deux appareils")
    for a in ("profil", "projet", "repere", "autre"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_appareil_echanger, ecrit=True)
    x = app.add_parser("nouveau-repere", help="trouver un nouveau repère : prochain compteur libre de sa lettre")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("--renommer", action="store_true", help="l'appareil prend le repère proposé")
    x.set_defaults(fn=cmd_appareil_nouveau_repere, ecrit=True)
    x = app.add_parser("selection", help="sélection d'appareils : articles qui conviennent aux fonctions de l'appareil")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_appareil_selection)
    x = app.add_parser("modifier", help="édition en masse : mêmes valeurs sur plusieurs appareils ou câbles (tout ou rien)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("reperes", nargs="+", metavar="REPERE")
    x.add_argument("--libelle", help="libellé (vide : effacé)")
    x.add_argument("--structure", help="repère de structure (=A1+S01)")
    x.add_argument("--propriete", action="append", metavar="cle=valeur", help="propriété libre (cle= : retirée)")
    x.add_argument("--longueur", help="longueur des câbles (m ; vide : effacée)")
    x.add_argument("--article", help="article des appareils (câbles : conducteurs repris ; cartes : points repris)")
    x.set_defaults(fn=cmd_appareil_modifier, ecrit=True)
    x = app.add_parser("vue-ensemble", help="poser la vue d'ensemble de l'appareil sur une page de vue d'ensemble")
    for a in ("profil", "projet", "page", "repere"):
        x.add_argument(a)
    x.add_argument("--x", type=float, default=40)
    x.add_argument("--y", type=float, default=60)
    x.add_argument("--cote", default="haut", choices=["haut", "gauche", "bas", "droite"], help="bord des points")
    x.add_argument("--pas", type=float, help="pas entre deux points (mm ; défaut 5, 10 pour une carte d'automate)")
    x.add_argument("--point", action="append", metavar="DESIGNATION", help="point donné (répétable) ; défaut : tous")
    x.set_defaults(fn=cmd_appareil_vue_ensemble, ecrit=True)
    x = app.add_parser("representations", help="représentations de l'appareil : principale, renvoi de paire, vue d'ensemble")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_appareil_representations)

    bo = s.add_parser("bornier", help="borniers et bornes, comme EPLAN").add_subparsers(dest="action", required=True)
    x = bo.add_parser("bornes", help="ajouter des bornes à un bornier (créé s'il n'existe pas)")
    for a in ("profil", "projet", "repere", "article"):
        x.add_argument(a)
    x.add_argument("nombre", type=int)
    x.add_argument("--structure")
    x.add_argument("--definition", help="définition de la fonction « définition de bornier », si le bornier est créé")
    x.add_argument("--motif", help="schéma de numérotation (L1;L2;L3;N;PE, 1-12, A1-A8) : une borne par désignation, NOMBRE ignoré")
    x.set_defaults(fn=cmd_bornier_bornes, ecrit=True)
    x = bo.add_parser("controler", help="contrôler le bornier : les constats du projet limités à ce bornier et à ses bornes")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("--schema", help="schéma de vérification à appliquer (défaut : celui du projet)")
    x.add_argument("--masquer-traites", action="store_true", help="ne pas lister les messages traités")
    x.set_defaults(fn=cmd_bornier_controler)
    x = bo.add_parser("montrer", help="bornes dans l'ordre : côtés extérieur et intérieur, potentiels, ponts, réserve")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_bornier_montrer)
    x = bo.add_parser("pont", help="ponter deux bornes d'un même bornier (ou supprimer le pont)")
    for a in ("profil", "projet", "borne_a", "borne_b"):
        x.add_argument(a)
    x.add_argument("--type", default="enfichable", choices=["enfichable", "a_vis", "fil", "general", "commutable"])
    x.add_argument("--article", help="article du pont (peigne, pont enfichable), compté dans la nomenclature")
    x.add_argument("--niveau", type=int, help="étage des bornes, pour une borne à plusieurs niveaux")
    x.add_argument("--supprimer", action="store_true")
    x.set_defaults(fn=cmd_bornier_pont, ecrit=True)
    x = bo.add_parser("reserve", help="marquer une borne réserve")
    for a in ("profil", "projet", "borne"):
        x.add_argument(a)
    x.add_argument("--non", action="store_true", help="retirer la marque")
    x.set_defaults(fn=cmd_bornier_reserve, ecrit=True)
    x = bo.add_parser("numeroter", help="renuméroter les bornes dans leur ordre")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("--debut", type=int, default=1)
    x.add_argument("--garder-reserves", action="store_true", help="les bornes de réserve gardent leur désignation")
    x.add_argument("--garder-terre", action="store_true", help="les bornes de terre (PE) gardent leur désignation")
    x.add_argument("--prefixe", help="préfixe des numéros (X : X1, X2…)")
    x.add_argument("--pas", type=int, default=1, help="pas entre deux numéros")
    x.add_argument("--schema", help="table de désignations remises dans l'ordre : L1;L2;L3;N;PE, 1-12, A1-A8")
    x.add_argument("--bornes", help="seulement ces bornes : 1-4,7")
    x.set_defaults(fn=cmd_bornier_numeroter, ecrit=True)
    x = bo.add_parser("deplacer", help="déplacer une borne (avec ses étages) dans le bornier")
    for a in ("profil", "projet", "borne"):
        x.add_argument(a)
    x.add_argument("position", type=int)
    x.set_defaults(fn=cmd_bornier_deplacer, ecrit=True)
    x = bo.add_parser("trier", help="trier les bornes : numerique, alphanumerique ou page (ordre graphique)")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("critere", choices=["numerique", "alphanumerique", "page"])
    x.add_argument("--bornes", help="seulement ces bornes, entre leurs places : 1-4,7")
    x.set_defaults(fn=cmd_bornier_trier, ecrit=True)
    x = bo.add_parser("decaler", help="décaler les désignations d'une borne et de toutes les suivantes")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("ecart", type=int, help="écart (négatif : vers le bas)")
    x.add_argument("--bornes", help="bornes choisies : le décalage part de la première (défaut : la première du bornier)")
    x.set_defaults(fn=cmd_bornier_decaler, ecrit=True)
    x = bo.add_parser("principale", help="faire d'une fonction la borne principale de sa borne (les autres : auxiliaires)")
    for a in ("profil", "projet", "borne"):
        x.add_argument(a)
    x.add_argument("--niveau", type=int, help="étage de la borne")
    x.add_argument("--fonction", help="nom de la fonction (borne auxiliaire du même étage)")
    x.set_defaults(fn=cmd_bornier_principale, ecrit=True)
    x = bo.add_parser("article", help="donner un article à plusieurs bornes (édition en masse)")
    for a in ("profil", "projet", "repere", "article"):
        x.add_argument(a)
    x.add_argument("--bornes", help="sélection : 1-4,7 (plages dans l'ordre du bornier) ; toutes par défaut")
    x.set_defaults(fn=cmd_bornier_article, ecrit=True)
    x = bo.add_parser("modifier", help="propriétés de plusieurs bornes (édition en masse, tout ou rien)")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("--bornes", help="sélection : 1-4,7 (plages dans l'ordre du bornier) ; toutes par défaut")
    x.add_argument("--texte", help="texte de fonction (vide : effacé)")
    x.add_argument("--reserve", choices=["oui", "non"], help="bornes de réserve")
    x.add_argument("--propriete", action="append", metavar="cle=valeur", help="propriété libre (cle= : retirée)")
    x.add_argument("--article", help="article des bornes (les étages suivent l'article)")
    x.add_argument("--points", metavar="1¶2",
                   help="désignations de tous les points de chaque borne, séparées par ¶ (« Anschlussbezeichnungen (alle) »)")
    x.add_argument("--categorie", help="catégorie de borne : passage, sectionnable, commutation, diode, fusible, terre… (vide : celle de l'article)")
    x.add_argument("--ouverte", choices=["oui", "non"], help="borne sectionnable ouverte (« Klemme geöffnet »)")
    x.add_argument("--verrou", choices=["oui", "non"], help="verrou de commutation (« Schaltsperre »)")
    x.add_argument("--adresse-automate", help="adresse automate saisie (vide : recherchée)")
    x.add_argument("--type-potentiel", help="type de potentiel de tous les étages : L, N, PE, PEN, M, plus, moins, SH (vide : celui de la catégorie)")
    x.set_defaults(fn=cmd_bornier_modifier, ecrit=True)
    x = bo.add_parser("type-potentiel", help="type de potentiel d'un étage de borne (Potenzialtyp) : L, N, PE, PEN, M, plus, moins, SH")
    for a in ("profil", "projet", "borne"):
        x.add_argument(a)
    x.add_argument("type", help="type de potentiel ; indefini : celui de la catégorie")
    x.add_argument("--niveau", type=int, help="étage de la borne (tous les étages par défaut)")
    x.set_defaults(fn=cmd_bornier_type_potentiel, ecrit=True)
    x = bo.add_parser("permuter", help="permuter intérieur et extérieur des bornes choisies (toutes par défaut)")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("--bornes", help="sélection : 1-4,7 ; toutes par défaut")
    x.set_defaults(fn=cmd_bornier_permuter, ecrit=True)
    x = bo.add_parser("accessoire", help="accessoire alignable (plaque d'extrémité, butée) avant ou après des bornes")
    for a in ("profil", "projet", "repere", "article"):
        x.add_argument(a)
    x.add_argument("--bornes", help="sélection : 1-4,7 ; toutes par défaut")
    x.add_argument("--position", choices=["avant", "apres"], default="apres")
    x.add_argument("--nombre", type=int, default=1)
    x.set_defaults(fn=cmd_bornier_accessoire, ecrit=True)
    x = bo.add_parser("retirer-accessoire", help="retirer un accessoire alignable d'une borne (RANG : 1 = premier)")
    for a in ("profil", "projet", "borne"):
        x.add_argument(a)
    x.add_argument("rang", type=int)
    x.set_defaults(fn=cmd_bornier_retirer_accessoire, ecrit=True)
    x = bo.add_parser("commuter", help="ouvrir ou fermer un pont commutable")
    for a in ("profil", "projet", "borne_a", "borne_b"):
        x.add_argument(a)
    x.add_argument("etat", choices=["ouvert", "ferme"])
    x.add_argument("--niveau", type=int, help="étage des bornes")
    x.set_defaults(fn=cmd_bornier_commuter, ecrit=True)

    pg = s.add_parser("page", help="pages du projet : création, dessin libre, DXF").add_subparsers(dest="action", required=True)
    x = pg.add_parser("ajouter", help="créer une page (multipolaire, implantation, garde…)")
    for a in ("profil", "projet", "numero"):
        x.add_argument(a)
    x.add_argument("--structure")
    x.add_argument("--nom")
    x.add_argument("--type", default="multipolaire")
    x.add_argument("--cartouche")
    x.add_argument("--echelle", help="échelle d'une page d'implantation : 1:5")
    x.add_argument("--vue", choices=("face", "porte", "gauche", "droite"), help="vue d'une page d'implantation (défaut : face)")
    x.add_argument("--formulaire", help="page de garde : formulaire du standard (à défaut le premier `usage: garde`)")
    x.set_defaults(fn=cmd_page_ajouter, ecrit=True)
    x = pg.add_parser("modifier", help="propriétés d'une page : numéro, structure, type, cadre, description… (Seiteneigenschaften)")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("--numero")
    x.add_argument("--structure", help="structure complète de la page (=A1+S01&EFS ; vide : aucune)")
    x.add_argument("--nom", help="description (vide : effacée)")
    x.add_argument("--type", help="type de page (seulement sur une page sans contenu de schéma)")
    x.add_argument("--cartouche", help="cadre (gabarit de cartouche du standard)")
    x.add_argument("--formulaire", help="page de garde : formulaire du standard")
    x.add_argument("--echelle", help="page d'implantation : 1:5")
    x.add_argument("--vue", choices=("face", "porte", "gauche", "droite"))
    x.add_argument("--propriete", action="append", metavar="cle=valeur", help="propriété libre (cle= : retirée)")
    x.add_argument("--sans-appareils", action="store_true", help="les appareils de la page ne suivent pas sa structure")
    x.set_defaults(fn=cmd_page_modifier, ecrit=True)
    x = pg.add_parser("numeroter", help="numéroter les pages : début, pas, intervalle, sous-pages (Seiten nummerieren)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("pages", nargs="*", metavar="PAGE", help="pages à numéroter (=A1+S01/2 ou 2) ; aucune : tout le projet")
    x.add_argument("--debut", type=int, default=1, help="valeur de départ (défaut 1)")
    x.add_argument("--pas", type=int, default=1, help="pas (défaut 1)")
    x.add_argument("--garder-intervalle", action="store_true", help="garder les écarts entre les numéros (le pas est ignoré)")
    x.add_argument("--sans-texte", action="store_true", help="retirer le texte devant le numéro (A1 → 1)")
    x.add_argument("--sous-pages", choices=("garder", "numeroter", "principales"), default="garder",
                   help="sous-pages (10a, 10.1) : gardées, numérotées à la suite, ou changées en pages principales")
    x.add_argument("--continu", action="store_true", help="numéroter à la suite sur tout le projet (et non par structure)")
    x.add_argument("--simuler", action="store_true", help="aperçu avant → après, rien n'est écrit")
    x.set_defaults(fn=cmd_page_numeroter, ecrit=True)
    for nom, aide, fn in (("copier", "copier des pages avec leur contenu (Seiten kopieren, Struktur anpassen)", cmd_page_copier),
                          ("deplacer", "déplacer des pages : structure et numéros (couper, coller)", cmd_page_deplacer)):
        x = pg.add_parser(nom, help=aide)
        x.add_argument("profil")
        x.add_argument("projet")
        x.add_argument("pages", nargs="+", metavar="PAGE", help="pages (=A1+S01/2 ou 2)")
        x.add_argument("--structure", help="aspects d'arrivée qui remplacent ceux de chaque page (=A2, +S02)")
        x.add_argument("--numero", help="premier numéro (défaut : copie à la suite de la structure, déplacement : numéro gardé)")
        x.add_argument("--pas", type=int, default=1)
        x.add_argument("--numeros", metavar="N1,N2", help="numéro de chaque page, dans l'ordre donné")
        x.add_argument("--simuler", action="store_true", help="aperçu des noms d'arrivée, rien n'est écrit")
        if nom == "copier":
            x.add_argument("--appareils", choices=("nouveaux", "inchanges", "numeroter", "marquer"), default="nouveaux",
                           help="mode d'insertion des repères (Einfügemodus ; défaut : renumérotés s'ils sont pris)")
            x.add_argument("--depuis", metavar="PROJET", help="projet du même profil d'où viennent les pages (copie entre projets)")
        else:
            x.add_argument("--sans-appareils", action="store_true", help="les appareils des pages ne suivent pas")
        x.set_defaults(fn=fn, ecrit=True)
    x = pg.add_parser("lister", help="pages du projet")
    x.add_argument("profil")
    x.add_argument("projet")
    x.set_defaults(fn=cmd_page_lister)
    x = pg.add_parser("dessin", help="poser un dessin libre (texte, note, cadre, ligne, rectangle, cercle, ellipse, polyligne ; special : texte spécial)")
    for a in ("profil", "projet", "page", "type"):
        x.add_argument(a)
    x.add_argument("x", type=float)
    x.add_argument("y", type=float)
    x.add_argument("--texte", help="contenu d'un texte, d'une note ou d'un cadre ; source d'un texte spécial (page.numero, page.page_x_sur_n, projet.titre…)")
    x.add_argument("--traduction", action="append", metavar="LANGUE=TEXTE",
                   help="texte dans une autre langue (répétable) : texte multilingue")
    x.add_argument("--largeur", type=float, help="cadre, rectangle, ellipse ; cercle : diamètre")
    x.add_argument("--hauteur", type=float)
    x.add_argument("--x2", type=float, help="ligne : second point")
    x.add_argument("--y2", type=float)
    x.add_argument("--point", action="append", metavar="X,Y", help="polyligne : sommet suivant (répétable)")
    x.add_argument("--epaisseur", type=float, help="épaisseur du trait (mm)")
    x.add_argument("--style", help="continu, tirets, mixte, pointille")
    x.add_argument("--ferme", action="store_true", help="polyligne refermée (polygone)")
    x.add_argument("--rempli", action="store_true",
                   help="surface remplie d'une forme fermée (rectangle, cercle, ellipse, polyligne fermée), comme EPLAN")
    x.add_argument("--fleches", choices=("debut", "fin", "deux"),
                   help="ligne, polyligne ouverte : flèche au début, à la fin ou aux deux bouts, comme EPLAN")
    x.add_argument("--ilot", action="append", metavar="X,Y;X,Y;X,Y",
                   help="polyligne fermée : îlot (contour intérieur, trois sommets au moins ; répétable) : surface trouée, "
                        "remplie en pair-impair")
    x.add_argument("--taille-texte", type=float, metavar="MM", help="texte, note : hauteur du texte (mm)")
    x.add_argument("--angle", type=float, metavar="DEGRES", help="texte, note : angle (degrés, sens trigonométrique)")
    x.add_argument("--alignement", choices=("gauche", "centre", "droite"),
                   help="texte, note : alignement sur le point (défaut : gauche), comme EPLAN")
    x.add_argument("--boite", metavar="REPERE[:FONCTION]", help="texte ou graphique libre de la boîte noire (il la suit)")
    x.add_argument("--lien", metavar="URL|FICHIER",
                   help="hyperlien d'un texte, d'une note ou d'un cadre : site, courriel ou document (comme EPLAN)")
    x.set_defaults(fn=cmd_page_dessin, ecrit=True)
    x = pg.add_parser("verification", help="vérifié / validé de la page (propriétés de page, à tout moment)")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("--verifie-par", metavar="NOM", help="vérifié par (vide : effacé)")
    x.add_argument("--verifie-le", metavar="AAAA-MM-JJ", help="vérifié le (défaut : aujourd'hui)")
    x.add_argument("--valide-par", metavar="NOM", help="validé par (vide : effacé)")
    x.add_argument("--valide-le", metavar="AAAA-MM-JJ", help="validé le (défaut : aujourd'hui)")
    x.set_defaults(fn=cmd_page_verification, ecrit=True)
    x = pg.add_parser("dxf", help="exporter des pages en DXF (une page : un .dxf ; plusieurs ou toutes : un zip)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("pages", nargs="*", metavar="PAGE", help="nom de page (=A1+S01/2 ou 2) ; aucun : toutes")
    x.add_argument("--structure", help="filtre de structure des pages (+S01)")
    x.add_argument("--sortie", help="fichier ou dossier de sortie (défaut : le dossier courant)")
    x.add_argument("--reel", action="store_true", help="page d'implantation en mm réels (et non à l'échelle du papier)")
    x.set_defaults(fn=cmd_page_dxf)
    x = pg.add_parser("importer-dxf", help="poser un DXF en dessin libre sur une page du projet (schéma, graphique, implantation)")
    for a in ("profil", "projet", "page", "fichier"):
        x.add_argument(a)
    x.add_argument("--x", type=float, default=0.0, help="point d'insertion de l'origine du DXF (mm ; mm réels en implantation)")
    x.add_argument("--y", type=float, default=0.0)
    x.add_argument("--echelle", type=float, default=1.0, help="facteur appliqué après conversion des unités en mm")
    x.add_argument("--calque", action="append", help="calque du DXF à importer (répétable) ; défaut : tous")
    x.add_argument("--simuler", action="store_true", help="rapport seulement, rien n'est écrit")
    x.set_defaults(fn=cmd_page_importer_dxf, ecrit=True, annulable="importer")

    tp = s.add_parser("topologie", help="topologie entre armoires : points et chemins de routage, cibles, routage, longueurs"
                      ).add_subparsers(dest="action", required=True)
    x = tp.add_parser("point", help="poser un point de routage sur une page de topologie (mm sur la page)")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("x", type=float)
    x.add_argument("y", type=float)
    x.add_argument("--designation")
    x.add_argument("--structure", help="point de routage de structure : la structure représentée (+S01)")
    x.add_argument("--longueur", help="longueur de routage du point (m)")
    x.set_defaults(fn=cmd_topologie_point, ecrit=True)
    x = tp.add_parser("cible", help="placer un appareil comme bout de route (appareil de terrain)")
    for a in ("profil", "projet", "page", "appareil"):
        x.add_argument(a)
    x.add_argument("x", type=float)
    x.add_argument("y", type=float)
    x.set_defaults(fn=cmd_topologie_cible, ecrit=True)
    x = tp.add_parser("chemin", help="dessiner un chemin de routage entre deux points ou cibles")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("points", help="sommets « x,y; x,y; … » (mm sur la page) ; un bout sans point en reçoit un")
    x.add_argument("--depart", help="point ou cible du départ (désignation ou repère), s'il n'est pas au premier sommet")
    x.add_argument("--arrivee", help="point ou cible de l'arrivée, s'il n'est pas au dernier sommet")
    x.add_argument("--designation")
    x.add_argument("--longueur", help="longueur de routage saisie (m) ; défaut : tracé × échelle de la page")
    x.add_argument("--type", help="type de chemin (tube, goulotte, chemin de câbles…)")
    x.add_argument("--section", help="section utile (mm²), pour le taux de remplissage")
    x.set_defaults(fn=cmd_topologie_chemin, ecrit=True)
    x = tp.add_parser("modifier", help="modifier ou déplacer un point, un chemin ou une cible du réseau")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("nom", help="désignation (PR1, CR1) ou repère de l'appareil d'une cible")
    x.add_argument("--designation")
    x.add_argument("--longueur", help="longueur de routage saisie (m) ; vide : automatique")
    x.add_argument("--type", help="chemin : type ; vide : aucun")
    x.add_argument("--section", help="chemin : section utile (mm²) ; vide : aucune")
    x.add_argument("--structure", help="point : structure représentée ; vide : point de routage simple")
    x.add_argument("--points", help="chemin : nouveaux sommets « x,y; x,y; … »")
    x.add_argument("--x", type=float)
    x.add_argument("--y", type=float)
    x.set_defaults(fn=cmd_topologie_modifier, ecrit=True)
    x = tp.add_parser("supprimer", help="supprimer un point, un chemin ou une cible du réseau")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("nom", help="désignation (PR1, CR1) ou repère de l'appareil d'une cible")
    x.set_defaults(fn=cmd_topologie_supprimer, ecrit=True)
    x = tp.add_parser("router", help="router connexions et câbles dans le réseau par le plus court chemin : longueurs, remplissage")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("--etat", action="store_true", help="afficher le réseau et le routage mémorisé sans router (lecture)")
    x.set_defaults(fn=cmd_topologie_router, ecrit=_router_ecrit)

    bp = s.add_parser("barre-phase", help="liaisons par barre de phase (peigne) : connexions du schéma portées par une barre, "
                                          "hors routage et hors liste des fils").add_subparsers(dest="action", required=True)
    x = bp.add_parser("creer", help="convertir en barre de phase les connexions qui relient des appareils, ou des connexions choisies")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("reperes", nargs="*", help="appareils reliés par la barre (deux au moins), sans --connexion")
    x.add_argument("--connexion", action="append", help="connexion « de|vers » à convertir (répétable)")
    x.add_argument("--article", help="article de la barre de phase (peigne)")
    x.add_argument("--designation", help="BP1… (proposée à défaut)")
    x.add_argument("--quantite", help="quantité de l'article (défaut : 1)")
    x.set_defaults(fn=cmd_barre_phase_creer, ecrit=True)
    x = bp.add_parser("lister", help="barres de phase du projet et connexions qu'elles portent")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_barre_phase_lister)
    x = bp.add_parser("modifier", help="article, désignation, quantité d'une barre de phase ; appareils ajoutés ou retirés")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("nom", help="désignation de la barre de phase (BP1)")
    x.add_argument("--article", help="article de la barre de phase ; vide : aucun")
    x.add_argument("--designation")
    x.add_argument("--quantite", help="quantité de l'article")
    x.add_argument("--ajouter", action="append", help="appareil dont les connexions avec ceux de la barre la rejoignent (répétable)")
    x.add_argument("--retirer", action="append", help="appareil qui quitte la barre : ses connexions redeviennent des fils (répétable)")
    x.set_defaults(fn=cmd_barre_phase_modifier, ecrit=True)
    x = bp.add_parser("supprimer", help="retirer une barre de phase : ses connexions redeviennent des fils")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("nom", help="désignation de la barre de phase (BP1)")
    x.set_defaults(fn=cmd_barre_phase_supprimer, ecrit=True)

    fo = s.add_parser("fourniture", help="articles du projet sans appareil (fournitures : vis, étiquettes, petit matériel), "
                                         "comptés dans la nomenclature").add_subparsers(dest="action", required=True)
    x = fo.add_parser("ajouter", help="ajouter au projet un ou plusieurs articles sans appareil")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("articles", nargs="+", help="article (fabricant:reference, ou la référence seule si elle est unique)")
    x.add_argument("--quantite", help="quantité de chaque article (défaut : 1 ; en mètres pour un câble, un rail, une goulotte, "
                                      "une barre)")
    x.add_argument("--structure", help="structure de rattachement (+S01, =A1+S01) ; sans elle : le projet entier")
    x.add_argument("--remarque", help="remarque libre (« à livrer en vrac »)")
    x.set_defaults(fn=cmd_fourniture_ajouter, ecrit=True)
    x = fo.add_parser("lister", help="fournitures du projet : article, quantité, structure, désignation, remarque")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_fourniture_lister)
    x = fo.add_parser("modifier", help="quantité, structure ou remarque d'une fourniture, ou échange de son article (la quantité "
                                       "reste)")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("article", help="article de la fourniture")
    x.add_argument("--dans", help="structure de la fourniture désignée, si l'article est fourniture de plusieurs structures "
                                  "(+S01 ; \"\" : celle du projet entier)")
    x.add_argument("--quantite", help="nouvelle quantité")
    x.add_argument("--article", dest="nouvel_article", help="article qui remplace celui de la fourniture")
    x.add_argument("--structure", help="nouvelle structure de rattachement (\"\" : le projet entier)")
    x.add_argument("--remarque", help="nouvelle remarque (\"\" : effacée)")
    x.set_defaults(fn=cmd_fourniture_modifier, ecrit=True)
    x = fo.add_parser("supprimer", help="retirer une fourniture du projet")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("article", help="article de la fourniture")
    x.add_argument("--dans", help="structure de la fourniture désignée, si l'article est fourniture de plusieurs structures "
                                  "(+S01 ; \"\" : celle du projet entier)")
    x.set_defaults(fn=cmd_fourniture_supprimer, ecrit=True)

    im = s.add_parser("implantation", help="implantation 2D : échelle, armoire, plaque, rails, goulottes, appareils placés"
                      ).add_subparsers(dest="action", required=True)
    x = im.add_parser("regler", help="échelle et cotes d'une page d'implantation")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("--echelle", help="1:5, 1:10… ; vide : 1:1")
    x.add_argument("--cotes", action="store_true", default=None)
    x.add_argument("--sans-cotes", dest="cotes", action="store_false")
    x.add_argument("--vue", choices=("face", "porte", "gauche", "droite"), help="vue dessinée (porte : appareils montés en porte)")
    x.set_defaults(fn=cmd_implantation_regler, ecrit=True)
    x = im.add_parser("objet", help="poser une armoire, une plaque de montage, un rail, une goulotte, une porte, une découpe, "
                                    "un chemin de routage ou une zone interdite au perçage")
    for a in ("profil", "projet", "page", "type"):
        x.add_argument(a)
    x.add_argument("x", type=float)
    x.add_argument("y", type=float)
    x.add_argument("--longueur", type=float, help="rail, goulotte (mm)")
    x.add_argument("--largeur", type=float, help="armoire, plaque ; largeur de profil d'un rail ou d'une goulotte")
    x.add_argument("--hauteur", type=float)
    x.add_argument("--vertical", action="store_true", help="rail ou goulotte vertical")
    x.add_argument("--article")
    x.add_argument("--designation", help="R1, G1… (proposée à défaut)")
    x.add_argument("--accessoires", action="store_true", help="rail : poser les accessoires proposés par la liste de son article")
    x.add_argument("--z", help="chemin de routage : mm devant la surface de montage au début")
    x.add_argument("--z2", help="chemin de routage : mm devant la surface de montage à la fin")
    x.add_argument("--section-utile", help="chemin de routage : section utile (mm²) pour le contrôle de remplissage")
    x.add_argument("--capacite", help="passage de câblage : capacité (mm² ; défaut : largeur × hauteur)")
    x.add_argument("--longueur-supplementaire", help="passage de câblage : mm ajoutés à chaque fil qui le traverse")
    x.add_argument("--forme", choices=("rectangulaire", "ronde", "contour"),
                   help="découpe : forme (ronde : diamètre --largeur ; contour : --points)")
    x.add_argument("--points", help="découpe en contour libre : sommets « x,y; x,y; … » (mm depuis X Y, y vers le bas)")
    x.add_argument("--portee", choices=("percage", "placement", "tout"),
                   help="zone interdite : perçage (défaut), placement (zone verrouillée) ou les deux")
    x.set_defaults(fn=cmd_implantation_objet, ecrit=True)
    x = im.add_parser("chemin", help="régler un chemin de routage : profondeur au début et à la fin, section utile")
    for a in ("profil", "projet", "page", "designation"):
        x.add_argument(a)
    x.add_argument("--z")
    x.add_argument("--z2")
    x.add_argument("--section-utile")
    x.set_defaults(fn=cmd_implantation_chemin, ecrit=True)
    x = im.add_parser("passage", help="régler un passage de câblage (Verdrahtungsdurchbruch) : profondeurs, capacité, "
                                      "longueur supplémentaire")
    for a in ("profil", "projet", "page", "designation"):
        x.add_argument(a)
    x.add_argument("--z", help="côté avant : mm devant la surface de montage (vide : défaut)")
    x.add_argument("--z2", help="côté arrière : mm devant la surface (négatif : derrière ; vide : défaut)")
    x.add_argument("--capacite", help="section utile (mm² ; vide : largeur × hauteur)")
    x.add_argument("--longueur-supplementaire", help="mm ajoutés à chaque fil qui le traverse (vide : le standard)")
    x.set_defaults(fn=cmd_implantation_passage, ecrit=True)
    x = im.add_parser("plage", help="régler une plage de routage (Verlegebereich) : profondeur du pavé")
    for a in ("profil", "projet", "page", "designation"):
        x.add_argument(a)
    x.add_argument("--z", help="mm devant la surface de montage (négatif : derrière ; vide : défaut)")
    x.add_argument("--z2", help="autre face du pavé, mm devant la surface (vide : défaut)")
    x.set_defaults(fn=cmd_implantation_plage, ecrit=True)
    x = im.add_parser("jeu-barres", help="régler un jeu de barres (Sammelschienensystem) posé par « objet … jeu_barres » : "
                                         "pôles, entraxe, barre, supports, courant")
    for a in ("profil", "projet", "page", "designation"):
        x.add_argument(a)
    x.add_argument("--poles", help="nombre de pôles, 1 à 5 (vide : 3)")
    x.add_argument("--entraxe", help="distance entre les axes de deux barres (mm ; vide : 60)")
    x.add_argument("--barre-hauteur", help="hauteur d'une barre (mm ; vide : celle de l'article, sinon 30)")
    x.add_argument("--barre-epaisseur", help="épaisseur d'une barre (mm ; vide : celle de l'article, sinon 10)")
    x.add_argument("--supports", help="nombre de supports (vide : automatique, un tous les 500 mm)")
    x.add_argument("--article-support", help="article des supports (vide : aucun)")
    x.add_argument("--courant", help="courant d'emploi (A), pour les pertes des barres (vide : non compté)")
    x.set_defaults(fn=cmd_implantation_jeu_barres, ecrit=lambda a: any(
        getattr(a, k) is not None for k in ("poles", "entraxe", "barre_hauteur", "barre_epaisseur", "supports", "article_support",
                                            "courant")))
    x = im.add_parser("zone", help="portée d'une zone interdite : perçage, placement (zone verrouillée) ou les deux")
    for a in ("profil", "projet", "page", "designation"):
        x.add_argument(a)
    x.add_argument("--portee", choices=("percage", "placement", "tout"), help="sans option : la montrer")
    x.set_defaults(fn=cmd_implantation_zone, ecrit=lambda a: a.portee is not None)
    x = im.add_parser("legende", help="légende d'armoire d'une plaque : numéros de position, légende de fenêtre ou de page")
    for a in ("profil", "projet", "page", "designation"):
        x.add_argument(a)
    x.add_argument("--mode", choices=("fenetre", "page", "aucune"),
                   help="fenetre : numéros et légende sur la page ; page : numéros, légende en rapport ; aucune : repères")
    x.add_argument("--x", help="légende de fenêtre : coin haut gauche (mm réels ; vide : à droite de la plaque)")
    x.add_argument("--y", help="légende de fenêtre : coin haut gauche (mm réels ; vide : en haut de la plaque)")
    x.set_defaults(fn=cmd_implantation_legende, ecrit=lambda a: any(v is not None for v in (a.mode, a.x, a.y)))
    x = im.add_parser("poids", help="poids total de chaque armoire (articles placés, armoire, plaque, profilés)")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("--lieu", help="lieu de montage (+S01) : le seul montré")
    x.add_argument("--detail", action="store_true", help="une ligne par article compté")
    x.set_defaults(fn=cmd_implantation_poids)
    x = im.add_parser("thermique", help="conception thermique : puissance dissipée et échauffement de chaque armoire")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("--lieu", help="lieu de montage (+S01) : le seul montré, celui que les réglages visent")
    x.add_argument("--installation", choices=("libre", "mural", "extremite_libre", "extremite_murale", "milieu_libre",
                                              "milieu_mural", "milieu_mural_couvert", ""),
                   help="installation de l'armoire (IEC/TR 60890) ; vide : libre")
    x.add_argument("--t-ext", help="température extérieure (°C ; vide : 35)")
    x.add_argument("--t-int-max", help="température intérieure admise (°C ; vide : 40)")
    x.add_argument("--simultaneite", help="facteur de simultanéité du champ (0 à 1 ; vide : 1)")
    x.add_argument("--appareil", action="append", metavar="REPERE=FACTEUR",
                   help="facteur de simultanéité propre à un appareil (vide après = : celui du champ)")
    x.add_argument("--detail", action="store_true", help="une ligne par appareil compté")
    x.set_defaults(fn=cmd_implantation_thermique,
                   ecrit=lambda a: bool(a.appareil) or any(v is not None for v in (a.installation, a.t_ext, a.t_int_max, a.simultaneite)))
    x = im.add_parser("trace", help="tracé imposé d'une connexion ou d'un câble (Verlegestreckenvorgabe) ; sans clé : les "
                                    "tracés du lieu")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("cle", nargs="?", help="connexion « de|vers » (ex. =A1+S01-K1:A1|=A1+S01-X1:1) ou câble (-W1)")
    x.add_argument("--par", help="porteurs à traverser dans l'ordre : G1;C2;PC1")
    x.add_argument("--figer", action="store_true", help="figer le tracé routé actuel (routage à jour)")
    x.add_argument("--points", help="tracé dessiné : points de passage x,y,z (mm), chacun accroché à un porteur par @ "
                                    "s'il y a lieu, courbé par ~tension[,angle] (tension 0 à 2, angle de la tangente "
                                    "de -90 à 90°), aligné sur l'arête d'un objet par ^dx,dy,dz (direction de la "
                                    "tangente) : 120,730,34.5@G1~1;300,400,34.5^0,1,0")
    x.add_argument("--aligne-depart", metavar="DX,DY,DZ",
                   help="tracé dessiné : bout de départ aligné tangentiellement sur l'arête de cette direction (dans le "
                        "sens du tracé) au lieu de la direction de son raccordement")
    x.add_argument("--aligne-arrivee", metavar="DX,DY,DZ", help="tracé dessiné : de même pour le bout d'arrivée")
    x.add_argument("--retirer", action="store_true", help="retirer le tracé imposé")
    x.set_defaults(fn=cmd_implantation_trace, ecrit=lambda a: bool(a.cle))
    x = im.add_parser("placer", help="placer un appareil (ou les bornes d'un bornier) aux dimensions de son article")
    for a in ("profil", "projet", "page", "repere"):
        x.add_argument(a)
    x.add_argument("--x", type=float)
    x.add_argument("--y", type=float)
    x.add_argument("--rail", help="désignation du rail (R1) : l'appareil s'y accroche, après le dernier sans --x")
    x.add_argument("--rotation", type=int, default=0, help="0, 90, 180 ou 270 (dimensions échangées à 90 et 270)")
    x.add_argument("--article", type=int, help="rang de l'article à placer (0 : principal ; 1, 2… : supplémentaires)")
    x.add_argument("--accessoires", action="store_true", help="poser les accessoires de rail proposés par la liste des articles")
    x.add_argument("--largeur", type=float, help="article sans dimensions : largeur saisie (mm, avant rotation)")
    x.add_argument("--hauteur", type=float, help="article sans dimensions : hauteur saisie (mm, avant rotation)")
    x.add_argument("--adaptateur", help="article de l'adaptateur qui pose l'appareil sur un jeu de barres (--rail JB1)")
    x.add_argument("--poles", help="pôles du jeu de barres pris par l'appareil : L1, L2-L3, L1-L3, L1+N (défaut : ceux de l'appareil depuis L1)")
    x.set_defaults(fn=cmd_implantation_placer, ecrit=True)
    x = im.add_parser("poles", help="pôles du jeu de barres pris par un appareil posé sur des barres")
    for a in ("profil", "projet", "page", "repere"):
        x.add_argument(a)
    x.add_argument("poles", nargs="?", help="L1, L2-L3, L1-L3, L1+N, L1+L3+N ; absent ou « auto » : par défaut")
    x.set_defaults(fn=cmd_implantation_poles, ecrit=True)
    x = im.add_parser("adaptateur", help="adaptateur de jeu de barres d'un appareil posé sur des barres")
    for a in ("profil", "projet", "page", "repere"):
        x.add_argument(a)
    x.add_argument("article", nargs="?", help="article de l'adaptateur ; absent : l'adaptateur est retiré")
    x.set_defaults(fn=cmd_implantation_adaptateur, ecrit=True)
    x = im.add_parser("accessoires", help="accessoires de rail proposés par la liste d'accessoires d'un article (rail, appareil placé)")
    for a in ("profil", "projet", "page", "cible"):
        x.add_argument(a)
    x.add_argument("--poser", action="store_true", help="poser les accessoires proposés")
    x.add_argument("--article", action="append", help="clé d'article à poser seule (répétable)")
    x.set_defaults(fn=cmd_implantation_accessoires, ecrit=True)
    x = im.add_parser("tourner", help="tourner un appareil placé (0, 90, 180, 270)")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("rotation", type=int)
    x.add_argument("cible")
    x.set_defaults(fn=cmd_implantation_tourner, ecrit=True)
    x = im.add_parser("degagements", help="dégagements de montage d'un appareil placé : les montrer, ou les régler")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    for a in ("haut", "bas", "gauche", "droite"):
        x.add_argument(f"--{a}", type=float, help=f"dégagement {a} propre au placement (mm, vu de face avant rotation)")
    x.add_argument("--article", action="store_true", help="reprendre les dégagements de l'article")
    x.add_argument("cible")
    x.set_defaults(fn=cmd_implantation_degagements,
                   ecrit=lambda a: a.article or any(getattr(a, k) is not None for k in ("haut", "bas", "gauche", "droite")))
    x = im.add_parser("accessoire", help="poser une butée d'extrémité, une plaque d'extrémité ou un séparateur sur un rail")
    for a in ("profil", "projet", "rail", "type"):
        x.add_argument(a)
    x.add_argument("--position", type=float, help="le long du rail (mm réels) ; sinon après le dernier appareil")
    x.add_argument("--largeur", type=float, help="épaisseur le long du rail (mm) ; sinon l'article, sinon le défaut du type")
    x.add_argument("--article")
    x.add_argument("--designation", help="B1, E1, S1… (proposée à défaut)")
    x.set_defaults(fn=cmd_implantation_accessoire, ecrit=True)
    x = im.add_parser("serrer", help="aligner sans écart : serrer les appareils et accessoires d'un rail vers son début ou sa fin")
    for a in ("profil", "projet", "rail"):
        x.add_argument(a)
    x.add_argument("--vers", choices=("debut", "fin"), default="debut",
                   help="debut (gauche, ou haut d'un rail vertical, défaut) ou fin")
    x.set_defaults(fn=cmd_implantation_serrer, ecrit=True)
    x = im.add_parser("dimensions", help="mettre à jour les dimensions des placements depuis leur article")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("cible", nargs="?", help="appareil (-K1) ; sans : tous les appareils placés de la page")
    x.set_defaults(fn=cmd_implantation_dimensions, ecrit=True)
    x = im.add_parser("deplacer", help="déplacer un appareil placé ou un objet d'implantation")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("x", type=float)
    x.add_argument("y", type=float)
    x.add_argument("cible")
    x.set_defaults(fn=cmd_implantation_deplacer, ecrit=True)
    x = im.add_parser("retirer", help="retirer un appareil placé ou un objet d'implantation de la page")
    for a in ("profil", "projet", "page", "cible"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_implantation_retirer, ecrit=True)
    x = im.add_parser("montrer", help="navigateur d'implantation : objets, appareils placés et non placés, contrôles")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("page", nargs="?")
    x.set_defaults(fn=cmd_implantation_montrer)
    x = im.add_parser("exporter-3d", help="modèle 3D du lieu de montage (Pro Panel) : glTF binaire, STEP ou scène JSON")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("--sortie", help="fichier ou dossier (défaut : dossier courant)")
    x.add_argument("--format", choices=("glb", "step", "json"), default="glb",
                   help="glb : glTF binaire (modèles 3D d'article compris) ; step : STEP AP214 en boîtes ; json : la scène")
    x.add_argument("--porte-ouverte", action="store_true", help="porte tournée de son angle d'ouverture (glb)")
    x.set_defaults(fn=cmd_implantation_exporter_3d)
    x = im.add_parser("router", help="router les fils du lieu de montage dans les goulottes (Pro Panel) : longueurs, chemins")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("--reserve", type=float, help="réserve de raccordement à chaque extrémité (mm ; défaut : le standard)")
    x.add_argument("--distance-max", type=float, help="distance maximale d'un point au réseau de routage (mm)")
    x.add_argument("--longueur-supplementaire", type=float, help="longueur ajoutée une fois à chaque fil (mm)")
    x.add_argument("--longueur-passage", type=float, help="mm ajoutés par passage de câblage traversé (défaut : le standard)")
    x.add_argument("--rayon-facteur", type=float, help="rayon de courbure minimal sans article : multiple du diamètre")
    x.add_argument("--courbure-longueur", action="store_true", default=None,
                   help="rayon de courbure pris en compte dans la longueur (chaque coude raccourci)")
    x.add_argument("--diagonale-section", type=float,
                   help="section (mm²) à partir de laquelle un fil rejoint son porteur en diagonale (0 : jamais)")
    x.add_argument("--trace-plage", choices=("diagonal", "orthogonal"), help="pose des fils dans les plages de routage")
    x.add_argument("--etat", action="store_true", help="afficher le routage mémorisé sans router (lecture : ni --acteur ni droit d'écriture)")
    x.set_defaults(fn=cmd_implantation_router, ecrit=_router_ecrit)
    x = im.add_parser("usinages", help="usinages des pièces du lieu de montage (Pro Panel) : plan de perçage, DXF, CSV")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("--piece", help="une pièce : P1 (plaque), T1 (porte), A1-gauche (paroi)… ; défaut : toutes")
    x.add_argument("--dxf", help="dossier (un DXF par pièce) ou fichier (avec --piece)")
    x.add_argument("--csv", help="fichier CSV générique (lieu, pièce, type, x, y, cotes, profondeur)")
    x.add_argument("--svg", help="plan de perçage de la pièce (--piece) : fichier SVG")
    x.add_argument("--zip", help="archive : un DXF par pièce et le CSV")
    x.add_argument("--machine", help="machine d'usinage : ses exceptions de perçage (usinage.machines du standard)")
    x.add_argument("--nc", help="fichier(s) au format de la machine (--machine) : fichier (une pièce, ou zip) ou dossier (un par pièce)")
    x.add_argument("--pdf", help="gabarit de perçage PDF à l'échelle 1:1 (une page par pièce, ou --piece)")
    x.set_defaults(fn=cmd_implantation_usinages)
    x = im.add_parser("fils-machine", help="fichier des fils routés pour une machine de confection des fils du standard")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--machine", help="machine de fils (routage.machines_fils du standard) ; sans : lister les machines")
    x.add_argument("--structure", help="seulement les fils dont un bout est dans cette structure (+S1, =A1)")
    x.add_argument("--sortie", help="fichier ou dossier de sortie (défaut : le dossier courant)")
    x.set_defaults(fn=cmd_implantation_fils_machine)
    x = im.add_parser("decoupe", help="régler une découpe posée à la main : forme ronde, rectangulaire ou contour libre")
    for a in ("profil", "projet", "page", "designation"):
        x.add_argument(a)
    x.add_argument("--forme", choices=("rectangulaire", "ronde", "contour"))
    x.add_argument("--points", help="contour libre : sommets « x,y; x,y; … » (mm depuis le coin haut gauche, y vers le bas)")
    x.set_defaults(fn=cmd_implantation_decoupe, ecrit=True)

    bn = s.add_parser("boite-noire", help="boîtes noires et points de connexion d'appareil").add_subparsers(dest="action", required=True)
    x = bn.add_parser("poser", help="représenter une fonction par une boîte noire")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("x", type=float)
    x.add_argument("y", type=float)
    x.add_argument("repere")
    x.add_argument("--fonction", help="nom de la fonction (défaut : la fonction principale)")
    x.add_argument("--cote", default="haut", choices=["haut", "gauche", "bas", "droite"], help="bord des points générés")
    x.add_argument("--pas", type=float, default=5.0, help="pas entre les points (mm, multiple de 2,5)")
    x.add_argument("--largeur", type=float)
    x.add_argument("--hauteur", type=float)
    x.add_argument("--point", action="append", metavar="DESIGNATION",
                   help="point libre (créé sur la fonction s'il n'y est pas ; répété : autant de points de même désignation)")
    x.add_argument("--avec", action="append", metavar="NOM", help="autre fonction de l'appareil dont les points vont aussi sur la boîte")
    x.add_argument("--sans-points", action="store_true", help="ne pas générer les points de la fonction")
    x.add_argument("--paire", action="store_true", help="renvoi de paire (seconde représentation, sans connexion)")
    x.set_defaults(fn=cmd_boite_noire_poser, ecrit=True)
    x = bn.add_parser("point", help="ajouter un point de connexion d'appareil à une boîte noire")
    for a in ("profil", "projet", "page", "designation", "repere"):
        x.add_argument(a)
    x.add_argument("--fonction")
    x.add_argument("--de", metavar="NOM", help="autre fonction de l'appareil dont le point est représenté")
    x.add_argument("--cote", choices=["haut", "gauche", "bas", "droite"])
    x.add_argument("--position", type=float, help="mm le long du bord depuis le coin haut gauche (défaut : après le dernier point)")
    x.set_defaults(fn=cmd_boite_noire_point, ecrit=True)
    x = bn.add_parser("symbole", help="poser un symbole dans une boîte noire (il prend le repère de la boîte)")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("x", type=float)
    x.add_argument("y", type=float)
    x.add_argument("repere")
    x.add_argument("--fonction", help="fonction de la boîte (défaut : la fonction principale)")
    x.add_argument("--symbole", help="code du symbole (défaut : le premier de la définition)")
    x.add_argument("--definition", help="définition de la fonction créée (défaut : celle du symbole)")
    x.add_argument("--nom", help="nom de la fonction créée")
    x.add_argument("--de", metavar="NOM", help="fonction existante de l'appareil à représenter (aucune fonction créée)")
    x.add_argument("--de-appareil", metavar="REPERE",
                   help="fonction (--de, défaut : principale) d'un autre appareil, imbriqué dans la boîte (-U1-H1)")
    x.add_argument("--variante", default="A")
    x.set_defaults(fn=cmd_boite_noire_symbole, ecrit=True)
    x = bn.add_parser("representation", help="type de représentation d'une boîte noire : principale ou renvoi de paire")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("type", choices=["principale", "paire"])
    x.add_argument("repere")
    x.add_argument("--fonction", help="fonction de la boîte (défaut : la fonction principale)")
    x.add_argument("--repere-affiche", metavar="REPERE",
                   help="renvoi de paire d'une fonction de cet appareil (« BMK (Anzeige) » d'EPLAN)")
    x.add_argument("--fonction-affichee", metavar="NOM", help="fonction de l'appareil affiché, s'il y en a plusieurs")
    x.set_defaults(fn=cmd_boite_noire_representation, ecrit=True)
    x = bn.add_parser("supprimer", help="supprimer une boîte noire avec ce qui est posé dedans (comme EPLAN)")
    for a in ("profil", "projet", "page", "repere"):
        x.add_argument(a)
    x.add_argument("--fonction", help="fonction de la boîte (défaut : la fonction principale)")
    x.add_argument("--sans-contenu", action="store_true", help="la boîte seule : ce qui est posé dedans reste")
    x.set_defaults(fn=cmd_boite_noire_supprimer, ecrit=True)

    sy = s.add_parser("symbole", help="symboles placés et variantes A à H, comme EPLAN").add_subparsers(dest="action", required=True)
    x = sy.add_parser("variantes", help="variantes admises par les symboles du profil")
    x.add_argument("profil")
    x.add_argument("code", nargs="?")
    x.set_defaults(fn=cmd_symbole_variantes)
    x = sy.add_parser("placer", help="représenter une fonction par un symbole de la bibliothèque, ou poser un symbole "
                                     "sans appareil (fonction et appareil créés, repère suivant proposé, comme EPLAN)")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("x", type=float)
    x.add_argument("y", type=float)
    x.add_argument("repere", nargs="?")
    x.add_argument("--article", help="symbole d'abord : appareil créé avec cet article (fabricant:référence)")
    x.add_argument("--lettre", help="symbole d'abord : lettre de classe du repère proposé, si la définition n'en donne pas")
    x.add_argument("--texte", help="symbole d'abord : texte de fonction")
    x.add_argument("--fonction", help="nom de la fonction (défaut : la fonction principale)")
    x.add_argument("--symbole", help="code du symbole (défaut : le premier de la définition)")
    x.add_argument("--variante", default="A", help="A B C D : 0, 90, 180, 270° ; E F G H : les mêmes en miroir")
    x.add_argument("--conducteurs", type=int, help="représentation unifilaire : nombre de conducteurs")
    x.add_argument("--paire", action="store_true", help="renvoi de paire (seconde représentation, sans connexion)")
    x.add_argument("--macro", help="macro de symbole du profil (sélection de symboles) : sa représentation, pour cette fonction")
    x.add_argument("--rotation", type=int, default=0, choices=(0, 90, 180, 270), help="avec --macro : macro tournée entière")
    x.add_argument("--miroir", action="store_true", help="avec --macro : macro retournée entière (avant la rotation)")
    x.set_defaults(fn=cmd_symbole_placer, ecrit=True)
    x = sy.add_parser("reprendre", help="symbole sans repère : il reprend le repère de son voisin (BMK-Übernahme d'EPLAN)")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("x", type=float)
    x.add_argument("y", type=float)
    x.add_argument("--symbole", help="code du symbole")
    x.add_argument("--definition", help="définition de la fonction créée (défaut : celle du symbole)")
    x.add_argument("--nom", help="nom de la fonction créée")
    x.add_argument("--variante", default="A")
    x.add_argument("--direction", choices=("gauche", "dessus", "droite", "dessous"),
                   help="sens de recherche (défaut : selon le cadre, gauche ; dessus sur une page de vue d'ensemble ; "
                        "cadre GOST : droite, dessous)")
    x.add_argument("--boites-seulement", action="store_true",
                   help="« Nur aus Kästen » : seulement le repère de la boîte noire qui contient le symbole")
    x.set_defaults(fn=cmd_symbole_reprendre, ecrit=True)
    x = sy.add_parser("variante", help="changer la variante d'un symbole placé")
    for a in ("profil", "projet", "page", "variante", "repere"):
        x.add_argument(a)
    x.add_argument("--fonction")
    x.set_defaults(fn=cmd_symbole_variante, ecrit=True)
    x = sy.add_parser("remplacer", help="remplacer le symbole d'une fonction posée (« Symbol austauschen » d'EPLAN)")
    for a in ("profil", "projet", "page", "symbole", "repere"):
        x.add_argument(a)
    x.add_argument("--fonction")
    x.set_defaults(fn=cmd_symbole_remplacer, ecrit=True)
    x = sy.add_parser("representation", help="type de représentation d'un symbole placé : principale ou renvoi de paire")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("type", choices=["principale", "paire"])
    x.add_argument("repere")
    x.add_argument("--fonction")
    x.add_argument("--repere-affiche", metavar="REPERE",
                   help="renvoi de paire d'une fonction de cet appareil (« BMK (Anzeige) » d'EPLAN)")
    x.add_argument("--fonction-affichee", metavar="NOM", help="fonction de l'appareil affiché, s'il y en a plusieurs")
    x.set_defaults(fn=cmd_symbole_representation, ecrit=True)
    x = sy.add_parser("renvois", help="affichage des renvois croisés d'un symbole placé (« Querverweisanzeige » d'EPLAN)")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("affichage", choices=["automatique", "jamais", "toujours"])
    x.add_argument("repere")
    x.add_argument("--fonction")
    x.set_defaults(fn=cmd_symbole_renvois, ecrit=True)

    ma = s.add_parser("macro", help="macros de fenêtre et de page (bibliothèque du profil)").add_subparsers(dest="action", required=True)
    x = ma.add_parser("lister", help="macros du profil : variantes, variables, jeux de valeurs")
    x.add_argument("profil")
    x.set_defaults(fn=cmd_macro_lister)
    x = ma.add_parser("inserer", help="insérer une macro (copie, numérotation à l'insertion)")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("x", type=float)
    x.add_argument("y", type=float)
    x.add_argument("code")
    x.add_argument("--variante", help="variante de représentation (A, B…) ; défaut : la première du type de la page")
    x.add_argument("--rotation", type=int, default=0, choices=(0, 90, 180, 270),
                   help="macro de fenêtre, de symbole ou d'implantation tournée entière autour du point d'insertion (degrés, sens horaire)")
    x.add_argument("--miroir", action="store_true",
                   help="macro de fenêtre ou de symbole retournée entière (axe vertical du point d'insertion), avant la rotation")
    x.add_argument("--bord", action="store_true",
                   help="poser aussi le bord de macro, en usage référençant (« insérer aussi le bord de macro » d'EPLAN)")
    x.add_argument("--liee", metavar="INSERTION",
                   help="début de l'identifiant d'une insertion de la même macro : poser une autre représentation sur ses appareils")
    x.add_argument("--jeu", help="jeu de valeurs")
    x.add_argument("--valeur", action="append", metavar="cle=valeur", help="valeur d'une variable (prime sur le jeu)")
    x.add_argument("--structure", help="structure d'insertion (défaut : celle de la page)")
    x.add_argument("--numero", help="macro de page : numéro de la première page (défaut : à la suite)")
    x.add_argument("--adresses", choices=("reprendre", "vider"), default="reprendre",
                   help="adresses automate de la macro : reprises (défaut) ou laissées vides")
    x.set_defaults(fn=cmd_macro_inserer, ecrit=True)
    x = ma.add_parser("inserees", help="macros insérées du projet : variante, jeu, valeurs, page, état (à jour, périmée)")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("--perimees", action="store_true", help="n'afficher que les insertions périmées")
    x.add_argument("--remplacements", action="store_true",
                   help="n'afficher que les objets de remplacement posés (macros à jeux de valeurs ou variables)")
    x.add_argument("--page", help="n'afficher que les insertions de cette page (nom complet ou numéro)")
    x.set_defaults(fn=cmd_macro_inserees)
    x = ma.add_parser("actualiser", help="mettre à jour les insertions périmées sur la macro du profil")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("insertion", nargs="?", help="début de l'identifiant d'une insertion (défaut : toutes les périmées)")
    x.add_argument("--modifications", choices=("conserver", "ecraser"), default="conserver",
                   help="valeur changée dans le projet depuis l'insertion : gardée (défaut) ou écrasée par la macro")
    x.add_argument("--simulation", action="store_true", help="dire ce qui changerait, sans rien écrire")
    x.add_argument("--choix", action="append", metavar="CLE=projet|macro",
                   help="champ changé dans le projet et dans la macro (clé donnée par --simulation) : valeur gardée")
    x.set_defaults(fn=cmd_macro_actualiser, ecrit=True)
    x = ma.add_parser("changer", help="échanger la variante ou le jeu de valeurs d'une macro posée")
    for a in ("profil", "projet", "insertion"):
        x.add_argument(a)
    x.add_argument("--variante", help="autre variante de la macro, de même représentation")
    x.add_argument("--jeu", help="autre jeu de valeurs (« - » : aucun, les valeurs par défaut)")
    x.add_argument("--valeur", action="append", metavar="cle=valeur", help="valeur d'une variable (prime sur le jeu)")
    x.add_argument("--modifications", choices=("conserver", "ecraser"), default="conserver",
                   help="valeur changée dans le projet depuis l'insertion : gardée (défaut) ou écrasée par la macro")
    x.add_argument("--simulation", action="store_true", help="dire ce qui changerait, sans rien écrire")
    x.set_defaults(fn=cmd_macro_changer, ecrit=True)
    x = ma.add_parser("rattacher", help="rattacher à sa macro un contenu posé avant le lien, pour le mettre à jour ensuite")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    x.add_argument("macro", nargs="?", help="code de la macro du profil (défaut : le nom du bord)")
    x.add_argument("--bord", metavar="NOM", help="bord de macro de la page autour du contenu (nom, variante, point d'insertion)")
    x.add_argument("--zone", metavar="x1,y1,x2,y2", help="objets de la page dans cette zone (défaut : le contenu du bord)")
    x.add_argument("--variante", help="variante de la macro (défaut : celle du bord, sinon la première du type de page)")
    x.add_argument("--insertion", metavar="x,y", help="point d'insertion (défaut : recalé sur les symboles de la macro)")
    x.add_argument("--rotation", type=int, default=0, choices=(0, 90, 180, 270))
    x.add_argument("--miroir", action="store_true")
    x.add_argument("--simuler", action="store_true", help="dire ce qui serait rattaché, sans rien écrire")
    x.set_defaults(fn=cmd_macro_rattacher, ecrit=True)
    x = ma.add_parser("oublier", help="détacher une insertion de sa macro (le contenu posé reste)")
    for a in ("profil", "projet", "insertion"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_macro_oublier, ecrit=True)
    x = ma.add_parser("creer", help="créer une macro depuis une page (zone : macro de fenêtre ; page entière : macro de page)")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    _options_ecriture_macro(x)
    x.add_argument("--zone", metavar="x1,y1,x2,y2")
    x.add_argument("--code")
    x.add_argument("--nom")
    x.add_argument("--insertion", metavar="x,y", help="point d'insertion (défaut : le coin haut gauche de la zone)")
    x.add_argument("--variante", default="A", help="lettre de la variante créée (A à P)")
    x.add_argument("--symbole", action="store_true", help="macro de symbole (une seule représentation)")
    x.add_argument("--boite", metavar="REPERE[:FONCTION]", help="macro de boîte noire : la boîte, ses points, textes et graphiques")
    x.set_defaults(fn=cmd_macro_creer, ecrit=True)
    x = ma.add_parser("bord", help="dessiner un bord de macro (Makrokasten) : zone, nom, variante, point d'insertion")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    for a in ("x", "y", "largeur", "hauteur"):
        x.add_argument(a, type=float)
    x.add_argument("nom", help="code de la macro créée depuis le bord")
    x.add_argument("--variante", default="A", help="variante de représentation (A à P)")
    x.add_argument("--symbole", action="store_true", help="bord d'une macro de symbole")
    x.add_argument("--insertion", metavar="x,y", help="point d'insertion (défaut : le coin haut gauche)")
    x.add_argument("--description")
    x.add_argument("--referencant", action="store_true",
                   help="bord référençant : il montre une macro définie ailleurs (la génération l'ignore)")
    x.set_defaults(fn=cmd_macro_bord, ecrit=True)
    x = ma.add_parser("bord-objets", help="affecter à la main des objets à un bord de macro (dedans ou dehors)")
    for a in ("profil", "projet", "nom"):
        x.add_argument(a)
    x.add_argument("--variante", help="variante du bord (défaut : le seul bord définissant de ce nom)")
    x.add_argument("--repere", action="append", metavar="REPERE[:FONCTION]",
                   help="représentations (symboles, boîtes noires, traits de câble, blindages) de l'appareil sur la page du bord")
    x.add_argument("--objet", action="append", metavar="TABLE:ID", help="objet de la page (table et identifiant, tels que listés)")
    g = x.add_mutually_exclusive_group()
    g.add_argument("--retirer", action="store_true", help="retirer ces objets de l'affectation")
    g.add_argument("--remplacer", action="store_true", help="l'affectation devient ces objets")
    g.add_argument("--abandonner", action="store_true", help="abandonner l'affectation manuelle (le bord contient ce qui est dedans)")
    x.set_defaults(fn=cmd_macro_bord_objets, ecrit=True)
    x = ma.add_parser("bords", help="bords de macro du projet")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_macro_bords)
    x = ma.add_parser("generer", help="créer la macro d'un nom depuis ses bords de macro (une variante par bord)")
    for a in ("profil", "projet", "nom"):
        x.add_argument(a)
    _options_ecriture_macro(x)
    x.set_defaults(fn=cmd_macro_generer, ecrit=True)

    ca = s.add_parser("cable", help="câbles : définition, traits sur les pages, affectation des conducteurs").add_subparsers(
        dest="action", required=True)
    x = ca.add_parser("ajouter", help="créer un câble depuis un article de câble")
    for a in ("profil", "projet", "article"):
        x.add_argument(a)
    x.add_argument("--structure")
    x.add_argument("--identifiant", help="repère sans structure (--identifiant=-W1) ; proposé à défaut")
    x.add_argument("--longueur", help="longueur en m (nomenclature)")
    x.add_argument("--libelle")
    x.add_argument("--ordre", choices=("source", "trait", "broches"),
                   help="ordre d'affectation automatique (défaut : source, comme EPLAN ; broches : ordre des broches de la fiche)")
    x.set_defaults(fn=cmd_cable_ajouter, ecrit=True)
    x = ca.add_parser("regler", help="réglages du câble : ordre d'affectation, PE multiples, entrée dans l'armoire")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("--ordre", choices=("source", "trait", "broches"))
    x.add_argument("--pe-multiples", choices=("oui", "non"), help="plusieurs conducteurs PE admis (« Mehrere PE-Adern zulässig »)")
    x.add_argument("--entree", help="câble vers le terrain : entrée dans l'armoire (objet d'implantation EC1 ; plusieurs lieux "
                   "de montage : EC1;EC5;EC6, une par bout dans un lieu, deux par lieu traversé ; vide : aucune)")
    x.add_argument("--longueur-exterieure", help="câble vers le terrain : longueur hors de l'armoire, en m (vide : effacée)")
    x.add_argument("--raccordes", choices=("oui", "non"),
                   help="« Angeschlossene Geräte als Quelle und Ziel verwenden » : source et cible sans les broches")
    x.add_argument("--blindage", metavar="NOM", help="régler ce blindage du câble (SH) : --externe, --raccordes")
    x.add_argument("--externe", choices=("oui", "non"), help="blindage : type de représentation externe (avec --blindage)")
    x.add_argument("--section-alternative", help="section ou diamètre alternatif (14 AWG, 250 kcmil ; vide : effacée)")
    x.add_argument("--automatique", choices=("oui", "non"), help="câble généré automatiquement (non : converti en manuel)")
    x.add_argument("--conducteur", help="régler ce conducteur du câble (BK, 3) : --section-alternative")
    x.set_defaults(fn=cmd_cable_regler, ecrit=True)
    x = ca.add_parser("generer", help="« Kabel automatisch erzeugen » : générer, numéroter les câbles et choisir leur article")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("--pages", help="pages (noms séparés par des virgules ; défaut : tout le projet)")
    x.add_argument("--connexion", nargs=2, action="append", metavar=("DE", "VERS"),
                   help="connexion choisie (désignations -X1:1 -B1:1), quel que soit son lieu de montage ; répétable")
    x.add_argument("--article", help="article de câble imposé (défaut : le plus petit qui convient)")
    x.add_argument("--seulement-completer", action="store_true", help="seulement compléter les câbles existants, n'en créer aucun")
    x.set_defaults(fn=cmd_cable_generer, ecrit=True)
    x = ca.add_parser("supprimer-automatiques", help="supprimer les câbles générés automatiquement (les manuels restent)")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("reperes", nargs="*")
    x.set_defaults(fn=cmd_cable_supprimer_automatiques, ecrit=True)
    x = ca.add_parser("article", help="« Artikel erzeugen » : article de câble confectionné tiré du câble du schéma")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    g = x.add_mutually_exclusive_group(required=True)
    g.add_argument("--dossier", help="dossier du profil sur disque (l'article y est écrit, à charger ensuite)")
    g.add_argument("--dans-profil", action="store_true",
                   help="dans le dossier du profil retenu au chargement, puis bibliothèque rechargée (droit bibliotheque.ecrire)")
    x.add_argument("--reference", required=True, help="référence de l'article créé")
    x.add_argument("--fabricant", help="code fabricant (défaut : celui de l'article du câble)")
    x.add_argument("--designation", help="désignation (défaut : libellé du câble, sinon désignation de son article)")
    x.add_argument("--sortie", help="nom du fichier dans bibliotheque/catalogues/ (défaut : articles-crees)")
    x.add_argument("--remplacer", action="store_true", help="remplacer l'article s'il est déjà dans ce fichier")
    x.add_argument("--simuler", action="store_true", help="ne rien écrire")
    x.set_defaults(fn=cmd_cable_article, ecrit=True)
    x = ca.add_parser("poser", help="tracer une définition de câble en travers des liaisons")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    for a in ("x1", "y1", "x2", "y2"):
        x.add_argument(a, type=float)
    x.add_argument("repere")
    x.set_defaults(fn=cmd_cable_poser, ecrit=True)
    x = ca.add_parser("blindage", help="dessiner le symbole de blindage du câble, avec son point de blindage")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    for a in ("x1", "y1", "x2", "y2"):
        x.add_argument(a, type=float)
    x.add_argument("repere")
    x.add_argument("--raccord", choices=("debut", "fin", "aucun"), default="fin", help="bout qui porte le point de blindage")
    x.add_argument("--direction", choices=("haut", "bas", "gauche", "droite"), default="bas",
                   help="côté d'où part la liaison du point de blindage")
    x.add_argument("--nom", help="nom du blindage (SH1) quand le câble en a plusieurs ; même nom sur plusieurs pages : un seul blindage")
    x.set_defaults(fn=cmd_cable_blindage, ecrit=True)
    x = ca.add_parser("affecter", help="affecter les conducteurs aux connexions coupées (automatique, ou à la main)")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("de", nargs="?")
    x.add_argument("vers", nargs="?")
    x.add_argument("--tout", action="store_true", help="retirer d'abord les affectations automatiques")
    x.add_argument("--conducteur", help="désignation du conducteur (BK, 3, SH) : affectation à la main")
    x.add_argument("--retirer", action="store_true", help="désaffecter le conducteur")
    x.add_argument("--ordre", choices=("source", "trait", "broches"), help="ordre d'affectation (défaut : celui du câble)")
    x.set_defaults(fn=cmd_cable_affecter, ecrit=True)
    x = ca.add_parser("changer-article", help="changer l'article du câble (« Kabel bearbeiten » : conducteurs repris, "
                                              "réaffectation choisie, câble confectionné)")
    for a in ("profil", "projet", "repere", "article"):
        x.add_argument(a)
    x.add_argument("--reaffecter", action="append", default=[], metavar="ANCIEN=NOUVEAU",
                   help="envoyer le conducteur ANCIEN, avec sa connexion, sur la position NOUVEAU du nouvel article")
    x.add_argument("--simuler", action="store_true", help="rapport seulement, rien d'écrit")
    x.set_defaults(fn=cmd_cable_changer_article, ecrit=True)
    x = ca.add_parser("echanger", help="échanger les connexions de deux conducteurs du câble")
    for a in ("profil", "projet", "repere", "conducteur_a", "conducteur_b"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_cable_echanger, ecrit=True)
    x = ca.add_parser("montrer", help="conducteurs du câble et leurs connexions")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("repere", nargs="?")
    x.set_defaults(fn=cmd_cable_montrer)

    fi = s.add_parser("fiche", help="fiches (connecteurs) : définition de fiche, broches mâles et femelles").add_subparsers(
        dest="action", required=True)
    x = fi.add_parser("ajouter", help="créer une fiche, depuis un article de fiche ou vide")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("article", nargs="?")
    x.add_argument("--structure")
    x.add_argument("--identifiant", help="repère sans structure (--identifiant=-X2) ; proposé à défaut")
    x.add_argument("--libelle")
    x.set_defaults(fn=cmd_fiche_ajouter, ecrit=True)
    x = fi.add_parser("broches", help="ajouter des broches à une fiche")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("nombre", type=int)
    x.add_argument("--type", default="male", choices=["male", "femelle", "paire"])
    x.add_argument("--debut", type=int, help="numéro de la première broche (défaut : à la suite)")
    x.set_defaults(fn=cmd_fiche_broches, ecrit=True)
    x = fi.add_parser("montrer", help="broches de la fiche : côtés extérieur (mâle) et intérieur (femelle), potentiels")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("repere", nargs="?")
    x.set_defaults(fn=cmd_fiche_montrer)
    x = fi.add_parser("trier", help="trier les broches : numerique, alphanumerique ou page (ordre graphique)")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("critere", choices=["numerique", "alphanumerique", "page"])
    x.set_defaults(fn=cmd_fiche_trier, ecrit=True)
    x = fi.add_parser("deplacer", help="déplacer une broche dans sa fiche")
    for a in ("profil", "projet", "broche"):
        x.add_argument(a)
    x.add_argument("position", type=int)
    x.add_argument("--type", choices=["male", "femelle", "paire"], help="type de la broche si la désignation en porte deux")
    x.set_defaults(fn=cmd_fiche_deplacer, ecrit=True)
    x = fi.add_parser("apparier", help="apparier une fiche mâle et une fiche femelle de repères différents")
    for a in ("profil", "projet", "male"):
        x.add_argument(a)
    x.add_argument("femelle", nargs="?")
    x.add_argument("--retirer", action="store_true", help="retirer l'appariement de la fiche")
    x.set_defaults(fn=cmd_fiche_apparier, ecrit=True)
    x = fi.add_parser("enficher", help="enficher une fiche de câble confectionné dans l'embase d'un appareil")
    for a in ("profil", "projet", "fiche", "embase"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_fiche_enficher, ecrit=True)

    au = s.add_parser("automate", help="automates : cartes, points de connexion automate, adresses, liste des entrées-sorties"
                      ).add_subparsers(dest="action", required=True)
    x = au.add_parser("ajouter", help="créer une carte d'automate, depuis un article d'automate ou vide")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("article", nargs="?")
    x.add_argument("--structure")
    x.add_argument("--identifiant", help="repère sans structure (--identifiant=-A1) ; proposé à défaut")
    x.add_argument("--libelle")
    x.add_argument("--station", "--automate", dest="station", help="station (CPU) dont la carte fait partie")
    x.add_argument("--chassis", help="châssis (rack) de la carte")
    x.add_argument("--emplacement", help="emplacement (slot) de la carte dans son châssis")
    x.add_argument("--adresse-depart", type=int, help="octet de départ de la carte (adresse la carte)")
    x.add_argument("--format", help="format d'adresse du standard")
    x.set_defaults(fn=cmd_automate_ajouter, ecrit=True)
    x = au.add_parser("regler", help="réglages d'une carte : station, châssis, emplacement, adresse de départ, format")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("--station", "--automate", dest="station")
    x.add_argument("--chassis")
    x.add_argument("--emplacement")
    x.add_argument("--adresse-depart")
    x.add_argument("--format")
    x.add_argument("--cpu", help="oui : la carte est la CPU de sa station (ses réglages valent pour la station) ; non")
    x.add_argument("--cpus", help="noms de CPU séparés par des virgules : celui de la CPU, ou ceux des CPU qui traitent "
                                  "la carte (station à plusieurs CPU) ; vide efface")
    x.add_argument("--a-supprimer", help="oui : marquer la carte pour suppression ; non : la démarquer")
    x.set_defaults(fn=cmd_automate_regler, ecrit=True)
    x = au.add_parser("station", help="réglages par CPU : CPU de la station et format d'adresse hérité par ses cartes")
    for a in ("profil", "projet", "station"):
        x.add_argument(a)
    x.add_argument("--cpu", help="repère de la carte CPU de la station (vide : plus de CPU)")
    x.add_argument("--format", help="format d'adresse de la station, porté par sa CPU (vide efface)")
    x.set_defaults(fn=cmd_automate_station, ecrit=True)
    x = au.add_parser("stations", help="stations du projet : CPU, format d'adresse et d'où il vient pour chaque carte")
    x.add_argument("profil")
    x.add_argument("projet")
    x.set_defaults(fn=cmd_automate_stations)
    x = au.add_parser("changer-article", help="changer l'article d'une carte (points repris par désignation)")
    for a in ("profil", "projet", "article", "repere"):
        x.add_argument(a)
    x.add_argument("--simuler", action="store_true", help="rapport seulement, rien n'est écrit")
    x.set_defaults(fn=cmd_automate_changer_article, ecrit=True)
    x = au.add_parser("relier", help="relier deux ports de bus (liaison de bus, câble de bus)")
    for a in ("profil", "projet", "port_a", "port_b"):
        x.add_argument(a)
    x.add_argument("--cable", help="câble de bus qui porte la liaison (repère d'un câble du projet)")
    x.set_defaults(fn=cmd_automate_relier, ecrit=True)
    x = au.add_parser("delier", help="retirer la liaison de bus entre deux ports")
    for a in ("profil", "projet", "port_a", "port_b"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_automate_delier, ecrit=True)
    x = au.add_parser("bus", help="topologie de bus : maître, ordre des stations, ports, liaisons, contrôles")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("bus", nargs="?")
    x.set_defaults(fn=cmd_automate_bus)
    x = au.add_parser("points", help="ajouter des points de connexion automate à une carte")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    x.add_argument("nombre", type=int, nargs="?", default=1)
    x.add_argument("--type", default="DI", help="DI, DO, AI, AO ou alimentation")
    x.add_argument("--debut", type=int, help="numéro du premier point (défaut : à la suite)")
    x.add_argument("--designation", action="append", help="désignation donnée (répétable) : L+, M…")
    x.add_argument("--poles", help="points multipolaires : pôles séparés par des virgules ({d} : la désignation) : {d}+,{d}-")
    x.set_defaults(fn=cmd_automate_points, ecrit=True)
    x = au.add_parser("point", help="saisir l'adresse, le mnémonique, le texte de fonction, la voie ou le bus d'un point")
    for a in ("profil", "projet", "repere"):
        x.add_argument(a)
    for a in ("--adresse", "--mnemonique", "--texte", "--voie", "--bus"):
        x.add_argument(a)
    x.add_argument("--adresse-station", help="point de bus : adresse de station sur le bus")
    x.add_argument("--poles", help="pôles du point multipolaire, séparés par des virgules ({d} : la désignation)")
    x.add_argument("--systeme", help="port de bus : système de bus (profinet, profibus, asi…)")
    x.add_argument("--sens", help="port de bus : entree ou sortie (vide : les deux)")
    x.add_argument("--maitre", help="port de bus : oui s'il est le maître du bus, non sinon")
    x.add_argument("--reseau-physique", help="port de bus : nom du réseau physique (« Physisches Netz » d'EPLAN)")
    x.add_argument("--interface", help="port de bus : nom de l'interface de bus de la carte (X1…)")
    x.add_argument("--principal", help="port de bus : oui s'il est le port principal de son interface de bus, non sinon")
    x.add_argument("--a-supprimer", help="oui : marquer le point pour suppression ; non : le démarquer")
    x.set_defaults(fn=cmd_automate_point, ecrit=True)
    x = au.add_parser("adresser", help="adresser les points des cartes (depuis leur adresse de départ)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("reperes", nargs="*")
    x.add_argument("--debut", type=int, help="octet de départ de la première carte ; les suivantes se suivent")
    x.add_argument("--format", help="format d'adresse du standard (gardé sur les cartes)")
    x.add_argument("--manquants", action="store_true", help="n'adresser que les points sans adresse")
    x.add_argument("--station", "--automate", dest="station", help="seulement les cartes de cette station")
    x.set_defaults(fn=cmd_automate_adresser, ecrit=True)
    x = au.add_parser("montrer", help="liste des entrées-sorties : adresses, mnémoniques, raccordements")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("repere", nargs="?")
    x.set_defaults(fn=cmd_automate_montrer)
    x = au.add_parser("vue-ensemble", help="poser la vue d'ensemble automate d'une carte sur une page de vue d'ensemble")
    for a in ("profil", "projet", "page", "repere"):
        x.add_argument(a)
    x.add_argument("--x", type=float, default=40)
    x.add_argument("--y", type=float, default=60)
    x.add_argument("--cote", default="haut", help="bord des points : haut, bas, gauche, droite")
    x.add_argument("--pas", type=float, default=10.0, help="pas entre deux points (mm)")
    x.add_argument("--designation", action="append", help="point donné (répétable) ; défaut : tous")
    x.set_defaults(fn=cmd_automate_vue_ensemble, ecrit=True)
    x = au.add_parser("aml", help="exporter la configuration automate en AutomationML (échange avec le logiciel d'automate)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--structure", help="filtre de structure des cartes exportées")
    x.add_argument("--station", help="seulement les cartes de cette station")
    x.add_argument("--sortie", help="fichier ou dossier de sortie (défaut : le dossier courant)")
    x.set_defaults(fn=cmd_automate_aml)
    x = au.add_parser("mnemoniques", help="importer une table de mnémoniques (csv : adresse, mnémonique, texte de fonction)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("fichier")
    x.add_argument("--station", help="rapprocher les adresses dans cette station seulement")
    x.add_argument("--simuler", action="store_true", help="rapport seulement, rien n'est écrit")
    x.add_argument("--remplacer", action="store_true", help="remplacer un mnémonique déjà saisi")
    x.add_argument("--forcer", action="store_true", help="écrire ce qui s'applique malgré les conflits")
    x.add_argument("--format", choices=("csv", "sdf", "seq", "asc", "xlsx"), help="format du fichier (défaut : son extension, sinon deviné)")
    x.set_defaults(fn=cmd_automate_mnemoniques, ecrit=True)
    x = au.add_parser("liste-affectation", help="exporter la liste d'affectation (SDF, SEQ, ASC de STEP 7, ou csv)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--format", choices=("sdf", "seq", "asc", "csv"), default="sdf", help="format du fichier (défaut : sdf)")
    x.add_argument("--station", help="seulement les cartes de cette station")
    x.add_argument("--cpu", help="seulement les cartes de cette CPU (station à plusieurs CPU)")
    x.add_argument("--sortie", help="fichier ou dossier de sortie (défaut : le dossier courant)")
    x.set_defaults(fn=cmd_automate_liste_affectation)
    x = au.add_parser("mnemoniques-auto", help="mnémoniques automatiques par suivi des cibles (repère du capteur ou de l'actionneur raccordé)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--station", help="seulement les cartes de cette station")
    x.add_argument("--format", help="format du mnémonique : {nom}, {identifiant}, {repere}, {point}, {adresse}, {carte} (défaut : {nom})")
    x.add_argument("--remplacer", action="store_true", help="remplacer un mnémonique déjà saisi")
    x.add_argument("--simuler", action="store_true", help="rapport seulement, rien n'est écrit")
    x.set_defaults(fn=cmd_automate_mnemoniques_auto, ecrit=True)
    x = au.add_parser("deplacer", help="déplacer les entrées-sorties d'un point automate vers un autre (mnémonique, texte, représentations échangés)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("source", help="point automate source (-A1:I0)")
    x.add_argument("cible", help="point automate cible (-A1:I5)")
    x.add_argument("--voie", action="store_true", help="déplacer toute la voie du point source vers la voie du point cible")
    x.set_defaults(fn=cmd_automate_deplacer, ecrit=True)
    x = au.add_parser("importer-aml", help="importer la configuration automate d'un fichier AutomationML (mise à jour "
                      "par repère, cartes et points absents créés, rien supprimé)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("fichier")
    x.add_argument("--station", help="importer seulement les cartes de cette station")
    x.add_argument("--simuler", action="store_true", help="rapport seulement, rien n'est écrit")
    x.add_argument("--changer-articles", action="store_true",
                   help="changer l'article d'une carte existante quand le fichier en donne un autre (points repris)")
    x.set_defaults(fn=cmd_automate_importer_aml, ecrit=True, annulable="importer")

    li = s.add_parser("liaisons", help="numérotation des liaisons").add_subparsers(dest="action", required=True)
    x = li.add_parser("numeroter", help="poser les numéros des liaisons qui n'en ont pas (points de définition automatiques)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--tout", action="store_true", help="retirer d'abord les numéros automatiques et tout renuméroter")
    x.add_argument("--pages", help="pages à numéroter (noms séparés par des virgules ; défaut : tout le projet)")
    x.add_argument("--simuler", action="store_true", help="aperçu : numéros avant et après, rien n'est écrit")
    x.set_defaults(fn=cmd_liaisons_numeroter, ecrit=True)
    x = li.add_parser("lister", help="connexions avec numéro, couleur et section effectifs")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--arbre", action="store_true",
                   help="vue arbre : par structure puis par appareil, chaque connexion sous sa source et sous sa cible")
    x.set_defaults(fn=cmd_liaisons_lister)
    x = li.add_parser("dessiner", help="ligne de liaison dessinée entre deux points de connexion (alignés ou non)")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    for a in ("x1", "y1", "x2", "y2"):
        x.add_argument(a, type=float)
    x.add_argument("--coude", action="append", metavar="x,y", help="coude de la ligne (répétable, du premier bout vers le second)")
    x.set_defaults(fn=cmd_liaisons_dessiner, ecrit=True)
    x = li.add_parser("modifier", help="propriétés d'une connexion (navigateur des connexions) : écrites sur ses points de "
                                       "définition, un point posé au besoin")
    for a in ("profil", "projet", "de", "vers"):
        x.add_argument(a)
    x.add_argument("--numero", help="numéro (vide : effacé)")
    x.add_argument("--couleur")
    x.add_argument("--section")
    x.add_argument("--type", dest="type_conducteur", help="type de conducteur")
    x.add_argument("--section-alternative", help="section ou diamètre alternatif : 14 AWG, 250 kcmil (vide : effacée)")
    x.set_defaults(fn=cmd_liaisons_modifier, ecrit=True)
    x = li.add_parser("interruptions", help="navigateur des interruptions : nom, page, potentiel, renvois")
    x.add_argument("profil")
    x.add_argument("projet")
    x.set_defaults(fn=cmd_liaisons_interruptions)
    x = li.add_parser("definir", help="point de définition de liaison : numéro, couleur, section, type, paire, externe")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    for a in ("x", "y"):
        x.add_argument(a, type=float)
    x.add_argument("--numero")
    x.add_argument("--couleur")
    x.add_argument("--section", type=float)
    x.add_argument("--type", dest="type_conducteur", help="type de conducteur")
    x.add_argument("--paire", help="indice de paire (Paarindex : 1, 1.1)")
    x.add_argument("--externe", action="store_true", help="type de représentation externe de la connexion")
    x.add_argument("--section-alternative", help="section ou diamètre alternatif : 14 AWG, 250 kcmil")
    x.set_defaults(fn=cmd_liaisons_definir, ecrit=True)
    x = li.add_parser("noeud", help="symbole de liaison et ordre de câblage choisi au nœud (cibles)")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    for a in ("x", "y"):
        x.add_argument(a, type=float)
    x.add_argument("--type", choices=("t", "angle", "double"), default="t",
                   help="symbole posé s'il n'y en a pas en X Y (double : double dérivation)")
    x.add_argument("--variante", help="variante A à D du symbole posé")
    ordre = x.add_mutually_exclusive_group()
    ordre.add_argument("--cibles", help="1re et 2e cible d'un T (droite,bas), les trois d'une double dérivation, la cible d'un "
                                        "angle, en directions de la page")
    ordre.add_argument("--lecture", action="store_true", help="ordre de lecture du schéma (cibles effacées)")
    x.add_argument("--representation", choices=("point", "t", "projet"),
                   help="dérivation en T dessinée en point ou en T, propre au nœud (projet : le réglage du projet)")
    x.set_defaults(fn=cmd_liaisons_noeud, ecrit=True)
    x = li.add_parser("echanger", help="échanger source et cible d'une connexion (comme EPLAN)")
    for a in ("profil", "projet", "de", "vers"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_liaisons_echanger, ecrit=True)
    x = li.add_parser("garder-fil", help="garder un fil entre deux bornes d'un même bornier : pas de pont créé d'office (comme EPLAN)")
    for a in ("profil", "projet", "de", "vers"):
        x.add_argument(a)
    x.add_argument("--retirer", action="store_true", help="retirer « garder un fil » : la règle du pont d'office revient")
    x.set_defaults(fn=cmd_liaisons_garder_fil, ecrit=True)
    x = li.add_parser("couper", help="point de coupure : interrompt une liaison de l'autoconnecting, sans dessin (comme EPLAN)")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    for a in ("x", "y"):
        x.add_argument(a, type=float)
    x.add_argument("--retirer", action="store_true", help="retirer le point de coupure posé en X Y")
    x.set_defaults(fn=cmd_liaisons_couper, ecrit=True)
    x = li.add_parser("interruption", help="interruption : renvoi en chaîne (défaut) ou en étoile, tous les renvois (comme EPLAN)")
    for a in ("profil", "projet", "page"):
        x.add_argument(a)
    for a in ("x", "y"):
        x.add_argument(a, type=float)
    x.add_argument("--cle", help="clé (nom du potentiel ou de la liaison) ; pose l'interruption s'il n'y en a pas en X Y")
    x.add_argument("--direction", choices=("haut", "bas", "gauche", "droite"))
    x.add_argument("--etoile", choices=("oui", "non"), help="source d'étoile (Sternquelle) : les autres renvoient à elle seule")
    x.add_argument("--tous", choices=("oui", "non"), help="afficher tous les renvois de la clé, pas seulement le partenaire")
    x.set_defaults(fn=cmd_liaisons_interruption, ecrit=True)

    po = s.add_parser("potentiel", help="navigateur des potentiels").add_subparsers(dest="action", required=True)
    x = po.add_parser("lister", help="potentiels du projet : nom, nature, type, couleur, section, bornes")
    x.add_argument("profil")
    x.add_argument("projet")
    x.set_defaults(fn=cmd_potentiel_lister)
    x = po.add_parser("modifier", help="modifier un potentiel (écrit sur ses points de définition)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("potentiel", help="numéro (P3), nom ou désignation d'une de ses bornes")
    x.add_argument("--nom")
    x.add_argument("--type", help="type de potentiel (rôle : L, N, PE…)")
    x.add_argument("--nature", help="AC ou DC")
    x.add_argument("--tension")
    x.add_argument("--couleur")
    x.add_argument("--section")
    x.set_defaults(fn=cmd_potentiel_modifier, ecrit=True)

    x = s.add_parser("nomenclature", help="liste d'articles calculée")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--structure")
    x.add_argument("--regrouper", action="store_true")
    x.set_defaults(fn=cmd_nomenclature)

    x = s.add_parser("positions", help="numéroter les positions de la nomenclature (Positionsnummerierung)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--depart", type=int, default=1, help="valeur de départ (1)")
    x.add_argument("--pas", type=int, default=1, help="pas (1)")
    x.add_argument("--par-position", action="store_true",
                   help="un numéro par position ; sinon le même numéro pour un même article")
    x.add_argument("--reprise", choices=("aucune", "structure", "=", "+"), default="aucune",
                   help="reprendre la numérotation à chaque structure, fonction (=) ou lieu (+)")
    x.add_argument("--manquants", action="store_true", help="garder les numéros enregistrés, numéroter les autres")
    x.add_argument("--numero", action="append", metavar="CLE=N", help="numéro saisi pour une position (clé de l'aperçu)")
    x.add_argument("--simuler", action="store_true", help="aperçu : rien n'est écrit")
    x.add_argument("--effacer", action="store_true", help="oublier les numéros enregistrés (numéros calculés)")
    x.add_argument("--reglage", action="store_true", help="afficher le réglage de la dernière numérotation")
    x.set_defaults(fn=cmd_positions, ecrit=True)

    rev = s.add_parser("revision", help="révisions : création, figer, visas, révisions de page, comparaison").add_subparsers(dest="action", required=True)
    x = rev.add_parser("creer", help="ouvrir une révision (brouillon)")
    for a in ("profil", "projet", "description"):
        x.add_argument(a)
    x.add_argument("--evenement", default="brouillon", choices=["brouillon", "validation", "refonte"])
    x.set_defaults(fn=cmd_revision_creer, ecrit=True)
    x = rev.add_parser("figer", help="figer la révision ouverte")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--motif", help="motif de la modification des pages révisées")
    x.set_defaults(fn=cmd_revision_figer, ecrit=True)
    x = rev.add_parser("decrire", help="description et motif de la modification d'une page révisée")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("page", help="page (=A1+S01/1)")
    x.add_argument("--indice", help="révision visée (défaut : la dernière figée)")
    x.add_argument("--description", help="description de la modification de la page (vide : celle de la révision)")
    x.add_argument("--motif", help="motif de la modification (vide : effacé)")
    x.set_defaults(fn=cmd_revision_decrire, ecrit=True)
    x = rev.add_parser("viser", help="apposer un visa (établi, vérifié…) sur une révision (--indice ; défaut : la dernière)")
    for a in ("profil", "projet", "etape"):
        x.add_argument(a)
    x.add_argument("--initiales")
    x.add_argument("--indice")
    x.set_defaults(fn=cmd_revision_viser, ecrit=True)
    x = rev.add_parser("montrer", help="révisions du projet et leurs visas")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--indice")
    x.set_defaults(fn=cmd_revision_montrer)
    for nom, fn, aide in (("verifier", cmd_revision_verifier, "vérifié par / le d'une révision figée ou d'une de ses pages"),
                          ("valider", cmd_revision_valider, "validé par / le, après la vérification")):
        x = rev.add_parser(nom, help=aide)
        x.add_argument("profil")
        x.add_argument("projet")
        x.add_argument("--indice", help="révision visée (défaut : la dernière figée)")
        x.add_argument("--page", help="la révision de cette page (=A1+S01/1) plutôt que celle du projet")
        x.add_argument("--initiales", help="défaut : celles de l'utilisateur")
        x.set_defaults(fn=fn, ecrit=True)
    x = rev.add_parser("pages", help="révisions de page : indice propre à chaque page et historique")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--page", help="limiter à une page (=A1+S01/1)")
    x.set_defaults(fn=cmd_revision_pages)
    x = rev.add_parser("nuages", help="nuages de révision (zones modifiées depuis la dernière révision figée)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--page", help="limiter à une page (=A1+S01/1)")
    x.add_argument("--afficher", action="store_true", help="afficher les nuages dans les rendus et le PDF")
    x.add_argument("--masquer", action="store_true", help="masquer les nuages")
    x.set_defaults(fn=cmd_revision_nuages, ecrit=True)
    x = rev.add_parser("comparer", help="comparer deux révisions figées, ou deux projets")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--de", help="indice de départ (vide : l'état courant)")
    x.add_argument("--a", help="indice d'arrivée (vide : l'état courant)")
    x.add_argument("--autre-projet", help="comparer avec un autre projet")
    x.add_argument("--autre-profil", help="profil de l'autre projet (défaut : le même)")
    x.set_defaults(fn=cmd_revision_comparer)

    com = s.add_parser("commentaire", help="commentaires de relecture des pages, import des annotations d'un PDF relu").add_subparsers(dest="action", required=True)
    x = com.add_parser("ajouter", help="poser un commentaire sur une page")
    for a in ("profil", "projet", "page", "texte"):
        x.add_argument(a)
    x.add_argument("--forme", default="texte", choices=["texte", "rectangle", "polygone"])
    x.add_argument("--x", type=float, default=20.0, help="mm depuis le bord gauche")
    x.add_argument("--y", type=float, default=20.0, help="mm depuis le bord haut")
    x.add_argument("--largeur", type=float)
    x.add_argument("--hauteur", type=float)
    x.add_argument("--points", help="sommets suivants d'un polygone : x,y;x,y")
    x.add_argument("--statut", default="aucun", choices=["aucun", "en_cours", "accepte", "rejete", "annule", "termine"])
    x.set_defaults(fn=cmd_commentaire_ajouter, ecrit=True)
    x = com.add_parser("lister", help="commentaires du projet")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--page", help="limiter à une page (=A1+S01/1)")
    x.add_argument("--statut", choices=["aucun", "en_cours", "accepte", "rejete", "annule", "termine"])
    x.set_defaults(fn=cmd_commentaire_lister)
    x = com.add_parser("modifier", help="changer le texte ou l'état de relecture d'un commentaire")
    for a in ("profil", "projet", "id"):
        x.add_argument(a)
    x.add_argument("--texte")
    x.add_argument("--statut", choices=["aucun", "en_cours", "accepte", "rejete", "annule", "termine"])
    x.set_defaults(fn=cmd_commentaire_modifier, ecrit=True)
    x = com.add_parser("repondre", help="répondre à un commentaire")
    for a in ("profil", "projet", "id", "texte"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_commentaire_repondre, ecrit=True)
    x = com.add_parser("supprimer", help="supprimer un commentaire, ou tous ceux du projet, d'une page ou d'un état")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("id", nargs="?")
    x.add_argument("--tous", action="store_true", help="tous les commentaires du projet")
    x.add_argument("--page", help="ceux de cette page (=A1+S01/1)")
    x.add_argument("--statut", choices=["aucun", "en_cours", "accepte", "rejete", "annule", "termine"])
    x.set_defaults(fn=cmd_commentaire_supprimer, ecrit=True)
    x = com.add_parser("importer", help="reprendre les annotations d'un PDF relu comme commentaires")
    for a in ("profil", "projet", "fichier"):
        x.add_argument(a)
    x.add_argument("--remplacer", action="store_true", help="supprimer d'abord les commentaires importés d'un PDF")
    x.set_defaults(fn=cmd_commentaire_importer, ecrit=True)

    x = s.add_parser("exporter", help="exporter selon un gabarit d'export du standard")
    for a in ("profil", "projet", "gabarit"):
        x.add_argument(a)
    x.add_argument("--structure", help="filtre de structure (+S01)")
    x.add_argument("--format")
    x.add_argument("--option", action="append", metavar="cle=valeur")
    x.add_argument("--sortie", default=".")
    x.set_defaults(fn=cmd_exporter)

    ra = s.add_parser("rapport", help="rapports en pages (formulaires du standard)").add_subparsers(dest="action", required=True)
    x = ra.add_parser("ajouter", help="ajouter un rapport au projet (pages générées par « generer »)")
    for a in ("profil", "projet", "formulaire", "numero"):
        x.add_argument(a)
    x.add_argument("--structure", help="structure des pages générées (=A1&ELI)")
    x.add_argument("--filtre", help="filtre de structure des données (+S01)")
    x.add_argument("--decoupage", choices=["aucun", "installation", "lieu", "installation_lieu"],
                   help="un bloc de pages par repère de structure")
    x.set_defaults(fn=cmd_rapport_ajouter, ecrit=True)
    x = ra.add_parser("decouper", help="découper un rapport en blocs de pages par repère de structure")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("rang", type=int)
    x.add_argument("decoupage", choices=["aucun", "installation", "lieu", "installation_lieu"])
    x.set_defaults(fn=cmd_rapport_decouper, ecrit=True)
    x = ra.add_parser("lister", help="rapports en pages du projet")
    x.add_argument("profil")
    x.add_argument("projet")
    x.set_defaults(fn=cmd_rapport_lister)
    x = ra.add_parser("generer", help="régénérer un rapport, ou tous (actualiser)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("rang", type=int, nargs="?")
    x.set_defaults(fn=cmd_rapport_generer, ecrit=True)
    x = ra.add_parser("lignes", help="lignes des pages de rapport qui portent un appareil (nomenclature d'abord)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("repere")
    x.set_defaults(fn=cmd_rapport_lignes)
    x = ra.add_parser("supprimer", help="supprimer un rapport et ses pages")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("rang", type=int)
    x.set_defaults(fn=cmd_rapport_supprimer, ecrit=True)
    x = ra.add_parser("integrer", help="poser un rapport intégré dans une page de schéma (tableau d'un formulaire, comme EPLAN)")
    for a in ("profil", "projet", "page", "formulaire"):
        x.add_argument(a)
    x.add_argument("x", type=float)
    x.add_argument("y", type=float)
    x.add_argument("--largeur", type=float, help="largeur du cadre (mm ; défaut : 180)")
    x.add_argument("--hauteur", type=float, help="hauteur du cadre (mm ; défaut : 60) : les lignes qui n'y tiennent pas sont signalées")
    x.add_argument("--filtre", help="filtre de structure des données (+S01)")
    x.set_defaults(fn=cmd_rapport_integrer, ecrit=True)
    x = ra.add_parser("integres", help="rapports intégrés du projet")
    x.add_argument("profil")
    x.add_argument("projet")
    x.set_defaults(fn=cmd_rapport_integres)
    x = ra.add_parser("retirer-integre", help="retirer un rapport intégré de sa page")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("rang", type=int)
    x.set_defaults(fn=cmd_rapport_retirer_integre, ecrit=True)
    x = ra.add_parser("figer", help="figer un rapport : ses pages gardent leur contenu, « generer » le passe")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("rang", type=int)
    x.add_argument("--degeler", action="store_true", help="dégeler : le rapport se régénère de nouveau")
    x.set_defaults(fn=cmd_rapport_figer, ecrit=True)
    rm = ra.add_parser("modele", help="modèles de rapports du projet (réglages nommés, « Auswertungsvorlagen » d'EPLAN)"
                       ).add_subparsers(dest="quoi", required=True)
    x = rm.add_parser("ajouter", help="ajouter un modèle de rapport au projet")
    for a in ("profil", "projet", "formulaire", "numero"):
        x.add_argument(a)
    x.add_argument("--nom", help="nom du modèle (défaut : 0001, 0002…)")
    x.add_argument("--structure", help="structure des pages générées (=A1&ELI)")
    x.add_argument("--filtre", help="filtre de structure des données (+S01)")
    x.add_argument("--decoupage", choices=["aucun", "installation", "lieu", "installation_lieu"],
                   help="un bloc de pages par repère de structure")
    x.set_defaults(fn=cmd_rapport_modele_ajouter, ecrit=True)
    x = rm.add_parser("depuis", help="faire un modèle d'un rapport du projet (rang donné par « rapport lister »)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("rang", type=int)
    x.add_argument("--nom", help="nom du modèle (défaut : 0001, 0002…)")
    x.set_defaults(fn=cmd_rapport_modele_depuis, ecrit=True)
    x = rm.add_parser("lister", help="modèles de rapports du projet")
    x.add_argument("profil")
    x.add_argument("projet")
    x.set_defaults(fn=cmd_rapport_modele_lister)
    x = rm.add_parser("supprimer", help="supprimer un modèle (son rapport reste)")
    for a in ("profil", "projet", "nom"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_rapport_modele_supprimer, ecrit=True)
    x = rm.add_parser("exporter", help="écrire les modèles du projet dans un fichier XML")
    for a in ("profil", "projet", "fichier"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_rapport_modele_exporter)
    x = rm.add_parser("importer", help="reprendre les modèles d'un fichier XML dans le projet")
    for a in ("profil", "projet", "fichier"):
        x.add_argument(a)
    x.add_argument("--remplacer", action="store_true", help="remettre les modèles de même nom aux réglages du fichier")
    x.set_defaults(fn=cmd_rapport_modele_importer, ecrit=True)
    x = rm.add_parser("generer", help="créer ou actualiser en un coup les rapports des modèles (tous, ou ceux nommés)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("noms", nargs="*")
    x.set_defaults(fn=cmd_rapport_modele_generer, ecrit=True)

    for nom, fn, aide in (("annuler", cmd_annuler, "annuler la dernière opération de l'acteur dans le projet (ligne de "
                           "commande ou éditeur, comme Ctrl+Z)"),
                          ("retablir", cmd_retablir, "rétablir la dernière opération annulée de l'acteur (comme Ctrl+Y)")):
        x = s.add_parser(nom, help=aide)
        x.add_argument("profil")
        x.add_argument("projet")
        x.add_argument("--nombre", "-n", type=int, default=1, help="nombre d'opérations, la plus récente d'abord")
        x.set_defaults(fn=fn, ecrit=True, annulable=False)
    x = s.add_parser("historique", help="pile d'annulation de l'acteur dans le projet (à annuler, à rétablir)")
    x.add_argument("profil")
    x.add_argument("projet")
    x.set_defaults(fn=cmd_historique)

    def options_recherche(x) -> None:
        from tableau.db.recherche import CATEGORIES

        x.add_argument("profil")
        x.add_argument("projet")
        x.add_argument("terme", help="texte cherché ; jokers * (plusieurs caractères) et ? (un caractère), [*] littéral")
        x.add_argument("--casse", action="store_true", help="respecter la casse")
        x.add_argument("--mot-entier", action="store_true", help="mot entier seulement")
        x.add_argument("--categorie", action="append", choices=CATEGORIES,
                       help="où chercher (répétable ; toutes par défaut) : repères, textes de fonction, propriétés, "
                            "automate, dessin libre, numéros de liaison, potentiels, pages, révisions")
        x.add_argument("--page", action="append", help="page où chercher (=A1+S01/2 ou 2), répétable")

    x = s.add_parser("rechercher", help="rechercher un texte dans le projet (repères, textes, propriétés, liaisons, "
                                        "pages), comme « Suchen » d'EPLAN")
    options_recherche(x)
    x.add_argument("--ids", action="store_true", help="écrire l'id de chaque résultat (pour remplacer --resultat)")
    x.add_argument("--tri", help="ordre de la liste : lieu (ordre du projet, par défaut), nom, champ, valeur, page ; "
                                 "« - » devant pour l'ordre inverse (--tri=-valeur)")
    x.add_argument("--csv", action="store_true", help="écrire la liste en CSV (« ; » : objet, propriété, valeur, page, "
                                                     "raison s'il n'est pas modifiable)")
    x.set_defaults(fn=cmd_rechercher)
    x = s.add_parser("remplacer", help="remplacer un texte dans le projet, comme « Ersetzen » d'EPLAN (une opération "
                                       "annulable ; objets refusés listés)")
    options_recherche(x)
    x.add_argument("remplacement", help="texte mis à la place du terme trouvé (vide : retiré)")
    x.add_argument("--resultat", action="append", help="id d'un résultat à remplacer (rechercher --ids), répétable ; "
                                                       "tous par défaut")
    x.add_argument("--simuler", action="store_true", help="dire ce qui serait remplacé, sans rien écrire")
    x.set_defaults(fn=cmd_remplacer, ecrit=True, annulable="remplacer")

    x = s.add_parser("pdf", help="PDF des pages du projet")
    x.add_argument("profil")
    x.add_argument("projet")
    x.add_argument("--structure", help="filtre de structure (+S01)")
    x.add_argument("--page", action="append", help="nom de page (=A1+S01/2 ou 2), répétable")
    x.add_argument("--sortie", default=".")
    x.add_argument("--sans-liens", action="store_true", help="PDF sans liens cliquables (renvois, sommaire)")
    x.add_argument("--sans-nuages", action="store_true", help="PDF sans les nuages de révision")
    x.add_argument("--signets", choices=("structure", "type", "plat"), default="structure",
                   help="signets rangés par structure (défaut, comme EPLAN), par type de page ou à plat")
    x.add_argument("--zoom", type=float, nargs="?", const=120.0, metavar="MM",
                   help="saut d'un renvoi zoomé sur l'objet visé, vue de MM mm de haut (sans valeur : 120, comme EPLAN)")
    x.add_argument("--signets-appareils", action="store_true",
                   help="signets supplémentaires par appareil, vers chacune de ses représentations")
    x.add_argument("--documents", nargs="?", const="", metavar="DOSSIER",
                   help="zip du PDF et des documents liés (copiés sous documents/, liens relatifs) ; DOSSIER : où lire "
                        "les chemins relatifs (défaut : documents/ du dossier du profil, sinon le dossier courant)")
    x.add_argument("--langue", help="langue de sortie (« PDF-Ausgabesprache » d'EPLAN) : l'une des langues du projet ; "
                                     "défaut : celle du projet ; fichier P1-de.pdf dans un dossier")
    x.add_argument("--pdfa", action="store_true",
                   help="PDF/A-2b pour l'archivage (polices incorporées, profil ICC sRGB, métadonnées XMP), comme "
                        "« Archivierungsformat PDF/A » d'EPLAN ; sans documents liés")
    x.add_argument("--couleur", choices=("couleur", "noir_blanc", "gris"), default="couleur",
                   help="mode de couleur, comme « Ausgabe » d'EPLAN : en couleur (défaut), noir et blanc (tout en noir "
                        "sur blanc) ou en gris ; les images gardent leurs couleurs")
    x.set_defaults(fn=cmd_pdf)

    x = s.add_parser("api", help="servir l'API HTTP de lecture (FastAPI)")
    x.add_argument("--hote", default="127.0.0.1")
    x.add_argument("--port", type=int, default=8000)
    x.add_argument("--hote-autorise", action="append", metavar="NOM",
                   help="nom accepté dans l'en-tête Host en plus de localhost, 127.0.0.1, [::1] et de --hote (répétable, "
                        "ou TABLEAU_HOTES_AUTORISES) : nom public derrière un proxy inverse ou cloudflared ; "
                        "« * » lève le contrôle (déconseillé : DNS rebinding)")
    x.add_argument("--ecriture", action="store_true",
                   help="autoriser l'écriture (éditeur), au nom de --acteur ou de l'utilisateur connecté")
    x.add_argument("--authentification", choices=("aucune", "mot_de_passe"), default="aucune",
                   help="aucune : acteur déclaré, poste local (défaut) ; mot_de_passe : chaque requête porte son utilisateur")
    x.add_argument("--cookie-securise", action="store_true",
                   help="cookie de session toujours Secure (défaut : Secure quand la requête arrive en HTTPS)")
    x.add_argument("--duree-session", type=float, help="heures de validité d'une session (défaut : 12)")
    o = x.add_argument_group("OpenID Connect", "connexion par un fournisseur d'identité, en plus du mot de passe")
    o.add_argument("--oidc-emetteur", help="émetteur (issuer), ex. https://sso.exemple.ch/realms/atelier "
                                           "(ou TABLEAU_OIDC_EMETTEUR)")
    o.add_argument("--oidc-client", help="identifiant du client (ou TABLEAU_OIDC_CLIENT)")
    o.add_argument("--oidc-secret-env", default="TABLEAU_OIDC_SECRET",
                   help="variable d'environnement du secret du client (défaut : TABLEAU_OIDC_SECRET ; vide : client public)")
    o.add_argument("--oidc-redirection", help="adresse de retour déclarée chez le fournisseur "
                                              "(défaut : <adresse du serveur>/connexion/oidc/retour)")
    o.add_argument("--oidc-portees", help="portées demandées (défaut : « openid profile email »)")
    o.add_argument("--oidc-correspondance", choices=("identifiant", "courriel"), default="identifiant",
                   help="utilisateur local retrouvé par identifiant (défaut) ou par courriel vérifié")
    o.add_argument("--oidc-revendication", help="revendication portant l'identifiant (défaut : preferred_username)")
    o.add_argument("--oidc-creer", action="store_true",
                   help="créer (sans rôle) l'utilisateur inconnu à sa première connexion (désactivé par défaut)")
    o.add_argument("--oidc-nom", help="libellé du bouton de connexion de l'éditeur (défaut : OpenID Connect)")
    x.set_defaults(fn=cmd_api)
