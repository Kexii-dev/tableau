# Restes de l'inventaire EPLAN (2026-11-20)

Tri de tout ce que l'[inventaire](inventaire-eplan.md) marque encore ❌, « non fait », « reste » (y compris dans les
lignes ✅) et des remarques restantes des recettes (`docs/recette-*.md`). Hors tri : la largeur mobile
(pas prévue). Les points « à vérifier » de l'inventaire (comportement d'EPLAN non documenté,
choix déjà faits) ne sont pas des manques et n'y figurent pas.

Catégories :

- **(a)** faisable maintenant, sans service extérieur ni format fermé, avec une estimation (j = journée de travail) ;
- **(b)** dépend d'un service extérieur ;
- **(c)** format fermé ou spécification de fabricant non publiée ;
- **(d)** écarté par décision (la décision est citée).

Bilan : **(a) 34**, dont **6 faits** dans le premier lot (branche `inventaire-restes`), **6 faits** dans le lot 2b (branche `restes-lot-2b`), plus les messages de l'API et les sorties communes de la CLI, **7 faits** dans le lot 3, **1 fait** dans le lot 4 (lecture filtrée par structure), **1 fait** dans le lot 5 (sorties propres à chaque commande de la CLI en FR/DE/EN), **5 faits** dans le lot 6 (plus l'aide de la CLI et les constats de l'import XML en FR/DE/EN, restes du lot 5), **1 fait** dans le lot 7 (annuler les écritures faites hors de l'éditeur), **1 fait** dans le lot 8 (Aide › Guide d'utilisation), et 6 qui restent, dont 4 notions floues à préciser avant d'écrire ; **(b) 4** ; **(c) 6** ; **(d) 12**.

## (a) Faisable maintenant

### Fait dans le premier lot (`inventaire-restes`)

| Reste | Source | Ce qui est fait |
|---|---|---|
| Remplacer le symbole d'une représentation posée (« Symbol austauschen ») | recette édition (« Remplacer le symbole (maquette 4) n'existe pas ») | `symbole` de `PATCH /placements/{id}`, `tableau symbole remplacer`, menu contextuel « Remplacer le symbole… » ; comme EPLAN : un symbole de la même fonction, pas plus de points de connexion que l'ancien ; variante gardée si admise, sinon A ; annulable |
| Propriétés du projet modifiables | recette UI étapes 1-2 (« affichage seul, pas de modification sans API ») | `PATCH /projets/{id}` (titre, propriétés libres fusionnées, valeur vide : retirée), `tableau projet modifier`, fenêtre Projet › Propriétés du projet… (lecture seule : affichage) |
| PDF : zoom au saut | inventaire § 9 (« zoom au saut ») | « Zoom verwenden » / « Zoomstufe » d'EPLAN (désactivé par défaut, 120 mm) : destination `/FitR` centrée sur l'objet visé (symbole, interruption, boîte, pont) ; `?zoom=`, `--zoom [MM]`, fenêtre d'export PDF de l'éditeur (signets et zoom, retenus par navigateur) |
| Traduction : casse | inventaire § 11 (« casse de la traduction ») | « Gross-/Kleinschreibung beachten » (`traduction.casse`) et casse de sortie (`casse_sortie` : dictionnaire, majuscules, minuscules, initiale) ; standard, `--casse`, `--casse-sortie`, API, fenêtre Traduire |
| Image des contacts d'une fonction non posée | inventaire § 2 (« texte seul, faute de symbole ») | dessinée par le dessin « image des contacts » du symbole que la sélection de symboles proposerait, sans renvoi |
| Désignations de tous les points d'une borne (« Anschlussbezeichnungen (alle) ») | inventaire § 6 | champ `points` de l'édition en masse des bornes (`1¶2`, `;` admis), API, `bornier modifier --points`, fenêtre Propriétés des bornes ; autant de désignations que de points, tout ou rien |

Corrigé dans l'inventaire au passage : « variantes de représentation d'une macro par type de page » (§ 9) est fait
depuis longtemps (`VarianteMacro.representation`, insertion liée) ; « tableau n'a pas de suppression de page »
(§ 9, fusion) ne vaut plus : une page se supprime avec son contenu (`DELETE /pages/{id}?vider=true`, éditeur ; ses
appareils restent, non placés ; Ctrl+Z la rend entière), pas encore depuis la ligne de commande.

### Fait dans le lot `restes-lot-2b`

| Reste | Source | Ce qui est fait |
|---|---|---|
| Coller : fenêtre « garder / renuméroter » les repères, aperçu accroché au pointeur | recette édition | mode d'insertion d'EPLAN (« Einfügemodus » : ne pas modifier, numéroter, numéroter avec marque « ? », format = types numérotés, préfixe, « toujours utiliser ce mode ») ; API `appareils`, `types`, `prefixe` de `coller` et `dupliquer` ; l'extrait suit le pointeur jusqu'au clic, Échap annule |
| Aller à la ligne de nomenclature depuis un symbole | recette UI 5-6 | lignes des pages de rapport liées à leurs repères ; API `lignes_rapport`, `tableau rapport lignes`, Aller à › Ligne de nomenclature (page ouverte, ligne en évidence) |
| Renvoi de paire d'une **boîte noire** vers un autre repère | inventaire § 4 | `rattacher_paire` sur une boîte : fonction et points de la boîte suivent l'appareil affiché ; API, `boite-noire representation`, touche Q |
| Fusion XML : écraser une page existante | inventaire § 9 | `pages_existantes=ecraser` (API, `--pages-existantes ecraser`, fenêtre Fusionner XML) ; suppression d'une page avec son contenu (`supprimer_page`) |
| Projet de base d'un profil (« partir d'un modèle ») | recette UI 5-6 | `projets_base/*.xml` du profil ; nouveau projet depuis un projet de base, projet écrit comme projet de base (API, CLI `projet base`, éditeur) ; `coffret` dans le profil de démonstration |
| Messages de l'API (404, 400…) et sorties de la CLI en FR/DE/EN | inventaire § 11 | tous les messages propres de l'API au catalogue (`api.*`, `refus_http`) ; sorties communes de la CLI (`cli.*`) ; les lignes de résultat de chaque commande, restées en français, ont été traduites au lot 5 |

### Fait dans le lot 3

| Reste | Source | Ce qui est fait |
|---|---|---|
| Traduction à la saisie | inventaire § 11 | « Bei Eingabe übersetzen » d'EPLAN ([aide](https://www.eplan.help/en-us/infoportal/content/Plattform/2.9/Content/htm/translategui_h_onlineuebersetzen.htm)) : réglage `traduction.a_la_saisie` du standard (désactivé par défaut, comme EPLAN), changeable par projet (`Projet.traduction_saisie`, migration 0050, échange XML) ; tout texte multilingue créé ou changé (structure, appareil, fonction, page, texte libre) reçoit les autres langues du projet depuis le dictionnaire, par toute écriture (hook du journal), segment et casse du standard ; langue saisie à la main jamais écrasée ; traduction du dictionnaire qui suit le texte source quand il change (retirée s'il n'y est plus) ; ni import ou fusion XML, ni annulation ; `projet modifier --traduction-saisie oui\|non\|standard`, `traduction_saisie` de `PATCH /projets/{id}`, Outils › Traduire à la saisie (case cochée) |
| Mots-clés à paramètre `%0` du dictionnaire | inventaire § 11 | comme EPLAN ([aide](https://www.eplan.help/en-us/infoportal/content/Plattform/2.9/Content/htm/translatedbgui_k_zahlen.htm)) : « Moteur %0 » vaut pour « Moteur 3 » (nombre entier ou décimal, à la place du même paramètre dans la traduction, ordre libre) ; entrée exacte d'abord, puis le mot-clé le plus précis ; plus de 10 chiffres : pas de paramètre ; en segment entrée, phrase et mot ; liste des manquants exportée avec `%0` (une ligne pour « Moteur 3 » et « Moteur 4 ») ; « Moteur %0 » au dictionnaire de démonstration. Non fait : l'option d'EPLAN 2.9 qui étend un paramètre aux nombres signés ou avec `/` (on admet entier et décimal) |
| PDF : copie des documents liés | inventaire § 9 | « Extern verknüpfte Dokumente in Ausgabeverzeichnis kopieren » ([aide](https://www.eplan.help/en-us/infoportal/content/Plattform/2.9/Content/htm/pdfexportgui_r_allgemein.htm)) : zip du PDF et des documents (`documents/`, noms en double numérotés), liens du PDF relatifs vers les copies ; chemins relatifs lus dans `documents/` du dossier du profil (ou `--documents DOSSIER`), sans en sortir ; chemin absolu lu par la ligne de commande seulement (jamais par l'API : un utilisateur ne fait pas lire un fichier du serveur) ; introuvable ou refusé : lien gardé, signalé ; `tableau pdf --documents`, `?documents=true` (en-tête `X-Tableau-Documents`), case de la fenêtre d'export PDF (téléchargement du zip) |
| PDF : signets supplémentaires par appareil | inventaire § 9 | l'aide d'EPLAN cite une arborescence des appareils du PDF (« device tree », [aide](https://www.eplan.help/en-us/infoportal/content/Plattform/2.9/Content/htm/pdfexportgui_r_bmseiten.htm)) sans la décrire : un signet « Appareils » (« Betriebsmittel », « Devices »), un signet par repère avec son libellé, sous lui un signet par représentation exportée (symbole, boîte noire : page et colonne ; appareil placé : sa page d'implantation), zoomé dessus avec le zoom au saut ; désactivé par défaut ; `--signets-appareils`, `?appareils=true`, case de la fenêtre d'export. Non fait : les pages d'appareil d'EPLAN (« Generate device pages » : une page de données par appareil) |
| Contraste des couleurs tirées des données | recette UI étape 7 | `editeur/couleurs.js` (`couleurLisible`) : la teinte d'un fil ou d'un câble routé est éclaircie (thème sombre) ou assombrie (thème clair) juste assez pour 3:1 sur le fond de la vue 3D, inchangée si elle suffit, refaite au changement de thème ; pastille de la liste des fils : teinte exacte, contour `--teinte-bord` vérifié à 3:1 ; test par node sur toutes les couleurs de fil (`tests/test_ui_style.py`) |
| Mise à jour d'une insertion de macro faite avant le lien | inventaire § 8 | `rattacher_insertion` : objets choisis (ou contenu d'un bord de macro, qui devient référençant, comme le bord posé avec une macro) rattachés à une macro de fenêtre ou de symbole ; point d'insertion recalé sur les symboles (décalage le plus fréquent), appareils retrouvés par leur représentation au même endroit, puis par identifiant ; insertion **périmée** (sans empreinte), que la mise à jour reprend en gardant repères et textes du projet ; objet déjà d'une insertion refusé ; `tableau macro rattacher`, `POST /pages/{id}/insertions` (`simuler` : aperçu), menu contextuel « Rattacher à une macro… » d'un bord de macro et d'une sélection (aperçu, puis confirmation). Non fait : macro de page (l'insérer à nouveau) ; l'aide d'EPLAN ne décrit pas de commande équivalente (EPLAN reconnaît une macro placée par son bord de macro) |
| Images de l'archive EDZ | inventaire § 3 | images ordinaires (PNG, JPEG, GIF, BMP, signature vérifiée, 10 Mo au plus) visées par `P_ARTICLE_PICTUREFILE`, retrouvées par leur nom sans dossier ni casse, copiées dans `bibliotheque/images/<nom>/` (simulation : rien d'écrit) ; l'article les désigne (`image: images/<nom>/fichier.png`) ; image orpheline ignorée, image fausse refusée (avertissement) |

### Fait dans le lot 4

| Reste | Source | Ce qui est fait |
|---|---|---|
| Lecture filtrée par structure (droits) | inventaire § 1 | voir ci-dessous |

**Lecture filtrée par structure.** EPLAN n'a pas de droit de lecture par repère de structure ; la notion voisine
documentée est la **zone de travail** (« Definierte Bearbeitungsbereiche », [principe](https://eplan.help/en-us/infoportal/content/Plattform/2.9/Content/htm/workingsection_k_prinzip.htm),
[définition par l'administrateur du projet](https://eplan.help/en-us/infoportal/content/Plattform/2.9/Content/htm/workingsection_h_adminbereichedefinieren.htm)) :
un filtre sur les repères de structure, des éditeurs affectés depuis la gestion des droits, les navigateurs qui ne
montrent que la zone, les pages de rapport hors zone qui ne s'actualisent pas, et un « % » devant le nom du projet.
tableau s'y aligne pour la lecture : un utilisateur qui ne lit un projet que par des rôles limités à des structures
(`utilisateur affecter … --projet P --structure =A1+S01`) ne voit que cette partie, partout.

- **Mécanisme** (`tableau.db.acces`, `VueLecture`) : la session de lecture (API, commandes de lecture de la CLI avec
  `--acteur`) ajoute à chaque requête ORM des critères (`with_loader_criteria`) qui écartent l'illisible ; tout ce qui
  se calcule de la session — schéma, rendu SVG, renvois croisés, image des contacts, potentiels, navigateurs
  (appareils, câbles, bornes, fiches, automates, bus, potentiels, connexions), contrôles, nomenclature, exports de
  gabarit, PDF, DXF, XML, 3D, recherche de l'éditeur (faite sur ce que l'API a donné), compteurs et aperçu de
  l'accueil — se calcule sur la seule partie lisible. Un filet refuse un objet caché qui serait chargé malgré tout.
- **Règles** (refus par défaut, les mêmes que pour l'écriture) : page ou appareil lisible si sa structure est
  couverte (`=A1` couvre `=A1.2`, pas `=A10`) ; **sans structure : illisible** ; objet de page ou d'appareil
  (symbole, boîte noire, définition de câble, liaison, fonction, point, borne, pont, affectation de conducteur,
  liaison de bus, macro insérée) lisible si **toutes** ses structures le sont — **objet mixte caché** (un symbole de
  `=A2-K1` posé sur une page de `=A1` n'est pas montré ; EPLAN rattache une connexion à la zone dès qu'un de ses
  bouts y est, ce qui révélerait l'autre bout) ; **pages de rapport cachées** (contenu calculé sur le projet entier ;
  nomenclature, exports et PDF se calculent à la demande sur la partie lisible) ; repère de structure lisible s'il
  est couvert, niveau supérieur d'une structure du rôle, ou s'il situe une page ou un appareil lisible ; le projet
  lui-même (code, titre, propriétés, révisions) reste lisible, mais **pas l'instantané ni le diff d'une révision
  figée** (comparer avec une révision figée : 403 `acces.revision_entiere` ; pas de nuages de révision), ni le
  résultat mémorisé du routage d'un lieu et ses tracés imposés (ils couvrent tout le lieu), ni un marquage de
  message traité dont le constat n'est pas visible (liste « sans objet » vide).
- **Non-fuite** : un objet caché ou d'un projet illisible répond **404 comme un objet inconnu**, même message (avant :
  403 « lecture refusée » pour un autre projet) ; recherche d'une page ou d'un appareil par nom ou repère (CLI, API)
  : un caché est inconnu, aussi pour une écriture ; un refus d'écriture hors portée ne nomme pas un lieu illisible
  (`acces.hors_portee_masque`) ; flux d'événements réduit à ce qui est lisible (pages, appareils, objets, compte
  refait ; un événement de la seule partie cachée, ou le verrou d'une cible cachée, ne part pas).
- **Écriture** : la session d'écriture n'est pas filtrée (le journal doit voir tout ce qu'une écriture touche pour
  refuser tout ou rien) ; les objets qu'une requête désigne sont contrôlés comme en lecture.
- **Éditeur** : il ne reçoit que la partie lisible (arborescence, navigateurs, onglets retenus, renvois : un renvoi
  vers une page cachée n'existe pas) ; « % » devant le nom du projet (comme EPLAN), bulle « Lecture limitée aux
  structures … » ; `lecture_partielle` dans `GET /profils/{code}/projets`.

Non fait : un rôle limité à `&` (type de document) cache tous les appareils (ils n'ont pas cet aspect), comme
pour l'écriture ; les nuages de révision et la comparaison avec une révision figée ne sont pas recalculés sur la
partie lisible (refusés) ; les sorties d'une commande d'**écriture** de la CLI ne sont pas filtrées (seule la
désignation des objets l'est) ; les contrôles calculés sur la partie lisible peuvent signaler ce que la partie
cachée complète (point de bus dont le partenaire est caché, réseau non nommé), sans rien en nommer.

### Fait dans le lot 5

| Reste | Source | Ce qui est fait |
|---|---|---|
| Sorties propres à chaque commande de la CLI en FR/DE/EN | inventaire § 11 | voir ci-dessous |

**Sorties de la ligne de commande dans la langue de l'interface.** Comme EPLAN, qui affiche ses dialogues et ses
messages dans la langue de l'interface, chaque ligne de résultat de `tableau` (environ 380 `print`, les refus
`ValueError` et les `SystemExit` de `cli.py`, `cli_acces.py` et `cli_projets.py`) passe par le catalogue FR/DE/EN
(`src/tableau/textes_controles/*.yaml`, environ 580 clés `cli.<commande>.<message>`, paramètres nommés) ; la langue
est celle des messages du contrôle : `--langue fr|de|en`, sinon `LANG` (fr ou de), sinon le français.

- `tr(clé, **paramètres)` (`tableau.constats`) rend un texte dans la langue d'affichage ; les fragments facultatifs
  sont des `msg(…)` imbriqués, traduits dans la même langue ; les noms du noyau déjà au catalogue sont repris
  (types d'objets d'implantation, vues, droits et règles par leur libellé dans la langue).
- Les valeurs de données (repères, noms, chemins, codes, adresses) ne se traduisent pas ; les sorties `--json` et
  le contenu des fichiers écrits ne changent pas.
- **Nombres** au séparateur décimal de la langue, comme les messages du contrôle : « 72,5 » en français et en
  allemand, « 72.5 » en anglais (les coordonnées saisies en retour, `--points 70,600;…`, gardent le point).
  Corrigé au passage : un nombre décimal sans format (`{x}`) bouclait à l'affichage.
- Allemand à la suisse (« ss »), pas d'espace avant « : » en allemand et en anglais, termes allemands d'EPLAN
  (Betriebsmittel, BMK, Klemmleiste, Seite, Makro, Makrokasten, Blackbox, Prüfschema, Verlegebereich,
  Verdrahtungsdurchbruch, Auswertung…).
- Les résumés calculés par le dépôt et affichés par la CLI (chargement de la bibliothèque, bilan des constats,
  diff de révision, traduction, insertion, mise à jour et rattachement de macro, remarques de l'import DXF) sont des
  `Texte` : ils se lisent en français comme avant (API, journal) et se traduisent à l'affichage.
- Tests (`tests/test_cli_traduite.py`) : mêmes clés et mêmes paramètres dans les trois catalogues, typographie
  allemande et anglaise des textes `cli.*`, aucune chaîne française littérale dans un `print`, un `SystemExit` ou un
  `ValueError` des trois modules (liste blanche explicite : un code de vue, l'adresse de l'éditeur), sorties de
  commandes en allemand et en anglais, séparateur décimal.

Non fait : les codes affichés tels quels (état d'un article importé, nature d'une ligne de diff, gravité) restent les
codes du noyau. (L'aide de la CLI et les constats de l'import XML sont faits dans le lot 6.)

### Fait dans le lot 6

| Reste | Source | Ce qui est fait |
|---|---|---|
| PDF/A | inventaire § 9 | **PDF/A-2b** : « Archivierungsformat PDF/A » de l'export PDF d'EPLAN ([aide](https://www.eplan.help/en-us/infoportal/content/Plattform/2.9/Content/htm/pdfexportgui_r_allgemein.htm)) écrit du PDF/A-1b ; tableau écrit du 2b parce que CairoSVG dessine les pages avec des groupes de transparence, interdits en PDF/A-1. `tableau.exports.pdfa` : polices incorporées par cairo (celles du système, trouvées par fontconfig ; contrôlé, refus `refus.pdf.pdfa_police` sinon), **profil ICC sRGB v2** calculé à partir de la définition publique de sRGB (primaires IEC 61966-2-1 adaptées à D50, courbe de transfert ; mêmes couleurs que le sRGB de littleCMS, vérifié par Pillow), intention de sortie `GTS_PDFA1`, **XMP** (`pdfaid:part` 2, `conformance` B, titre, outil, producteur, dates) non compressé et accordé à `/Info`, `/ID`, annotations imprimables (`/F 4`), `/Launch` (interdit) changé en `/URI` (chemin relatif encodé, absolu en `file:`), `/Interpolate` retiré ; comme EPLAN, sans documents liés (`--pdfa` avec `--documents` : refus) ; `tableau pdf --pdfa`, `?pdfa=true`, case « Format d'archivage PDF/A » de la fenêtre d'export |
| Hachure pleine à îlots (surface trouée du dessin libre) | inventaire § 9 | `ilots` d'une polyligne fermée (migration 0051) : contours intérieurs, remplissage pair-impair ; SVG en chemin composé (`fill-rule: evenodd`, `data-ilots`), PDF par cairo, DXF en une HATCH pleine à frontière extérieure et frontières intérieures (style normal) ; import DXF : contours d'une hachure pleine rangés en surfaces trouées (`surfaces_trouees`, un îlot dans un îlot de nouveau plein) ; suivent le déplacement, la copie, les macros (tournées, retournées), l'instantané, l'échange XML (`<ilot>`) ; `--ilot`, `ilots` de `POST /pages/{id}/objets`. EPLAN n'a pas de surface trouée (« Fläche füllen » d'une forme fermée seulement) : extension, l'éditeur ne dessine pas encore d'îlot à la main |
| Sens de report horizontal du cadre (NFPA) | inventaire § 4 | « Berichtsrichtung » du Plotrahmen (`FRAME_EVALUATION_DIRECTION`, 0 vertical, 1 horizontal ; IEC et GOST d'ordinaire verticaux, NFPA horizontal, [API d'EPLAN](https://eplan.help/en-us/infoportal/content/api/2.9/Eplan.EplApi.DataModelu~Eplan.EplApi.DataModel.MasterData.PlotFramePropertyList~FRAME_EVALUATION_DIRECTION.html)) : `sens_report: horizontal` du gabarit de cartouche (absent : vertical, l'empreinte des profils existants ne change pas) ; `Cadre.chemin(x, y)` : la colonne en vertical, la **ligne** en horizontal, pour les renvois croisés, l'image des contacts, les renvois d'interruption et de paire, les lieux des messages, les signets par appareil du PDF, le jeton `{colonne}` des repères et de la numérotation des liaisons. EPLAN numérote aussi les bornes « selon le sens du cadre » ([aide](https://eplan.help/en-us/infoportal/content/Plattform/2.9/Content/htm/news_p_klemmen_nummerierungzeilenweise_213728.htm)) : la numérotation des bornes de tableau ne dépend pas de la position (inchangée). Flou, non inventé : le format des numéros de ligne d'un cadre NFPA d'EPLAN (les libellés restent ceux de la grille du gabarit) et la place de l'image des contacts en NFPA |
| Alignement sur une arête au bout raccordé (tracé dessiné 3D) | inventaire § 12 | `aligne_depart`, `aligne_arrivee` du tracé dessiné (sans migration : options du premier et du dernier point) ; la direction de l'arête, orientée dans le sens du tracé, remplace celle du raccordement (`courbe_trace.sens_effectif`, même calcul dans `courbe_trace.js`, comparé par node) ; routage, longueur, rayon contrôlé ; `--aligne-depart`, `--aligne-arrivee`, API `PUT …/routage/traces` ; dans la visionneuse 3D et sur la page d'implantation : A, clic sur un raccordement (le bout), puis sur l'arête (Maj : sens inverse ; Suppr : le bout suit de nouveau son raccordement) |
| STEP : couleurs et structure d'assemblage (lecteur XDE d'OpenCASCADE) | inventaire § 12 | maillage par `STEPCAFControl_Reader` (couleurs et noms, sans calques, propriétés, PMI) dans le processus séparé : arbre de l'assemblage en nœuds nommés du glTF (occurrences placées, nom de l'occurrence sinon de la pièce), couleurs de face, d'occurrence, de pièce ou héritées en matériaux (une primitive par couleur) ; fichier qui déclare des références externes (`DOCUMENT_FILE`, `EXTERNAL_SOURCE`) : lecteur simple, rien n'est suivi ; tests sautés sans l'extra `step` |
| Aide de la CLI en FR/DE/EN (reste du lot 5) | inventaire § 11 | `tableau.cli_aide` : `--langue` lu avant la construction du parseur (sinon `LANG`, sinon le français), textes d'aide des commandes et options traduits au catalogue (`aide.*`, 584 clés tirées de l'arbre des commandes ; le français reprend le code, vérifié par test), textes d'argparse (« usage: », « options », erreurs de saisie) par son `gettext` (`aide.argparse.*`) |
| Constats de l'import et de la fusion XML au catalogue (reste du lot 5) | inventaire § 11 | `import.*` : `message` (français), `gabarit`, `parametres`, `texte` dans la langue d'affichage, comme les constats de l'API ; ligne de commande et éditeur montrent `texte` |

Vérification PDF/A : veraPDF 1.30.1 (flatpak `org.verapdf.veraPDF` de Flathub, installé pour l'utilisateur le
21/11/2026, commande `~/.local/bin/verapdf`) valide le PDF/A-2b du projet de démonstration (PASS). Les tests contrôlent la structure (intention
de sortie et profil ICC, XMP et `/Info`, `/ID`, polices incorporées, annotations, actions interdites) ; un test lance
veraPDF (`--flavour 2b`) s'il est présent (`verapdf` dans le PATH, ou `TABLEAU_VERAPDF`, par exemple
`flatpak run --command=verapdf org.verapdf.veraPDF`). Limite connue : cairo prend la police par son nom
(`sans-serif`) sans repli par caractère ; un caractère absent de la police deviendrait le glyphe `.notdef`, que PDF/A
refuse.

### Fait dans le lot 7

| Reste | Source | Ce qui est fait |
|---|---|---|
| Annuler les écritures faites hors de l'éditeur (CLI, import XML) | recette édition (« Annuler ne couvre pas les écritures faites hors de l'éditeur ») | chaque commande d'écriture de la ligne de commande (`--acteur NOM`) est **une opération** de la pile d'annulation de cet utilisateur dans le projet, la même que celle de l'éditeur (`tableau.db.annulation`, sans migration : `origine` `cli` dans le libellé, un groupe par commande) ; fusion XML (« Fusionner »), import DXF et AutomationML (« Importer ») par la CLI comme par l'API ; `tableau annuler` / `tableau retablir PROFIL PROJET [--nombre N]`, `tableau historique PROFIL PROJET` ; `GET /projets/{id}/historique?pile=true` ; l'éditeur montre « Annuler : Fusionner 530 objets (ligne de commande) » et relit la pile quand sa fenêtre revient au premier plan ; textes FR/DE/EN au catalogue (`annulation.*`, `cli.annulation.*`, `aide.annuler`…) |

Règles choisies :

- **Une pile par projet et par utilisateur, d'où que viennent ses écritures.** L'acteur de la ligne de commande
  (`--acteur`) et celui de l'éditeur (`--acteur` du serveur, ou l'utilisateur connecté) sont le même utilisateur s'ils
  ont le même nom : l'éditeur annule une commande de cet utilisateur, `tableau annuler` une écriture de l'éditeur, dans
  l'ordre de la pile. Une nouvelle écriture, d'où qu'elle vienne, vide ce qui était à rétablir. Un script qui appelle
  l'API sans l'en-tête `X-Tableau-Annulable` n'entre pas dans la pile (il peut l'envoyer).
- **Conflit** : la règle existante — un objet de l'opération changé depuis par un autre refuse l'annulation (409 dans
  l'API, code 1 et le nom de l'auteur dans la CLI), rien n'est fait, la pile est vidée jusqu'à cette opération.
  `--nombre N` : ce qui est déjà annulé reste, le refus est dit.
- **Pas annulables** (rien n'est noté, le suivi s'arrête au premier flush) : ce qui crée ou supprime un projet (`projet
  creer`, `projet importer-xml`, `projet base nouveau`), ce qui touche une révision ; ce qui ne touche pas un projet
  (profil, bibliothèque, utilisateurs, verrous) ; les simulations (`--simuler`) n'écrivent rien.
- **Grosses opérations** : au plus 50 000 objets et 64 Mo d'état gardé (JSON) par opération ; au-delà, l'écriture est
  faite mais pas gardée, et la CLI l'avertit (« opération trop grosse pour être annulable »). Le rejeu charge les objets
  par paquets de 500 (`IN` borné, SQLite et PostgreSQL) et écrit une fois par table (objet par objet seulement dans une
  table qui se réfère à elle-même), dans un point de sauvegarde. Mesures (SQLite, poste de développement) : fusion du
  projet de démonstration, 524 objets : fusion 0,7 s, annuler 0,8 s, rétablir 0,5 s ; projet gonflé à 20 524 objets
  (14 Mo d'état) : fusion 7,2 s, annuler 4,6 s, rétablir 4,4 s. Tout se fait dans une transaction (PostgreSQL : une ligne
  JSONB de 14 Mo, sans limite gênante). La pile garde jusqu'à 100 opérations par utilisateur et par projet : quelques
  très grosses fusions pèsent sur la base ; la table se vide avec le projet.
- **Lecture filtrée** (lot 4) : annuler ou rétablir une opération dont un objet n'est plus lisible pour l'utilisateur
  (rôle limité à une autre structure, droits retirés) est refusé comme un conflit, sans nommer l'objet (« un objet de
  cette opération n'est plus lisible pour vous »), pile vidée jusqu'à elle ; le contrôle porte sur l'état avant et sur
  l'état rejoué (point de sauvegarde annulé si un objet rejoué tombe hors de la partie lisible). Dans l'historique
  (éditeur, API, CLI), le repère d'une opération dont la page ou l'appareil ne se lit plus est retiré du libellé.

Une commande de la CLI est signalée en direct à l'éditeur, comme toute écriture (événement `modification`, relayé
d'un autre processus par la table `evenement` avec SQLite ou par `NOTIFY` avec PostgreSQL) : l'éditeur se recharge,
et la pile avec lui ; elle est aussi relue quand sa fenêtre revient au premier plan. Ce qui reste : pas de liste d'annulation à choisir dans l'éditeur
(EPLAN en a une) : `tableau historique` et `?pile=true` la donnent, l'éditeur n'en montre que le haut.

### Fait dans le lot 8

| Reste | Source | Ce qui est fait |
|---|---|---|
| Aide › Guide d'utilisation | recette édition (« Toujours grisés : Aide › Guide d'utilisation ») | **guide utilisateur en français** ([`docs/guide/`](../guide/index.md)), pour l'électricien et le dessinateur qui connaissent EPLAN : sommaire et 18 chapitres courts orientés tâches (démarrer, l'écran, projets et pages, symboles et appareils, liaisons et potentiels, bornes, câbles et fiches, macros, renvois croisés, rapports et nomenclatures, implantation, 3D et fabrication, contrôles, traduction, exporter, révisions et travail à plusieurs, droits, annuler, ligne de commande, termes EPLAN ↔ tableau en allemand et en anglais), 10 captures en thème clair reprises de `docs/ui/captures/finales/` ; **servi par l'API** (`tableau.guide`, sans dépendance : rendu Markdown maison, HTML échappé hors `<kbd>`) : `GET /guide/`, `/guide/{chapitre}`, `/guide/images/…`, `/guide/recherche?q=` (tous les mots, sans accents ni casse, extraits surlignés) ; sommaire latéral avec les titres du chapitre ouvert, précédent / suivant ; aux couleurs de l'éditeur (`editeur.css` + `guide.css`, variables seulement, thème clair ou sombre choisi dans l'éditeur) ; textes autour du guide au catalogue FR/DE/EN (`guide.*`) dans la langue de l'interface (`?langue=`, suivi de lien en lien), bandeau « guide en français seulement » en DE/EN ; la roue l'emporte (`force-include` `docs/guide` → `tableau/guide_md`) ; **dans l'éditeur** : Aide › Guide d'utilisation et **F1** ouvrent le guide dans un nouvel onglet ; aide contextuelle : bouton « ? » dans l'en-tête de 14 fenêtres (révisions, bornier, rapports, structures, nouvel appareil, édition en masse, fiche, automate, accessoires, macro créée, comparaison, conflit, utilisateurs, raccourcis) et des vues 3D et usinages, F1 dans l'une d'elles : son chapitre et son titre ; **vérifié par test** (`tests/test_guide.py`) : liens internes, ancres et images du guide ; chaque chemin de menu cité (`**Fichier › Exporter › PDF du projet**`) et chaque entrée de menu contextuel citée (`› « Renommer… »`) contre le registre de l'éditeur ; chaque touche citée (`<kbd>`) contre les touches du registre ; chaque commande `tableau` citée (blocs de code, code en ligne, tableau de référence) contre le parseur, options comprises ; chaque ancre de l'aide contextuelle |

**Guide par langue** (07/12/2026) : traductions dans `docs/guide/de/` et `docs/guide/en/`, mêmes noms de fichiers,
images partagées (`docs/guide/images/`, pas de copie) ; chaque chapitre est servi dans la langue de l'interface s'il y
est traduit, sinon en français avec en tête une ligne discrète au catalogue (`guide.pas_traduit`, FR/DE/EN, à la place
de l'ancien bandeau « guide en français seulement ») ; sommaire, ordre et recherche suivent la même règle. Un titre
traduit garde l'ancre du titre français, écrite en fin de ligne (`## Ein Projekt importieren {#importer-un-projet}`) :
liens entre chapitres et boutons « ? » de l'éditeur valent dans toutes les langues. **Traduit en allemand** (de Suisse,
« ss », termes d'EPLAN Electric P8 selon le chapitre 18, libellés repris du catalogue allemand de l'éditeur, qui dit comme EPLAN « Potenzial », « Betriebsmittel », « Variante »
(de macro), « Artikel tauschen » et « Montageaufbau ») : le
sommaire et les 19 chapitres (01 à 06 puis 07 à 19, le 07/12/2026). Tests (`tests/test_guide.py`) : une traduction garde titres,
niveaux, ancres, cibles de liens et images du français ; ses chemins de menus, entrées de menus contextuels et touches
sont vérifiés contre le catalogue de sa langue ; ses commandes `tableau` contre le parseur ; pas de « ß » en allemand ;
repli sur le français et ligne « pas encore traduit » servis par l'API.

Ce qui reste : relecture métier de l'allemand par un germanophone (termes choisis sans libellé à l'interface :
« Aufbauliste », « Konfektionierung », « Symboltabelle » pour les mnémoniques, « vernetzen » pour mailler un STEP ;
noms des rôles, seulement en français dans `droits.py`, cités « Lecteur (Leser) ») ; la version **anglaise** du guide
(aucun chapitre ; `docs/guide/en/` à créer) ; les phrases du guide qui décrivent un comportement (au-delà des noms de menus, touches et
commandes) ne sont vérifiées que par relecture ; les captures sont celles de la recette de l'étape 7 (à refaire quand
l'interface change) ; pas de panneau d'aide dans l'éditeur (le guide s'ouvre dans un onglet du navigateur).

### Restent, par ordre d'utilité estimée

| Reste | Source | Estimation | Remarque |
|---|---|---|---|
| Choix automatique de la variante de macro selon l'orientation | inventaire § 8 | 1 j | **notion floue, non écrite (lot 2b)** : l'aide consultée ne décrit qu'un choix de la variante (A à P) dans une liste à l'insertion, avec aperçu, et l'API `InsertMacro` qui prend un numéro de variante ([API](https://eplan.help/en-us/infoportal/content/api/2.9/XMIaInsertMacro.html)) ; aucune page ne dit qu'EPLAN prend d'office la variante d'une orientation voulue. tableau a déjà la liste des variantes et la rotation de la macro entière. À confirmer sur un poste EPLAN |
| Sous-compteurs par réseau (« Unterzähler ») | inventaire § 5 | 1 j | **notion floue, non écrite (lot 2b)** : aucune page d'eplan.help ne décrit « Unterzähler » ; la notion voisine documentée est la **plage de remise à zéro du compteur** de la numérotation des liaisons (par chemin : colonne ou ligne du cadre, surtout NFPA, [eplan.help](https://www.eplan.help/en-us/infoportal/content/Plattform/2022/Content/htm/news_p_verbindungsnummerierung_zaehlerpropfad_274698.htm)). Décider si c'est elle qu'on veut avant d'écrire |
| Pont enfichable qui prolonge un réseau | inventaire § 5 | 1 j | **notion floue, non écrite (lot 2b)** : l'aide décrit les ponts manuels (« Manuelle Stegbrücken », valeurs `1/0`, `1/-1`, pont gardé à la suppression d'une borne intermédiaire, [TechTip](https://www.eplan.help/techtipps/de-DE/Klemmen/TechTip-Behaviour-of-manual-saddle-jumpers.pdf)) mais pas ce que serait « prolonger un réseau » par un pont enfichable ; tableau relie déjà le potentiel par un pont de bornier. À préciser (cas d'usage) |
| « Klemme geöffnet », Schaltbrücke | inventaire § 6 | 1 j | **notions floues, non écrites (lot 2b)** : aucune page d'eplan.help trouvée pour « Klemme geöffnet » ni « Schaltbrücke » (seuls les ponts manuels et les bornes à structure variable sont documentés) ; à préciser avec un poste EPLAN (propriété exacte, effet sur le potentiel) |
| STEP : points de raccordement et surfaces de pose tirés de la géométrie | inventaire § 12 | 3 j et plus | heuristique, à saisir dans l'article en attendant |
| Réseau de topologie entre les armoires (module Topologie) | inventaire § 12 | **fait (lot topologie, 10/12)** | page de topologie, points et chemins de routage, cibles, Router, longueurs de connexion et de câble, navigateur ([`depot_topologie.py`](../../src/tableau/db/depot_topologie.py), guide 06) ; la longueur extérieure saisie reste possible et l'emporte sur le réseau. Restent (C) : réseaux reliés entre pages et dénivelé (E-09-068), épissures (E-09-070), motifs de points de connexion (E-09-067), filtre de connexions sur un chemin (E-09-076), changer une route à la main et routage protégé dans le réseau (E-09-074, 077), longueur de commande du matériel de chemin (E-09-080), contrôle du taux de remplissage (E-09-081 : affiché seulement, EPLAN ne donne pas de limite), gabarits de rapport livrés (E-09-082 : collections seulement) |

## (b) Dépend d'un service extérieur

| Reste | Source |
|---|---|
| Connexion directe au Data Portal (l'import BMEcat et EDZ est fait) | inventaire § 3 |
| LDAP direct (aujourd'hui : un fournisseur OIDC devant l'annuaire, par exemple Keycloak) | inventaire § 1 |
| Dictionnaire ETIM (codes EF/EV gardés tels quels ; le dictionnaire se télécharge sous licence ETIM) | inventaire § 3 |
| Polices Inter et JetBrains Mono embarquées (téléchargement à accorder) | recette UI étape 7 |

## (c) Format fermé ou spécification de fabricant

| Reste | Source |
|---|---|
| Écriture DWG (conversion du DXF par un outil externe) | inventaire § 9 |
| Rittal Perforex BC / LC (« DOS », « Windows bis / ab 1.9x ») | inventaire § 12 |
| Steinhauer `.CNC` | inventaire § 12 |
| Macros et 3D de l'archive EDZ (`.ema`, `.ems`) | inventaire § 3 |
| Prix et validités EDZ (non documentés) | inventaire § 3 |

## (d) Écarté par décision

| Reste | Décision |
|---|---|
| Symbole sans repère laissé avec un repère vide | inventaire § 4 : « contraire au modèle, où toute fonction appartient à un appareil repéré » ; refusé avec un message ; à la pose d'un symbole (pose d'abord), le réglage « à l'insertion d'un symbole » n'offre que le numéro suivant ou le numéro marqué « ? » (`numerotation_reperes.a_la_pose`), pas « vide » |
| HTTPS intégré | inventaire § 1 : derrière un proxy inverse |
| Traduction des données de bibliothèque | inventaire § 11 : la bibliothèque est en YAML tenu à la main ; la réécrire écraserait mise en forme et commentaires |
| Groupe de fonctions « NEW » ; réécriture d'un article dans son fichier d'origine | inventaire § 7 : un fichier écrit à la main n'est jamais réécrit ; un article d'un autre fichier se modifie ou se masque par une surcharge dans `articles/atelier.yaml` (gestion des articles, [format du profil](format-profil.md#gestion-des-articles--surcharges-et-masques)) |
| « Kiesling » comme machine à part | inventaire § 12 : c'est l'interface Perforex |
| NC cuivre (barres), cintrage de tubes | inventaire § 12 : hors du périmètre de l'armoire |
| Paarindex des tubes de conduits | même périmètre (§ 12) : pas de conduits ni de fluide dans tableau |
| Indice de paire porté par la logique des points de connexion | inventaire § 7 : absent d'EPLAN (propriété de la connexion) |
| Borne = appareil séparé | [modèle de données](modele-de-donnees.md), bornier |
| Entrée de câble sur une vue de côté sans armoire | recette n° 4, point 6 : EPLAN le laisse faire ; les contrôles de cohérence en tiennent lieu |
| Câble vers le terrain sans longueur compté à l'unité | recette n° 2 : avertissement juste, la longueur se saisit |
| Écritures de la CLI en SQLite (accès concurrent) | recette du 16/11, point G : comportement attendu, PostgreSQL le couvre |
